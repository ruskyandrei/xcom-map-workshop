// Saved-asset ticks, dependency review, resolved import IDs, and the pack preview/download boundary.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { exportPack, previewPack } from '../web/asset_api.js';
import { importedPack, packKey, packName, packReview, packSelection, packSize, packable } from '../web/asset_pack_rules.js';

const model = { kind: 'model', id: 'cart', state: 'ok', name: 'Cart', revision: 2, requiredBy: [] };
const wreck = { ...model, name: 'Bent frame', id: 'wreck', requiredBy: ['model/cart'] };
const material = { ...model, kind: 'material', name: 'Steel', requiredBy: ['model/cart', 'model/wreck', 'look/wall'] };
const look = { ...model, kind: 'look', name: 'Workshop', id: 'wall' };
const preview = { selected: ['look/wall', 'model/cart'], contents: [material, wreck, model, look],
  stamp: 'the reviewed bytes', file: 'Asset pack.zip', zipBytes: 1024 * 1024, bundleVersion: 1, gameReferences: 1 };

test('Select all shown adds only eligible unticked cards, with a kind for colliding IDs', () => {
  const skipped = [{ ...model, deleted: true }, { ...look, state: 'newer' }, { ...wreck, state: 'unreadable' }];
  assert.ok(skipped.every(row => !packable(row)));
  const keep = new Set([packKey(model), packKey(look)]);
  const result = packSelection(keep, [material, model, ...skipped]);
  assert.deepEqual(result.unticked, ['material/cart']);
  assert.match(result.label, /2 selected · 1 hidden/);
  assert.deepEqual([...keep], ['model/cart', 'look/wall']);
  assert.deepEqual(packSelection(keep, [look, model]).unticked, []);
});

test('The review shows direct owners for shared dependencies and preserves selection order', () => {
  const review = packReview(preview);
  assert.deepEqual(review.chosen, [look, model]);
  assert.deepEqual(review.extra, [material, wreck]);
  assert.equal(review.caption(material), 'Used by Cart, Bent frame, Workshop');
  assert.equal(review.caption(wreck), 'Wreck of Cart');
  assert.equal(review.caption(model), 'Model · revision 2');
  assert.equal(review.total, '4 assets · 1.0 MB ZIP');
  assert.match(review.note, /1 referenced game asset\./);
  assert.doesNotMatch(review.note, /bundle version/);
  const direct = packReview({ ...preview, bundleVersion: 2, gameReferences: 0, selected: [...preview.selected, packKey(material)] });
  assert.match(direct.note, /bundle version 2/);
  assert.doesNotMatch(direct.note, /game asset/);
  assert.deepEqual(direct.extra, [wreck]);
  assert.equal(direct.caption(material), 'Material · revision 2');
  assert.equal(packSize(4096), '4 KB');
  assert.equal(packSize(328), '328 bytes');
});

test('Imported pack picks the first explicit asset after remapping and lists reused IDs once', () => {
  const imported = [
    { kind: 'model', source: 'wreck', id: 'wreck' },
    { kind: 'material', source: 'cart', id: 'steel' },
    { kind: 'material', source: 'iron', id: 'steel' },
    { kind: 'look', source: 'wall', id: 'wall-2' },
    { kind: 'model', source: 'cart', id: 'cart' },
  ];
  const result = importedPack({ imported, selected: preview.selected }, packKey);
  assert.equal(result.first, imported[3]);
  assert.deepEqual([...result.keys], ['model/wreck', 'material/steel', 'look/wall-2', 'model/cart']);
  assert.equal(importedPack({ imported: [imported[1]], selected: ['material/cart'] }, packKey).first, imported[1]);
});

test('Preview and ZIP POST the same selection, download holds the stamp, and stale files give a refusal', async t => {
  const requests = [], controller = new AbortController();
  t.mock.method(globalThis, 'fetch', async (url, init) => {
    const body = JSON.parse(init.body);
    assert.equal(init.signal, controller.signal);
    requests.push([url, init.method, body]);
    if (url.endsWith('preview')) return Response.json(preview);
    if (body.stamp !== preview.stamp) return Response.json({ error: 'Changed assets' }, { status: 409 });
    return new Response('ZIP', { headers: { 'Content-Disposition': "attachment; filename*=UTF-8''Dry%20dock.zip" } });
  });
  assert.equal(packName('  .zip '), '');
  const name = packName('  Dry dock.ZIP  ');
  assert.equal(name, 'Dry dock');
  const { selected, stamp } = await previewPack(preview.selected, controller.signal);
  const { blob, file } = await exportPack(selected, stamp, name, controller.signal);
  assert.equal(file, 'Dry dock.zip');
  assert.equal(await blob.text(), 'ZIP');
  assert.deepEqual(requests, [['/assets/packs/preview', 'POST', { selected }],
                              ['/assets/packs/export', 'POST', { selected, stamp, name }]]);
  await assert.rejects(exportPack(selected, 'old', name, controller.signal), { message: 'Changed assets', status: 409 });
});
