import assert from 'node:assert/strict';
import { createMovement } from '../web/tactical_movement.js';
import { address, shotWords, localRow, viewGrid } from '../web/tactical_rules.js';

const g = viewGrid({ corner: [100,200,16], dims: [8,8,5], levels: [4,0,0,5,0] },
                   { translation: [196,392,16], tile: [1,2] });
assert.deepEqual(g.corner, [-96,-192,0]);
assert.equal(address([3,4,3], g.offset), '2, 2, 3');
assert.deepEqual(localRow({ location: [200,400,32] }, g).location, [4,8,16]);

const shot = { los:'clear', standingVisible:true, flank:'yes', shooterLean:'left', effectiveCover:'none', coverReason:'flanked' };
assert.equal(shotWords(shot).los, 'Clear');
assert.equal(shotWords(shot).shot, 'Flanking');
assert.equal(shotWords({...shot, flank:'not-applicable', coverReason:'open'}).shot, 'Open');
assert.equal(shotWords({...shot, flank:'no', effectiveCover:'high'}).shot, 'High cover');
assert.equal(shotWords({los:'blocked', effectiveCover:'no-shot'}).shot, 'No shot');
assert.equal(shotWords({los:'not-applicable', coverReason:'occupied-level'}).los, 'Solid tile');
assert.equal(shotWords({...shot, standingVisible:false}).los, 'Via left lean');
assert.equal(shotWords({...shot, effectiveCover:'low', selectedFace:'E'}).active, 'E');
assert.equal(shotWords(shot).active, null);

// A shorter replacement car frees two stops. Its old footprint has no stored paths.
const start = [2,3,0], near = [2,2,0], far = [2,1,0];
const controls = { tacRoute: { hidden: false }, tacMobility: { value: '8.0' } };
let painted, trip;
const movement = createMovement({
  $: id => controls[id], rowAt: () => ({ status: 'stop' }),
  overlay: {
    paint: tiles => { painted = tiles.map(r => r.tile); },
    route: (a, b, result) => { trip = result; },
  },
  ask: async (op, { basis }) => {
    const tiles = basis === 'predicted' ? [start, near, far] : [start];
    return op === 'range' ? { tiles: tiles.map(tile => ({ tile })) } : { basis, tiles, legs: [], withinBudget: true };
  },
});
for (const source of [{ mode: 'quick' }, { mode: 'baked' }, { placement: {} }, { original: true }]) {
  movement.reset();
  movement.show(start, source);
  movement.pick(far);
  await Promise.resolve();
  assert.deepEqual(painted, source.original ? [start] : [start, near, far]);
  assert.equal(trip.basis, source.original ? 'stored' : 'predicted');
  assert.deepEqual(trip.tiles, painted);
}
