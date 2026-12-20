// Editable ground strokes (project 25, prefab 13). The server checks every file and draft in
// surface_paint.py. Also check a tab's own clipboard here before creating any preview requests.
// tests/surface_paint_cases.json exercises both readers.
import { allowedPictures, picturePalette, ROCK, rockLook } from './paint_palette.js';
import { basePicture, texturePaint, validTexturePalette } from './texture_paint.js';
import { referenceProblem } from './asset_refs.js';
const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const fields = (v, names) => object(v) && Object.keys(v).length === names.length && names.every(k => Object.hasOwn(v, k));
const number = v => Number.isFinite(v) && Math.abs(v) <= 1e6;
const vector = (v, length) => Array.isArray(v) && v.length === length && v.every(number);
const none = v => v === undefined || (object(v) && Object.keys(v).length === 0);
const BRUSH = ['op', 'shape', 'size', 'turn', 'strength', 'hardness', 'seed', 'paths', 'clip'];
export const ELEVATION = 'EarthElevation.Materials.GroundForest_Dirt';
const MATERIAL = 'GroundForest.Materials.GroundForest_Dirt';
const PALETTE = {
  mode: 'native', material: { game: MATERIAL }, recipe: { id: 'vp-terrain-sharp-dirt', version: 1 },
  layers: [{ id: 'earth', slot: 'Botom_Diffuse' }, { id: 'grass', slot: 'Mid_Diffuse' }],
};
export const PAINT_CHANGE = 'Reset paint before changing this material.';
export function nativePalette(material, leaves = false) {
  if (material === ROCK) return picturePalette('tiled');
  const p = structuredClone(PALETTE);
  if (material === ELEVATION) {
    p.material.game = ELEVATION;
    p.recipe.id = 'vp-terrain-sharp-earth-elevation';
  }
  if (leaves) p.layers.push({ id: 'leaves', slot: 'Top_Diffuse' });
  return p;
}

// Transient only. A saved record needs at least one operation. Reset removes the whole field.
export function emptyPaint(palette = PALETTE) {
  return { version: 1, surfaces: [{ zone: 'top', origin: [0, 0], detail: 'standard', palette: structuredClone(palette), strokes: [] }] };
}

const FLOORS = {
  'URB_CommercialRestaurant_FRAC.Meshes.URBComRestBalconyLow_FRACTURED':
    ['TexLibrary_Floor.Materials.FloorWoodDComRest', 'floor-wood-char', 'char'],
  'URB_Pier_A_Building.Meshes.URBPierAWH_FloorSub_FRACTURED':
    ['TexLibrary_Floor.Materials.FloorTileB_WhiteClean-Dirty_BLEND', 'floor-tile-clean', 'clean'],
};
export function floorPalette(g) {
  const slab = g?.slab, look = slab?.look, values = FLOORS[look?.mesh];
  if (!Array.isArray(values) || g.kind !== 'fracSlab' || g.version !== 4 || slab.free !== 1 || slab.plain
      || look.measure !== 1 || !none(slab.materials) || !none(g.materials)) return null;
  const [game, id, layer] = values;
  return { mode: 'native', material: { game }, recipe: { id, version: 1 }, layers: [{ id: layer, slot: 'red' }] };
}
export const floorLook = entry => Object.hasOwn(FLOORS, entry.mesh);
export function floorLimit(g) {
  const palette = floorPalette(g);
  if (!palette) return 'Use the original Balcony Low or Pier AWH Floor Sub look for wear.';
  const n = g.slab;
  if (Math.max(n.x1 - n.x0, n.y1 - n.y0) > 128 * 96) return 'Floor wear needs a slab at most 128 tiles on each side.';
  if (palette.layers[0].id === 'clean' && Math.max(n.x1 - n.x0, n.y1 - n.y0) > 1536 + 1e-9)
    return 'Pier tile wear needs a single slab up to 16 tiles on each side. Larger slabs have a visible join.';
  return '';
}

export function textureTarget(g) {
  const n = g?.ground;
  return g?.kind === 'ground' && g.version === 5 && n?.free === 1 && ['patch', 'block', 'ramp'].includes(n.shape)
    && (n.shape !== 'ramp' || (n.x1 - n.x0) / Math.hypot(n.x1 - n.x0, n.z1 - n.z0) > 0.5)
    && (n.materials === undefined || (object(n.materials) && Object.keys(n.materials).every(k => k === 'top')
      && (n.materials.top === undefined || !referenceProblem(n.materials.top?.material))))
    && !referenceProblem(basePicture(n)) && none(g.materials)
    && ['x', 'y', 'z'].every(k => number(n[k + '0']) && number(n[k + '1']) && n[k + '1'] - n[k + '0'] >= 0.01);
}

export function paintTarget(g, palette) {
  if (g?.kind === 'fracSlab') return !floorLimit(g);
  if (g?.kind === 'shell') return g.version === 1 && g.shell?.role === 'ground';
  if (!palette || texturePaint(palette)) return textureTarget(g) && (!palette || validTexturePalette(palette, g.ground));
  return presetTarget(g);
}

