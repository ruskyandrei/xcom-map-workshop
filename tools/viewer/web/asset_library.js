// The Open window's Assets side (the asset library plan, 10.1; design 1A of its mock designs): the user's models as
// cards, beside the Maps and Prefabs sides, with the same switch in its head, find box and order. A card shows the
// model's picture (drawn by the page: models_tab.js pictureOf), its size and triangles, what it adds to a map (its weight:
// asset_weight.py's one placement, asked a card at a time) and how many times the open map or prefab places it; a star
// keeps it among the favourites (the server's, this computer's). The chips: All, Models, Materials (none yet: materials
// from pictures are a later stage, and the chip says so), Favourites, In this map, Deleted. The chosen card's file
// actions are under the cards: Rename (asked in the row), Duplicate, Reimport… (a new file for it, its preview in the
// Import window), Export (a bundle: asset_exchange.py), Delete (asked in the row, saying what in the open document it
// affects); a deleted one's Restore. Import… in the foot, or a .glb dropped anywhere on the window, opens
// the Import a model window (asset_import.js), a bundle (.zip) its Import a bundle. Open, a double-click or Enter opens the model in the asset view
// (asset_view.js). It lists only the user's own files, never the game's.
//
// createAssetLibraryWindow takes its elements and what it needs as one argument object: the import window (importer),
// a model's picture (pictureOf), the open document's placements of a model (placements(id)), the open project's id
// (projectId(): a card's weight takes a placement's light from its last build), opening a model (onOpen(id)), the hint
// line and the counts painted elsewhere (onCounts(n)). Its own state is the listing, the deleted ones and the choice.
import { bundleAddress, deleteModel, deletedModels, duplicateModel, exportSummary, listModels, modelWeight, renameModel, restoreModel, starModel } from './asset_api.js';
import { exportWords } from './asset_exchange_words.js';
import { CHIPS, cardLines, chipCounts, deletedWhen, emptyWords, shownAssets, weightWords } from './asset_words.js';
import { plural } from './dom_words.js';
import { nextStop, tabOrder } from './modal.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
const IMPORT = '+import';

/** An asset exported as a bundle (`kind` model, or prefab with `models` or not): what it holds asked first (what it
 *  leaves out said), then its file saved by the browser. Gives the export's words. */
export async function exportAsset(kind, id, models = true) {
  const summary = await exportSummary(kind, id, models);
  const link = Object.assign(document.createElement('a'), { href: bundleAddress(kind, id, models), download: summary.file });
  document.body.append(link); link.click(); link.remove();
  return exportWords(summary);
}

