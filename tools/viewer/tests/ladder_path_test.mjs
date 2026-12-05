// Invisible ladders on the page (web/ladder_path.js; the invisible ladder plan, stage L3): a record taken or refused as
// the compiler takes it (ladder_edits.py), where one from the Add panel stands in its tile, its height moved by its top
// handle or typed in the snap setting's steps and held from one storey to the most, its ends and storeys on the shared
// cases (ladder_cases.json's paths, as the compiler counts them), its words, and its marker's lines.
// Run: node tools/viewer/tests/ladder_path_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { LADDER_KIND, LADDER_LEAST, LADDER_MAX, LADDER_TYPES, LADDER_VERSION, LADDER_VERSIONS, TYPE_NAMES, climbStoreys,
         heightHint, heightWords, ladderGameWords, ladderName, ladderStart, markerBox, markerLines, pathEnds, resizedHeight,
         storeyWords, tileMiddle, typedHeight, typeWords, validLadder } from '../web/ladder_path.js';

// ---- the record, as ladder_edits.py takes it
assert.equal(LADDER_KIND, 'ladder');
assert.deepEqual([...LADDER_VERSIONS], [1]);
assert.equal(LADDER_VERSION, 1);
assert.deepEqual([...LADDER_TYPES], ['ladder', 'pipe', 'lift']);
assert.deepEqual(Object.keys(TYPE_NAMES), [...LADDER_TYPES]);
assert.deepEqual(ladderStart(), { type: 'ladder', height: 192 });
assert.ok(validLadder(ladderStart()));
for (const type of LADDER_TYPES) assert.ok(validLadder({ type, height: 300.5 }), type);
assert.ok(validLadder({ type: 'pipe', height: 40 }), 'under a storey: the compiler warns, it takes it');
assert.ok(validLadder({ type: 'lift', height: LADDER_MAX }));
for (const bad of [null, [], 'ladder', {}, { type: 'ladder' }, { height: 192 }, { type: 'rope', height: 192 },
                   { type: 'ladder', height: 0 }, { type: 'ladder', height: -64 }, { type: 'ladder', height: LADDER_MAX + 1 },
                   { type: 'ladder', height: '192' }, { type: 'ladder', height: Infinity }, { type: 'ladder', height: NaN },
                   { type: 'ladder', height: 192, sizeBy: [1, 1, 2] }])
  assert.equal(validLadder(bad), false, JSON.stringify(bad));

// ---- where a new one stands: the middle of the tile under the pointer, the tiles counted from the grid's corner
assert.deepEqual(tileMiddle([10, 10], [0, 0]), [48, 48]);
assert.deepEqual(tileMiddle([95.9, 96], [0, 0]), [48, 144]);
assert.deepEqual(tileMiddle([-1, -200], [0, 0]), [-48, -240]);
assert.deepEqual(tileMiddle([-2203.7, -2455.2], [-2496.5, -2872.25]), [-2160.5, -2440.25]);

// ---- the top handle: off continuous, fine 24, tile a level of 64, from where the drag started
assert.deepEqual(resizedHeight(192, 13.25, 'off'), { height: 205.25, held: null });
assert.deepEqual(resizedHeight(192, 11, 'fine'), { height: 192, held: null });
assert.deepEqual(resizedHeight(192, 13, 'fine'), { height: 216, held: null });
assert.deepEqual(resizedHeight(192, -11, 'fine'), { height: 192, held: null });
assert.deepEqual(resizedHeight(192, 37, 'fine'), { height: 240, held: null });
assert.deepEqual(resizedHeight(192, 70, 'tile'), { height: 256, held: null });
assert.deepEqual(resizedHeight(200, 70, 'tile'), { height: 264, held: null }, 'a height off the steps keeps its offset');
// never under one storey: snap off stops at it, a step at the nearest step that stays over it; the hint says why
assert.deepEqual(resizedHeight(192, -500, 'off'), { height: 64, held: 'least' });
assert.deepEqual(resizedHeight(192, -500, 'tile'), { height: 64, held: 'least' });
assert.deepEqual(resizedHeight(100, -100, 'fine'), { height: 76, held: 'least' });
assert.deepEqual(resizedHeight(200, -500, 'tile'), { height: 72, held: 'least' });
// a record under a storey (from a file) is lifted to the least by any move down
assert.deepEqual(resizedHeight(40, -10, 'off'), { height: 64, held: 'least' });
// nor over the most
assert.deepEqual(resizedHeight(2000, 500, 'off'), { height: LADDER_MAX, held: 'most' });
assert.deepEqual(resizedHeight(2000, 500, 'tile'), { height: 2000, held: 'most' });
assert.deepEqual(resizedHeight(1990, 500, 'fine'), { height: 2038, held: 'most' });
// a typed height is a drag from the height it had
assert.deepEqual(typedHeight(300, 192, 'off'), { height: 300, held: null });
assert.deepEqual(typedHeight(300, 192, 'tile'), { height: 320, held: null });
assert.deepEqual(typedHeight(10, 192, 'off'), { height: 64, held: 'least' });
assert.deepEqual(typedHeight(5000, 192, 'off'), { height: LADDER_MAX, held: 'most' });

