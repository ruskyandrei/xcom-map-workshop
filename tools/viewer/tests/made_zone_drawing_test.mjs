// A made piece's zones naming game materials, as the page draws them (made_free.js freeNumbers, zoneKey and
// zoneMaterials; wall_faces.js, whose faces keep their zones; made_mirror.js, which mirrors them; made_zone_wiring.js
// made_materials.js zoneLine, the panel's line). Run: node tools/viewer/tests/made_zone_drawing_test.mjs
import assert from 'node:assert/strict';
import { freeNumbers, freeShape, zoneKey, zoneMaterials } from '../web/made_free.js';
import { mirroredMade } from '../web/made_mirror.js';
import { gameZone, zoneLine } from '../web/made_materials.js';
import { faceOf, faceZonesOf, tidySides, withFace } from '../web/wall_faces.js';

const BRICK = 'Brick.Materials.Brick_Brown', DADO = 'Kit.Materials.BlueDado';
const UFO = 'UFO_Kit.Meshes.WallA_FRACTURED';
const band = { mode: 'size', modeV: 'fit', u: 192, v: 192, world: true };
const wall = { kind: 'fracWall', version: 5, wall: { free: 1, x0: 0, x1: 384, y0: -8, y1: 8, z0: -16, z1: 384, tall: 'repeat', openings: [], seed: 2,
                                                       sides: { A: { surface: gameZone(BRICK), band: gameZone(DADO, band) }, B: { base: 'A', surface: gameZone(BRICK) } },
                                                       materials: { trim: gameZone(BRICK) } } };

// ---- the mesh's numbers: the faces' bases alone, the zones' mappings from the server's answer
const plain = freeNumbers('fracWall', wall.wall);
assert.deepEqual(plain.sides, { B: 'A' });
assert.ok(!('materials' in plain) && !('slotMapping' in plain) && !('mappingOrigin' in plain));
const answer = { slotMapping: [{ face: 'A', slots: [0], surface: band }, { face: 'A', slots: [1], surface: { mode: 'size', u: 192, v: 192, world: true } }],
                 slots: [{ slot: 0, path: DADO }, { slot: 1, path: BRICK }, { slot: 4, path: BRICK }], ids: { 0: 'dado', 1: 'brick', 4: 'brick' } };
const drawn = freeNumbers('fracWall', wall.wall, null, { location: [96, 0, 0], rotation: [0, 0, 0] }, null, answer);
assert.deepEqual(drawn.slotMapping, answer.slotMapping);
assert.deepEqual(drawn.mappingOrigin, { faces: [96, 0] });          // (a zone mapped to the world reads the faces' origin)
const slab = { kind: 'fracSlab', version: 4, slab: { free: 1, x0: 0, x1: 192, y0: 0, y1: 192, z0: -2, z1: 2, holes: [], seed: 1, materials: { top: gameZone(BRICK) } } };
const top = freeNumbers('fracSlab', slab.slab, null, { location: [0, 0, 0], rotation: [0, 0, 0] }, null, { surfaces: { top: { mode: 'size', u: 192, v: 192, world: true } } });
assert.deepEqual(Object.keys(top.mapping.surfaces), ['top']);
assert.ok(top.mappingOrigin.top);
assert.ok(!('materials' in top));

// ---- the key: a zone changed, another key; a piece naming none, none
const key = zoneKey(wall);
assert.ok(key.startsWith('fracWall:'));
assert.notEqual(zoneKey({ ...wall, wall: { ...wall.wall, materials: { trim: gameZone(DADO) } } }), key);
assert.equal(zoneKey({ ...wall, wall: { ...wall.wall, sides: undefined, materials: undefined } }), null);
assert.equal(zoneKey({ ...wall, wall: { ...wall.wall, x1: 192 } }), key);          // (its size is not the lowering's)
// ---- the materials: the named ones in their slots, the look's own kept beside
assert.deepEqual(zoneMaterials(['a', 'b', 'c', 'd', 'e', 'f'], answer), ['dado', 'brick', 'c', 'd', 'brick', 'f']);
assert.deepEqual(zoneMaterials(['a'], null), ['a']);
const template = { mesh: 'donor', materials: ['m0', 'm1', 'm2', 'm3', 'm4', 'm5'] };
const meshes = { donor: { sections: [0, 1, 2, 3, 4, 5].map(slot => ({ slot, count: 1 })) } };
const shape = freeShape(template, wall, meshes, null, null, answer);
assert.deepEqual(shape.lookMaterials, template.materials);
assert.deepEqual(shape.materials, ['dado', 'brick', 'm2', 'm3', 'brick', 'm5']);

