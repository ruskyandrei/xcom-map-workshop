// The asset view's pure rules (web/asset_view_rules.js): the drawn mesh's transform for an edited size and pivot, the
// box it stands in, the explicit pivot commands (exact, never rounded to a step), the pivot after a move on it, a size
// handle's drag kept from 0.01 to 100, the changes Save sends, the roles and their flags, a slot's glow strength and
// the tile and cover forecast's lines.
// Run: node tools/viewer/tests/asset_view_test.mjs
import assert from 'node:assert/strict';
import { boundWith, changesOf, collisionLine, collisionShort, dirtyOf, editOf, factorLine, fileBox, flagsWith, glowTyped, glowWith, liveBox, liveTransform,
         pivotCommand, pivotLine, pivotMoved, rolesLine, rolesOf, sizeDragged, sizeLine, tileLines } from '../web/asset_view_rules.js';

// a model saved at size 2 with its pivot at (10, 0, 5): its mesh's box as the server gives it
const record = { name: 'Crate', tags: ['Prop'], size: 2, pivot: [10, 0, 5], collision: { mode: 'hulls' }, light: { density: 0.2 }, flags: null,
                 facts: { box: [-20, 0, -10, 172, 96, 118] } };
const edit = editOf(record);
assert.deepEqual(liveTransform(record, edit), { k: 1, move: [0, 0, 0] });
assert.deepEqual(liveBox(record, edit), record.facts.box);
// at size 1 about the file's origin: the box halved and moved back by the pivot
assert.deepEqual(fileBox(record), [0, 0, 0, 96, 48, 64]);
// the edit at size 4, the pivot at the origin: twice as large, moved by s · p0
const bigger = { ...edit, size: 4, pivot: [0, 0, 0] };
assert.deepEqual(liveTransform(record, bigger), { k: 2, move: [40, 0, 20] });
assert.deepEqual(liveBox(record, bigger), [0, 0, 0, 384, 192, 256]);
assert.equal(sizeLine(record, bigger), '4 × 2 tiles, 1.3 storeys');
assert.equal(factorLine(1), 'at the file\'s own size');
assert.equal(factorLine(1.25), '1.25 × the file\'s size');

// the explicit commands: exact
assert.deepEqual(pivotCommand(record, edit, 'ground'), [10, 0, 0]);
assert.deepEqual(pivotCommand(record, edit, 'corner'), [0, 0, 5]);
assert.deepEqual(pivotCommand(record, edit, 'centre'), [48, 24, 5]);
assert.deepEqual(pivotCommand(record, edit, 'edge'), [48, 0, 5]);
assert.deepEqual(pivotCommand(record, edit, 'origin'), [0, 0, 0]);
assert.equal(pivotLine(record, { ...edit, pivot: [48, 24, 0] }), 'At the middle of its foot, on its lowest point');
assert.equal(pivotLine(record, { ...edit, pivot: [0, 0, 0] }), 'At its box\'s corner, on its lowest point');
// a move of the model on its pivot by 24 units across at size 2: the pivot goes 12 the other way
assert.deepEqual(pivotMoved(edit, [24, 0, 0]), [-2, 0, 5]);
// a fractional move (Snap off) is kept as it is
assert.deepEqual(pivotMoved(edit, [3.5, 0, 0]), [8.25, 0, 5]);

// a size handle's drag: the factor of the lengths, kept in 0.01 to 100
assert.equal(sizeDragged(2, 100, 150), 3);
assert.equal(sizeDragged(2, 100, 0.01), 0.01);
assert.equal(sizeDragged(50, 10, 1000), 100);
assert.equal(sizeDragged(1, 96, 97), 1.01042);

