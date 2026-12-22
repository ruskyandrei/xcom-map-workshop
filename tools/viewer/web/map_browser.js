// The map browser lists every map once. Search includes all its missions, and a map appears
// under every mission filter it qualifies for. The first open prepares a map in the background.
// Preparation takes about half a minute (tools/viewer/exports.py), then the page opens the map. A map whose
// export is older than the server's exporter (/maps.json's outdated: the editor was updated since it was prepared) is
// no more ready than one never exported: it reads Re-export, Prepared only leaves it out, and Open exports it again
// here before opening it. It is the Open window's Maps side: its head carries the window's switch (map_menu.js draws
// it; prefab_browser.js openSwitch).
//
// The library of imported maps (the import map plan, M3): a map of it is listed as a game map is, with an `imported`
// tag by its name. The Imported filter shows those maps alone. Import… adds one (map_import.js, given as onImport).
// Remove…, for a chosen imported map, asks
// first, naming the projects on it and those and the prefabs that use pieces of it (GET /maps/<id>/uses.json; the
// import map lending plan), then takes it out of the library (POST /maps/<id>/remove: its folder kept aside, its
// exports left; the library of pieces drops it at once). The words are map_import.js's (removeQuestion, removedWords).
import { nextStop, tabOrder } from './modal.js';
import { ask, call as callServer } from './api.js';
import { removeQuestion, removedWords } from './map_import.js';
import { rememberSession } from './storage.js';

const GROUPS = [['abduction', 'Abduction'], ['ufo', 'UFO'], ['terror', 'Terror'], ['council', 'Council'],
  ['exalt', 'EXALT'], ['story', 'Story'], ['other', 'Other']];

// (body: a POST's, or none for a GET)
const call = (url, body) => callServer(body ? 'POST' : 'GET', url, body === true ? undefined : body, { fallback: r => `${r.status} ${r.statusText}` });
// A map that opens at once: exported, by this exporter (or one whose re-export failed here, opened as it was).
const opensNow = m => m.ready && (!m.outdated || m.keepOld);

/**
 * els: the dialog's elements (root, form, search, prepared, groups, list, count, message, bar, ok, cancel, close,
 * importButton, removeButton, confirm). maps: /maps.json's maps. current: the open map's id (or null). onOpen(id): open
 * that map (it is exported). onImport(): Import… clicked. onRemoved(id): a map taken out of the library.
 */
