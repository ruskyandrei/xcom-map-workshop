// The opening read belongs to this navigation. No schema conversion or saved "cleared" flag is required.
import assert from 'node:assert/strict';
import { SCHEMA, SCHEMA_VERSION } from '../web/project.js';
import { earlyProject, readProject, readableEdits, startTemplates } from '../web/project_open.js';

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
assert.deepEqual(await startTemplates({ added: [null, added] }, async rows => rows), [added]);
assert.equal(await startTemplates({ added: [added] }, async () => { throw unavailable; }), null);