// the changes Save sends: only those edited
assert.deepEqual(changesOf(editOf(record), edit), {});
assert.equal(dirtyOf(editOf(record), edit), false);
assert.deepEqual(changesOf(editOf(record), { ...edit, size: 3, pivot: [0, 0, 0] }), { size: 3, pivot: [0, 0, 0] });
assert.deepEqual(changesOf(editOf(record), { ...edit, flags: {} }), {});
assert.deepEqual(changesOf(editOf({ ...record, flags: { cover: false } }), { ...edit, flags: null }), { flags: null });

// the roles: a structure's, scenery's with no collision, the asset's flags over them
const defaults = { structure: { walking: true, cover: true, sight: true, floor: false, mouse: true },
                   scenery: { walking: false, cover: false, sight: false, floor: false, mouse: true } };
assert.deepEqual(rolesOf(defaults, edit), defaults.structure);
assert.deepEqual(rolesOf(defaults, { ...edit, collision: { mode: 'none' } }), defaults.scenery);
assert.deepEqual(flagsWith(defaults, edit, 'cover', false), { cover: false });
assert.equal(flagsWith(defaults, { ...edit, flags: { cover: false } }, 'cover', true), null);
// (one that breaks into a wreck is a floor by default, F-776: its wreck's top is one only so; leaving nothing, not)
const wrecked = { ...edit, breaks: { hitPoints: 5, wreck: { asset: 'crate-wreck', revision: 1 } } };
const withWreck = { ...defaults, wreck: { floor: true } };
assert.equal(rolesOf(withWreck, wrecked).floor, true);
assert.equal(rolesOf(withWreck, { ...wrecked, breaks: { hitPoints: 5 } }).floor, false);
assert.equal(rolesOf(withWreck, { ...wrecked, collision: { mode: 'none' } }).floor, false);
assert.equal(flagsWith(withWreck, wrecked, 'floor', true), null);
assert.deepEqual(flagsWith(withWreck, wrecked, 'floor', false), { floor: false });
assert.equal(rolesOf(withWreck, { ...wrecked, flags: { floor: false } }).floor, false);
assert.equal(rolesLine(defaults.structure), 'blocks walking and sight · gives cover · no floor');
assert.equal(collisionLine('none', []), 'None: units walk through it, and it gives no cover');
assert.equal(collisionLine('hulls', [[], []]), '2 solids: a hull round each of its parts');
assert.equal(collisionLine('boxes', [[]], 48), '1 solid: boxes filled in cells of 48 units');
assert.equal(collisionShort('boxes', [[], []], 24), 'Boxes of 24 · 2 solids');
// a cell kept in the edit and sent when changed
const boxed = editOf({ ...record, collision: { mode: 'boxes', cell: 24 } });
assert.deepEqual(boxed.collision, { mode: 'boxes', cell: 24 });
assert.deepEqual(changesOf(boxed, { ...boxed, collision: { mode: 'boxes', cell: 12 } }), { collision: { mode: 'boxes', cell: 12 } });

// a slot's glow strength: 1 where the record leaves it out, kept in 0 to 16 and never rounded; only a changed slot sent
const glowing = editOf({ ...record, slots: [{ name: 'Body', source: 0, glow: 2 }, { name: 'Lamp', source: 1 }] });
assert.deepEqual(glowing.slots, [{ name: 'Body', source: 0, glow: 2 }, { name: 'Lamp', source: 1, glow: 1 }]);
assert.equal(glowTyped('3.25'), 3.25);
assert.equal(glowTyped('40'), 16);
assert.equal(glowTyped('-1'), 0);
assert.equal(glowTyped(''), null);
assert.equal(glowTyped('bright'), null);
// (a slot is edited by its place, sent with its source: the file's material it is, KB-176)
assert.deepEqual(changesOf(glowing, glowWith(glowing, 1, 6.5)), { slots: [{ name: 'Lamp', source: 1, glow: 6.5 }] });
assert.deepEqual(changesOf(glowing, glowWith(glowing, 0, 2)), {});
assert.deepEqual(editOf(record).slots, []);
// two slots named alike (two of the file's materials named Metal): a glow or a binding on one is on it alone
const twins = editOf({ ...record, slots: [{ name: 'Metal', source: 0 }, { name: 'Metal', source: 1 }] });
assert.deepEqual(glowWith(twins, 0, 2).slots.map(s => s.glow), [2, 1]);
assert.deepEqual(changesOf(twins, glowWith(twins, 0, 2)), { slots: [{ name: 'Metal', source: 0, glow: 2 }] });
const steel = { asset: 'steel', revision: 1 };
assert.deepEqual(boundWith(twins, 1, steel).slots.map(s => s.material ?? null), [null, steel]);
assert.deepEqual(changesOf(twins, boundWith(twins, 1, steel)), { slots: [{ name: 'Metal', source: 1, glow: 1, material: steel }] });
// (the triangles with no material are a slot of their own, source null)
assert.deepEqual(editOf({ ...record, slots: [{ name: 'No material', source: null }] }).slots, [{ name: 'No material', source: null, glow: 1 }]);

