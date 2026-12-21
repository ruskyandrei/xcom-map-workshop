// Settings kept per browser (web/storage.js, review finding 56): one key style, `workshop.<name>`; a value kept under
// an older name is read once and moved to the new one; blocked storage reads null and drops writes. A tab's own values
// (recallSession, rememberSession, forgetSession; follow-up 3.20) the same, with no older names.
// Run: node tools/viewer/tests/storage_test.mjs
import assert from 'node:assert/strict';
import { forget, forgetSession, keepView, oldKey, paintPicture, recall, recallSession, remember, rememberSession, rememberView, savingDefault, viewDefault } from '../web/storage.js';
import { createHash } from 'node:crypto';

const kept = new Map();
globalThis.localStorage = { getItem: k => (kept.has(k) ? kept.get(k) : null), setItem: (k, v) => kept.set(k, String(v)),
                            removeItem: k => kept.delete(k) };

// the older names
assert.equal(oldKey('workshop.flyKeys'), 'viewer.flyKeys');
assert.equal(oldKey('workshop.gameMapsGroup'), 'gameMapsGroup');
assert.equal(oldKey('workshop.managerProjectFiles'), 'xcom-map-workshop.manager.projectFiles');
assert.equal(oldKey('workshop.fold.spawnabout'), 'viewer.fold.spawnabout');
assert.equal(oldKey('workshop.playArea'), null);

// a value under the old name is moved to the new one, once
kept.set('viewer.moveSpeed', '0.5');
assert.equal(recall('workshop.moveSpeed'), '0.5');
assert.deepEqual([...kept], [['workshop.moveSpeed', '0.5']]);
kept.set('viewer.moveSpeed', '2');                  // (an old page writing again doesn't win over the new name)
assert.equal(recall('workshop.moveSpeed'), '0.5');
// nothing under either name; a key with no older name
assert.equal(recall('workshop.turnSpeed'), null);
assert.equal(recall('workshop.playArea'), null);
remember('workshop.playArea', '1');
assert.equal(recall('workshop.playArea'), '1');
forget('workshop.playArea');
assert.equal(recall('workshop.playArea'), null);

// Preferences are independent and opt-in.
rememberView('snap', 'fine');
assert.equal(viewDefault('snap'), null);
remember('workshop.keepView', '1');
for (const [key, choice] of [['snap', 'fine'], ['look', 'game'], ['scene', 'interior']]) {
  rememberView(key, choice);
  assert.equal(viewDefault(key), choice);
}
assert.equal(savingDefault(), false);
remember('workshop.saveDefault', '1');
remember('workshop.keepView', '0');
assert.equal(viewDefault('look'), null);
assert.equal(savingDefault(), true);

// blocked storage: nothing read, nothing thrown
globalThis.localStorage = { getItem: () => { throw new Error('blocked'); }, setItem: () => { throw new Error('blocked'); },
                            removeItem: () => { throw new Error('blocked'); } };
assert.equal(recall('workshop.flyKeys'), null);
assert.equal(keepView(), false);
assert.equal(savingDefault(), false);
remember('workshop.flyKeys', '1');
forget('workshop.flyKeys');

// a tab's own (sessionStorage): the same, with no older names
const tab = new Map();
globalThis.sessionStorage = { getItem: k => (tab.has(k) ? tab.get(k) : null), setItem: (k, v) => tab.set(k, String(v)),
                              removeItem: k => tab.delete(k) };
assert.equal(recallSession('workshop.prefabTest'), null);
rememberSession('workshop.prefabTest', 'abc');
assert.equal(recallSession('workshop.prefabTest'), 'abc');
forgetSession('workshop.prefabTest');
assert.deepEqual([...tab], []);
globalThis.sessionStorage = globalThis.localStorage;      // (blocked)
assert.equal(recallSession('workshop.prefabTest'), null);
rememberSession('workshop.prefabTest', 'abc');
forgetSession('workshop.prefabTest');
delete globalThis.sessionStorage;                         // (missing)
assert.equal(recallSession('workshop.updated.URB_Bar'), null);
rememberSession('workshop.updated.URB_Bar', '1');

// Keep only bounded images, re-check each digest on a hit, and tolerate eviction and blocked storage.
const files = new Map(), home = 'http://localhost/';
globalThis.location = { href: home };
const cache = {
  keys: async () => [...files.keys()].map(url => ({ url })),
  match: async key => files.get(key)?.clone(),
  delete: async key => files.delete(key),
  put: async (key, response) => files.set(key, response),
};
globalThis.caches = { open: async () => cache };
const url = value => '/generated/baked-pages/' + createHash('sha256').update(value).digest('hex') + '.png';
let downloaded = 0;
const picture = value => paintPicture(url(value), async () => { downloaded++; return new Blob([value]); });
assert.equal(await (await picture('one')).text(), 'one');
assert.equal(await (await picture('one')).text(), 'one');
assert.equal(downloaded, 1);
const first = new URL(url('one'), home).href;
files.set(first, new Response('damaged'));
assert.equal(await (await picture('one')).text(), 'one');
assert.equal(downloaded, 2);
files.delete(first);
assert.equal(await (await picture('one')).text(), 'one');
assert.equal(downloaded, 3);
for (let i = 0; i < 256; i++) await picture('page' + i);
assert.equal(files.size, 256);
assert(!files.has(first));
cache.put = async () => { throw Error('full'); };
assert.equal(await (await picture('next')).text(), 'next');
delete globalThis.caches;
const blocked = await import('../web/storage.js?blocked');
assert.equal(await (await blocked.paintPicture(url('x'), () => new Blob(['x']))).text(), 'x');
console.log('storage: ok');
