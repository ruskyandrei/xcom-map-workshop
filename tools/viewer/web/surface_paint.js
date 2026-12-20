// Editable ground strokes (project 25, prefab 13). The server checks every file and draft in
// surface_paint.py. Also check a tab's own clipboard here before creating any preview requests.
// tests/surface_paint_cases.json exercises both readers.
const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const fields = (v, names) => object(v) && Object.keys(v).length === names.length && names.every(k => Object.hasOwn(v, k));
const number = v => Number.isFinite(v) && Math.abs(v) <= 1e6;
const vector = (v, length) => Array.isArray(v) && v.length === length && v.every(number);
const none = v => v === undefined || (object(v) && Object.keys(v).length === 0);
const BRUSH = ['op', 'shape', 'size', 'turn', 'strength', 'hardness', 'seed', 'paths', 'clip'];
const MATERIAL = 'GroundForest.Materials.GroundForest_Dirt';
const PALETTE = {
  mode: 'native', material: { game: MATERIAL }, recipe: { id: 'vp-terrain-sharp-dirt', version: 1 },
  layers: [{ id: 'earth', slot: 'Botom_Diffuse' }, { id: 'grass', slot: 'Mid_Diffuse' }],
};
export const PAINT_CHANGE = 'This patch needs its Ground Forest Dirt look. Reset its paint before changing the material.';

// Transient only. A saved record needs at least one operation. Reset removes the whole field.
export function emptyPaint() {
  return { version: 1, surfaces: [{ zone: 'top', origin: [0, 0], detail: 'standard', palette: structuredClone(PALETTE), strokes: [] }] };
}

export function paintTarget(g) {
  const n = g?.ground, look = n?.look, recipe = look?.recipe;
  return g?.kind === 'ground' && g.version === 5 && n?.free === 1 && n.shape === 'patch'
    && !n.plain && none(n.materials) && none(g.materials)
    && look?.mesh === 'grassPlanes.grassPlaneFlat' && look.material === MATERIAL && look.measure === 1
    && (recipe === undefined || (recipe?.material === MATERIAL && recipe.colours?.outside === '0000ff00'
      && recipe.slot === 0 && recipe.sections === 1))
    && ['x', 'y', 'z'].every(k => number(n[k + '0']) && number(n[k + '1']) && n[k + '1'] - n[k + '0'] >= 0.01);
}

function matches(actual, expected) {
  if (Array.isArray(expected)) return Array.isArray(actual) && actual.length === expected.length
    && expected.every((v, k) => matches(actual[k], v));
  if (!object(expected)) return actual === expected;
  const keys = Object.keys(expected);
  return fields(actual, keys) && keys.every(k => matches(actual[k], expected[k]));
}

function operation(s, total, starter = false) {
  if (!['paint', 'erase', 'fill'].includes(s?.op)) return false;
  if (!fields(s.clip, ['bounds'])) {
    const holes = s.clip?.excluded;
    if (!starter || !fields(s.clip, ['bounds', 'excluded']) || !Array.isArray(holes) || !holes.length
        || holes.length > 841 || !holes.every(b => vector(b, 4) && b[0] < b[2] && b[1] < b[3])) return false;
  }
  const box = s.clip.bounds;
  if (!vector(box, 4) || box[0] >= box[2] || box[1] >= box[3]) return false;
  if (s.op !== 'erase' && !['earth', 'grass'].includes(s.layer)) return false;
  if (s.op === 'fill') return fields(s, ['op', 'layer', 'clip']);
  if (!fields(s, s.op === 'erase' ? BRUSH : [...BRUSH, 'layer'])
      || s.shape !== 'ellipse' || !vector(s.size, 2) || Math.min(...s.size) < 0.01 || !number(s.turn)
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
  if (!paintTarget(g) || ['kind', 'template', 'light', 'effect', 'sound', 'cover', 'ladder'].some(k => piece[k] !== undefined)
      || !validField(p, total)) return false;
  return true;
}

function validField(p, total, starter = false) {
  if (!fields(p, ['version', 'surfaces']) || p.version !== 1 || !Array.isArray(p.surfaces) || p.surfaces.length !== 1) return false;
  const s = p.surfaces[0];
  return fields(s, ['zone', 'origin', 'palette', 'detail', 'strokes']) && s.zone === 'top'
    && vector(s.origin, 2) && s.origin.every(v => v === 0) && s.detail === 'standard' && matches(s.palette, PALETTE)
    && Array.isArray(s.strokes) && s.strokes.length > 0 && (total.strokes += s.strokes.length) <= 20_000
    && s.strokes.every(op => operation(op, total, starter)) && (total.bytes += JSON.stringify(p).length) <= 8 * 1024 * 1024;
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
    for (const path of s.paths) for (const p of path) {
      p[0] = at(p[0], 0);
      p[1] = at(p[1], 1);
    }
  }
  return result;
}
