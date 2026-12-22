// Keep each model and the Assets window on their latest read, even when the server answers in reverse.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { test } from 'node:test';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const { createModelWiring } = await import('../web/model_wiring.js');
const { createAssetLibraryWindow } = await import('../web/asset_library.js');
const { createSavedLooks } = await import('../web/saved_look_wiring.js');
const { roots, setData, setLastBuildValue, setSelected } = await import('../web/editor_state.js');

const turn = () => new Promise(resolve => setImmediate(resolve));
const response = (body, status = 200) => ({ ok: status === 200, status, json: async () => body });
function defer(queue, url) {
  return new Promise((resolve, reject) => queue.push({ url, reply: (body, status) => resolve(response(body, status)), reject }));
}
const model = revision => ({ id: 'cart', revision, name: 'Cart ' + revision, digest: 'd' + revision,
  materials: { ['m' + revision]: {} }, textures: { ['t' + revision]: {} }, collision: { mode: 'none' },
  facts: { box: [0, 0, 0, 96, 96, 96], triangles: 12 }, mesh: { sections: [0] }, slots: [{ material: 'm' + revision, bound: 'paint' }] });

function modelPage() {
  const requests = [], changes = [], selected = [], builds = [], scene = { materials: {}, textures: {}, meshes: {} };
  globalThis.fetch = url => defer(requests, url);
  setData(scene);
  roots.clear();
  setSelected('placed');
  const models = createModelWiring({ loaded: () => true, track() {}, flashHint() {}, materialKey: (_, id) => [id, null],
    buildRoot: () => new Promise(resolve => builds.push(resolve)), pickables: [],
    sceneChanged: () => changes.push(models.recordOf('cart')?.revision), select: id => selected.push(id) });
  return { models, requests, scene, changes, selected, builds };
}

test('model reads share a single encoded request with the existing browser cache policy', async () => {
  const sent = [];
  globalThis.fetch = async (url, init) => { sent.push([url, init.method, init.cache]); return response(model(1)); };
  const wiring = createModelWiring({});
  await Promise.all([wiring.readModels(['a b']), wiring.readModels(['a b'])]);
  assert.deepEqual(sent, [['/assets/models/a%20b.json', 'GET', undefined]]);
});

test('an old response cannot roll back a model or register its stale materials and textures', async () => {
  const { models, requests, scene } = modelPage();
  const first = models.readModels(['cart', 'cart']), shared = models.readModels(['cart']);
  const newest = models.refreshAsset('cart');
  assert.equal(requests.length, 2);
  requests[1].reply(model(2));
  await newest;
  requests[0].reply(model(1));
  await Promise.all([first, shared]);
  assert.equal(models.recordOf('cart').revision, 2);
  assert.deepEqual(Object.keys(scene.materials), ['m2']);
  assert.deepEqual(Object.keys(scene.textures), ['t2']);
});

test('an obsolete failure cannot evict a pending read, and the current network failure is retried', async () => {
  const { models, requests } = modelPage();
  const first = models.readModels(['cart']), second = models.refreshAsset('cart');
  requests[0].reject(new Error('offline'));
  await turn();
  const shared = models.readModels(['cart']);
  assert.equal(requests.length, 2);
  requests[1].reply(model(2));
  assert.deepEqual(await first, []);
  await Promise.all([second, shared]);
  const failed = models.refreshAsset('cart');
  requests[2].reject(new Error('offline'));
  assert.equal((await failed).words, 'offline');
  const retry = models.readModels(['cart']);
  requests[3].reply(model(3));
  await retry;
  assert.equal(models.recordOf('cart').revision, 3);
});

test('a confirmed deletion survives a delayed success, and a later restore wins over a delayed deletion', async () => {
  const { models, requests } = modelPage();
  const first = models.refreshAsset('cart'), gone = models.refreshAsset('cart');
  requests[1].reply({ error: 'Deleted' }, 404);
  await gone;
  requests[0].reply(model(1));
  assert.equal((await first).status, 404);
  assert.equal(models.entryOf('cart').status, 404);
  const old = models.refreshAsset('cart'), restored = models.refreshAsset('cart');
  requests[3].reply(model(3));
  await restored;
  requests[2].reply({ error: 'Deleted' }, 404);
  assert.equal((await old).record.revision, 3);
  assert.equal(models.recordOf('cart').revision, 3);
});

