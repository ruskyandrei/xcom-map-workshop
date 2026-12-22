// Build's panel (build_play.js opens it): whether to bake the lighting, before a build of the open project. Build…
// (Ctrl+B) opens it to build; Play in game opens it to build and then play, and, when the project's last build is of
// what is on screen, offers to play that as it is instead (then the default, so a baked build isn't replaced unasked).
// Baking is off each time the panel opens: without it a build takes seconds and suits checking pathing, cover and line
// of sight in the game, which are the same either way (findings register T-20); with it, minutes, and the lighting is
// right too. The build itself is build_play.js buildProject (build.py, --quick when not baking).
// Play in game also names the mission it plays (private/plans/done/mission-types-plan.md, A4): the header's Mission
// picker's, with a select to change it here and a line on what is known of that kind of mission when played this way.
// A map alone opens the panel for that choice only (no build, nothing to bake).
// Enable saving (play.py, F-89): initially off unless the browser preference says otherwise; on, the game starts at its main menu, whose login
// readies saving, and a key there opens the battle. A mission that needs it (Long War's EXALT missions, F-109) has it
// on and fixed, its reason as the tooltip.
// A play also names the test squad it lands with (squad.js): a line under the mission that opens Test squad setup,
// refreshed when the squad is saved there (setSquad).
// The package measurement is separate from the current document's forecast (weight_box.js).
import { savingDefault } from './storage.js';
import { drawWeightBox } from './weight_box.js';
import { setParagraphs } from './missions.js';
import { text } from './dom_words.js';
// (the queue's clock: whole seconds down, so 119.6 s is 1:59, not 1:60; review finding 34)
import { clock } from './build_queue.js';

export const savingHelp = key => `XCOM opens at its main menu: press ${key} there to start the battle.`;
const SAVING_OFF = 'Starts automatically. Saving is off.';

/** Compare actual package names. An added mission alone does not break an older name. */
export function identitySummary({ plan, previous = [] }, { imported }) {
  const own = plan.mode === 'independent';
  const mode = own || imported ? 'Additional only' : 'Additional or Replace original';
  const heading = `${own ? 'Independent' : 'Variant'} · ${mode}`;
  const warning = plan.errors[0] || plan.warnings[0] || '';
  if (!plan.rows.length) return { heading, warning };
  const changed = previous.find(old => !plan.rows.some(r => old.display === r.display && (!old.family || old.family === r.family)));
  const row = plan.rows.find(r => changed?.missions.includes(r.id)) ?? plan.rows[0];
  const more = plan.rows.length > 1 ? ` (+${plan.rows.length - 1} more)` : '';
  const current = `${row.display}${more}${row.family ? ' · Family ' + row.family : ''}`;
  if (!changed) return { heading, current, warning };
  return { heading, current: `This build · ${current}`,
    prior: `Last build · ${changed.display}${changed.family ? ' · Family ' + changed.family : ''}`,
    warning: [warning, 'Older saves may use the previous names. Use Save as… to keep the old package.'].filter(Boolean).join(' ') };
}

// One read-only summary per opening. Late replies never reach a subsequent Build, Play or prefab test.
function showIdentity(note, identity, hide) {
  const box = document.createElement('div');
  box.id = 'buildIdentity'; box.className = 'identityrecords';
  const body = text(box, 'div', 'Checking mission records…');
  body.setAttribute('role', 'status');
  const link = text(box, 'button', 'Map settings…', 'squadlink');
  link.type = 'button';
  link.onclick = () => { hide(); identity.edit(); };
  note.after(box);
  identity.preview().then(answer => {
    if (!box.isConnected) return;
    const summary = identitySummary(answer, identity);
    body.replaceChildren();
    text(body, 'strong', summary.heading);
    if (summary.prior) text(body, 'div', summary.prior);
    if (summary.current) text(body, 'div', summary.current);
    if (summary.warning) text(body, 'div', summary.warning, 'warn');
  }).catch(error => { body.textContent = `Mission preview unavailable. ${error.message}`; });
  return box;
}

// Compression is automatic. A full build needs an explicit false to retain 512 px paint.
export function packageChoices(paint256, quick = false) {
  if (!paint256 || (quick && !paint256.checked)) return {};
  return { packageOptions: { paint256: paint256.checked } };
}

/** els: root, form, title, note, bake (the checkbox), estimate, ok (the submit button), last, close, cancel, the
 *  mission row: missionRow, mission (the select), missionNote, the saving row: savingRow, saving (the checkbox),
 *  savingHelp, and the squad's line: squadRow, squad (its button). onSquad(): the squad's line was clicked. */
