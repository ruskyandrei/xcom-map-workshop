// Build options in the project, play and prefab dialogs and in the manager's full-build queue.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createBuildOptions, identitySummary, packageChoices } from '../web/build_options.js';

const off = { checked: false }, on = { checked: true };
assert.deepEqual(packageChoices(off), { packageOptions: { paint256: false } });
assert.deepEqual(packageChoices(on), { packageOptions: { paint256: true } });
assert.deepEqual(packageChoices(off, true), {});
assert.deepEqual(packageChoices(on, true), { packageOptions: { paint256: true } });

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

const buildControls = () => controls('root form title note bake bakeRow testBakeHelp paintRow paint256 estimate last ok cancel close');

test('a matching build keeps Play last as the default until Rebuild first opens and resets on the next play', () => {
  const els = { ...buildControls(), ...controls('rebuild rebuildToggle consequence quick quickName paint512') };
  els.rebuildToggle.lastElementChild = {};
  const panel = createBuildOptions({ els });
  const calls = [], updates = [];
  const show = () => panel.show({ last: 'Play last build', ok: 'Build and play', sizeOf: choices => updates.push(choices),
    onBuild: value => calls.push(['build', value]), onLast: value => calls.push(['last', value]) });
  const submit = () => els.form.onsubmit({ preventDefault() {} });
  show();
  assert.ok(els.ok.hidden && !els.last.hidden && !els.rebuild.open);
  assert.equal(updates.at(-1), null);
  submit();
  show();
  els.rebuild.open = true;
  els.rebuild.ontoggle();
  assert.ok(!els.ok.hidden && els.last.hidden);
  els.bake.toggle();
  assert.deepEqual(updates.at(-1), { quick: false, compact: true, paint256: true });
  submit();
  show();
  assert.ok(els.ok.hidden && !els.last.hidden && !els.rebuild.open);
  assert.deepEqual(calls, [['last', { mission: null, saving: false }],
    ['build', { quick: false, mission: null, saving: false, packageOptions: { paint256: true } }]]);
  els.cancel.onclick();
});

test('paint follows Bake until explicitly chosen in this opening', () => {
  const els = buildControls();
  const panel = createBuildOptions({ els });
  let sent;
  const show = options => panel.show({ onBuild: value => { sent = value; }, ...options });
  const submit = () => { els.form.onsubmit({ preventDefault() {} }); return sent; };
  const settings = () => [els.bake.checked, els.paint256.checked];
  show();
  assert.deepEqual(settings(), [false, false]);
  const quick = els.estimate.textContent;
  els.bake.toggle();
  assert.deepEqual(settings(), [true, true]);
  assert.notEqual(els.estimate.textContent, quick);
  els.bake.toggle();
  assert.deepEqual(settings(), [false, false]);
  els.paint256.toggle();
  els.bake.toggle();
  assert.deepEqual(settings(), [true, true]);
  els.bake.toggle();
  assert.deepEqual(settings(), [false, true]);
  assert.deepEqual(submit().packageOptions, { paint256: true });
  show({ bake: true });
  assert.deepEqual(settings(), [true, true]);
  assert.deepEqual(submit().packageOptions, { paint256: true });
  show({ bake: true });
  els.paint256.toggle();
  els.bake.toggle();
  assert.deepEqual(settings(), [false, false]);
  els.bake.toggle();
  assert.deepEqual(submit(), { quick: false, mission: null, saving: false, packageOptions: { paint256: false } });
  show();
  els.paint256.toggle();
  els.cancel.onclick();
  show();
  assert.deepEqual(submit(), { quick: true, mission: null, saving: false });
  for (const mode of [{ build: false }, { prefabTest: true }]) {
    show(mode);
    assert.ok(els.paintRow.hidden);
    els.bake.toggle();
    assert.deepEqual(settings(), [true, false]);
    assert(!('packageOptions' in submit()));
  }
  show({ last: 'Play last build', onLast: value => { sent = value; } });
  els.bake.toggle();
  els.paint256.toggle();
  els.last.onclick();
  assert.deepEqual(sent, { mission: null, saving: false });
});

test('the disk estimate uses compact compression for every new map build, including Quick', () => {
  const els = buildControls();
  const panel = createBuildOptions({ els }), updates = [];
  function sizeOf(options) {
    assert.equal(els.root.hidden, false);
    updates.push(options);
  }
  panel.show({ sizeOf });
  els.bake.toggle();
  els.paint256.toggle();
  els.bake.toggle();
  els.paint256.toggle();
  els.cancel.onclick();
  panel.show({ build: false, sizeOf });
  els.cancel.onclick();
  panel.show({ prefabTest: true, sizeOf });
  els.bake.toggle();
  els.cancel.onclick();
  panel.show({ bake: true, sizeOf });
  assert.deepEqual(updates, [
    { quick: true, compact: true, paint256: false },
    { quick: false, compact: true, paint256: true },
    { quick: false, compact: true, paint256: false },
    { quick: true, compact: true, paint256: false },
    { quick: true, compact: true, paint256: true },
    { quick: false, compact: true, paint256: true },
  ]);
});

test('manager captures choices before saving, keeps them on refusal and resets after enqueue or reopen', async () => {
  const els = controls('root form close search show newFolder move sort all shownLabel list count pickNone allModes picked message '
    + 'pack projectFiles install where build paint256 queueBox queueLive');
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
  try {
    await manager.show();
    assert.equal(els.paint256.checked, true);
    els.all.toggle();
    await els.build.onclick();
    assert.deepEqual(requests.pop(), { action: 'add', body: { projects: ['a', 'b'], packageOptions: { paint256: true } } });
    els.paint256.toggle();
    refused = true;
    await els.build.onclick();
    assert.equal(els.paint256.checked, false);
    refused = false;
    let resume;
    save = () => new Promise(resolve => { resume = resolve; });
    const pending = els.build.onclick();
    assert.ok(els.paint256.disabled);
    manager.close();
    await manager.show();
    assert.equal(els.paint256.checked, true);
    resume(true);
    await pending;
    assert.deepEqual(requests.pop().body.packageOptions, { paint256: false });
    assert.ok(!els.paint256.disabled);
    save = () => true;
    els.paint256.toggle();
    await els.build.onclick();
    assert.deepEqual(requests.pop().body.packageOptions, { paint256: false });
    assert.equal(els.paint256.checked, true);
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