test('only the current refresh updates the placement and selection, including a save of a bound material', async () => {
  const { models, requests, changes, selected } = modelPage();
  const load = models.readModels(['cart']);
  requests[0].reply(model(1));
  await load;
  const older = models.materialSaved('paint'), newest = models.refreshAsset('cart');
  // The open document has changed since the original request. Its placement already has the new mesh.
  const source = { id: 'placed', mesh: 'model:d3:1,1,1', materials: ['m3'],
    added: { generated: { kind: 'model', model: { asset: 'cart' } } } };
  roots.set(source.id, { userData: { source } });
  requests[1].reply(model(2));
  await turn();
  assert.equal(source.model, undefined);
  requests[2].reply(model(3));
  await Promise.all([older, newest]);
  assert.equal(source.model.name, 'Cart 3');
  assert.deepEqual(changes, [3]);
  assert.deepEqual(selected, ['placed']);
});

test('an import refreshes an in-flight model but never requests untouched assets', async () => {
  const { models, requests } = modelPage();
  const first = models.readModels(['cart']);
  models.refreshIfRead('untouched');
  const changed = models.refreshIfRead('cart');
  assert.deepEqual(requests.map(r => r.url), ['/assets/models/cart.json', '/assets/models/cart.json']);
  requests[1].reply(model(2));
  await changed;
  requests[0].reply(model(1));
  await first;
  assert.equal(models.recordOf('cart').revision, 2);
});

test('a delayed mesh cannot replace a newer record that kept the original shape', async () => {
  const { models, requests, builds, changes } = modelPage();
  const source = { id: 'placed', mesh: 'model:d3:1,1,1', materials: ['m3'],
    added: { generated: { kind: 'model', model: { asset: 'cart' } } } };
  roots.set(source.id, { userData: { source, parts: [] }, clear() {}, updateMatrixWorld() {} });
  const first = models.refreshAsset('cart');
  requests[0].reply(model(2));
  await first;
  const restored = models.refreshAsset('cart');
  requests[1].reply(model(3));
  await restored;
  assert.equal(builds.length, 1);
  builds[0]({ children: [], userData: { parts: [] } });
  await turn();
  assert.equal(source.mesh, 'model:d3:1,1,1');
  assert.deepEqual(changes, [3]);
});

test('a material saved while the model is loading refreshes its bindings', async () => {
  const { models, requests } = modelPage();
  const first = models.readModels(['cart']);
  const saved = models.materialSaved('paint');
  assert.equal(requests.length, 2);
  requests[1].reply(model(2));
  await saved;
  requests[0].reply(model(1));
  await first;
  assert.equal(models.recordOf('cart').revision, 2);
});

// The card controls needed by render(), including the chosen card and its weight line.
class Element extends EventTarget {
  children = [];
  classList = { add() {}, toggle() {} };
  dataset = {};
  value = '';
  isConnected = true;
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  querySelectorAll(selector) { return selector === '.card' ? this.children.filter(c => c.dataset?.id) : []; }
  querySelector(selector) {
    if (selector.startsWith('#assetPack')) return new Element();
    return this.children.find(c => selector.startsWith('#') ? '#' + c.id === selector : '.' + c.className === selector);
  }
  contains() { return true; }
  scrollIntoView() {}
  setAttribute() {}
}

