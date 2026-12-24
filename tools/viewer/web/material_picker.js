// The look picker's Materials side (the asset library plan, 10.3; mock 6A): the game's materials for the zone being
// edited, as cards in groups, drawn into the look picker's panel (look_picker.js makes it and switches to it; the
// rules are material_side.js's, the list the server's: POST /materials/offer.json, the fitness rule's verdict for the
// kind of piece). Each card is a sample of its material drawn by the page's own Game look (a wall panel, or a patch
// for a floor or ground), its colour texture's swatch shown until it is drawn; the samples are drawn lazily, the cards
// in view first, one at a time while a frame is drawn, and kept by the server as the looks' pictures are
// (/library/pictures/<key>.png), so a kept one shows at once. Favourites are kept in this browser, as the Looks side's.
// The user's own materials made from pictures (the answer's `mine` rows, stage L4b) are cards too: under Mine, and
// under All after the project's, their samples drawn the same way (their colour picture shown until then).
//
// createMaterialSide is given the panel's parts it shares with the Looks side (its grid, status line, find box,
// setting and Favourites only) and the browser's storage; open(spec) shows a zone's list: spec { on ('wall' | 'floor'
// | 'ground'), list() (a promise of the server's answer), prepare(row) (a promise of { paint(canvas) } or null: the
// sample made in the page), project (a Set of the paths the project names), current (the path the zone names), here
// (the open map's name), zoneWords, does (what a choice does, for the status line), onChoose(row), onPick() (the
// eyedropper) }.
import { sendPng } from './api.js';
import { CHIPS, cardWords, groupsOf, MINE_EMPTY, mineRows, pointerWords, samplePictureKey, settingsOf, shownRows,
         statusWords } from './material_side.js';

import { pickerStar } from './library_controls.js';

const FAVOURITES = 'workshop.materialFavourites';
const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };

