// Import a map (the import map plan, M3; design A): Import… at the foot of the Open window's Maps side brings a map
// package from anywhere on this computer into the library of imported maps (tools/viewer/map_import.py). The server's
// file dialog picks the file (POST /maps/import/browse); the server reads it (POST /maps/import/read), and this dialog
// shows what it found before anything is copied: the file, its size and a chip for Enemy Unknown's format; its Name
// (the package's, typed only where that is taken, the reason said); Shown as (its name in the lists); its Missions
// (ticked from the records found beside it and then fixed, or ticked here where none was found); what was found beside
// it (records, landing, textures, streamed levels) and the notes; and what the import does. Import copies it (POST
// /maps/import, one request: the bar runs meanwhile) and hands the new map to onImported.
import { call } from './api.js';
import { plural } from './dom_words.js';
import { sizeWords } from './log_rules.js';

const NAME = /^[A-Za-z_][A-Za-z0-9_-]*$/, NAME_LIMIT = 24;     // map_import.py's NAME and NAME_LIMIT

/** What "Found beside it" says of a read (map_import.py read): [[mark ('ok', 'warn' or 'none'), what, words, title]]. */
// The names of some projects or prefabs ([{id, name}]) in a sentence: the first three, then how many more.
function someNames(list) {
  const names = list.map(p => p.name ?? p.id);
  return names.length > 3 ? `${names.slice(0, 3).join(', ')} and ${names.length - 3} more` : names.join(', ');
}

// What Remove… says of the projects and prefabs that use pieces of a map (the import map lending plan, 3.4): those
// projects still open and show the pieces, and a Build leaves each one out until the map is imported again.
function usesWords({ placing = [], prefabs = [] } = {}, done = false) {
  const out = [];
  if (placing.length) {
    const one = placing.length === 1;
    out.push(done ? `The pieces of it that ${plural(placing.length, 'project')} place${one ? 's' : ''} (${someNames(placing)}) are left out of `
      + `${one ? 'its' : 'their'} Builds until it is imported again: ${one ? 'it opens' : 'they open'} and show${one ? 's' : ''} them as before.`
      : `${plural(placing.length, 'project')} (${someNames(placing)}) place${one ? 's' : ''} pieces of it: ${one ? 'it still opens' : 'they still open'} `
      + `and show${one ? 's' : ''} them, and ${one ? 'its' : 'their'} next Build leaves each one out with a message until the map is imported again.`);
  }
  if (prefabs.length) {
    const one = prefabs.length === 1;
    out.push(`${plural(prefabs.length, 'prefab')} (${someNames(prefabs)}) hold${one ? 's' : ''} pieces of it: placed in a map they show them, `
      + `and the Build leaves them out ${done ? 'until it is imported again' : 'likewise'}.`);
  }
  return out;
}

/** Remove…'s question for a map of the library (`m`: {label, name}), from what uses it (GET /maps/<id>/uses.json:
 *  {projects: on it, placing: the projects that place pieces of it, prefabs: the prefabs that hold pieces of it}). */
export function removeQuestion(m, uses = {}) {
  const projects = uses.projects ?? [];
  return [`Take ${m.label} (${m.name}) out of your imported maps? Its folder is kept aside in the library, and its export stays.`,
    ...(projects.length ? [`${plural(projects.length, 'project')} on it (${someNames(projects)}) open only once it is imported again.`] : []),
    ...usesWords(uses)].join(' ');
}

/** What the browser says once the map `m` is out of the library (POST /maps/<id>/remove's answer: {kept, projects,
 *  placing, prefabs}). */
export function removedWords(m, done = {}) {
  const projects = done.projects ?? [];
  return [`${m.label} is out of your imported maps: its folder is kept in ${done.kept}.`,
    ...(projects.length ? [`${plural(projects.length, 'project')} on it open again once it is imported again.`] : []),
    ...usesWords(done, true)].join(' ');
}

