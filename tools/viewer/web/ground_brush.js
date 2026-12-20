// Paint in the receiver's surface frame. The path keeps the first hit's offset under Snap.
// Only a completed stroke enters surfacePaint. Mouse frequency does not change its strength.
import { rockLook } from './paint_palette.js';
import { surfaceSteps } from './made_mapping.js';
import { stepped } from './snap_steps.js';
import { ELEVATION, emptyPaint, paintTarget, nativePalette } from './surface_paint.js';
import { freeRequest } from './made_free.js';
import { toolGround } from './ground.js';

// A tile-snapped patch uses legacy dimensions. Resolve its real plate thickness before offering
// paint. The converted request is saved only with a successful stroke, in the same undo step.
export function paintRequest(g) {
  if (g?.kind === 'fracSlab' && g.version === 2 && g.slab?.look) return freeRequest(g);
  return g?.kind === 'ground' && g.version === 2 && ['patch', 'block', 'ramp'].includes(g.ground.shape) && toolGround(g.ground)
    ? freeRequest(g) : g;
}

const SOURCES = {
  Botom_Diffuse: 'GroundForest.Textures.GroundForestDirt_DIFF', Botom_Normal: 'GroundForest.Textures.GroundForestDirt_NORM',
  Mid_Diffuse: 'GroundCemetery.Textures.Grass_New_DIFF', Top_Diffuse: 'GroundForest.Textures.GroundLeaves_DIFF',
  Top_Normal: 'GroundForest.Textures.GroundLeaves_NORM',
};

export function brushProblem(generated, material) {
  const g = generated?.ground;
  if (!['patch', 'block', 'ramp'].includes(g?.shape)) return 'Choose a patch, block or ramp to paint its top.';
  if (g.shape === 'ramp' && (g.x1 - g.x0) / Math.hypot(g.x1 - g.x0, g.z1 - g.z0) <= 0.5)
    return 'This incline uses the side material. Use a slope below 60°.';
  if (generated?.version !== 5) return 'Paint needs a free-form patch. Draw a new patch to start.';
  if (generated.ground.materials && Object.keys(generated.ground.materials).length)
    return 'Reset the material assignment before painting this patch.';
  if (!paintTarget(generated)) return 'Choose the Ground Forest Dirt look marked Paint to blend dirt and grass.';
  const sources = g.look.material === ELEVATION ? { ...SOURCES, Botom_Diffuse: 'EarthElevation.Textures.EarthElevation_DIF' } : SOURCES;
  const program = material?.program;
  if (rockLook(g.look)) return material?.name === g.look.material && program?.map?.matched === 'exact'
    && program.map.base === '172d031942d928ea4848ee82989329c6'
    ? '' : 'This export lacks the Rock Plateaus blend. Refresh its map export.';
  if (material?.name !== generated.ground.look.material || program?.map?.matched !== 'exact'
      || program.map.base !== '22393f6b4d2c8e2352070cae0fd5f419' || program.map.switches?.length
      || program.map.by !== 'root' || material.parents?.length !== 2
      || material.parents[1] !== 'GEN_MaterialParents.Vertex_Paint.VP_Terrain_Sharp'
      || Object.keys(material.staticSwitches ?? {}).length
      || !Object.entries(sources).every(([k, name]) => material.textureParameters?.[k] === name
        && Object.values(program.textures ?? {}).some(t => t.parameter === k)))
    return 'This copy of Ground Forest Dirt lacks the tested dirt and grass blend. Try a fresh map export.';
  return '';
}

export function brushSize(size, previous, snap) {
  const step = surfaceSteps('ground', 'top', snap)[0];
  const result = step ? previous + stepped(size - previous, step) : size;
  return result >= 0.01 && result <= 1e6 ? result : previous;
}

export function brushTop(g) {
  return g.shape === 'ramp' ? { ...g, x1: g.x0 + Math.hypot(g.x1 - g.x0, g.z1 - g.z0) } : g;
}

