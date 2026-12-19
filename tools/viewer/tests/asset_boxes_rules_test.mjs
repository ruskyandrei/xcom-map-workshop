// A model's own collision boxes' pure rules (web/asset_boxes_rules.js; the asset library's stage C1): a box on the
// stage at the edit's size and pivot, a move, a turn and a size of a face made into the box the record keeps (in the
// model's own frame, nothing rounded), the opposite face staying, a typed number, a new box a tile across at the
// model's middle, a copy beside one, and the lines.
// Run: node tools/viewer/tests/asset_boxes_rules_test.mjs
import assert from 'node:assert/strict';
import { besideBox, boxWords, boxesLine, faces, fieldsOf, movedBox, newBox, onStage, sizedBox, tidyBox, turnWithin, turnedBox, typedBox,
         withBoxes, MOST } from '../web/asset_boxes_rules.js';

const near = (a, b, what) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < 1e-9, `${what}: ${a} against ${b}`));
const box = { centre: [64, 64, 32], size: [40, 20, 64] };
const atOne = { size: 1, pivot: [0, 0, 0] }, atTwo = { size: 2, pivot: [64, 64, 0] };

// on the stage: (centre − pivot) · size, sides · size
assert.deepEqual(onStage(box, atOne), { centre: [64, 64, 32], size: [40, 20, 64], turn: 0 });
assert.deepEqual(onStage(box, atTwo), { centre: [0, 0, 64], size: [80, 40, 128], turn: 0 });

// a move on the stage of 10 units at size 2 is 5 in the model's frame; a fractional one kept as it is
assert.deepEqual(movedBox(box, [10, 0, 0], atTwo).centre, [69, 64, 32]);
assert.deepEqual(movedBox(box, [0.25, -3.5, 0], atOne).centre, [64.25, 60.5, 32]);
// a turn: degrees added, kept within (−180, 180], none left out
assert.equal(turnedBox(box, 30).turn, 30);
assert.equal(turnedBox({ ...box, turn: 170 }, 30).turn, -160);
assert.equal(turnedBox({ ...box, turn: 90 }, -90).turn, undefined);
assert.equal(turnWithin(-180), 180);
assert.equal(turnWithin(12.345), 12.345);
assert.deepEqual(tidyBox({ ...box, turn: 360 }), box);

// a size: the face dragged, the opposite one staying where it is
const wider = sizedBox(box, 0, 1, 60, atOne);
assert.deepEqual(wider, { centre: [74, 64, 32], size: [60, 20, 64] });
assert.equal(wider.centre[0] - wider.size[0] / 2, box.centre[0] - box.size[0] / 2);
const lower = sizedBox(box, 2, -1, 100, atTwo);      // (100 on the stage at size 2 is 50: the top stays at 64)
assert.deepEqual(lower, { centre: [64, 64, 39], size: [40, 20, 50] });
// turned a quarter: its own x lies along +Y, so its +x face grows that way
const quarter = sizedBox({ ...box, turn: 90 }, 0, 1, 60, atOne);
near(quarter.centre, [64, 74, 32], 'a turned box sized along its own x');
// never below the least side the store takes
assert.equal(sizedBox(box, 1, 1, -5, atOne).size[1], 0.1);

// the six faces' handles: on each face's middle, pointing out, the stage's lengths
const f = faces(box, atTwo);
assert.equal(f.length, 6);
const xPlus = f.find(x => x.key === 'x+');
assert.deepEqual(xPlus.at, [40, 0, 64]);
assert.deepEqual(xPlus.dir, [1, 0, 0]);
assert.equal(xPlus.length, 80);
const zMinus = f.find(x => x.key === 'z-');
assert.deepEqual(zMinus.at, [0, 0, 0]);
assert.deepEqual(zMinus.dir, [0, 0, -1]);

// the fields: the stage's numbers; a typed one made into the model's frame, as typed
assert.deepEqual(fieldsOf(box, atTwo), { x: 0, y: 0, z: 64, w: 80, d: 40, h: 128, turn: 0 });
assert.deepEqual(typedBox(box, 'x', 10, atTwo).centre, [69, 64, 32]);
assert.deepEqual(typedBox(box, 'h', 33.3, atOne).size, [40, 20, 33.3]);
assert.deepEqual(typedBox(box, 'd', 0, atOne).size, [40, 0.1, 64]);
assert.equal(typedBox(box, 'turn', 37.5, atOne).turn, 37.5);
assert.equal(typedBox(box, 'turn', 0, atOne).turn, undefined);

// a new box: a tile across on the stage at the middle of the model's box (at size one about the file's origin)
assert.deepEqual(newBox([0, 0, 0, 128, 64, 96], atOne), { centre: [64, 32, 48], size: [96, 96, 96] });
assert.deepEqual(newBox([0, 0, 0, 128, 64, 96], atTwo).size, [48, 48, 48]);
// a copy beside it along its own x
assert.deepEqual(besideBox(box).centre, [104, 64, 32]);
near(besideBox({ ...box, turn: 90 }).centre, [64, 104, 32], 'a turned box copied beside it');

// the lines
assert.match(boxesLine([]), /^No boxes yet: Add box/);
assert.equal(boxesLine([box, { ...box, turn: 30 }, { ...box, turn: 90 }]), '3 boxes of your own, 1 turned off its axes (built as a hull)');
assert.equal(boxWords({ ...box, turn: 30 }, 0, atTwo), 'Box 1: 80 × 40 × 128, turned 30°');
assert.deepEqual(withBoxes({ size: 1, collision: { mode: 'hulls', cell: 48 } }, [{ ...box, turn: 0 }]),
                 { size: 1, collision: { mode: 'own', cell: 48, boxes: [box] } });
assert.equal(MOST, 256);
console.log('asset_boxes_rules: ok');
