// The material instance determines which pictures can be substituted. Keep the
// source revision and repeat on the layer, independent of pointer history.
import { referenceProblem } from './asset_refs.js';

export const ROCK = 'RockPlateaus.Materials.RockPlateaus_Ground';
export const FOREST = 'GroundForest.Materials.GroundForest_Dirt';
export const rockLook = look => look?.mesh === 'RockPlateaus.Meshes.RockPlateau_Piece01' && look.material === ROCK;
export const layerSlots = { earth: 'Dirt', grass: 'Grass', leaves: 'Leaves' };
export function picturePalette(mode, layers = []) {
  const baked = mode === 'baked';
  const ids = baked ? ['grass', 'earth', 'leaves'] : ['earth', 'grass', 'leaves'];
  return { mode, material: { game: baked ? FOREST : ROCK },
    recipe: { id: baked ? 'baked-ground' : 'env-forest-ground', version: 1 },
    layers: ids.map(id => {
      const prev = layers.find(r => r.id === id);
      return { id, slot: layerSlots[id], ...(prev?.source && { source: prev.source }),
        ...(baked && prev?.mapping && { mapping: prev.mapping }) };
    }) };
}
export const pagesFor = g => Math.ceil((g.x1 - g.x0) / 768) * Math.ceil((g.y1 - g.y0) / 768);

export function allowedPictures(spec, ground) {
  const mode = spec?.mode, baked = mode === 'baked';
  if (!Array.isArray(spec?.layers) || !ground) return false;
  if (baked ? ground.shape !== 'patch' || ground.look?.material !== FOREST || pagesFor(ground) > 16
      : mode !== 'tiled' || !rockLook(ground.look)) return false;
  if (spec.layers.length !== 3 && !(baked && spec.layers.length === 2)) return false;
  return spec.layers.every(layer => {
    if (!layer || typeof layer !== 'object') return false;
    if ('source' in layer && (!layer.source?.asset || referenceProblem(layer.source))) return false;
    if (!('mapping' in layer)) return true;
    const m = layer.mapping;
    return baked && m?.mode === 'size' && Object.keys(m).every(k => ['mode', 'u', 'v', 'turn'].includes(k))
      && [m.u, m.v].every(n => Number.isFinite(n) && Math.abs(n) >= 0.01 && Math.abs(n) <= 1e6)
      && (!('turn' in m) || (Number.isFinite(m.turn) && Math.abs(m.turn) <= 1e6));
  });
}
