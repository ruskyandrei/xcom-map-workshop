// A project's Long War patch level records (schema 19; the patch levels plan, Part D): project.js validPatches,
// validPatchRecord, tidyPatches and validOverride's `area` form on the cases projects.py's valid_patches,
// patch_problem and valid_area pass too (tests/project_patches_cases.json; test_projects.py PatchCases reads the
// same file).
// Run: node tools/viewer/tests/project_patches_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { SCHEMA_VERSION, sortState, stateKey, tidyPatches, validArea, validOverride, validPatchRecord, validPatches } from '../web/project.js';

const cases = JSON.parse(readFileSync(new URL('./project_patches_cases.json', import.meta.url), 'utf8'));

assert.equal(SCHEMA_VERSION, 22);

// the whole record: whether the server takes it, and what the page saves of it
assert.ok(cases.patches.length >= 15);
for (const c of cases.patches) {
  assert.equal(validPatches(c.value), c.valid, JSON.stringify(c.value));
  if ('tidy' in c) assert.deepEqual(tidyPatches(c.value), c.tidy, JSON.stringify(c.value));
}
// one level's record
for (const c of cases.levels)
  assert.equal(validPatches({ [c.name]: c.record }), c.valid, `${c.name} ${JSON.stringify(c.record)}`);
assert.equal(validPatchRecord({ off: true, script: false }), true);
// an override's area: alone with its target in a stream, never with a pose, a delete or values
for (const c of cases.overrides) assert.equal(validOverride(c.record), c.valid, JSON.stringify(c.record));
assert.equal(validArea({ centre: [0, 0, 0], radius: 1 }), true);
assert.equal(validArea({ centre: [0, 0, NaN], radius: 1 }), false);

// the state the page saves: `patches` tidied beside the rest, and a change of it a change of the state's key
const state = { overrides: [], added: [], groups: [], areaLightBindings: [], patches: { patch_bar: { skip: ['B', 'A'] } } };
assert.deepEqual(sortState(state).patches, { patch_bar: { skip: ['A', 'B'] } });
assert.equal(sortState({ ...state, patches: { patch_bar: {} } }).patches, null);
assert.notEqual(stateKey(state), stateKey({ ...state, patches: { patch_bar: { off: true } } }));
assert.equal(stateKey({ ...state, patches: null }), stateKey({ ...state, patches: {} }));

console.log('project_patches_test: ok');