// ---- its ends: the shared cases' paths (ladder_cases.json), as the compiler counts them, and the storeys climbed
const { paths } = JSON.parse(readFileSync(new URL('./ladder_cases.json', import.meta.url), 'utf8'));
assert.ok(paths.length >= 6);
for (const c of paths) {
  const ends = pathEnds(c.location, c.rotation, c.height, c.origin, new Set(c.floors.map(t => t.join(','))));
  assert.deepEqual([ends.footTile, ends.topTile, ends.linkedTop, ends.climbs, ends.why],
                   [c.ends.footTile, c.ends.topTile, c.ends.linkedTop, c.ends.climbs, c.ends.why], c.why);
  assert.equal(climbStoreys(ends), c.ends.climbs ? c.ends.linkedTop[2] - c.ends.footTile[2] : null, c.why);
}
assert.equal(climbStoreys(null), null);

// ---- words
assert.equal(storeyWords(192), '3 storeys');
assert.equal(storeyWords(64), '1 storey');
assert.equal(storeyWords(200), '3.13 storeys');
assert.equal(heightWords(256), '256 units (4 storeys)');
assert.equal(ladderName({ type: 'pipe', height: 384 }), 'Invisible ladder, 6 storeys');
assert.deepEqual(LADDER_TYPES.map(typeWords), ['ladder', 'drain pipe', 'alien lift']);
assert.equal(heightHint(256, null, 'tile'), 'Height: 256 units (4 storeys), in levels of 64 as the snap setting');
assert.equal(heightHint(64, 'least', 'off'), 'Height: 64 units (1 storey), smoothly as the snap setting: one storey (64) is the least it climbs');
assert.match(heightHint(LADDER_MAX, 'most', 'fine'), /2048 units is the most it climbs$/);
const up = { climbs: true, why: [], footTile: [1, 1, 0], linkedTop: [2, 1, 4], newFloor: false };
assert.equal(ladderGameWords({ type: 'ladder', height: 256 }, up), 'Soldiers climb from its foot to the floor at its top here, 4 storeys.');
assert.equal(ladderGameWords({ type: 'pipe', height: 256 }, { ...up, newFloor: true }),
             'Soldiers climb it as a drain pipe from its foot to the floor at its top here, 4 storeys, by a floor this project adds.');
assert.equal(ladderGameWords({ type: 'lift', height: 64 }, { ...up, linkedTop: [2, 1, 1] }),
             'Soldiers ride the alien lift\'s beam from its foot to the floor at its top here, 1 storey.');
assert.equal(ladderGameWords({ type: 'ladder', height: 192 }, { climbs: false, why: ['top'] }), 'No climb: there is no floor at its top.');
assert.equal(ladderGameWords({ type: 'ladder', height: 192 }, { climbs: false, why: ['foot', 'top'] }), 'No climb: there is no floor at its foot or its top.');
assert.equal(ladderGameWords({ type: 'ladder', height: 40 }, { ...up, linkedTop: [2, 1, 0] }),
             'Its top is on the level of its foot: soldiers climb it in place of walking that step.');
assert.match(ladderGameWords({ type: 'ladder', height: 192 }, null), /^Soldiers climb where there is a floor at its foot and at its top/);
for (const words of [ladderGameWords({ type: 'lift', height: 192 }, up), heightHint(192, null, 'off')])
  assert.doesNotMatch(words, /untried|untested|not played/i);

// ---- its marker: inside its box, a chevron under each whole storey, the arrow at its foot along +x
for (const height of [64, 192, 200, 2048]) {
  const l = { type: 'ladder', height }, [lo, hi] = markerBox(l), lines = markerLines(l);
  assert.deepEqual(hi[2], height);
  for (const seg of lines) for (const p of seg) for (let k = 0; k < 3; k++) assert.ok(p[k] >= lo[k] - 1e-9 && p[k] <= hi[k] + 1e-9, `${height}: ${p}`);
  const chevrons = (lines.length - 3 - 3) / 4;
  assert.equal(chevrons, Math.floor(height / 64), `${height}: a chevron a storey`);
  const arrow = lines.at(-3);
  assert.ok(arrow[1][0] > arrow[0][0] && arrow[0][1] === 0 && arrow[1][1] === 0, 'the arrow points along its facing');
}
assert.equal((markerLines({ type: 'pipe', height: 40 }).length - 6) / 4, 0, 'under a storey: no chevron');

console.log(`ladder_path_test: ok (${paths.length} paths)`);
