// Material card lifetime, including the preview renderer, without a graphics context.
import assert from 'node:assert/strict';
import { getEventListeners, setMaxListeners } from 'node:events';
import { registerHooks } from 'node:module';
import { test } from 'node:test';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const THREE = await import('three');
const { createMaterialCards } = await import('../web/material_cards.js');
const { createMadeLooksWiring } = await import('../web/made_looks_wiring.js');
const { createSavedLooks } = await import('../web/saved_look_wiring.js');
const { createPieceBrowser } = await import('../web/pieces.js');
const { setData, setPieces } = await import('../web/editor_state.js');
const turn = () => new Promise(resolve => setImmediate(resolve));
const row = { id: 'clay', revision: 1, sample: 'picture' };
const canvases = [], images = [];
class Canvas extends EventTarget {
  dataset = {};
  copies = [];
  isConnected = true;
  constructor() { super(); setMaxListeners(0, this); canvases.push(this); }
  getContext() { return { drawImage: source => this.copies.push(source) }; }
}
globalThis.document = { createElement: () => new Canvas() };
globalThis.Image = class { constructor() { images.push(this); } };
globalThis.ResizeObserver = class { observe() {} };

function setup(paintPicture) {
  setData({ textures: {}, materials: {} });
  setPieces({ paintPicture });
  canvases.length = images.length = 0;
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ material: 'clay' }) });
  return createMaterialCards({ materialCache: new Map(), materialKey: () => ['clay'], material: () => new THREE.MeshBasicMaterial(),
    track: (cache, key, make) => { if (!cache.has(key)) cache.set(key, Promise.resolve(make())); } });
}

test('intermediate and final pictures, no retained listeners on completed cards', async () => {
  let paints = 0, disposed = 0;
  const cards = setup(object => {
    object.children[0].geometry.addEventListener('dispose', () => disposed++);
    paints++;
    return true;
  });
  const first = cards.pictureOf(row);
  cards.drawFrame();
  await turn();
  images[0].onload();
  const interim = first.copies.length;
  assert.ok(interim);
  cards.drawFrame();
  assert.equal(first.copies.length, interim + 1);
  for (let n = 0; n < 100; n++) assert.equal(cards.pictureOf(row).copies.length, 1);
  assert.deepEqual([paints, disposed, cards.busy], [1, 1, false]);
  assert.equal(canvases.reduce((n, c) => n + getEventListeners(c, 'drawn').length, 0), 0);
});

test('retired cards are skipped during a delayed draw and prepared geometry is released on invalidation', async () => {
  const cards = setup(() => true);
  const removed = Array.from({ length: 10 }, () => cards.pictureOf(row));
  for (const canvas of removed) canvas.isConnected = false;
  const current = cards.pictureOf(row);
  cards.drawFrame();
  await turn();
  images[0].onload();
  assert.ok(removed.every(c => !c.copies.length));
  assert.equal(current.copies.length, 1);
  let disposed = 0;
  const original = THREE.BufferGeometry.prototype.dispose;
  THREE.BufferGeometry.prototype.dispose = function () { disposed++; original.call(this); };
  try {
    cards.changed(row.id);
    cards.changed(row.id);
    cards.drawFrame();
    assert.equal(disposed, 1);
    assert.equal(cards.busy, false);
    assert.equal(current.copies.length, 1);
  } finally { THREE.BufferGeometry.prototype.dispose = original; }
});

test('failed paint cannot strand later cards and a small view can be retried', async () => {
  let attempts = 0, disposed = 0;
  const seen = new Set();
  const cards = setup(object => {
    if (!seen.has(object)) object.children[0].geometry.addEventListener('dispose', () => disposed++);
    seen.add(object);
    attempts++;
    if (attempts === 1) throw new Error('paint failed');
    return attempts > 2;
  });
  cards.pictureOf(row);
  cards.pictureOf({ id: 'stone', revision: 1 });
  for (let n = 0; n < 6; n++) { cards.drawFrame(); await turn(); }
  assert.deepEqual([attempts, disposed, cards.busy], [3, 2, false]);
});

