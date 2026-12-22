// The same default health cases are checked through the compiler and in the inspector.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { breakParent, defaultDurability, durabilityKind, MODEL_DURABILITY, modelBreakWords } from '../web/durability.js';
import { optionsOf, recordFields, stateOfRoot } from '../web/piece_records.js';
import { stateKey, validAdded, validOverride } from '../web/project.js';
import { stepDetail } from '../web/build_window.js';

const cases = new URL('../../editor/tests/durability_cases.json', import.meta.url);
for (const c of JSON.parse(readFileSync(cases, 'utf8'))) {
  assert.equal(Boolean(durabilityKind(c.piece, c.generated)), c.supported, c.name);
  assert.equal(defaultDurability(c.piece, c.generated), c.default, c.name);
}

const target = { package: 'URB_Bar', level: 'base', actor: 'TheWorld.PersistentLevel.XComDecoFracLevelActor_9' };
const copy = { id: 'e1', actor: target.actor + '_copy1', from: target, components: ['Wall'],
               location: [1, 2, 3], rotation: [0, 0, 0], generated: { kind: 'fracWall', version: 4 } };
const source = { added: { generated: copy.generated } };
for (const durability of [1, 125, 2147483647, 'indestructible']) {
  assert.ok(validOverride({ target, durability }));
  assert.ok(validAdded({ ...copy, durability }));
  const record = recordFields(stateOfRoot({ source, durability }));
  assert.deepEqual(record, { generated: copy.generated, durability });
  assert.equal(optionsOf({ ...copy, ...record }).durability, durability);
  assert.notEqual(stateKey({ added: [copy] }), stateKey({ added: [{ ...copy, ...record }] }));
}
assert.deepEqual(recordFields(stateOfRoot({ source })), { generated: copy.generated });
for (const durability of [null, true, 'default', 0, -1, 2147483648, 1.5, '123', {}, []]) {
  assert.ok(!validOverride({ target, durability }));
  assert.ok(!validAdded({ ...copy, durability }));
}
assert.ok(!validOverride({ target, deleted: true, durability: 10 }));
assert.ok(!validOverride({ target: { ...target, level: 'stream' }, durability: 10 }));
assert.ok(!validAdded({ ...copy, generated: { kind: 'ground' }, durability: 10 }));
// (a placed model's durability by its shape only, as the prefabs' and projects' checks take it: whether its asset
// breaks is the compiler's and the checks' to say, with a warning)
const model = { ...copy, generated: { kind: 'model', version: 1, model: { asset: 'crate', revision: 1 } } };
const modelCases = new URL('./model_durability_cases.json', import.meta.url);
for (const c of JSON.parse(readFileSync(modelCases, 'utf8'))) {
  assert.equal(validAdded({ ...model, durability: c.durability }), c.accepted, c.name);
}
assert.ok(!validAdded({ ...copy, generated: { kind: 'shell' }, durability: 10 }));
// (a placed model: none where its asset stays whole, its asset's hit points where it breaks, and its words: nothing
// says a breaking model stays whole)
const whole = { added: model, model: { asset: 'crate' } };
const breaking = { added: model, model: { asset: 'crate', breaks: { hitPoints: 90, blast: 'car' },
                                         breaksWords: ['It breaks in battle at 90 hit points, and leaves nothing.', 'A car\'s explosion: radius 165 (1.7 tiles).'] } };
assert.equal(durabilityKind(whole), null);
for (const source of [breaking, { actorClass: 'XComCollectible' }, { actorClass: 'XComDestructibleActor' }]) {
  assert.ok(breakParent({ source }));
  assert.ok(!breakParent({ source, durability: 'indestructible' }));
}
for (const source of [whole, { actorClass: 'XComFracLevelActor' }, { added: copy }, { cover: { type: 'high' } }])
  assert.ok(!breakParent({ source }));
assert.equal(defaultDurability(whole), null);
assert.equal(modelBreakWords(whole), MODEL_DURABILITY);
assert.equal(durabilityKind(breaking), 'prop');
assert.equal(defaultDurability(breaking), 90);
assert.match(modelBreakWords(breaking), /90 hit points.*radius 165/);
assert.doesNotMatch(modelBreakWords(breaking), /stays whole|no hit points/);
assert.equal(stepDetail('compile', { pieceDurability: 2, durabilityCopies: 1 }), '3 pieces with durability changed');
