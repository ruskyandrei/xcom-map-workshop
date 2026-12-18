// A placed model of the user's assets on the page: what is pure about it (web/made_models.js) and the Models tab's
// filter and words (web/models_tab.js shownModels, modelLine), the model section's changed line (web/model_panel.js
// changedWords) and a model's durability (web/durability.js). The triangles at a scale are held to asset_page.py by
// shared_cases_test.mjs (model_scale_cases.json); a mirror's numbers by made_mirror_test.mjs (made_mirror_cases.json).
import assert from 'node:assert/strict';
import { extraMeshWords, isModel, meshesOf, mirroredModel, mirrors, missingNotes, missingWords, modelBoxKey, modelMeshKey,
         modelWords, ownMesh, scaledBox, scaleOf, scaleText, sceneBounds, sizedModel, sizeWords, withScale } from '../web/made_models.js';
import { EMPTY_WORDS, modelLine, shownModels } from '../web/models_tab.js';
import { changedWords } from '../web/model_panel.js';
import { MODEL_DURABILITY, durabilityKind } from '../web/durability.js';

const g = (scale = null) => ({ kind: 'model', version: 1, model: { asset: 'crate', revision: 2 }, ...(scale ? { scale } : {}) });

// ---- the scale and its keys
assert.ok(isModel({ added: { generated: g() } }) && !isModel({ added: { generated: { kind: 'shell' } } }) && !isModel(null));
assert.deepEqual(scaleOf(g()), [1, 1, 1]);
assert.deepEqual(scaleOf(g([2, -1, 0.5])), [2, -1, 0.5]);
assert.equal(scaleText([1, 0.1 + 0.2, -0]), '1,0.3,0');
assert.equal(modelMeshKey('abc', [1, 1, 1]), 'model:abc:1,1,1');
assert.notEqual(modelMeshKey('abc', [1, -1, 1]), modelMeshKey('abc', [1, 1, 1]));
assert.equal(modelBoxKey('missing:crate', [0, 0, 0, 96, 96, 64]), 'model-box:missing:crate:0,0,0,96,96,64');
assert.ok(mirrors([-1, 1, 1]) && !mirrors([-1, -1, 1]) && mirrors([-1, -1, -1]));
assert.ok(!ownMesh([1, 1, 1]) && ownMesh([1, 1, 1.5]) && ownMesh([-1, 1, 1]));

// ---- its box at a scale and the scene's bounds
assert.deepEqual(scaledBox([-10, 0, 0, 30, 20, 40], [2, -1, 0.5]), [-20, -20, 0, 60, 0, 20]);
assert.deepEqual(sceneBounds([0, 0, 0, 2, 4, 4]), [1, 2, 2, 1, 2, 2, 3]);

// ---- Size and Mirror write its scale, never sizeBy; a scale past its limits is refused
assert.deepEqual(mirroredModel(g(), 0), { generated: g([-1, 1, 1]), shift: [0, 0, 0] });
assert.deepEqual(mirroredModel(g([-1, 1, 1]), 0), { generated: g(), shift: [0, 0, 0] });
assert.deepEqual(sizedModel(g(), [2, 1, 1]), { generated: g([2, 1, 1]) });
assert.deepEqual(sizedModel(g([2, -1, 1]), [0.5, 2, 1]), { generated: g([1, -2, 1]) });
assert.ok(sizedModel(g([50, 1, 1]), [3, 1, 1]).refused.includes('0.01 to 100'));
assert.ok(sizedModel(g(), [0.001, 1, 1]).refused);
assert.deepEqual(withScale(g([2, 1, 1]), [1, 1, 1]), g());
const before = g([2, 1, 1]);
mirroredModel(before, 1); sizedModel(before, [2, 2, 2]);
assert.deepEqual(before, g([2, 1, 1]), 'the request given is left as it was');

// ---- words
assert.equal(sizeWords([0, 0, 0, 240, 122, 176]), '2.5 × 1.3 tiles, 0.9 storeys');
assert.equal(sizeWords([0, 0, 0, 96, 96, 192], [2, -1, 1]), '2 × 1 tiles, 1 storeys');
assert.equal(meshesOf([[1, 1, 1], [1, 1, 1], [2, 1, 1]]), 2);
assert.equal(extraMeshWords([1, 1, 1], []), '');
assert.equal(extraMeshWords([1, 1, 1], [[1, 1, 1], [2, 1, 1]]), '');
assert.match(extraMeshWords([2, 1, 1], [[1, 1, 1]]), /own size makes another mesh/);
assert.match(extraMeshWords([-1, 1, 1], [[1, 1, 1]]), /own mirror makes another mesh/);
const record = { name: 'Crate', revision: 3, facts: { box: [0, 0, 0, 96, 96, 64], triangles: 21020 }, collision: { mode: 'hulls', solids: [[], []] },
                 light: { density: 0.2 } };
assert.deepEqual(modelWords(record, g()), { title: 'Crate', sub: 'Model · revision 3 · your library',
                                            state: '1 × 1 tiles, 0.3 storeys · 21,020 triangles · 2 collision hulls · light 0.2' });
