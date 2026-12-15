// The map's own buildings made editable (private/plans/done/map-buildings-editable-plan.md): the project records
// (project.js) and the page's plain functions (floors.js). Run: node tools/viewer/tests/map_buildings_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { validBuilding, tidyBuilding, sortState, mapBuildingId } from '../web/project.js';
import { newBoxBottom, newFloorBox, carriedListing, floorMapOf, buildingProblems, vanBuildingFate, vanCopies, vanOwnBuilding } from '../web/floors.js';

// Drawing at an offset grid and outside the prefab grid. Reversing a drag keeps its footprint.
{
  const grid = { origin: [-96, 96, -32], size: [96, 96, 64], dimensions: [6, 6, 8] };
  const a = [-52.25, 148.5], b = [77.75, 280.25];
  for (const [snap, expected] of [['off', [-52.25, 148.5, 5.125, 77.75, 280.25, 197.125]],
                                  ['fine', [-48, 144, 16, 72, 288, 208]], ['tile', [-96, 96, 32, 96, 288, 224]]]) {
    const z = newBoxBottom(grid, 5.125, snap);
    assert.deepEqual(newFloorBox(grid, a, b, z, snap), expected);
    assert.deepEqual(newFloorBox(grid, b, a, z, snap), expected);
    assert.equal(newBoxBottom(grid, 5.125, snap, 12.25), 12.25);
  }
  assert.deepEqual(newFloorBox(grid, a, a, 0, 'off'), [-52.25, 148.5, 0, -28.25, 172.5, 192]);
  assert.deepEqual(newFloorBox(grid, b, [900, 900], 0, 'fine'), [72, 288, 0, 480, 672, 192]);
  const stage = { ...grid, unbounded: true };
  assert.equal(newBoxBottom(stage, -43.75, 'off'), -43.75);
  assert.deepEqual(newFloorBox(stage, [-300, -120], a, 0, 'off'), [-300, -120, 0, -52.25, 148.5, 192]);
}

const replaces = { package: 'URB_Bar', level: 'base', actor: 'TheWorld.PersistentLevel.XComBuildingVolume_2' };
const box = [0, 0, 16, 96, 96, 208];

// ---- E1: the records
assert.equal(mapBuildingId('PersistentLevel', 'TheWorld.PersistentLevel.XComBuildingVolume_2'), 'map:PersistentLevel.XComBuildingVolume_2');
const changed = { id: 'map:PersistentLevel.XComBuildingVolume_2', name: 'XComBuildingVolume_2', kind: 'building', replaces,
                  floors: [{ boxes: [box, [96, 0, 16, 192, 96, 208.00004]], volumes: [null, 'XComFloorVolume_3'] }] };
assert.ok(validBuilding(changed));
// a map building's boxes and volumes are sorted together
assert.deepEqual(tidyBuilding({ ...changed, floors: [{ boxes: [[96, 0, 16, 192, 96, 208], box], volumes: ['XComFloorVolume_3', null] }] }).floors,
                 [{ boxes: [box, [96, 0, 16, 192, 96, 208]], volumes: [null, 'XComFloorVolume_3'] }]);
assert.deepEqual(tidyBuilding(changed).floors[0].boxes[1], [96, 0, 16, 192, 96, 208]);
// volumes go with replaces, and only there; as long as the boxes, each a name or null
assert.ok(!validBuilding({ ...changed, floors: [{ boxes: [box] }] }));
assert.ok(!validBuilding({ ...changed, floors: [{ boxes: [box], volumes: [] }] }));
assert.ok(!validBuilding({ ...changed, floors: [{ boxes: [box], volumes: [''] }] }));
assert.ok(!validBuilding({ id: 'p', floors: [{ boxes: [box], volumes: [null] }] }));
assert.ok(validBuilding({ id: 'p', floors: [{ boxes: [box] }] }));
assert.ok(!validBuilding({ ...changed, replaces: { package: 'URB_Bar', level: 'base' } }));
// a deleted one: replaces, deleted, no floors
const deleted = { id: changed.id, replaces, deleted: true };
assert.ok(validBuilding(deleted));
assert.deepEqual(tidyBuilding(deleted), deleted);
assert.ok(!validBuilding({ ...deleted, floors: changed.floors }));
assert.ok(!validBuilding({ id: 'p', deleted: true }));
assert.ok(!validBuilding({ ...deleted, deleted: false }));
// a building's floors as the cursor's (schema 8, the building cursor floors plan): a boolean, kept when true on a
// building made from nothing, never on one of the map's
assert.ok(validBuilding({ id: 'p', cursorFloors: true, floors: [{ boxes: [box] }] }));
assert.ok(validBuilding({ id: 'p', cursorFloors: false, floors: [{ boxes: [box] }] }));
assert.ok(!validBuilding({ id: 'p', cursorFloors: 1, floors: [{ boxes: [box] }] }));
assert.equal(tidyBuilding({ id: 'p', cursorFloors: true, floors: [{ boxes: [box] }] }).cursorFloors, true);
assert.equal('cursorFloors' in tidyBuilding({ id: 'p', cursorFloors: false, floors: [{ boxes: [box] }] }), false);
assert.equal('cursorFloors' in tidyBuilding({ ...changed, cursorFloors: true }), false);
// malformed ones are carried as they are by sortState
const odd = { id: 'map:x', replaces, floors: 'none' };
assert.deepEqual(sortState({ overrides: [], added: [], buildings: [odd, changed] }).buildings, [tidyBuilding(changed), odd]);

