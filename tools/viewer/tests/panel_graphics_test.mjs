// The inspector diagrams show editor units, including the cone's half-angle and the fade's starting distance.
import assert from 'node:assert/strict';
import { brushProfile, coneSector, soundProfile } from '../web/panel_graphics.js';

const circle = { shape: 'round', size: 192, depth: 60, turn: 35, hardness: 50 };
assert.deepEqual(brushProfile(circle), { width: 30, height: 30, round: true, angle: 0, hardness: 50 });
assert.equal(brushProfile({ ...circle, shape: 'square' }).round, false);
assert.deepEqual(brushProfile({ ...circle, size: 120, shape: 'ellipse' }),
                 { width: 30, height: 15, round: true, angle: 35, hardness: 50 });
assert.deepEqual(brushProfile({ ...circle, size: 1, depth: 192, shape: 'rectangle' }),
                 { width: 1, height: 30, round: false, angle: 35, hardness: 50 });

const [, x, y, lastX, lastY] = /^M6 48 L([\d.]+) ([\d.]+) A43 43 0 0 1 ([\d.]+) ([\d.]+) Z$/.exec(coneSector(60));
assert.ok(Math.abs(Number(x) - 27.5) < 1e-9);
assert.ok(Math.abs(Number(y) - (48 - 43 * Math.sqrt(3) / 2)) < 1e-9);
assert.equal(x, lastX);
assert.equal(Number(y) + Number(lastY), 96);

assert.equal(soundProfile(0, 750).x, 4);
assert.equal(soundProfile(300, 750).x, 109.6);
assert.equal(soundProfile(750, 750).x, 268);
for (const limits of [[300, 299], [-2, 1], [0, 0], [NaN, 100], [0, Infinity]]) {
  assert.equal(soundProfile(...limits), null);
}
