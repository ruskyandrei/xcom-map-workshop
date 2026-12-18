// The asset view's pure rules (web/asset_view_rules.js): the drawn mesh's transform for an edited size and pivot, the
// box it stands in, the explicit pivot commands (exact, never rounded to a step), the pivot after a move on it, a size
// handle's drag kept from 0.01 to 100, the changes Save sends, the roles and their flags.
// Run: node tools/viewer/tests/asset_view_test.mjs
import assert from 'node:assert/strict';
import { changesOf, collisionLine, collisionShort, dirtyOf, editOf, factorLine, fileBox, flagsWith, liveBox, liveTransform, pivotCommand,
         pivotLine, pivotMoved, rolesLine, rolesOf, sizeDragged, sizeLine } from '../web/asset_view_rules.js';

// a model saved at size 2 with its pivot at (10, 0, 5): its mesh's box as the server gives it
const record = { name: 'Crate', tags: ['Prop'], size: 2, pivot: [10, 0, 5], collision: { mode: 'hulls' }, light: { density: 0.2 }, flags: null,
                 facts: { box: [-20, 0, -10, 172, 96, 118] } };
const edit = editOf(record);
assert.deepEqual(liveTransform(record, edit), { k: 1, move: [0, 0, 0] });
assert.deepEqual(liveBox(record, edit), record.facts.box);
// at size 1 about the file's origin: the box halved and moved back by the pivot
assert.deepEqual(fileBox(record), [0, 0, 0, 96, 48, 64]);
// the edit at size 4, the pivot at the origin: twice as large, moved by s · p0
const bigger = { ...edit, size: 4, pivot: [0, 0, 0] };
assert.deepEqual(liveTransform(record, bigger), { k: 2, move: [40, 0, 20] });
assert.deepEqual(liveBox(record, bigger), [0, 0, 0, 384, 192, 256]);
assert.equal(sizeLine(record, bigger), '4 × 2 tiles, 1.3 storeys');
assert.equal(factorLine(1), 'at the file\'s own size');
assert.equal(factorLine(1.25), '1.25 × the file\'s size');

// the explicit commands: exact
assert.deepEqual(pivotCommand(record, edit, 'ground'), [10, 0, 0]);
assert.deepEqual(pivotCommand(record, edit, 'corner'), [0, 0, 5]);
assert.deepEqual(pivotCommand(record, edit, 'centre'), [48, 24, 5]);
assert.deepEqual(pivotCommand(record, edit, 'edge'), [48, 0, 5]);
assert.deepEqual(pivotCommand(record, edit, 'origin'), [0, 0, 0]);
assert.equal(pivotLine(record, { ...edit, pivot: [48, 24, 0] }), 'At the middle of its foot, on its lowest point');
assert.equal(pivotLine(record, { ...edit, pivot: [0, 0, 0] }), 'At its box\'s corner, on its lowest point');
// a move of the model on its pivot by 24 units across at size 2: the pivot goes 12 the other way
assert.deepEqual(pivotMoved(edit, [24, 0, 0]), [-2, 0, 5]);
// a fractional move (Snap off) is kept as it is
assert.deepEqual(pivotMoved(edit, [3.5, 0, 0]), [8.25, 0, 5]);

// a size handle's drag: the factor of the lengths, kept in 0.01 to 100
assert.equal(sizeDragged(2, 100, 150), 3);
assert.equal(sizeDragged(2, 100, 0.01), 0.01);
assert.equal(sizeDragged(50, 10, 1000), 100);
assert.equal(sizeDragged(1, 96, 97), 1.01042);

// the changes Save sends: only those edited
assert.deepEqual(changesOf(editOf(record), edit), {});
assert.equal(dirtyOf(editOf(record), edit), false);
assert.deepEqual(changesOf(editOf(record), { ...edit, size: 3, pivot: [0, 0, 0] }), { size: 3, pivot: [0, 0, 0] });
assert.deepEqual(changesOf(editOf(record), { ...edit, flags: {} }), {});
assert.deepEqual(changesOf(editOf({ ...record, flags: { cover: false } }), { ...edit, flags: null }), { flags: null });

// the roles: a structure's, scenery's with no collision, the asset's flags over them
const defaults = { structure: { walking: true, cover: true, sight: true, floor: false, mouse: true },
                   scenery: { walking: false, cover: false, sight: false, floor: false, mouse: true } };
assert.deepEqual(rolesOf(defaults, edit), defaults.structure);
assert.deepEqual(rolesOf(defaults, { ...edit, collision: { mode: 'none' } }), defaults.scenery);
assert.deepEqual(flagsWith(defaults, edit, 'cover', false), { cover: false });
assert.equal(flagsWith(defaults, { ...edit, flags: { cover: false } }, 'cover', true), null);
assert.equal(rolesLine(defaults.structure), 'blocks walking and sight · gives cover · no floor');
assert.equal(collisionLine('none', []), 'None: units walk through it, and it gives no cover');
assert.equal(collisionLine('hulls', [[], []]), '2 solids: a hull round each of its parts');
assert.equal(collisionLine('boxes', [[]], 48), '1 solid: boxes filled in cells of 48 units');
assert.equal(collisionShort('boxes', [[], []], 24), 'Boxes of 24 · 2 solids');
// a cell kept in the edit and sent when changed
const boxed = editOf({ ...record, collision: { mode: 'boxes', cell: 24 } });
assert.deepEqual(boxed.collision, { mode: 'boxes', cell: 24 });
assert.deepEqual(changesOf(boxed, { ...boxed, collision: { mode: 'boxes', cell: 12 } }), { collision: { mode: 'boxes', cell: 12 } });
console.log('asset_view: ok');
