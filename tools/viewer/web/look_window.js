// The Save as look window (the asset library plan, 12.4; mock 8A; stage M6): a small window, opened from a made wall's
// Wall section (Save as look…, beside Plain), that says in plain words what the look keeps and what it leaves each wall,
// takes a name and a setting and saves; a material from pictures the library does not hold is warned of, never refused.
// The same window opens a saved look read-only from the Open window's Assets side (Open): the look's sample wall drawn
// from each face and what it sets. What a look keeps is the server's rule (look_writes.py, saved_looks.py): the window
// shows the server's words.
//
// createLookWindow takes what it needs as one argument object: $, the hint line, the wall catalogue's settings
// (`settings()`: a promise of their names), a saved look's sample from a face (`pictureOf(row, side)`: a canvas), and
// what follows a save (`onSaved(answer)`). Its state: the wall being saved from, or the look shown.
import { call } from './api.js';
import { keepRows, referenceWords, suggestedName } from './look_words.js';
import { freeRequest } from './made_free.js';

const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };

export function createLookWindow({ $, flashHint, settings, pictureOf, onSaved }) {
  let mode = null, generated = null, lastFocus = null, saving = false;
  const root = $('lookDialog'), form = $('lookForm'), name = $('lookName'), setting = $('lookSetting'), ok = $('lookOk');

  function rows(keeps, leaves, materials = []) {
    const list = $('lookKeeps');
    const lines = keepRows(keeps, leaves);
    const facts = el('details', { className: 'fold' }, el('summary', { textContent: 'Trims, body and mapping · Shape stays on the wall' }));
    list.replaceChildren();
    for (const r of lines) {
      const face = /^Face ([12]):/.exec(r.text);
      const material = face && materials.find(m => m.zone === `${face[1] === '1' ? 'A' : 'B'}.surface`);
      const swatch = material?.state === 'held' ? el('img', {
        src: `/assets/materials/${encodeURIComponent(material.asset)}/sample.png`, alt: '', title: material.name ?? material.asset,
      }) : el('span', { className: 'mark', textContent: r.mark === 'leave' ? '–' : '✓' });
      const item = el('div', { className: `check${r.mark === 'leave' ? ' none' : ''}` }, swatch, el('span', { textContent: r.text }));
      if (face || !list.children.length) list.append(item); else facts.append(item);
    }
    if (facts.children.length > 1) list.append(facts);
  }
  function warn(notes) {
    const said = (notes ?? []).map(n => n.words);
    $('lookWarn').hidden = !said.length;
    $('lookWarn').textContent = said.join(' ');
  }
  async function fillSettings(chosen) {
    let names = [];
    try { names = await settings(); } catch { names = []; }
    const all = [...new Set([...(chosen ? [chosen] : []), ...names])].sort((a, b) => a.localeCompare(b));
    setting.replaceChildren(el('option', { value: '', textContent: 'None' }), ...all.map(s => el('option', { value: s, textContent: s })));
    setting.value = chosen ?? '';
  }
  function show(saveMode) {
    lastFocus = document.activeElement;
    mode = saveMode ? 'save' : 'open';
    $('lookNameRow').hidden = !saveMode;
    $('lookSettingRow').hidden = !saveMode;
    $('lookCancel').hidden = !saveMode;
    $('lookOnly').hidden = saveMode;
    ok.textContent = saveMode ? 'Save look' : 'Close';
    ok.classList.toggle('primary', saveMode);
    $('lookDialogClose').title = saveMode ? 'Cancel (Esc)' : 'Close (Esc)';
    $('lookStatus').textContent = '';
    root.hidden = false;
  }
  /** Save as look… for the made wall `wallRoot`: what a look of it keeps asked of the server, then the window. */
  async function save(wallRoot) {
    const g = wallRoot?.userData.source.added?.generated;
    if (!g || g.kind !== 'fracWall') { flashHint('Save as look takes a made wall: pick one'); return; }
    generated = freeRequest(g);
    let draft;
    try { draft = await call('POST', '/assets/looks/draft.json', { generated }); } catch (e) { flashHint(`This wall's look can't be saved: ${e.message}`); return; }
    $('lookDialogTitle').textContent = 'Save as look';
    $('lookPictures').hidden = true;
    rows(draft.keeps, draft.leaves, draft.materials);
    $('lookRefs').textContent = referenceWords(draft.materials);
    warn(draft.notes);
    name.value = suggestedName(draft);
    await fillSettings(draft.base?.setting ?? null);
    show(true);
    setTimeout(() => { name.focus(); name.select(); }, 0);
  }
  /** A saved look shown read-only (the Assets side's Open): its sample wall from each face and what it sets. */
  async function open(id) {
    let row;
    try { row = await call('GET', `/assets/looks/${encodeURIComponent(id)}.json`, undefined, { init: { cache: 'no-store' } }); }
    catch (e) { flashHint(`The look can't be opened: ${e.message}`); return; }
    generated = null;
    $('lookDialogTitle').textContent = `Look · ${row.name}`;
    const pictures = $('lookPictures');
    pictures.replaceChildren(...['A', 'B'].map(side => el('figure', {}, pictureOf(row, side), el('figcaption', { textContent: `Face ${side === 'A' ? 1 : 2}` }))));
    pictures.hidden = false;
    rows(row.keeps, row.leaves, row.materials);
    $('lookRefs').textContent = [referenceWords(row.materials), row.licence, row.credits].filter(Boolean).join(' · ');
    warn((row.materials ?? []).filter(m => m.state === 'missing').map(m => ({ words: `${m.asset} is not in your library: walls given the look draw their look's own material there until it is.` })));
    show(false);
    setTimeout(() => ok.focus(), 0);
  }
  function close() {
    if (root.hidden) return;
    root.hidden = true; mode = null; generated = null;
    $('lookPictures').replaceChildren();
    if (lastFocus?.isConnected && lastFocus !== document.body) lastFocus.focus({ preventScroll: true });
  }
  async function submit() {
    if (mode !== 'save') { close(); return; }
    if (saving) return;
    const words = name.value.trim();
    if (!words) { $('lookStatus').textContent = 'Give the look a name'; name.focus(); return; }
    saving = true; ok.disabled = true; $('lookStatus').textContent = 'Saving…';
    try {
      const answer = await call('POST', '/assets/looks.json', { name: words, setting: setting.value || null, generated });
      close();
      const missing = (answer.notes ?? []).length;
      flashHint(`Saved the look ${answer.name}: one card under Yours in a wall's look picker${missing ? `; ${answer.notes[0].words}` : ''}`);
      onSaved(answer);
    } catch (e) {
      $('lookStatus').textContent = `Not saved: ${e.message}`;
    } finally { saving = false; ok.disabled = false; }
  }
  form.addEventListener('submit', e => { e.preventDefault(); void submit(); });
  $('lookCancel').onclick = () => close();
  $('lookDialogClose').onclick = () => close();
  root.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.preventDefault(); close(); }
    e.stopPropagation();
  });
  root.addEventListener('pointerdown', e => { if (e.target === root) close(); });
  return { save, open, close, get isOpen() { return !root.hidden; },
           /** For the tests: what the window shows. */
           state: () => (root.hidden ? null : { mode, title: $('lookDialogTitle').textContent, name: name.value, setting: setting.value,
                                                rows: [...$('lookKeeps').children].map(c => c.textContent), refs: $('lookRefs').textContent,
                                                warn: $('lookWarn').hidden ? '' : $('lookWarn').textContent, pictures: $('lookPictures').children.length }) };
}
