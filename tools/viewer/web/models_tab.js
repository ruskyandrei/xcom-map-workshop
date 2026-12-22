// The Add panel's Models tab (the asset library plan, 10.2; design 3A of its mock designs): the user's models, each a
// row with its picture (drawn by the page, a frame at a time), its name, its size in tiles and storeys,
// how many times this map places it (×N) and a star (the asset library's favourites, kept by the server: the Open
// window's Assets side shows the same); at the panel's large size the same rows as cards. A click on a row puts the
// model on the pointer, a click in the view places it, Esc stops (clipboard.js's placing). Filtered by its find box
// (name, id or tag), a tag, Favourites and In this map; sorted by when it was saved, by name or by size. Its foot's
// All assets… opens the Assets side, where models are imported and managed; with no models it says so.
//
// createModelsTab takes its elements and what it needs of app.js as one argument object: the listing
// (model_wiring.js listing), choosing (onChoose: an entry, or null to stop), a model's picture made ready
// (prepare(id): what paint takes, or null) and painted (paint(ready, canvas): false when the view can't draw it this
// frame), the pictures' batch let go of what it loaded (release: precache_pictures.js createTableRelease), the
// placements of a model in this map (placements(id)) and All assets… (onAll); a star is asked of the server. Its own
// state is the listing, the chosen row and the pictures waiting; pictureOf gives the Assets side its cards' pictures.
import { modelWeight, starModel } from './asset_api.js';
import { weightWords } from './asset_words.js';
import { filterSummary, libraryDetails } from './library_controls.js';
import { plural } from './dom_words.js';
import { sizeWords } from './made_models.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };

// how a model gets into the library: the Open window's Assets side (All assets…, below)
export const EMPTY_WORDS = 'No models yet: All assets… imports a .glb model from Blender.';

/** The models shown for the filter's words, a tag, the favourites and this map's own (pure; models_tab_test.mjs). */
export function shownModels(models, { words = '', tag = '', favourites = null, inMap = null, sort = 'saved' } = {}) {
  const want = words.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const shown = models.filter(m => want.every(w => `${m.name ?? ''} ${m.id} ${(m.tags ?? []).join(' ')}`.toLowerCase().includes(w))
    && (!tag || (m.tags ?? []).includes(tag)) && (!favourites || favourites.has(m.id)) && (!inMap || inMap(m.id) > 0));
  const size = m => (m.facts ? (m.facts.size[0] * m.facts.size[1] * Math.max(m.facts.size[2], 1)) : 0);
  const byName = (a, b) => String(a.name ?? a.id).localeCompare(String(b.name ?? b.id));
  return shown.sort(sort === 'name' ? byName : sort === 'size' ? (a, b) => size(b) - size(a) || byName(a, b)
    : (a, b) => String(b.savedAt ?? '').localeCompare(String(a.savedAt ?? '')) || byName(a, b));
}
/** A row's second line: its size in tiles and storeys and its triangles, or why it can't be placed. */
export function modelLine(m) {
  if (m.state !== 'ok' || !m.facts) return m.state === 'newer' ? 'Saved by a newer editor: update to place it' : `Can't be read: ${m.error ?? 'its files'}`;
  return `${sizeWords(m.facts.box)} · ${m.facts.triangles.toLocaleString('en-GB')} triangles`;
}

