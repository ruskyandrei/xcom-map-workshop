// The scene's page as it opens (app.js's startScene): the parts of it that are no one area's own. Here: the page's title
// and the patch preview's chip (showSceneTitle), View options' Full or Interior and the Map menu's items as the scene
// allows them (showSceneMenus, showMapMenu), the import notes (showImportNotes) and the gizmo's Linked button as the
// export allows it (showLinked). The areas start their own parts of the scene in their modules; startScene calls each
// in the order the page always started them. Plain exports, each given what it needs of app.js; nothing here runs as
// the page loads.
import { viewDefault } from './storage.js';
import { projectsAvailable } from './document_session.js';
import { copyText, plural, short, text } from './dom_words.js';
import { builderMode, data, loadErrorCount } from './editor_state.js';

// The page's title, and the chip of a patch preview.
export function showSceneTitle($) {
  document.title = `${data.name} · XCOM Map Workshop`;
  $('previewChip').hidden = !data.preview;
}
// View options' Full or Interior, and the Map menu's own items.
export function showSceneMenus($) {
  const scene = data.playableBounds && data.scope === 'map' && viewDefault('scene');
  $('scenery').value = data.preview ? 'full' : ['full', 'interior'].includes(scene) ? scene : data.tactical?.recommendedView || 'full';
  $('sceneryGroup').hidden=!data.playableBounds || data.scope!=='map';
  showMapMenu($);
}
// The Map menu's own items (Map grid, Clear map, Missions, Map picture), shown for a whole map's original layout: as a
// scene opens, and after the cleared mark changes (zones_wiring.js's clearedChanged; follow-up 3.18).
export function showMapMenu($) {
  $('projectSize').hidden = !projectsAvailable();     // Map grid: any whole map
  $('projectClear').hidden = !projectsAvailable();
  $('projectMissions').hidden = !projectsAvailable();
  $('projectPicture').hidden = !projectsAvailable();
  // Map settings (map_settings.js): any map, a preview's too (it lists its sun and sky; its sound is changed only on a
  // map as it is), never the prefab builder
  $('mapSettingsOpen').hidden = builderMode || data?.scope !== 'map';
}
// Keep the full source names and folded messages. Project notes arrive after the scene opens.
function wireNoteCopy($, groups = new Map(), failed = 0) {
  const copy = $('copyNotes');
  copy.onclick = () => {
    const parts = Array.from(groups, ([name, list]) => [name, ...list].join('\n'));
    if (failed) parts.push(`${plural(failed, 'piece')} could not be displayed.`);
    for (const row of $('diagnostics').querySelectorAll('.project-note')) parts.push(row.textContent);
    return copyText(copy, parts.join('\n\n'));
  };
}

function countNotes($, count, sources = 0) {
  $('issueCount').textContent = count || '';
  $('copyNotes').hidden = !count;
  const heading = $('diagnostics').querySelector('p');
  if (heading) heading.textContent = plural(count, 'note') + (sources ? ` across ${plural(sources, 'item')}` : '');
}

export function addProjectNote($, message) {
  text($('diagnostics'), 'div', message, 'note project-note');
  if (!$('copyNotes').onclick) wireNoteCopy($);
  countNotes($, Number($('issueCount').textContent) + 1);
}

// The import notes: their count on the header's button and their list.
export function showImportNotes($) {
  // Import notes: a count on the header button; the list opens from it. Preview notes count as warnings.
  const issues = data.preview ? [...data.preview.notes,...data.diagnostics.filter(d => !data.preview.notes.some(n => n.source === d.source && n.message === d.message))] : data.diagnostics;
  $('issueCount').classList.toggle('warn', Boolean(data.preview?.notes.length || loadErrorCount));
  const groups = new Map();
  for (const { source, message } of issues) {
    if (!groups.has(source)) groups.set(source, []);
    groups.get(source).push(message);
  }
  wireNoteCopy($, groups, loadErrorCount);
  if (groups.size > 1) text($('diagnostics'), 'p', '');
  countNotes($, issues.length + loadErrorCount, loadErrorCount ? 0 : groups.size);
  for (const [source, messages] of groups) {
    const several = messages.length > 1;
    const item = text($('diagnostics'), several ? 'details' : 'div', '', several ? 'note fold' : 'note');
    const heading = several ? text(item, 'summary', '') : item;
    text(heading, 'strong', short(source)).title = source;
    if (several) text(heading, 'span', plural(messages.length, 'note'), 'foldval');
    for (const message of messages) text(item, 'div', message);
  }
  if (loadErrorCount) text($('diagnostics'), 'div', `${plural(loadErrorCount, 'piece')} could not be displayed; the browser console has the errors.`, 'note');
}
// The gizmo's Linked button: off, with why, for an export without links.
export function showLinked($) {
  // Exports before version 12 carry no prefab/partner links: say so instead of silently moving one actor.
  const hasLinks = builderMode || data.objects.some(o => 'prefab' in o);
  $('editLinked').disabled = !hasLinks;
  if (!hasLinks) {
    $('editLinked').classList.remove('on');
    $('editLinked').title = 'Linked pieces need a re-export: this export has no prefab/partner links. Re-export the map (export version 12) and restart the viewer server.';
  }
}
