// The Import a model window (the asset library plan, 10.1 and 6.1 to 6.7; design 1A of its mock designs), built as
// Import a map's is (map_import.js, `.importdialog`): the file chosen or dropped is sent to the server (its progress
// shown, Cancel stopping it) and checked by the one reader (asset_writes.py check), then the window lists what was found,
// a row a finding with its mark, the name and tags to edit, and Import; or it says why the file is refused (the reader's
// reason, where in the file, and its remedy) with the mock's two buttons, How to export from Blender and Choose another
// file. Nothing reaches the library until Import; Cancel, Close or a refused file leave nothing in the library or in the
// server's uploads.
//
// createAssetImport takes its elements and onImported({id, name, revision}) as one argument object. Its own state is the
// file under way: its upload (and its abort), its token, the check.
import { checkUpload, dropUpload, importUpload, uploadModel } from './asset_api.js';
import { foundNote, foundRows, mb, refusalWords } from './asset_words.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
const MOST = 256 << 20;       // (asset_writes.UPLOAD_BYTES: the server refuses more before a byte is kept)
const MARKS = { ok: '✓', warn: '!', none: '–', bad: '✕' };
/** How a model is exported from Blender for the editor (model_file.EXPORT's steps). */
export const EXPORT_STEPS = 'In Blender: select the objects that make the model, then File › Export › glTF 2.0. Choose the format glTF Binary (.glb), '
  + 'tick Limit to Selected Objects and Apply Modifiers, leave compression off, and export. A model in metres comes in at its size '
  + '(a tile is 1.5 m); pictures are packed into the file.';

