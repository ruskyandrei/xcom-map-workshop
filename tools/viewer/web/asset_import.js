// The Import window of the user's assets (the asset library plan, 10.1, 6.1 to 6.7, 4.2 and 5; design 1A of its mock
// designs), built as Import a map's is (map_import.js, `.importdialog`), for three jobs that each send a file to the
// server (its progress shown, Cancel stopping it), have it checked there and list what was found, a row a finding with
// its mark, before anything is written:
// - Import a model: a .glb checked by the one reader (asset_writes.py check); the name and tags to edit, and Import;
//   or why the file is refused (the reader's reason, where in the file, and its remedy) with How to export from Blender
//   and Choose another file;
// - Import a bundle: a .zip of models and a prefab (asset_bundles.py) checked whole and judged against the library
//   (asset_exchange.plan): each asset new, the same as one the library holds, or in conflict with one of its id, where
//   the row offers Keep both (the incoming one under a new id, every reference to it in the bundle's prefab remapped) or
//   Replace (with what that changes in what is open and in the library), Cancel taking nothing; Import writes all of it
//   together or none;
// - Reimport: a new .glb for a model open in the asset view or chosen on the Assets side (asset_reimport.preview_of):
//   what it would change (size, pivot, triangles, slots kept, renamed, added and gone, collision, weight), and Reimport,
//   which saves its next revision keeping what was set on the asset.
// Nothing reaches the library until the window's button; Cancel, Close or a refused file leave nothing in the library or
// in the server's uploads.
//
// createAssetImport takes its elements and what it tells as one argument object: onImported({id, name, revision}) after
// a model's import, onBundle(answer) after a bundle's, onReimported({id, revision}) after a reimport, and placements(id),
// how many placements in what is open use a model, its own and those of a model leaving it as its wreck (a replace's
// words: model_wiring.js usesHere). materialUses(id, models) counts the pieces using a material through a zone
// or a model the server names (material_cards.js named). Its own state is the job under way: its kind, file,
// upload (and its abort), its token, the check and, for a bundle, the choices.
import { checkBundle, checkUpload, dropUpload, importBundle, importUpload, reimportCheck, reimportModel, uploadModel } from './asset_api.js';
import { foundNote, foundRows, mb, refusalWords } from './asset_words.js';
import { bundleNote, bundleRefusal, bundleRows, judgedRows, reimportNote, replaceWords, seenOf } from './asset_exchange_words.js';
import { pairBody, pairRows } from './asset_pair_choice.js';     // (a wreck in the same file, stage B3)
import { packSize } from './asset_pack_rules.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
const MOST = 256 << 20;       // (asset_writes.UPLOAD_BYTES: the server refuses more before a byte is kept)
const BUNDLE_MOST = 1 << 30;  // (asset_writes.IMPORT_BYTES: a bundle's)
const MARKS = { ok: '✓', warn: '!', none: '–', bad: '✕' };
const TITLES = { model: 'Import model', bundle: 'Import a bundle', reimport: 'Reimport' };
/** How a model is exported from Blender for the editor (model_file.EXPORT's steps). */
export const EXPORT_STEPS = 'In Blender: select the objects that make the model, then File › Export › glTF 2.0. Choose the format glTF Binary (.glb), '
  + 'tick Limit to Selected Objects and Apply Modifiers, leave compression off, and export. A model in metres comes in at its size '
  + '(a tile is 1.5 m); pictures are packed into the file.';
/** Whether a file is a bundle of assets (by its name: the server reads its bytes). */
export const isBundle = file => /\.zip$/i.test(file?.name ?? '');

