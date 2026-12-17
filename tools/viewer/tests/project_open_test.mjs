// The opening read belongs to this navigation. No schema conversion or saved "cleared" flag is required.
import assert from 'node:assert/strict';
import { SCHEMA, SCHEMA_VERSION } from '../web/project.js';
import { deferredPieces, deletedPart, earlyProject, readProject, readableEdits, startTemplates, warmShapes } from '../web/project_open.js';

const map = { id: 'Example' }, source = { map: map.id, sha256: 'a'.repeat(64) };
const scene = { scope: 'map', source };
const doc = { schema: SCHEMA, id: 'saved', source, schemaVersion: SCHEMA_VERSION, revision: 23 };
const read = async current => {
  const request = readProject(doc.id, async () => current);
  await request.done;
  return request;
};
for (let schemaVersion = 1; schemaVersion <= SCHEMA_VERSION; schemaVersion++) {
  for (const mark of [{}, { cleared: true }, { cleared: { pieces: { keepOutside: true } } }]) {
    const old = Object.freeze({ ...doc, ...mark, schemaVersion });
    assert.equal(earlyProject(await read(old), map, scene), old);
  }
}
for (const changed of [{ schema: 'different' }, { id: 'other' }, { schemaVersion: 0 }, { schemaVersion: SCHEMA_VERSION + 1 },
                       { overrides: 'wrong' }, { added: {} }, { source: {} }, { source: { ...source, map: 'elsewhere' } },
                       { source: { ...source, sha256: 'old' } }])
  assert.equal(earlyProject(await read({ ...doc, ...changed }), map, scene), null);
assert.equal(earlyProject(await read(doc), { ...map, outdated: true }, scene), null);
assert.equal(earlyProject(await read(doc), map, { ...scene, preview: {} }), null);
assert.equal(earlyProject(await read(doc), map, { ...scene, scope: 'sample' }), null);
assert.equal(earlyProject(null, map, scene), null);
assert.equal(readableEdits(null), false);
let finish, calls = 0;
const late = readProject(doc.id, id => {
  assert.equal(id, doc.id);
  calls++;
  return new Promise(resolve => { finish = resolve; });
});
assert.equal(earlyProject(late, map, scene), null);
const next = await read({ ...doc, revision: 24 });
finish(doc);
assert.equal((await late.done).doc, doc);
assert.equal(next.result.doc.revision, 24);
assert.equal(calls, 1);
const unavailable = new Error('unreadable');
const failed = readProject(doc.id, async () => { throw unavailable; });
assert.equal((await failed.done).error, unavailable);
assert.equal(earlyProject(failed, map, scene), null);
const added = { id: '1', actor: 'Copy', from: { package: 'Other', level: 'base', actor: 'Original' },
                components: ['Mesh'], location: [0,0,0], rotation: [0,0,0] };
assert.equal(startTemplates(doc, assert.fail), null);
const events = [];
const transfer = startTemplates({ added: [null, added] }, async (rows, progress) => {
  progress('reading', 0, 1);
  await Promise.resolve();
  progress('loading', 1, 1);
  return rows;
});
assert.deepEqual(await transfer((...args) => events.push(args)), [added]);
assert.deepEqual(events, [['reading', 0, 1], ['loading', 1, 1]]);
assert.equal(await startTemplates({ added: [added] }, async () => { throw unavailable; })(), null);

// The target includes its package and layer. Clears, camera visibility and names in other
// levels cannot make an actor eligible on their own. A single unsafe component keeps all.
const target = { package: map.id, level: 'base', actor: 'Wall' }, deletion = { target, deleted: true };
const deleted = { ...doc, overrides: [deletion] };
const part = { id: 'top', sourcePackage: map.id, actor: target.actor, layer: 'base', component: 'top', mesh: 'stone' };
const base = { ...scene, name: map.id, objects: [part, { ...part, id: 'bottom', component: 'bottom' }], meshes: { stone: {} } };
const families = { map: map.id, assemblies: [], landing: [] };
const ids = (d = deleted, input = base, table = families) => [...deferredPieces(d, input, table)];
assert.deepEqual(ids(), ['top', 'bottom']);
assert.deepEqual(ids({ ...deleted, cleared: { pieces: { keepOutside: true } } }), ids());
assert.deepEqual(ids({ ...doc, cleared: true }), []);
for (const changes of [{ hidden: true }, { environment: true }, { partner: 'Other' }, { areaLights: ['light'] },
                       { referencedBy: ['x'] }, { prefab: 'Assembly' }, { sceneryRole: 'helper' }, { component: null }])
  assert.deepEqual(ids(deleted, { ...base, objects: [part, { ...part, id: 'other', ...changes }] }), []);
for (const changes of [{ level: 'stream' }, { package: 'Other' }, { actor: 'Different' }, { extra: true }])
  assert.deepEqual(ids({ ...doc, overrides: [{ ...deletion, target: { ...target, ...changes } }] }), []);
for (const overrides of [[deletion, deletion], [deletion, { target }], [{ ...deletion, unknown: true }],
                         [{ target, deleted: false }], [null], [{ target, deleted: true, flags: {} }]])
  assert.deepEqual(ids({ ...doc, overrides }), []);
for (const extras of [{ groups: [{ members: [target] }] }, { added: [{ from: target }] },
                      { areaLightBindings: [{ owner: { target } }] }])
  assert.deepEqual(ids({ ...deleted, ...extras }), []);
for (const table of [null, { ...families, exportProblem: 'old' }, { ...families, landing: [target.actor] },
                     { ...families, assemblies: [{ members: [target.actor] }] }])
  assert.deepEqual(ids(deleted, base, table), []);
for (const field of ['spawns', 'effects', 'sounds', 'lights', 'flares'])
  assert.deepEqual(ids(deleted, { ...base, [field]: [{ actor: target.actor }] }), []);
assert.deepEqual(ids(deleted, { ...base, meshes: { stone: { kind: 'skeletal' } } }), []);
assert.equal(deletedPart({ ...part, hidden: true }), false);
assert.equal(deletedPart({ ...part, layer: 'stream', hidden: true }), true);

// Shared in-flight requests, including a demand read while workers are busy. A failed prefetch
// cannot abort later ones or change the source order. The normal reader keeps its retry.
const shapeMeshes = Object.fromEntries(['a','b','c','d','e','f','g','h'].map(name => [name, { made: true }]));
const sources = [...'abcdefghabx'].map(mesh => ({ mesh }));
const cache = new Map([['a', true]]), visits = [];
let inFlight = 0, peak = 0;
await warmShapes(sources, shapeMeshes, cache, async ({ mesh }) => {
  visits.push(mesh);
  peak = Math.max(peak, ++inFlight);
  await Promise.resolve();
  inFlight--;
  if (mesh === 'b') cache.set('h', true);
  if (mesh === 'c') throw Error('transient failure');
});
assert.equal(peak, 4);
assert.deepEqual(visits, [...'bcdefg']);
assert.equal(sources.map(s => s.mesh).join(''), 'abcdefghabx');
