// The words of saved looks (web/look_words.js): a card's lines, the Save as look window's rows and its line on the
// materials, the name a look is offered, the hint after one is given, the picker's saved cards, and whether a wall shows
// a look as saved (the Assets side's In this map).
// Run: node tools/viewer/tests/look_words_test.mjs
import assert from 'node:assert/strict';
import { appliedWords, keepRows, lookLines, referenceWords, savedTitle, showsLook, shownLooks, suggestedName } from '../web/look_words.js';

const row = { state: 'ok', id: 'red-brick', name: 'Red brick', revision: 2, setting: 'Urban', base: { name: 'Bar Int Wall B', setting: 'bar interior' },
              materials: [{ zone: 'A.surface', asset: 'red-brick', name: 'Red brick', state: 'held' }, { zone: 'trim', game: 'URB_Bar.Materials.Bar_Trim' }],
              keeps: ['Face 1: Bar Int Wall B, side A'], tags: ['brick'] };

// ---- a card
assert.deepEqual(lookLines(row), ['Look · on Bar Int Wall B', '2 materials · Urban']);
assert.deepEqual(lookLines({ ...row, materials: [{ zone: 'A.surface', asset: 'x', state: 'missing' }], setting: null })[1], '1 material (1 not in your library)');
assert.match(lookLines({ state: 'newer' })[0], /newer editor/);

// ---- the window
assert.deepEqual(keepRows(['Face 1: a'], ['its size']), [{ mark: 'keep', text: 'Face 1: a' }, { mark: 'leave', text: 'Not kept: its size' }]);
assert.equal(referenceWords(row.materials), 'It names Red brick by reference: exported, the look takes the material with it.');
assert.equal(referenceWords([{ zone: 'trim', game: 'A.B.C' }]), 'Its game materials go by name: a wall given it brings them as a material change does.');
assert.equal(referenceWords([]), '');
assert.equal(suggestedName({ base: { name: 'Bar Int Wall B' }, materials: row.materials }), 'Red brick on Bar Int Wall B');
assert.equal(suggestedName({ base: { name: 'Bar Int Wall B' }, materials: [{ zone: 'trim', game: 'URB_Bar.Materials.Bar_Trim' }] }), 'Bar Trim on Bar Int Wall B');
assert.equal(suggestedName({ base: { name: 'Bar Int Wall B' }, materials: [] }), 'Bar Int Wall B look');

// ---- the hint
assert.equal(appliedWords('red brick', 2, []), 'red brick');
assert.equal(appliedWords('red brick', 2, [{ words: 'face 2 too thin' }, { words: 'face 2 too thin' }]), 'red brick: face 2 too thin');

// ---- the picker's saved cards
assert.deepEqual(shownLooks([row, { ...row, id: 'x', state: 'newer' }], ['brick']).map(r => r.id), ['red-brick']);
assert.deepEqual(shownLooks([row], [], 'Urban').length, 1);
assert.deepEqual(shownLooks([row], [], 'Desert').length, 0);
assert.match(savedTitle(row), /^Red brick \(yours: red-brick, revision 2\)\nFace 1/);

// ---- In this map: a wall shows a look as saved when every field it does not keep of its own is the look's
const left = ['x0', 'x1', 'y0', 'y1', 'z0', 'z1', 'tall', 'openings', 'seed', 'free', 'mappingOrigin', 'cap'];
const choices = { look: { mesh: 'A.B.C', measure: 1 }, sides: { A: { surface: { material: { asset: 'red-brick', revision: 2 } } } } };
const wall = { free: 1, x0: 0, x1: 96, y0: -8, y1: 8, z0: -16, z1: 256, seed: 4, openings: [], sides: { A: { surface: { material: { revision: 2, asset: 'red-brick' } } } },
               look: { measure: 1, mesh: 'A.B.C' } };
assert.equal(showsLook(wall, left, choices), true);
const capped = { ...wall, cap: { height: 8.5, overhang: 1.25, start: 3 } };
const older = { ...choices, cap: { height: 12, overhang: 5, end: 6 } };
assert.equal(showsLook(capped, left, choices), true);
assert.equal(showsLook(capped, left, older), true);
assert.equal(showsLook(wall, left, older), true);
assert.equal(showsLook({ ...capped, materials: { trim: { material: { game: 'X.Y.Z' } } } }, left, older), false);
assert.equal(showsLook({ ...wall, materials: { trim: { material: { game: 'X.Y.Z' } } } }, left, choices), false);
assert.equal(showsLook({ ...wall, look: { mesh: 'D.E.F', measure: 1 } }, left, choices), false);
assert.equal(showsLook(null, left, choices), false);

console.log('look words: ok');
