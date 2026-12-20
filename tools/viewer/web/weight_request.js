// What the Build options window asks the weight forecast of (asset_weight.forecast_box, POST /assets/weight; the asset
// library plan, 10.8; KB-194): the document on screen as the Build reads it, held by tests/weight_request_test.mjs.
// Its records are those the forecast weighs, each as the project keeps it: a placed model and a made piece (whose zones
// may name materials from pictures), with its own id (the Build's placement id, by which the last build's light of an
// unchanged placement is found), its numbers and its state (a placement built broken, 'destroyed', is its asset's
// wreck alone); and the map it is built on (whose own effects and masters a Build need not bring).
import { assetOf, namedZones } from './made_materials.js';

/** The forecast's document of `records` (a project's added records, or a prefab's pieces with `key` 'pieces') on the
 *  map `map` (null for none: a prefab's). */
export function weightDocument(records, map = null, key = 'added', state = null) {
  const kept = (records ?? []).filter(r => r && typeof r.generated === 'object' && r.generated && !r.deleted)
    .map(r => ({ ...(typeof r.id === 'string' ? { id: r.id } : {}), generated: r.generated,
                  ...(r.surfacePaint ? { surfacePaint: r.surfacePaint, components: r.components } : {}),
                  ...(r.surfacePaint && r.from ? { from: r.from } : {}),
                  ...(typeof r.state === 'string' ? { state: r.state } : {}) }));
  // A starter assignment can be the only edit. Its binding is the saved source, its extent the live grid.
  if (key === 'added' && state?.starterSurface) {
    const { schemaVersion, source, blankBase, stage, starterSurface } = state;
    return { added: kept, schemaVersion, source, blankBase, stage, starterSurface };
  }
  return { [key]: kept, ...(map ? { source: { map } } : {}) };
}

/** Whether the forecast has anything of the user's assets to weigh in `doc`: a placed model, or a made piece whose zone
 *  names a material from pictures. */
export function weighs(doc) {
  const records = doc?.added ?? doc?.pieces ?? [];
  return Boolean(doc?.starterSurface) || records.some(r => r.surfacePaint || r.generated?.kind === 'model'
    || namedZones(r.generated).some(([, entry]) => assetOf(entry)));
}