assert.match(modelWords(record, g([2, 1, 1])).state, /^2 × 1 tiles, 0.3 storeys · scale 2 × 1 × 1 · /);
assert.match(modelWords({ ...record, collision: { mode: 'boxes', cell: 24, solids: [[]] } }, g()).state, / · 1 collision box · /);
assert.match(modelWords({ ...record, collision: { mode: 'given', solids: [[], [], []] } }, g()).state, / · 3 collision solids · /);
assert.match(modelWords({ ...record, collision: { mode: 'none', solids: [] } }, g()).state, / · no collision \(scenery\) · /);
assert.match(modelWords({ ...record, collision: { mode: 'none' } }, g()).state, /no collision \(scenery\)/);
assert.equal(modelWords(null, g()).state, 'Reading the model…');
const deleted = missingWords('crate', { deleted: { when: '20261217' } });
assert.equal(deleted.chip, 'Missing');
assert.equal(deleted.head, 'Deleted from your library on 17 Dec 2026.');
assert.match(deleted.state, /^The view draws its last known box, and the Build leaves it out/);
assert.equal(missingWords('crate', {}).head, 'Not in your library.');
assert.match(missingWords('crate', {}).state, /^crate is a model of another computer's library/);
assert.deepEqual(missingNotes([{ said: { id: 'crate', deleted: {} } }, { said: { id: 'b' }, status: 404 }, { status: 0, words: 'offline' }]).map(w => w.split(',')[0]),
                 ['The model crate is deleted from your library', 'The model b is not in your library', 'The model named is not readable (offline)']);

// ---- the Models tab: the find box (name, id, tag; every word), a tag, the favourites, this map's own, the sorts
const models = [
  { id: 'market-stall', name: 'Market stall', tags: ['Prop', 'Market'], savedAt: '2026-12-10', state: 'ok', facts: { size: [240, 122, 176], box: [0, 0, 0, 240, 122, 176], triangles: 21020 } },
  { id: 'radar', name: 'Radar dish', tags: ['Prop'], savedAt: '2026-12-12', state: 'ok', facts: { size: [192, 192, 270], box: [0, 0, 0, 192, 192, 270], triangles: 8400 } },
  { id: 'crane', name: 'Harbour crane', tags: ['Structure'], savedAt: '2026-12-01', state: 'ok', facts: { size: [288, 864, 1020], box: [0, 0, 0, 288, 864, 1020], triangles: 46800 } },
];
const ids = list => list.map(m => m.id);
assert.deepEqual(ids(shownModels(models)), ['radar', 'market-stall', 'crane'], 'last saved first');
assert.deepEqual(ids(shownModels(models, { sort: 'name' })), ['crane', 'market-stall', 'radar']);
assert.deepEqual(ids(shownModels(models, { sort: 'size' })), ['crane', 'radar', 'market-stall'], 'by the volume of its box');
assert.deepEqual(ids(shownModels(models, { words: 'MARKET st' })), ['market-stall']);
assert.deepEqual(ids(shownModels(models, { words: 'prop' })), ['radar', 'market-stall'], 'by a tag');
assert.deepEqual(ids(shownModels(models, { words: 'crane', tag: 'Prop' })), []);
assert.deepEqual(ids(shownModels(models, { favourites: new Set(['crane']) })), ['crane']);
assert.deepEqual(ids(shownModels(models, { inMap: id => (id === 'radar' ? 3 : 0) })), ['radar']);
assert.equal(modelLine(models[0]), '2.5 × 1.3 tiles, 0.9 storeys · 21,020 triangles');
assert.match(modelLine({ state: 'newer' }), /newer editor/);
assert.match(modelLine({ state: 'unreadable', error: 'bad file' }), /bad file/);
assert.match(EMPTY_WORDS, /All assets…/);

// ---- the Model section's changed line: the last Build's assetsChanged (builds.py assets_changed)
assert.equal(changedWords('crate', null), '');
assert.equal(changedWords('crate', { package: { assetsChanged: [{ kind: 'material', id: 'crate', words: 'edited' }] } }), '');
assert.match(changedWords('crate', { package: { assetsChanged: [{ kind: 'model', id: 'crate', words: 'revision 2 to 3' }] } }),
             /^Changed in your library since this map's last Build \(revision 2 to 3\)/);

// ---- a model has no durability, and its row says why
assert.equal(durabilityKind({ actorClass: 'XComLevelActor', added: { generated: g() } }), null);
assert.match(MODEL_DURABILITY, /no hit points/);

// ---- a missing model's left-out row in the Build window: the compiler's (model_edits.py refuse), listed as any piece's
{
  const { leftOutList } = await import('../web/build_window.js');
  const message = 'StaticMeshActor_0_copy1: the model crate is not in the asset library, so it is left out of the build; the project keeps it';
  const gone = leftOutList({ state: 'built', job: { stages: [{ stage: 'compile', leftOutPieces: [{ code: 'model-missing', message, actor: 'StaticMeshActor_0_copy1' }] }] } });
  assert.match(gone.head, /^1 piece left out of this build/);
  assert.equal(gone.rows[0].message, message);
}

console.log('made_models_test: ok');