/** What the browser says of a map just imported (`entry` as /maps.json lists it; `done`: POST /maps/import's answer,
 *  whose `library.merging` says its pieces are being listed for other maps in the background). */
export function importedWords(entry, done = {}) {
  return `${entry.label} is in your imported maps. Open prepares it on its first open (about half a minute).`
    + (done.library?.merging ? ' Its pieces are being listed in the Add panel\'s All maps, for placing in other maps.' : '');
}

export function foundRows(read) {
  const r = read.records, rows = [];
  const zones = r.landingZones ? `, ${plural(r.landingZones, 'landing zone')}` : '', mods = r.miniMods ? `, ${plural(r.miniMods, 'MiniMods line')}` : '';
  rows.push(r.count ? ['ok', 'Records', `${r.source}: ${plural(r.count, 'record')}${zones}${mods}`]
    : ['none', 'Records', 'none: made from the game\'s own for the missions ticked']);
  const l = read.landing;
  if (!l) rows.push(['none', 'Landing', r.count ? 'none its records stream' : 'the game\'s own (no fly-in on this map)']);
  else if (l.names === false) rows.push(['warn', 'Landing', `${l.stream}${l.own ? '.upk' : ''}: no case for this map (no fly-in)`]);
  else rows.push(['ok', 'Landing', l.own ? `${l.stream}.upk` : `the game's ${l.stream}`]);
  const own = read.caches;
  if (!own.length) rows.push(['ok', 'Textures', read.gameCaches ? 'inside the package, and the game\'s own caches' : 'inside the package']);
  for (const c of own) {
    const words = c.state === 'missing' ? `${c.name}.tfc not found (${plural(c.textures, 'texture')})`
      : c.inside === false ? `${c.name}.tfc beside it: kept beside the map` : `${c.name}.tfc beside it: put inside the map`;
    rows.push([c.state === 'missing' || c.inside === false ? 'warn' : 'ok', 'Textures', words]);
  }
  const levels = read.streams.filter(s => !s.landing);
  const beside = levels.filter(s => s.state === 'beside'), missing = levels.filter(s => s.state === 'missing');
  if (!beside.length && !missing.length) rows.push(['ok', 'Streamed levels', 'none named but the game\'s own']);
  if (beside.length) rows.push(['ok', 'Streamed levels', `${beside.map(s => s.name).join(', ')}: copied with it`]);
  for (const s of missing) rows.push(['warn', 'Streamed levels', `${s.name} not found: taken out of its records`]);
  return rows;
}

/**
 * els: the dialog's elements (root, form, close, file, size, format, name, nameNote, label, missions, missionsNote,
 * found, notes, where, message, bar, ok, cancel). onImported(entry, read): the map is in the library (entry: as
 * /maps.json lists it). say(message, warn): words in the window the import was started from.
 */
