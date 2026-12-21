// Decisions and focus in the shared dialog controls.
import assert from 'node:assert/strict';
import { test } from 'node:test';

globalThis.location = { search: '' };
const { askLeave } = await import('../web/modal.js');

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
