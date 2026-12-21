// Decisions and focus in the shared dialog controls.
import assert from 'node:assert/strict';
import { test } from 'node:test';

globalThis.location = { search: '' };
const { askLeave, createCardDialog, holdModals } = await import('../web/modal.js');

test('each leave question uses the current words and returns one decision with the dialog closed', async () => {
  let focus = 0, stopped = 0;
  const controls = { leaveDialog: { hidden: true }, leaveName: {}, leaveSave: {}, leaveDiscard: {},
    leaveCancel: { focus() { focus++; } } };
  const $ = id => controls[id];
  const key = key => controls.leaveDialog.onkeydown({ key, stopPropagation() { stopped++; } });
  for (const [button, decision] of [['leaveSave', 'save'], ['leaveDiscard', 'discard'], ['leaveCancel', 'cancel'], ['Escape', 'cancel']]) {
    const message = 'Question for ' + button;
    const choice = askLeave($, message);
    assert.equal(controls.leaveName.textContent, message);
    assert.equal(controls.leaveDialog.hidden, false);
    key('s');
    assert.equal(controls.leaveDialog.hidden, false);
    if (button === 'Escape') key(button); else controls[button].onclick();
    assert.equal(controls.leaveDialog.hidden, true);
    assert.equal(await choice, decision);
  }
  assert.equal(focus, 4);
  assert.equal(stopped, 5);
});

test('Open keeps card selection, search, renaming, focus and Tab in the dialog', () => {
  let selected = 'a', resets = 0, renders = 0, opens = 0;
  const control = (id, card = false) => ({
    dataset: { id }, isConnected: true, tabIndex: 0, value: '',
    classList: { contains: name => name === 'card' && card, toggle() {} },
    setAttribute(name, value) { this[name] = value; },
    focus() { document.activeElement = this; }, blur() { document.activeElement = null; },
    closest(selector) { return selector === '.card' && card ? this : null; },
    getClientRects: () => [true], getBoundingClientRect: () => ({ width: 100 }),
    scrollIntoView() { this.scrolled = true; },
  });
  const cards = ['a', 'b', 'c', 'd', 'e'].map(id => control(id, true));
  const opener = control('opener'), filter = control('search'), cancel = control('cancel');
  const root = { hidden: true, addEventListener(type, run) { this[type] = run; }, querySelectorAll: () => [filter, ...cards, cancel] };
  const els = { root, cards: { clientWidth: 300, querySelectorAll: () => cards }, filter, cancel, close: control('close') };
  globalThis.document = { activeElement: opener, body: {}, addEventListener() {}, querySelectorAll: () => root.hidden ? [] : [root] };
  globalThis.MutationObserver = class { observe() {} };
  const win = { document, addEventListener(type, run) { this[type] = run; } };
  holdModals(win);
  const dialog = createCardDialog(els, {
    selected: () => selected, choose(id, focus) { selected = id; dialog.markCard(focus); },
    clearAction() { resets++; }, render() { renders++; }, submit() { opens++; },
  });
  function press(key, options = {}) {
    let prevented = false, stopped = false;
    const event = { target: document.activeElement, key, ...options,
      preventDefault() { prevented = true; }, stopPropagation() { stopped = true; } };
    win.keydown(event);
    root.keydown(event);
    assert.ok(stopped);
    return prevented;
  }
  dialog.enter();
  filter.focus();
  assert.ok(press('ArrowDown'));
  assert.equal(selected, 'd');
  assert.equal(document.activeElement, filter);
  assert.equal(cards[3]['aria-selected'], true);
  assert.equal(cards[3].scrolled, true);
  assert.equal(press('ArrowRight'), false);
  assert.equal(press('ArrowUp', { target: { matches: () => true } }), false); // rename input
  assert.equal(selected, 'd');
  cards[3].focus();
  assert.ok(press('ArrowRight'));
  assert.equal(document.activeElement, cards[4]);
  assert.ok(press('ArrowDown'));
  assert.equal(selected, 'e');
  assert.ok(press('ArrowUp'));
  assert.equal(selected, 'b');
  assert.ok(press('ArrowLeft'));
  assert.equal(selected, 'a');
  assert.ok(press('Enter'));
  assert.equal(opens, 1);
  for (const key of ['s', 'o', 'b']) assert.ok(press(key, { ctrlKey: true }));
  assert.ok(press('F', { metaKey: true }));
  assert.equal(document.activeElement, filter);
  assert.ok(press('Tab'));
  assert.equal(document.activeElement, cancel);
  assert.ok(press('Tab', { shiftKey: true }));
  assert.equal(document.activeElement, filter);
  filter.value = 'cart';
  assert.ok(press('Escape'));
  assert.equal(filter.value, '');
  assert.equal(renders, 1);
  assert.equal(root.hidden, false);
  assert.ok(press('Escape'));
  assert.equal(root.hidden, true);
  assert.equal(document.activeElement, opener);
  assert.equal(resets, 2);
  dialog.enter();
  filter.focus();
  dialog.close(false); // switch directly to another side
  assert.equal(document.activeElement, filter);
  dialog.enter();
  filter.isConnected = false;
  cancel.focus();
  cancel.onclick();
  assert.equal(document.activeElement, null);
});
