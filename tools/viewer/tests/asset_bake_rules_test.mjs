// The asset view's Bake preview (web/asset_bake_rules.js; stage L3b): what a request gives the server, what makes a
// preview stale and how it is said, the light chip's words and the cost said before a bake.
// Run: node tools/viewer/tests/asset_bake_rules_test.mjs
import assert from 'node:assert/strict';
import { BAKE_FIELDS, bakeRequest, chipLine, chipState, costWords, staleReasons, startProblem } from '../web/asset_bake_rules.js';

const base = { name: 'Crate', tags: ['Prop'], size: 1, pivot: [0, 0, 0], slots: [{ name: 'Wood', glow: 1 }], collision: { mode: 'hulls' },
               light: { density: 0.2 }, flags: null };
const record = { revision: 3, digest: 'd'.repeat(64) };
const stage = { sun: { rotation: [-9102, -24576, 0], color: [255, 245, 215], brightness: 1.1 }, light: null };
const req = edit => bakeRequest({ record, base, edit, stage, turn: 0 });

// the request: only the fields that shape the bake, where they differ from the saved model's (a rename is no change)
assert.deepEqual(req(structuredClone(base)).changes, {});
assert.deepEqual(req({ ...structuredClone(base), name: 'Box', tags: [] }).changes, {});
assert.deepEqual(req({ ...structuredClone(base), size: 1.5 }).changes, { size: 1.5 });
assert.deepEqual(BAKE_FIELDS, ['size', 'pivot', 'slots', 'collision', 'light', 'flags']);
assert.equal(req(base).revision, 3);

// stale: each input named once, a save or reimport the one reason
const now = req({ ...structuredClone(base), size: 1.5 });
assert.deepEqual(staleReasons(now, now), []);
assert.deepEqual(staleReasons(req(base), now), ['its size']);
assert.deepEqual(staleReasons(now, { ...now, stage: { ...stage, sun: { ...stage.sun, rotation: [0, 0, 0] } } }), ['the sun']);
assert.deepEqual(staleReasons(now, { ...now, stage: { ...stage, map: 'URB_Bar' } }), ['the map\'s sky light']);
assert.deepEqual(staleReasons(now, { ...now, stage: { ...stage, light: { location: [0, 0, 0] } } }), ['the test light switched on']);
assert.deepEqual(staleReasons(now, { ...now, turn: 1 }), ['its turn']);
assert.deepEqual(staleReasons(now, { ...now, revision: 4 }), ['the model was saved or reimported since']);
assert.deepEqual(staleReasons(null, now), []);

// the chip: live, baking with its progress, baked, stale with its reasons, failed
assert.equal(chipState({}).words, 'Live light');
const busy = chipState({ job: { state: 'running', progress: { done: 9, total: 18 }, stage: 'copying and relighting' } });
assert.deepEqual([busy.words, busy.tone], ['Baking 50%', 'busy']);
assert.match(busy.tip, /copying and relighting/);
assert.deepEqual([chipState({ shown: true }).words, chipState({ shown: true }).tone], ['Baked', 'baked']);
assert.equal(chipState({ shown: true, kept: true }).words, 'Baked (kept)');
assert.match(chipState({ shown: true, look: 'neutral' }).tip, /Game look/);
const stale = chipState({ stale: ['its size', 'the sun'] });
assert.deepEqual([stale.words, stale.tone], ['Live light', 'stale']);
assert.match(stale.tip, /its size and the sun changed/);
assert.equal(chipLine({ stale: ['its size'] }), 'Stale: its size changed');
assert.equal(chipLine({ error: 'the slot is busy' }), 'Not baked: the slot is busy');
assert.equal(chipLine({}), '');
assert.equal(chipState({ error: 'x' }).tone, 'warn');

// the cost said before it runs
assert.match(costWords({ seconds: 12.4, from: 'last' }), /about 10 s \(as the last one took/);
assert.match(costWords({ seconds: 41, from: 'size' }), /about 40 s \(a first one, by the model's size\)/);
assert.match(costWords({ seconds: 300, from: 'size' }), /about 5 min/);
assert.match(costWords(null), /a minute or so/);
assert.equal(startProblem({ open: true, readOnly: null }), null);
assert.match(startProblem({ open: true, readOnly: { words: 'newer' } }), /read only/);
console.log('asset_bake_rules_test: ok');