test('a deferred preparation invalidated during a save releases only its own geometry', async () => {
  let resolve, disposed = 0, paints = 0;
  const cards = setup(() => { paints++; return true; });
  const listener = THREE.BufferGeometry.prototype.dispose;
  THREE.BufferGeometry.prototype.dispose = function () { disposed++; listener.call(this); };
  try {
    globalThis.fetch = () => new Promise(done => { resolve = done; });
    cards.pictureOf(row);
    cards.drawFrame();
    const lateImage = images[0].onload;
    cards.changed(row.id);
    assert.equal(cards.busy, false);
    resolve({ ok: true, json: async () => ({ material: 'old' }) });
    lateImage();
    await turn();
    assert.equal(paints, 0);
    assert.equal(disposed, 0);    // invalidated while awaiting the record, before geometry creation
    assert.equal(canvases.flatMap(c => getEventListeners(c, 'drawn')).length, 0);
  } finally { THREE.BufferGeometry.prototype.dispose = listener; }
});

test('picker and saved wall cards share material loads and rotate only the back face around its centre', async () => {
  const centre = new THREE.Vector3(5, 6, 7), box = new THREE.Box3(new THREE.Vector3(3, 4, 5), new THREE.Vector3(7, 8, 9));
  const loads = [], drawn = [], wallTemplate = async () => ({ actor: 'wall' });
  setup(([piece]) => drawn.push(piece));
  setData({ meshes: { card: { url: 'model' } } });
  const made = createMadeLooksWiring({
    $: () => ({}), wallTemplate, madeRequest: () => ({ wall: {} }), madeShape: () => ({ mesh: 'card', materials: ['stone'] }),
    boundsOf: () => box, previewGroup: entries => entries, materialCache: new Map(), assetUrl: x => x,
    gltfLoader: { loadAsync: async url => loads.push(url) }, materialKey: (_, m) => [m], material: m => loads.push(m),
    track: (cache, key, make) => { if (!cache.has(key)) cache.set(key, Promise.resolve(make())); },
  });
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ applied: [{ generated: { wall: {} } }] }) });
  const saved = createSavedLooks({ wallTemplate, prepareZones: async () => {}, samplePainter: made.samplePainter });
  for (const side of ['A', 'B']) {
    (await made.prepareSample('wall', { mesh: 'test' }, 'face:' + side)).paint(new Canvas());
    (await saved.prepare({ ...row, choices: {} }, side)).paint(new Canvas());
  }
  assert.deepEqual(loads, ['model', 'stone']);
  assert.deepEqual(drawn.map(p => p.source.id), ['sample:wall:test', 'sample:look:clay', 'sample:wall:test', 'sample:look:clay']);
  for (const [i, { matrix }] of drawn.entries()) {
    assert.ok(centre.clone().applyMatrix4(matrix).distanceTo(centre) < 1e-8);
    assert.ok(Math.abs(new THREE.Vector3(6, 6, 7).applyMatrix4(matrix).x - (i < 2 ? 6 : 4)) < 1e-8);
  }
});

test('an unavailable saved look settles without keeping card listeners', async () => {
  setup();
  const looks = createSavedLooks({ wallTemplate: async () => null });
  const look = { id: 'red', revision: 1, choices: {} };
  for (const side of ['A', 'B']) looks.pictureOf(look, side);
  for (let n = 0; n < 5; n++) { looks.drawFrame(); await turn(); }
  assert.equal(looks.busy, false);
  looks.pictureOf(look);
  assert.equal(canvases.flatMap(c => getEventListeners(c, 'drawn')).length, 0);
});

test('drawing failure detaches the preview and restores the original renderer state', () => {
  const original = new THREE.Vector4(2, 3, 320, 231);
  const viewport = original.clone(), scissor = original.clone();
  let enabled = false, camera;
  const renderer = {
    getSize: v => v.set(640, 480), getPixelRatio: () => 1,
    getViewport: v => v.copy(viewport), getScissor: v => v.copy(scissor), getScissorTest: () => enabled,
    setViewport: (...args) => args[0]?.isVector4 ? viewport.copy(args[0]) : viewport.set(...args),
    setScissor: (...args) => args[0]?.isVector4 ? scissor.copy(args[0]) : scissor.set(...args),
    setScissorTest: value => { enabled = value; },
    render: (_, c) => { camera = c; throw new Error('drawing'); },
  };
  const el = new EventTarget();
  const browser = createPieceBrowser({ els: { list: el, filter: el, kind: el, where: el, actor: el, destroyed: el, sort: el }, renderer });
  const group = new THREE.Group(), box = new THREE.Box3(new THREE.Vector3(), new THREE.Vector3(1, 1, 1));
  assert.throws(() => browser.paintPicture(group, box, { width: 256, height: 128 }), /drawing/);
  assert.equal(group.parent, null);
  assert.equal(camera.aspect, 1);
  assert.ok(viewport.equals(original) && scissor.equals(original) && !enabled);
});