export function createBuildOptions({ els, onSquad = null, onAsset = null }) {
  let identityBox = null, weightAsked = null, reportSize = null, paintChosen = false, canReuse = false;
  let lastFocus = null, times = {}, onBuild = null, onLast = null, noteOf = null, building = true;
  let savingOf = null, savingWanted = false;      // savingOf: show's `saving`, or null (no saving row)
  function hide() {
    reportSize = null;
    identityBox?.remove(); identityBox = null;
    els.root.hidden = true;
    lastFocus?.focus?.();
  }
  function updateSize() {
    if (els.paint512) els.paint512.checked = !els.paint256.checked;
    const reuse = canReuse && !els.rebuild.open;
    els.last.hidden = !reuse;
    els.ok.hidden = reuse;
    els.last.classList.toggle('primary', reuse);
    els.ok.classList.toggle('primary', !reuse);
    if (canReuse) els.rebuildToggle.lastElementChild.textContent = reuse ? 'Optional' : 'Replaces last package';
    reportSize?.(reuse ? null : { quick: !els.bake.checked, compact: true, paint256: Boolean(els.paint256?.checked) });
  }
  // Paint resolution follows Bake until the author sets it for this build.
  function updateMode() {
    if (els.paint256 && !paintChosen) els.paint256.checked = !els.paintRow?.hidden && els.bake.checked;
    updateSize();
    if (!building) { els.estimate.textContent = ''; return; }
    const bake = els.bake.checked, last = bake ? times.full : times.quick;
    els.estimate.textContent = last ? `≈${clock(last)} · last ${bake ? 'baked' : 'quick'} build`
      : bake ? 'Several minutes' : 'A few seconds';
  }
  // the saving row: fixed on (with the reason as its tooltip) for a mission that needs it, else what was ticked; the
  // line under it says how the battle starts
  function savingChanged() {
    if (!els.savingRow || !savingOf) return;
    const forced = savingOf.forcedFor?.(chosenMission() ?? savingOf.mission) ?? null;
    els.saving.checked = Boolean(forced) || savingWanted;
    els.saving.disabled = Boolean(forced);
    els.savingRow.title = els.saving.title = forced ?? 'Start the game at its main menu first, so the battle can be saved and loaded';
    els.savingHelp.textContent = els.saving.checked ? [forced, savingHelp(savingOf.key ?? 'F5')].filter(Boolean).join(' ') : SAVING_OFF;
  }
  // the line under the mission: what is known of that kind played this way
  function missionChanged() {
    savingChanged();
    if (!els.missionNote) return;
    const text = noteOf ? noteOf(els.mission.value) : '';
    setParagraphs(els.missionNote, text);
    els.missionNote.hidden = !text;
  }
  // the test squad's line ({text, warn, title} from squad.js squadLine), or none
  function setSquad(line) {
    if (!els.squadRow) return;
    els.squadRow.hidden = !line;
    if (!line) return;
    els.squadName.textContent = line.text;
    els.squadName.classList.toggle('warn', Boolean(line.warn));
    els.squad.title = `${line.title}. Click for Test squad setup`;
    els.squad.classList.toggle('warn', Boolean(line.warn));
  }
  if (els.squad) els.squad.onclick = () => onSquad?.();
  const chosenMission = () => (els.missionRow && !els.missionRow.hidden ? els.mission.value : null);
  const chosenSaving = () => Boolean(savingOf && els.saving?.checked);
  /**
   * title and note: what the panel is for, in a few words; times: the project's last full and quick builds' seconds;
   * ok: the build button's label; onBuild({quick, mission}): build (quick when the lighting isn't baked). last: null,
   * or the label of a button that does without a build (onLast({mission})), focused as the default; otherwise the
   * build button is. bakeNote: a sentence under the checkbox on what baking does for this project (its pieces of other
   * maps), or null. missions: null, or [{value, label}] to choose from (shown when there are two or more), with
   * `mission` the value chosen first and missionNote(value) the line under it. build: false for a play that builds
   * nothing (a map alone): no bake option and no estimate. saving: null (a build alone: no saving row), or {key: the
   * key that starts the battle, mission: the mission value when there is no choice, forcedFor(value): why that
   * mission needs saving on, or null}; the callbacks then get `saving` too. squad: the test squad's line for a play
   * (squad.js squadLine), or null. weight: null, or a promise of what the user's assets add to the map (asset_weight.py's
   * forecast box), drawn when it comes. sizeOf receives the current map build options on opening and on each change.
   * Enter presses the focused button, Space toggles the checkbox, Esc or Cancel closes.
   */
  function show({ title, note, times: seconds = {}, ok = 'Build', onBuild: buildIt, last = null, onLast: skip = null,
                  bakeNote = null, bake = false, prefabTest = false, missions = null, mission = null, missionNote = null,
                  build = true, saving = null, squad = null, identity = null, weight = null, sizeOf = null,
                  consequence = '', destination = '' }) {
    lastFocus = document.activeElement;
    times = seconds; onBuild = buildIt; onLast = skip; noteOf = missionNote; building = build;
    savingOf = saving; savingWanted = savingDefault();
    if (els.savingRow) els.savingRow.hidden = !saving;
    setSquad(squad);
    els.title.textContent = title;
    els.note.textContent = note;
    identityBox?.remove();
    identityBox = identity ? showIdentity(els.note, identity, hide) : null;
    els.ok.textContent = ok;
    canReuse = Boolean(last && els.rebuild);
    if (last) els.last.textContent = last;
    if (els.rebuild) {
      els.rebuild.hidden = !build;
      els.rebuildToggle.hidden = !canReuse;
      els.rebuild.open = !canReuse;
      els.consequence.textContent = consequence;
      els.consequence.title = destination;
      els.consequence.tabIndex = destination ? 0 : -1;
      els.quick.checked = !bake;
      els.quickName.textContent = prefabTest ? 'Quick test' : 'Quick build';
    }
    els.bake.checked = bake;
    paintChosen = false;
    reportSize = build && !prefabTest ? sizeOf : null;
    if (els.paintRow) els.paintRow.hidden = !build || prefabTest;
    els.bakeRow.hidden = !build;
    els.testBakeHelp.hidden = !prefabTest;
    if (els.bakeNote) { els.bakeNote.hidden = !bakeNote || !build; els.bakeNote.textContent = bakeNote ?? ''; }
    if (els.missionRow) {
      const list = missions ?? [];
      els.missionRow.hidden = list.length < 2;
      els.mission.replaceChildren(...list.map(m => new Option(m.label, String(m.value))));
      if (list.length) els.mission.value = String(mission ?? list[0].value);
      missionChanged();
    } else savingChanged();
    if (els.weight) {
      els.weight.hidden = true;
      els.weight.replaceChildren();
      const asked = weightAsked = weight;
      weight?.then(box => {
        if (asked !== weightAsked || els.root.hidden) return;
        drawWeightBox(els.weight, box, { forecastFold: Boolean(els.form.querySelector('#buildDisk .wbox')),
          onOpen: onAsset && ((id, kind) => { hide(); onAsset(id, kind); }) });
      }).catch(() => {
        if (asked !== weightAsked || els.root.hidden) return;
        els.weight.hidden = false;
        els.weight.textContent = 'Current asset forecast unavailable.';
      });
    }
    els.root.hidden = false;
    updateMode();
    els.form.scrollTop = 0;
    setTimeout(() => { if (!els.root.hidden) (last ? els.last : els.ok).focus({ preventScroll: true }); }, 0);
  }
  els.bake.onchange = updateMode;
  if (els.quick) els.quick.onchange = updateMode;
  if (els.rebuild) els.rebuild.ontoggle = () => { if (canReuse && !els.root.hidden) updateSize(); };
  if (els.paint256) els.paint256.onchange = () => { paintChosen = true; updateSize(); };
  if (els.paint512) els.paint512.onchange = els.paint256.onchange;
  if (els.mission) els.mission.onchange = missionChanged;
  if (els.saving) els.saving.onchange = () => { if (!els.saving.disabled) savingWanted = els.saving.checked; savingChanged(); };
  els.form.onsubmit = e => {
    e.preventDefault();
    if (canReuse && !els.rebuild.open) { els.last.onclick(); return; }
    const quick = !els.bake.checked, buildIt = onBuild, mission = chosenMission(), saving = chosenSaving();
    const choices = els.paintRow?.hidden ? {} : packageChoices(els.paint256, quick);
    hide();
    buildIt?.({ quick, mission, saving, ...choices });
  };
  els.last.onclick = () => {
    const skip = onLast, mission = chosenMission(), saving = chosenSaving();
    hide();
    skip?.({ mission, saving });
  };
  els.close.onclick = els.cancel.onclick = hide;
  els.root.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); hide(); } });
  return { show, setSquad, get open() { return !els.root.hidden; } };
}
