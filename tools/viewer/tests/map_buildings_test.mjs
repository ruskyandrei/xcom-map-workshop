// The map's own buildings made editable (private/plans/done/map-buildings-editable-plan.md): the project records
// (project.js) and the page's plain functions (floors.js). Run: node tools/viewer/tests/map_buildings_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { validBuilding, tidyBuilding, sortState, mapBuildingId } from '../web/project.js';
import { carriedListing, floorMapOf, buildingProblems, vanBuildingFate, vanCopies } from '../web/floors.js';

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

// ---- B15: what the Build makes of a van's own building, the half rule piece_flags.py van_building holds (the same
// cases): taken out when more than half of what it lists is deleted or moved, carried with its van when more than half
// moved
for (const c of JSON.parse(readFileSync(new URL('./van_building_cases.json', import.meta.url)))) {
  assert.equal(vanBuildingFate(c.listed, c.parts, []) !== 'stays', c.own, c.why);
  assert.equal(vanBuildingFate(c.listed, [], c.parts), c.own ? 'moved' : 'stays', c.why);
}
const van = ['Van_1', 'Van_2', 'Van_3', 'Van_4', 'Skid_1'];
assert.equal(vanBuildingFate(van, ['Van_1', 'Van_2'], ['Van_3']), 'gone');         // hidden, but no more than half moved
assert.equal(vanBuildingFate(van, ['Skid_1'], ['Van_1', 'Van_2', 'Van_3']), 'moved');
assert.equal(vanBuildingFate(van, ['Van_1', 'Van_2', 'Van_3', 'Van_4'], []), 'gone');

// a copied van brings a clone of its building: each group of copies sharing one move from their originals that copies
// more than half of what the building lists (the Build's assembly and half rule)
const at = (x, y) => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, 0, y, 1];
const copied = (names, x, y) => names.map(from => ({ from, move: at(x, y) }));
assert.deepEqual(vanCopies(van, copied(['Van_1', 'Van_2', 'Van_3'], 192, 0)), [{ move: at(192, 0), actors: ['Van_1', 'Van_2', 'Van_3'] }]);
assert.deepEqual(vanCopies(van, copied(['Van_1', 'Van_2'], 192, 0)), []);                      // two of five: no building
assert.equal(vanCopies(van, [...copied(van, 192, 0), ...copied(van, 0, 384)]).length, 2);     // two copies, two buildings
assert.equal(vanCopies(van, [...copied(['Van_1', 'Van_2'], 192, 0), ...copied(['Van_3'], 192.2, 0)]).length, 1); // one move
assert.deepEqual(vanCopies(van, copied(['Crate_1', 'Crate_2', 'Crate_3'], 192, 0)), []);       // not the van's

console.log('map buildings: ok');
