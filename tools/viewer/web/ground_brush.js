// Round paint on one visible, planar ground top. The path keeps the first hit's offset under Snap.
// Only a completed stroke enters surfacePaint. Mouse frequency does not change its strength.
import { surfaceSteps } from './made_mapping.js';
import { stepped } from './snap_steps.js';
import { emptyPaint, paintTarget } from './surface_paint.js';
import { freeRequest } from './made_free.js';
import { toolGround } from './ground.js';

// A tile-snapped patch uses legacy dimensions. Resolve its real plate thickness before offering
// paint. The converted request is saved only with a successful stroke, in the same undo step.
export function paintRequest(g) {
  return g?.kind === 'ground' && g.version === 2 && g.ground.shape === 'patch' && toolGround(g.ground)
    ? freeRequest(g) : g;
}

const SOURCES = {
  Botom_Diffuse: 'GroundForest.Textures.GroundForestDirt_DIFF', Botom_Normal: 'GroundForest.Textures.GroundForestDirt_NORM',
  Mid_Diffuse: 'GroundCemetery.Textures.Grass_New_DIFF', Top_Diffuse: 'GroundForest.Textures.GroundLeaves_DIFF',
  Top_Normal: 'GroundForest.Textures.GroundLeaves_NORM',
};

export function brushProblem(generated, material) {
  if (generated?.ground?.shape !== 'patch') return 'Paint works on the top of a flat ground patch.';
  if (generated?.version !== 5) return 'Paint needs a free-form patch. Draw a new patch to start.';
  if (generated.ground.materials && Object.keys(generated.ground.materials).length)
    return 'Reset the material assignment before painting this patch.';
  if (!paintTarget(generated)) return 'Choose the Ground Forest Dirt look marked Paint to blend dirt and grass.';
  const program = material?.program;
  if (material?.name !== generated.ground.look.material || program?.map?.matched !== 'exact'
      || program.map.base !== '22393f6b4d2c8e2352070cae0fd5f419' || program.map.switches?.length
      || program.map.by !== 'root' || material.parents?.length !== 2
      || material.parents[1] !== 'GEN_MaterialParents.Vertex_Paint.VP_Terrain_Sharp'
      || Object.keys(material.staticSwitches ?? {}).length
      || !Object.entries(SOURCES).every(([k, name]) => material.textureParameters?.[k] === name
        && Object.values(program.textures ?? {}).some(t => t.parameter === k)))
    return 'This copy of Ground Forest Dirt lacks the tested dirt and grass blend. Try a fresh map export.';
  return '';
}

export function brushSize(size, previous, snap) {
  const step = surfaceSteps('ground', 'top', snap)[0];
  const result = step ? previous + stepped(size - previous, step) : size;
  return result >= 0.01 && result <= 1e6 ? result : previous;
}

export function newStroke(g, brush, fill = false) {
  const clip = { bounds: [g.x0, g.y0, g.x1, g.y1] };
  if (fill) return { op: 'fill', layer: brush.layer, clip };
  return { op: brush.mode, ...(brush.mode === 'erase' ? {} : { layer: brush.layer }), clip, shape: 'ellipse',
           size: [brush.size, brush.size], turn: 0, strength: brush.strength / 100, hardness: brush.hardness / 100,
           seed: 0, paths: [] };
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

export function withStroke(previous, stroke) {
  if (stroke.op !== 'fill' && (!stroke.paths.length || !stroke.strength)) return previous;
  if (stroke.op === 'erase' && !previous) return previous;
  // Existing operations are immutable. A history step only adds one path.
  const paint = emptyPaint();
  if (previous) paint.surfaces[0].strokes = previous.surfaces[0].strokes.slice();
  const strokes = paint.surfaces[0].strokes;
  if (stroke.op === 'fill' && strokes.at(-1)?.op === 'fill' && strokes.at(-1).layer === stroke.layer
      && stroke.clip.bounds.every((v, i) => v === strokes.at(-1).clip.bounds[i])) return previous;
  strokes.push(stroke);
  return paint;
}
