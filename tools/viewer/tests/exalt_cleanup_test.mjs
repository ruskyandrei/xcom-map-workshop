// The same decisions as the native writer (test_exalt_cleanup.py).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { cleanupOf, cleanupTags, removedActors, savedCleanup, tidyCleanup, validCleanup, withChoice } from '../web/exalt_cleanup.js';
import { sortState, stateKey } from '../web/project.js';

const cases = JSON.parse(readFileSync(new URL('./exalt_cleanup_cases.json', import.meta.url)));
const toRows = set => set.rows.map(([name, actorClass, tag, template, location]) =>
  ({ actor: 'TheWorld.PersistentLevel.' + name, actorClass, tag, template, location }));
for (const set of cases.sets) {
  const rows = toRows(set), tags = cleanupTags(set.streams);
  assert.deepEqual([...tags].sort(), set.tags.map(t => t.toLowerCase()).sort(), set.description);
  for (const [doc, expected] of set.cases) {
    assert.ok(validCleanup(doc));
    const gone = removedActors(rows, tidyCleanup(doc), tags);
    assert.deepEqual([...gone], expected.map(i => rows[i].actor), `${set.streams}: ${JSON.stringify(doc)}`);
  }
}
const rows = toRows(cases.sets[0]);
for (const bad of cases.bad) assert.equal(validCleanup(bad), false);
assert.ok(cleanupTags(['DLC2_1_Portent_CovExt']).has('ext_deleteme'));
assert.ok(!cleanupTags(['DLC2_1_Portent_CovExt']).has('deleteme'));
assert.ok(cleanupTags(['URB_GasStation_CNH']).has('xcomalienpod_abduction'));
const legacy = { schemaVersion: 19, missions: [{ kind: 'CaptureAndHold' }] };
assert.deepEqual(cleanupOf(legacy), { mode: 'keep' });
assert.equal(cleanupOf({ ...legacy, schemaVersion: 20 }), null);
assert.equal(cleanupOf({ ...legacy, missions: [{ record: 1 }] }), null);
const name = rows[1].actor, edited = withChoice(null, name, 'keep');
assert.equal(withChoice(edited, name, 'auto'), null);
const state = { overrides: [], added: [] };
assert.notEqual(stateKey(sortState(state)), stateKey(sortState({ ...state, exaltCleanup: edited })));
assert.deepEqual(sortState({ ...state, exaltCleanup: edited }).exaltCleanup, edited);
// as saved: a choice naming a copy the project no longer has is dropped; the map's own actors' are kept, held or not
const PL = 'TheWorld.PersistentLevel.';
const chosen = { mode: 'game', actors: { [PL + 'Emitter_1_copy2']: 'keep', [PL + 'XComLevelActor_0_copy7']: 'remove',
                                         [PL + 'XComLevelActor_99']: 'keep' } };
assert.deepEqual(savedCleanup(chosen, [{ actor: PL + 'Emitter_1_copy2' }]),
                 { mode: 'game', actors: { [PL + 'Emitter_1_copy2']: 'keep', [PL + 'XComLevelActor_99']: 'keep' } });
assert.deepEqual(savedCleanup({ mode: 'game', actors: { [PL + 'XComLevelActor_0_copy7']: 'remove' } }, []), null);
assert.deepEqual(savedCleanup({ mode: 'keep', actors: { [PL + 'XComLevelActor_0_copy7']: 'remove' } }, []), { mode: 'keep' });
assert.equal(savedCleanup(null, []), null);
