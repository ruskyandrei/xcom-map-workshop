// The page's twin of the made pieces' named materials (web/made_materials.js, tools/viewer/made_materials.py): every
// case of tests/made_material_cases.json, which test_made_materials.py reads too, gives the same problem, zones, zones
// left to the look and sides as the shape reads them on both sides.
// Run: node tools/viewer/tests/made_materials_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { assetOf, assetZone, bases, faceBase, gameZone, leftZones, namedZones, setTrims, setZone, strippedRequest, zoneKeys, zoneLine, zoneOf, zonesProblem,
         zoneWords } from '../web/made_materials.js';

const cases = JSON.parse(readFileSync(new URL('./made_material_cases.json', import.meta.url), 'utf8')).cases;
assert.ok(cases.length >= 40);
for (const c of cases) {
  const p = zonesProblem(c.generated);
  assert.equal(p && p.code, c.problem, c.name);
  if (p) { assert.ok(p.words.length > 10, c.name); continue; }
  assert.deepEqual(namedZones(c.generated).map(([z]) => z), c.named, c.name);
  assert.deepEqual(leftZones(c.generated), c.left, c.name);
  if (c.generated.kind === 'fracWall') {
    assert.deepEqual(strippedRequest(c.generated).wall.sides ?? null, c.stripped, c.name);
    assert.deepEqual(strippedRequest(c.generated).wall.trims ?? null, c.trims ?? null, c.name);
  }
}
// setting a face's trims (made_materials.py set_trims): the same request or the same refusal
for (const c of JSON.parse(readFileSync(new URL('./made_material_cases.json', import.meta.url), 'utf8')).setTrims) {
  const before = structuredClone(c.generated);
  const got = setTrims(c.generated, c.face, c.value);
  if (c.problem) assert.equal(got.problem?.code, c.problem, c.name);
  else assert.deepEqual(got.generated, c.result, c.name);
  assert.deepEqual(c.generated, before, c.name);
}
// setting a zone (made_materials.py set_zone): the same request or the same refusal
const setCases = JSON.parse(readFileSync(new URL('./made_material_cases.json', import.meta.url), 'utf8')).setZone;
for (const c of setCases) {
  const before = structuredClone(c.generated);
  const got = setZone(c.generated, c.zone, c.entry);
  if (c.problem) assert.equal(got.problem?.code, c.problem, c.name);
  else {
    assert.deepEqual(got.generated, c.result, c.name);
    assert.deepEqual(zoneOf(got.generated, c.zone), c.entry, c.name);
  }
  assert.deepEqual(c.generated, before, c.name);
}
assert.deepEqual(gameZone('A.B.C'), { material: { game: 'A.B.C' } });
assert.deepEqual(zoneKeys('ground'), ['top', 'sides']);
// a face's base, and the sides with none named left as they were
assert.equal(faceBase({ surface: {} }, 'B'), 'B');
assert.equal(faceBase({ base: 'A', band: {} }, 'B'), 'A');
assert.deepEqual(bases({ A: 'A', B: { base: 'A', surface: {} } }), { B: 'A' });
assert.equal(bases({ A: { surface: {} } }), null);
const plain = cases.find(c => c.name === 'a wall naming nothing').generated;
assert.equal(strippedRequest(plain), plain);
assert.equal(zoneWords('A.band'), "face 1's band");
assert.equal(zoneWords('trim'), 'the trim');
// a material from pictures (stage L4a): named as a game one is, its zone line naming it by the name the server gives
const pictured = cases.find(c => c.name === 'a material from pictures').generated;
assert.deepEqual(assetOf(namedZones(pictured)[0][1]), { asset: 'blue-tile', revision: 2 });
assert.deepEqual(assetZone('dado', 3.0), { material: { asset: 'dado', revision: 3 } });
assert.equal(zoneLine(pictured, null), "Materials: face 1's surface blue-tile (from pictures). (read as it is drawn)");
assert.equal(zoneLine(pictured, { rows: [{ zone: 'A.surface', status: 'named', label: 'Blue tile (blue-tile)' }], unread: [] }),
             "Materials: face 1's surface Blue tile (blue-tile).");
assert.equal(zoneLine(pictured, { rows: [{ zone: 'A.surface', status: 'missing' }], unread: [] }),
             "Materials: face 1's surface blue-tile (from pictures) (not in the asset library: its look's own kept).");
console.log(`made_materials_test: ok (${cases.length} cases)`);
