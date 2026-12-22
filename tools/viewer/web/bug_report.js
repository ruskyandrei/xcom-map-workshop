// Save a bug report (the editor log plan, section 5; design A): the ? menu's Save a bug report… opens a window with a
// box for what happened and the parts of the zip ticked (this session's log and the one before, the Game install and
// checks, the open project and its last build), each with its size; Save the zip sends the log's waiting events, then
// asks the server for the zip (bug_report.py) and shows where it went, with Show in folder and Copy the path. The build
// window's Save a bug report opens the same window with its build's project. The Settings menu's Record in detail
// switches the log's detail until the editor restarts (editor_log.js).
//
// createBugReport takes `$`, the made editor log, the open project's id (a getter), the hint line's notice and the
// menus' showPop when app.js makes it; it sets its elements' handlers then.
import { call } from './api.js';
import { flushLog } from './editor_log.js';
import { reportRows } from './log_rules.js';
import { text } from './dom_words.js';

export function createBugReport({ $, editorLog, projectId, flashHint, showPop }) {
  let project = null, saved = null, saving = false, opening = 0;

  /** The window opened, for the open project or `forProject` (the build window's). */
  async function openBugReport(forProject = projectId()) {
    project = forProject ?? null;
    saved = null;
    $('bugReportDone').hidden = true;
    $('bugReportError').hidden = true;
    $('bugReportShow').hidden = $('bugReportCopy').hidden = true;
    const ticket = ++opening;
    $('bugReportSave').textContent = 'Save ZIP';
    $('bugReportSave').disabled = true;
    $('bugReportParts').replaceChildren();
    $('bugReportModal').hidden = false;
    $('bugReportWords').focus();
    try {
      const answer = await call('GET', `/bug-report.json${project ? `?project=${encodeURIComponent(project)}` : ''}`);
      if (ticket === opening) paintParts(answer.parts ?? []);
    } catch (error) {
      if (ticket === opening) failed(`The parts could not be listed: ${error.message}`);
    } finally {
      if (ticket === opening) $('bugReportSave').disabled = false;
    }
  }
  function paintParts(parts) {
    const list = $('bugReportParts');
    list.replaceChildren();
    for (const row of reportRows(parts)) {
      if (row.disabled) continue;
      const label = text(list, 'label', '', 'check');
      label.title = row.title;
      const box = document.createElement('input');
      Object.assign(box, { type: 'checkbox', value: row.key, checked: row.checked, disabled: row.disabled });
      label.append(box, ' ');
      text(label, 'span', row.words);
      text(label, 'span', row.size, 'tickval');
    }
  }
  function failed(words) {
    $('bugReportError').textContent = words;
    $('bugReportError').hidden = false;
  }
  function close() { if (!saving) $('bugReportModal').hidden = true; }

  async function save(e) {
    e?.preventDefault();
    if (saving || $('bugReportSave').disabled) return;
    saving = true;
    $('bugReportSave').disabled = true;
    $('bugReportError').hidden = true;
    try {
      await flushLog();
      const parts = [...$('bugReportParts').querySelectorAll('input:checked')].map(i => i.value);
      const answer = await call('POST', '/bug-report', { words: $('bugReportWords').value, parts, project });
      saved = answer.zip;
      $('bugReportPath').textContent = saved;
      $('bugReportDone').hidden = false;
      $('bugReportShow').hidden = $('bugReportCopy').hidden = false;
      $('bugReportCopy').textContent = 'Copy the path';
      $('bugReportSave').textContent = 'Save again';
      const out = [...(answer.leftOut ?? []), ...(answer.trimmed ?? []).map(n => `${n} (its newest part)`)];
      if (out.length) failed(`Kept small enough to attach: left out ${out.join(', ')}.`);
    } catch (error) { failed(`Not saved: ${error.message}`); }
    finally { saving = false; $('bugReportSave').disabled = false; $('bugReportSave').focus(); }
  }

  $('bugReportOpen').onclick = () => { showPop(null); void openBugReport(); };
  $('bugReportForm').onsubmit = save;
  $('bugReportCancel').onclick = close;
  $('bugReportClose').onclick = close;
  // Esc closes it, wherever the focus is, and nothing under it (the build window, when opened from there)
  window.addEventListener('keydown', e => {
    if (e.key !== 'Escape' || $('bugReportModal').hidden) return;
    e.preventDefault(); e.stopImmediatePropagation(); close();
  }, true);
  $('bugReportShow').onclick = () => call('POST', '/bug-report/reveal', { path: saved })
    .catch(error => failed(`Not shown: ${error.message}`));
  $('bugReportCopy').onclick = () => navigator.clipboard?.writeText(saved)
    .then(() => { $('bugReportCopy').textContent = 'Copied'; }, () => failed('The path could not be copied: select it and copy it.'));
  // Record in detail (the Settings menu): shown as the log has it each time the menu opens
  $('settingsButton').addEventListener('click', () => { $('logDetail').checked = editorLog.detailed(); });
  $('logDetail').onchange = async e => {
    const want = e.target.checked;
    try {
      const on = await editorLog.setDetailed(want);
      flashHint(on ? 'Record in detail: the log keeps every request and the frame times every five seconds, until the editor restarts'
        : 'Record in detail is off');
    } catch (error) { e.target.checked = !want; flashHint(`Record in detail not switched: ${error.message}`); }
  };

  return { openBugReport };
}
