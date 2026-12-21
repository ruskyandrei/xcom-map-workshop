// Build options in the project, play and prefab dialogs and in the manager's full-build queue.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createBuildOptions, identitySummary, packageChoices } from '../web/build_options.js';

const off = { checked: false }, on = { checked: true };
assert.deepEqual(packageChoices(off, off), { packageOptions: { compact: false, paint256: false } });
assert.deepEqual(packageChoices(on, off), { packageOptions: { compact: true, paint256: false } });
assert.deepEqual(packageChoices(off, on), { packageOptions: { compact: false, paint256: true } });
assert.deepEqual(packageChoices(on, on), { packageOptions: { compact: true, paint256: true } });
assert.deepEqual(packageChoices(off, off, true), {});
assert.deepEqual(packageChoices(off, on, true), { packageOptions: { paint256: true } });
assert.deepEqual(packageChoices(on, off, true), { packageOptions: { compact: true } });
assert.deepEqual(packageChoices(on, on, true), { packageOptions: { compact: true, paint256: true } });

class Control extends EventTarget {
  checked = false;
  value = '';
  dataset = {};
  classList = { toggle() {} };
  children = [];
  get childElementCount() { return this.children.length; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  setAttribute() {}
  focus() {}
  contains() { return false; }
  querySelectorAll() { return []; }
  toggle() { this.checked = !this.checked; this.onchange?.(); }
}
const controls = names => Object.fromEntries(names.split(/\s+/).map(name => [name, new Control()]));
globalThis.location = { search: '' };
globalThis.document = { createElement: () => new Control() };
const { createProjectManager } = await import('../web/manager.js');

test('compression and paint independently follow Bake until explicitly chosen in this opening', () => {
  const els = controls('root form title note bake bakeRow mapBakeHelp testBakeHelp compactRow compact paintRow paint256 estimate last ok cancel close');
  const panel = createBuildOptions({ els });
  let sent;
  const show = options => panel.show({ onBuild: value => { sent = value; }, ...options });
  const submit = () => { els.form.onsubmit({ preventDefault() {} }); return sent; };
  const settings = () => [els.bake.checked, els.compact.checked, els.paint256.checked];
  show();
  assert.deepEqual(settings(), [false, false, false]);
  const quick = els.estimate.textContent;
  els.bake.toggle();
  assert.deepEqual(settings(), [true, true, true]);
  assert.notEqual(els.estimate.textContent, quick);
  els.bake.toggle();
  assert.deepEqual(settings(), [false, false, false]);
  els.paint256.toggle();
  els.bake.toggle();
  assert.deepEqual(settings(), [true, true, true]);
  els.bake.toggle();
  assert.deepEqual(settings(), [false, false, true]);
  assert.deepEqual(submit().packageOptions, { paint256: true });
  show({ bake: true });
  assert.deepEqual(settings(), [true, true, true]);
  assert.deepEqual(submit().packageOptions, { compact: true, paint256: true });
  show({ bake: true });
  els.paint256.toggle();
  els.bake.toggle();
  assert.deepEqual(settings(), [false, false, false]);
  els.bake.toggle();
  assert.deepEqual(submit().packageOptions, { compact: true, paint256: false });
  show({ bake: true });
  els.compact.toggle();
  els.bake.toggle();
  assert.deepEqual(settings(), [false, false, false]);
  els.bake.toggle();
  assert.deepEqual(submit(), { quick: false, mission: null, saving: false, packageOptions: { compact: false, paint256: true } });
  show();
  els.compact.toggle();
  els.bake.toggle();
  assert.deepEqual(settings(), [true, true, true]);
  els.bake.toggle();
  assert.deepEqual(submit(), { quick: true, mission: null, saving: false, packageOptions: { compact: true } });
  show();
  els.compact.toggle();
  els.paint256.toggle();
  els.cancel.onclick();
  show();
  assert.deepEqual(submit(), { quick: true, mission: null, saving: false });
  for (const mode of [{ build: false }, { prefabTest: true }]) {
    show(mode);
    assert.ok(els.compactRow.hidden && els.paintRow.hidden);
    els.bake.toggle();
    assert.deepEqual(settings(), [true, false, false]);
    assert(!('packageOptions' in submit()));
  }
  show({ last: 'Play last build', onLast: value => { sent = value; } });
  els.bake.toggle();
  els.paint256.toggle();
  els.last.onclick();
  assert.deepEqual(sent, { mission: null, saving: false });
});

test('the disk estimate sees the three effective values after each update on a map build only', () => {
  const els = controls('root form title note bake bakeRow mapBakeHelp testBakeHelp compactRow compact paintRow paint256 estimate last ok cancel close');
  const panel = createBuildOptions({ els }), updates = [];
  function sizeOf(options) {
    assert.equal(els.root.hidden, false);
    updates.push(options);
  }
  panel.show({ sizeOf });
  els.bake.toggle();
  els.paint256.toggle();
  els.compact.toggle();
  els.bake.toggle();
  els.cancel.onclick();
  panel.show({ build: false, sizeOf });
  els.cancel.onclick();
  panel.show({ prefabTest: true, sizeOf });
  els.bake.toggle();
  els.cancel.onclick();
  panel.show({ bake: true, sizeOf });
  assert.deepEqual(updates, [
    { quick: true, compact: false, paint256: false },
    { quick: false, compact: true, paint256: true },
    { quick: false, compact: true, paint256: false },
    { quick: false, compact: false, paint256: false },
    { quick: true, compact: false, paint256: false },
    { quick: false, compact: true, paint256: true },
  ]);
});

test('manager captures choices before saving, keeps them on refusal and resets after enqueue or reopen', async () => {
  const els = controls('root form close search show newFolder move sort all shownLabel list count pickNone allModes picked message '
    + 'pack projectFiles install where build compact paint256 queueBox queueLive');
  els.root.hidden = true;
  els.sort.value = 'name';
  const projects = [{ id: 'b', name: 'B' }, { id: 'a', name: 'A' }, { id: 'x', error: 'missing' }];
  const requests = [];
  let save = () => true, refused = false;
  const queue = { state: { state: 'idle' }, setOpen() {}, async send(action, body) {
    requests.push({ action, body });
    if (refused) throw Error('Queue changed');
    return { appended: body.projects, reset: [], alreadyQueued: [], queue: this.state };
  } };
  const manager = createProjectManager({ els, queue, mapLabel: x => x, ensureSaved: () => save(),
    api: { list: async () => ({ projects }) } });
  const settings = () => [els.compact.checked, els.paint256.checked];
  try {
    await manager.show();
    assert.deepEqual(settings(), [true, true]);
    els.all.toggle();
    await els.build.onclick();
    assert.deepEqual(requests.pop(), { action: 'add', body: { projects: ['a', 'b'], packageOptions: { compact: true, paint256: true } } });
    els.compact.toggle();
    els.paint256.toggle();
    refused = true;
    await els.build.onclick();
    assert.deepEqual(settings(), [false, false]);
    refused = false;
    let resume;
    save = () => new Promise(resolve => { resume = resolve; });
    const pending = els.build.onclick();
    assert.ok(els.compact.disabled && els.paint256.disabled);
    manager.close();
    await manager.show();
    assert.deepEqual(settings(), [true, true]);
    resume(true);
    await pending;
    assert.deepEqual(requests.pop().body.packageOptions, { compact: false, paint256: false });
    assert.ok(!els.compact.disabled && !els.paint256.disabled);
    els.compact.toggle();
    save = () => true;
    await els.build.onclick();
    assert.deepEqual(requests.pop().body.packageOptions, { compact: false, paint256: true });
    assert.deepEqual(settings(), [true, true]);
    els.paint256.toggle();
    await els.build.onclick();
    assert.deepEqual(requests.pop().body.packageOptions, { compact: true, paint256: false });
    assert.deepEqual(settings(), [true, true]);
  } finally { manager.close(); }
});

const plain = { id: 0, display: 'Quay (Bar) |0', family: 'URB_Bar' };
const added = { id: 'TerrorSite', display: 'Quay (Terror) |0', family: 'URB_Bar' };
const settings = (rows, extra = {}) => ({ mode: 'variant', errors: [], warnings: [], rows, ...extra });
const prior = [{ ...added, missions: ['TerrorSite'] }, { ...plain, missions: [0] }];
const summary = (plan, previous, source = {}) => identitySummary({ plan, previous }, source);

const untouched = summary(settings([plain, added]), prior);
assert.match(untouched.heading, /Variant.*Replace original/);
assert.match(untouched.current, /Quay \(Bar\).*1 more.*URB_Bar/);
assert.equal(untouched.prior, undefined, 'reordering keeps both names');
assert.equal(summary(settings([plain, added]), [prior[1]]).prior, undefined, 'adding a mission keeps the old one');
assert.match(summary(settings([plain]), [], { imported: true }).heading, /Additional only/);

const current = { ...added, display: 'Quay (Pier Seven, Terror) |0', family: 'Quay' };
const renamed = summary(settings([plain, current], { mode: 'independent' }), prior);
assert.match(renamed.heading, /Independent.*Additional only/);
assert.match(renamed.prior, /Last build.*Quay \(Terror\).*URB_Bar/);
assert.match(renamed.current, /This build.*Pier Seven.*Family Quay/);
assert.match(renamed.warning, /Older saves/);
assert.match(summary(settings([{ ...plain, family: 'Different' }]), [prior[1]]).prior, /URB_Bar/);
assert.equal(summary(settings([], { errors: ['Change missions.'] }), prior).warning, 'Change missions.');
const starter = summary(settings([current], { mode: 'independent' }), [], { blank: true });
assert.match(starter.heading, /Independent.*Additional only/);
assert.equal(starter.warning, '');
assert.match(summary(settings([current], { mode: 'independent' }), prior, { blank: true }).warning, /Older saves/);
assert.equal(summary(settings([], { errors: ['Change missions.'] }), [], { blank: true }).warning, 'Change missions.');
