// Continuous rain is a project edit independent of the map's atmosphere and time of day.
import assert from 'node:assert/strict';
import { api, sortState, stateKey } from '../web/project.js';

globalThis.location = { search: '' };
globalThis.history = { replaceState() {} };
const editor = await import('../web/editor_state.js');
const { createRainControl } = await import('../web/atmosphere_settings.js');
const { createDocumentSession, projectsAvailable } = await import('../web/document_session.js');

const controls = { mapRainRow: {}, mapRain: {} };
const history = [];
const gizmo = { controls: {}, record(change) { history.push(change); change.redo(); } };
const paint = createRainControl({ $: id => controls[id], gizmo, projectsAvailable });
const click = value => { controls.mapRain.checked = value; controls.mapRain.onchange(); };
const map = { scope: 'map', source: { map: 'test-map', sha256: 'same' } };
editor.setActiveMapId(map.source.map);
editor.setData(map);
editor.setProject({ doc: {} });
paint();
assert.equal(controls.mapRainRow.hidden, true);
click(true);
assert.equal(editor.projectRain, false);
assert.equal(history.length, 0);

const atmosphere = { fog: { FogHeight: 104 }, postProcess: { Bloom_Scale: 0.2 } };
const sun = { heading: 90 };
const original = { overrides: [], added: [], atmosphere, sun };
const editState = () => sortState({ overrides: [], added: [], rain: editor.projectRain, atmosphere: editor.projectAtmosphere, sun: editor.projectSun });
const doc = { ...original, id: 'test', name: 'New map', source: map.source, blankBase: { version: 2 }, schemaVersion: 26, revision: 1 };
editor.setProject({ doc });
editor.setData({ ...map, preview: true });
paint();
assert.equal(controls.mapRain.disabled, true);
click(true);
assert.equal(history.length, 0);
editor.setData(map);
paint();
assert.equal(controls.mapRainRow.hidden, false);
assert.equal(controls.mapRain.disabled, false);
assert.equal(controls.mapRain.checked, false);
for (const rain of [undefined, false, null, 'true', 1]) {
  assert.equal('rain' in sortState({ ...original, rain }), false);
  assert.equal(stateKey({ ...original, rain }), stateKey(original));
}

const vector = { toArray: () => [0, 0, 0] };
let written, draft;
api.save = async (id, next, revision) => { written = next; return { revision: revision + 1 }; };
api.keepRecovery = async (id, state) => { draft = state; return {}; };
api.recovery = async () => null;
api.buildStatus = async () => null;
const session = createDocumentSession({
  gizmo, camera: { position: vector }, controls: { target: vector }, editState,
  applyState(state) {
    editor.setProjectRain(state.rain);
    editor.setProjectAtmosphere(state.atmosphere);
    editor.setProjectSun(state.sun);
    return { overrides: [], added: [], groups: [], areaLightBindings: [] };
  },
  loadingState() {}, openingProgress() {}, bombHelperFix() {}, setLastBuild() {},
  currentStateKey: () => stateKey(editState()), documentWrites: { run: task => task(), wait: async () => {} },
  touchRecent() {}, editChanged() {}, flashHint() {},
});
async function open(doc) {
  await session.openProject({ id: doc.id, done: { doc: { ...doc, view: null } } }, { step() {} });
  paint();
  assert.equal(session.dirty(), false);
}
await open(doc);
click(true);
assert.equal(history.length, 1);
assert.equal(session.dirty(), true);
assert.equal(editState().rain, true);
history[0].undo();
assert.equal(controls.mapRain.checked, false);
assert.equal(session.dirty(), false);
history[0].redo();
assert.equal(controls.mapRain.checked, true);
await session.keepRecovery();
assert.equal(draft.rain, true);
assert.equal(await session.saveProject(), true);
assert.equal(written.rain, true);
const savedWithRain = editor.project.doc;
assert.deepEqual(written.atmosphere, atmosphere);
assert.deepEqual(written.sun, sun);
assert.equal(session.dirty(), false);
click(false);
assert.equal(session.dirty(), true);
await session.keepRecovery();
assert.equal('rain' in draft, false);
assert.equal(await session.saveProject(), true);
assert.equal('rain' in written, false);
assert.deepEqual(editor.projectAtmosphere, atmosphere);
assert.deepEqual(editor.projectSun, sun);
assert.equal(session.dirty(), false);
const savedDry = editor.project.doc;
await open(savedWithRain);
assert.equal(controls.mapRain.checked, true);
await open(savedDry);
assert.equal(controls.mapRain.checked, false);