export function createAssetImport({ els, onImported, onBundle = () => {}, onReimported = () => {}, placements = () => 0,
                                    materialUses = () => 0 }) {
  let job = null, lastFocus = null, last = null;       // job: { kind, file, upload, token, check, cancelled, aid?, choices? };
  // last: the model {id, name, revision} the window's last job reimported, or null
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
  const rowOf = r => el('div', { className: `importrow ${r.mark === 'ok' ? '' : r.mark}`.trim(), role: 'listitem' },
    el('span', { className: 'mark', textContent: MARKS[r.mark] }), el('span', { className: 'what', textContent: r.what }),
    el('span', { className: 'words', textContent: r.words }));
  function rows(list, label = null) {
    const success = r => !label && r.what !== 'Size' && (r.mark === 'ok' || r.mark === 'none' && r.words === 'Nothing');
    const checks = list.filter(success);
    const open = els.found.querySelector('details')?.open;
    els.found.replaceChildren(...list.filter(r => !success(r)).map(rowOf));
    if (checks.length > 1) {
      const summary = el('summary', {}, el('strong', { className: 'headname', textContent: 'File details' }),
        el('span', { className: 'foldval', textContent: `${checks.length} checks` }));
      els.found.append(el('details', { className: 'fold', open: Boolean(open) }, summary, ...checks.map(rowOf)));
    } else els.found.append(...checks.map(rowOf));
    els.foundLabel.textContent = label ?? '';
    els.foundLabel.hidden = !label;
    els.found.hidden = false;
  }
  function reset(file, kind = 'model', title = null) {
    els.title.textContent = title ?? TITLES[kind];
    els.file.textContent = file?.name ?? '';
    els.size.textContent = file ? mb(file.size) : '';
    els.format.hidden = true;
    els.found.classList.remove('packimport');
    els.found.replaceChildren();
    els.note.removeAttribute('title');
    els.format.textContent = kind === 'bundle' ? 'Bundle' : 'glTF 2.0, binary';
    els.grid.hidden = els.foundLabel.hidden = els.found.hidden = els.refused.hidden = true;
    els.refused.replaceChildren();
    els.note.textContent = '';
    message('');
    els.ok.hidden = false; els.ok.disabled = true; els.ok.textContent = kind === 'reimport' ? 'Reimport' : 'Import';
    els.cancel.hidden = false; els.cancel.textContent = 'Cancel'; els.cancel.classList.remove('primary');
  }
  // A refusal: the reason and remedy in the warning box, and the buttons given; Close alone in the foot.
  function refusedBox(words, buttons, after = []) {
    els.refused.replaceChildren(el('div', {}, el('b', { textContent: words.reason })), el('div', { className: 'remedy', textContent: words.remedy }),
                                el('div', { className: 'row' }, ...buttons), ...after);
    els.refused.hidden = false;
    els.ok.hidden = true;
    els.cancel.textContent = 'Close'; els.cancel.classList.add('primary');
  }
  function againButton() {
    const again = el('button', { type: 'button', textContent: 'Choose another file…' });
    again.onclick = () => { els.picker.value = ''; els.picker.click(); };
    return again;
  }
  function refused(check) {
    const how = el('p', { className: 'exportsteps', textContent: EXPORT_STEPS, hidden: true });
    const help = el('button', { type: 'button', textContent: 'How to export from Blender' });
    help.onclick = () => { how.hidden = !how.hidden; };
    refusedBox(refusalWords(check.refused), [help, againButton()], [how]);
    rows(foundRows(check));
  }
  function found(check) {
    els.format.hidden = false;
    els.grid.hidden = false;
    els.name.value = check.name ?? '';
    tags = [...(check.tags ?? [])];
    paintTags();
    pairRows(check, 'import', list => rows(list), els.found);
    els.note.textContent = foundNote(check);
    els.ok.disabled = false;
    setTimeout(() => { els.name.focus(); els.name.select(); }, 0);
  }
  /** Send `mine.file`, telling its progress; then `check(token)`. Gives the check, or null when it was cancelled or
   *  failed (said). */
  async function sendAndCheck(mine, check, { bundle = false } = {}) {
    const file = mine.file;
    progress(`Sending ${file.name}: 0%`, 0);
    mine.upload = uploadModel(file, (sent, total) => { if (job === mine) progress(`Sending ${file.name}: ${Math.round(100 * sent / (total || 1))}%`, sent / (total || 1)); },
                              { bundle });
    try {
      const sent = await mine.upload.done;
      mine.token = sent.upload;
      if (mine.cancelled) { void dropUpload(mine.token); return null; }
      progress(`Checking: reading ${file.name}…`);
      const result = await check(mine.token);
      if (mine.cancelled || job !== mine) { void dropUpload(mine.token); return null; }
      mine.check = result;
      progress(null);
      if (!result.ok) mine.token = null;        // (a refused file is let go by the server's check)
      return result;
    } catch (e) {
      if (mine.cancelled || e.aborted) return null;
      progress(null);
      if (e.body?.code === 'limit-bytes' || e.body?.remedy) {
        const answer = { ok: false, fileName: file.name, bytes: file.size, refused: { ...e.body, message: e.message } };
        mine.check = answer;
        return answer;
      }
      message(`Not ${mine.kind === 'reimport' ? 'reimported' : 'imported'}: ${e.message}`, true);
      if (mine.token) void dropUpload(mine.token);
      mine.token = null;
      return null;
    }
  }
  function tooLarge(file, most) {
    return { ok: false, fileName: file.name, bytes: file.size, refused: { code: 'limit-bytes', message: `the file is ${mb(file.size)}, more than the ${mb(most, 0)} it may be`,
      limit: most, found: file.size, remedy: 'Make it lighter (Decimate in Blender, smaller pictures) or split it into several models.' } };
  }
  /** A file to import: a model (.glb) or a bundle (.zip), sent, checked, then what was found or why it is refused. */
  async function start(file) {
    if (isBundle(file)) return startBundle(file);
    last = null;
    await cancel(false);
    const mine = job = { kind: 'model', file, upload: null, token: null, check: null, cancelled: false };
    reset(file, 'model');
    shown(true);
    if (!/\.glb$/i.test(file.name ?? '')) {
      refused({ ok: false, fileName: file.name, bytes: file.size, refused: { code: 'container', message: `${file.name} is not a .glb file`,
        remedy: 'Export the model from Blender as glTF Binary (.glb): How to export from Blender says how. A bundle of models is a .zip the editor exported.' } });
      job = null;
      return;
    }
    if (file.size > MOST) { refused(tooLarge(file, MOST)); job = null; return; }
    const check = await sendAndCheck(mine, checkUpload);
    if (!check || job !== mine) return;
    if (check.ok) found(check); else refused(check);
  }

  // ---- a bundle: each asset's row, a conflict's choice, Import writing all or none
  function bundleRefused(check) {
    refusedBox(bundleRefusal(check.refused), [againButton()]);
    rows([{ mark: 'bad', what: 'Refused', words: check.refused?.where ?? 'the bundle' }, { mark: 'ok', what: 'File', words: `${check.fileName ?? 'bundle.zip'}, ${mb(check.bytes ?? 0)}` }],
         'Found in the bundle');
  }
  function bundleFound(mine) {
    const check = mine.check;
    const pack = Boolean(check.plan.selected);
    const replacing = Object.values(mine.choices).includes('replace');
    els.found.classList.toggle('packimport', pack);
    els.format.hidden = false;
    const list = bundleRows(check);
    const rows = list.map(r => {
      const row = rowOf(r);
      row.dataset.key = r.key;
      if (r.credits) row.querySelector('.words').title = r.credits;
      if (r.choices) {
        const choice = mine.choices[r.key];
        const seg = el('div', { className: 'seg bundlechoice' }, ...[['keep', 'Keep both', `Keep yours and take this one beside it${r.keepAs ? ` as ${r.keepAs}` : ''}`],
                                                                       ['replace', 'Replace yours', 'This one becomes the next revision of yours (the one before is kept)']]
          .filter(([v]) => r.choices.includes(v)).map(([v, label, title]) => {
            const b = el('button', { type: 'button', textContent: label, title, className: choice === v ? 'on' : '' });
            b.dataset.choice = v;
            b.setAttribute('aria-pressed', String(v === choice));
            b.onclick = () => {
              if (mine.saving) return;
              mine.choices[r.key] = v;
              bundleFound(mine);
              els.found.querySelector(`[data-key="${r.key}"] [data-choice="${v}"]`)?.focus({ preventScroll: true });
            };
            return b;
          }));
        row.querySelector('.words').append(seg);
        if (choice === 'keep' && r.keepNote) row.querySelector('.words').append(el('small', { textContent: r.keepNote }));
        if (choice === 'replace' && r.kind === 'look' && pack) {
          row.querySelector('.words').append(el('small', { className: 'replacenote', textContent: 'Existing walls keep their current appearance.' }));
        }
        if (choice === 'replace' && (r.kind === 'model' || r.kind === 'material')) {
          const id = r.key.split('/')[1];
          const here = r.kind === 'material' ? materialUses(id, r.uses?.models) : placements(id);
          row.querySelector('.words').append(el('small', { className: 'replacenote', textContent: replaceWords(r, here) }));
        }
      }
      return row;
    });
    if (pack) {
      els.title.textContent = 'Import asset pack';
      els.size.textContent = packSize(check.bytes);
      els.format.textContent = 'All files checked';
      els.ok.textContent = replacing ? 'Import and replace' : 'Import';
      const opened = els.found.querySelector('details')?.open;
      els.found.replaceChildren();
      for (const group of new Set(list.map(r => r.group))) {
        const items = rows.filter((_, i) => list[i].group === group);
        const heading = list.find(r => r.group === group).heading;
        if (group === 2 && items.length > 1) {
          const summary = el('summary', { textContent: heading }, el('span', { className: 'foldval', textContent: `${items.length} reused` }));
          els.found.append(el('details', { className: 'fold', open: Boolean(opened) }, summary, ...items));
        } else els.found.append(el('div', { className: 'mapgroup', textContent: heading },
          el('span', { className: 'n', textContent: String(items.length) })), ...items);
      }
    } else els.found.replaceChildren(...rows);
    els.foundLabel.textContent = pack ? `${list.length} in the pack` : 'In the bundle';
    els.foundLabel.hidden = els.found.hidden = false;
    const games = check.plan.gameAssets;
    if (pack) {
      els.note.textContent = bundleNote(check, mine.choices) + (games?.length ? ' · Requires game assets from your installation.' : '');
      if (games?.length) els.note.title = games.join('\n');
    } else els.note.textContent = `${bundleNote(check, mine.choices)}${check.editor ? ` Made by XCOM Map Workshop ${check.editor}.` : ''} Cancel takes nothing.`;
    els.ok.disabled = false;
  }
  async function startBundle(file) {
    last = null;
    await cancel(false);
    const mine = job = { kind: 'bundle', file, upload: null, token: null, check: null, cancelled: false, choices: {} };
    reset(file, 'bundle');
    shown(true);
    if (file.size > BUNDLE_MOST) { bundleRefused(tooLarge(file, BUNDLE_MOST)); job = null; return; }
    const check = await sendAndCheck(mine, checkBundle, { bundle: true });
    if (!check || job !== mine) return;
    if (!check.ok) { bundleRefused(check); return; }
    // (a conflict starts as Keep both: nothing of the library is replaced unless asked)
    for (const r of judgedRows(check.plan)) if (r.state === 'conflict') mine.choices[r.key] = 'keep';
    bundleFound(mine);
  }

  // ---- a reimport: what the new file changes, and Reimport
  async function startReimport({ id, name, revision }, file) {
    last = { id, name, revision };
    await cancel(false);
    const mine = job = { kind: 'reimport', aid: id, revision, file, upload: null, token: null, check: null, cancelled: false };
    reset(file, 'reimport', `Reimport ${name}`);
    shown(true);
    if (!/\.glb$/i.test(file.name ?? '')) {
      refused({ ok: false, fileName: file.name, bytes: file.size, refused: { code: 'container', message: `${file.name} is not a .glb file`,
        remedy: 'Export the model from Blender as glTF Binary (.glb): How to export from Blender says how.' } });
      els.title.textContent = `Reimport ${name}`;
      job = null;
      return;
    }
    if (file.size > MOST) { refused(tooLarge(file, MOST)); job = null; return; }
    const check = await sendAndCheck(mine, token => reimportCheck(id, token));
    if (!check || job !== mine) return;
    if (!check.ok) { refused(check); return; }
    els.format.hidden = false;
    pairRows(check, 'reimport', list => rows(list, `What changes in ${name}`), els.found);
    const here = placements(id);
    els.note.textContent = `${here} placement${here === 1 ? '' : 's'} in the open document. ${reimportNote(check)}`;
    els.ok.disabled = false;
  }

  /** Stop what is under way: an upload aborted, a file waiting let go; `close` the window too. */
  async function cancel(close = true) {
    if (job?.saving) return;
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
    if (mine.kind === 'bundle') return submitBundle(mine);
    if (mine.kind === 'reimport') return submitReimport(mine);
    const name = els.name.value.trim();
    if (!name) { message('Give the model a name.', true); els.name.focus(); return; }
    els.ok.disabled = true;
    progress(`Importing ${name}…`);
    try {
      const saved = await importUpload(mine.token, name, tags, pairBody(mine.check, 'import'));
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
  async function submitBundle(mine) {
    if (mine.saving) return;
    mine.saving = true;
    els.ok.disabled = true;
    els.stop.disabled = els.cancel.disabled = els.close.disabled = true;
    progress(`Importing ${mine.file.name}: every asset checked again, then written together…`);
    try {
      const answer = await importBundle(mine.token, mine.choices, seenOf(mine.check.plan));
      mine.token = null;
      job = null;
      progress(null);
      shown(false);
      onBundle(answer);
    } catch (e) {
      progress(null);
      if (e.status === 409 && e.body?.code === 'changed' && e.body.plan) {
        // The user must see the new library state before agreeing to replace anything.
        mine.check = { ...mine.check, plan: e.body.plan };
        mine.choices = {};
        for (const r of judgedRows(e.body.plan)) if (r.state === 'conflict') mine.choices[r.key] = 'keep';
        bundleFound(mine);
        message(`Nothing was imported: ${e.message} The rows say how it stands now.`, true);
        return;
      }
      els.ok.disabled = false;
      message(`Nothing was imported: ${e.message}`, true);
    } finally {
      mine.saving = false;
      els.stop.disabled = els.cancel.disabled = els.close.disabled = false;
    }
  }
  async function submitReimport(mine) {
    els.ok.disabled = true;
    progress(`Reimporting ${mine.file.name}…`);
    try {
      const saved = await reimportModel(mine.aid, mine.token, mine.revision, pairBody(mine.check, 'reimport'));
      mine.token = null;
      job = null;
      progress(null);
      shown(false);
      onReimported(saved);
    } catch (e) {
      progress(null);
      els.ok.disabled = false;
      if (e.status === 409 && e.body?.code === 'conflict') { message(`Not reimported: the model was saved elsewhere since (revision ${e.body.revision}). Close this and reimport it again.`, true); return; }
      message(`Not reimported: ${e.message}`, true);
    }
  }
  els.form.addEventListener('submit', e => { e.preventDefault(); void submit(); });
  els.cancel.onclick = () => void cancel();
  els.close.onclick = () => void cancel();
  els.stop.onclick = () => void cancel();
  // (Choose another file…: for the model being reimported, or a model or a bundle to import)
  els.picker.onchange = () => { const file = els.picker.files[0]; if (file) void (last ? startReimport(last, file) : start(file)); };
  els.root.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.preventDefault(); void cancel(); }
    e.stopPropagation();
  });
  return { start, reimport: startReimport, cancel, get open() { return !els.root.hidden; }, get busy() { return Boolean(job); },
           /** The test hooks' look: the job's kind and its check. */
           info: () => (job ? { kind: job.kind, check: job.check, choices: { ...(job.choices ?? {}) } } : null) };
}
