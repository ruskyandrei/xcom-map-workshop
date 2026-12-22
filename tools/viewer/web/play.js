// Play in game (tools/viewer/play.py, installs.py, gamelaunch.py; taking it out again is the Game maps window's, gamemaps.js): the game started straight in
// a battle on the open map, or on the open project's build, in the game install the settings name (the install
// setting, else the game install the editor reads: LWR or plain Enemy Within), and everything the editor installed for
// that taken back out. The Game menu (the arrow beside Play) also shows the installs the editor works with: the game install it reads, the
// install it plays in, how the game is started there, and what the editor has installed in it.
import { call } from './api.js';

export const playApi = {
  status: () => call('GET', '/play.json'),
  start: request => call('POST', '/play/start', request),   // {project: id} or {map: id}
};

/** Why the game can't be played now, going by the server's play status (null: it can, or it isn't known yet). */
export const playBlocked = s => (!s ? null : s.error ?? (!s.install?.ready ? s.install?.why ?? 'asking the server' : s.launch && !s.launch.how ? s.launch.why : null));
/** A play's mission as the server takes it: a record's index, or an added kind (a value `kind:<kind>`). */
export const missionRequest = value => (String(value).startsWith('kind:') ? String(value).slice(5) : Number(value) || 0);

/** A short destination for the decision line. Keep both full folders available, even for matching leaf names. */
export function playTarget({ install, lwr, launch }) {
  const target = install?.folder ?? '';
  const source = lwr?.folder ?? '';
  const leaf = path => path.split(/[\\/]/).filter(Boolean).at(-1);
  const separate = Boolean(source && target && !install.sameAsLwr);
  const name = separate && leaf(target) === leaf(source) ? target : leaf(target) || 'game install';
  const method = { dry: 'Dry run', steam: 'Steam', direct: 'XComEW.exe', beside: 'Second XComEW.exe' }[launch?.how];
  const paths = [source && 'Source · ' + source, target && 'Play · ' + target].filter(Boolean).join('\n');
  return { name, paths, separate, method };
}

/** Dry runs still prepare a package in the selected destination. Only a real launch starts the game. */
export function playConsequence(status, copy = true) {
  const { name, paths } = playTarget(status);
  const dry = status.launch?.how === 'dry';
  const action = copy ? `Installs a test copy in ${name}` : `Plays in ${name}`;
  return { consequence: dry ? `Prepares a test in ${name} without starting XCOM.` : action + ' and starts the game.',
    destination: paths };
}
// The "Starting XCOM" message: what is played, what to do at the main menu when saving is on, and anything the play
// goes without or should know, one short paragraph each.
export function playedMessage(r, mapLabel) {
  const p = r.played;
  const what = (p.kind === 'project' ? `${p.project?.name}, revision ${p.project?.revision}${p.quick ? ' (lighting not baked)' : ''}`
    : `${mapLabel(p.base ?? p.map)} (${p.imported ? 'imported map' : 'original map'})`) + (p.mission?.label ? `, ${p.mission.label}` : '');
  return [
    p.how === 'dry' ? `Starting XCOM is left out here (serve --dry-play): ${what}.` : `Starting XCOM: ${what}.`,
    p.how === 'steam' ? 'Pick Enemy Within if the game\'s launcher asks.'
      : p.how === 'beside' ? 'Another copy of XCOM is open, so this one starts beside it.' : null,
    p.saving ? `At the main menu, press ${p.saving.key} to start the battle.` : null,
    p.squad ? `Squad: ${p.squad.name}, ${p.squad.count} unit${p.squad.count === 1 ? '' : 's'}${p.squad.warnings?.length
      ? ` (${p.squad.warnings.length} warning${p.squad.warnings.length === 1 ? '' : 's'}: Test squad setup lists them)` : ''}.` : null,
    ...(p.mission?.missing ?? []),
    p.note,
  ].filter(Boolean).join('\n');
}

/** One thing the editor installed, in a few words. */
const installedName = i => i.kind === 'map' ? `a record for ${i.map} (its own are commented out)`
  : `${i.project?.name ?? 'a project'}${i.project?.revision != null ? `, revision ${i.project.revision}` : ''} (${i.map})${i.quick ? ', lighting not baked' : ''}`;

/** What the editor has in the install, in a few words; null when that isn't known. */
export function inGame(game, mapLabel) {
  if (!game) return null;
  const parts = game.installed.map(installedName);
  // the project manager's installs for campaigns (manager.js)
  for (const r of game.rotation ?? []) parts.push(`${r.project?.name ?? r.variant} ${r.mode === 'replace' ? `in place of ${r.base}` : `in the rotation beside ${r.base}`}`);
  if (game.switchedOff) parts.push(`${game.switchedOff} map record${game.switchedOff === 1 ? '' : 's'} switched off`);
  return parts.length ? parts.join('; ') : 'Nothing of the editor\'s';
}

/** The Installs section of the Game menu, from /play.json (or {error, unavailable}). */
export function renderInstalls(el, status, mapLabel) {
  el.replaceChildren();
  const row = (term, value, title, warn = false) => {
    const dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = term;
    // a long path breaks after its backslashes rather than anywhere
    value.split(/(?<=\\)/).forEach((part, i) => { if (i) dd.append(document.createElement('wbr')); dd.append(part); });
    if (title) dt.title = dd.title = title;
    if (warn) dd.className = 'warn';
    el.append(dt, dd);
  };
  const { launch, game } = status;
  const lwr = status.lwr ?? {}, install = status.install ?? {};
  // The decision line already gives the reason. Keep these four values stable even without an install.
  row('Game', lwr.folder ? `${lwr.folder}${lwr.kind ? ` (${lwr.kind})` : ''}` : 'Not set',
      lwr.folder ? `The game install the editor reads maps and their records from: LWR or plain Enemy Within (the game setting: ${lwr.setting})`
                 : lwr.note ?? 'Choose Game install and checks in Settings',
      !lwr.folder);
  row('Plays in', install.folder || 'Not set',
      `The install Play in game starts, and installs a project's build into (${install.source}; python tools/viewer/viewer.py settings --install <game folder> picks another). It does both only while XCOM is closed`,
      !install.ready);
  if (launch) row('Started', launch.how === 'steam' ? 'Through Steam' : launch.how === 'direct' ? 'By its own XComEW.exe'
      : launch.how === 'beside' ? 'By its own XComEW.exe, beside the copy of XCOM that is open'
      : launch.how === 'dry' ? 'Not at all: this server only prepares a play (serve --dry-play)' : 'Unavailable',
      launch.how === 'steam' ? 'Steam starts the game with the map to open; if the game\'s launcher asks which game, pick Enemy Within'
        : launch.how === 'direct' ? 'The game folder is in no Steam library, so its XComEW.exe is started with the map to open'
        : launch.how === 'beside' ? 'Another install\'s XCOM is open, and Steam starts only one: the editor starts this install\'s XComEW.exe itself, with the map to open, as a second game' : '',
      !launch.how);
  else row('Started', 'Unavailable', playBlocked(status), true);
  row('In the game', inGame(game, mapLabel) ?? (status.gameError ? `Not known: ${status.gameError}` : 'Not known'),
      game ? `What the editor has installed there: a project's build is installed under a play name of its own (its map's name with _Play after it), with a map record of its own that no campaign draws. A map of the game's needs nothing installed, but for one whose records the game comments out (the tutorial's map), which gets a copy of one. Game maps (the arrow beside Play) shows it and takes any of it out${game.configKept ? '. The game\'s XComContent.ini is kept aside for a play and goes back once the game has closed' : ''}` : '');
}