function libraryPage(placements = () => 0) {
  const lists = [], counts = [], weights = [];
  globalThis.document = { createElement: () => new Element() };
  globalThis.fetch = async url => {
    if (url === '/assets/models.json') return defer(lists, url);
    if (url.includes('/weight.json')) return defer(weights, url);
    return response({});
  };
  const els = Object.fromEntries('root form filter order chips note cards drop acts importButton file count ok cancel close'
    .split(' ').map(name => [name, new Element()]));
  els.details = Object.assign(new Element(), { id: 'openAssetDetails' });
  const filters = Object.assign(new Element(), { id: 'openAssetFilters' });
  filters.append(Object.assign(new Element(), { className: 'foldval' }));
  els.more = Object.assign(new Element(), { id: 'openAssetMore' });
  els.form.append(els.details, filters, els.more);
  let project = 'first';
  setLastBuildValue(null);
  const library = createAssetLibraryWindow({ els, placements, projectId: () => project,
    pictureOf: () => new Element(), onCounts: count => counts.push(count) });
  const title = () => els.details.querySelector('.weightline').title;
  return { lists, counts, weights, library, els, title, switchProject: id => { project = id; } };
}

test('each filter or chip redraw counts the current document once, including edits and undo', async () => {
  const { models } = modelPage();
  const { lists, library, els } = libraryPage(models.placements);
  const rows = Array.from({ length: 100 }, (_, i) => ({ id: 'cart' + i, state: 'newer' }));
  for (let i = 0; i < 1000; i++) {
    const generated = { kind: 'model', model: { asset: rows[i % rows.length].id } };
    roots.set(i, { userData: { source: { added: { generated } } } });
  }
  const load = library.refresh('cart0');
  lists[0].reply({ models: rows });
  await load;
  const values = roots.values.bind(roots);
  let visits = 0, draws = 0;
  roots.values = function* () { for (const root of values()) { visits++; yield root; } };
  const replace = els.cards.replaceChildren.bind(els.cards);
  els.cards.replaceChildren = (...cards) => { draws++; replace(...cards); };
  const draw = (action, cards, count) => {
    visits = draws = 0;
    action();
    assert.equal(visits, roots.size);
    assert.equal(draws, 1);
    assert.equal(library.state().cards.length, cards);
    assert.deepEqual(els.chips.children.map(b => b.dataset.chip), ['all', 'models', 'materials', 'looks']);
    assert.deepEqual(els.more.children.map(b => b.dataset.chip), ['favourites', 'here', 'deleted']);
    if (count) {
      assert.equal(library.state().chosen, 'cart0');
      const first = els.cards.children.find(c => c.dataset.id === 'cart0');
      assert.equal(first.querySelector('.tags').children[0].textContent, `×${count} here`);
    }
  };
  try {
    draw(() => library.setChip('all'), 100, 10);
    draw(() => library.setChip('here'), 100, 10);
    roots.get(0).userData.deleted = true;
    els.filter.value = 'cart0';
    draw(() => els.filter.dispatchEvent(new Event('input')), 1, 9);
    roots.get(0).userData.deleted = false;
    draw(library.render, 1, 10);
    roots.clear();
    draw(library.render, 0, 0);
  } finally {
    delete roots.values;
    roots.clear();
  }
});

test('late listing success or failure leaves the new cards, count, selected row and notice intact', async () => {
  const { lists, counts, library, els } = libraryPage();
  const old = library.refresh('old'), failure = library.refresh('other'), latest = library.refresh('second');
  lists[2].reply({ models: [{ id: 'first' }, { id: 'second' }] });
  await latest;
  const cards = els.cards.children;
  lists[0].reply({ models: [{ id: 'old' }] });
  lists[1].reject(new Error('offline'));
  await Promise.all([old, failure]);
  assert.equal(library.count, 2);
  assert.equal(library.state().chosen, 'second');
  assert.deepEqual(counts, [2]);
  assert.equal(els.cards.children, cards);
  assert.equal(els.note.hidden, true);
  const current = library.refresh();
  lists[3].reject(new Error('offline'));
  await current;
  assert.match(els.note.textContent, /offline/);
});

const listing = { models: [{ id: 'cart', revision: 1, state: 'ok' }] };