// ---- E4: the carried listing, the twin of the Build's buildings.carried (the same cases)
for (const c of JSON.parse(readFileSync(new URL('../../bake/tests/carried_listing_cases.json', import.meta.url)))) {
  const got = carriedListing(c.saved, c.oldRule, c.newRule, c.floorMap);
  assert.deepEqual([got.entries, got.kept], [c.entries, c.kept], c.name);
}
assert.deepEqual(floorMapOf([['a'], ['b']], [[null], ['a'], ['b']]), { 0: 1, 1: 2 });
assert.deepEqual(floorMapOf([['a', 'c'], ['b']], [['a'], [null]]), { 0: 0, 1: null });
// problems: only for the boxes `fresh` names (a map building's boxes as the map has them are not said)
const grid = { origin: [0, 0, 0], dimensions: [10, 10, 12], size: [96, 96, 64] };
const shed = { floors: [{ boxes: [[0, 0, 16, 384, 384, 300]] }, { boxes: [[0, 0, 208, 384, 384, 400]] }] };
assert.equal(buildingProblems(shed, grid, []).length, 2);
assert.equal(buildingProblems(shed, grid, [], false, () => false).length, 0);
assert.deepEqual(buildingProblems(shed, grid, [], false, k => k === 0), ['floor 1 overlaps floor 2']);

// ---- B15, S22: what the Build makes of a van's own building, the rules piece_flags.py van_building and
// van_building_fate hold (the same cases): whose it is, more than half of what it lists among the van's parts; what
// becomes of it, following the van's cab: taken out with the cab, carried with the cab and its glass, kept while the
// cab stands
const vanCases = JSON.parse(readFileSync(new URL('./van_building_cases.json', import.meta.url)));
for (const c of vanCases.own) assert.equal(vanOwnBuilding(c.listed, c.parts), c.own, c.why);
for (const c of vanCases.fate) assert.equal(vanBuildingFate(c.core, c.deleted, c.moved), c.fate, c.why);

// a copied van brings a clone of its building: each group of copies sharing one move from their originals that copies
// the van's cab and its glass (the Build's assembly rule; the building follows the cab, S22)
const at = (x, y) => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, 0, y, 1];
const copied = (names, x, y) => names.map(from => ({ from, move: at(x, y) }));
const core = ['Cab_1', 'Glass_1'];
assert.deepEqual(vanCopies(core, copied(['Cab_1', 'Glass_1', 'Wall_1'], 192, 0)), [{ move: at(192, 0), actors: ['Cab_1', 'Glass_1'] }]);
assert.deepEqual(vanCopies(core, copied(['Glass_1', 'Wall_1', 'Wall_2', 'Roof_1'], 192, 0)), []);  // no cab: no building
assert.deepEqual(vanCopies(core, copied(['Cab_1'], 192, 0)), []);                                  // a cab without its glass
assert.equal(vanCopies(core, [...copied(core, 192, 0), ...copied(core, 0, 384)]).length, 2);       // two copies, two buildings
assert.equal(vanCopies(core, [...copied(['Cab_1'], 192, 0), ...copied(['Glass_1'], 192.2, 0)]).length, 1); // one move
assert.deepEqual(vanCopies(core, copied(['Crate_1', 'Crate_2', 'Crate_3'], 192, 0)), []);          // not the van's

console.log('map buildings: ok');
