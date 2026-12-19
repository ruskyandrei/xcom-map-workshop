// A wreck in the same file in the Import window, pure (web/asset_pair_choice.js; stage B3): the choice a check holding
// a pair starts with and keeps, the check its rows are listed from for each choice, what Import and Reimport send for
// it, and its words; a check holding no pair, or a refused one, changes nothing.
// Run: node tools/viewer/tests/asset_pair_choice_test.mjs
import assert from 'node:assert/strict';
import { pairBody, pairChoice, pairShown, pairWords } from '../web/asset_pair_choice.js';

const whole = { facts: { triangles: 12 } }, wreck = { facts: { triangles: 24 } };
const imported = () => ({ ok: true, found: { facts: { triangles: 36 } },
  pair: { default: 'pair', objects: { whole: ['Crate'], wreck: ['Crate_wreck'] }, ids: { whole: 'crate', wreck: 'crate-wreck' },
          names: { whole: 'Crate', wreck: 'Crate wreck' }, whole, wreck } });

// an import: the pair by default, its whole half's rows; one model the whole file's
const check = imported();
assert.equal(pairChoice(check), 'pair');
assert.equal(pairShown(check, 'import').found, whole);
assert.deepEqual(pairBody(check, 'import'), { as: 'pair' });
assert.match(pairWords(check, 'import'), /Crate_wreck beside Crate.*Two models: Crate .*breaking at 90 hit points, and its wreck Crate wreck \(24 triangles\), standing where the file puts it/);
check.pairAs = 'one';
assert.equal(pairShown(check, 'import'), check);
assert.deepEqual(pairBody(check, 'import'), { as: 'one' });
assert.match(pairWords(check, 'import'), /One model of the whole file/);

// no pair, a refused file, a pair the server could not make: nothing changes, nothing more is sent
for (const plain of [{ ok: true, found: {} }, { ok: false, refused: {}, pair: imported().pair }, { ok: true, pair: { refused: { code: 'x' } } }, null]) {
  assert.equal(pairChoice(plain), null);
  assert.deepEqual(pairBody(plain, 'import'), {});
  assert.deepEqual(pairBody(plain, 'reimport'), {});
  if (plain) assert.equal(pairShown(plain, 'import'), plain);
}

// a reimport: both by default, the whole half's preview over the model, the wreck's revision sent
const preview = { ok: true, upload: 't', before: { triangles: 12 }, after: { triangles: 36 },
  pair: { default: 'both', objects: { whole: ['Crate'], wreck: ['Crate_wreck'] }, wreck: { id: 'crate-wreck', name: 'Crate wreck', revision: 3, users: ['other'] },
          whole: { before: { triangles: 12 }, after: { triangles: 12 } }, wreckPreview: { before: { triangles: 24 }, after: { triangles: 30 } } } };
assert.equal(pairChoice(preview), 'both');
const shown = pairShown(preview, 'reimport');
assert.equal(shown.after.triangles, 12);
assert.equal(shown.upload, 't');
assert.deepEqual(pairBody(preview, 'reimport'), { both: true, wreckRevision: 3 });
assert.match(pairWords(preview, 'reimport'), /its wreck Crate wreck from Crate_wreck: 24 → 30 triangles, its revision 4\. It is the wreck of other too/);
preview.pairAs = 'one';
assert.equal(pairShown(preview, 'reimport').after.triangles, 36);
assert.deepEqual(pairBody(preview, 'reimport'), {});
assert.match(pairWords(preview, 'reimport'), /This model alone is taken from the whole file.*stays as it is/);

console.log('asset_pair_choice: ok');
