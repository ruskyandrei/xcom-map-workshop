// A made wall's trims and body apart from its faces in the panel (wall_body.js; stage M3b): the Fragments choice set and
// taken out, a look's side chosen for a face's trims in the record's spelling, a face's trims set (None taking their
// material with them, another value keeping it), the card the picker opens on, a Trims line's words.
// Run: node tools/viewer/tests/wall_body_test.mjs
import assert from 'node:assert/strict';
import { FRAGMENT_CHOICES, FRAGMENTS, fragmentsOf, trimsCard, trimsValue, trimsWords, withFragments, withTrims } from '../web/wall_body.js';
import { faceTrims, zoneOf } from '../web/made_materials.js';

const OWN = { mesh: 'Kit.Meshes.Wall_FRACTURED', measure: 1 }, OTHER = { mesh: 'Other.Meshes.Wall_FRACTURED', measure: 1 };
const wall = (more = {}) => ({ free: 1, x0: 0, x1: 384, y0: -8, y1: 8, z0: -16, z1: 384, tall: 'repeat', openings: [], seed: 2, look: OWN, ...more });
const g = n => ({ kind: 'fracWall', version: 5, wall: n });
const BRICK = { material: { game: 'Brick.Materials.Brick_Brown' } };

// ---- fragments
assert.deepEqual(FRAGMENT_CHOICES.map(c => c.value), [null, ...FRAGMENTS]);
assert.equal(withFragments(g(wall()), 'smaller').generated.wall.fragments, 'smaller');
assert.equal('fragments' in withFragments(g(wall({ fragments: 'larger' })), null).generated.wall, false);
assert.equal(withFragments(g(wall()), 'tiny').problem.code, 'fragments');
assert.equal(withFragments({ kind: 'fracSlab', slab: {} }, 'smaller').problem.code, 'kind');
assert.equal(fragmentsOf(wall({ fragments: 'larger' })), 'larger');
assert.equal(fragmentsOf(wall({ fragments: 'odd' })), null);
assert.equal(fragmentsOf(wall()), null);

// ---- a face's trims
assert.equal(trimsValue(wall(), { donor: OWN }, 'B'), 'B');
assert.deepEqual(trimsValue(wall(), { donor: { ...OTHER, recipe: {} } }, 'A'), { look: OTHER, side: 'A' });
let n = withTrims(wall({ sides: { A: { trim: BRICK } } }), 'A', { look: OTHER, side: 'B' }, 5);
assert.deepEqual(n.sides, { A: { trims: { look: OTHER, side: 'B' }, trim: BRICK } });
// (None takes the trims' material too: it has nothing to go on)
n = withTrims(n, 'A', 'none', 5);
assert.deepEqual(n.sides, { A: { trims: 'none' } });
assert.equal(zoneOf(g(n), 'A.trim'), null);
// (as the look: the entry gone where it held nothing else; what the face shows kept)
assert.equal('sides' in withTrims(n, 'A', null, 5), false);
n = withTrims(wall({ sides: { B: 'A' } }), 'B', 'none', 5);
assert.deepEqual(n.sides, { B: { base: 'A', trims: 'none' } });
assert.deepEqual(withTrims(n, 'B', null, 5).sides, { B: 'A' });
assert.equal(faceTrims(n.sides, 'B'), 'none');
// (a value the record can't take leaves the numbers as they are)
const before = wall();
assert.equal(withTrims(before, 'A', 'flat', 5), before);

// ---- the picker's card and a line's words
assert.deepEqual(trimsCard(wall(), 'A', null), { mesh: OWN.mesh, side: 'A' });
assert.deepEqual(trimsCard(wall({ sides: { B: { look: OTHER, side: 'A' } } }), 'B', null), { mesh: OTHER.mesh, side: 'A' });
assert.deepEqual(trimsCard(wall(), 'B', { look: OTHER, side: 'B' }), { mesh: OTHER.mesh, side: 'B' });
assert.deepEqual(trimsCard(wall(), 'B', 'A'), { mesh: OWN.mesh, side: 'A' });
const names = mesh => (mesh === OTHER.mesh ? 'Other wall' : null);
assert.deepEqual(trimsWords({ trims: 'look' }, names, 'Kit wall').name, 'As the look');
assert.deepEqual(trimsWords({ trims: 'none' }, names, 'Kit wall').name, 'None');
assert.deepEqual(trimsWords({ trims: 'other', shape: { look: OTHER, side: 'B' } }, names, 'Kit wall'), { name: 'Other wall', words: "side B's trims" });
assert.deepEqual(trimsWords({ trims: 'other', shape: 'A' }, names, 'Kit wall'), { name: 'Kit wall', words: "side A's trims" });

console.log('wall_body_test: ok');
