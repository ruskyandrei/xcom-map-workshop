// The Project menu (refactor stage P9): the header's Project menu drawn afresh as it opens (renderProjectMenu): the open
// project's name, revision, the map name it builds as and its last build, Save and Save as (in the prefab builder a
// line, Open… and the recent projects alone: the prefab's own items are the menu of the map or prefab's, map_menu.js),
// and the three projects last opened or saved in this browser (the recent list it keeps: recentTimes,
// touchRecent, which the document session calls as a project opens or saves). And the windows the menu's items and the
// keys open, each after closing the menu and stopping a placing: the file dialog to open or save a project
// (showFileDialog; in the builder, Save as prefab), the project manager (showProjectManager), Game maps
// (showGameMaps) and Cache everything (showPrecache).
//
// createProjectMenu takes what it needs of app.js as one argument object, when app.js makes it, after the windows it
// opens (their factories stay in app.js, which makes them with their elements): the document session's unsaved state
// and load, the map's names, Play's items, the popups, Save as prefab and the panel's helpers. It keeps no state: the
// recent list is the browser's (storage.js).
import { projectsAvailable } from './document_session.js';
import { activeMapId, builderMode, lastBuild, placing, project } from './editor_state.js';
import { api as projectApi } from './project.js';
import { savedWhen } from './project_files.js';
import { recall, remember } from './storage.js';
import { text } from './dom_words.js';
import { modalOpen } from './modal.js';

export function createProjectMenu({ $, dirty, fileDialog, gameMaps, loadProject, mapLabel, precache, projectManager,
                                    renderPlayItems, showPop, showPrefabDialog, stopPlacing }) {
  // Recent projects: when this browser last opened or saved each, beside when it was saved anywhere.
  const RECENT = 'workshop.recentProjects';
  function recentTimes() { try { return JSON.parse(recall(RECENT)) ?? {}; } catch { return {}; } }
  function touchRecent(id) {
    const times = { ...recentTimes(), [id]: new Date().toISOString() };
    remember(RECENT, JSON.stringify(Object.fromEntries(Object.entries(times).sort((a, b) => b[1].localeCompare(a[1])).slice(0, 20))));
  }
  async function renderProjectMenu() {
    const info = $('projectInfo');
    info.replaceChildren();
    // (in the builder Ctrl+O opens prefabs: the Open window's Prefabs side, map_menu.js; the menu's Open… shows no key)
    $('projectLoad').querySelector('kbd').hidden = builderMode;
    const details = $('projectDetails'), fields = details.querySelector('.projectinfo');
    details.hidden = builderMode || !project;
    fields.replaceChildren();
    if (builderMode) text(info, 'div', 'A prefab is open. Opening a project closes it after the save prompt.');
    else if (project) {
      const unsaved = dirty(), pkg = lastBuild?.package;
      text(info, 'strong', project.doc.name);
      text(info, 'div', `Revision ${project.revision} · ${unsaved ? 'Unsaved changes' : 'Saved'}`, unsaved ? 'warn' : '');
      if (lastBuild?.state === 'running') text(info, 'div', `Building revision ${lastBuild.job.revision}…`);
      else if (pkg) {
        const last = text(info, 'span', `Built · r${pkg.revision}${pkg.quick ? ' · lighting not baked' : ''}`, 'chip');
        last.classList.toggle('warn', Boolean(pkg.quick || pkg.revision !== project.revision));
        last.title = [pkg.folder, savedWhen(pkg.builtAt)].join('\n');
      }
      const name = project.doc.output?.shipAs ?? '(no map name)';
      details.querySelector('.foldval').textContent = name;
      text(fields, 'div', 'Build name · ' + name).title = 'The package name is fixed on the first save. Use Save as to give a new project its own name.';
      text(fields, 'div', 'Saved · ' + savedWhen(project.doc.savedAt));
      if (pkg) text(fields, 'div', 'Built · ' + savedWhen(pkg.builtAt));
    } else if (projectsAvailable()) {
      text(info, 'strong', 'Unsaved trial');
      text(info, 'div', 'Save to create a project.');
    } else text(info, 'div', 'Patch preview. Open the original map (M) to save a project.');
    for (const id of ['projectSave', 'projectSaveAs']) $(id).disabled = !projectsAvailable();
    $('projectClose').hidden = !project;
    if (!builderMode) renderPlayItems();
    // Recent: the three last opened or saved here (or else saved anywhere), the open one aside.
    const list = $('projectRecent');
    try {
      const { projects } = await projectApi.list(), times = recentTimes();
      const when = p => [times[p.id] ?? '', p.savedAt ?? ''].sort().at(-1);
      const recent = projects.filter(p => !p.error && p.id !== project?.doc.id).sort((a, b) => when(b).localeCompare(when(a))).slice(0, 3);
      list.replaceChildren();
      for (const p of recent) {
        const button = text(list, 'button', '', 'projectitem');
        button.type = 'button'; button.dataset.id = p.id;
        text(button, 'strong', p.name ?? p.id);
        text(button, 'small', [mapLabel(p.map), p.recovery && 'unsaved changes kept'].filter(Boolean).join(' · '));
        if (p.savedAt) text(button, 'time', new Date(p.savedAt).toLocaleDateString([], { day: 'numeric', month: 'short' }));
        button.title = `Open ${p.path ?? p.name} · revision ${p.revision} · ${savedWhen(p.savedAt)}`;
        button.onclick = () => { showPop(null); loadProject(p); };
      }
      if (!recent.length) text(list, 'div', projects.some(p => p.id === project?.doc.id) ? 'No other projects yet.' : 'No projects yet.', 'empty');
    } catch (e) { list.replaceChildren(`Projects could not be listed: ${e.message}`); }
  }
  function showGameMaps() {
    if (modalOpen()) return;
    showPop(null);
    if (placing) stopPlacing();
    gameMaps.show();
  }
  function showPrecache() {
    if (modalOpen()) return;
    showPop(null);
    if (placing) stopPlacing();
    precache.show();
  }
  function showProjectManager() {
    if (modalOpen()) return;
    showPop(null);
    if (placing) stopPlacing();
    projectManager.show();
  }
  function showFileDialog(mode, waitForSave = false) {
    if (builderMode && mode === 'save') return showPrefabDialog(true);
    if (fileDialog.open || (mode === 'save' && !projectsAvailable())) return;
    showPop(null);
    if (placing) stopPlacing();
    return fileDialog.show(mode, { mapId: activeMapId, current: project?.doc.id ?? null, name: mode === 'save' ? project?.doc.name ?? '' : '', waitForSave });
  }

  return { renderProjectMenu, showFileDialog, showGameMaps, showPrecache, showProjectManager, touchRecent };
}
