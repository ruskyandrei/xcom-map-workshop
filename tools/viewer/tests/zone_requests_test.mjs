// Exercise the actual project and prefab material loader with controlled server replies.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { zoneKey } from '../web/made_free.js';
import { gameZone, assetZone } from '../web/made_materials.js';

globalThis.location = { search: '' };
const { createZoneWiring } = await import('../web/made_zone_wiring.js');
const { roots, zoneAnswers } = await import('../web/editor_state.js');
const slab = top => ({ kind: 'fracSlab', version: 4, slab: { free: 1, materials: { top } } });
const response = value => ({ ok: true, json: async () => value });

function setup() {
  roots.clear();
  zoneAnswers.clear();
  const calls = [], redraws = [];
  globalThis.fetch = async (url, options) => {
    assert.equal(url, '/materials/zones.json');
    calls.push(zoneKey(JSON.parse(options.body).generated));
    return response({ slots: [], serial: calls.length });
  };
  const zones = createZoneWiring({ applyWall: root => redraws.push(root), wallState: () => ({}) });
  return { zones, calls, redraws };
}

test('open and reopen, same key in two positions and simultaneous callers', async () => {
  const { zones, calls } = setup();
  const [a, b, c] = ['One', 'Two', 'Three'].map(name => slab(gameZone('Kit.Materials.' + name)));
  const added = [a, b, c, b, null].map(generated => ({ generated }));
  await Promise.all([zones.loadZoneMaterials(added), zones.loadZoneMaterials(added)]);
  const expected = [a, b, c].map(zoneKey);
  assert.deepEqual(calls, expected);
  await zones.loadZoneMaterials(added);
  assert.deepEqual(calls, expected);
  await zones.zoneAnswer(c, true);
  assert.deepEqual(calls, [...expected, zoneKey(c)]);
});

test('a material save invalidates previous answers even while a piece is absent for undo', async () => {
  const { zones, calls } = setup();
  const g = slab(assetZone('floor', 1)), other = slab(assetZone('stone', 1));
  await zones.loadZoneMaterials([{ generated: g }, { generated: other }]);
  zones.materialSaved('floor');
  await zones.zoneAnswer(other);
  await zones.zoneAnswer(g);
  assert.deepEqual(calls, [zoneKey(g), zoneKey(other), zoneKey(g)]);
});

test('a saved material replaces a pending answer once for all its pieces', async () => {
  const { zones, redraws } = setup();
  const g = slab(assetZone('tile', 2));
  for (const id of [1, 2]) roots.set(id, { userData: { source: { added: { generated: g } } } });
  const pending = [];
  globalThis.fetch = () => new Promise(resolve => pending.push(resolve));
  const first = zones.zoneAnswer(g);
  zones.materialSaved('tile');
  assert.equal(pending.length, 2);
  const current = zones.zoneAnswer(g);
  pending[1](response({ slots: [], serial: 2 }));
  await current;
  pending[0](response({ slots: [], serial: 1 }));
  await first;
  assert.equal(zoneAnswers.get(zoneKey(g)).serial, 2);
  assert.equal(redraws.length, 2);
});

test('a failed query keeps a diagnostic and can be refreshed', async () => {
  const { zones } = setup();
  const g = slab(gameZone('Kit.Materials.Missing'));
  globalThis.fetch = async () => { throw new Error('Unavailable'); };
  assert.equal((await zones.zoneAnswer(g)).rows[0].words, 'Unavailable');
  globalThis.fetch = async () => response({ slots: [], rows: [] });
  assert.deepEqual((await zones.zoneAnswer(g, true)).rows, []);
});