// (`picture`: the pictures' size in pixels, the look picker's PICTURE; `loadKept()`: a promise of the Set of the
// pictures the server keeps, the look picker's; `markKept(key)`: one more kept)
export function createMaterialSide({ grid, find, setting, favOnly, picture: PICTURE, recall, remember, hint = () => {},
                                     held = () => false, loadKept, markKept = () => {} }) {
  let spec = null, answer = null, error = null, kept = null, chip = 'all', chipBefore = null, refusedShown = false;
  let visible = false;      // (the side shown in the picker now: it draws into the grid only then)
  const open = new Set(), cards = new Map(), queue = [], toPaint = [], failed = new Set(), seen = new Set();
  let working = false, drawnNow = 0, shownCards = [], hovered = null;
  let favourites;
  try { favourites = new Set(JSON.parse(recall(FAVOURITES) ?? '[]')); } catch { favourites = new Set(); }
  const isFavourite = path => favourites.has(path);

  // -- its own controls (look_picker.js puts them in the head): All, Game, Mine; Tiles only
  const chips = el('div', { className: 'seg matchips', title: "The game's materials, yours, or both" });
  chips.setAttribute('role', 'group'); chips.setAttribute('aria-label', 'Whose materials');
  for (const [key, words] of CHIPS) {
    const b = el('button', { type: 'button', textContent: words });
    b.dataset.chip = key;
    b.onclick = () => { chip = key; paintChips(); render(); };
    chips.append(b);
  }
  const paintChips = () => { for (const b of chips.children) { b.classList.toggle('on', b.dataset.chip === chip); b.setAttribute('aria-pressed', b.dataset.chip === chip); } };
  const tilesOnly = el('input', { type: 'checkbox' });
  const tiles = el('label', { className: 'check', title: 'Only pictures the game repeats across its surfaces, not parts of a larger picture' }, tilesOnly, ' Tiles only');
  tilesOnly.addEventListener('change', () => render());
  const showThem = el('button', { type: 'button', className: 'showthem' });
  showThem.onclick = () => { refusedShown = !refusedShown; render(); };
  const statusText = el('span');

  const observer = new IntersectionObserver(items => {
    for (const item of items) if (item.isIntersecting) want(item.target.card, true);
  }, { root: grid, rootMargin: '200px' });

  // -- the list
  const kindWords = () => Object.fromEntries((answer?.kinds ?? []).map(k => [k.key, k.words]));
  // the settings the offered materials name, in the shared drop-down (the one chosen kept where it is still there)
  function settingsNow() {
    const was = setting.value, all = answer ? settingsOf(answer.rows.filter(r => r.status === 'offered')) : [];
    setting.replaceChildren(el('option', { value: '', textContent: 'Every setting' }), ...all.map(s => el('option', { value: s, textContent: s })));
    setting.value = all.includes(was) ? was : '';
  }
  function rows() { return answer ? [...mineRows(answer), ...answer.rows] : []; }
  function perRow() {
    const width = parseFloat(getComputedStyle(grid).getPropertyValue('--lookw')) || 280;
    return Math.max(1, Math.floor((grid.clientWidth - 6 + 12) / (width + 12)));
  }
  function card(row) {
    const words = cardWords(row, { here: spec.here, zoneWords: spec.zoneWords });
    const picture = el('span', { className: 'lookpic' });
    // The brush uses the opaque picture. A cached, lit sample can show a different shader effect.
    // Only load the visible rows. Starting every group's swatches can stall the next paint request.
    const flat = spec.on === 'paint' && (row.swatch || row.sample);
    if (flat) picture.append(el('img', { alt: '', draggable: false, className: 'swatch' }));
    else if (row.swatch || row.sample) picture.append(el('img', { src: row.sample ?? `/materials/swatches/${row.swatch}.png`, alt: '', draggable: false, className: 'swatch' }));
    else picture.append(el('span', { className: 'lookwait', textContent: 'Drawing…' }));
    const star = pickerStar(row.name, isFavourite(row.path), active => {
      if (active) favourites.add(row.path); else favourites.delete(row.path);
      remember(FAVOURITES, JSON.stringify([...favourites]));
      if (favOnly.checked) render();
    });
    const tags = el('span', { className: 'looktags' }, ...words.tags.map(([text, why]) => el('span', { className: 'tag', textContent: text, title: why })));
    const b = el('button', { type: 'button', className: 'lookcard matcard', role: 'option' }, picture,
      el('span', { className: 'lookline' }, el('strong', { textContent: row.name }), star),
      el('small', { textContent: words.line }), ...(words.reason ? [el('small', { className: 'why', textContent: words.reason })] : []), tags);
    b.disabled = words.disabled;
    b.title = spec.onSelect && !words.disabled ? words.title.replace(/[^\n]+$/, 'Select to preview') : words.title;
    b.dataset.path = row.path;
    b.addEventListener('click', () => choose(row));
    b.addEventListener('mouseenter', () => { hovered = row; progress(); });
    b.addEventListener('mouseleave', () => { if (hovered === row) { hovered = null; progress(); } });
    // (one of the user's: its picture kept by its revision, a saved change drawing it anew)
    const c = { row, button: b, picture, state: flat ? 'swatch' : 'none', pk: samplePictureKey(spec.on, row.mine ? `${row.path}@${row.revision}` : row.path, [PICTURE.width, PICTURE.height]) };
    b.card = c;
    return c;
  }
  function render() {
    if (!spec || !visible) return;
    for (const c of shownCards) observer.unobserve(c.button);
    shownCards = [];
    grid.replaceChildren();
    if (error) { grid.append(el('div', { className: 'lookempty', textContent: error })); progress(); return; }
    if (!answer) { grid.append(el('div', { className: 'lookempty', textContent: 'Reading the game\'s materials…' })); progress(); return; }
    if (chip === 'mine' && !mineRows(answer).length) { grid.append(el('div', { className: 'lookempty', textContent: MINE_EMPTY })); progress(); return; }
    const words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
    const list = shownRows(rows(), words, { chip, setting: setting.value, tiles: tilesOnly.checked, favourites: favOnly.checked, refused: refusedShown },
                           isFavourite, kindWords());
    const groups = groupsOf(list, { kinds: answer.kinds, project: spec.project, open, perRow: perRow(), noun: spec.noun });
    for (const g of groups) {
      const head = el('div', { className: `matgroup${g.key === 'refused' ? ' refused' : ''}` }, el('span', { className: 'matgroupname', textContent: g.words }),
                      el('span', { className: 'matgroupcount', textContent: g.count.toLocaleString() }));
      if (g.title) head.title = g.title;
      if (g.more) {
        const all = el('button', { type: 'button', className: 'matall', textContent: `All ${g.count.toLocaleString()} ›`, title: `Show every material of ${g.words.toLowerCase()}` });
        all.onclick = () => { open.add(g.key); render(); };
        head.append(all);
      } else if (open.has(g.key)) {
        const fewer = el('button', { type: 'button', className: 'matall', textContent: 'One row', title: 'Show one row of them again' });
        fewer.onclick = () => { open.delete(g.key); render(); };
        head.append(fewer);
      }
      grid.append(head);
      for (const row of g.rows) {
        const c = cards.get(row.path) ?? card(row);
        cards.set(row.path, c);
        c.button.classList.toggle('current', row.path === spec.current);
        c.button.classList.toggle('refusedcard', row.status !== 'offered');
        grid.append(c.button);
        shownCards.push(c);
        if (c.state === 'none' && kept?.has(c.pk)) showPicture(c, `/library/pictures/${c.pk}.png`);
        observer.observe(c.button);
      }
    }
    if (!groups.length) grid.append(el('div', { className: 'lookempty', textContent: favOnly.checked ? 'No favourite matches: star a card to keep it here.' : 'No material matches: clear the find box or a filter.' }));
    spec.mark?.();
    progress();
  }
  function progress() {
    if (!spec) return;
    if (hovered && !spec.direct) { statusText.textContent = pointerWords(hovered, spec.here); showThem.hidden = true; return; }
    if (!answer) { statusText.textContent = spec.direct ? '' : error ?? 'Reading the game\'s materials…'; showThem.hidden = true; return; }
    const { offered, refused } = answer;
    if (spec.direct) {
      statusText.textContent = `${countShown().toLocaleString()} of ${offered.toLocaleString()} available`;
      showThem.hidden = !refused;
      showThem.textContent = refusedShown ? 'Hide unavailable' : `Show ${refused.toLocaleString()} unavailable`;
      showThem.title = 'Unavailable materials are listed last with the reason for each.';
      return;
    }
    const drawable = shownCards.filter(c => c.row.status === 'offered');
    const done = drawable.filter(c => c.state === 'shown' || c.state === 'swatch' || kept?.has(c.pk) || failed.has(c.pk)).length;
    statusText.textContent = statusWords({ offered, refused, on: spec.on, shown: countShown(), refusedShown,
                                           drawn: { done, of: drawable.length }, does: spec.scope ? null : spec.does, words: Boolean(find.value.trim()) });
    showThem.hidden = !refused;
    showThem.textContent = refusedShown ? 'Hide them' : 'Show them';
    showThem.title = refusedShown ? 'Hide the materials that can\'t go here' : 'List the materials that can\'t go on this kind of piece, last, each with why';
  }
  function countShown() {
    const words = find.value.toLowerCase().split(/\s+/).filter(Boolean);
    return shownRows(rows(), words, { chip, setting: setting.value, tiles: tilesOnly.checked, favourites: favOnly.checked, refused: false }, isFavourite, kindWords()).length;
  }

  // -- the pictures
  function showPicture(c, source) {
    const img = source instanceof HTMLCanvasElement ? source : el('img', { src: source, alt: '', draggable: false });
    c.picture.replaceChildren(img);
    c.state = 'shown';
  }
  function want(c, now) {
    if (spec?.on === 'paint' && c.state === 'swatch' && c.button.isConnected) {
      c.picture.firstChild.src = c.row.sample ?? `/materials/swatches/${c.row.swatch}.png`;
      c.state = 'shown';
      return;
    }
    if (!spec || c.state !== 'none' || failed.has(c.pk) || kept?.has(c.pk) || seen.has(c.pk) || c.row.status !== 'offered') return;
    seen.add(c.pk);
    if (now) queue.unshift(c); else queue.push(c);
    work();
  }
  async function work() {
    if (working || !spec || held()) return;
    const c = queue.shift();
    if (!c) return;
    if (c.state !== 'none' || kept?.has(c.pk) || !shownCards.includes(c)) { seen.delete(c.pk); work(); return; }
    const request = spec;
    working = true;
    c.picture.classList.add('busy');
    try {
      const job = await spec.prepare(c.row);
      if (request !== spec) { job?.dispose?.(); return; }
      if (!job) throw Error('no sample');
      toPaint.push({ c, job });
    } catch {
      if (request !== spec) return;
      failed.add(c.pk); c.picture.classList.remove('busy');
      working = false; progress(); work();
    }
  }
  /** Called each frame before the view is drawn: a prepared sample is drawn, shown and kept. */
  function drawFrame() {
    const next = toPaint.shift();
    if (!next) return;
    const { c, job } = next;
    working = false;
    const canvas = el('canvas', { width: PICTURE.width, height: PICTURE.height });
    let ok = false;
    try { ok = job.paint(canvas); } catch { ok = false; }
    job.dispose?.();
    c.picture.classList.remove('busy');
    if (ok) {
      showPicture(c, canvas);
      drawnNow++;
      canvas.toBlob(blob => blob && sendPng('PUT', `/library/pictures/${c.pk}.png`, blob)
        .then(r => { if (r.ok) { kept?.add(c.pk); markKept(c.pk); progress(); } }).catch(() => {}), 'image/png');
    } else seen.delete(c.pk);       // (the view too small to draw in this frame: tried again)
    progress();
    work();
  }

  // -- choosing
  function choose(row) {
    if (!spec || row.status !== 'offered') return;
    if (spec.onSelect) { spec.onSelect(row); return; }
    const s = spec;
    s.close();
    s.onChoose(row);
  }

  return {
    /** The controls the head shows while this side is on. */
    controls: [chips, tiles],
    /** The status line's parts while this side is on. */
    statusParts: [statusText, showThem],
    /** Show a zone's list (the module's notes). */
    open(next) {
      spec = next; visible = false;
      answer = null; error = null; hovered = null;
      cards.clear(); queue.length = 0; toPaint.length = 0; seen.clear(); working = false; open.clear(); refusedShown = false;
      // (a model's slot opens on Mine, which it takes alone; a zone's next opening keeps the chip it had before)
      if (next.chip) { chipBefore ??= chip; chip = next.chip; } else if (chipBefore) { chip = chipBefore; chipBefore = null; }
      paintChips(); tilesOnly.checked = false;
      loadKept().then(k => { kept = k; render(); });
      next.list().then(a => {
        if (spec !== next) return;
        // Server totals count the game's rows only. Both the header and status include the user's own.
        const mine = a.mine ?? [], available = mine.filter(row => row.status === 'offered').length;
        answer = { ...a, offered: a.offered + available, refused: a.refused + mine.length - available };
        next.onCount?.(answer.offered);
        if (visible) settingsNow();
        render();
      }, e => { if (spec === next) { error = e?.message ?? String(e); render(); } });
    },
    /** The side shown (its settings in the shared drop-down, its cards in the grid). */
    shown() {
      if (!spec) return;
      visible = true;
      settingsNow();
      render();
    },
    /** The side put away (the Looks side shown). */
    hide() {
      visible = false; hovered = null;
      for (const c of shownCards) observer.unobserve(c.button);
      shownCards = []; queue.length = 0;
    },
    render,
    close() {
      for (const c of shownCards) observer.unobserve(c.button);
      for (const { job } of toPaint) job.dispose?.();
      spec = null; visible = false; shownCards = []; queue.length = 0; toPaint.length = 0; seen.clear(); working = false; cards.clear();
      if (drawnNow) hint(`${drawnNow} material picture${drawnNow === 1 ? '' : 's'} drawn and kept: next time they show at once`);
      drawnNow = 0;
    },
    drawFrame,
    busy: () => working || toPaint.length > 0,
    resume: () => { work(); },
    /** The cards shown, in order (the keys move between them). */
    buttons: () => shownCards.map(c => c.button),
    /** The first card a find box's Enter chooses. */
    first: () => shownCards.find(c => c.row.status === 'offered')?.row ?? null,
    choose,
    /** For the tests: what the side shows. */
    state: () => spec && { on: spec.on, chip, refused: refusedShown, ready: Boolean(answer), error,
                           groups: [...grid.querySelectorAll('.matgroup')].map(h => ({ words: h.querySelector('.matgroupname').textContent,
                                                                                         count: Number(h.querySelector('.matgroupcount').textContent.replace(/\D/g, '')) })),
                           cards: shownCards.map(c => ({ path: c.row.path, name: c.row.name, kind: c.row.kind, picture: c.state, disabled: c.button.disabled })),
                           status: statusText.textContent },
  };
}
