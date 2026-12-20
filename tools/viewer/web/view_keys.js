// The keys a document view leaves to the text field being typed in, and the field committed before Ctrl+S saves
// (KB-189): the model view's (asset_view.js) and the material view's (material_view.js) key handlers take every key
// while their document is open, the map's standing aside, so both ask here first. Held by view_keys_test.mjs; the
// material-view browser check presses them in both views.

/** Ctrl (or Cmd) and these, in a text field, are the field's own: its undo and redo, and the clipboard's cut, copy,
 *  paste and select all. Any other Ctrl key stays the view's there (Ctrl+S its save, Ctrl+O and the map's refused). */
export const FIELD_KEYS = new Set(['z', 'y', 'x', 'c', 'v', 'a']);

/** Whether a key event is typed in a field: an input, a text area or a choice. */
export const typingIn = e => Boolean(e?.target?.matches?.('input, textarea, select'));

/** Whether Ctrl (or Cmd) and `key` (lower case) pressed in a field go to the field, not the view. */
export const fieldKey = (e, key) => typingIn(e) && Boolean(e.ctrlKey || e.metaKey) && FIELD_KEYS.has(key);

/** The field being typed in committed as leaving it commits it, so a save that follows takes what was typed: each
 *  field of the views commits on change, which leaving it gives; a tag being typed is added as Enter adds it. */
export function commitTyping(target) {
  if (!target?.matches?.('input, textarea')) return;
  if (target.matches('.taginput')) {
    if (!target.value.trim()) return;
    const Key = target.ownerDocument?.defaultView?.KeyboardEvent ?? globalThis.KeyboardEvent;
    target.dispatchEvent(new Key('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
    return;
  }
  target.blur();
}
