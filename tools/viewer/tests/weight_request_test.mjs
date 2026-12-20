// What the Build options window asks the weight forecast of (web/weight_request.js, KB-194): the records the forecast
// weighs as the project keeps them (their own ids, the Build's placement ids; a placement built broken's state), the
// map it is built on, and whether there is anything of the user's assets to weigh (a model, or a made piece naming a
// material from pictures).
// Run: node tools/viewer/tests/weight_request_test.mjs
import assert from 'node:assert/strict';
import { weighs, weightDocument } from '../web/weight_request.js';

const model = (id, extra = {}) => ({ id, actor: `Model_${id}`, from: { package: 'URB_Bar', level: 'base', actor: 'TheWorld.PersistentLevel.A' },
                                     components: ['C'], location: [0, 0, 0], rotation: [0, 0, 0],
                                     generated: { kind: 'model', version: 1, model: { asset: 'crate', revision: 1 } }, ...extra });
const wall = (material, id = 'w1') => ({ id, actor: `Wall_${id}`, generated: { kind: 'fracWall', version: 5,
  wall: { free: 1, length: 192, height: 288, sides: { A: { surface: { material } } } } } });
const copy = { id: 'c1', actor: 'Copy_c1', from: { package: 'URB_Bar', level: 'base', actor: 'TheWorld.PersistentLevel.B' }, components: ['C'] };

// the records it weighs, each with its own id and its state; the rest left out; the map it is built on
const doc = weightDocument([model('p1'), model('p2', { state: 'destroyed' }), copy, wall({ asset: 'limewash', revision: 1 })], 'URB_Bar');
assert.deepEqual(doc.added.map(r => [r.id, r.generated.kind, r.state ?? null]), [['p1', 'model', null], ['p2', 'model', 'destroyed'], ['w1', 'fracWall', null]]);
assert.deepEqual(doc.source, { map: 'URB_Bar' });
assert.deepEqual(Object.keys(doc.added[0]).sort(), ['generated', 'id']);
assert.equal(weighs(doc), true);
// a project with only a material from pictures on a made piece: weighed (it had been no forecast at all)
const pictured = weightDocument([copy, wall({ asset: 'limewash', revision: 1 })], 'URB_Bar');
assert.equal(weighs(pictured), true);
// a made piece in a game material, and copies: nothing of the user's assets to weigh
assert.equal(weighs(weightDocument([copy, wall({ game: 'Pkg.Group.Brick' })], 'URB_Bar')), false);
assert.equal(weighs(weightDocument([], 'URB_Bar')), false);
// a prefab's pieces, on no map
const prefab = weightDocument([model('p1')], null, 'pieces');
assert.deepEqual(Object.keys(prefab), ['pieces']);
assert.equal(weighs(prefab), true);
// A starter assignment has no added piece. Keep only the recipe, binding and live stage dimensions.
const state = { schemaVersion: 26, source: { map: 'Blank', package: 'Blank.upk', sha256: 'a'.repeat(64) },
  blankBase: { version: 2, grid: [14, 16, 8] }, stage: { grid: [20, 16, 8] }, starterSurface: { sourceSha256: 'a'.repeat(64) } };
const starter = weightDocument([], state.source.map, 'added', { ...state, unrelated: 'omit' });
assert.deepEqual(starter, { ...state, added: [] });
assert.equal(weighs(starter), true);
assert.equal(weighs(weightDocument([], null, 'pieces', state)), false);
assert.equal(weighs(weightDocument([], 'Blank', 'added', { ...state, starterSurface: null })), false);
// Painted floor eligibility also checks its donor actor and exact mesh component.
const floor = { ...copy, generated: { kind: 'fracSlab' }, surfacePaint: { version: 1, surfaces: [] } };
const weighed = weightDocument([floor], 'Test').added[0];
assert.deepEqual(weighed.from, floor.from);
assert.deepEqual(weighed.components, floor.components);
console.log('weight_request: ok');
