// Projects' records with piece flags (project.js, schema 2; piece flags plan): a flags-only override with no pose, flags
// with a pose, an added copy's flags; strict booleans of known roles only; never on a light, a cover block or a recipe;
// sorted and keyed with the rest, so an edit of flags alone makes the project unsaved.
// Run: node tools/viewer/tests/project_flags_test.mjs
import assert from 'node:assert/strict';
import { SCHEMA_VERSION, sizeOrNull, sortState, stateKey, validAdded, validOverride, validSize } from '../web/project.js';

assert.equal(SCHEMA_VERSION, 18);      // 3: effects' and sounds' records (project_effects_test.mjs); 4: the spawns plan's
const target = { package: 'URB_Bar', level: 'base', actor: 'TheWorld.PersistentLevel.XComLevelActor_9' };
const pose = { location: [1, 2, 3], rotation: [0, 16384, 0] };

// overrides
assert.ok(validOverride({ target, flags: { walking: false } }));
assert.ok(validOverride({ target, ...pose, flags: { cover: false, mouse: true } }));
assert.ok(validOverride({ target, ...pose }));
assert.ok(validOverride({ target, deleted: true }));
for (const flags of [{}, { walking: 0 }, { walking: 'no' }, { ethereal: true }, [], null, { cover: null }])
  assert.ok(!validOverride({ target, flags }), JSON.stringify(flags));
assert.ok(!validOverride({ target }), 'no pose, no flags, not deleted');
assert.ok(!validOverride({ target, location: [1, 2, 3], flags: { walking: false } }), 'half a pose');
assert.ok(!validOverride({ target, flags: { walking: false }, light: { brightness: 2 } }), 'a light has no flags');

// added pieces
const copy = { id: 'e1', actor: 'TheWorld.PersistentLevel.XComLevelActor_9_copy1', from: target, components: [`${target.actor}.StaticMeshComponent_0`], ...pose };
assert.ok(validAdded({ ...copy, flags: { floor: false } }));
assert.ok(!validAdded({ ...copy, flags: { floor: 'off' } }));
const cover = { id: 'e2', actor: 'TheWorld.PersistentLevel.CoverBlock_copy2', template: { kind: 'cover', version: 2 }, cover: { type: 'high', size: [96, 96], heights: [-12, 96] }, ...pose };
assert.ok(validAdded(cover));
assert.ok(!validAdded({ ...cover, flags: { walking: false } }), 'a cover block\'s cover is its own');
// an invisible ladder (schema 15, the invisible ladder plan): its recipe and { type, height }, nothing of a piece's
const ladder = { id: 'e4', actor: 'TheWorld.PersistentLevel.InvisibleLadder_copy4', template: { kind: 'ladder', version: 1 }, ladder: { type: 'lift', height: 192 }, ...pose };
assert.ok(validAdded(ladder));
for (const bad of [{ flags: { walking: false } }, { sizeBy: [1, 1, 2] }, { state: 'damaged' }, { hidesWithFloor: true },
                   { cover: { type: 'high', size: [96, 96] } }, { from: target }, { light: { brightness: 1 } }, { prefab: 'copy1:x' },
                   { ladder: { type: 'rope', height: 192 } }, { ladder: { type: 'ladder', height: 0 } }, { ladder: { type: 'ladder', height: 4096 } },
                   { ladder: { type: 'ladder', height: 192, sizeBy: [1, 1, 1] } }, { template: { kind: 'ladder', version: 1, extra: 1 } }])
  assert.ok(!validAdded({ ...ladder, ...bad }), JSON.stringify(bad));
assert.ok(!validAdded({ ...copy, ladder: { type: 'ladder', height: 192 } }), 'a copy of a piece has no ladder values');
assert.ok(!validAdded({ ...cover, ladder: { type: 'ladder', height: 192 } }), 'nor a cover block');
const spot = { id: 'e3', actor: 'TheWorld.PersistentLevel.SpotLight_copy3', template: { kind: 'spot', version: 1 }, light: { brightness: 1 }, ...pose };
assert.ok(!validAdded({ ...spot, flags: { mouse: false } }));

// listed with its building's floor (F-148, schema 11): true alone with no pose, with a pose, or on an added copy;
// never another value, on a light, a cover block or a recipe light
assert.ok(validOverride({ target, hidesWithFloor: true }));
assert.ok(validOverride({ target, ...pose, hidesWithFloor: true }));
assert.ok(validOverride({ target, flags: { walking: false }, hidesWithFloor: true }));
for (const bad of [false, 1, 'yes', null]) assert.ok(!validOverride({ target, hidesWithFloor: bad }), JSON.stringify(bad));
assert.ok(!validOverride({ target, hidesWithFloor: true, light: { brightness: 2 } }));
assert.ok(validAdded({ ...copy, hidesWithFloor: true }));
assert.ok(!validAdded({ ...copy, hidesWithFloor: false }));
assert.ok(!validAdded({ ...cover, hidesWithFloor: true }), "a cover block is on no floor's list");
assert.ok(!validAdded({ ...spot, hidesWithFloor: true }));

// blasts (custom geometry editing plan, E6): one of the map's fracturing pieces broken where it stands (blasts alone,
// or with flags), moved, or an added copy of one; never on a light, a cover block, a made piece or with a half pose
const blasts = [{ at: [0, 0, 60], radius: 96 }];
assert.ok(validOverride({ target, blasts }));
assert.ok(validOverride({ target, blasts, flags: { cover: false } }));
assert.ok(validOverride({ target, ...pose, blasts }));
for (const bad of [[], [{ at: [0, 0], radius: 96 }], [{ at: [0, 0, 0] }], [{ at: [0, 0, 0], radius: 96, more: 1 }], 'x', null])
  assert.ok(!validOverride({ target, blasts: bad }), JSON.stringify(bad));