export function createModelsTab({ els, listing, onChoose, prepare, paint, release, placements, onAll, flashHint = () => {},
                                  document = () => 'map' }) {
  let models = [], loaded = false, error = null, chosen = null, asking = null;
  const details = els.box.querySelector('.librarydetails');
  let current, weightTimer;
  function showDetails(m, opening = false) {
    current = m;
    clearTimeout(weightTimer);
    const weight = opening ? details.querySelector('.modelweight') : el('span', { className: 'lightnote modelweight' });
    if (!opening) libraryDetails(details, m?.name ?? m?.id, m?.facts ? `${m.facts.triangles.toLocaleString()} triangles` : 'Unavailable',
      m?.facts ? `${plural(m.facts.slots, 'material')} · ${m.facts.size.join(' × ')} units` : m && modelLine(m),
      m?.tags?.join(', '), m && `${m.id} · Revision ${m.revision ?? '?'}`, weight);
    // Do not ask the server about every row the pointer crosses.
    if (m?.state !== 'ok' || !details.open || els.box.hidden || !weight) return;
    weightTimer = setTimeout(async () => {
      if (!details.open || els.box.hidden) return;
      try {
        const words = weightWords(await modelWeight(m.id));
        if (words) weight.textContent = `${words.disk} on disk · ${words.memory}`;
      } catch { weight.textContent = 'Weight unavailable'; }
    }, 180);
  }
  details.addEventListener('toggle', () => { if (details.open) showDetails(current, true); });
  const favourites = new Set();
  const starred = () => { favourites.clear(); for (const m of models) if (m.favourite) favourites.add(m.id); };
  // ---- the pictures: one waiting row's a frame (drawThumbs, from the draw loop), what their batch loaded let go after
  const pictures = new Map(), waiting = [];      // model id + what it shows -> its picture (a canvas drawn once); the rows to draw
  let batch = null;
  // (what it shows: the listing's `drawn`, its digest and the content of each material its slots are bound to, so a
  // bound material saved since is drawn anew)
  function pictureOf(m) {
    const key = `${m.id}|${m.drawn ?? m.digest}`;
    if (!pictures.has(key)) {
      const canvas = el('canvas'); canvas.width = canvas.height = 256;
      pictures.set(key, canvas);
      if (m.state === 'ok') waiting.push({ id: m.id, canvas, ready: null, asked: false });
    }
    const canvas = el('canvas'); canvas.width = canvas.height = 256;
    const copy = () => canvas.getContext('2d').drawImage(pictures.get(key), 0, 0);
    if (pictures.get(key).dataset.drawn) copy(); else pictures.get(key).addEventListener('drawn', copy, { once: true });
    return canvas;
  }
  function drawThumbs() {
    const job = waiting[0];
    if (!job) {
      if (batch && !release.holding) { const before = batch; batch = null; void release.releaseWhenIdle(before); }
      return;
    }
    if (release.holding) return;
    batch ??= release.snapshot();
    if (!job.asked) {
      job.asked = true;
      prepare(job.id).then(ready => { job.ready = ready ?? false; }, () => { job.ready = false; });
      return;
    }
    if (job.ready === null) return;
    if (job.ready && !paint(job.ready, job.canvas)) return;      // (the view too small this frame: the next)
    waiting.shift();
    if (job.ready) { job.canvas.dataset.drawn = '1'; job.canvas.dispatchEvent(new Event('drawn')); }
  }

  function row(m) {
    const ok = m.state === 'ok' && m.facts;
    const item = el('div', { className: `libitem lib model${ok ? '' : ' off'}`, tabIndex: 0 });
    item.setAttribute('role', 'listitem'); item.dataset.id = m.id;
    item.onmouseenter = () => showDetails(m);
    item.addEventListener('focusin', item.onmouseenter);
    const count = placements(m.id);
    const star = el('button', { type: 'button', className: `star${favourites.has(m.id) ? ' on' : ''}`, textContent: favourites.has(m.id) ? '★' : '☆',
                                title: favourites.has(m.id) ? 'A favourite: click to take it off' : 'Star it as a favourite' });
    star.setAttribute('aria-label', `Favourite ${m.name ?? m.id}`);
    star.setAttribute('aria-pressed', favourites.has(m.id));
    star.onclick = async e => {
      e.stopPropagation();
      const on = !favourites.has(m.id);
      try { await starModel(m.id, on); m.favourite = on; starred(); render(); }
      catch (error) { flashHint(`Not starred: ${error.message}`); }
    };
    const tags = el('span', { className: 'tags' });
    if (count) tags.append(el('span', { className: 'tag later', textContent: `×${count}`, title: `Placed ${plural(count, 'time')} in this map` }));
    tags.append(star);
    const fit = ok ? sizeWords(m.facts.box).replace(', ', ' · ').replace(/ · 1 storeys$/, ' · 1 storey') : modelLine(m);
    item.append(pictureOf(m), el('span', {}, el('strong', { textContent: m.name ?? m.id }), el('small', { textContent: fit })), tags);
    item.title = [m.name, modelLine(m), (m.tags ?? []).join(', '), `${m.id} · revision ${m.revision}`].filter(Boolean).join('\n');
    if (ok) {
      const choose = () => onChoose(chosen === m.id ? null : { model: m, key: `model:${m.id}`, name: m.name ?? m.id });
      item.onclick = choose;
      item.onkeydown = e => { if (e.target === item && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); choose(); } };
    }
    item.classList.toggle('on', m.id === chosen);
    return item;
  }
  function tagOptions() {
    const now = els.tag.value, all = [...new Set(models.flatMap(m => m.tags ?? []))].sort((a, b) => a.localeCompare(b));
    els.tag.replaceChildren(el('option', { value: '', textContent: 'Any tag' }), ...all.map(t => el('option', { value: t, textContent: t })));
    els.tag.value = all.includes(now) ? now : '';
  }
  function render() {
    if (els.box.hidden) return;
    tagOptions();
    const shown = shownModels(models, { words: els.filter.value, tag: els.tag.value, sort: els.sort.value,
                                        favourites: els.favourites.checked ? favourites : null, inMap: els.inMap.checked ? placements : null });
    els.list.replaceChildren(...shown.map(row));
    filterSummary(els.box);
    showDetails(shown.find(m => m.id === chosen) ?? shown[0]);
    els.note.hidden = !error;
    els.note.textContent = error ? `Your models could not be listed: ${error}` : '';
    els.foot.textContent = !loaded ? 'Reading your models…' : !models.length ? EMPTY_WORDS
      : `${shown.length === models.length ? plural(models.length, 'model') : `${shown.length} of ${plural(models.length, 'model')}`}`;
  }
  async function refresh() {
    const token = asking = {};
    try { const answer = await listing(); if (asking !== token) return; models = answer.models ?? []; error = null; starred(); }
    catch (e) { if (asking !== token) return; error = e.message; }
    loaded = true;
    render();
  }
  for (const input of [els.tag, els.sort, els.favourites, els.inMap]) input.addEventListener('change', render);
  els.all.onclick = () => onAll();
  els.filter.addEventListener('input', render);
  els.filter.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (els.filter.value) { els.filter.value = ''; render(); } else els.filter.blur();
    e.preventDefault();
  });

  return {
    show(on) {
      els.box.hidden = !on;
      if (!on) { els.list.replaceChildren(); return; }
      // (the map's or the prefab's own placements: the builder's tick says so)
      els.inMap.parentElement.lastChild.textContent = ` In this ${document()}`;
      els.inMap.parentElement.title = `Only the models placed in this ${document()}`;
      render(); void refresh();
    },
    get open() { return !els.box.hidden; },
    setChosen(entry) {
      chosen = entry?.model ? entry.model.id : null;
      for (const item of els.list.children) item.classList.toggle('on', item.dataset.id === chosen);
    },
    // (a picture under way: Cache everything's release waits for it, precache_pictures.js createTableRelease busy)
    busy: () => waiting.some(job => job.asked),
    drawThumbs, refresh, render, pictureOf,
    list: () => models,
  };
}