// the forecast in words: tiles filled and in part, the sides given high and low cover, the floor, the gaps
assert.deepEqual(tileLines(null), []);
assert.deepEqual(tileLines({ none: true }), [{ text: 'Tiles and cover: none. Soldiers walk and see through it.' }]);
const lines = tileLines({ counts: { filled: 2, partly: 1, covered: 3, low: 1, high: 3, floors: 0, gaps: 1 } });
assert.deepEqual(lines.map(l => l.text), ['Tiles: it fills 2 tiles, and 1 in part.', 'Cover: 3 tiles round it get cover from it, 3 sides high and 1 side low.',
                                          '1 tile beside a filled one gets no cover from it: its side ends too far into the filled tile. Pivot\'s Box corner puts its sides on tile lines.']);
assert.equal(lines[2].warn, true);
assert.equal(tileLines({ counts: { filled: 1, partly: 0, covered: 0, low: 0, high: 0, floors: 1, gaps: 0 } }).map(l => l.text).join(' '),
             'Tiles: it fills 1 tile. Cover: no tile round it gets cover from it. Floor: 1 tile on it to stand on.');
// which light charts, and why (stage C1): the file's own, or the Build's with the reason its own were passed over
// (the Light section's line short, the reason whole in its tip)
const { chartsLine, chartsTip } = await import('../web/asset_view_rules.js');
const passedOver = [{ method: 'second', words: 'its own second texture coordinates leave 88% thin' }, { code: 'light-charts-thin', words: 'y' }];
const thinOwn = [{ code: 'light-charts-thin', words: 'its own leave 91% thin: its baked light may show blotches' }];
assert.equal(chartsLine('second', []), 'Light charts: the file\'s own');
assert.equal(chartsLine('first', passedOver), 'Light charts: the Build\'s (its own passed over)');
assert.equal(chartsLine('second', thinOwn), 'Light charts: the file\'s own (they may light unevenly)');
assert.equal(chartsLine('split', []), 'Light charts: the Build\'s, split');
assert.equal(chartsTip('second', []), 'Light charts: its file\'s own second texture coordinates');
assert.equal(chartsTip('first', passedOver),
             'Light charts: laid out by the Build from its texture\'s islands, since its own second texture coordinates leave 88% thin');
assert.equal(chartsTip('first', [{ method: 'second', words: 'the file has no second texture coordinates' }]),
             'Light charts: laid out by the Build from its texture\'s islands, since the file has no second texture coordinates');
assert.equal(chartsTip('second', thinOwn),
             'Light charts: its file\'s own second texture coordinates; its own leave 91% thin: its baked light may show blotches');
for (const why of [[], passedOver, thinOwn]) for (const m of ['second', 'first', 'split']) assert.ok(chartsLine(m, why).length <= 64, chartsLine(m, why));
assert.equal(chartsLine(null), '');
assert.equal(chartsTip(null), '');
console.log('asset_view: ok');
