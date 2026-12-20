// KB-201. The cutaway of a made shape in an edited map building follows the Build's listing by its own box.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const { createFloorListings } = await import('../web/floor_listings.js');
const { setData } = await import('../web/editor_state.js');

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
console.log('floor_listings_test: ok');