export function presetTarget(g) {
  const n = g?.ground, look = n?.look, recipe = look?.recipe;
  return textureTarget(g) && !n.plain && none(n.materials)
    && (rockLook(look) || (look?.mesh === 'grassPlanes.grassPlaneFlat' && [MATERIAL, ELEVATION].includes(look.material))) && look.measure === 1
    && (recipe === undefined || (recipe?.material === look.material && recipe.colours?.outside === (look.material === ELEVATION ? '0721ed00' : rockLook(look) ? 'fe2be6ff' : '0000ff00')
      && recipe.slot === 0 && recipe.sections === 1));
}

function matches(actual, expected) {
  if (Array.isArray(expected)) return Array.isArray(actual) && actual.length === expected.length
    && expected.every((v, k) => matches(actual[k], v));
  if (!object(expected)) return actual === expected;
  const keys = Object.keys(expected);
  return fields(actual, keys) && keys.every(k => matches(actual[k], expected[k]));
}

const length = v => number(v) && v >= 0.01;
const fraction = v => number(v) && v >= 0 && v <= 1;
function operation(s, total, starter, layers) {
  if (!['paint', 'erase', 'smooth', 'fill'].includes(s?.op)) return false;
  if (!fields(s.clip, ['bounds'])) {
    const holes = s.clip?.excluded;
    if (!starter || !fields(s.clip, ['bounds', 'excluded']) || !Array.isArray(holes) || !holes.length
        || holes.length > 841 || !holes.every(b => vector(b, 4) && b[0] < b[2] && b[1] < b[3])) return false;
  }
  const box = s.clip.bounds;
  if (!vector(box, 4) || box[0] >= box[2] || box[1] >= box[3]) return false;
  if (['paint', 'fill'].includes(s.op) && !layers.some(l => l.id === s.layer)) return false;
  if (s.op === 'fill') return fields(s, ['op', 'layer', 'clip']);
  const keys = [...BRUSH];
  if (s.op === 'paint') keys.push('layer');
  if (s.op === 'smooth') {
    if (!length(s.spacing)) return false;
    keys.push('spacing');
  } else if ('scatter' in s) {
    const v = s.scatter;
    if (!fields(v, ['spacing', 'offset', 'jitter']) || !fraction(v.jitter) || !length(v.spacing)
        || !number(v.offset) || v.offset < 0) return false;
    keys.push('scatter');
  }
  if ('variation' in s) {
    const v = s.variation;
    if (!fields(v, ['amount', 'size']) || !length(v.size) || !fraction(v.amount)) return false;
    keys.push('variation');
  }
  if ('frame' in s) {
    if (!vector(s.frame, 4) || !s.frame.slice(2).every(v => Math.abs(v) === 1)) return false;
    keys.push('frame');
  }
  if (!fields(s, keys)
      || !['ellipse', 'rectangle'].includes(s.shape) || !vector(s.size, 2) || Math.min(...s.size) < 0.01 || !number(s.turn)
      || ![s.strength, s.hardness].every(v => number(v) && v >= 0 && v <= 1)
      || !Number.isInteger(s.seed) || s.seed < 0 || s.seed >= 2 ** 32
      || !Array.isArray(s.paths) || !s.paths.length) return false;
  return s.paths.every(path => Array.isArray(path) && path.length > 0
    && (total.points += path.length) <= 200_000 && path.every(p => vector(p, 2)));
}

function validPiece(piece, total) {
  const g = piece?.generated;
  if (g?.surfacePaint !== undefined || ['ground', 'slab', 'wall', 'shell', 'model'].some(k => g?.[k]?.surfacePaint !== undefined)) return false;
  const p = piece?.surfacePaint;
  if (p === undefined) return true;
  if (!paintTarget(g, p?.surfaces?.[0]?.palette) || ['kind', 'template', 'light', 'effect', 'sound', 'cover', 'ladder'].some(k => piece[k] !== undefined)
      || !validField(p, total, false, g)) return false;
  return true;
}

