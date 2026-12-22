// KB-201. The cutaway of a made shape in an edited map building follows the Build's listing by its own box.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const { createFloorListings } = await import('../web/floor_listings.js');
const { cutawayListings } = await import('../web/floors.js');
const { roots, setData } = await import('../web/editor_state.js');

// As with the Bar's deck, the source map explicitly lists the donor one floor above the rule's answer.
const floors = [0, 1, 2].map(i => ({ boxes: [{ min: [0, 0, i * 192], max: [960, 960, (i + 1) * 192] }], volumes: ['v' + i] }));
const map = { id: 'bar', floors };
const house = { id: 'bar', map, project: { floors }, floors };
const donor = { actorClass: 'XComLevelActor', floors: [{ building: 'bar', floor: 2, cutdownFloor: 0 }] };
setData({ buildings: [map] });
const plate = [100, 164, 200, 264, 220, 236];
const { listingsNow } = createFloorListings({
  allBuildings: () => [house], mapEdits: () => ({ exportIds: new Set(['bar']) }),
  boxOf: root => root.box, originalOf: () => donor, vertexBox: () => plate,
});
const rootOf = (shell, hidesWithFloor = false, actorClass = donor.actorClass) => ({
  box: plate, matrix: { elements: [] }, userData: { hidesWithFloor, source: { actorClass, collides: true,
    added: { generated: { kind: 'shell', shell } } } },
});
const onPlate = [{ building: 'bar', floor: 1, cutdownFloor: 0 }];
const ghost = { collision: { mode: 'none' } };
assert.deepEqual(listingsNow(rootOf({})), onPlate);
assert.deepEqual(listingsNow(rootOf(ghost)), []);
assert.deepEqual(listingsNow(rootOf(ghost, true)), onPlate);
assert.deepEqual(listingsNow(rootOf({ ...ghost, role: 'ground' }, true)), []);
assert.deepEqual(listingsNow(rootOf({}, false, 'StaticMeshActor')), onPlate);
const moved = rootOf({});
assert.deepEqual(listingsNow(moved), onPlate);
moved.box = [1100, 1164, 200, 264, 220, 236];
assert.deepEqual(listingsNow(moved), []);

// Bar volumes cropped to the boxes these pieces reach. The bake test reads the same triples from a fresh package.
const cases = JSON.parse(readFileSync(new URL('./generated_listing_cases.json', import.meta.url)));
const volume = (id, x, y, end, back, levels) => ({ id, floors: levels.slice(1).map((top, i) =>
  ({ volumes: ['v' + i], boxes: [{ min: [x, y, levels[i]], max: [end, back, top] }] })) });
const bar = volume('XComBuildingVolume_0', -1632, 96, -480, 1248, [16, 208, 400, 592]);
const next = volume('XComBuildingVolume_8', 1444, 1244, 1848, 1444, [4, 248, 492]);
const stock = [bar, next];
setData({ buildings: stock, exporterVersion: 66 });
const edits = new Set();
const listing = createFloorListings({
  allBuildings: () => stock.map(b => edits.has(b.id) ? { ...b, map: b, project: b } : b),
  mapEdits: () => ({ exportIds: edits }), boxOf: r => r.box, originalOf: () => null, vertexBox: () => plate,
});
const made = c => ({ box: c.box, matrix: { elements: [] }, userData: { hidesWithFloor: c.hidesWithFloor, source: { id: c.label,
  actorClass: c.actor.split('_')[0], cutout: c.generated.kind !== 'ground', added: { generated: c.generated } } } });
const triples = r => listing.listingsNow(r).map(l => [l.building, l.floor, l.cutdownFloor]);
for (const edit of [false, true]) {
  if (edit) edits.add(bar.id);
  for (const c of cases) assert.deepEqual(triples(made(c)), c.listed, c.label);
}
edits.clear();
const low = made(cases[0]);
roots.set('low', low);
const key = listing.editedKey();
low.box = cases[1].box;
assert.notEqual(listing.editedKey(), key);
assert.deepEqual(triples(low), cases[1].listed);
low.userData.source.cutout = false;
assert.deepEqual(triples(low), [0, 1, 2].map(i => [bar.id, i, 0]));
low.userData.source.collides = false;
assert.deepEqual(triples(low), []);
low.userData.hidesWithFloor = true;
assert.equal(triples(low).length, 3);
low.box = null;
assert.deepEqual(triples(low), []);
low.box = cases[0].box;
assert.equal(triples(low).length, 2);
roots.clear();
// Two sections of a joined wall on different sides of a building. Its overall box spans the building.
const split = made(cases[0]);
const { Matrix4 } = await import('three');
split.matrix = new Matrix4().makeTranslation(-900, 0, 800);
split.children = [{ uuid: 'first', userData: { floorBoxes: [[-880, -800, 0, 20, 0, 208], [500, 600, 0, 20, 0, 208]] } }];
assert.deepEqual(triples(split), []);
split.children = [{ uuid: 'second', userData: { floorBoxes: [[-880, 0, 0, 20, 0, 208], [0, 600, 0, 20, 0, 208]] } }];
assert.deepEqual(triples(split), cases[0].listed);
const stack = [{ building: bar.id, floor: 0, cutdownFloor: 2 }, { building: bar.id, floor: 2, cutdownFloor: 4 }];
assert.deepEqual(cutawayListings(stack, false), [stack[0]]);
assert.deepEqual(cutawayListings(stack, true), [{ building: bar.id, floor: 0, cutdownFloor: 4 }]);
assert.deepEqual(cutawayListings([...stack].reverse(), true), cutawayListings(stack, true));
const block = made(cases[2]);
Object.assign(block.userData.source, { actorClass: 'StaticMeshActor', collides: false });
assert.deepEqual(triples(block), cases[2].listed);
edits.add(bar.id);
assert.deepEqual(triples(block), cases[2].listed);
const removed = createFloorListings({ allBuildings: () => [next], mapEdits: () => ({ exportIds: edits }), boxOf: r => r.box });
assert.deepEqual(removed.listingsNow(block), []);
console.log('floor_listings_test: ok');