export function createMapImport({ els, onImported, say }) {
  let read = null, busy = false, picking = false;
  const element = (tag, className, textContent = '') => Object.assign(document.createElement(tag), { className, textContent });

  function message(words, warn = true) {
    els.message.textContent = words ?? ''; els.message.hidden = !words; els.message.classList.toggle('warn', warn);
  }
  function setBusy(on) {
    busy = on;
    els.bar.hidden = !on;
    for (const el of [els.ok, els.name, els.label, ...els.missions.querySelectorAll('input')]) el.disabled = on || el.dataset.fixed === '1';
    els.ok.textContent = on ? 'Importing…' : 'Import';
  }

  function render() {
    const name = read.name;
    els.file.textContent = read.fileName;
    els.file.title = read.file;
    els.size.textContent = sizeWords(read.size);
    els.format.hidden = read.format !== 'eu';
    els.name.value = name.free ? name.value : name.suggestion ?? '';
    els.name.readOnly = name.free;
    els.name.title = name.free ? 'The map keeps its package\'s name' : 'A name of your own: letters, digits, _ and -';
    els.nameNote.textContent = name.free ? 'Its package name. It is free: no map of the game or your library has it.'
      : `${name.value} is taken (${name.why}): it is imported under another name.`;
    els.label.value = read.label;
    renderMissions();
    els.found.replaceChildren(...foundRows(read).map(([mark, what, words]) => {
      const row = element('div', `importrow ${mark}`);
      row.append(element('span', 'mark', mark === 'ok' ? '✓' : mark === 'warn' ? '!' : '–'), element('span', 'what', what),
        element('span', 'words', words));
      row.lastChild.title = words;
      return row;
    }));
    els.notes.replaceChildren(...read.notes.map(n => element('p', 'lightnote warn', n)));
    els.notes.hidden = !read.notes.length;
    els.where.textContent = `The map and what was found beside it are copied into your library${read.library ? ` (${read.library})` : ''}. `
      + 'The file you picked can be moved or deleted afterwards. Nothing is put into the game until a project on it is built or played.';
    message(null);
  }
  function renderMissions() {
    const found = read.records.count > 0;
    const kinds = found ? [...new Map(read.records.missions.map(m => [m.label, m])).values()].map(m => ({ kind: m.type, label: m.label, on: true }))
      : read.missionKinds.map(k => ({ kind: k.kind, label: k.label + (k.lwr ? ' (Long War)' : ''), title: k.needs, on: k.kind === 'Abduction' }));
    els.missions.replaceChildren(...kinds.map(k => {
      const label = element('label', 'check');
      const box = Object.assign(document.createElement('input'), { type: 'checkbox', checked: k.on, value: k.kind, disabled: found });
      box.dataset.fixed = found ? '1' : '0';
      if (k.title) label.title = k.title;
      label.append(box, document.createTextNode(` ${k.label}`));
      return label;
    }));
    els.missionsNote.textContent = found ? 'Ticked from the records found beside the file.'
      : 'No record was found beside the file: its records are made from the game\'s own for the missions ticked. With none ticked it is listed under Other.';
  }

  async function submit() {
    if (!read || busy) return;
    const name = els.name.value.trim(), label = els.label.value.trim();
    if (!read.name.free && (!NAME.test(name) || name.length > NAME_LIMIT)) {
      message(`A map name is letters, digits, _ and -, starting with a letter or _, at most ${NAME_LIMIT} characters.`);
      els.name.focus();
      return;
    }
    const missions = [...els.missions.querySelectorAll('input:checked')].map(b => b.value);
    setBusy(true);
    message(`Copying ${read.fileName} into your library…`, false);
    let done;
    try { done = await call('POST', '/maps/import', { file: read.file, name: read.name.free ? read.name.value : name, label, missions }); }
    catch (error) { setBusy(false); message(`Not imported: ${error.message}`); return; }
    setBusy(false);
    const was = read;
    close();
    onImported(done.map, was, done);
  }

  /** Import…: the file dialog on this computer, then the dialog on what the server read of the file (a test may give
   *  `file` and skip the dialog). */
  async function start(file = null) {
    if (picking || busy) return;
    picking = true;
    try {
      if (!file) {
        say('Choose a map package in the file dialog (it may open behind this window).');
        file = (await call('POST', '/maps/import/browse', {})).file;
        if (!file) { say(null); return; }
      }
      say(`Reading ${file.split(/[\\/]/).at(-1)}…`);
      read = await call('POST', '/maps/import/read', { file });
    } catch (error) { say(`Not imported: ${error.message}`, true); return; }
    finally { picking = false; }
    say(null);
    render();
    setBusy(false);
    els.root.hidden = false;
    (read.name.free ? els.label : els.name).focus();
  }
  function close() {
    if (busy) return;
    els.root.hidden = true;
  }

  els.form.addEventListener('submit', e => { e.preventDefault(); submit(); });
  els.cancel.onclick = () => close();
  els.close.onclick = () => close();
  els.root.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.preventDefault(); close(); }
    e.stopPropagation();
  });
  return { start, close, get open() { return !els.root.hidden; } };
}
