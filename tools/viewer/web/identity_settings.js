// A single policy for all missions. Build, the agent and this view ask the same record planner.
// Every preview is read only. Discard replies for a different draft or a closed section.
import { activeMapId, landingLines, landingZones, project, projectIdentity, projectMapInfo,
         projectMissions, projectPicture, setProjectIdentity } from './editor_state.js';
import { api, identityKey } from './project.js';
import { plural, text } from './dom_words.js';

export function createIdentitySettings({ $, gizmo, projectsAvailable, zonesNow }) {
  const fold = $('mapIdentity'), independent = $('identityIndependent'), title = $('identityTitle');
  const picture = $('identityPicture'), rules = $('identityRules'), result = $('identityRecords');
  let token = 0, timer = null;
  const draft = () => independent.checked
    ? { mode: 'independent', ...(title.value ? { title: title.value } : {}),
        ...(picture.checked ? { borrowPicture: true } : {}), ...(rules.checked ? { includeMiniMods: true } : {}) }
    : null;

  function sources(answer) {
    const info = text(result, 'details', '', 'fold');
    text(info, 'summary', 'Landing zones and source records');
    text(info, 'div', landingLines.failed && !landingZones ? 'The original landing lines could not be read.' :
      `${plural(zonesNow().length, 'landing zone')} · ${landingZones ? 'set in this project' : 'from the starting map'}`);
    if (projectMapInfo?.alienDensity) text(info, 'div', `Abductions up to ${projectMapInfo.alienDensity}`);
    if (projectMapInfo?.holdTheLine) text(info, 'div', `Hold the Line · ${projectMapInfo.holdTheLine}`);
    if (project?.doc.blankBase) return;
    const families = [...new Set(answer.rows.map(row => row.oldFamily).filter(Boolean))];
    if (families.length) text(info, 'div', `Original family · ${families.join(', ')}`);
    const streams = [...new Set(answer.rows.flatMap(row => row.streams))];
    if (streams.length) {
      text(info, 'div', `Original streams · ${streams.join(', ')}`);
      text(info, 'div', 'Build applies the project’s mission and patch edits to these streams.');
    }
  }

  function render(answer) {
    result.replaceChildren();
    const suffix = answer.provisional ? ' · example before first save' : '';
    if (answer.family) text(result, 'strong', `Family · ${answer.family}${suffix}`);
    for (const row of answer.rows) {
      const item = text(result, 'div', '', 'identityrecord');
      text(item, 'span', row.label);
      text(item, 'div', row.display);
      if (!project?.doc.blankBase && row.oldDisplay && row.display !== row.oldDisplay)
        text(item, 'small', `Variant · ${row.oldDisplay}`);
    }
    if (answer.ok && answer.mode === 'independent')
      text(result, 'div', projectPicture ? 'The project picture takes priority.' :
        answer.borrowPicture ? 'Use the original picture if available.' : 'No borrowed map picture.');
    for (const message of [...answer.errors, ...answer.warnings]) text(result, 'div', message, 'warn');
    if (answer.rows.length) sources(answer);
  }

  function preview(wait = 0) {
    const key = ++token;
    clearTimeout(timer);
    if (!fold.open || fold.hidden || $('mapSettings').hidden) return;
    result.textContent = 'Checking mission records…';
    const doc = project?.doc;
    const request = { id: doc?.id, revision: project?.revision, source: doc?.source ?? { map: activeMapId }, output: doc?.output,
      mapIdentity: draft(), missions: projectMissions, blankBase: doc?.blankBase };
    timer = setTimeout(async () => {
      try {
        const answer = await api.identity(request, !doc?.output?.shipAs);
        if (key === token) render(answer);
      } catch (e) {
        if (key === token) result.textContent = `Could not check the mission records. ${e.message}`;
      }
    }, wait);
  }

  function paint() {
    const blank = Boolean(project?.doc.blankBase), current = projectIdentity;
    fold.hidden = !projectsAvailable();
    $('identitySummary').textContent = current ? 'Independent' : 'Variant';
    independent.checked = Boolean(current);
    independent.disabled = blank;
    title.value = current?.title ?? '';
    picture.checked = Boolean(current?.borrowPicture);
    rules.checked = Boolean(current?.includeMiniMods);
    $('identityOptions').hidden = !current;
    $('identityBorrow').hidden = blank;
    $('identityNote').textContent = blank
      ? 'New maps have their own game family. Install as Additional. Keep the family name stable for existing saves.'
      : current ? 'The output name becomes the game family. Install as Additional. Changing published names may affect existing saves.'
        : 'The game keeps the original map family. The project name and its source stay separate.';
    preview();
  }
  function commit() {
    const next = draft(), before = projectIdentity;
    if (JSON.stringify(identityKey(next)) === JSON.stringify(identityKey(before))) return;
    const set = value => { setProjectIdentity(value); paint(); };
    gizmo.record({ label: 'Change map identity', redo: () => set(next), undo: () => set(before) });
  }
  for (const input of [independent, title, picture, rules]) input.onchange = commit;
  title.oninput = () => preview(180);
  fold.ontoggle = () => preview();
  return { paint, close() {
    if (document.activeElement === title) commit();
    token++; clearTimeout(timer);
  } };
}
