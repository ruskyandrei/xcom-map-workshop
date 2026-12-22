// The game install and the editor's checks (tools/viewer/gamesetup.py): on a first run, before anything else, the page
// asks which XCOM: Enemy Within install to read (with Long War Rebalance, or plain), offering the installs found in
// Steam's libraries, a folder typed in, or a Windows folder dialog; the Settings menu's "Game install and checks"
// opens the same dialog later. Choosing an install saves the game setting; the server then lists that install's maps,
// and the page reloads.
import { call } from './api.js';
import { playApi } from './play.js';

export const setupApi = {
  status: (checks = true) => call('GET', checks ? '/setup.json' : '/setup.json?checks=0'),
  chooseGame: folder => call('POST', '/setup/game', { folder }),
  browse: () => call('POST', '/setup/browse', {}),
};

const STATUS = { ok: 'OK', warn: 'Warning', missing: 'Missing', wrong: 'Wrong' };

/**
 * els: the dialog's elements (root, form, title, intro, found, folder, browse, ok, close, checks, message, version).
 * onChosen(status): the game install was set (the page reloads).
 */
export function createSetupDialog({ els, onChosen }) {
  let first = false, lastFocus = null, busy = false;
  let opening = 0;
  const change = els.found.closest('details'), review = els.checks.closest('details');
  const done = els.form.querySelector('#setupDone');
  const summary = (fold, value) => { fold.querySelector('.foldval').textContent = value; };
  function selectFolder(value) {
    els.folder.value = value;
    for (const row of els.found.querySelectorAll('.setuprow')) {
      const chosen = row.value === value;
      row.classList.toggle('on', chosen);
      row.setAttribute('aria-pressed', String(chosen));
    }
  }
  const element = (tag, className, textContent = '') => Object.assign(document.createElement(tag), { className, textContent });
  const say = (message, warn = false) => {
    els.message.textContent = message ?? ''; els.message.hidden = !message; els.message.classList.toggle('warn', warn);
  };
  function renderFound(status) {
    els.found.replaceChildren();
    const labs = status.found.filter(i => i.lab).length;
    summary(change, `${status.found.length} found${labs ? ' · ' + labs + ' lab' : ''}`);
    if (!status.found.length) {
      els.found.append(element('div', 'empty', 'No install found in Steam\'s libraries: type its folder below, or Browse.'));
      return;
    }
    for (const install of status.found) {
      const row = element('button', 'setuprow');
      row.type = 'button';
      row.append(element('span', 'sname', install.folder), element('small', install.lab ? 'warn' : '', install.label));
      row.title = install.lab ? 'The editor never reads a lab copy' : `Select ${install.folder} then choose Use this install`;
      row.value = install.folder;
      row.disabled = install.lab;
      row.onclick = () => selectFolder(install.folder);
      els.found.append(row);
    }
    selectFolder(els.folder.value);
  }
  function renderChecks(checks) {
    els.checks.replaceChildren();
    const needs = checks?.filter(c => c.status !== 'ok').length;
    summary(review, !checks ? 'Checking…' : needs ? `${needs} ${needs === 1 ? 'needs' : 'need'} attention` : `${checks.length} passed`);
    if (needs) review.open = true;
    if (!checks) { els.checks.append(element('div', 'empty', 'Checking…')); return; }
    for (const check of checks) {
      const row = element('div', `checkrow ${check.status}`);
      if (check.status !== 'ok') row.append(element('span', 'cstatus', STATUS[check.status] ?? check.status));
      row.append(element('span', 'cname', check.name),
                 element('span', 'cdetail', check.detail));
      if (check.fix) row.append(element('span', 'cfix', check.fix));
      els.checks.append(row);
    }
  }
  function render(status) {
    const game = status.game;
    els.title.textContent = first ? 'Welcome: choose your game install' : 'Game install and checks';
    els.intro.textContent = first ? 'Choose the Enemy Within folder containing XEW. The editor reads maps from this folder.'
      : game.folder ? '' : `No game install is set${game.setting ? ` (${game.note})` : ''}. Choose one.`;
    if (game.folder) {
      els.intro.append(element('strong', '', game.label + ' · Active'), element('div', '', 'Read from · ' + game.folder));
    }
    if (first || !game.folder) change.open = true;
    done.hidden = els.close.hidden = first;
    if (!els.folder.value) els.folder.value = game.folder ?? status.found.find(f => !f.lab)?.folder ?? '';
    renderFound(status);
    renderChecks(status.checks);
    els.version.textContent = `${status.name} ${status.version}`;
    els.version.title = status.settingsFile;
  }
  async function refresh(ticket) {
    try {
      const initial = await setupApi.status(false);
      if (ticket !== opening) return;
      render(initial);
      if (change.open) els.folder.focus();
      const launch = element('div', '', 'Checking play target…');
      if (!first) {
        els.intro.append(launch);
        playApi.status().then(({ install }) => {
          launch.textContent = 'Play in · ' + [install.folder, install.why].filter(Boolean).join(' · ');
          launch.classList.toggle('warn', !install.ready);
        }).catch(error => { launch.textContent = 'Play target unavailable · ' + error.message; });
      }
      const status = await setupApi.status(true);
      if (ticket === opening) renderChecks(status.checks);
    } catch (error) {
      if (ticket !== opening) return;
      change.open = true;
      summary(review, 'Unavailable');
      els.checks.replaceChildren();
      say(`Could not read the settings: ${error.message}`, true);
    }
  }
  function show({ firstRun = false } = {}) {
    first = firstRun;
    done.hidden = els.close.hidden = first;
    change.open = first;
    review.open = false;
    els.intro.textContent = 'Reading settings…';
    els.found.replaceChildren();
    lastFocus = document.activeElement;
    els.folder.value = '';
    say(null);
    renderChecks(null);
    els.root.hidden = false;
    refresh(++opening);
    (first ? els.folder : els.close).focus();
  }
  function hide() {
    if (first || busy) return;
    opening++;
    els.root.hidden = true;
    lastFocus?.focus?.();
  }
  done.onclick = els.close.onclick = hide;
  els.folder.oninput = () => selectFolder(els.folder.value);
  els.root.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); hide(); } });
  els.browse.onclick = async () => {
    els.browse.disabled = true;
    say('A folder dialog is open on this computer (it may be behind the browser).');
    try {
      const { folder } = await setupApi.browse();
      if (folder) selectFolder(folder);
      say(null);
    } catch (error) { say(error.message, true); }
    finally { els.browse.disabled = false; }
  };
  els.form.onsubmit = async e => {
    e.preventDefault();
    const folder = els.folder.value.trim();
    if (!folder) { say('Choose the game folder first.', true); return; }
    busy = true; els.ok.disabled = true;
    say('Reading the install\'s maps…');
    try {
      const status = await setupApi.chooseGame(folder);
      say(`Set: ${status.game.folder} (${status.game.label}).`);
      onChosen(status);
    } catch (error) { say(error.message, true); }
    finally { busy = false; els.ok.disabled = false; }
  };
  return { show, get open() { return !els.root.hidden; } };
}
