// The page's twin of which slots a made piece's zones draw in (web/made_zones.js, tools/bake/made_zones.py): every case
// of tools/bake/tests/made_zone_cases.json, which test_made_zones.py reads too, gives the same zones and the same named
// zones' rows; the looks named by an id have the tables Python reads from their recipes.
// Run: node tools/viewer/tests/made_zones_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ID_LOOK_ZONES, namedSlots, pieceSlots } from '../web/made_zones.js';

const doc = JSON.parse(readFileSync(new URL('../../bake/tests/made_zone_cases.json', import.meta.url), 'utf8'));
assert.deepEqual(JSON.parse(JSON.stringify(ID_LOOK_ZONES)), doc.idLooks);
assert.ok(doc.cases.length >= 20);
for (const c of doc.cases) {
  const zones = pieceSlots(c.kind, c.own, c.sides, c.others, c.look, c.trims ?? null);
  assert.deepEqual(zones, c.zones, c.name);
  assert.deepEqual(namedSlots(zones, c.named), c.rows, c.name);
}
assert.throws(() => pieceSlots('fracWall', doc.cases[0].own, { B: { look: { mesh: 'Not.Listed' }, side: 'A' } }, {}, 'x'));
console.log(`made_zones_test: ok (${doc.cases.length} cases)`);