export function newStroke(g, brush, fill = false) {
  const clip = { bounds: [g.x0, g.y0, g.x1, g.y1] };
  if (fill) return { op: 'fill', layer: brush.layer, clip };
  const rect = ['square', 'rectangle'].includes(brush.shape), narrow = ['ellipse', 'rectangle'].includes(brush.shape);
  return { op: brush.mode, ...(brush.mode === 'paint' ? { layer: brush.layer } : {}), clip, shape: rect ? 'rectangle' : 'ellipse',
           size: [brush.size, narrow ? brush.depth : brush.size], turn: brush.turn ?? 0, strength: brush.strength / 100,
           hardness: brush.hardness / 100, seed: brush.seed ?? 0, paths: [],
           ...(brush.edge ? { variation: { amount: brush.edge / 100, size: brush.grain } } : {}),
           ...(brush.mode === 'smooth' ? { spacing: 12 } : brush.scatter ?
             { scatter: { spacing: brush.spacing, jitter: brush.jitter / 100, offset: 0 } } : {}) };
}

// Same signed lattice as paint_brush.py. Dabs advance by path length, independent of
// pointer event frequency, and start a fresh sequence at each visible subpath.
export function paintNoise(seed, x, y) {
  let v = seed ^ Math.imul(x, 0x1f123bb5) ^ Math.imul(y, 0x5f356495);
  v = Math.imul(v ^ (v >>> 16), 0x7feb352d);
  v = Math.imul(v ^ (v >>> 15), 0x846ca68b);
  return 2 * ((v ^ (v >>> 16)) >>> 0) / 4294967295 - 1;
}

export function scatterSegment(stroke, state, a, b, first, index, draw) {
  const { spacing, offset, jitter } = stroke.scatter;
  if (first) { state.arc = offset; state.index = Math.ceil(offset / spacing); }
  const length = Math.hypot(a[0] - b[0], a[1] - b[1]), end = state.arc + length;
  const shift = Math.min(...stroke.size) * jitter / 2;
  const last = Math.floor(end / spacing);
  // Preview density is capped per event. The saved path is evaluated at full resolution.
  for (let k = state.index; k <= last && k < state.index + 2048; k++) {
    const t = length ? (k * spacing - state.arc) / length : 0;
    draw(a.map((x, i) => x + (b[i] - x) * t + shift * paintNoise(stroke.seed ^ index, k, i)));
  }
  state.index = last + 1;
  state.arc = end;
}

// Misses separate subpaths. The first sampled point remains the anchor even after re-entry.
export function addPoint(draft, hit) {
  if (!hit) { draft.path = null; return null; }
  const { paths } = draft.stroke, anchor = paths[0]?.[0];
  const point = anchor ? hit.map((v, i) => draft.steps[i] ? anchor[i] + stepped(v - anchor[i], draft.steps[i]) : v) : [...hit];
  const last = draft.path?.at(-1);
  if (last && last.every((v, i) => v === point[i])) return null;
  if (!draft.path) paths.push(draft.path = []);
  draft.path.push(point);
  return point;
}

export function withStroke(previous, stroke, material, palette = null) {
  if (stroke.op !== 'fill' && (!stroke.paths.length || !stroke.strength)) return previous;
  if (['erase', 'smooth'].includes(stroke.op) && !previous) return previous;
  // Existing operations are immutable. A history step only adds one path.
  const leaves = stroke.layer === 'leaves' || previous?.surfaces[0].palette.layers.some(l => l.id === 'leaves');
  const old = previous?.surfaces[0];
  const custom = ['baked', 'tiled'].includes(old?.palette.mode) ? old.palette : null;
  const paint = emptyPaint(palette ?? custom ?? nativePalette(material ?? old?.palette.material.game, leaves));
  if (previous) {
    paint.surfaces[0].strokes = previous.surfaces[0].strokes.slice();
    paint.surfaces[0].detail = previous.surfaces[0].detail;
  }
  const strokes = paint.surfaces[0].strokes;
  if (stroke.op === 'fill' && strokes.at(-1)?.op === 'fill' && strokes.at(-1).layer === stroke.layer
      && JSON.stringify(stroke.clip) === JSON.stringify(strokes.at(-1).clip)) return previous;
  strokes.push(stroke);
  return paint;
}
