// The words of passing the user's assets on (web/asset_exchange_words.js): a reimport's preview rows (a slot kept with
// its glow, one renamed by its place, one added, one gone with what it held), a bundle check's rows (new, the same,
// reused, in conflict with its two choices, a prefab's), what a replace changes, the note under them, and an export.
// Run: node tools/viewer/tests/asset_exchange_words_test.mjs
import assert from 'node:assert/strict';
import { bundleNote, bundleRefusal, bundleRows, exportWords, importedWords, referencesWords, reimportNote, reimportRows,
         prefabExportChoice, replaceWords, seenOf } from '../web/asset_exchange_words.js';

// ---- a reimport's preview
const box = [0, 0, 0, 96, 96, 64];
const preview = {
  id: 'crate', name: 'Crate', revision: 3, before: { box, triangles: 12 }, after: { box: [0, 0, 0, 288, 96, 64], triangles: 40 },
  slots: [{ state: 'kept', name: 'Wood', kept: ['glow'] }, { state: 'renamed', name: 'Metal2', was: 'Metal', kept: [] },
          { state: 'added', name: 'Glass', kept: [] }, { state: 'removed', name: 'Rope', lost: ['glow'] }],
  collision: { mode: 'boxes', cell: 24 }, helpers: { before: 0, after: 0 },
  notes: [{ code: 'larger', warn: true, words: 'it is much larger than it was (x 1.0 to 3.0 tiles): its placements grow with it' },
          { code: 'slot-gone', warn: true, words: 'the slot "Rope" is gone' }],
  weight: { before: { disk: 1 << 20, memory: 2 << 20 }, after: { disk: 3 << 20, memory: 4 << 20 } }, same: false };
const rows = reimportRows(preview);
const row = what => rows.find(r => r.what === what);
assert.equal(row('Size').mark, 'warn');
assert.match(row('Size').words, /→/);
assert.match(row('Size').words, /larger than it was/);
assert.equal(row('Pivot').mark, 'ok');
assert.equal(row('Triangles').words, '12 → 40');
assert.match(row('Materials').words, /^3 slots: “Wood” kept with glow strength; “Metal” is “Metal2” now \(matched by its place in the file\); “Glass” added; “Rope” gone, and its glow strength with it$/);
assert.equal(row('Materials').mark, 'warn');
assert.equal(row('Collision').words, 'Boxes of 24, kept');
assert.match(row('Weight').words, /1\.0 MB → 3\.0 MB on disk/);
assert.equal(row('Notes').words, 'Nothing else changes');
assert.match(reimportNote(preview), /revision 4, keeping revision 3/);
const moved = reimportRows({ ...preview, slots: [], notes: [{ code: 'moved', warn: true, words: 'it stands elsewhere about its pivot' }] });
assert.equal(moved.find(r => r.what === 'Pivot').mark, 'warn');
assert.equal(moved.find(r => r.what === 'Pivot').words, 'It stands elsewhere about its pivot');
assert.match(reimportRows({ ...preview, after: preview.before, slots: [], notes: [], same: true }).at(-1).words, /same model/);

// ---- a bundle's check
assert.deepEqual(seenOf({}), {});
assert.deepEqual(seenOf({ dependencies: 'shared', materials: [{ key: 'material/sand', state: 'reuse', reuse: 'dust' }] }),
  { dependencies: 'shared', 'material/sand': { state: 'reuse', revision: null, digest: null, reuse: 'dust' } });
const check = { ok: true, editor: '0.12.0', plan: {
  models: [{ key: 'model/crate', id: 'crate', name: 'Crate', state: 'add', triangles: 12, bytes: 5000, facts: { box } },
           { key: 'model/lamp', id: 'lamp', name: 'Lamp', state: 'same', triangles: 8, bytes: 900, here: { revision: 2 } },
           { key: 'model/post', id: 'post', name: 'Post', state: 'reuse', reuse: 'old-post', triangles: 8, bytes: 900 },
           { key: 'model/stall', id: 'stall', name: 'Stall', state: 'conflict', keepAs: 'stall-2', choices: ['keep', 'replace'],
             triangles: 30, bytes: 9000, licence: 'CC-BY 4.0', credits: 'A maker',
             here: { state: 'ok', revision: 5, name: 'Market stall' },
             uses: { prefabs: [{ id: 'p1', name: 'Market', placements: 2 }], projects: [{ id: 'x', name: 'Town', placements: 1 }] } }],
  prefab: { key: 'prefab/p9', id: 'p9', name: 'Yard', state: 'add', uses: ['crate', 'stall'], pieces: 4 },
  missing: [{ kind: 'model', id: 'gone', words: 'the bundle names it without carrying it' }] } };
