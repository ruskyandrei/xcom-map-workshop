// The Open window's Assets side (the asset library plan, 10.1; design 1A of its mock designs): the user's models as
// cards beside the Maps and Prefabs sides. Each shows a picture, footprint and number of placements.
// The selected asset has a details section with its triangle count and estimated weight. The
// server keeps stars across browsers. The materials made from the user's pictures are cards
// too (stage L4b): their sample drawn in the Game look (material_cards.js), their repeat, pictures and surface. The
// chips: All, Models, Materials, Favourites, In this map (a model placed, a material a made piece names), Deleted. The
// chosen card's file actions are under the cards: Rename (asked in the row), Duplicate, Reimport… (a model's: a new
// file for it, its preview in the Import window), Export (a bundle: asset_exchange.py), Delete (asked in the row,
// saying what in the open document it affects); a deleted one's Restore. Import… beside search, or files dropped
// anywhere on the window: pictures open the material view as a draft (material_view.js), a .glb the Import a model
// window (asset_import.js), a bundle (.zip) its Import a bundle. Open, a double-click or Enter opens the model in the
// asset view (asset_view.js), the material in the material view. It lists only the user's own files, never the game's.
// The user's saved looks are cards too (stage M6: the Looks chip): their sample wall drawn in the Game look
// (saved_look_wiring.js), what they are on and name; Open shows one read-only (look_window.js), the rest as a material's.
// Export pack… temporarily gives the cards independent ticks. An imported pack gets a filter for its resolved assets.
//
// createAssetLibraryWindow takes its elements and what it needs as one argument object: the import window (importer),
// a model's picture (pictureOf), the open document's placements of a model (placements(id)), the open project's id
// (projectId(): a card's weight takes a placement's light from its last build), opening a model (onOpen(id); opensWhy():
// why one can't be opened now, a map or a prefab being needed, or null), the hint
// line and the counts painted elsewhere (onCounts(n)), what follows a card's delete or restore of an asset (onChanged(kind,
// id): a model's placements drawn again, KB-187; a material's made pieces and bound models as a save draws them); for
// materials `materials`: { pictureOf(row), open(id),
// pictures(files), here(id) }; for saved looks `looks`: { pictureOf(row), open(id) }. Its own state is
// the listings, the deleted ones and the choice.
import { bundleAddress, deleteLook, deleteMaterial, deleteModel, deletedModels, duplicateLook, duplicateMaterial, duplicateModel, exportSummary,
         listLooks, listMaterials, listModels, modelWeight, renameLook, renameMaterial, renameModel, restoreModel, starLook, starMaterial,
         starModel } from './asset_api.js';
import { isPicture } from './material_view_rules.js';
import { exportWords } from './asset_exchange_words.js';
import { createAssetPack } from './asset_pack.js';
import { importedPack } from './asset_pack_rules.js';
import { CHIPS, assetRows, cardLines, chipCounts, deletedWhen, emptyWords, placeWords, shownAssets, weightWords } from './asset_words.js';
import { plural } from './dom_words.js';
import { fileActions, libraryDetails } from './library_controls.js';
import { lastBuild, roots } from './editor_state.js';
import { createCardDialog } from './modal.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };

/** An asset exported as a bundle (`kind` model, or prefab with `models` or not): what it holds asked first (what it
 *  leaves out said), then its file saved by the browser. Gives the export's words. */
export async function exportAsset(kind, id, models = true) {
  const summary = await exportSummary(kind, id, models);
  const link = Object.assign(document.createElement('a'), { href: bundleAddress(kind, id, models), download: summary.file });
  document.body.append(link); link.click(); link.remove();
  return exportWords(summary);
}

