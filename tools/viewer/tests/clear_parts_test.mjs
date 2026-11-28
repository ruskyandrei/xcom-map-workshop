// clear_parts.js: the parts a project cleared read from schema 9 and from 1 to 8, and a clear's parts over an earlier
// one (private/plans/done/modular-clear-plan.md, sections 2 and 4).
// Run: node tools/viewer/tests/clear_parts_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CLEAR_PARTS, WINDOW_PARTS, clearedPartsOf, keepsOutside, partCleared, partsAfter, patchLevels, patchesDropped, triggerCount,
         triggerWords } from '../web/clear_parts.js';

const twin = JSON.parse(readFileSync(new URL('./twin_constants.json', import.meta.url), 'utf8'));
assert.deepEqual(CLEAR_PARTS, twin.clearParts);
assert.ok(CLEAR_PARTS.every(k => WINDOW_PARTS.includes(k)));
const every = { pieces: {}, lights: {}, effects: {}, triggers: {} };

// schema 1 to 8: `cleared: true` is the four parts it meant (not schema 13's patch levels), the outside kept on each,
// the triggers left out when kept
assert.deepEqual(clearedPartsOf({ cleared: true }), every);
assert.deepEqual(clearedPartsOf({ cleared: true, clearKeepsOutside: true }),
                 Object.fromEntries(Object.keys(every).map(k => [k, { keepOutside: true }])));
assert.deepEqual(Object.keys(clearedPartsOf({ cleared: true, clearKeepsTriggers: true })), ['pieces', 'lights', 'effects']);
// (the ticks say nothing without the clear)
assert.equal(clearedPartsOf({ cleared: false, clearKeepsOutside: true }), null);
assert.equal(clearedPartsOf({}), null);
assert.equal(clearedPartsOf(null), null);
// schema 9: its record, tidied in the parts' order; a part it doesn't know, or not a record, left out; none is null
assert.deepEqual(clearedPartsOf({ cleared: { triggers: {}, pieces: { keepOutside: true } } }),
                 { pieces: { keepOutside: true }, triggers: {} });
assert.deepEqual(Object.keys(clearedPartsOf({ cleared: { triggers: {}, pieces: {} } })), ['pieces', 'triggers']);
assert.deepEqual(clearedPartsOf({ cleared: { roofs: {}, lights: true, effects: { keepOutside: 'yes' } } }), { effects: {} });
assert.equal(clearedPartsOf({ cleared: {} }), null);
assert.equal(clearedPartsOf({ cleared: [] }), null);

const parts = { lights: { keepOutside: true } };
assert.ok(partCleared(parts, 'lights') && !partCleared(parts, 'pieces') && !partCleared(null, 'lights'));
assert.ok(keepsOutside(parts, 'lights') && !keepsOutside(parts, 'pieces'));

// a clear over another: the parts asked join the earlier ones; the window's spawn points and landing zones leave no mark
assert.deepEqual(partsAfter(null, ['pieces', 'spawns', 'zones'], false), { pieces: {} });
assert.deepEqual(partsAfter({ lights: {} }, ['triggers'], true), { lights: {}, triggers: { keepOutside: true } });
// a part cleared twice keeps the outside only if both clears kept it
assert.deepEqual(partsAfter({ lights: {} }, ['lights'], true), { lights: {} });
assert.deepEqual(partsAfter({ lights: { keepOutside: true } }, ['lights'], true), { lights: { keepOutside: true } });
assert.deepEqual(partsAfter({ lights: { keepOutside: true } }, ['lights'], false), { lights: {} });
assert.equal(partsAfter(null, ['spawns'], true), null);

// (schema 13, KB-39) Long War's patch levels: a part of its own that never keeps the outside (a level goes whole),
// dropped too by a clear of the pieces
assert.deepEqual(partsAfter(null, ['pieces', 'patches'], true), { pieces: { keepOutside: true }, patches: {} });
assert.deepEqual(clearedPartsOf({ cleared: { patches: { keepOutside: true } } }), { patches: {} });
assert.ok(patchesDropped({ patches: {} }) && patchesDropped({ pieces: {} }) && !patchesDropped({ lights: {} }) && !patchesDropped(null));
// the levels the map's missions stream that are Long War's (export 13's kind), each once, and their hidden pieces
const streamed = { missions: [{ streams: ['CIN_DropshipIntros', 'patch_bar', 'patch_hide_randomized_objects'] }, { streams: ['patch_bar', 'URB_Bar_CNH'] }],
                   streams: { patch_bar: { kind: 'lwr', objects: [{ hidden: true }, { hidden: true }, { hidden: false }] },
                              patch_hide_randomized_objects: { kind: 'lwr', objects: [] }, URB_Bar_CNH: { kind: 'mission', objects: [{ hidden: true }] } } };
assert.deepEqual(patchLevels(streamed), { names: ['patch_bar', 'patch_hide_randomized_objects'], hidden: 2 });
assert.deepEqual(patchLevels(streamed, [streamed.missions[1]]), { names: ['patch_bar'], hidden: 2 });
assert.deepEqual(patchLevels({ missions: [{ streams: ['URB_Bar_CNH'] }], streams: streamed.streams }), { names: [], hidden: 0 });
assert.deepEqual(patchLevels(null), { names: [], hidden: 0 });

// the triggers' row in words (export 39's triggerCounts): touch triggers, water volumes and sight points
assert.equal(triggerWords({ volumes: 7, water: 1, sight: 1 }), '6 touch triggers, 1 water volume and 1 sight point');
assert.equal(triggerWords({ volumes: 1, water: 0, sight: 0 }), '1 touch trigger');
assert.equal(triggerWords({ volumes: 0, water: 0, sight: 0 }), '');
assert.equal(triggerWords(null), '');
// (export 51) the voice lines the map's script plays at a moment of the battle: AlienBase01's closing line
assert.equal(triggerWords({ volumes: 44, water: 0, sight: 8, talk: 1 }), '44 touch triggers, 8 sight points and 1 voice line');
assert.equal(triggerWords({ volumes: 0, water: 0, sight: 0, talk: 16 }), '16 voice lines');
assert.equal(triggerCount({ volumes: 7, water: 1, sight: 1, talk: 2 }), 10);
assert.equal(triggerCount({ volumes: 7, water: 1, sight: 1 }), 8);
assert.equal(triggerCount(null), 0);
console.log('clear_parts_test: ok');