export function createAssetLibraryWindow({ els, importer, pictureOf, placements, projectId, onOpen, hint, onCounts = () => {} }) {
  let models = [], deleted = [], loaded = false, error = null, chosen = null, chip = 'all', order = 'saved', busy = null, lastFocus = null;
  const weights = new Map();      // id|revision -> its weight (asset_box), or a promise of it
  const cards = () => [...els.cards.querySelectorAll('.card')];
  // (a deleted one marked as the Deleted chip's cards are: its actions are Restore's)
  const rowOf = id => models.find(m => m.id === id) ?? ((d => d && { ...d, deleted: true })(deleted.find(d => d.entry === id))) ?? null;

  function note(message) {
    els.note.hidden = !message;
    els.note.textContent = message ?? '';
  }
  function weightLine(m, line) {
    const key = `${m.id}|${m.revision}`;
    const paint = w => {
      const words = weightWords(w);
      line.replaceChildren(...(words ? [el('b', { textContent: words.disk }), ` · ${words.memory}`] : []));
      line.title = w ? `What one placement adds to a built map: ${words.disk} on disk, ${words.memory}${w.light ? `, and about ${(w.light.memory / 1048576).toFixed(1)} MB more a placement for its light` : ''}` : '';
    };
    const kept = weights.get(key);
    if (kept && !(kept instanceof Promise)) { paint(kept); return; }
    line.textContent = '…';
    const asked = kept ?? modelWeight(m.id, projectId()).catch(() => null);
    weights.set(key, asked);
    asked.then(w => { weights.set(key, w); if (line.isConnected) paint(w); });
  }
  function card(m) {
    const item = el('div', { className: 'card assetcard', tabIndex: -1 });
    item.setAttribute('role', 'option');
    if (m === IMPORT) {
      item.dataset.id = IMPORT;
      item.classList.add('newcard');
      item.append(el('span', { className: 'newart', innerHTML: '<svg class="i"><use href="#i-add"/></svg>' }),
                  el('strong', { textContent: 'Import…' }), el('small', { textContent: 'A .glb model from Blender' }));
      item.title = 'Import a model: a .glb file (glTF binary) exported from Blender';
      item.onclick = () => { choose(IMPORT); pickFile(); };
      return item;
    }
    if (m.deleted) {
      item.dataset.id = m.entry;
      item.classList.add('deletedcard');
      item.append(el('span', { className: 'newart', innerHTML: '<svg class="i"><use href="#i-trash"/></svg>' }),
                  el('strong', { textContent: m.name ?? m.id }), el('small', { textContent: deletedWhen(m.when) }),
                  el('small', { textContent: `Revision ${m.revision ?? '?'} · ${m.id}` }));
      item.title = `${m.name ?? m.id}: ${deletedWhen(m.when).toLowerCase()}. Restore puts it back under its id.`;
    } else {
      item.dataset.id = m.id;
      const picture = m.state === 'ok' ? pictureOf(m) : el('span', { className: 'newart', innerHTML: '<svg class="i"><use href="#i-asset"/></svg>' });
      picture.classList.add('thumb');
      const star = el('button', { type: 'button', className: `lookstar${m.favourite ? ' on' : ''}`, textContent: '★',
                                  title: m.favourite ? 'A favourite: click to take it off' : 'Star it as a favourite' });
      star.setAttribute('aria-label', 'Favourite');
      star.onclick = e => { e.stopPropagation(); void favourite(m); };
      const [kind, size] = cardLines(m);
      const tags = el('span', { className: 'tags' });
      const here = placements(m.id);
      if (here) tags.append(el('span', { className: 'tag', textContent: `×${here} here`, title: `Placed ${plural(here, 'time')} in what is open` }));
      if (m.state === 'newer') tags.append(el('span', { className: 'tag later', textContent: 'newer editor', title: 'Saved by a newer editor: listed, never written over' }));
      const weight = el('small', { className: 'weightline' });
      item.append(picture, el('div', { className: 'cardline' }, el('strong', { textContent: m.name ?? m.id }), star),
                  el('small', { textContent: kind }), el('small', { textContent: size }), weight, tags);
      if (m.state === 'ok') weightLine(m, weight);
      item.title = [m.name, kind, size, (m.tags ?? []).join(', '), `${m.id} · revision ${m.revision}`].filter(Boolean).join('\n');
    }
    item.onclick = () => choose(item.dataset.id, true);
    item.ondblclick = () => { choose(item.dataset.id, true); submit(); };
    return item;
  }
  function chips() {
    const counts = chipCounts(models, deleted, placements);
    els.chips.replaceChildren(...CHIPS.map(([key, word]) => {
      const b = el('button', { type: 'button', className: `mapchip${key === 'deleted' ? ' dimchip' : ''}` }, `${word} `, el('span', { className: 'n', textContent: String(counts[key]) }));
      b.setAttribute('aria-pressed', String(key === chip));
      b.onclick = () => { chip = key; busy = null; render(); };
      return b;
    }));
  }
  function render() {
    if (els.root.hidden) return;
    chips();
    const list = shownAssets(models, deleted, { words: els.filter.value, chip, here: placements, order });
    const shown = chip === 'deleted' || chip === 'materials' ? list : [IMPORT, ...list];
    els.cards.replaceChildren(...shown.map(card));
    if (!list.length) els.cards.append(el('p', { className: 'cardsempty', textContent: !loaded ? 'Reading your assets…' : emptyWords(chip, models.length > 0) }));
    const ids = new Set(shown.map(a => (a === IMPORT ? IMPORT : a.deleted ? a.entry : a.id)));
    if (!ids.has(chosen)) chosen = list[0] ? (list[0].deleted ? list[0].entry : list[0].id) : (chip === 'deleted' ? null : IMPORT);
    els.count.textContent = !loaded ? '' : `${plural(models.length, 'asset')}${deleted.length ? ` · ${deleted.length} deleted` : ''}`;
    note(error ? `Your assets could not be listed: ${error}` : '');
    paintChosen(false);
  }
  function paintChosen(focus) {
    for (const c of cards()) { const on = c.dataset.id === chosen; c.classList.toggle('on', on); c.setAttribute('aria-selected', on); }
    const at = cards().find(c => c.dataset.id === chosen);
    at?.scrollIntoView({ block: 'nearest' });
    if (focus) at?.focus();
    acts();
    const m = rowOf(chosen);
    els.ok.textContent = chosen === IMPORT ? 'Import…' : m?.deleted ? 'Restore' : 'Open';
    els.ok.disabled = !chosen || Boolean(busy) || (m && !m.deleted && m.state !== 'ok' && m.state !== 'newer');
  }
  function choose(id, focus = false) {
    if (busy && busy.id !== id) busy = null;
    chosen = id;
    paintChosen(focus);
  }
  const button = (label, title, run, warn = false) => {
    const b = el('button', { type: 'button', className: `textbutton${warn ? ' warn' : ''}`, textContent: label, title });
    b.onclick = run; return b;
  };
  // The chosen card's actions (the mock's row): Rename, Duplicate, Delete; a deleted one's Restore.
  function acts() {
    const m = chosen && chosen !== IMPORT ? rowOf(chosen) : null;
    els.acts.replaceChildren();
    els.acts.hidden = !m;
    if (!m) return;
    if (m.deleted) {
      els.acts.append(el('strong', { textContent: m.name ?? m.id }), el('span', { textContent: deletedWhen(m.when) }),
                      button('Restore', 'Put it back in your library under its id', () => restore(m)));
      return;
    }
    if (busy?.mode === 'rename') {
      const input = el('input', { type: 'text', value: m.name ?? m.id, maxLength: 120, className: 'prefabrename', spellcheck: false });
      input.setAttribute('aria-label', 'The model\'s name');
      input.onkeydown = e => {
        e.stopPropagation();
        if (e.key === 'Enter') { e.preventDefault(); void rename(m, input.value.trim()); }
        else if (e.key === 'Escape') { e.preventDefault(); busy = null; paintChosen(true); }
      };
      els.acts.append(input, el('small', { textContent: 'Enter renames it · Esc leaves it' }));
      setTimeout(() => { input.focus(); input.select(); }, 0);
    } else if (busy?.mode === 'delete') {
      const here = placements(m.id);
      els.acts.append(el('strong', { textContent: `Delete ${m.name ?? m.id}?` }),
        el('small', { textContent: here ? `${plural(here, 'placement')} in what is open will be drawn as missing boxes and left out of a Build until it is restored. It waits under Deleted.`
                                         : 'It waits under Deleted until it is restored. Maps that place it draw a missing box there.' }),
        button('Delete it', 'Move the model to the deleted assets', () => remove(m), true),
        button('Keep it', 'Leave the model as it is', () => { busy = null; paintChosen(true); }));
    } else {
      const ok = m.state === 'ok';
      els.acts.append(el('strong', { textContent: m.name ?? m.id }),
        ...(ok ? [button('Rename', 'Give the model another name (its id stays)', () => { busy = { id: m.id, mode: 'rename' }; paintChosen(false); }),
                  button('Duplicate', 'A copy of the model, to change on its own', () => duplicate(m)),
                  button('Reimport…', 'Take it again from a new .glb file: what changes is shown first, and its size, pivot, collision and slots\' settings are kept',
                         () => reimportChosen(m)),
                  button('Export', 'Save it as a bundle to pass on: one .zip with its record, its file and the files it was made from', () => void exportModel(m))] : []),
        ...(m.state !== 'newer' ? [button('Delete', 'Move the model to the deleted assets', () => { busy = { id: m.id, mode: 'delete' }; paintChosen(false); })] : []));
    }
    els.ok.disabled = Boolean(busy);
  }
  const fail = (what, e) => hint(`${what}: ${e.message}`);
  async function favourite(m) {
    try { await starModel(m.id, !m.favourite); m.favourite = !m.favourite; render(); }
    catch (e) { fail('Not starred', e); }
  }
  async function rename(m, name) {
    busy = null;
    if (!name || name === m.name) { paintChosen(true); return; }
    try { await renameModel(m.id, m.revision, name); hint(`Renamed to ${name}`); }
    catch (e) { fail('Not renamed', e); }
    await refresh(m.id);
  }
  async function duplicate(m) {
    try { const made = await duplicateModel(m.id); hint(`Made ${made.name}`); await refresh(made.id); }
    catch (e) { fail('Not duplicated', e); }
  }
  // (Reimport…: a file chosen, then the Import window's preview of what it changes)
  function reimportChosen(m) {
    els.reimportFile.value = '';
    els.reimportFile.onchange = () => { const file = els.reimportFile.files[0]; if (file) importer.reimport({ id: m.id, name: m.name ?? m.id, revision: m.revision }, file); };
    els.reimportFile.click();
  }
  async function exportModel(m) {
    try { hint(`Exported ${await exportAsset('model', m.id)}`); } catch (e) { fail('Not exported', e); }
  }
  async function remove(m) {
    busy = null;
    try {
      await deleteModel(m.id, m.revision);
      const here = placements(m.id);
      hint(`Deleted ${m.name ?? m.id}: it waits under Deleted${here ? `; its ${plural(here, 'placement')} here are drawn as missing boxes` : ''}`);
    } catch (e) { fail('Not deleted', e); }
    await refresh();
  }
  async function restore(d) {
    try { const back = await restoreModel(d.entry); hint(`Restored ${back.name ?? back.id}`); chip = 'all'; await refresh(back.id); }
    catch (e) { fail('Not restored', e); }
  }
  /** The listing and the deleted ones read again; `pick`, a model to choose. */
  async function refresh(pick = null) {
    try {
      const [answer, gone] = await Promise.all([listModels(), deletedModels()]);
      models = answer.models ?? []; deleted = gone.deleted ?? []; error = null;
    } catch (e) { error = e.message; }
    loaded = true;
    // (the first model chosen once they are read, as the mock has it; the Import card only while there is none)
    if (pick) chosen = pick; else if (chosen === IMPORT) chosen = null;
    onCounts(models.length);
    render();
    // (an action's row drawn again takes its button away: the chosen card keeps the keys, Esc closing the window)
    if (!els.root.hidden && !els.root.contains(document.activeElement)) paintChosen(true);
  }
  function pickFile() { els.file.value = ''; els.file.click(); }
  function submit() {
    if (busy || !chosen) return;
    if (chosen === IMPORT) { pickFile(); return; }
    const m = rowOf(chosen);
    if (!m) return;
    if (m.deleted) { void restore(m); return; }
    close();
    onOpen(m.id);
  }
  function move(key) {
    const all = cards();
    if (!all.length) return;
    const across = Math.max(1, Math.round(els.cards.clientWidth / (all[0].getBoundingClientRect().width || 1)));
    const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -across, ArrowDown: across }[key];
    const at = all.findIndex(c => c.dataset.id === chosen);
    const next = all[Math.max(0, Math.min(all.length - 1, (at < 0 ? 0 : at) + step))];
    choose(next.dataset.id, Boolean(document.activeElement?.closest?.('.card')));
  }
  // ---- a file dropped on the window: the drop zone while it is dragged over, the Import window once dropped
  const files = e => [...(e.dataTransfer?.items ?? [])].some(i => i.kind === 'file');
  let depth = 0;
  els.form.addEventListener('dragenter', e => { if (!files(e)) return; e.preventDefault(); depth++; els.drop.hidden = false; });
  els.form.addEventListener('dragover', e => { if (!files(e)) return; e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; });
  els.form.addEventListener('dragleave', () => { depth = Math.max(0, depth - 1); if (!depth) els.drop.hidden = true; });
  els.form.addEventListener('drop', e => {
    if (!files(e)) return;
    e.preventDefault(); depth = 0; els.drop.hidden = true;
    const file = e.dataTransfer.files[0];
    if (file) importer.start(file);
  });

  els.form.addEventListener('submit', e => { e.preventDefault(); submit(); });
  els.filter.addEventListener('input', () => { busy = null; render(); });
  for (const b of els.order.querySelectorAll('button')) {
    b.onclick = () => { order = b.dataset.value; for (const x of els.order.querySelectorAll('button')) x.classList.toggle('on', x === b); render(); };
  }
  els.importButton.onclick = pickFile;
  els.file.onchange = () => { const file = els.file.files[0]; if (file) importer.start(file); };
  els.cancel.onclick = () => close();
  els.close.onclick = () => close();
  els.root.addEventListener('keydown', e => {
    const key = e.key, inText = e.target.matches?.('input[type=text]');
    if ((e.ctrlKey || e.metaKey) && ['s', 'o', 'f', 'b'].includes(key.toLowerCase())) { e.preventDefault(); if (key.toLowerCase() === 'f') els.filter.focus(); }
    else if (key === 'Escape') {
      e.preventDefault();
      if (e.target === els.filter && els.filter.value) { els.filter.value = ''; render(); } else close();
    } else if (['ArrowDown', 'ArrowUp'].includes(key) && !inText) { e.preventDefault(); move(key); }
    else if (['ArrowLeft', 'ArrowRight'].includes(key) && e.target.closest('.card')) { e.preventDefault(); move(key); }
    else if (key === 'Enter' && e.target.closest('.card')) { e.preventDefault(); submit(); }
    e.stopPropagation();
  });
  tabOrder(els.root, (e, stops) => nextStop(e, stops.filter(c => !c.classList.contains('card'))));

  function show(pick = null) {
    lastFocus = document.activeElement;
    els.root.hidden = false;
    busy = null; note('');
    if (pick) { chosen = pick; chip = 'all'; }
    render();
    void refresh(pick);
    els.filter.focus(); els.filter.select();
  }
  function close(restore = true) {
    if (els.root.hidden) return;
    els.root.hidden = true;
    busy = null;
    if (!restore) return;
    if (lastFocus?.isConnected && lastFocus !== document.body) lastFocus.focus({ preventScroll: true });
    else document.activeElement?.blur?.();
  }
  /** A model imported or saved elsewhere: its weight asked again, the listing read again (and that one chosen). */
  function changed(id = null) {
    for (const key of [...weights.keys()]) if (!id || key.startsWith(`${id}|`)) weights.delete(key);
    if (!els.root.hidden) void refresh(id);
  }
  return { show, close, render, refresh, changed, get open() { return !els.root.hidden; }, get count() { return loaded ? models.length : null; } };
}