export function createAssetLibraryWindow({ els, importer, pictureOf, placements, projectId, onOpen, opensWhy = () => null, hint, onCounts = () => {},
                                           onChanged = () => {}, materials: mats = null, looks: lk = null }) {
  let models = [], materials = [], deleted = [], loaded = false, error = null, chosen = null, chip = 'all', order = 'saved', busy = null;
  // (the saved looks, stage M6, and the fields each wall keeps of its own, the listing's `left`: In this map's)
  let looks = [], left = null, imported = null;
  // (the calls of each kind's file actions: a model's, a material's, a saved look's)
  const API = { model: { star: starModel, rename: renameModel, duplicate: duplicateModel },
                material: { star: starMaterial, rename: renameMaterial, duplicate: duplicateMaterial },
                look: { star: starLook, rename: renameLook, duplicate: duplicateLook } };
  const listOf = kind => (kind === 'material' ? materials : kind === 'look' ? looks : models);
  let reading = null, weightProject = null, weightBuild = null;
  const weights = new Map();      // id|revision -> one request shared by every redraw in this project and build
  // (a card's key: a model's id, a material's 'material:<id>', a deleted one's entry)
  const keyOf = a => (a.deleted ? a.entry : a.kind === 'material' || a.kind === 'look' ? `${a.kind}:${a.id}` : a.id);
  // (a deleted one marked as the Deleted chip's cards are: its actions are Restore's)
  const rowOf = key => (key?.startsWith('material:') ? ((m => m && { ...m, kind: 'material' })(materials.find(m => m.id === key.slice(9)))) : null)
    ?? (key?.startsWith('look:') ? ((m => m && { ...m, kind: 'look' })(looks.find(m => m.id === key.slice(5)))) : null)
    ?? ((m => m && { ...m, kind: 'model' })(models.find(m => m.id === key)))
    ?? ((d => d && { ...d, deleted: true })(deleted.find(d => d.entry === key))) ?? null;
  const noun = m => (m.kind === 'material' || m.kind === 'look' ? m.kind : 'model');
  const sample = m => m.kind === 'material' ? mats.pictureOf(m) : m.kind === 'look' ? lk.pictureOf(m) : pictureOf(m);
  const pack = createAssetPack({ els, render, hint,
    begin: () => { busy = null; if (chip === 'deleted') chip = 'all'; },
    picture: entry => {
      const row = rowOf(keyOf(entry));
      return row?.state === 'ok' && row.revision === entry.revision ? sample(row) : null;
    } });

  function note(message) {
    els.note.hidden = !message;
    els.note.textContent = message ?? '';
  }
  // A placement's light comes from the last Build even when the model itself has not changed.
  function weightScope() {
    const project = projectId(), build = project && lastBuild?.project === project ? lastBuild.package?.buildId ?? null : null;
    if (project === weightProject && build === weightBuild) return false;
    weightProject = project;
    weightBuild = build;
    weights.clear();
    return true;
  }
  function buildChanged() {
    if (els.root.hidden || !weightScope()) return;
    const line = details.querySelector('.weightline');
    const row = rowOf(chosen);
    if (line && row?.kind === 'model' && row.state === 'ok') weightLine(row, line);
  }
  function weightLine(m, line) {
    const key = `${m.id}|${m.revision}`;
    const paint = w => {
      const words = weightWords(w);
      line.replaceChildren(...(words ? [el('b', { textContent: words.disk }), ` · ${words.memory}`] : []));
      line.title = w ? `What one placement adds to a built map: ${words.disk} on disk, ${words.memory}${w.light ? `, and about ${(w.light.memory / 1048576).toFixed(1)} MB more a placement for its light` : ''}` : '';
    };
    let kept = weights.get(key);
    if (!kept || kept.value === null) {
      kept = { request: modelWeight(m.id, weightProject).catch(() => null) };
      weights.set(key, kept);
    }
    if (kept.value) { paint(kept.value); return; }
    line.textContent = '…';
    line.title = '';
    kept.request.then(w => {
      if (weights.get(key) !== kept) return;
      kept.value = w;
      if (line.isConnected) paint(w);
    });
  }
  function card(m, usedHere) {
    const item = el('div', { className: 'card assetcard', tabIndex: -1 });
    item.setAttribute('role', 'option');
    if (m.deleted) {
      item.dataset.id = m.entry;
      item.classList.add('deletedcard');
      item.append(el('span', { className: 'newart', innerHTML: '<svg class="i"><use href="#i-trash"/></svg>' }),
                  el('strong', { textContent: m.name ?? m.id }), el('small', { textContent: deletedWhen(m.when) }),
                  el('small', { textContent: `Revision ${m.revision ?? '?'} · ${m.id}` }));
      item.title = `${m.name ?? m.id}: ${deletedWhen(m.when).toLowerCase()}. Restore puts it back under its id.`;
    } else {
      item.dataset.id = keyOf(m);
      const material = m.kind === 'material', look = m.kind === 'look';
      const picture = m.state === 'ok' ? sample(m)
        : el('span', { className: 'newart', innerHTML: `<svg class="i"><use href="#${material ? 'i-material' : look ? 'i-look' : 'i-asset'}"/></svg>` });
      picture.classList.add('thumb');
      const star = el('button', { type: 'button', className: `lookstar${m.favourite ? ' on' : ''}`, textContent: m.favourite ? '★' : '☆',
                                  title: m.favourite ? 'A favourite: click to take it off' : 'Star it as a favourite' });
      star.setAttribute('aria-label', `Favourite ${m.name ?? m.id}`);
      star.setAttribute('aria-pressed', Boolean(m.favourite));
      star.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') e.stopPropagation(); };
      star.ondblclick = e => e.stopPropagation();
      star.onclick = e => { e.stopPropagation(); void favourite(m); };
      if (pack.active) { star.disabled = true; star.hidden = !m.favourite; }
      const [kind, size] = cardLines(m);
      const tags = el('span', { className: 'tags' });
      const here = usedHere(m);
      if (here) tags.append(el('span', { className: 'tag', textContent: `×${here} here`, title: material ? `Named on ${plural(here, 'made piece')} in what is open`
        : look ? `${plural(here, 'made wall')} in what is open ${here === 1 ? 'shows' : 'show'} it as saved` : `Placed ${plural(here, 'time')} in what is open` }));
      if (m.state === 'newer') tags.append(el('span', { className: 'tag later', textContent: 'newer editor', title: 'Saved by a newer editor: listed, never written over' }));
      const caption = m.state === 'ok' && !material && !look ? kind.replace(/^Model · /, '').split(', ')[0] : kind;
      item.append(picture, el('div', { className: 'cardline' }, el('strong', { textContent: m.name ?? m.id }), star),
                  el('small', { textContent: caption }), tags);
      if (pack.active) pack.decorate(item, m);
      item.title = [m.name, kind, size, (m.tags ?? []).join(', '), `${m.id} · revision ${m.revision}`].filter(Boolean).join('\n');
    }
    item.dataset.kind = m.kind ?? 'model';
    item.onclick = () => {
      choose(item.dataset.id, true);
      if (pack.active) pack.toggle(m);
    };
    if (!pack.active) item.ondblclick = () => { choose(item.dataset.id, true); submit(); };
    return item;
  }
  const details = els.form.querySelector('#openAssetDetails');
  const filters = els.form.querySelector('#openAssetFilters');
  const more = els.form.querySelector('#openAssetMore');
  function chips(counts) {
    const options = CHIPS.filter(([key]) => !pack.active || key !== 'deleted');
    if (imported) options.push(['pack', 'Imported pack']);
    const buttons = options.map(([key, word]) => {
      const b = el('button', { type: 'button', className: `mapchip${key === 'deleted' ? ' dimchip' : ''}` }, `${word} `, el('span', { className: 'n', textContent: String(counts[key]) }));
      b.dataset.chip = key;
      b.setAttribute('aria-pressed', String(key === chip));
      b.onclick = () => {
        chip = key;
        busy = null;
        render();
        const matching = els.form.querySelector('[data-chip][aria-pressed=true]');
        matching?.focus({ preventScroll: true });
      };
      return b;
    });
    const extra = buttons.filter(b => ['favourites', 'here', 'deleted'].includes(b.dataset.chip));
    more.replaceChildren(...extra);
    els.chips.replaceChildren(...buttons.filter(b => !extra.includes(b)));
    const selected = extra.find(b => b.dataset.chip === chip);
    filters.querySelector('.foldval').textContent = [selected?.textContent, order === 'name' ? 'A to Z' : 'Last saved'].filter(Boolean).join(' · ');
  }
  function render() {
    if (els.root.hidden) return;
    weightScope();
    const assets = assetRows(models, materials, looks, left, roots.values());
    const packRows = imported ? assets.rows.filter(row => imported.has(keyOf(row))) : [];
    chips({ ...chipCounts(assets, deleted), pack: packRows.length });
    const inPack = chip === 'pack';
    const list = shownAssets(inPack ? { ...assets, rows: packRows } : assets, deleted, { words: els.filter.value, chip, order });
    const shown = list;
    els.cards.replaceChildren(...shown.map(m => card(m, assets.here)));
    const empty = pack.active || inPack ? 'No assets match these filters.' : emptyWords(chip, assets.rows.length > 0);
    if (!list.length) els.cards.append(el('p', { className: 'cardsempty', textContent: !loaded ? 'Reading your assets…' : empty }));
    const ids = new Set(shown.map(keyOf));
    if (!ids.has(chosen)) chosen = list[0] ? keyOf(list[0]) : null;
    els.count.textContent = !loaded ? '' : `${plural(models.length + materials.length + looks.length, 'asset')}${deleted.length ? ` · ${deleted.length} deleted` : ''}`;
    note(error ? `Your assets could not be listed: ${error}` : '');
    if (els.place) {
      els.place.hidden = !inPack;
      els.place.textContent = 'Showing the imported pack, including reused assets. Choose All for the full library.';
      els.filter.title = placeWords(chip);
    }
    if (pack.active) pack.shown(list);
    paintChosen(false, assets.here);
  }
  function paintChosen(focus, usedHere) {
    markCard(focus);
    if (pack.active) return;
    acts(usedHere);
    const m = rowOf(chosen);
    els.ok.textContent = m?.deleted ? 'Restore' : 'Open';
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
  function acts(usedHere) {
    const m = chosen && rowOf(chosen);
    details.hidden = true;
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
      input.setAttribute('aria-label', `The ${noun(m)}'s name`);
      input.onkeydown = e => {
        e.stopPropagation();
        if (e.key === 'Enter') { e.preventDefault(); void rename(m, input.value.trim()); }
        else if (e.key === 'Escape') { e.preventDefault(); busy = null; paintChosen(true); }
      };
      els.acts.append(input, el('small', { textContent: 'Enter renames it · Esc leaves it' }));
      setTimeout(() => { input.focus(); input.select(); }, 0);
    } else if (busy?.mode === 'delete') {
      const material = m.kind === 'material';
      const here = usedHere ? usedHere(m) : material ? mats.here(m.id) : m.kind === 'model' ? placements(m.id) : 0;
      els.acts.append(el('strong', { textContent: `Delete ${m.name ?? m.id}?` }),
        el('small', { textContent: m.kind === 'look'
          ? 'It waits under Deleted until it is restored. Walls given it keep it: each holds its own copy of what the look set.'
          : material
          ? (here ? `${plural(here, 'made piece')} in what is open name it: they keep their look's own material there, and a Build leaves it off, until it is restored. It waits under Deleted.`
                  : 'It waits under Deleted until it is restored. Pieces that name it keep their look\'s own material.')
          : here ? `${plural(here, 'placement')} in what is open will be drawn as missing boxes and left out of a Build until it is restored. It waits under Deleted.`
                 : 'It waits under Deleted until it is restored. Maps that place it draw a missing box there.' }),
        button('Delete it', `Move the ${noun(m)} to the deleted assets`, () => remove(m), true),
        button('Keep it', `Leave the ${noun(m)} as it is`, () => { busy = null; paintChosen(true); }));
    } else {
      const ok = m.state === 'ok', material = m.kind === 'material', look = m.kind === 'look';
      const [kind, size] = cardLines(m);
      const weight = el('small', { className: 'weightline' });
      if (ok && !material && !look) weightLine(m, weight);
      libraryDetails(details, m.name ?? m.id, ok ? size.split(' · ')[0] : kind,
        kind, size, weight, m.tags?.join(', '), `${m.id} · Revision ${m.revision}`);
      if (!ok) els.acts.append(el('span', { className: 'warn', textContent: size }));
      else els.acts.append(el('strong', { textContent: m.name ?? m.id, title: m.name ?? m.id }));
      const actions = [
        ...(ok ? [button('Rename', `Give the ${noun(m)} another name (its id stays)`, () => { busy = { id: keyOf(m), mode: 'rename' }; paintChosen(false); }),
                  button('Duplicate', `A copy of the ${noun(m)}, to change on its own`, () => duplicate(m)),
                  ...(material || look ? [] : [button('Reimport…', 'Take it again from a new .glb file: what changes is shown first, and its size, pivot, collision and slots\' settings are kept',
                                              () => reimportChosen(m))]),
                  button('Export', look ? 'Save it as a bundle to pass on: one .zip with its record and the materials of yours it names (the game\'s go by name)'
                    : material ? 'Save it as a bundle to pass on: one .zip with its record and its pictures'
                    : 'Save it as a bundle to pass on: one .zip with its record, its file and the files it was made from', () => void exportModel(m))] : []),
        ...(m.state !== 'newer' ? [button('Delete', `Move the ${noun(m)} to the deleted assets`, () => { busy = { id: keyOf(m), mode: 'delete' }; paintChosen(false); })] : [])];
      if (actions.length) els.acts.append(fileActions(m.name ?? m.id, ...actions));
    }
    els.ok.disabled = Boolean(busy);
  }
  const fail = (what, e) => hint(`${what}: ${e.message}`);
  async function favourite(m) {
    try {
      await API[m.kind ?? 'model'].star(m.id, !m.favourite);
      const row = listOf(m.kind).find(x => x.id === m.id);
      if (row) row.favourite = !m.favourite;
      render();
    } catch (e) { fail('Not starred', e); }
  }
  async function rename(m, name) {
    busy = null;
    if (!name || name === m.name) { paintChosen(true); return; }
    try { await API[m.kind ?? 'model'].rename(m.id, m.revision, name); hint(`Renamed to ${name}${m.kind === 'look' ? ': walls given it keep theirs' : ''}`); lk?.changed?.(m.id); }
    catch (e) { fail('Not renamed', e); }
    await refresh(keyOf(m));
  }
  async function duplicate(m) {
    try {
      const made = await API[m.kind ?? 'model'].duplicate(m.id);
      hint(`Made ${made.name}`);
      lk?.changed?.();
      await refresh(keyOf({ ...made, kind: m.kind }));
    } catch (e) { fail('Not duplicated', e); }
  }
  // (Reimport…: a file chosen, then the Import window's preview of what it changes)
  function reimportChosen(m) {
    els.reimportFile.value = '';
    els.reimportFile.onchange = () => { const file = els.reimportFile.files[0]; if (file) importer.reimport({ id: m.id, name: m.name ?? m.id, revision: m.revision }, file); };
    els.reimportFile.click();
  }
  async function exportModel(m) {
    try { hint(`Exported ${await exportAsset(m.kind ?? 'model', m.id)}`); } catch (e) { fail('Not exported', e); }
  }
  async function remove(m) {
    busy = null;
    try {
      if (m.kind === 'look') {
        await deleteLook(m.id, m.revision);
        lk?.changed?.(m.id);
        hint(`Deleted ${m.name ?? m.id}: it waits under Deleted; walls given it keep theirs`);
      } else if (m.kind === 'material') {
        const gone = await deleteMaterial(m.id, m.revision);
        hint(`Deleted ${m.name ?? m.id}: it waits under Deleted${gone.words ? `; ${gone.words}` : ''}`);
        // (the made pieces naming it in their look's own, the models bound to it in their file's own, now)
        onChanged('material', m.id);
      } else {
        await deleteModel(m.id, m.revision);
        const here = placements(m.id);
        hint(`Deleted ${m.name ?? m.id}: it waits under Deleted${here ? `; its ${plural(here, 'placement')} here are drawn as missing boxes` : ''}`);
        // (its placements drawn so now, as the document opened again draws them: KB-187)
        onChanged('model', m.id);
      }
    } catch (e) { fail('Not deleted', e); }
    await refresh();
  }
  async function restore(d) {
    try {
      const back = await restoreModel(d.entry, d.kind ?? 'model');
      hint(`Restored ${back.name ?? back.id}`); chip = 'all';
      if (d.kind === 'look') lk?.changed?.();
      onChanged(d.kind ?? 'model', back.id);
      await refresh(keyOf({ ...back, kind: d.kind ?? 'model' }));
    } catch (e) { fail('Not restored', e); }
  }
  /** The listing and the deleted ones read again; `pick`, a model to choose. */
  async function refresh(pick = null) {
    const token = reading = {};
    try {
      const [answer, gone, mine, saved] = await Promise.all([listModels(), deletedModels(), listMaterials().catch(() => ({ materials: [] })),
                                                             listLooks().catch(() => ({ looks: [], left: null }))]);
      if (reading !== token) return;
      models = answer.models ?? []; deleted = gone.deleted ?? []; materials = mine.materials ?? []; error = null;
      looks = saved.looks ?? []; left = saved.left ?? null;
    } catch (e) { if (reading !== token) return; error = e.message; }
    loaded = true;
    if (pick) {
      if (chip === 'pack' && !imported?.has(pick)) chip = 'all';
      chosen = pick;
    }
    onCounts(models.length + materials.length + looks.length);
    render();
    // (an action's row drawn again takes its button away: the chosen card keeps the keys, Esc closing the window)
    if (!els.root.hidden && !els.root.contains(document.activeElement)) paintChosen(true);
  }
  function pickFile() { els.file.value = ''; els.file.click(); }
  function submit() {
    if (busy || !chosen) return;
    if (pack.active) { pack.toggle(rowOf(chosen)); return; }
    const m = rowOf(chosen);
    if (!m) return;
    if (m.deleted) { void restore(m); return; }
    // (a model opens over a map or a prefab: with none open or opening, the window stays and says why, KB-193)
    const why = m.kind === 'model' || !m.kind ? opensWhy() : null;
    if (why) { note(why); return; }
    close();
    if (m.kind === 'material') void mats?.open(m.id); else if (m.kind === 'look') void lk?.open(m.id); else onOpen(m.id);
  }
  // files dropped or chosen: pictures made into a material (the window closed: the material view opens as a draft); a
  // model or a bundle imported
  function take(files) {
    if (pack.active) return;
    const list = [...files];
    if (list.some(isPicture) && mats) { close(); void mats.pictures(list); return; }
    if (list[0]) importer.start(list[0]);
  }
  // ---- a file dropped on the window: the drop zone while it is dragged over, the Import window once dropped
  const files = e => [...(e.dataTransfer?.items ?? [])].some(i => i.kind === 'file');
  let depth = 0;
  els.form.addEventListener('dragenter', e => { if (!files(e) || pack.active) return; e.preventDefault(); depth++; els.drop.hidden = false; });
  els.form.addEventListener('dragover', e => { if (!files(e)) return; e.preventDefault(); e.dataTransfer.dropEffect = pack.active ? 'none' : 'copy'; });
  els.form.addEventListener('dragleave', () => { depth = Math.max(0, depth - 1); if (!depth) els.drop.hidden = true; });
  els.form.addEventListener('drop', e => {
    if (!files(e)) return;
    e.preventDefault(); depth = 0; els.drop.hidden = true;
    take(e.dataTransfer.files);
  });

  els.form.addEventListener('submit', e => { e.preventDefault(); submit(); });
  els.filter.addEventListener('input', () => { busy = null; render(); });
  for (const b of els.order.querySelectorAll('button')) {
    b.onclick = () => { order = b.dataset.value; for (const x of els.order.querySelectorAll('button')) x.classList.toggle('on', x === b); render(); };
  }
  els.importButton.onclick = pickFile;
  els.file.onchange = () => take(els.file.files);
  const { cards, markCard, enter, close } = createCardDialog(els, {
    selected: () => chosen, choose, clearAction: () => {
      busy = null;
      pack.reset();
      imported = null;
      if (chip === 'pack') chip = 'all';
    }, render, submit,
  });

  function show(pick = null) {
    enter(); note('');
    if (pick) { chosen = pick; chip = 'all'; }
    render();
    void refresh(pick);
    els.filter.focus(); els.filter.select();
  }
  async function showPack(answer) {
    const { first, keys } = importedPack(answer, keyOf);
    if (!first) return;
    if (els.root.hidden) enter();
    busy = null;
    pack.reset();
    imported = keys;
    chip = 'pack';
    els.filter.value = '';
    weights.clear();
    const pick = keyOf(first);
    await refresh(pick);
    if (imported === keys && chip === 'pack' && chosen === pick) paintChosen(true);
  }
  /** A model imported or saved elsewhere: its weight asked again, the listing read again (and that one chosen). */
  function changed(id = null) {
    reading = null;
    for (const key of [...weights.keys()]) if (!id || key.startsWith(`${id}|`)) weights.delete(key);
    if (!els.root.hidden) void refresh(id);
  }
  return { show, showPack, close, render, refresh, changed, buildChanged, get open() { return !els.root.hidden; }, get count() { return loaded ? models.length + materials.length + looks.length : null; },
           /** For the tests: the chip, the cards shown ({key, kind, name}) and the one chosen. */
           state: () => ({ chip, chosen, cards: cards().map(c => ({ key: c.dataset.id, kind: c.dataset.kind ?? null, name: c.querySelector('strong')?.textContent ?? '' })) }),
           /** For the tests: a chip shown. */
           setChip: key => { chip = key; busy = null; render(); } };
}
