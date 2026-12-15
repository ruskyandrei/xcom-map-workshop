import assert from 'node:assert/strict';
import { address, shotWords, localRow, pickLevel, probe, viewGrid } from '../web/tactical_rules.js';

const g = viewGrid({ corner: [100,200,16], dims: [8,8,5], levels: [4,0,0,5,0] },
                   { translation: [196,392,16], tile: [1,2] });
assert.deepEqual(probe(g, 0, 0, 3), [1,2,3]);
assert.equal(probe(g, -97, 0, 0), null);
assert.equal(address([3,4,3], g.offset), '2, 2, 3');
assert.equal(pickLevel(g, 172), 3);
assert.deepEqual(localRow({ location: [200,400,32] }, g).location, [4,8,16]);

const shot = { los:'clear', standingVisible:true, flank:'yes', shooterLean:'left', effectiveCover:'none', coverReason:'flanked' };
assert.equal(shotWords(shot).los, 'Clear');
assert.equal(shotWords(shot).flank, 'Yes via left lean');
assert.equal(shotWords({...shot, standingVisible:false}).los, 'Via left lean');
assert.equal(shotWords({...shot, effectiveCover:'low', selectedFace:'E'}).active, 'E');
assert.equal(shotWords(shot).active, null);
