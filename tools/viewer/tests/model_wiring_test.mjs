// What the page counts of a model in what is open (web/model_wiring.js): its own placements (the Models tab, a card's
// "here", a delete's words), and the placements that use it, its own and those of a model whose record, as the page read
// it, leaves it as its wreck (the Import window's replace note, KB-195), on the shared rule (asset_breaks_rules.js
// usesOf, break_cases.json `uses`, which asset_exchange.uses_of counts saved work by).
// Run: node tools/viewer/tests/model_wiring_test.mjs
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const { createModelWiring } = await import('../web/model_wiring.js');
const { createMaterialCards } = await import('../web/material_cards.js');
const { roots, setData } = await import('../web/editor_state.js');

// (the server's page records: a cart that leaves cart-wreck when it breaks, a lamp that stays whole)
const RECORDS = {
  cart: { id: 'cart', name: 'Cart', breaks: { hitPoints: 20, wreck: { asset: 'cart-wreck', revision: 1 } } },
  lamp: { id: 'lamp', name: 'Lamp' },
  'cart-wreck': { id: 'cart-wreck', name: 'Cart wreck' },
};
globalThis.fetch = async url => {
  const id = decodeURIComponent(String(url).match(/^\/assets\/models\/(.+)\.json$/)?.[1] ?? '');
  const record = RECORDS[id];
  return { ok: Boolean(record), status: record ? 200 : 404, json: async () => record ?? { error: `No such model: ${id}.` } };
};
setData({ materials: {}, textures: {}, meshes: {} });
const placed = (id, asset, deleted = false) => roots.set(id, { userData: { deleted, source: { id, added: { generated: { kind: 'model', version: 1, model: { asset, revision: 1 } } } } } });
placed('p1', 'cart'); placed('p2', 'cart'); placed('p3', 'lamp'); placed('p4', 'cart', true);
roots.set('plain', { userData: { source: { id: 'plain', mesh: 'Bar_Table' } } });

const wiring = createModelWiring({ flashHint() {}, loaded: () => false, track() {}, sceneChanged() {}, select() {}, materialKey: (_, id) => [id, null] });
await wiring.readModels(['cart', 'lamp']);

// its own placements: a deleted one and a plain piece not counted; the wreck placed nowhere of its own
assert.equal(wiring.placements('cart'), 2);
assert.equal(wiring.placements('lamp'), 1);
assert.equal(wiring.placements('cart-wreck'), 0);
// what the Import window's Replace counts: a model left only as the wreck of two placed carts is used by both
assert.equal(typeof wiring.usesHere, 'function', 'the wiring counts the placements that use a model, its wreck\'s too');
assert.equal(wiring.usesHere('cart-wreck'), 2);
assert.equal(wiring.usesHere('cart'), 2);
assert.equal(wiring.usesHere('lamp'), 1);
assert.equal(wiring.usesHere('nothing'), 0);
// Replace counts model and wreck slots from the check even with no wreck drawn. Zones and paint count a piece once.
const cards = createMaterialCards({});
const zone = { material: { asset: 'paint', revision: 1 } };
const wall = { kind: 'fracWall', wall: { sides: { A: { surface: zone }, B: { surface: zone } } } };
const surfacePaint = { surfaces: [{ palette: { layers: [{ source: zone.material }] } }] };
roots.set('wall', { userData: { source: { added: { generated: wall, surfacePaint } } } });
roots.set('removed', { userData: { deleted: true, source: { added: { generated: wall } } } });
assert.equal(wiring.entryOf('cart-wreck'), null);
assert.equal(cards.named('paint'), 1);
assert.equal(cards.named('paint', ['cart', 'cart-wreck']), 3);
assert.equal(cards.named('soot', ['lamp']), 1);
assert.equal(cards.named('absent', []), 0);
// (a placed model whose record is not read yet is counted by its own id alone, until it is)
placed('p5', 'barrel');
RECORDS.barrel = { id: 'barrel', name: 'Barrel', breaks: { hitPoints: 5, wreck: { asset: 'cart-wreck', revision: 1 } } };
assert.equal(wiring.usesHere('cart-wreck'), 2);
await wiring.readModels(['barrel']);
assert.equal(wiring.usesHere('cart-wreck'), 3);

// A model's template takes its donor's cutout flag: the Build's copy keeps the donor's component, cloned with it, so a
// floor lists it on its lowest floor cut down to its highest, as the game cuts it (KB-202); a plain donor, none.
const piece = (actor, more = {}) => ({ actor, layer: 'base', sourcePackage: 'MAP', actorClass: 'XComLevelActor', mesh: `${actor}_mesh`,
                                       component: `${actor}.StaticMeshComponent_0`, lightmap: true, ...more });
setData({ materials: {}, textures: {}, meshes: {}, name: 'MAP', objects: [piece('Plate'), piece('Grille', { cutout: true })] });
const hinted = actor => wiring.modelSource({ generated: { kind: 'model', version: 1, model: { asset: 'unread', revision: 1 } },
                                            from: { package: 'MAP', level: 'base', actor } });
assert.deepEqual([hinted('Grille').actor, hinted('Grille').cutout], ['Grille', true]);
assert.deepEqual([hinted('Plate').actor, hinted('Plate').cutout], ['Plate', false]);
console.log('model_wiring_test: ok');
