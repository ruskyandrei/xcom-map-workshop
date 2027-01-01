// Align to Floor or Ceiling. View-space triples are [x, height, z].
import assert from 'node:assert/strict';
import { dropSweep } from '../web/surface_drop.js';

const face = (...points) => points.map(([x, y, z]) => ({ x, y, z }));
const offset = (t, dx, dy, dz) => t.map(({ x, y, z }) => ({ x: x + dx, y: y + dy, z: z + dz }));
const floor = y => face([-30, y, -30], [30, y, -30], [0, y, 30]);
const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-7, `${actual} != ${expected}`);
function drop(moving, ...surfaces) {
  const sweep = dropSweep([moving]);
  for (const t of surfaces) sweep.consider(...t);
  return sweep.distance;
}

// A tilted piece lands on its low tip. A ceiling is ignored and the nearest floor wins,
// even with fractional coordinates, a mirrored piece and the opposite face winding.
const tilted = face([-2, 7.125, -2], [2, 10, 3], [4, 9, -2]);
near(drop(tilted, floor(15), floor(-3), floor(1.5)), 5.625);
near(drop(tilted.slice().reverse(), floor(1.5).reverse(), floor(-3)), 5.625);
near(drop(tilted, floor(7.125)), 0);
near(drop(tilted, floor(8)), 0);   // starts crossing a surface
near(drop(tilted, floor(7.12475)), 0.00025);
assert.equal(drop(tilted, floor(11)), Infinity);
assert.equal(drop(tilted), Infinity);

// Only the two long edges cross at first contact (x=z=0, heights 9 and 4). No vertex
// of either triangle projects onto the other and their boxes already overlap after 1.
const beam = face([-4, 7, 0], [4, 11, 0], [-4, 11, 1]);
const rim = face([0, 2, -4], [0, 6, 4], [1, 0, -4]);
near(drop(beam, rim), 5);
near(drop(offset(beam, 16384, 3000, -32768), offset(rim, 16384, 3000, -32768)), 5);
near(drop(offset(beam, 0, -5, 0), rim), 0);
near(drop(offset(beam, 0, -5.25, 0), rim), 0);
// The high point lies inside a large flat underside. Only the stationary vertex touches.
near(drop(floor(10), tilted), 0);
near(drop(floor(13), tilted), 3);

// Vertical and coplanar faces: zero footprint area is still a valid contact. Only a
// single point touches in the second example. Two slanted edges can miss despite the boxes.
const wall = face([0, 6, 0], [0, 10, 0], [4, 10, 0]);
near(drop(wall, face([0, 1, 0], [4, 5, 0], [4, 1, 0])), 5);
near(drop(wall, face([0, 3, 0], [-4, 0, 0], [0, 0, 0])), 3);
near(drop(wall, face([2, 2, -1], [2, 2, 1], [2, 0, 1])), 6);
assert.equal(drop(wall, offset(wall, 0, -10, 0.001)), Infinity);
// Coplanar vertical panels stay coplanar at a fractional turn far from the origin.
for (const origin of [2000, 16384, 32768]) {
  for (let i = 1; i < 128; ++i) {
    const yaw = i * Math.PI / 128;
    const p = (x, y) => [origin + x * Math.cos(yaw), y, origin + x * Math.sin(yaw)];
    const panel = face(p(0, 0), p(48, 0), p(24, 6));
    near(drop(offset(panel, 0, 100, 0), panel), 94);
  }
}
const half = face([0, 5, 0], [4, 5, 0], [0, 5, 4]);
assert.equal(drop(half, face([4, 0, 4], [4, 0, 1], [1, 0, 4])), Infinity);
assert.equal(drop(half, face([4, 5, 4], [4, 5, 1], [1, 5, 4])), Infinity);

// Degenerate faces left by a cut have no drawn area. A thin, nonempty surface counts.
const line = face([-4, 6, 0], [0, 6, 0], [4, 6, 0]);
assert.equal(dropSweep([line]), null);
assert.equal(drop(floor(10), line), Infinity);
near(drop(floor(10), face([-4, 6, 0], [0, 6, 0.00001], [4, 6, 0])), 4);

// Multiple moving pieces share one distance. Exercise the spatial tree, pruning and
// multiple disjoint levels: a lower face can be entirely below the first support.
const group = Array.from({ length: 50 }, (_, i) => offset(beam, 100 * i, i, -50 * i));
const sweep = dropSweep([...group, floor(-12)]);
sweep.consider(...floor(-100));
near(sweep.distance, 88);
sweep.consider(...offset(rim, 4900, 35, -2450));
near(sweep.distance, 19);
sweep.consider(...rim);
near(sweep.distance, 5);
assert.equal(sweep.inReach({ min: { x: 0, y: -90, z: 0 }, max: { x: 1, y: -20, z: 1 } }), false);
sweep.consider(...offset(rim, 0, 5, 0));
near(sweep.distance, 0);

// The same sweep upwards uses the high tip. A floor below, a hole overhead
// (overlapping boxes but separate triangles) and an empty sky cannot catch it.
function lift(moving, ...surfaces) {
  const sweep = dropSweep([moving], true);
  for (const t of surfaces) sweep.consider(...t);
  return sweep.distance;
}
near(lift(tilted, floor(1.5), floor(30), floor(15.125).reverse()), 5.125);
near(lift(tilted, floor(10)), 0);
near(lift(tilted, floor(8)), 0);
// A flat support behind the entire selection does not pin it there. Repeating the
// same action on a sheet, which has no distinct top and bottom, still stays put.
near(lift(tilted, floor(7.125), floor(18)), 8);
near(drop(tilted, floor(10), floor(1)), 6.125);
near(lift(floor(5), floor(5), floor(20)), 0);
assert.equal(lift(tilted, floor(7.125)), Infinity);
near(lift(rim, beam), 5);
assert.equal(lift(tilted, floor(7)), Infinity);
assert.equal(lift(half, face([4, 10, 4], [4, 10, 1], [1, 10, 4])), Infinity);
const up = dropSweep(group, true);
const boxAt = y => ({ min: { x: 0, y, z: 0 }, max: { x: 1, y, z: 1 } });
assert.equal(up.inReach(boxAt(-1)), false);
assert.equal(up.inReach(boxAt(100)), true);
up.consider(...floor(100));
near(up.distance, 89);
up.consider(...offset(floor(65.5), 4900, 0, -2450));
near(up.distance, 5.5);
assert.equal(up.inReach(boxAt(100)), false);