// ---- the faces keep their zones through what they show
assert.deepEqual(faceOf(wall.wall, 'B'), { look: null, side: 'A' });
assert.deepEqual(faceOf(wall.wall, 'A'), { look: null, side: 'A' });
assert.deepEqual(tidySides(wall.wall.sides), { A: { surface: gameZone(BRICK), band: gameZone(DADO, band) }, B: { base: 'A', surface: gameZone(BRICK) } });
const other = withFace(wall.wall, 'B', { mesh: UFO, measure: 1 }, 'B');
assert.deepEqual(other.sides.B, { base: { look: { mesh: UFO, measure: 1 }, side: 'B' }, surface: gameZone(BRICK) });
assert.deepEqual(faceZonesOf(other, 'A'), wall.wall.sides.A);
assert.deepEqual(withFace(wall.wall, 'B', null, 'B').sides.B, { surface: gameZone(BRICK) });      // (its own side: no base)

// ---- mirrored: across, the zones go with their faces; along, a zone's mapping is mirrored as the faces' is
const across = mirroredMade(wall, 1).generated.wall;
assert.deepEqual(faceZonesOf(across, 'B'), wall.wall.sides.A);
assert.deepEqual(across.sides.A, { surface: gameZone(BRICK) });             // (face B's zone, with what it showed: side A, face A's own)
const along = mirroredMade(wall, 0).generated.wall;
assert.equal(along.sides.A.band.mapping.offsetU ?? 0, 0);
assert.equal(along.sides.A.band.mapping.mode, 'size');
assert.deepEqual(along.materials, wall.wall.materials);
const turned = mirroredMade({ ...wall, wall: { ...wall.wall, sides: { A: { surface: gameZone(BRICK, { mode: 'size', u: 100, v: 50, offsetU: 0.25 }) } } } }, 0).generated.wall;
assert.equal(turned.sides.A.surface.mapping.offsetU, -0.25);
const slabMirrored = mirroredMade({ ...slab, slab: { ...slab.slab, materials: { top: gameZone(BRICK, { mode: 'size', u: 100, v: 50, offsetV: 0.5 }) } } }, 1).generated.slab;
assert.equal(slabMirrored.materials.top.mapping.offsetV, -0.5);

// ---- the panel's line
assert.equal(zoneLine({ ...wall, wall: { ...wall.wall, sides: undefined, materials: undefined } }, null), '');
const line = zoneLine(wall, { rows: [{ zone: 'A.surface', status: 'named' }, { zone: 'A.band', status: 'refused' }], unread: [] });
assert.match(line, /^Game materials: face 1's surface Brick_Brown; face 1's band BlueDado \(not offered on this kind of piece\)/);
assert.match(zoneLine(wall, null), /\(read as it is drawn\)$/);
const inside = { ...wall, wall: { ...wall.wall, sides: undefined, materials: { inside: gameZone(BRICK) } } };
assert.match(zoneLine(inside, { rows: [{ zone: 'inside', status: 'named' }], unread: [] }), /the inside Brick_Brown\.$/);
const floorInside = { kind: 'fracSlab', version: 4, slab: { free: 1, x0: 0, x1: 192, y0: 0, y1: 192, z0: 0, z1: 2, holes: [], seed: 1, look: 'floor', materials: { inside: gameZone(BRICK) } } };
assert.match(zoneLine(floorInside, { rows: [], unread: [] }), /the inside Brick_Brown \(kept to its look\)/);
console.log('made_zone_drawing_test: ok');
