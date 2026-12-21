// The live document, clipboard and records retain separate copies of editable geometry and paint.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import { recordOf, stateOfRoot } from '../web/piece_records.js';

globalThis.location = { search: '' };
registerHooks({ resolve(name, context, next) {
  if (name !== 'three' && !name.startsWith('three/addons/')) return next(name, context);
  return { url: new URL('../web/vendor/' + (name === 'three' ? 'three/three.module.js' : name), import.meta.url).href, shortCircuit: true };
} });
const { createDocumentState } = await import('../web/document_state.js');
const { roots, setEventMemo } = await import('../web/editor_state.js');
const pose = { location: [12.75, 0, 10.625], rotation: [0, 75, 0] };
const from = { package: 'Map', level: 'base', actor: 'A' };
const generated = { kind: 'shell', shell: { parts: [{ points: [[1, 2, 3]] }] } };
const surfacePaint = { surfaces: [{ strokes: [{ paths: [[[3, 4]]] }] }] };
const added = { entity: 'one', from, generated, surfacePaint };
const part = component => ({ userData: { source: { actor: 'Copy', component, added }, flags: { cover: true } } });
roots.set(1, part('R'));
roots.set(2, part('L'));
const data = roots.get(1).userData;
const clipboard = stateOfRoot(data);
const unit = { id: 'one', actor: 'Copy', components: ['R', 'L'], from, ...pose, state: clipboard };
const expected = recordOf(unit);
const members = new Map();
const { editState, currentStateKey } = createDocumentState({
  actorPose: () => pose, lightState: () => [], effectState() {}, liveMembers: () => members,
  cloneGroups: () => new Map([['pair', { id: 'pair', breakTogether: true, locked: true, members: new Map(members) }]]),
  missionOverrides: () => [], savedBuildings: () => [], spawnCopyRecords: () => [],
});

const original = globalThis.structuredClone, calls = [];
let saved;
try {
  globalThis.structuredClone = value => { calls.push(value); return original(value); };
  setEventMemo({});
  saved = editState().added[0];
  assert.equal(editState().added[0], saved);
  currentStateKey();
} finally {
  setEventMemo(null);
  globalThis.structuredClone = original;
}
assert.deepEqual(calls, [generated, surfacePaint]);
assert.equal(JSON.stringify(saved), JSON.stringify(expected));
saved.generated.shell.parts[0].points[0][0] = 99;
saved.surfacePaint.surfaces[0].strokes[0].paths[0][0][0] = 88;
saved.flags.cover = false;
assert.deepEqual(editState().added, [expected]);
clipboard.generated.shell.parts[0].points[0][0] = 44;
clipboard.surfacePaint.surfaces[0].strokes.length = 0;
assert.deepEqual(editState().added, [expected]);
assert.equal(expected.generated.shell.parts[0].points[0][0], 1);
assert.equal(expected.surfacePaint.surfaces[0].strokes.length, 1);
data.source.added.generated.shell.parts[0].points[0][0] = 22;
assert.equal(editState().added[0].generated.shell.parts[0].points[0][0], 22);
assert.equal(saved.generated.shell.parts[0].points[0][0], 99);
assert.equal(expected.generated.shell.parts[0].points[0][0], 1);

// A linked, sized, broken copy uses the same writer. Its arrays also stay private on each side.
const broken = { source: { actor: 'Partner', component: 'C', added: { entity: 'two', from } },
  blasts: [{ at: [1, 4, 8], radius: 24 }], breaksFurther: true, sizeBy: [-1.5, 2.75, 1] };
roots.set(3, { userData: broken });
for (const added of ['Copy', 'Partner']) members.set('added|' + added, { added });
const pair = editState(), other = pair.added[1];
assert.deepEqual(pair.groups, [{ id: 'pair', breakTogether: true, locked: true, members: [...members.values()] }]);
assert.deepEqual(other, recordOf({ ...unit, id: 'two', actor: 'Partner', components: ['C'], state: stateOfRoot(broken) }));
other.blasts[0].at[0] = 42;
broken.sizeBy[1] = 3.5;
assert.equal(editState().added[1].blasts[0].at[0], 1);
assert.deepEqual(other.sizeBy, [-1.5, 2.75, 1]);
assert.deepEqual(editState().added[1].sizeBy, [-1.5, 3.5, 1]);