const brows = bundleRows(check);
assert.deepEqual(brows.map(r => r.key), ['model/crate', 'model/lamp', 'model/post', 'model/stall', 'prefab/p9', 'missing/model/gone']);
assert.match(brows[0].words, /^A new model \(crate\): 1 × 1 tiles/);
assert.match(brows[1].words, /nothing is written/);
assert.match(brows[2].words, /as old-post/);
assert.equal(brows[3].mark, 'warn');
assert.deepEqual(brows[3].choices, ['keep', 'replace']);
assert.match(brows[3].words, /Keep both \(this one as stall-2\), or replace yours/);
assert.equal(brows[3].credits, 'Licence: CC-BY 4.0 · Credits: A maker');
assert.match(brows[4].words, /4 pieces, placing 2 models/);
assert.equal(brows[5].mark, 'warn');
assert.equal(replaceWords(brows[3], 3), 'Replacing it changes 3 placements in what is open, the prefab “Market” (2 placements), the project “Town” (1 placement): they take the new model, and Builds made before are stale.');
assert.match(replaceWords({ uses: { prefabs: [], projects: [] } }), /changes no map or prefab/);
// A material can be used on a zone, a model or its wreck. Count pieces and name the material in the warning.
const [paint] = bundleRows({ ok: true, plan: { models: [], materials: [
  { key: 'material/paint', id: 'paint', name: 'Paint', state: 'conflict', choices: ['keep', 'replace'],
    here: { state: 'ok', revision: 2, name: 'Blue paint' }, keepAs: 'paint-2',
    uses: { ...brows[3].uses, models: ['cart', 'wreck'] } },
] } });
assert.deepEqual(paint.uses.models, ['cart', 'wreck']);
assert.match(replaceWords(paint, 3), /3 pieces in what is open, the prefab “Market” \(2 pieces\), the project “Town” \(1 piece\)/);
assert.match(replaceWords(paint, 3), /new material/);
assert.doesNotMatch(replaceWords(paint, 3), /new model/);
assert.doesNotMatch(replaceWords({ kind: 'material' }), /changes no map|nothing open/i);
assert.match(replaceWords({ kind: 'material', uses: { models: [], prefabs: [], projects: [] } }), /No .*pieces/);
assert.equal(bundleNote(check, { 'model/stall': 'keep' }), 'Import writes 3 assets, all together or none.');
assert.equal(bundleNote(check, { 'model/stall': 'replace' }), 'Import writes 3 assets (1 replacing yours, the one before kept), all together or none.');
assert.match(bundleNote({ ok: true, plan: { models: [check.plan.models[1]], prefab: null } }), /writes nothing/);
assert.deepEqual(bundleRefusal({ message: 'This bundle can\'t be imported: it is cut short.', remedy: 'Copy it again.' }),
                 { reason: 'This bundle can\'t be imported: it is cut short.', remedy: 'Copy it again.' });
assert.deepEqual(bundleRows({ ok: false }), []);

// ---- an import's answer and an export
assert.equal(importedWords({ imported: [{ kind: 'model', id: 'crate', action: 'add' }, { kind: 'model', id: 'stall-2', action: 'kept both' },
                                        { kind: 'model', id: 'lamp', action: 'same' }, { kind: 'prefab', name: 'Yard', action: 'add' }], missing: [] }),
             'Imported crate, stall-2 (beside yours), the prefab “Yard”; 1 asset your library had already');
assert.match(importedWords({ imported: [{ kind: 'model', id: 'lamp', action: 'same' }] }), /^Nothing to import/);
assert.equal(exportWords({ file: 'Yard.zip', zipBytes: 2 << 20, contents: [{ kind: 'model', name: 'Crate' }, { kind: 'prefab', name: 'Yard' }], missing: [] }),
             'Yard.zip: 1 model (Crate) and the prefab, 2.0 MB');