assert.ok(!validOverride({ target, location: [1, 2, 3], blasts }), 'half a pose');
assert.ok(!validOverride({ target, blasts, light: { brightness: 2 } }), 'a light has no blasts');
assert.ok(validAdded({ ...copy, blasts }));
assert.ok(!validAdded({ ...copy, blasts: [] }));
assert.ok(!validAdded({ ...cover, blasts }), 'a cover block does not break so');
assert.ok(!validAdded({ ...copy, generated: { kind: 'fracWall', version: 1, wall: {} }, blasts }), 'a made piece keeps its blasts in its request');
assert.notEqual(stateKey(sortState(base0())), stateKey(sortState({ overrides: [{ target, blasts }], added: [] })));
// breaksFurther (F-139): true, and only with blasts
assert.ok(validOverride({ target, blasts, breaksFurther: true }));
assert.ok(validAdded({ ...copy, blasts, breaksFurther: true }));
for (const bad of [false, 'yes', 1]) {
  assert.ok(!validOverride({ target, blasts, breaksFurther: bad }), JSON.stringify(bad));
  assert.ok(!validAdded({ ...copy, blasts, breaksFurther: bad }), JSON.stringify(bad));
}
assert.ok(!validOverride({ target, ...pose, breaksFurther: true }), 'breaksFurther goes with blasts');
assert.ok(!validAdded({ ...copy, breaksFurther: true }), 'breaksFurther goes with blasts');

// (schema 12, the broken props plan) a prop built already broken: a state alone, with flags or a pose, never with a
// light, blasts or made numbers, one of two words
assert.ok(validOverride({ target, state: 'destroyed' }));
assert.ok(validOverride({ target, state: 'damaged', flags: { cover: false } }));
assert.ok(validOverride({ target, ...pose, state: 'damaged' }));
assert.ok(validAdded({ ...copy, state: 'destroyed' }));
for (const bad of ['burning', true, 1, null]) {
  assert.ok(!validOverride({ target, state: bad }), JSON.stringify(bad));
  assert.ok(!validAdded({ ...copy, state: bad }), JSON.stringify(bad));
}
assert.ok(!validOverride({ target, state: 'damaged', blasts }), "a state is a prop's, blasts a fracturing piece's");
assert.ok(!validAdded({ ...copy, state: 'damaged', generated: { kind: 'fracWall' } }), 'a made piece has no state');

// sorted and keyed: flags alone change the project's content
function base0() { return { overrides: [], added: [] }; }
// a piece sized or mirrored (schema 14, the size tool plan): on an override alone, with a pose, flags or a state, and on
// a copy of a piece; never zero on an axis, never with a light, box, cover block or made numbers; sizeOrNull tidies
{
  assert.ok(validOverride({ target, sizeBy: [1.5, -1, 0.5] }), 'a size alone: the piece where the map has it');
  assert.ok(validOverride({ target, ...pose, sizeBy: [2, 2, 2], flags: { cover: false }, state: 'damaged' }));
  for (const bad of [[1, 0, 1], [1, 1], [1, 1, NaN], 'big'])
    assert.ok(!validOverride({ target, sizeBy: bad }), JSON.stringify(bad));
  assert.ok(!validOverride({ target, deleted: true, sizeBy: [2, 2, 2] }));
  assert.ok(!validOverride({ target, light: { brightness: 2 }, sizeBy: [2, 2, 2] }));
  assert.ok(validAdded({ ...copy, sizeBy: [-1, 1, 1] }));
  assert.ok(!validAdded({ ...copy, sizeBy: [0, 1, 1] }));
  assert.ok(!validAdded({ ...copy, generated: { kind: 'fracWall' }, sizeBy: [2, 1, 1] }), 'a made piece keeps sizes of its own');
  assert.ok(!validAdded({ id: 'e2', actor: 'CoverBlock_copy3', template: { kind: 'cover', version: 2 }, cover: { type: 'low', size: [96, 96] }, ...pose, sizeBy: [2, 1, 1] }));
  assert.deepEqual(sizeOrNull([1.5, -1, 1 / 3]), [1.5, -1, 0.333333]);
  for (const none of [[1, 1, 1], [1.0000001, 1, 1], [1, 0, 1], null, undefined, [1e-9, 1, 1]]) assert.equal(sizeOrNull(none), null, JSON.stringify(none));
  assert.ok(validSize([1, 1, 1]) && !validSize([1, 1, 0]));
  // zero at the precision it is saved to is no size, as the compiler's valid_size has it: the record is refused whole
  assert.ok(!validSize([0.0000001, 2, 1]) && validSize([0.000001, 2, 1]));
  assert.ok(!validOverride({ target: { package: 'URB_Bar', level: 'base', actor: 'TheWorld.PersistentLevel.XComLevelActor_2' }, sizeBy: [0.0000001, 2, 1] }));
}

const base = base0();
const flagged = { overrides: [{ target, flags: { walking: false } }], added: [] };
assert.notEqual(stateKey(sortState(base)), stateKey(sortState(flagged)));
assert.deepEqual(sortState(flagged).overrides, flagged.overrides);
console.log('project records with flags: ok');
