// The page's side of tests/added_floor_cases.json: web/ladders.js addedFloors, with the map's fully occupied tiles
// (fullTiles, export 51; F-71), gives each case's floors, as tools/editor/floor_edits.py added_floors does
// (test_compiler.py), so the ladder chip and the compiler's ladder check count the same floor.
// Run: node tools/viewer/tests/added_floors_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { addedFloors, fullTiles } from '../web/ladders.js';

const { cases } = JSON.parse(readFileSync(new URL('./added_floor_cases.json', import.meta.url), 'utf8'));
assert.ok(cases.length >= 4);
const sorted = set => [...set].map(t => t.split(',').map(Number)).sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
for (const c of cases) {
  const full = fullTiles({ fullTiles: c.fullTiles });
  assert.equal(full === null, c.fullTiles === null, c.why);
  assert.deepEqual(sorted(addedFloors(c.boxes, c.origin, c.dimensions, full)), c.floors, c.why);
}
// the runs: both ends of a run full, an export before 51 none known
assert.deepEqual(sorted(fullTiles({ fullTiles: [[1, 2, 3, 5], [0, 0, 0, 0]] })), [[0, 0, 0], [1, 2, 3], [1, 2, 4], [1, 2, 5]]);
assert.equal(fullTiles({ floorTiles: [] }), null);
assert.equal(fullTiles(undefined), null);
console.log(`added_floors_test: ok (${cases.length} cases)`);