function validField(p, total, starter = false, g = null) {
  const shell = g?.shell, seen = new Set();
  if (!fields(p, ['version', 'surfaces']) || p.version !== 1 || !Array.isArray(p.surfaces)
      || (shell ? !p.surfaces.length : p.surfaces.length !== 1)) return false;
  for (const s of p.surfaces) {
    const keys = ['zone', 'origin', 'palette', 'detail', 'strokes'];
    let material = g?.ground?.look?.material;
    if (shell) {
      keys.push('chart');
      const match = /^part:(0|[1-9]\d*):skin:(0|[1-9]\d*):top$/.exec(s?.chart);
      if (!match || seen.has(s.chart)) return false;
      seen.add(s.chart);
      const part = shell.parts?.[match[1]], skin = shell.skins?.[match[2]], look = skin?.look;
      if (!['plate', 'surface'].includes(part?.kind) || (part.skin ?? 0) !== Number(match[2])
          || (part.faces && !part.faces.includes('top')) || skin?.seeThrough
          || look?.mesh !== 'grassPlanes.grassPlaneFlat' || (look.slot ?? 0) !== 0 || ![MATERIAL, ELEVATION].includes(look.material)) return false;
      material = look.material;
    }
    const details = g?.ground && s?.palette?.mode !== 'baked' ? ['standard', 'coarse', 'fine'] : ['standard'];
    if (!fields(s, keys) || s.zone !== 'top' || !vector(s.origin, 2) || s.origin.some(v => v !== 0) || !details.includes(s.detail)) return false;
    let palette = floorPalette(g) ?? nativePalette(material, s.palette?.layers?.length === 3);
    if (texturePaint(s.palette)) {
      if (!g?.ground || starter || !validTexturePalette(s.palette, g.ground)) return false;
      palette = s.palette;
    } else if (material === ROCK || s.palette?.mode === 'baked') {
      if (!allowedPictures(s.palette, g?.ground)) return false;
      palette = picturePalette(s.palette.mode, s.palette.layers);
      palette.layers.length = s.palette.layers.length;
    }
    if (!matches(s.palette, palette) || !Array.isArray(s.strokes) || !s.strokes.length
        || (total.strokes += s.strokes.length) > 20_000
        || !s.strokes.every(op => (!g?.slab || op?.op !== 'smooth') && (!texturePaint(palette) || op?.layer !== 'base')
          && operation(op, total, starter, palette.layers))) return false;
  }
  return (total.bytes += JSON.stringify(p).length) <= 8 * 1024 * 1024;
}

export const starterAssignment = source => ({
  sourceSha256: source.sha256,
  materials: { top: { material: { game: MATERIAL }, mapping: { mode: 'size', u: 192, v: 192, world: true } } },
});

export function validStarter(doc) {
  if (doc.starterSurface === undefined) return true;
  if (!object(doc.starterSurface) || doc.schemaVersion < 26 || doc.blankBase?.game !== 'lwr') return false;
  const { surfacePaint, ...base } = doc.starterSurface;
  return matches(base, starterAssignment(doc.source)) && surfacePaint !== null;
}

export function validPaintRecords(records, starter = null) {
  const total = { points: 0, strokes: 0, bytes: 0 };
  return records.every(piece => validPiece(piece, total))
    && (starter?.surfacePaint === undefined || validField(starter.surfacePaint, total, true));
}

// Check the entire candidate document, including records kept because a donor was unavailable.
// Replacements count only once. Roots retained for Undo are no longer part of the document.
export function paintFits(roots, incoming, { replace = [], kept = [], starter = null } = {}) {
  const records = incoming.filter(p => p?.surfacePaint);
  if (!records.length && !starter?.surfacePaint) return true;
  const changing = new Set(replace);
  for (const root of roots.values()) {
    const { source, deleted } = root.userData;
    if (!deleted && !changing.has(root) && source?.added?.surfacePaint) records.push(source.added);
  }
  return validPaintRecords(records.concat((kept ?? []).filter(p => p?.surfacePaint)), starter);
}

// A document carries one named component per painted placement. An in-memory wallState
// contains only the request and pose, so apply this check at the file and clipboard boundaries.
export const paintOwner = p => p?.surfacePaint === undefined || (Array.isArray(p.components)
  && p.components.length === 1 && typeof p.components[0] === 'string' && Boolean(p.components[0].trim()));

// The saved frame is the free patch's local XY, independent of its UV mapping and of the actor pose.
// A pivot change moves every point and its original clip. A resize leaves both untouched. Either
// horizontal mirror negates the angle of a symmetric ellipse. A vertical mirror keeps XY intact.
export function transformedPaint(paint, { shift = [0, 0], axis = null } = {}) {
  const result = structuredClone(paint);
  const at = (v, k) => ((v - shift[k]) * (k === axis ? -1 : 1)) || 0;
  for (const s of result.surfaces[0].strokes) {
    const b = s.clip.bounds.map((v, i) => at(v, i % 2));
    if (axis === 0 || axis === 1) [b[axis], b[axis + 2]] = [b[axis + 2], b[axis]];
    s.clip.bounds = b;
    if (s.op === 'fill') continue;
    if (axis === 0 || axis === 1) s.turn = -s.turn || 0;
    if (s.frame || s.variation || s.scatter || s.op === 'smooth') {
      const [x, y, u, v] = s.frame ?? [0, 0, 1, 1];
      s.frame = [at(x, 0), at(y, 1), axis === 0 ? -u : u, axis === 1 ? -v : v];
      if (matches(s.frame, [0, 0, 1, 1])) delete s.frame;
    }
    for (const path of s.paths) for (const p of path) {
      p[0] = at(p[0], 0);
      p[1] = at(p[1], 1);
    }
  }
  return result;
}
