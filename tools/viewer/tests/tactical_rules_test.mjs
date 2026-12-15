import assert from 'node:assert/strict';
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
