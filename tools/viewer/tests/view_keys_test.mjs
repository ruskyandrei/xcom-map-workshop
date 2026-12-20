// The keys a document view leaves to the text field typed in, and the field committed before Ctrl+S (web/view_keys.js;
// KB-189): the model view's and the material view's key handlers ask it first. The browser check presses them
// (browser_material_view.py, check_typed_draft and check_model_typed).
// Run: node tools/viewer/tests/view_keys_test.mjs
import assert from 'node:assert/strict';
import { FIELD_KEYS, commitTyping, fieldKey, typingIn } from '../web/view_keys.js';

// A stand-in for an element: what `matches` answers for its selectors, and what was done to it.
function element(kinds, value = '') {
  const done = [];
  class KeyboardEvent { constructor(type, init) { Object.assign(this, { type }, init); } }
  return { value, done, ownerDocument: { defaultView: { KeyboardEvent } },
           matches: selector => selector.split(',').some(s => kinds.includes(s.trim())),
           blur: () => done.push('blur'), dispatchEvent: e => { done.push(`${e.type} ${e.key}`); return true; } };
}
const field = element(['input']), canvas = element(['canvas']);
const press = (target, key, more = {}) => ({ target, key, ctrlKey: true, ...more });

// ---- in a text field: undo, redo and the clipboard are the field's; Ctrl+S, Ctrl+O and the rest stay the view's
for (const key of ['z', 'y', 'x', 'c', 'v', 'a']) assert.equal(fieldKey(press(field, key), key), true, key);
for (const key of ['s', 'o', 'b', 'd', 'g']) assert.equal(fieldKey(press(field, key), key), false, key);
assert.equal(fieldKey(press(field, 'c', { ctrlKey: false, metaKey: true }), 'c'), true);       // (Cmd, as Ctrl)
assert.equal(fieldKey(press(field, 'c', { ctrlKey: false }), 'c'), false);                     // (a plain c is typed)
assert.equal(fieldKey(press(canvas, 'c'), 'c'), false);                                        // (not in a field: the view's)
assert.equal(fieldKey(press(element(['textarea']), 'v'), 'v'), true);
assert.equal(typingIn({ target: element(['select']) }), true);
assert.equal(typingIn({ target: canvas }), false);
assert.equal(typingIn({ target: null }), false);
assert.deepEqual([...FIELD_KEYS].sort(), ['a', 'c', 'v', 'x', 'y', 'z']);

// ---- Ctrl+S: the field typed in committed first (left, which gives its change); a tag being typed added as Enter adds it
commitTyping(field);
assert.deepEqual(field.done, ['blur']);
const tag = element(['input', '.taginput'], 'Desert');
commitTyping(tag);
assert.deepEqual(tag.done, ['keydown Enter']);
const empty = element(['input', '.taginput'], '  ');
commitTyping(empty);
assert.deepEqual(empty.done, []);                    // (no tag typed: nothing added)
const choice = element(['select']);
commitTyping(choice);
assert.deepEqual(choice.done, []);                   // (a choice commits as it is made)
commitTyping(canvas);
commitTyping(null);
assert.deepEqual(canvas.done, []);
console.log('view_keys_test: ok');
