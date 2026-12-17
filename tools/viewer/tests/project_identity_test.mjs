// Identity participates in recovery and unsaved-change comparisons without depending on JSON key order.
import assert from 'node:assert/strict';
import { independentIdentity, sortState, stateKey } from '../web/project.js';

const original = { overrides: [], added: [] };
const policy = { mode: 'independent', title: 'Pier 7', includeMiniMods: true };
const saved = sortState({ ...original, mapIdentity: policy });
assert.deepEqual(independentIdentity(), { mode: 'independent' });
assert.deepEqual(independentIdentity(saved.mapIdentity), { mode: 'independent', title: 'Pier 7' });
assert.equal(sortState(original).mapIdentity, null);
assert.equal(stateKey(original), stateKey({ ...original, mapIdentity: null }));
assert.deepEqual(saved.mapIdentity, policy);
assert.notEqual(saved.mapIdentity, policy);
assert.equal(stateKey(saved), stateKey({ ...saved, mapIdentity: { title: 'Pier 7', includeMiniMods: true, mode: 'independent' } }));
for (const change of [null, { mode: 'independent' }, { ...policy, title: 'Pier 8' }, { ...policy, borrowPicture: true },
                      { ...policy, includeMiniMods: undefined }]) {
  assert.notEqual(stateKey(saved), stateKey({ ...saved, mapIdentity: change }));
}
