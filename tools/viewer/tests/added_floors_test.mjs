// The page's side of tests/added_floor_cases.json: web/ladders.js addedFloors, with the map's fully occupied tiles
// (fullTiles, export 51; F-71), gives each case's floors, as tools/editor/floor_edits.py added_floors does
// (test_compiler.py), so the ladder chip and the compiler's ladder check count the same floor.
// Run: node tools/viewer/tests/added_floors_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { addedFloors, deckFloors, floorSnapshot, floorTops, fullTiles, ladderEnds } from '../web/ladders.js';

const { cases } = JSON.parse(readFileSync(new URL('./added_floor_cases.json', import.meta.url), 'utf8'));
assert.ok(cases.length >= 4);
const sorted = set => [...set].map(t => t.split(',').map(Number)).sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
for (const c of cases) {
  const full = fullTiles({ fullTiles: c.fullTiles });
  assert.equal(full === null, c.fullTiles === null, c.why);
  const pieces = c.boxes.map((box, i) => ({ box, ...c.facts?.[i] }));
  assert.deepEqual(sorted(floorTops(pieces, c.origin, c.dimensions, full).keys()), c.floors, c.why);
  if (!c.facts) assert.deepEqual(sorted(addedFloors(c.boxes, c.origin, c.dimensions, full)), c.floors, c.why);
}
// Keep real slope information, remove lost sources and clip a crop. An overlapping estimate
// contributes only once. A blank map's new eastern strip is ground even with no export rows.
const grid = { origin: [0, 0, 0], dimensions: [3, 1, 12] };
const slope = { tile: [0, 0, 1], actor: 'slope', location: [47, 47, 67], normal: [0.1, 0, 0.99] };
const rows = [slope, { tile: [1, 0, 0], actor: 'gone' }, { tile: [3, 0, 0] }];
const tops = [{ box: [0, 96, 0, 96, 66, 67] }, { box: [0, 96, 0, 96, 383, 385] }];
const now = floorSnapshot(grid, rows, new Set(['gone']), tops, null, [2, 1, 12]);
assert.deepEqual(sorted(now.base), [[0, 0, 1]]);
assert.deepEqual(sorted(now.floors), [[0, 0, 1], [0, 0, 6], [2, 0, 0]]);
assert.deepEqual(now.rows[0], slope);
assert.deepEqual(now.rows[1], { tile: [0, 0, 6], location: [48, 48, 385], normal: [0, 0, 1] });
assert.equal(floorSnapshot(grid, [], new Set(), [], null).rows.length, 0);
// The top and foot of test_compiler_model.LeggedDecks. A 45 degree turn still puts this
// 192-unit plate on its four central tiles. The enclosing box alone is too tall to count.
const bar = { origin: [-2784, -1920, 0], dimensions: [52, 39, 12] }, corner = [-2785, -1921, -1];
const plate = { box: [1304, 1576, -40, 232],
  spanAt: (x, y) => Math.abs(x - 1440) + Math.abs(y - 96) <= 96 * Math.SQRT2
    ? { top: 196, bottom: 180, walkable: true } : null };
const deck = deckFloors(bar, corner, [plate]);
const climb = pieces => {
  const at = floorSnapshot(bar, [{ tile: [42, 20, 0] }], new Set(), pieces, null);
  return ladderEnds([1300, 0, 16], [0, 0, 0], 224, corner, at.floors).linkedTop;
};
assert.equal(deck.length, 4);
assert.deepEqual(climb(deck), [43, 20, 3]);
assert.equal(climb([{ box: [1304, 1576, -40, 232, 16, 196] }]), null);
const ceiling = { box: [1340, 1440, 0, 96], spanAt: () => ({ bottom: 275, top: 286, walkable: false }) };
assert.equal(climb(deckFloors(bar, corner, [plate, ceiling])), null);
// the runs: both ends of a run full, an export before 51 none known
assert.deepEqual(sorted(fullTiles({ fullTiles: [[1, 2, 3, 5], [0, 0, 0, 0]] })), [[0, 0, 0], [1, 2, 3], [1, 2, 4], [1, 2, 5]]);
assert.equal(fullTiles({ floorTiles: [] }), null);
assert.equal(fullTiles(undefined), null);
console.log(`added_floors_test: ok (${cases.length} cases)`);
