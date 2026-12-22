// Directory rows shared by Open, Save and the project manager. Only the display is grouped.
// Projects keep their IDs. An empty string is the library root everywhere, including the server.
import { call } from './api.js';
import { plural, text } from './dom_words.js';
import { folderLabel, inFolder } from './project_folder_rules.js';

function button(parent, label, action, cls = '') {
  const b = text(parent, 'button', label, cls);
  b.type = 'button'; b.onclick = action;
  return b;
}

export function header(parent, section, { fold, picked, select, manage }) {
  const { folder, items } = section, label = folderLabel(folder);
  if (folder === undefined) return;
  const bar = text(parent, 'div', '', 'folderhead');
  bar.dataset.folder = folder;
  let scope = plural(items.length, 'project'), offerWhole = false;
  if (picked) {
    const keys = items.filter(p => !p.error).map(p => p.id);
    const count = keys.filter(id => picked.has(id)).length;
    offerWhole = section.whole?.length > keys.length;
    scope = count + ' of ' + keys.length + (offerWhole ? ' matches selected' : ' selected');
    const tick = text(bar, 'input', '');
    tick.type = 'checkbox'; tick.disabled = !keys.length;
    tick.checked = count > 0 && count === keys.length;
    tick.indeterminate = count > 0 && count < keys.length;
    tick.setAttribute('aria-label', 'Select matching projects in ' + label);
    tick.title = 'Select all ' + keys.length + ' matching projects in ' + label + ', even when collapsed';
    tick.onchange = () => select(keys, tick.checked);
  }
  const toggle = button(bar, '', () => fold(folder), 'foldertoggle');
  toggle.setAttribute('aria-expanded', String(section.rows === items));
  for (const id of ['chevron', 'folder']) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    const use = document.createElementNS(svg.namespaceURI, 'use');
    svg.setAttribute('class', 'i'); svg.setAttribute('aria-hidden', 'true');
    use.setAttribute('href', '#i-' + id); svg.append(use); toggle.append(svg);
  }
  text(toggle, 'span', label); text(toggle, 'small', scope);
  if (offerWhole) {
    const keys = section.whole, all = keys.every(id => picked.has(id));
    const whole = button(bar, (all ? 'Clear folder' : 'Whole folder') + ' (' + keys.length + ')',
      () => select(keys, !all, '.folderwhole'), 'folderbutton folderwhole');
    whole.title = (all ? 'Deselect' : 'Select') + ' every project in ' + label + ', including those outside the filter';
    whole.setAttribute('aria-label', whole.title);
  }
  if (folder && manage) {
    const edit = button(bar, '…', () => manage(folder), 'folderedit');
    edit.title = 'Rename or remove ' + folder;
    edit.setAttribute('aria-label', edit.title);
  }
}

export function focusFolder(list, folder, selector = 'button') {
  const toggle = [...list.querySelectorAll('.folderhead')].find(e => e.dataset.folder === folder)?.querySelector(selector);
  toggle?.focus({ preventScroll: true });
  toggle?.scrollIntoView({ block: 'nearest' });
}

const edit = body => call('POST', '/projects/folders', { ...body, apply: true });
const moves = (rows, to) => rows.map(({ id, path, revision }) => ({ id, path, revision, to }));

// One modal over either dialog. Never infer the files to remove from the visible (filtered) rows.
export function folderDialog({ action, folder, folders, projects = [], selected = [], done }) {
  const modal = text(document.body, 'div', '', 'modal');
  modal.setAttribute('aria-label', 'Project folders');
  const panel = text(modal, 'form', '', 'panel filedialog folderdialog');
  panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'true');
  const head = text(panel, 'div', '', 'dialoghead'), title = text(head, 'h2', '');
  const body = text(panel, 'div', '', 'folderchoices'), message = text(panel, 'div', '', 'filemessage');
  message.setAttribute('role', 'alert');
  let waiting = false;
  function close() { if (!waiting) { modal.hidden = true; modal.remove(); } }
  button(head, '×', close, 'icon').setAttribute('aria-label', 'Close');
  modal.onkeydown = e => {
    e.stopPropagation();
    if (e.key === 'Escape') { e.preventDefault(); close(); }
  };
  function page(heading) {
    title.textContent = heading; panel.setAttribute('aria-label', heading);
    body.replaceChildren(); message.hidden = true; panel.onsubmit = e => e.preventDefault();
  }
  async function run(operation) {
    if (waiting) return;
    waiting = true; body.inert = true;
    let result;
    try { result = await operation(); }
    catch (error) {
      message.hidden = false; message.textContent = error.message;
      body.inert = false; waiting = false; body.querySelector('input,button')?.focus();
      return;
    }
    waiting = false; close(); await done(result);
  }
  function confirm(label, operation) {
    const row = text(body, 'div', '', 'row');
    button(row, 'Cancel', close);
    const ok = button(row, label, null, 'primary'); ok.type = 'submit';
    panel.onsubmit = e => { e.preventDefault(); run(operation); };
  }
  const move = async to => ({ ...await edit({ action: 'move', moves: moves(selected, to) }), folder: to, action: 'move' });
  function nameForm(rename) {
    page(rename ? 'Rename folder' : 'New folder');
    const label = text(body, 'label', 'Folder name');
    const field = text(label, 'input', '');
    field.type = 'text'; field.required = true; field.maxLength = 120; field.autocomplete = 'off';
    if (rename) field.value = folder.split('/').at(-1);
    confirm(rename ? 'Rename' : selected.length ? 'Create and move' : 'Create', async () => {
      const command = rename ? 'rename' : 'create';
      const result = await edit({ action: command, name: field.value.trim(), folder });
      if (selected.length) {
        try { return await move(result.folder); }
        catch (error) { return { ...result, action: command, warning: 'Folder created. ' + error.message }; }
      }
      return { ...result, action: command };
    });
    field.focus(); field.select();
  }
  async function remove() {
    page('Remove “' + folder + '”?');
    const rows = projects.filter(p => !p.error && inFolder(p, folder));
    const request = { action: 'remove', folder, moves: moves(rows, '') };
    const note = text(body, 'div', 'Checking the folder and the destination…');
    const cancel = button(body, 'Cancel', close); cancel.focus();
    try { await call('POST', '/projects/folders', request); }
    catch (error) { note.textContent = error.message; return; }
    if (!modal.isConnected) return;
    cancel.remove();
    note.textContent = rows.length ? 'Move ' + plural(rows.length, 'project file') + ' to the Projects root and remove the empty folder?' : 'The folder is empty.';
    confirm(rows.length ? 'Move and remove' : 'Remove folder', async () =>
      ({ ...await edit(request), folder: '', action: 'remove' }));
    body.querySelector('button').focus();
  }
  if (action === 'move') {
    page('Move ' + plural(selected.length, 'project file') + ' to…');
    for (const dest of [...folders, '']) {
      const b = button(body, folderLabel(dest), () => run(() => move(dest)), 'folderdest');
      text(b, 'small', projects.filter(p => inFolder(p, dest)).length);
      b.disabled = selected.every(p => inFolder(p, dest));
    }
    button(body, 'New folder…', () => nameForm(false));
    body.querySelector('button:enabled').focus();
  } else if (action === 'manage') {
    page(folder);
    button(body, 'Rename folder…', () => nameForm(true)).focus();
    button(body, 'Remove folder…', remove, 'danger');
  } else nameForm(false);
}

export const undoMove = undo => edit({ action: 'move', moves: undo });
