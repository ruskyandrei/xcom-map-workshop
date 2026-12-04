// The Mirror command's rules (mirror_rules.js, the size tool plan's stage M): which of a thing's own axes a mirror
// flips, a size mirrored, the plane a per-tile thing is mirrored across, and a point, a facing, a box, a mark's
// diagonals and the reflection itself.
import assert from 'node:assert/strict';
import { AXES, mirroredBox, mirroredPoint, mirroredSize, mirroredToward, mirroredYaw, nearestAxis, reflection, tilePlane } from '../web/mirror_rules.js';

const close = (a, b, tol = 1e-9) => a.every((v, i) => Math.abs(v - b[i]) <= tol);
assert.deepEqual(AXES, ['X', 'Y', 'Z']);

// the axis flipped is the thing's own nearest the normal: a piece turned 30 degrees about z, mirrored across x, flips
// its own x; turned 60 degrees, its own y; a light or effect (its forward axis kept) never its x
{
  const turned = d => { const r = d * Math.PI / 180; return [[Math.cos(r), Math.sin(r), 0], [-Math.sin(r), Math.cos(r), 0], [0, 0, 1]]; };
  assert.equal(nearestAxis(turned(30), [1, 0, 0]), 0);
  assert.equal(nearestAxis(turned(60), [1, 0, 0]), 1);
  assert.equal(nearestAxis(turned(0), [0, 0, 1]), 2);
  assert.equal(nearestAxis(turned(10), [1, 0, 0], [1, 2]), 1, 'a light keeps its forward axis');
  assert.equal(nearestAxis(turned(45), [1, 0, 0]), 0, 'a tie goes to the first');
}

// a size mirrored: that axis negated; twice, as it was; 1 on each axis again is none
assert.deepEqual(mirroredSize(null, 0), [-1, 1, 1]);
assert.deepEqual(mirroredSize([1.5, 2, 0.5], 1), [1.5, -2, 0.5]);
assert.equal(mirroredSize([-1, 1, 1], 0), null);
assert.deepEqual(mirroredSize(mirroredSize([2, 3, 4], 2), 2), [2, 3, 4]);

// the plane a per-tile thing goes across: the tile line or tile middle nearest the pivot, from the grid's corner
assert.equal(tilePlane(100, 0), 96, 'a tile line');
assert.equal(tilePlane(130, 0), 144, 'a tile middle');
assert.equal(tilePlane(-7, 13), 13);
assert.equal(tilePlane(-30, 13), -35);
assert.equal(tilePlane(96 * 3 + 48, 0), 96 * 3 + 48, 'already on one');
assert.equal(tilePlane(70, 0, 64), 64, 'levels for a box mirrored up and down');

// a point, a box, a facing and a mark's diagonals mirrored; each twice is itself again
assert.deepEqual(mirroredPoint([10, 20, 30], 0, 48), [86, 20, 30]);
assert.deepEqual(mirroredPoint(mirroredPoint([10, 20, 30], 1, 7), 1, 7), [10, 20, 30]);
assert.deepEqual(mirroredBox([0, 0, 0, 96, 192, 64], 0, 144), [192, 0, 0, 288, 192, 64]);
assert.deepEqual(mirroredBox([0, 0, 0, 96, 192, 64], 2, 0), [0, 0, -64, 96, 192, 0]);
assert.equal(mirroredYaw(0, 0), 32768, 'facing +x, mirrored across x: facing -x');
assert.equal(mirroredYaw(16384, 0), 16384, 'facing +y, mirrored across x: still +y');
assert.equal(mirroredYaw(16384, 1), 49152, 'facing +y, mirrored across y: -y');
assert.equal(mirroredYaw(0, 1), 0);
for (const yaw of [0, 1000, 16384, 40000]) for (const axis of [0, 1]) assert.equal(mirroredYaw(mirroredYaw(yaw, axis), axis), yaw);
assert.deepEqual(mirroredToward([[1, 1], [-1, 1]], 0), [[-1, 1], [1, 1]]);
assert.deepEqual(mirroredToward([[1, 1]], 1), [[1, -1]]);

// the reflection: a point on the plane stays, one off it lands as far the other side; a facing's direction agrees
{
  const apply = (m, p) => [0, 1, 2].map(i => m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3]);
  const n = [Math.SQRT1_2, Math.SQRT1_2, 0], at = [100, 50, 0], f = reflection(n, at);
  assert.ok(close(apply(f, at), at));
  assert.ok(close(apply(f, [at[0] + 10, at[1] + 10, 5]), [at[0] - 10, at[1] - 10, 5]));
  const g = reflection([1, 0, 0], [48, 0, 0]);
  assert.ok(close(apply(g, [10, 20, 30]), mirroredPoint([10, 20, 30], 0, 48)));
  const yaw = 5000, r = yaw * Math.PI / 32768, d = [Math.cos(r), Math.sin(r), 0];
  const mirrored = [0, 1, 2].map(i => g[i][0] * d[0] + g[i][1] * d[1] + g[i][2] * d[2]), y = mirroredYaw(yaw, 0) * Math.PI / 32768;
  assert.ok(close(mirrored, [Math.cos(y), Math.sin(y), 0], 1e-9), 'mirroredYaw is the direction reflected');
}

console.log('mirror rules: the axis flipped, sizes, tile planes, points, boxes, facings, diagonals and the reflection');