export function createMapBrowser({ els, maps, current, onOpen, onImport = null, onRemoved = () => {} }) {
  maps = [...maps];
  let group = 'all', chosen = null, chosenRow = null, lastFocus = null, preparing = null, timer = null;
  const byId = new Map(maps.map(m => [m.id, m]));
  const words = m => [m.label, m.name, ...m.missions.flatMap(x => [x.label, x.display])].join(' ').toLowerCase();
  const matches = m => {
    const typed = els.search.value.trim().toLowerCase();
    return (!els.prepared.checked || opensNow(m)) && (!typed || typed.split(/\s+/).every(w => words(m).includes(w)));
  };
  const inGroup = m => group === 'all' || (group === 'imported' ? m.imported : m.groups.includes(group));
  const rows = () => [...els.list.querySelectorAll('.maprow')];
  const element = (tag, className, textContent = '') => Object.assign(document.createElement(tag), { className, textContent });

  function say(message, warn = false) {
    els.message.textContent = message ?? ''; els.message.hidden = !message; els.message.classList.toggle('warn', warn);
    chosenRow?.scrollIntoView({ block: 'nearest' });   // a message takes room from the list: keep the choice in view
  }
  // The export's progress (exports.py: the map's pieces read, then its streamed packages'), or none yet.
  function bar(fraction) {
    els.bar.hidden = fraction == null;
    if (fraction != null) els.bar.firstElementChild.style.width = `${Math.round(100 * Math.min(1, Math.max(0, fraction)))}%`;
  }
  function status(m) {
    if (preparing?.id === m.id) {
      const f = preparing.progress?.fraction, doing = preparing.again ? 'Re-exporting' : 'Preparing';
      return [f != null ? `${doing}… ${Math.round(100 * f)}%` : `${doing}… ${Math.round(preparing.seconds ?? 0)} s`, 'busy'];
    }
    // (what opening it costs comes first: a map checked in the game but not exported, or exported by an older
    // exporter, still takes its half minute)
    if (!m.ready) return ['First open ≈ 30 s', 'new'];
    if (!opensNow(m)) return ['Re-export ≈ 30 s', 'new'];
    return m.checked ? ['Checked in game', 'checked'] : ['Ready', 'ready'];
  }
  function update() {
    const m = byId.get(chosen);
    els.ok.disabled = !m || preparing?.id === m.id || (m.id === current && opensNow(m));
    els.ok.textContent = !m || opensNow(m) ? 'Open' : m.ready ? 'Re-export and open' : 'Prepare and open';
    els.selection.textContent = m ? m.label + ' · ' + m.name : '';
    if (!els.removeButton) return;
    els.removeButton.hidden = !m?.imported;
    els.removeButton.disabled = !m?.imported || m.id === current || preparing?.id === m.id;
    els.removeButton.title = !m?.imported ? 'Take an imported map out of your library: choose one first (a map of the game stays)'
      : m.id === current ? 'This map is open: open another before taking it out of your library'
      : `Take ${m.label} out of your library of imported maps`;
  }
  // The highlighted row and the open map are independent.
  function choose(id, at = null, focus = false) {
    if (chosen !== id) hideConfirm();
    chosen = byId.has(id) ? id : null;
    for (const row of rows()) {
      const on = row.dataset.id === chosen;
      row.classList.toggle('on', on); row.setAttribute('aria-selected', on);
    }
    chosenRow = at ?? rows().find(r => r.dataset.id === chosen) ?? null;
    chosenRow?.scrollIntoView({ block: 'nearest' });
    if (focus) chosenRow?.focus();
    update();
  }
  function renderGroups() {
    const shown = maps.filter(matches);
    const counts = [['all', 'All missions', shown.length], ...GROUPS.map(([g, label]) => [g, label, shown.filter(m => m.groups.includes(g)).length]),
      ['imported', 'Imported', shown.filter(m => m.imported).length]];
    const has = g => g === 'imported' ? maps.some(m => m.imported) : maps.some(m => m.groups.includes(g));
    els.groups.replaceChildren(...counts.filter(([g]) => g === 'all' || g === group || has(g))
      .map(([g, label, n]) => new Option(label + ' (' + n + ')', g)));
    els.groups.value = group;
  }
  els.groups.onchange = () => { group = els.groups.value; render(); };
  function row(m) {
    const button = element('button', 'maprow');
    button.type = 'button'; button.dataset.id = m.id; button.setAttribute('role', 'option');
    const name = element('span', 'mname', m.label);
    if (m.imported) name.append(element('small', '', 'imported'));
    if (m.id === current) name.append(element('small', '', 'open'));
    const missions = [...new Set(m.missions.map(x => x.label))];
    const [state, kind] = status(m);
    if (m.checked && kind !== 'checked') missions.push('Checked in game');
    button.append(name, element('span', 'mmissions', missions.join(' · ')), element('span', `mstate ${kind}`, state));
    button.title = `${m.label} (${m.name})\n${m.missions.map(x => `${x.label}: ${x.display}`).join('\n')}`;
    button.onclick = () => choose(m.id, button, true);
    button.ondblclick = () => { choose(m.id, button, true); submit(); };
    return button;
  }
  function render() {
    renderGroups();
    const listed = maps.filter(m => matches(m) && inGroup(m));
    const parts = listed.map(row);
    if (!parts.length) parts.push(element('div', 'empty', els.prepared.checked ? 'No prepared map matches. Untick “Prepared only” to see the others.' : 'No map matches.'));
    els.list.replaceChildren(...parts);
    const old = maps.filter(m => m.ready && !opensNow(m)).length;
    els.count.textContent = `${listed.length} of ${maps.length} maps · ${maps.filter(opensNow).length} prepared${old ? ` · ${old} to re-export` : ''}`;
    choose(listed.some(m => m.id === chosen) ? chosen : listed[0]?.id ?? null);
  }
  function refreshRow(id) {
    for (const r of rows().filter(r => r.dataset.id === id)) {
      const fresh = row(byId.get(id));
      fresh.classList.toggle('on', r.classList.contains('on')); fresh.setAttribute('aria-selected', r.classList.contains('on'));
      const focused = document.activeElement === r;
      r.replaceWith(fresh);
      if (chosenRow === r) chosenRow = fresh;
      if (focused) fresh.focus();
    }
    update();
  }

  // A map not exported yet, or exported by an older exporter (again, with prepare: the server keeps the older export
  // until the new one is made).
  async function prepare(m) {
    if (preparing) { say(`${byId.get(preparing.id)?.label ?? preparing.id} is being prepared first: one map at a time.`, true); return; }
    const again = m.ready;
    preparing = { id: m.id, seconds: 0, again };
    say(again ? `Re-exporting ${m.label}: the editor was updated since it was prepared (about half a minute).`
      : `Preparing ${m.label}: reading its package for the first time (about half a minute).`);
    bar(0);
    refreshRow(m.id);
    let state;
    try { state = await call(`/maps/${encodeURIComponent(m.id)}/export`, again ? { prepare: true } : true); }
    catch (e) { preparing = null; bar(null); refreshRow(m.id); failed(m, again, e.message); return; }
    follow(m, state, again);
  }
  function failed(m, again, why) {
    if (!again) { say(`${m.label} could not be prepared: ${why}`, true); return; }
    // the older export still serves: Open now opens it, and the page's Prepare then waits for a click rather than
    // trying again at once (prepare.js prepareOpened's mark of this tab)
    m.keepOld = true;
    rememberSession(`workshop.updated.${m.id}`, '1');
    refreshRow(m.id);
    say(`${m.label} could not be re-exported: ${why}. Open opens the copy an older version prepared.`, true);
  }
  function follow(m, state, again = false) {
    clearTimeout(timer);
    if (state.state === 'running') {
      preparing = { id: m.id, seconds: state.seconds, progress: state.progress, again };
      refreshRow(m.id);
      const p = state.progress, seconds = Math.round(state.seconds ?? 0), doing = again ? 'Re-exporting' : 'Preparing';
      say(p ? `${doing} ${m.label}: ${p.what}, ${p.done} of ${p.total} pieces · ${seconds} s`
        : `${doing} ${m.label}: starting · ${seconds} s (${again ? 'a re-export' : 'the first open of a map'} takes about half a minute).`);
      bar(p?.fraction ?? 0);
      timer = setTimeout(async () => {
        try { follow(m, await call(`/maps/${encodeURIComponent(m.id)}/export.json`), again); }
        catch (e) { preparing = null; bar(null); refreshRow(m.id); say(`Lost track of ${m.label}'s export: ${e.message}`, true); }
      }, 1000);
      return;
    }
    preparing = null;
    // (a re-export that failed answers ready too, of the older export it leaves: only its state says it is done)
    const done = state.state === 'ready' || (state.ready && !again);
    bar(done ? 1 : null);
    if (done) {
      m.ready = true; delete m.outdated; refreshRow(m.id);
      if (!els.root.hidden && !els.form.hidden && chosen === m.id) { say(`${m.label} is ready: opening it.`); onOpen(m.id); }
      else say(`${m.label} is ready.`);
    } else if (again) {
      failed(m, true, `${state.error ?? 'the export failed'} (the server's log has more)`);
    } else {
      refreshRow(m.id);
      say(`${m.label} could not be prepared: ${state.error ?? 'the export failed'}. The server's log has more.`, true);
    }
  }
  // A map brought into the library (map_import.js): listed at once, chosen, ready to be prepared on its first open.
  function add(entry, words = null) {
    const at = maps.findIndex(m => m.id === entry.id);
    if (at >= 0) maps.splice(at, 1);
    maps.push(entry);
    maps.sort((a, b) => a.label.localeCompare(b.label, undefined, { sensitivity: 'base' }));
    byId.set(entry.id, entry);
    if (group !== 'all' && group !== 'imported' && !entry.groups.includes(group)) group = 'all';
    els.search.value = '';
    els.prepared.checked = false;
    chosen = entry.id;
    render();
    chosenRow?.focus();
    say(words);
  }
  function hideConfirm() { els.confirm.hidden = true; els.confirm.replaceChildren(); }
  // Remove…: asked first, naming what uses the map (the server's list: the projects on it, and the projects and
  // prefabs that use pieces of it), then taken out of the library.
  async function confirmRemove() {
    const m = byId.get(chosen);
    if (!m?.imported || m.id === current) return;
    const uses = (await ask(`/maps/${encodeURIComponent(m.id)}/uses.json`)) ?? {};
    if (chosen !== m.id || els.root.hidden) return;
    const message = element('div', '', removeQuestion(m, uses));
    const yes = element('button', 'primary', 'Remove'), no = element('button', '', 'Keep it');
    yes.type = no.type = 'button';
    yes.onclick = () => { hideConfirm(); remove(m); };
    no.onclick = () => { hideConfirm(); chosenRow?.focus(); };
    els.confirm.replaceChildren(message, yes, no);
    els.confirm.hidden = false;
    no.focus();
  }
  async function remove(m) {
    let done;
    try { done = await call(`/maps/${encodeURIComponent(m.id)}/remove`, {}); }
    catch (e) { say(`${m.label} was not taken out: ${e.message}`, true); return; }
    const at = maps.indexOf(m);
    if (at >= 0) maps.splice(at, 1);
    byId.delete(m.id);
    if (group === 'imported' && !maps.some(x => x.imported)) group = 'all';
    render();
    say(removedWords(m, done));
    onRemoved(m.id);
  }
  function submit() {
    const m = byId.get(chosen);
    if (!m) { say('Choose a map.', true); return; }
    if (m.id === current && opensNow(m)) { close(); return; }
    if (opensNow(m)) { onOpen(m.id); return; }
    prepare(m);
  }
  // From the search box the arrows move the choice and leave the typing where it is; from a row they move the focus.
  function move(step) {
    const all = rows();
    if (!all.length) return;
    const inRow = document.activeElement?.closest?.('.maprow');
    const at = all.indexOf(inRow ?? chosenRow);
    const next = all[Math.max(0, Math.min(all.length - 1, at < 0 ? 0 : at + step))];
    choose(next.dataset.id, next, Boolean(inRow));
  }

  els.form.addEventListener('submit', e => { e.preventDefault(); submit(); });
  els.search.addEventListener('input', () => { say(null); render(); });
  els.prepared.addEventListener('change', render);
  els.cancel.onclick = () => close();
  els.close.onclick = () => close();
  if (els.importButton) {
    els.importButton.hidden = !onImport;
    els.importButton.onclick = () => { hideConfirm(); onImport?.(); };
    els.removeButton.onclick = () => confirmRemove();
  }
  // The dialog keeps its keys: nothing reaches the editor's shortcuts behind it while it is open.
  els.root.addEventListener('keydown', e => {
    const key = e.key;
    if ((e.ctrlKey || e.metaKey) && ['s', 'o', 'f', 'b'].includes(key.toLowerCase())) { e.preventDefault(); if (key.toLowerCase() === 'f') els.search.focus(); }
    else if (key === 'Escape') { e.preventDefault(); if (els.confirm && !els.confirm.hidden) { hideConfirm(); chosenRow?.focus(); } else close(); }
    else if (e.target !== els.groups && (key === 'ArrowDown' || key === 'ArrowUp')) { e.preventDefault(); move(key === 'ArrowDown' ? 1 : -1); }
    else if (key === 'Enter' && e.target.closest('.maprow')) { e.preventDefault(); submit(); }
    e.stopPropagation();
  });
  // Tab (modal.js) goes round the dialog's controls but the map rows, which the arrow keys move between
  tabOrder(els.root, (e, stops) => nextStop(e, stops.filter(el => !el.classList.contains('maprow'))));

  // show(id, message): open the browser on that map (the open one by default); prepare: start preparing it at once.
  function show(id = current, { message = null, prepare: start = false } = {}) {
    lastFocus = document.activeElement;
    els.root.hidden = false;
    if (!preparing) say(message, Boolean(message));
    chosen = byId.has(id) ? id : null;
    const m = byId.get(chosen);
    if (m && group !== 'all' && !(group === 'imported' ? m.imported : m.groups.includes(group))) group = 'all';
    render();
    els.search.focus(); els.search.select();
    if (start && m && !m.ready) prepare(m);
  }
  function close() {
    if (els.root.hidden) return;
    if (els.confirm) hideConfirm();
    els.root.hidden = true;
    if (lastFocus?.isConnected && lastFocus !== document.body) lastFocus.focus({ preventScroll: true });
    else document.activeElement?.blur?.();
  }
  return { show, close, add, say, count: () => maps.length, get open() { return !els.root.hidden; } };
}