assert.match(exportWords({ file: 'Yard.zip', bytes: 100, contents: [{ kind: 'prefab', name: 'Yard' }], missing: [{ id: 'crate' }] }), /left out: crate$/);
assert.match(referencesWords(2), /names its 2 models by id only: whoever imports it needs those models/);
assert.match(referencesWords(1), /^Without it the file names its model by id only: whoever imports it needs that model/);
// A material used directly by a wall or floor travels without any model.
const onlyPrefab = {contents: [{kind: 'prefab'}], missing: []};
assert.equal(prefabExportChoice(onlyPrefab), null);
const paintOnly = prefabExportChoice({contents: [...onlyPrefab.contents, {kind: 'material'}], missing: []});
assert.match(paintOnly.included, /1 material/);
assert.match(paintOnly.excluded, /material/);
assert.doesNotMatch(paintOnly.included + paintOnly.excluded, /model/);
const both = prefabExportChoice({contents: [{kind: 'model'}, {kind: 'material'}], missing: [{kind: 'material', id: 'sand'}]});
assert.match(both.included, /1 model and 1 material/);
assert.match(both.included, /sand/);
assert.match(both.excluded, /models and materials/);
const absent = prefabExportChoice({...onlyPrefab, missing: [{kind: 'material', id: 'sand'}]});
assert.match(absent.included, /sand/);
assert.match(absent.excluded, /sand/);
// (a saved look, stage M6: its row, its export's words, its import's)
const lookPlan = { ok: true, plan: { models: [], materials: [], prefab: null, missing: [],
  looks: [{ key: 'look/sand-wall', kind: 'look', id: 'sand-wall', name: 'Sand wall', state: 'conflict', keepAs: 'sand-wall-2', choices: ['keep', 'replace'],
            here: { state: 'ok', revision: 3, name: 'Mine' } }] } };
const [lookRow] = bundleRows(lookPlan);
assert.equal(lookRow.what, 'Look “Sand wall”');
assert.match(lookRow.words, /Keep both \(this one as sand-wall-2\), or replace yours: walls given yours keep theirs/);
assert.deepEqual(lookRow.choices, ['keep', 'replace']);
assert.match(bundleNote(lookPlan, { 'look/sand-wall': 'replace' }), /^Import writes 1 asset \(1 replacing yours/);
assert.equal(exportWords({ file: 'Sand wall.zip', bytes: 3 << 20, contents: [{ kind: 'material', name: 'Sand' }, { kind: 'look', name: 'Sand wall' }], missing: [] }),
             'Sand wall.zip: the look “Sand wall” with 1 material from pictures (Sand), 3.0 MB');
assert.equal(importedWords({ imported: [{ kind: 'material', id: 'sand', action: 'add' }, { kind: 'look', id: 'sand-wall-2', action: 'kept both' }] }),
             'Imported sand, the look sand-wall-2 (beside yours)');
const pack = {ok: true, plan: {selected: ['model/crate'], models: [
  {kind: 'model', key: 'model/crate', id: 'crate', name: 'Crate', state: 'add'},
  {kind: 'model', key: 'model/scrap', id: 'scrap', name: 'Scrap', state: 'add', requiredBy: ['model/crate']}],
  materials: [{kind: 'material', key: 'material/sand', id: 'sand', name: 'Sand', state: 'conflict',
    choices: ['keep', 'replace'], keepAs: 'sand-2', here: {state: 'ok', name: 'Old', revision: 3}, requiredBy: ['model/crate', 'model/scrap']},
  {kind: 'material', key: 'material/oil', id: 'oil', name: 'Oil', state: 'reuse', reuse: 'black-oil'}]}};
const packed = bundleRows(pack);
assert.deepEqual(packed.map(r => r.group), [0, 1, 1, 2]);
assert.match(packed[0].keepNote, /sand-2.*Crate, Scrap/);
assert.match(packed[2].words, /Wreck of Crate/);
assert.match(packed[3].words, /Reuse black-oil/);
assert.equal(bundleNote(pack), '3 new · 1 reused');
assert.equal(bundleNote(pack, {'material/sand': 'replace'}), '2 new · 1 replaced · 1 reused');
assert.equal(importedWords({selected: ['model/crate'], imported: [{action:'kept both'},{action:'same'},{action:'replaced'}]}),
             'Asset pack · 1 new · 1 replaced · 1 reused');
console.log('asset exchange words: ok');
