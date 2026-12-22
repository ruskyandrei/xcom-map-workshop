// Build/Play comparisons are tied to the package whose settings and revision the user sees.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { measurement, rankedAssets } from '../web/weight_box.js';
import { cacheRows, selectedCache } from '../web/precache.js';
import { playTarget, playConsequence } from '../web/play.js';

test('an earlier settings match is separate from the latest measured file and custom assets', () => {
  const choices = { quick: true, compact: true, paint256: false };
  const pkg = { revision: 5, quick: false, folderBytes: 29000000, packageBytes: 28000000, mainBytes: 20000000,
    metadataBytes: 1000000, packageOptions: { compact: true, paint256: true },
    previousSizes: [{ ...choices, revision: 3, packageBytes: 12000000, folderBytes: 13000000 }] };
  const info = measurement(pkg, choices);
  assert.equal(info.total, '29.00 MB');
  assert.equal(info.map, '20.00 MB');
  assert.equal(info.installed, '28.00 MB');
  assert.equal(info.different, true);
  assert.match(info.settings, /Baked.*256 px/);
  assert.equal(info.older.total, '13.00 MB');
  assert.match(info.older.detail, /Revision 3.*Quick.*512 px/);
  assert.equal(measurement(pkg).older, null, 'Play last uses this build only');
  assert.equal(measurement(pkg).different, false);
  assert.match(measurement({ ...pkg, assetsChanged: [{ id: 'crate' }] }).warning, /1 asset changed.*last build/);
  assert.equal(measurement(null, choices), null);
});

test('ranking uses decimal disk and binary memory totals, preserves the report, and never opens generated paint', () => {
  const box = { state: 'measured', disk: 4000000, memory: 4 * 1048576, assets: [
    { id: 'model', name: 'Crate', kind: 'model', disk: 1000000, memory: 3 * 1048576, placements: 3, meshes: 2 },
    { id: 'paint', paint: true, kind: 'material', disk: 3000000, memory: 1048576 },
  ] };
  const disk = rankedAssets(box, 'disk'), mem = rankedAssets(box, 'memory');
  assert.deepEqual(disk.map(r => [r.name, r.share, r.value]), [['Painted ground', 75, '3.00 MB'], ['Crate', 25, '1.00 MB']]);
  assert.equal(disk[0].kind, null);
  assert.deepEqual(mem.map(r => [r.name, r.share, r.value]), [['Crate', 75, '3.00 MiB'], ['Painted ground', 25, '1.00 MiB']]);
  assert.equal(mem[0].placed, '3');
  assert.equal(rankedAssets({ ...box, disk: 0 }, 'disk')[0].share, null);
  assert.equal(box.assets[0].name, 'Crate');
});

test('cache readiness excludes outdated maps and totals count only selected tasks', () => {
  const plan = { pieces: { ready: true, missing: 6, kept: 4, total: 10 }, maps: { available: true, total: 15, missing: 3, outdated: 4 },
    estimates: { pieces: { seconds: 68, bytes: 240000 }, maps: { seconds: 225, bytes: 7200000 } } };
  const draw = { looks: { missing: 1, total: 10 }, pieces: { ready: true, missing: 2, total: 20 },
    errors: [], estimate: { seconds: 13, bytes: 78400 } };
  const rows = cacheRows(plan, draw);
  assert.equal(rows.maps.total - rows.maps.left, 8);
  assert.equal(rows.pictures.total - rows.pictures.left, 27);
  assert.deepEqual(selectedCache(rows, ['pieces', 'pictures']), { seconds: 81, bytes: 318400, partial: false });
  assert.equal(selectedCache(cacheRows(plan, null), ['pictures']).partial, true);
  assert.equal(selectedCache(rows, []).seconds, 0);
});

test('separate source and play folders with the same leaf stay distinct, including dry tests', () => {
  const status = { lwr: { folder: 'original/XCOM' }, install: { folder: 'test/XCOM', sameAsLwr: false }, launch: { how: 'dry' } };
  assert.equal(playTarget(status).name, 'test/XCOM');
  assert.match(playConsequence(status).destination, /original\/XCOM[\s\S]*test\/XCOM/);
  assert.match(playConsequence(status).consequence, /without starting/);
  status.launch.how = 'steam';
  assert.match(playConsequence(status).consequence, /Installs a test copy.*starts the game/);
  assert.doesNotMatch(playConsequence(status, false).consequence, /Installs a test copy/);
});
