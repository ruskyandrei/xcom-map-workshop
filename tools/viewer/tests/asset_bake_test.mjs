// The asset view's Bake preview and a save of its model (web/asset_bake.js; F-971): a look for a kept preview is never
// in flight while the model's save is sent, nor asked while the save is under way, and the dock's Bake preview waits
// for it: the server answers a bake of the revision a save replaces 409 (asset-changed), which the browser logs as a
// failed request. Every answer is the test's own, held until it says.
// Run: node tools/viewer/tests/asset_bake_test.mjs
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const { createAssetBake } = await import('../web/asset_bake.js');

// each POST /assets/bakes asked, its answer held: { body, answer() }
const asked = [];
const reply = body => ({ ok: true, status: 200, json: async () => body });
globalThis.fetch = (url, init = {}) => {
  const path = String(url);
  if (path === '/assets/bakes' && init.method === 'POST') {
    return new Promise(resolve => asked.push({ body: JSON.parse(init.body), answer: () => resolve(reply({ state: 'none' })) }));
  }
  if (path.startsWith('/assets/bakes.json')) return Promise.resolve(reply({ estimate: null, running: null }));
  throw new Error(`not asked in this test: ${init.method ?? 'GET'} ${path}`);
};
const els = new Map();
const $ = id => {
  if (!els.has(id)) els.set(id, { textContent: '', title: '', dataset: {}, hidden: false, disabled: false });
  return els.get(id);
};
let record = { revision: 1, digest: 'one' };
const bake = createAssetBake({ $, flashHint() {}, hasExtension: () => false, now: () => ({ aid: 'crate', record, base: {}, edit: {}, readOnly: false }),
                               parts: () => [], stage: () => ({}), turn: () => 0, look: () => 'game' });
const settle = (ms = 0) => new Promise(r => setTimeout(r, ms));

// the model opened: a look asked of revision 1, its answer not come
bake.loaded();
await settle();
assert.deepEqual(asked.map(a => a.body.revision), [1]);

// a save begins: it is sent only once that look is answered
let sent = false;
const sending = Promise.resolve(bake.saving()).then(() => { sent = true; });
await settle(20);
assert.equal(sent, false, 'a save is sent while a look of the revision it replaces is in flight');
asked[0].answer();
await sending;
assert.equal(sent, true);

// while it is under way: an edit's look and the dock's Bake preview wait
bake.changed();
await settle(300);
const pressed = bake.bake();
await settle(20);
assert.equal(asked.length, 1, 'a look or a bake asked while the save is under way');

// saved and read again (revision 2): one look, then the bake pressed meanwhile, each of the revision the save gave
record = { revision: 2, digest: 'two' };
bake.loaded();
await settle();
assert.equal(asked.length, 1, 'the model read again looks once its save has ended');
bake.saved();
await settle();
assert.deepEqual(asked.map(a => [a.body.revision, Boolean(a.body.look)]), [[1, true], [2, true], [2, false]]);
for (const a of asked.slice(1)) a.answer();
await pressed;

// a save that fails ends too: looks are asked again
bake.saving();
bake.saved();
bake.changed();
await settle(300);
assert.equal(asked.length, 4);
asked[3].answer();
console.log('asset_bake_test: ok');
