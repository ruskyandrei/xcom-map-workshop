import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { joinWallCap } from '../web/wall_cap_join.js';

const cases = JSON.parse(readFileSync(new URL('./wall_cap_join_cases.json', import.meta.url)));
for (const test of cases) {
  const piece = (location, yaw, half, length, height, more) => ({
    location, rotation: [0, yaw, 0], generated: {kind: 'fracWall', version: 5, wall: {
      free: 1, x0: 0, x1: length, y0: -half, y1: half, z0: 0, z1: height, openings: [], ...more,
    }},
  });
  const pair = [piece(test.loc ?? [0, 0, 72], test.other ?? test.yaw ?? 0, 33, 334, 12, test.upper),
                piece([0, 0, 0], test.yaw ?? 0, 28, 328, 72, test.lower)];
  Object.assign(pair[0], test.state);
  Object.assign(pair[0].generated, test.generated);
  const before = structuredClone(pair);
  const plan = joinWallCap(pair);
  assert.deepEqual(before, pair, test.name);
  if (!test.cap) assert.ok(plan.refused, test.name);
  else {
    assert.equal(plan.support, 1, test.name);
    assert.deepEqual(plan.generated.wall.cap, test.cap, test.name);
    assert.equal(plan.trimChanged, Boolean(test.changed), test.name);
    assert.equal(plan.generated.wall.z1, 72, test.name);
  }
}
