// A brush selects a picture and its repeat. Number its layer only as the stroke commits,
// so queued strokes, including ones after a refusal, see the last accepted palette.
import { referenceProblem } from './asset_refs.js';
import { allowedRepeat, ROCK } from './paint_palette.js';

// The older named ground looks (ground_looks.json) carry an id instead of the material's path.
const named = new Map(Object.entries({
  asphalt: 'GEN_MaterialParents.Master_Materials.Asphalt_VP',
  'plain-asphalt': 'StreetSet.Materials.MINST_AsphaltBckgrnd',
  sidewalk: 'Sidewalk.Materials.MINST_SideWalk',
  concrete: 'URB_ParkingGarage.Materials.MINST_PG_GarageFloor',
  grass: 'GroundCemetery.Materials.Grass_Dark',
  dirt: 'GroundForest.Materials.GroundForestDirt_A',
  rock: 'Rock_E.Materials.Rock_E',
}));
export const texturePaint = spec => spec?.recipe?.id === 'texture-ground';
export const basePicture = g => g?.materials?.top?.material ??
  { game: g?.plain ? named.get('asphalt') : g?.look?.material ?? named.get(g?.look ?? 'asphalt') };
export const samePicture = (a, b) => a.game === b.game && a.asset === b.asset && a.revision === b.revision;
export const repeatOf = layer => ({ mode: 'size', u: 192, v: 192, turn: 0, ...layer?.mapping });
export function sameBrush(a, b) {
  const m = repeatOf(a), n = repeatOf(b);
  return samePicture(a.source, b.source) && m.u === n.u && m.v === n.v && m.turn === n.turn;
}

export function validTexturePalette(spec, g) {
  const layers = spec?.layers;
  return texturePaint(spec) && spec.mode === 'baked' && spec.recipe.version === 1
    && Object.keys(spec.recipe).length === 2 && Object.keys(spec).length === 4
    && !referenceProblem(spec.material) && samePicture(basePicture(g), spec.material)
    && Array.isArray(layers) && layers.length >= 2 && layers.every((l, i) =>
      l?.id === (i ? 'paint' + i : 'base') && !referenceProblem(l.source)
      && Object.keys(l).every(k => k === 'source' || k === 'id' || (i && k === 'mapping' && allowedRepeat(l.mapping)))
      && (i > 0 || samePicture(l.source, spec.material)));
}

function oldPicture(game, layer) {
  if (layer.source) return layer.source;
  if (layer.id === 'grass') return { game: 'GroundCemetery.Textures.Grass_New_DIFF' };
  if (layer.id === 'leaves') return { game: 'GroundForest.Textures.GroundLeaves_DIFF' };
  return { game: game === ROCK ? 'Rock_A.Textures.RockA_DIFF' : game === 'EarthElevation.Materials.GroundForest_Dirt'
    ? 'EarthElevation.Textures.EarthElevation_DIF' : 'GroundForest.Textures.GroundForestDirt_DIFF' };
}

// Keep a previous recipe editable until a new texture is actually painted. The original
// baked recipe erased to its grass picture, which could itself have been a custom material.
function convert(g, previous, clip) {
  const material = basePicture(g), old = previous?.palette;
  const palette = { mode: 'baked', material, recipe: { id: 'texture-ground', version: 1 },
    layers: [{ id: 'base', source: material }] };
  const ids = new Map();
  for (const layer of old?.layers ?? []) {
    const id = 'paint' + palette.layers.length;
    palette.layers.push({ id, source: oldPicture(old.material.game, layer), ...(layer.mapping && { mapping: layer.mapping }) });
    ids.set(layer.id, id);
  }
  const grass = old?.mode === 'baked' && ids.get('grass');
  const strokes = grass ? [{ op: 'fill', clip, layer: grass }] : [];
  for (const s of previous?.strokes ?? [])
    strokes.push(s.layer ? { ...s, layer: ids.get(s.layer) } : grass && s.op === 'erase' ? { ...s, op: 'paint', layer: grass } : s);
  return { palette, strokes };
}

export function textureStroke(g, previous, stroke, picture) {
  if (stroke.op !== 'fill' && (!stroke.paths.length || !stroke.strength)) return previous;
  if (!['paint', 'fill'].includes(stroke.op)) {
    if (!previous) return previous;
    const s = previous.surfaces[0];
    return { version: 1, surfaces: [{ ...s, strokes: [...s.strokes, stroke] }] };
  }
  if (!picture) throw Error('Choose a brush material before painting.');
  const s = previous?.surfaces[0];
  const { palette, strokes } = texturePaint(s?.palette) ? s : convert(g, s, stroke.clip);
  const layers = palette.layers.slice();
  let brush = layers.find(l => l.id !== 'base' && sameBrush(l, picture));
  if (!brush) {
    brush = { id: 'paint' + layers.length, source: picture.source, mapping: repeatOf(picture) };
    layers.push(brush);
  }
  const last = strokes.at(-1);
  if (stroke.op === 'fill' && last?.op === 'fill' && last.layer === brush.id
      && JSON.stringify(stroke.clip) === JSON.stringify(last.clip) && texturePaint(s?.palette)) return previous;
  return { version: 1, surfaces: [{ zone: 'top', origin: [0, 0], detail: 'standard',
    palette: { ...palette, layers }, strokes: [...strokes, { ...stroke, layer: brush.id }] }] };
}
