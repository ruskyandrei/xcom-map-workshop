// Temporary tick selection on Open → Assets. The server checks the complete pack once per settled
// selection. The review holds the download to that check, including all automatically added assets.
import { exportPack, previewPack } from './asset_api.js';
import { packKey, packName, packReview, packSelection, packSize, packable } from './asset_pack_rules.js';
import { text } from './dom_words.js';

export function createAssetPack({ els, begin, render, hint, picture }) {
  const get = id => els.form.querySelector('#assetPack' + id);
  const start = get('Start'), all = get('All'), clear = get('Clear'), count = get('Count');
  const extra = get('Extra'), reasons = get('Reasons'), rows = get('Rows'), name = get('Name');
  const review = get('Review'), back = get('Back'), cancel = get('Cancel'), save = get('Export');
  const retry = get('Retry'), error = get('Error'), total = get('Total');
  const selected = new Set();
  let visible = [], unticked = [], preview = null, summary = null, timer = null, request = null;
  let active = false, reviewing = false;

  function step(open, checking = false) {
    active = open;
    reviewing = checking;
    els.form.classList.toggle('packing', open);
    els.form.classList.toggle('packreview', checking);
    els.cards.setAttribute('aria-multiselectable', String(open));
    els.form.querySelector('#openAssetTitle').textContent = checking ? 'Review asset pack' : 'Open';
    get('Toolbar').hidden = !open || checking;
    get('Contents').hidden = !checking;
    get('Footer').hidden = !open;
    review.hidden = cancel.hidden = checking;
    save.hidden = back.hidden = !checking;
    extra.hidden = checking || !summary?.extra.length;
    if (!checking) rows.replaceChildren();
  }

  function abort() {
    clearTimeout(timer);
    request?.abort();
    request = null;
  }
  function reset() {
    if (!active) return;
    abort();
    selected.clear();
    visible = unticked = [];
    preview = summary = null;
    name.value = '';
    extra.open = false;
    reasons.replaceChildren();
    error.hidden = true;
    step(false);
  }
  function finish() {
    reset();
    render();
    start.focus();
  }
  function rowOf(entry, withPicture) {
    const row = document.createElement('div');
    row.className = 'packrow';
    if (withPicture) {
      const sample = picture(entry);
      if (sample) row.append(sample);
    }
    const info = document.createElement('div');
    text(info, 'strong', entry.name);
    text(info, 'small', summary.caption(entry));
    row.append(info);
    text(row, 'span', packSize(entry.bytes));
    row.title = packKey(entry);
    return row;
  }
  function showReview() {
    if (!preview || reviewing) return;
    step(true, true);
    name.value ||= packName(preview.file);
    const heading = text(rows, 'div', 'Selected', 'mapgroup');
    text(heading, 'span', summary.chosen.length, 'n');
    rows.append(...summary.chosen.map(entry => rowOf(entry, true)));
    if (summary.extra.length) {
      const dependencies = document.createElement('details');
      dependencies.className = 'fold';
      const title = text(dependencies, 'summary', 'Included automatically');
      text(title, 'span', `${summary.extra.length} assets`, 'foldval');
      dependencies.append(...summary.extra.map(entry => rowOf(entry, true)));
      rows.append(dependencies);
    }
    rows.scrollTop = 0;
    get('Note').textContent = summary.note;
    get('Note').classList.toggle('required', Boolean(preview.gameReferences || preview.bundleVersion === 2));
    paint();
    name.focus();
    name.select();
  }
  function goBack() {
    abort();
    step(true);
    // After any failed download, require a fresh review before offering the ZIP again.
    if (!error.hidden) check();
    else paint();
    (review.disabled ? els.filter : review).focus();
  }

  function paint(message = '') {
    error.hidden = !message;
    error.textContent = message;
    retry.hidden = reviewing || !message;
    review.disabled = !preview;
    save.disabled = !preview || Boolean(request) || !packName(name.value);
    name.disabled = reviewing && Boolean(request);
    save.textContent = name.disabled ? 'Exporting…' : 'Export ZIP';
    total.textContent = summary?.total ?? (!selected.size ? 'Tick assets to include in the ZIP'
      : message ? 'Pack incomplete' : 'Checking required files…');
    extra.hidden = reviewing || !summary?.extra.length;
    if (reviewing) return;
    const status = packSelection(selected, visible);
    count.textContent = status.label;
    unticked = status.unticked;
    all.disabled = !unticked.length;
    clear.disabled = !selected.size;
    const automatic = new Set(summary?.extra.map(packKey));
    for (const tick of els.cards.querySelectorAll('.packtick')) {
      const key = tick.dataset.key, card = tick.closest('.card');
      tick.checked = selected.has(key);
      tick.indeterminate = automatic.has(key);
      card.classList.toggle('on', tick.checked);
      card.setAttribute('aria-selected', String(tick.checked));
      card.querySelector('.packrequired').hidden = !tick.indeterminate;
    }
  }

  function check() {
    abort();
    preview = summary = null;
    reasons.replaceChildren();
    paint();
    if (selected.size) timer = setTimeout(read, 300);
  }
  async function read() {
    const job = request = new AbortController();
    try {
      const answer = await previewPack([...selected], job.signal);
      if (request !== job) return;
      summary = packReview(answer);
      preview = answer;
      request = null;
      if (summary.extra.length) {
        extra.querySelector('.headname').textContent = `${summary.extra.length} included automatically`;
        extra.querySelector('.foldval').textContent = summary.extra.map(r => r.name).join(', ');
        reasons.replaceChildren(...summary.extra.map(entry => rowOf(entry, false)));
      }
      paint();
    } catch (e) {
      if (request !== job) return;
      request = preview = summary = null;
      paint(e.message);
    }
  }
  async function download() {
    if (!reviewing || save.disabled) return;
    const job = request = new AbortController();
    paint();
    try {
      const { blob, file } = await exportPack(preview.selected, preview.stamp, packName(name.value), job.signal);
      if (request !== job) return;
      const url = URL.createObjectURL(blob);
      const link = Object.assign(document.createElement('a'), { href: url, download: file });
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      hint(`Exported ${file} · ${summary.total}`);
      finish();
    } catch (e) {
      if (request !== job) return;
      request = preview = null;
      paint(`${e.message} Go back to check the pack again.`);
      back.focus();
    }
  }

  function decorate(card, row) {
    const tick = Object.assign(document.createElement('input'), { type: 'checkbox', className: 'packtick', tabIndex: -1, disabled: !packable(row) });
    tick.dataset.key = packKey(row);
    tick.setAttribute('aria-label', `Include ${row.name ?? row.id}`);
    card.setAttribute('aria-disabled', String(tick.disabled));
    card.append(tick);
    text(card.querySelector('.tags'), 'span', 'Required', 'tag open packrequired').hidden = true;
  }
  function toggle(row) {
    if (!active || reviewing || !packable(row)) return;
    const key = packKey(row);
    if (!selected.delete(key)) selected.add(key);
    check();
  }
  function shown(list) {
    visible = list;
    // Search, reordering and chip changes do not invalidate a preview or dismiss its error.
    if (!reviewing) paint(error.hidden ? '' : error.textContent);
  }
  start.onclick = () => {
    begin();
    step(true);
    render();
    els.filter.focus();
  };
  // These buttons disable or disappear on use. Keep the keyboard (including Esc) inside the dialog.
  all.onclick = () => { for (const key of unticked) selected.add(key); check(); els.filter.focus(); };
  clear.onclick = () => { selected.clear(); check(); els.filter.focus(); };
  cancel.onclick = finish;
  retry.onclick = () => { check(); els.filter.focus(); };
  review.onclick = showReview;
  back.onclick = goBack;
  name.oninput = () => { save.disabled = !preview || !packName(name.value); };
  save.onclick = download;
  els.form.addEventListener('keydown', e => {
    if (!active || e.isComposing) return;
    if (e.key === 'Escape' && !(e.target === els.filter && els.filter.value)) {
      e.preventDefault();
      e.stopPropagation();
      if (reviewing) goBack(); else finish();
    } else if (reviewing) {
      if (e.key === 'Enter' && e.target === name) { e.preventDefault(); void download(); }
      if (e.key.startsWith('Arrow')) e.stopPropagation();
    } else if (e.key === ' ' && e.target.closest('.card')) {
      e.preventDefault();
      if (!e.repeat) e.target.closest('.card').click();
    }
  });
  return { get active() { return active; }, reset, decorate, shown, toggle };
}