export function createAssetImport({ els, onImported }) {
  let job = null, lastFocus = null;       // job: { file, upload, token, check, cancelled }
  let tags = [];

  function shown(on) {
    if (on && els.root.hidden) lastFocus = document.activeElement;
    els.root.hidden = !on;
    if (!on && lastFocus?.isConnected) lastFocus.focus({ preventScroll: true });
  }
  function progress(words, share = null) {
    els.progress.hidden = !words;
    els.progressText.textContent = words ?? '';
    els.bar.className = `buildbar${share == null ? ' indeterminate' : ''}`;
    els.bar.firstElementChild.style.width = `${Math.round((share ?? 0.3) * 100)}%`;
  }
  function message(words, warn = false) {
    els.message.hidden = !words;
    els.message.textContent = words ?? '';
    els.message.classList.toggle('warn', warn);
  }
  function paintTags() {
    const chips = tags.map(t => {
      const x = el('button', { type: 'button', className: 'icon chipx', textContent: '×', title: `Take the tag ${t} off` });
      x.onclick = () => { tags = tags.filter(y => y !== t); paintTags(); };
      return el('span', { className: 'chip' }, t, x);
    });
    const add = el('button', { type: 'button', className: 'textbutton', textContent: 'Add a tag…' });
    add.onclick = () => {
      const input = el('input', { type: 'text', maxLength: 40, className: 'taginput', placeholder: 'A tag' });
      input.setAttribute('aria-label', 'A tag');
      input.onkeydown = e => {
        e.stopPropagation();
        if (e.key === 'Enter') { e.preventDefault(); const t = input.value.trim(); if (t && !tags.includes(t)) tags.push(t); paintTags(); }
        else if (e.key === 'Escape') { e.preventDefault(); paintTags(); }
      };
      add.replaceWith(input); input.focus();
    };
    els.tags.replaceChildren(...chips, add);
  }
  function rows(check) {
    els.found.replaceChildren(...foundRows(check).map(r => el('div', { className: `importrow ${r.mark === 'ok' ? '' : r.mark}`.trim(), role: 'listitem' },
      el('span', { className: 'mark', textContent: MARKS[r.mark] }), el('span', { className: 'what', textContent: r.what }),
      el('span', { className: 'words', textContent: r.words }))));
    els.foundLabel.hidden = els.found.hidden = false;
  }
  function reset(file) {
    els.file.textContent = file?.name ?? '';
    els.size.textContent = file ? mb(file.size) : '';
    els.format.hidden = true;
    els.grid.hidden = els.foundLabel.hidden = els.found.hidden = els.refused.hidden = true;
    els.refused.replaceChildren();
    els.note.textContent = '';
    message('');
    els.ok.hidden = false; els.ok.disabled = true; els.ok.textContent = 'Import';
    els.cancel.hidden = false; els.cancel.textContent = 'Cancel';
  }
  // The refusal: the reason and remedy in the warning box, the mock's two buttons; Close alone in the foot.
  function refused(check) {
    const words = refusalWords(check.refused);
    const how = el('p', { className: 'exportsteps', textContent: EXPORT_STEPS, hidden: true });
    const help = el('button', { type: 'button', textContent: 'How to export from Blender' });
    help.onclick = () => { how.hidden = !how.hidden; };
    const again = el('button', { type: 'button', textContent: 'Choose another file…' });
    again.onclick = () => { els.picker.value = ''; els.picker.click(); };
    els.refused.replaceChildren(el('div', {}, el('b', { textContent: words.reason })), el('div', { className: 'remedy', textContent: words.remedy }),
                                el('div', { className: 'row' }, help, again), how);
    els.refused.hidden = false;
    rows(check);
    els.ok.hidden = true;
    els.cancel.textContent = 'Close'; els.cancel.classList.add('primary');
  }
  function found(check) {
    els.format.hidden = false;
    els.grid.hidden = false;
    els.name.value = check.name ?? '';
    tags = [...(check.tags ?? [])];
    paintTags();
    rows(check);
    els.note.textContent = foundNote(check);
    els.ok.disabled = false;
    els.cancel.classList.remove('primary');
    setTimeout(() => { els.name.focus(); els.name.select(); }, 0);
  }
  /** A file to import: sent, checked, then what was found or why it is refused. */
  async function start(file) {
    await cancel(false);
    const mine = job = { file, upload: null, token: null, check: null, cancelled: false };
    reset(file);
    shown(true);
    if (!/\.glb$/i.test(file.name ?? '')) {
      refused({ ok: false, fileName: file.name, bytes: file.size, refused: { code: 'container', message: `${file.name} is not a .glb file`,
        remedy: 'Export the model from Blender as glTF Binary (.glb): How to export from Blender says how.' } });
      job = null;
      return;
    }
    if (file.size > MOST) {
      refused({ ok: false, fileName: file.name, bytes: file.size, refused: { code: 'limit-bytes', message: `the file is ${mb(file.size)}, more than the ${mb(MOST, 0)} a model may be`,
        limit: MOST, found: file.size, remedy: 'Make it lighter (Decimate in Blender, smaller pictures) or split it into several models.' } });
      job = null;
      return;
    }
    progress(`Sending ${file.name}: 0%`, 0);
    mine.upload = uploadModel(file, (sent, total) => { if (job === mine) progress(`Sending ${file.name}: ${Math.round(100 * sent / (total || 1))}%`, sent / (total || 1)); });
    try {
      const sent = await mine.upload.done;
      mine.token = sent.upload;
      if (mine.cancelled) { void dropUpload(mine.token); return; }
      progress(`Checking: reading ${file.name}…`);
      const check = await checkUpload(mine.token);
      if (mine.cancelled || job !== mine) { void dropUpload(mine.token); return; }
      mine.check = check;
      progress(null);
      if (check.ok) found(check); else { refused(check); mine.token = null; }
    } catch (e) {
      if (mine.cancelled || e.aborted) return;
      progress(null);
      if (e.body?.code === 'limit-bytes' || e.body?.remedy) refused({ ok: false, fileName: file.name, bytes: file.size, refused: { ...e.body, message: e.message } });
      else message(`Not imported: ${e.message}`, true);
      if (mine.token) void dropUpload(mine.token);
      mine.token = null;
    }
  }
  /** Stop what is under way: an upload aborted, a file waiting let go; `close` the window too. */
  async function cancel(close = true) {
    const mine = job;
    job = null;
    if (mine) {
      mine.cancelled = true;
      mine.upload?.abort();
      if (mine.token) await dropUpload(mine.token);
    }
    progress(null);
    if (close) shown(false);
  }
  async function submit() {
    const mine = job;
    if (!mine?.token || !mine.check?.ok) return;
    const name = els.name.value.trim();
    if (!name) { message('Give the model a name.', true); els.name.focus(); return; }
    els.ok.disabled = true;
    progress(`Importing ${name}…`);
    try {
      const saved = await importUpload(mine.token, name, tags);
      mine.token = null;
      job = null;
      progress(null);
      shown(false);
      onImported(saved);
    } catch (e) {
      progress(null);
      els.ok.disabled = false;
      message(`Not imported: ${e.message}`, true);
    }
  }
  els.form.addEventListener('submit', e => { e.preventDefault(); void submit(); });
  els.cancel.onclick = () => void cancel();
  els.close.onclick = () => void cancel();
  els.stop.onclick = () => void cancel();
  els.picker.onchange = () => { const file = els.picker.files[0]; if (file) void start(file); };
  els.root.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.preventDefault(); void cancel(); }
    e.stopPropagation();
  });
  return { start, cancel, get open() { return !els.root.hidden; }, get busy() { return Boolean(job); } };
}