test('Open lists only assets, and shows the weight of just the selected model as cards change', async () => {
  const { lists, weights, library, els, title } = libraryPage();
  const load = library.refresh();
  lists[0].reply({ models: [listing.models[0], { ...listing.models[0], id: 'wagon' }] });
  await load;
  assert.deepEqual(library.state().cards.map(c => c.key), ['cart', 'wagon']);
  assert.equal(weights.length, 1);
  assert.match(weights[0].url, /cart/);
  els.filter.value = 'wagon';
  library.render();
  assert.equal(library.state().chosen, 'wagon');
  assert.equal(weights.length, 2);
  weights[1].reply(weight(2));
  await turn();
  weights[0].reply(weight(1));
  await turn();
  assert.match(title(), /2\.0 MB more/);
  els.filter.value = 'none';
  library.render();
  assert.equal(els.details.hidden, true);
  assert.equal(els.ok.disabled, true);
});
const weight = mb => ({ disk: 0, memory: 0, light: { memory: mb * 1048576 } });
test('repeated draws share pending weight, but another project or build needs its own light estimate', async () => {
  const { lists, weights, library, title, switchProject, els } = libraryPage();
  const load = library.refresh();
  lists[0].reply(listing);
  await load;
  library.render();
  assert.equal(weights.length, 1);
  weights[0].reply(weight(1));
  await turn();
  assert.match(title(), /1\.0 MB more/);
  switchProject('second');
  library.render();
  assert.equal(weights.length, 2);
  assert.match(weights[1].url, /project=second/);
  weights[1].reply(weight(2));
  await turn();
  const before = els.cards.children;
  setLastBuildValue({ project: 'second', package: { buildId: 'latest' } });
  library.buildChanged();
  library.buildChanged();
  assert.equal(els.cards.children, before);
  assert.equal(weights.length, 3);
  weights[2].reply(weight(3));
  await turn();
  library.render();
  await turn();
  assert.match(title(), /3\.0 MB more/);
  assert.equal(weights.length, 3);
});

test('a failed shared weight clears the visible placeholder and retries on a later draw', async () => {
  const { lists, weights, library, els } = libraryPage();
  const load = library.refresh();
  lists[0].reply(listing);
  await load;
  library.render();
  const line = els.details.querySelector('.weightline');
  line.replaceChildren = () => { line.textContent = ''; };
  weights[0].reject(new Error('offline'));
  await turn();
  assert.equal(line.textContent, '');
  library.render();
  assert.equal(weights.length, 2);
  weights[1].reply(weight(1));
  await turn();
});

test('an invalidated weight cannot replace its successor even at the same revision', async () => {
  const { lists, weights, library, title } = libraryPage();
  const load = library.refresh();
  lists[0].reply(listing);
  await load;
  library.changed('cart');
  lists[1].reply(listing);
  await turn();
  weights[1].reply(weight(2));
  await turn();
  weights[0].reply(weight(1));
  await turn();
  library.render();
  await turn();
  assert.match(title(), /2\.0 MB more/);
});

test('the single saved-look browser query follows the listed fields and skips deleted walls', async () => {
  const row = { id: 'brick', state: 'ok', choices: { free: 1, cap: 40, look: 'brick' } };
  const generated = { kind: 'fracWall', version: 5, wall: { free: 1, cap: 80, look: 'brick' } };
  globalThis.fetch = async () => response({ looks: [row], left: ['cap'] });
  const saved = createSavedLooks({});
  const listing = await saved.list();
  roots.clear();
  roots.set('wall', { userData: { source: { added: { generated } } } });
  assert.equal(saved.here(listing.looks[0], listing.left), 1);
  assert.equal(saved.here(row), 1);
  assert.equal(saved.here(row, []), 0);
  assert.equal(saved.here(undefined, listing.left), 0);
  roots.get('wall').userData.deleted = true;
  assert.equal(saved.here(row), 0);
  roots.clear();
});

test('changing a look or its material invalidates the listing in flight', async () => {
  const requests = [];
  globalThis.fetch = url => defer(requests, url);
  const looks = createSavedLooks({});
  const first = looks.list();
  looks.changed('brick');
  const second = looks.list();
  looks.materialSaved();
  const latest = looks.list();
  assert.equal(requests.length, 3);
  requests[2].reply({ looks: [{ id: 'new' }] });
  await latest;
  requests[1].reply({ looks: [{ id: 'old' }] });
  requests[0].reply({ looks: [] });
  await Promise.all([first, second]);
  assert.deepEqual(await looks.list(), { looks: [{ id: 'new' }] });
});
