// The Size tool's rules (size_rules.js, the size tool plan's stage Z2): a face drag's length in Snap's steps and never
// through zero, a typed length, the factors on a piece's own axes for a frame's (or none where that needs shear), and
// the panel's words.
import assert from 'node:assert/strict';
import { FLAT, LEAST_SIZE, draggedLength, factorText, lengthText, ownFactors, resized, typedLength, unsizedKeepingMirror } from '../web/size_rules.js';

const near = (a, b, why) => assert.ok(Math.abs(a - b) < 1e-9, `${why ?? ''} ${a} against ${b}`);
assert.ok(LEAST_SIZE > 0 && FLAT > 0);
// a face dragged: smoothly with no step, in whole steps from where it started with one, never below the least size
near(draggedLength(72.6, 23.3), 95.9);
near(draggedLength(72.6, 50, 96), 168.6, 'about half a tile or more: a whole tile');
near(draggedLength(72.6, 40, 96), 72.6, 'less than half a tile: none');
near(draggedLength(72.6, -500), LEAST_SIZE, 'smoothly in to the least size, never through zero');
near(draggedLength(20, -200, 96), 20, 'a step that would pass through zero is not taken');
near(draggedLength(200, -200, 96), 8, 'the step that keeps it');
near(draggedLength(100, -150, 24), 4);
// a typed length: as typed with no step, in steps from where it stands with one, never below the least size
near(typedLength(33.3, 63.7), 33.3);
near(typedLength(100, 63.7, 24), 111.7);
near(typedLength(-5, 10), LEAST_SIZE);
// typed below the least size with Snap on: kept where a drag keeps it, at the nearest step above it (20 with 24 steps
// stays 20: a whole step in would cross zero), never at the least size off the step
for (const [typed, current, step] of [[1, 20, 24], [-30, 50, 24], [3, 100, 8]]) {
  near(typedLength(typed, current, step), draggedLength(current, typed - current, step));
}
near(typedLength(1, 20, 24), 20);
near(typedLength(1, 50, 24), 2);
// Reset size and a mirror agree: a mirror alone is not sized (the button off), a mirror sized is, and its reset keeps
// the mirror; a plain size resets to none
assert.ok(!resized(null) && !resized([1, 1, 1]) && !resized([-1, 1, 1]) && resized([-2, 1, 1]) && resized([1, 1.5, 1]));
assert.deepEqual(unsizedKeepingMirror([-2, 1, 1]), [-1, 1, 1]);
assert.deepEqual(unsizedKeepingMirror([1, -0.5, 3]), [1, -1, 1]);
assert.equal(unsizedKeepingMirror([2, 1, 0.5]), null);

// factors on a piece's own axes: square to the frame, each its own axis's; turned about z, equal factors across the
// turn; a factor alike on all three, any piece; anything else needs shear
{
  const square = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  assert.deepEqual(ownFactors(square, [2, 1, 1]), [2, 1, 1]);
  const quarter = [[0, 1, 0], [-1, 0, 0], [0, 0, 1]];          // its x along the frame's y
  assert.deepEqual(ownFactors(quarter, [2, 3, 1]), [3, 2, 1]);
  const c = Math.cos(0.5), s = Math.sin(0.5), turned = [[c, s, 0], [-s, c, 0], [0, 0, 1]];
  assert.equal(ownFactors(turned, [2, 1, 1]), null, 'turned about z, sized along x: shear');
  assert.deepEqual(ownFactors(turned, [2, 2, 0.5]), [2, 2, 0.5], 'equal across the turn: fine');
  assert.deepEqual(ownFactors([[0.6, 0, 0.8], [0, 1, 0], [-0.8, 0, 0.6]], [1.5, 1.5, 1.5]), [1.5, 1.5, 1.5], 'alike on all three: any piece');
}

// the panel's words: units to 1/100, a factor to 1/1000 with its sign aside
assert.equal(lengthText(72.638), '72.64');
assert.equal(lengthText(96), '96');
assert.equal(factorText(2.3214), '2.3214');
assert.equal(factorText(-0.00005), '0.00005');
assert.equal(factorText(-1), '1');

console.log('size rules: a face drag in steps and never through zero, a typed length, factors on own axes or shear, words');
