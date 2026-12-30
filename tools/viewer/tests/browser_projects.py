"""Project, squad, preparation and play checks for browser_smoke.py."""
import json
import urllib.request

from browser_common import (
    RUN, open_viewer, project_url, save_dialog, skip, type_pose, type_project_name, wait_opened, wait_recovery,
)


def check_output_names(browser, url, errors):
    """Output names plan 3.3 and 5: Save shows a new project's map name (its name as one word, at most 24 characters)
    before writing anything, and nothing while the answer for what is typed is still coming; a name another project
    has is numbered, saying why; one taken between the answer and the save is refused with the next, the dialog left
    open with nothing lost; the open project and one replaced keep their own. Saves projects: a test server with
    --projects <scratch folder> only."""
    page = open_viewer(browser, url, errors, expected=(409,))
    stamp = page.evaluate('Date.now() % 100000')
    name, word = f'Names smoke {stamp}', f'NamesSmoke{stamp}'
    # the server's answer held back: Save stays disabled and no name is shown meanwhile
    page.evaluate("""() => { const f = window.fetch; window.slowNames = true; window.namesAsked = null;
      window.fetch = (u, o) => String(u).includes('output-names') && window.slowNames
        ? (window.namesAsked = JSON.parse(o.body).name, new Promise(r => setTimeout(() => r(f(u, o)), 1500))) : f(u, o); }""")
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    page.locator('#fileName').fill(name)
    page.wait_for_function('n => window.namesAsked === n', arg=name)     # (the name typed asked for, its answer held back)
    assert page.locator('#fileOk').is_disabled() and page.locator('#fileOutput').inner_text() == 'Builds as …'
    page.wait_for_function("() => !document.getElementById('fileOk').disabled")
    page.evaluate('window.slowNames = false')
    assert page.locator('#fileOutput').inner_text() == f'Builds as {word} · map names keep to 24 characters', page.locator('#fileOutput').inner_text()
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    first = page.evaluate('viewer.project()')
    assert first['doc']['output'] == dict(shipAs=word, patch='patch_' + word.lower()), first['doc']['output']
    # another project's name as one word: numbered, and why
    shown = save_dialog(page, f'names-smoke {stamp}')
    assert f'Builds as {word}_2' in shown and 'is taken' in shown, shown
    # taken meanwhile (another tab saves a project under it): refused with the next, the dialog stays open
    other = page.evaluate("""async ([name, shipAs]) => {
      const id = crypto.randomUUID(), doc = { ...viewer.project().doc, id, name, output: { shipAs, patch: 'patch_' + shipAs.toLowerCase() },
        overrides: [], added: [], groups: [], areaLightBindings: [] };
      delete doc.revision; delete doc.savedAt; delete doc.created;
      const r = await fetch(`/projects/${id}/project.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ expectedRevision: 0, document: doc }) });
      return [r.status, id]; }""", [f'Names  smoke {stamp}', f'{word}_2'])     # another name, the same as one word
    assert other[0] == 200, other
    page.locator('#fileName').press('Enter')
    page.wait_for_function("() => document.getElementById('fileMessage').textContent.includes('Not saved')")
    assert page.locator('#fileDialog').is_visible() and page.evaluate('viewer.project().id') == first['id']
    assert f'Builds as {word}_3' in page.locator('#fileOutput').inner_text(), page.locator('#fileOutput').inner_text()
    page.locator('#fileName').press('Enter')
    page.wait_for_function('id => viewer.project()?.id !== id && viewer.project().revision === 1', arg=first['id'])
    third = page.evaluate('viewer.project()')
    assert third['doc']['output']['shipAs'] == f'{word}_3'
    # the open project's own name (another case): its fixed name, kept
    shown = save_dialog(page, f'NAMES-smoke {stamp}')
    assert shown == f'Builds as {word}_3 · fixed when the project was first saved', shown
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 2')
    assert page.evaluate('viewer.project().doc.output.shipAs') == f'{word}_3'
    # another project's name: replaced, its own map name kept
    shown = save_dialog(page, name)
    assert shown.startswith(f'Builds as {word} · fixed'), shown
    page.locator('#fileName').press('Enter')
    page.locator('#fileConfirm button.primary').click()
    page.wait_for_function('id => viewer.project()?.id === id && viewer.project().revision === 2', arg=first['id'])
    assert page.evaluate('viewer.project().doc.output') == first['doc']['output']
    page.locator('#projectButton').click()
    page.locator('#projectDetails summary').click()
    assert f'Build name · {word}' in page.locator('#projectDetails').inner_text()
    page.close()
    return dict(first=word, numbered=f'{word}_3')


def check_project_menu(page):
    """The header's menus (Project first after the name, then Map; Build, Play and the Game menu; Settings) and the
    Save and Open dialogs opened and cancelled (nothing saved)."""
    assert page.evaluate("document.querySelector('header .brand').nextElementSibling.id") == 'projectButton'
    # the logo (logo.svg) drawn on the bar, the page's tab icon the same file, served as an SVG
    assert page.evaluate("(() => { const i = document.querySelector('header .brand img.logo'); return i.complete && i.naturalWidth > 0; })()")
    assert page.evaluate("document.querySelector('link[rel=icon]').getAttribute('href')") == 'logo.svg'
    assert page.evaluate("fetch('logo.svg').then(r => r.headers.get('content-type'))") == 'image/svg+xml'
    kept = page.evaluate('viewer.gizmo.active')
    page.evaluate('id => viewer.select(id)', kept or page.evaluate('[...viewer.roots.keys()][0]'))
    changes = page.evaluate('viewer.changes()')
    page.locator('#projectButton').click()
    assert page.locator('#projectMenu').is_visible()
    labels = [t.strip() for t in page.locator('#projectMenu .menuitems button:visible span').all_inner_texts()]
    project = page.evaluate('Boolean(viewer.project())')
    assert labels == ['Save', 'Save as…', 'Open…'] + (['Close project'] if project else []) + ['Manage projects…'], labels
    page.wait_for_function("document.querySelector('#projectRecent').childElementCount > 0")
    assert page.locator('#projectRecent .projectitem').count() <= 3
    page.keyboard.press('Escape')
    assert page.locator('#projectMenu').is_hidden()
    # The map commands, the three sides of Open and the separate destructive command.
    # (the asset view's own button stands between them, hidden unless a model is open)
    assert page.evaluate("(() => { let e = document.querySelector('#projectButton').nextElementSibling; "
                         "while (e && e.hidden) e = e.nextElementSibling; return e.id; })()") == 'mapButton'
    assert page.locator('#mapButton small').inner_text().strip().lower() == 'map'
    page.locator('#mapButton').click()
    assert page.locator('#mapMenu').is_visible() and page.locator('#mapDialog').is_hidden()
    assert page.locator('#docHead').inner_text().strip().lower() == 'this map'
    assert page.locator('#docInfo strong').inner_text() == page.locator('#mapTitle').inner_text()
    if page.evaluate('viewer.data.scope === "map" && !viewer.data.preview'):
        labels = [t.strip() for t in page.locator('#mapItems button:visible span').all_inner_texts()]
        assert labels == ['Map settings…', 'Missions…', 'Map picture…', 'Map grid'], labels
        assert page.locator('#projectClear').is_visible() and page.locator('#docNewMap').is_visible()
    assert page.locator('#prefabItems').is_hidden()
    assert [t.strip() for t in page.locator('.openpair button span').all_inner_texts()] == ['Maps…', 'Prefabs…', 'Assets…']
    page.wait_for_function("/^[0-9]+ prefabs?$/.test(document.getElementById('openPrefabsCount').textContent)")
    assert page.locator('#openMapsCount').inner_text().endswith('maps')
    assert page.locator('#docNewPrefab').is_visible()
    page.locator('#openMaps').click()
    assert page.locator('#mapMenu').is_hidden()
    page.wait_for_selector('#mapDialog:not([hidden])')
    page.keyboard.press('Escape')
    assert page.locator('#mapDialog').is_hidden()
    assert page.evaluate('document.activeElement?.id') == 'mapButton'
    # Build and Play in the header, the Game menu on Play's arrow. Its Installs: the game install, the install plays
    # go to, how the game is started and what the editor has in it (or why they are not known)
    assert page.locator('#projectBuild').is_visible() and page.locator('#projectBuild').is_disabled() != project
    assert page.evaluate("document.querySelector('#playGroup').nextElementSibling.id") == 'settingsButton'
    page.locator('#playButton').click()
    assert page.locator('#playMenu').is_visible()
    labels = [t.strip() for t in page.locator('#playMenu .menuitems button:visible span').all_inner_texts()]
    assert labels == ['Test squad setup…', 'Game maps…'], labels
    page.wait_for_function("document.querySelectorAll('#installInfo dd').length === 4")
    if page.locator('#installInfo').is_hidden():
        page.locator('#playMenu summary').click()
    assert page.locator('#installInfo dt').all_inner_texts() == ['Game', 'Plays in', 'Started', 'In the game']
    page.keyboard.press('Escape')
    assert page.locator('#playMenu').is_hidden()
    page.locator('#settingsButton').click()
    labels = [t.strip() for t in page.locator('#settingsMenu .menuitems button span').all_inner_texts()]
    assert labels == ['Game install and checks…', 'Cache everything…'], labels
    page.keyboard.press('Escape')
    # Ctrl+F is the browser's own now: the header has no find box
    assert page.locator('#search').count() == 0
    # Ctrl+O: the Open dialog over every map's projects; Escape closes it and leaves the selection alone.
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('Control+o')
    page.wait_for_selector('#fileDialog:not([hidden])')
    assert page.locator('#fileTitle').inner_text() == 'Open project' and page.locator('#fileOk').inner_text() == 'Open'
    assert page.locator('#fileShow').input_value() == 'all' and not page.locator('#fileShow').is_disabled()
    page.wait_for_function("!document.querySelector('#fileList').textContent.includes('Reading')")
    assert page.locator('#fileFolder').inner_text()
    page.keyboard.press('Delete'); page.keyboard.press('Escape')
    assert page.locator('#fileDialog').is_hidden() and page.evaluate('viewer.gizmo.active') is not None
    assert page.evaluate('viewer.changes()') == changes
    if page.evaluate('viewer.data.scope === "map" && !viewer.data.preview'):
        # Save as…: the Save dialog lists this map's projects only.
        page.locator('#projectButton').click()
        page.locator('#projectSaveAs').click()
        page.wait_for_selector('#fileDialog:not([hidden])')
        assert page.locator('#fileTitle').inner_text() == 'Save project' and page.locator('#fileShow').is_disabled()
        page.locator('#fileCancel').click()
        assert page.locator('#fileDialog').is_hidden()
    if not kept: page.evaluate('viewer.select(null)')


def check_squad(page, saves=False):
    """The Game menu (Play's arrow), just before Settings, and its Test squad setup (squad.js): the panel's list and unit editor, a kind
    change and what it cleared, an error for a name the game can't take, Escape and Cancel leaving the saved squad as
    it was, and the play dialog's squad line opening the panel over it. saves: the server's --squad is a scratch file,
    so the check also saves, sees a save from elsewhere refused with the draft kept, and puts the squad back."""
    assert page.evaluate("document.querySelector('#settingsButton').nextElementSibling.id") == 'notesButton'
    page.locator('#playButton').click()
    assert page.locator('#playMenu').is_visible()
    labels = [t.strip() for t in page.locator('#playMenu .menuitems button span').all_inner_texts()]
    assert labels[0] == 'Test squad setup…', labels
    page.wait_for_function("document.querySelector('#settingsSquadLine').textContent.startsWith('Squad')")
    page.locator('#settingsSquad').click()
    page.wait_for_selector('#squadDialog:not([hidden])')
    page.wait_for_function("document.querySelectorAll('#squadUnits li').length > 0")
    saved = page.evaluate("fetch('/squad.json').then(r => r.json())")
    units = page.locator('#squadUnits li').count()
    assert units == len(saved['document']['units'])
    if units < 8:
        page.locator('#squadAdd').click()
        assert page.locator('#squadUnits li').count() == units + 1
        page.locator('#squadIdentity summary').click()
        page.select_option('#squad-kind', 'mec')
        assert 'Now a MEC trooper' in page.locator('.squadkindnote').inner_text()
        assert page.locator('#squad-armour').input_value().startswith('eItem_Mec')
        page.select_option('#squad-kind', 'shiv')
        assert page.locator('#squad-last').count() == 0 and page.locator('#squad-look').count() == 0
        page.fill('#squad-first', 'Bad"Name')
        page.wait_for_function("document.querySelector('#squadUnits li.on.bad')")
        assert 'letters, digits, spaces' in page.locator('.squadunitissues').inner_text()
        page.locator('#squadUp').click()
        assert page.locator('#squadUnits li.on .squadnum').inner_text() == str(units)
        page.locator('#squadCopy').click()
        assert page.locator('#squadUnits li').count() == units + 2
        page.locator('#squadRemove').click(); page.locator('#squadRemove').click()
        assert page.locator('#squadUnits li').count() == units
    page.locator('#squadOptions summary').click()
    page.locator('#squadWide').check()
    page.locator('#squadWide').uncheck()
    page.keyboard.press('Escape')
    assert page.locator('#squadDialog').is_hidden()
    assert page.evaluate("fetch('/squad.json').then(r => r.json())")['revision'] == saved['revision']
    if saves:
        page.locator('#playButton').click(); page.locator('#settingsSquad').click()
        page.wait_for_function("document.querySelectorAll('#squadUnits li').length > 0")
        page.locator('#squadOptions summary').click()
        page.fill('#squadName', 'Smoke squad')
        page.locator('#squadSave').click()
        page.wait_for_selector('#squadDialog', state='hidden')
        mine = page.evaluate("fetch('/squad.json').then(r => r.json())")
        assert mine['document']['name'] == 'Smoke squad' and mine['revision'] != saved['revision']
        page.locator('#playButton').click(); page.locator('#settingsSquad').click()
        page.wait_for_function("document.querySelectorAll('#squadUnits li').length > 0")
        page.evaluate("""async revision => { const s = await (await fetch('/squad.json')).json();
          await fetch('/squad.json', {method: 'PUT', headers: {'Content-Type': 'application/json'},
                                      body: JSON.stringify({expectedRevision: revision, document: {...s.document, name: 'Elsewhere'}})}); }""",
                      mine['revision'])
        page.locator('#squadOptions summary').click()
        page.fill('#squadName', 'Mine')
        page.locator('#squadSave').click()
        page.wait_for_function("document.querySelector('#squadStatus').textContent.includes('Saved elsewhere')")
        assert page.locator('#squadName').input_value() == 'Mine' and page.locator('#squadDialog').is_visible()
        page.locator('#squadCancel').click()
        restore = page.evaluate("fetch('/squad.json').then(r => r.json())")
        page.evaluate("""([revision, document]) => fetch('/squad.json', {method: 'PUT', headers: {'Content-Type': 'application/json'},
                         body: JSON.stringify({expectedRevision: revision, document})})""", [restore['revision'], saved['document']])
    if page.evaluate("!document.querySelector('#projectPlay').hidden && !document.querySelector('#projectPlay').disabled"):
        page.locator('#projectPlay').click()
        page.wait_for_selector('#buildOptions:not([hidden])')
        if page.locator('#buildSquadRow').is_visible():
            assert page.locator('#buildSquadName').inner_text().startswith('Squad')
            assert page.locator('#buildSquad').inner_text() == 'Edit squad…'
            page.locator('#buildSquad').click()
            page.wait_for_selector('#squadDialog:not([hidden])')
            page.locator('#squadCancel').click()
            assert page.locator('#squadDialog').is_hidden() and page.locator('#buildOptions').is_visible()
        page.locator('#buildOptionsCancel').click()
        assert page.locator('#buildOptions').is_hidden()


def check_projects(browser, url):
    """Projects (first-editor plan E1). Only against a test server whose --projects is a scratch folder: it saves
    projects there. Saving, reopening identically, recovery after a lost tab, a stale save refused and overwritten,
    a project of the untouched map, and edits naming pieces this export lacks kept unchanged. Then the Save dialog
    replacing a project and renaming the open one, the Load dialog, and the recent list. Its projects are named after
    the run (RUN), so it runs again against the same folder, after other checks' projects too."""
    errors = []
    page = open_viewer(browser, url, errors, expected=(409,))
    if not page.evaluate('viewer.data.scope === "map" && !viewer.data.preview'): return skip('projects', 'needs a map, not a preview', page, whole=True)
    before = {p['id'] for p in page.evaluate("fetch('/projects.json').then(r => r.json())")['projects']}
    visible = page.evaluate("[...viewer.roots.keys()].filter(id => { const r = viewer.roots.get(id), o = r.userData.source;"
                            " return r.visible && !o.hidden && viewer.gizmo.linkedCount(id) === 0 && !viewer.recipeOf(id); })")
    linked = page.evaluate("[...viewer.roots.keys()].find(id => viewer.roots.get(id).visible && viewer.gizmo.linkedCount(id) >= 1)")
    # Edits of each kind: a moved and turned original, a deleted one, and a pasted copy (of a linked group if any).
    page.evaluate('id => viewer.select(id)', visible[5])
    type_pose(page, 'posX', 96); type_pose(page, 'rotY', 30)
    page.evaluate('id => viewer.select(id)', visible[9])
    page.keyboard.press('Delete')
    page.evaluate('id => { viewer.select(id); viewer.frame(viewer.roots.get(id)); }', linked or visible[12])
    page.keyboard.press('Control+c'); page.keyboard.press('Control+v')
    box = page.locator('#viewport > canvas').bounding_box()
    page.mouse.click(box['x'] + box['width'] * 0.6, box['y'] + box['height'] * 0.6)
    page.wait_for_function('viewer.changes().added > 0')
    # The pasted copy and the moved original, locked as a group: saved and reopened with the rest.
    page.evaluate('id => viewer.select(id, true)', visible[5])
    page.keyboard.press('Control+g')
    assert len(page.evaluate('viewer.editState().groups')) == 1
    assert 'not saved' in page.locator('#editCount').inner_text()
    edited, counts = page.evaluate('viewer.projectState()'), page.evaluate('viewer.changes()')
    # Ctrl+S without a project opens the Save dialog; Enter saves revision 1 and puts the project in the address.
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    assert page.locator('#fileTitle').inner_text() == 'Save project' and page.locator('#fileName').input_value() == ''
    assert page.locator('#fileOk').is_disabled()
    shown = type_project_name(page, f'Smoke test project {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    first = page.evaluate('viewer.project().id')
    assert f'project={first}' in page.url and page.locator('#projectTitle').inner_text() == f'Smoke test project {RUN}'
    assert 'saved' in page.locator('#editCount').inner_text() and 'unsaved' not in page.locator('#editCount').inner_text()
    doc = page.evaluate('viewer.project().doc')
    # The project's name as one word, at most 24 characters (numbered when another project has it), as the dialog
    # showed; its patch patch_<name>, 30 at most (T-09).
    assert doc['output']['shipAs'].startswith('SmokeTestProject') and len(doc['output']['shipAs']) <= 24
    assert shown.startswith('Builds as %s · ' % doc['output']['shipAs']), shown
    assert len(doc['output']['patch']) <= 30 and doc['output']['patch'] == 'patch_' + doc['output']['shipAs'].lower()
    assert doc['source']['sha256'] == page.evaluate('viewer.data.source.sha256')
    assert len(doc['groups']) == 1 and doc['groups'][0]['locked'], doc['groups']
    # One early read and just one release of the overlay, with the saved scene already restored.
    # Use request order rather than elapsed time. This must also hold with cached map assets.
    page.add_init_script(r"""{
      const request = window.fetch;
      window.openCheck = { files: [], shown: [] };
      window.fetch = function(url, ...rest) {
        const path = new URL(url, location.href).pathname;
        if (/\/(project|scene)\.json$/.test(path)) openCheck.files.push(path.split('/').at(-1));
        return request.call(this, url, ...rest);
      };
      new MutationObserver(records => {
        for (const m of records) if (m.target.id === 'loading' && m.oldValue === null)
          openCheck.shown.push(document.getElementById('projectTitle')?.textContent);
      }).observe(document, { subtree: true, attributes: true, attributeFilter: ['hidden'], attributeOldValue: true });
    }""")
    # Reopened, the scene is what was saved: same edits, nothing unsaved, no history to undo.
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
    timing = page.evaluate('openCheck')
    assert timing['files'] == ['project.json', 'scene.json'], timing
    assert timing['shown'] == [doc['name']] and not page.evaluate('document.body.inert'), timing
    assert page.evaluate('viewer.projectState()') == edited and page.evaluate('viewer.changes()') == counts
    assert page.evaluate('viewer.project().revision') == 1 and not page.evaluate('viewer.project().dirty')
    assert not page.evaluate('viewer.gizmo.canUndo()')
    # Ctrl+B opens Build's panel with Bake the lighting off; ticking it changes the estimate; Esc closes it, unbuilt.
    page.keyboard.press('Control+b')
    page.wait_for_selector('#buildOptions:not([hidden])')
    assert not page.locator('#buildBake').is_checked()
    assert page.locator('#buildOptionsTitle').inner_text() == f'Build Smoke test project {RUN}'
    assert page.locator('#buildOptionsNote').inner_text().startswith('Revision 1, as saved')
    page.wait_for_function("document.activeElement?.id === 'buildOptionsOk'")
    assert page.locator('#buildOptionsOk').inner_text() == 'Build' and page.locator('#buildOptionsLast').is_hidden()
    unbaked = page.locator('#buildEstimate').inner_text()
    page.locator('#buildBake').check()
    assert page.locator('#buildEstimate').inner_text() not in ('', unbaked)
    page.keyboard.press('Escape')
    assert page.locator('#buildOptions').is_hidden()
    build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", first)
    assert build['state'] == 'idle', build['state']
    # An unsaved change is kept for recovery, and offered back after the tab is lost.
    page.evaluate('id => viewer.select(id)', visible[14])
    type_pose(page, 'posY', -48)
    assert page.evaluate('viewer.project().dirty') and 'unsaved' in page.locator('#editCount').inner_text()
    unsaved = page.evaluate('viewer.projectState()')
    wait_recovery(page, True)
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
    assert page.evaluate('viewer.projectState()') == edited
    page.locator('#projectBanner button', has_text='Restore them').click()
    page.wait_for_function('s => viewer.projectState() === s', arg=unsaved)
    assert page.evaluate('viewer.project().dirty')
    # Ctrl+S saves revision 2 and drops the recovery state.
    page.keyboard.press('Control+s')
    page.wait_for_function('viewer.project()?.revision === 2 && !viewer.project().dirty')
    wait_recovery(page, False)
    # A save based on an older revision is refused: another tab saved first. Overwriting saves on top of it.
    other = open_viewer(browser, project_url(page, first), errors)
    other.evaluate('id => viewer.select(id)', visible[16]); other.keyboard.press('Delete')
    other.keyboard.press('Control+s')
    other.wait_for_function('viewer.project()?.revision === 3')
    other.close()
    page.evaluate('id => viewer.select(id)', visible[18])
    type_pose(page, 'posZ', 8)
    page.keyboard.press('Control+s')
    page.wait_for_selector('#projectBanner:not([hidden])')
    assert 'saved elsewhere' in page.locator('#projectBanner').inner_text() and page.evaluate('viewer.project().revision') == 2
    page.locator('#projectBanner button', has_text='Overwrite').click()
    page.wait_for_function('viewer.project()?.revision === 4 && !viewer.project().dirty')
    # A project of the untouched map: Reset all, then Save as… a new name; it reopens with no edits and its own names.
    # The Save dialog starts on the open project: its name typed in, its row chosen and marked open.
    page.locator('#editResetAll').click()
    save_dialog(page, f'Smoke test project {RUN}')
    assert page.locator('.filerow.on').get_attribute('data-id') == first and 'open' in page.locator('.filerow.on').inner_text()
    type_project_name(page, f'Smoke test empty {RUN}')
    assert page.locator('.filerow.on').count() == 0
    page.locator('#fileName').press('Enter')
    page.wait_for_function('id => viewer.project()?.id !== id && viewer.project().revision === 1', arg=first)
    empty = page.evaluate('viewer.project()')
    assert empty['doc']['output']['shipAs'] != doc['output']['shipAs']
    page.goto(project_url(page, empty['id']))
    page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
    assert page.evaluate('viewer.changes().total') == 0 and page.evaluate('viewer.project().name') == f'Smoke test empty {RUN}'
    # Carried edits, base cues and deletions with no visible component survive an unrelated save.
    hidden = page.evaluate("""() => {
      const all = [...viewer.roots.values()].map(r => r.userData.source).filter(o => o.layer === 'base');
      return all.find(o => o.hidden && !o.added && o.sourcePackage === viewer.data.name
        && all.every(x => x.actor !== o.actor || x.hidden))?.actor ?? null;
    }""")
    status = page.evaluate("""async ([id, hidden]) => {
      const doc = await (await fetch(`/projects/${id}/project.json`)).json();
      if (hidden) doc.overrides.push({ target: { package: doc.source.map, level: 'base', actor: hidden }, deleted: true });
      doc.overrides.push({ target: { package: doc.source.map, level: 'base', actor: 'TheWorld.PersistentLevel.NotInThisExport_1' }, deleted: true });
      doc.overrides.push({ target: { package: doc.source.map, level: 'base', actor: 'TheWorld.PersistentLevel.PointInSpace_9000' },
        cue: { actorClass: 'PointInSpace', export: 9000, sha256: doc.source.sha256 },
        location: [12.125, 0, -19.75], rotation: [0, 0, 0] });
      doc.added.push({ id: '00000000-0000-4000-8000-000000000001', actor: 'TheWorld.PersistentLevel.NotInThisExport_2_copy99',
        from: { package: doc.source.map, level: 'base', actor: 'TheWorld.PersistentLevel.NotInThisExport_2' }, components: ['C'],
        location: [0, 0, 0], rotation: [0, 0, 0], prefab: null, partner: null });
      return (await fetch(`/projects/${id}/project.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ expectedRevision: doc.revision, document: doc }) })).status;
    }""", [empty['id'], hidden])
    assert status == 200
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
    carried = page.evaluate('viewer.project().carried')
    kept = 3 if hidden else 2
    assert (len(carried['overrides']), len(carried['added'])) == (kept, 1), carried
    notes = page.locator('#diagnostics').inner_text()
    assert f'Saving preserves {kept} edits outside this view.' in notes and 'Build checks 1 script cue record.' in notes, notes
    page.evaluate('viewer.saveProject()')
    page.wait_for_function('viewer.project()?.revision === 3')
    saved = page.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json())", empty['id'])
    by_name = {o['target']['actor']: o for o in saved['overrides']}
    assert len(by_name) == kept and by_name['TheWorld.PersistentLevel.NotInThisExport_1']['deleted']
    if hidden:
        assert by_name[hidden]['deleted']
    cue = by_name['TheWorld.PersistentLevel.PointInSpace_9000']
    assert cue['cue']['sha256'] == saved['source']['sha256']
    assert cue['location'] == [12.125, 0, -19.75]
    assert [a['actor'] for a in saved['added']] == ['TheWorld.PersistentLevel.NotInThisExport_2_copy99'] and saved['nextSerial'] >= 99
    # A project that cannot be found is said so, and the map opens without it.
    missing = open_viewer(browser, project_url(page, '00000000-0000-4000-8000-00000000dead'), errors, expected=(404,))
    assert 'could not be opened' in missing.locator('#projectBanner').inner_text() and missing.evaluate('viewer.project()') is None
    missing.close()
    # Save as… the name of another project of this map (in another case): a confirm, then that project replaced.
    # It keeps its id and output names; the project open before is unchanged.
    page.evaluate('id => viewer.select(id)', visible[20])
    type_pose(page, 'posX', -96)
    replaced = page.evaluate('viewer.projectState()')
    save_dialog(page, f'smoke TEST project {RUN}')
    assert page.locator('.filerow.on').get_attribute('data-id') == first
    page.locator('#fileName').press('Enter')
    assert 'already exists' in page.locator('#fileConfirm').inner_text()
    page.locator('#fileConfirm button', has_text="Don't replace").click()
    assert page.locator('#fileConfirm').is_hidden() and page.locator('#fileDialog').is_visible()
    page.locator('#fileName').press('Enter')
    assert page.locator('#fileConfirm button.primary').inner_text() == 'Replace'
    page.locator('#fileConfirm button.primary').click()
    page.wait_for_function('id => viewer.project()?.id === id && viewer.project().revision === 5 && !viewer.project().dirty', arg=first)
    now = page.evaluate('viewer.project()')
    assert now['name'] == f'smoke TEST project {RUN}' and now['doc']['output'] == doc['output'] and f'project={first}' in page.url
    assert page.evaluate('viewer.projectState()') == replaced
    assert page.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json())", empty['id'])['revision'] == 3
    # The open project's own name in another case saves its next revision, renamed, without a confirm.
    save_dialog(page, f'Smoke Test Project {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 6')
    assert page.evaluate('viewer.project()')['name'] == f'Smoke Test Project {RUN}' and page.evaluate('viewer.project().id') == first
    # Each project is one file named after it, renamed with it (the case too): the two this check saved, beside what
    # the folder held before it
    files = {p['id']: p['file'] for p in page.evaluate("fetch('/projects.json').then(r => r.json())")['projects'] if p['id'] not in before}
    assert files == {first: f'Smoke Test Project {RUN}.json', empty['id']: f'Smoke test empty {RUN}.json'}, files
    # Ctrl+O, the Load dialog: it starts on the open project; typing finds another; Enter opens it.
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('Control+o')
    page.wait_for_selector('#fileDialog:not([hidden]) .filerow')
    assert page.locator('.filerow.on').get_attribute('data-id') == first
    page.locator('#fileName').fill(f'smoke test empty {RUN}')
    assert page.locator('.filerow.on').get_attribute('data-id') == empty['id']
    page.locator('#fileName').press('Enter')
    wait_opened(page, empty['id'])
    # The recent list: at most three, the open project aside, the one open before at the top; a click opens it.
    page.locator('#projectButton').click()
    page.wait_for_selector('#projectRecent .projectitem')
    recent = page.locator('#projectRecent .projectitem').evaluate_all('rows => rows.map(r => r.dataset.id)')
    assert 1 <= len(recent) <= 3 and empty['id'] not in recent and recent[0] == first, recent
    page.locator('#projectRecent .projectitem').first.click()
    wait_opened(page, first)
    assert page.evaluate('viewer.projectState()') == replaced
    page.close()
    assert not errors, errors
    if doc['source']['map'] == 'URB_Bar':
        check_reopened_clear(browser, url, errors)


def check_reopened_clear(browser, url, errors):
    """Deleted originals keep their exact Add entries. Reset restores the same roots in one undo step."""
    page = open_viewer(browser, url, errors)
    try:
        def entries():
            return page.evaluate("""() => {
              viewer.setLibraryScope('map'); viewer.showPieces(true);
              return viewer.pieces.entries().filter(e => e.sources?.length)
                .map(e => [e.key, e.size, e.count, e.floor ?? false]);
            }""")
        initial = entries()
        original = page.evaluate('viewer.pickables.length')
        page.evaluate("""() => {
          viewer.showPieces(false);
          viewer.clearMap([...viewer.data.tileGrid.dimensions], true);
        }""")
        page.wait_for_function('viewer.cleared() && document.querySelector("#busyMark").hidden')
        save_dialog(page, f'Reopen clear {RUN}')
        page.locator('#fileName').press('Enter')
        page.wait_for_function('viewer.project()?.revision === 1')
        saved = page.evaluate('viewer.projectState()')
        page.reload()
        page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
        assert page.evaluate('viewer.projectState()') == saved
        assert not page.evaluate('viewer.dirty() || viewer.gizmo.canUndo()')
        assert page.evaluate("""() => {
          const pending = [...viewer.roots.values()].filter(r => r.userData.pendingGraphics);
          return pending.length > 0 && pending.every(r => !r.visible && r.userData.deleted && !r.userData.parts.length);
        }""")
        assert entries() == initial
        item = page.evaluate("""() => {
          const e = viewer.pieces.entries().find(e => e.sources?.length === 1 &&
            viewer.roots.get(e.sources[0].id)?.userData.pendingGraphics);
          return { row: e.id, piece: e.sources[0].id };
        }""")
        row = page.locator(f'#libList [data-id="{item["row"]}"]')
        row.scroll_into_view_if_needed()
        row.locator('canvas[data-drawn]').wait_for(timeout=30000)
        row.click()
        assert page.evaluate('viewer.placing().fromList')
        made = page.evaluate("""async () => {
          const clip = viewer.clipboard(), { Matrix4 } = await import('three');
          viewer.showPieces(false);
          return (await viewer.pasteSnapshot(clip, new Matrix4().makeTranslation(96,0,0))).length;
        }""")
        assert made and page.evaluate('id => viewer.roots.get(id).userData.deleted', item['piece'])
        page.evaluate('viewer.gizmo.undo()')
        assert page.evaluate('viewer.projectState()') == saved
        # Replacing the scene through the page API can bring every deleted original back too.
        assert page.evaluate("""async () => {
          const previous = viewer.editState();
          await viewer.applyState({ overrides: [], added: [], groups: [] });
          const count = viewer.pickables.length;
          await viewer.applyState(previous);
          return count;
        }""") == original
        assert page.evaluate('viewer.projectState()') == saved
        # Reload with no in-session undo entries. A Reset is the first operation to ask for all the materials.
        page.reload()
        page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
        # A failed material request must not half-restore the map or leave a broken undo entry.
        if page.evaluate("viewer.renderer.extensions.has('WEBGL_compressed_texture_s3tc')"):
            page.evaluate("""() => {
              window.savedFetch = window.fetch;
              window.fetch = (url, ...args) => String(url).endsWith('.dds')
                ? Promise.reject(Error('unavailable texture')) : savedFetch(url, ...args);
            }""")
            page.locator('#editResetAll').click()
            page.wait_for_function("document.querySelector('#dragHint').textContent.includes('Could not load the original pieces')")
            assert not page.evaluate('document.body.inert')
            assert page.evaluate('viewer.projectState()') == saved and not page.evaluate('viewer.gizmo.canUndo()')
            page.evaluate('() => { window.fetch = window.savedFetch; delete window.savedFetch; }')
        page.locator('#editResetAll').click()
        page.wait_for_function('!viewer.cleared() && document.querySelector("#busyMark").hidden', timeout=120000)
        assert not page.evaluate('document.body.inert')
        assert page.evaluate('viewer.changes().total') == 0
        assert page.evaluate('viewer.pickables.length') == original == page.evaluate('new Set(viewer.pickables).size')
        assert page.evaluate("""id => {
          const r = viewer.roots.get(id);
          return !r.userData.pendingGraphics && !r.userData.deleted && r.userData.parts.length > 0 &&
            r.userData.parts.every(p => viewer.pickables.includes(p) && p.userData.baseMaterial);
        }""", item['piece'])
        page.evaluate('viewer.gizmo.undo()')
        assert page.evaluate('viewer.projectState()') == saved and not page.evaluate('viewer.dirty()')
        page.evaluate('viewer.gizmo.redo()')
        assert page.evaluate('viewer.changes().total') == 0
        page.evaluate('viewer.gizmo.undo()')
        assert page.evaluate('viewer.projectState()') == saved
        # Game switched on after reopening must have all original parts for the baked-light samples.
        page.reload()
        page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
        page.evaluate("viewer.setLook('game')")
        page.wait_for_function('viewer.post.ready()', timeout=120000)
        assert page.evaluate('viewer.pickables.length') == original
        assert page.evaluate('viewer.projectState()') == saved and not page.evaluate('viewer.dirty()')
        # A later recovery draft restores the originals from that same saved deletion set.
        page.evaluate("viewer.setLook('neutral')")
        page.locator('#editResetAll').click()
        wait_recovery(page, True)
        page.reload()
        page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
        assert page.evaluate('viewer.projectState()') == saved
        page.locator('#projectBanner button', has_text='Restore them').click()
        page.wait_for_function('viewer.changes().total === 0 && viewer.dirty()', timeout=120000)
        assert page.evaluate('new Set(viewer.pickables).size') == original
        assert not errors, errors
    finally:
        page.close()


def stand_in_export(page, old, asked):
    """The server's answers about the map's export stood in for on `page` (no map is exported): while old['on'], the
    families say the export is older than building needs; a prepare's export starts at once and reports 40% until its
    third status read (asked['count']), then ready."""
    def families(route):
        answer = route.fetch()
        body = answer.json()
        if old['on']: body['exportProblem'] = 'older than export 18 (the smoke test says so)'
        route.fulfill(response=answer, json=body)

    def export(route):
        if route.request.method == 'POST': route.fulfill(json=dict(state='running'))
        else: route.continue_()

    def export_status(route):
        asked['count'] += 1
        route.fulfill(json=dict(state='running', progress=dict(fraction=0.4)) if asked['count'] < 3 else dict(state='ready'))

    page.route('**/maps/*/families.json', families)
    page.route('**/maps/*/export', export)
    page.route('**/maps/*/export.json', export_status)


def check_prepare(browser, url, project_id=None):
    """The prepare-again dialog, with the server's answers stood in for (no map is exported): a map whose export is
    older than building needs opens with the dialog in the middle of the window; Later (or Esc) leaves a banner that
    opens it again; Prepare now shows the export's progress and reopens the map. With project_id (a saved project on
    this map, on a test server with scratch builds: a quick build of it really runs): Build asks to prepare instead
    of building; and a build that failed for want of a newer export offers Prepare the map, which starts it."""
    errors = []
    old = dict(on=True)
    asked = dict(count=0)
    page = browser.new_page(viewport=dict(width=1600, height=1000), device_scale_factor=1)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on('dialog', lambda d: d.accept())
    stand_in_export(page, old, asked)
    page.goto(url)
    page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)
    modal = page.locator('#prepareModal')
    modal.wait_for(state='visible')
    assert page.locator('#prepareTitle').inner_text().startswith('Prepare ')
    assert 'unsaved edits stay intact' in page.locator('#prepareNote').inner_text()
    assert 'About 30 seconds' in modal.locator('.preparetime').inner_text()
    page.wait_for_function("document.activeElement?.id === 'prepareOk'")
    box, view = page.locator('#prepareModal section').bounding_box(), page.viewport_size
    assert abs(box['x'] + box['width'] / 2 - view['width'] / 2) < 4 and abs(box['y'] + box['height'] / 2 - view['height'] / 2) < 40, box
    page.keyboard.press('Escape')
    modal.wait_for(state='hidden')
    assert 'Prepare now' in page.locator('#projectBanner').inner_text()
    page.locator('#projectBanner button', has_text='Prepare now').click()
    modal.wait_for(state='visible')
    page.locator('#prepareLater').click()
    modal.wait_for(state='hidden')
    if project_id:
        page.goto(project_url(page, project_id))
        page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id",
                               arg=project_id, timeout=120000)
        modal.wait_for(state='visible')
        page.locator('#prepareLater').click()
        # Build (Ctrl+B) asks to prepare the map instead of opening its panel
        page.keyboard.press('Control+b')
        modal.wait_for(state='visible')
        assert 'before building the project' in page.locator('#prepareNote').inner_text()
        assert page.locator('#buildOptions').is_hidden()
        page.locator('#prepareLater').click()
        # a build that stopped for want of a newer export: its window offers Prepare the map, which starts it
        old['on'] = False

        def failed(route):
            answer = route.fetch()
            body = answer.json()
            if body.get('job'):
                error = ('no export of URB_Bar with SHA-256 0123 at version 18 or newer in <cache>: prepare the map (re-export it: '
                         'the map browser\'s Prepare, or python tools/viewer/viewer.py export "<game>/x.upk" --scope map) and restart the editor')
                body['state'] = body['job']['state'] = 'failed'
                body['job']['error'] = error
                body['job']['errorCode'] = 'export-missing'     # (the page goes by the code: compiler.ExportMissing's, builds.py's errorCode)
            route.fulfill(response=answer, json=body)
        page.reload()
        page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id",
                               arg=project_id, timeout=120000)
        assert modal.is_hidden()
        page.keyboard.press('Control+b')
        page.wait_for_selector('#buildOptions:not([hidden])')
        page.route('**/projects/*/build.json', failed)
        # the panel focuses Build just after it shows: Enter before that presses nothing
        page.wait_for_function("document.activeElement?.id === 'buildOptionsOk'")
        page.keyboard.press('Enter')
        page.locator('#buildPrepare').wait_for(state='visible', timeout=60000)
        assert 'Prepare the map again, then build' in page.locator('#buildResult').inner_text()
        asked['count'] = 0
        page.locator('#buildPrepare').click()
        page.locator('#buildModal').wait_for(state='hidden')
        modal.wait_for(state='visible')
        assert 'build stopped' in page.locator('#prepareNote').inner_text()
        assert page.locator('#prepareLater').is_hidden() and page.locator('#prepareOk').is_disabled()
        page.wait_for_function("document.querySelector('#prepareStatus').textContent.includes('40%')", timeout=20000)
        # prepared: the page opens again
        page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id && "
                               "document.querySelector('#prepareModal').hidden", arg=project_id, timeout=120000)
        page.unroute('**/projects/*/build.json', failed)
        # the quick build this started on the server really runs: let it end before anything else builds or plays
        page.wait_for_function("id => fetch(`/projects/${id}/build.json`).then(r => r.json()).then(s => s.state !== 'running')",
                               arg=project_id, timeout=300000, polling=2000)
    else:
        asked['count'] = 0
        page.locator('#projectBanner button', has_text='Prepare now').click()
        page.locator('#prepareOk').click()
        page.wait_for_function("document.querySelector('#prepareStatus').textContent.includes('40%')", timeout=20000)
        old['on'] = False
        page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && document.querySelector('#prepareModal').hidden",
                               timeout=120000)
    page.close()
    assert not errors, errors


def check_prepare_routes(browser, url):
    """Build's routes into Prepare (the refactor's follow-ups, item 4.8), for a project saved here (named after the run)
    with the server's answers stood in for, so that no Build runs and no map is exported: while the export is older
    than building needs, Build (Ctrl+B) asks to prepare the map instead of opening its panel (needsPrepare); and a
    build that stopped for want of a newer export (the build's status answered: failed, code export-missing) offers
    Prepare the map in its window, which starts the prepare at once and opens the map again when it is ready."""
    errors = []
    page = open_viewer(browser, url, errors)
    piece = page.evaluate("[...viewer.roots.values()].find(r => r.visible && !r.userData.source.added && !r.userData.source.hidden"
                          " && !r.userData.source.environment)?.userData.source.id")
    page.evaluate('id => viewer.select(id)', piece)
    type_pose(page, 'posX', 96)
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Prepare routes check {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    project = page.evaluate('viewer.project()')
    page.close()
    old, asked, started = dict(on=True), dict(count=0), dict(count=0)
    page = browser.new_page(viewport=dict(width=1600, height=1000), device_scale_factor=1)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on('dialog', lambda d: d.accept())
    stand_in_export(page, old, asked)
    job = dict(project=project['id'], name=project['name'], revision=1, variant=project['doc']['output']['shipAs'], quick=True,
               state='running', attempt='prepare-routes-check', origin='page', stage=None, stages=[], lines=[],
               startedAt='2026-11-21T00:00:00Z', finishedAt=None, error=None, errorCode=None, running=None, progress=None)

    def build(route):
        # a build asked for: answered as started, nothing run
        if route.request.method != 'POST': return route.continue_()
        started['count'] += 1
        status = json.loads(urllib.request.urlopen(url.split('?')[0] + f"projects/{project['id']}/build.json", timeout=30).read())
        route.fulfill(json=dict(status, state='running', job=job))

    def build_status(route):
        # its status: stopped for want of a newer export (compiler.ExportMissing's code, builds.py's errorCode)
        answer = route.fetch()
        error = ('no export of URB_Bar with SHA-256 0123 at version 18 or newer in <cache>: prepare the map (re-export it: '
                 'the map browser\'s Prepare, or python tools/viewer/viewer.py export "<game>/x.upk" --scope map) and restart the editor')
        route.fulfill(response=answer, json=dict(answer.json(), state='failed', job=dict(job, state='failed', error=error, errorCode='export-missing',
                                                                                          finishedAt='2026-11-21T00:00:05Z')))

    modal = page.locator('#prepareModal')
    page.goto(url.split('?')[0] + f"?map={project['doc']['source']['map']}&project={project['id']}")
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id", arg=project['id'], timeout=120000)
    # the map opens with the dialog (the export too old); Later
    modal.wait_for(state='visible')
    page.locator('#prepareLater').click()
    modal.wait_for(state='hidden')
    # Build asks to prepare the map instead of opening its panel; Later again
    page.evaluate('document.activeElement?.blur?.()')
    page.keyboard.press('Control+b')
    modal.wait_for(state='visible')
    assert 'before building the project' in page.locator('#prepareNote').inner_text()
    assert page.locator('#buildOptions').is_hidden() and started['count'] == 0
    page.locator('#prepareLater').click()
    modal.wait_for(state='hidden')
    # the export new enough as far as the page knows: Build's panel opens, and the build it starts stops for want of a
    # newer export; its window offers Prepare the map (the button that matters), which starts the prepare at once
    old['on'] = False
    page.route('**/projects/*/build', build)
    page.route('**/projects/*/build.json', build_status)
    page.reload()
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id", arg=project['id'], timeout=120000)
    assert modal.is_hidden()
    page.evaluate('document.activeElement?.blur?.()')
    page.keyboard.press('Control+b')
    page.wait_for_selector('#buildOptions:not([hidden])')
    page.wait_for_function("document.activeElement?.id === 'buildOptionsOk'")
    page.keyboard.press('Enter')
    page.locator('#buildModal').wait_for(state='visible')
    page.locator('#buildPrepare').wait_for(state='visible', timeout=60000)
    assert started['count'] == 1
    assert 'Prepare the map again, then build' in page.locator('#buildResult').inner_text(), page.locator('#buildResult').inner_text()
    assert 'primary' not in (page.locator('#buildClose').get_attribute('class') or '').split()
    # The report must receive clicks above Build, not merely have a visible DOM node.
    page.locator('#buildReport').click()
    words = page.locator('#bugReportWords')
    words.click(timeout=5000)
    words.fill('Build stopped')
    page.keyboard.press('Control+a')
    page.keyboard.type('Report')
    assert words.input_value() == 'Report'
    page.keyboard.press('Escape')
    page.locator('#bugReportModal').wait_for(state='hidden')
    assert page.locator('#buildModal').is_visible()
    asked['count'] = 0
    page.locator('#buildPrepare').click()
    page.locator('#buildModal').wait_for(state='hidden')
    modal.wait_for(state='visible')
    assert 'build stopped' in page.locator('#prepareNote').inner_text()
    assert page.locator('#prepareLater').is_hidden() and page.locator('#prepareOk').is_disabled()
    page.wait_for_function("document.querySelector('#prepareStatus').textContent.includes('40%')", timeout=20000)
    # prepared: the page opens again on the project
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id && "
                           "document.querySelector('#prepareModal').hidden", arg=project['id'], timeout=120000)
    page.close()
    # nothing was built: the server's own status of the project has no job
    status = json.loads(urllib.request.urlopen(url.split('?')[0] + f"projects/{project['id']}/build.json", timeout=30).read())
    assert status['state'] == 'idle' and not status['job'], status
    assert not errors, errors
    return dict(project=project['id'], builds=started['count'])


def check_play(browser, url, project_id=None, screenshot=None):
    """Play in the header, the Game menu's Game maps and its Undo everything, and the menu's Installs section. Only against a test server
    started with --install <a scratch game folder> --dry-play (it refuses any other): it changes that install, and a
    server without --dry-play would start the game. The open map plays unedited, with nothing installed; with
    project_id, that project (its build must be of its saved revision, so that nothing builds) is installed and
    played, answering Build's panel with its default there, Play last build; Remove takes it back out."""
    errors = []
    page = open_viewer(browser, url, errors)
    status = lambda: page.evaluate("fetch('/play.json').then(r => r.json())")  # noqa: E731
    first = status()
    assert first['install']['source'] == 'serve --install', f"refusing: this server plays in {first['install']['folder']} ({first['install']['source']})"
    assert first['launch']['how'] == 'dry', f"refusing: this server would start the game ({first['launch']})"
    assert first['install']['ready'], first['install']

    def menu():
        if page.locator('#playMenu').is_hidden(): page.locator('#playButton').click()
        page.wait_for_function("document.querySelectorAll('#installInfo dd').length === 4")
        if page.locator('#installInfo').is_hidden():
            page.locator('#playMenu summary').click()

    def undo_everything():
        """Game maps (the Game menu), Undo everything: what it says it took out."""
        menu()
        page.locator('#projectMaps').click()
        page.wait_for_function("document.querySelector('#gameMapsCount').textContent !== ''")
        page.locator('#gameBulk summary').click()
        page.locator('#gameMapsUndoAll').click()
        page.wait_for_function("/^(Taken out of the game|The editor had nothing)/.test(document.querySelector('#gameMapsMessage').textContent)", timeout=60000)
        text = page.locator('#gameMapsMessage').inner_text()
        page.locator('#gameMapsDone').click()
        return text

    def banner(start):
        page.wait_for_function("t => { const b = document.querySelector('#projectBanner'); return !b.hidden && b.textContent.startsWith(t); }",
                               arg=start, timeout=60000)
        text = page.locator('#projectBanner').inner_text()
        page.locator('#projectBanner .close').click()
        return text

    menu()
    assert page.locator('#installInfo dt').all_inner_texts() == ['Game', 'Plays in', 'Started', 'In the game']
    rows = page.locator('#installInfo dd').all_inner_texts()
    # the game install's row: its folder and kind ("... (Long War Rebalance)"), or why it isn't known
    game = f"{first['lwr']['folder']} ({first['lwr']['kind']})" if first['lwr']['folder'] else first['lwr']['note']
    assert rows[0] == game and rows[1] == first['install']['folder'], rows
    if screenshot: page.locator('#playMenu').screenshot(path=str(screenshot.with_stem(screenshot.stem + '-play-menu')))
    if page.evaluate('viewer.data.scope === "map" && !viewer.data.preview && !viewer.project()'):
        page.locator('#projectPlay').click()
        # a map alone: the play dialog, whether saving is on (and with several missions, which one), never baking
        page.wait_for_selector('#buildOptions', state='visible')
        assert page.locator('#buildBakeRow').is_hidden() and page.locator('#buildSavingRow').is_visible()
        if page.evaluate('(viewer.data.missions || []).length > 1'):
            # a map with several missions: the play dialog names the mission (the header's), with its kind's line
            assert page.locator('#buildMissionRow').is_visible() and page.locator('#buildBakeRow').is_hidden()
            assert 'Enemies:' in page.locator('#buildMissionNote').inner_text() and 'played' not in page.locator('#buildMissionNote').inner_text().lower(),                 page.locator('#buildMissionNote').inner_text()
        else: assert page.locator('#buildMissionRow').is_hidden()
        page.evaluate("document.querySelectorAll('#installInfo dd').forEach(dd => { dd.dataset.drawn = 'before the play'; })")
        page.locator('#buildOptionsOk').click()
        page.wait_for_function("() => { const b = document.querySelector('#projectBanner'); return !b.hidden && b.textContent.startsWith('Starting XCOM'); }",
                               timeout=60000)
        assert '(original map)' in page.locator('#projectBanner').inner_text()
        # the Game menu's Installs drawn again from the play's answer as the message shows, the menu not opened again
        # (it closed for the play): new rows, the last saying what the play left in the game (nothing, for a map alone)
        drawn = page.evaluate("[...document.querySelectorAll('#installInfo dd')].map(dd => [dd.dataset.drawn ?? null, dd.textContent])")
        assert len(drawn) == 4 and not any(before for before, _ in drawn), drawn
        played = status()['game']
        if not (played['installed'] or played.get('rotation') or played.get('switchedOff')):
            assert drawn[3][1] == "Nothing of the editor's", drawn
        # the "Starting XCOM …" message closes itself after 12 s (× closes it sooner; banner() above clicks it)
        page.wait_for_selector('#projectBanner', state='hidden', timeout=16000)
        now = status()['game']
        assert now['lastPlay']['map'] == page.evaluate('viewer.mapId') and now['installed'] == [] and now['playFile'], now
    assert undo_everything().startswith('Taken out of the game')
    assert status()['game']['anything'] is False
    menu()
    page.wait_for_function("document.querySelectorAll('#installInfo dd')[3].textContent.startsWith(\"Nothing of the editor's\")")
    # Game maps (the Game menu): with nothing of the editor's in the game, Undo everything is greyed out
    page.locator('#projectMaps').click()
    page.wait_for_function("document.querySelector('#gameChanges').textContent.includes('No record changes')")
    page.locator('#gameBulk summary').click()
    assert page.locator('#gameMapsUndoAll').is_disabled()
    page.locator('#gameMapsDone').click()
    if project_id:
        page.goto(project_url(page, project_id))
        page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id",
                               arg=project_id, timeout=120000)
        build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", project_id)
        assert build['package'] and build['package']['revision'] == page.evaluate('viewer.project().revision'), \
            'the project\'s build is not of its saved revision: Play would build it'
        menu()
        assert 'or to play its last build as it is' in page.locator('#projectPlay').get_attribute('title')
        page.locator('#projectPlay').click()
        # Build's panel opens for it: Build and play (Bake the lighting off), or, the default here since the last
        # build is of what is on screen, Play last build
        page.wait_for_selector('#buildOptions:not([hidden])')
        assert page.locator('#buildOptionsTitle').inner_text().startswith('Play ')
        assert not page.locator('#buildBake').is_checked()
        assert page.locator('#buildOptionsOk').inner_text() == 'Build and play'
        assert page.locator('#buildOptionsLast').is_visible()
        page.wait_for_function("document.activeElement?.id === 'buildOptionsLast'")
        assert page.locator('#buildOptionsOk').is_hidden()
        page.locator('#buildRebuildToggle').click()
        page.wait_for_selector('#buildOptionsOk.primary')
        assert page.locator('#buildOptionsLast').is_hidden()
        page.locator('#buildRebuildToggle').press('Enter')
        page.wait_for_selector('#buildOptionsLast.primary')
        page.locator('#buildOptionsLast').focus()
        page.keyboard.press('Enter')
        assert banner('Starting XCOM').count('revision') == 1
        assert page.locator('#buildModal').is_hidden()
        installed, = status()['game']['installed']
        assert installed['map'] == build['package']['folder'].split('\\')[-1] and installed['project']['id'] == project_id, installed
        # the Game menu's Installs, drawn from the play's answer: its row names the build at once, the menu not opened
        row = page.evaluate("document.querySelectorAll('#installInfo dd')[3].textContent")
        assert row.endswith(f"({installed['map']})" + (', lighting not baked' if installed.get('quick') else '')), row
        menu()
        if screenshot: page.locator('#playMenu').screenshot(path=str(screenshot.with_stem(screenshot.stem + '-play-project')))
        assert '1 map record' in undo_everything()
        # a finished build's window offers Play in game: a quick build (Ctrl+B, Bake the lighting off), then played
        # from the window, the outcome shown in it
        page.keyboard.press('Control+b')
        page.wait_for_selector('#buildOptions:not([hidden])')
        assert not page.locator('#buildBake').is_checked()
        page.wait_for_function("document.activeElement?.id === 'buildOptionsOk'")
        page.keyboard.press('Enter')
        page.locator('#buildModal').wait_for(state='visible')
        assert page.locator('#buildPlay').is_hidden()
        page.locator('#buildPlay').wait_for(state='visible', timeout=300000)
        page.wait_for_function("!document.querySelector('#buildPlay').disabled")
        assert 'Nothing installed. Play in game' in page.locator('#buildNote').inner_text()
        assert 'without starting XCOM' in page.locator('#buildNote').inner_text()
        assert page.locator('#buildPlay').get_attribute('title').startswith('Install this build in ')
        if screenshot: page.locator('#buildModal .buildbox').screenshot(path=str(screenshot.with_stem(screenshot.stem + '-play-built')))
        page.locator('#buildPlay').click()
        page.wait_for_function("document.querySelector('#buildResult .install.done')?.textContent.startsWith('Starting XCOM')", timeout=60000)
        assert page.locator('#buildPlay').is_enabled() and page.locator('#buildModal').is_visible()
        installed, = status()['game']['installed']
        assert installed['project']['id'] == project_id and installed.get('quick'), installed
        # (the Installs row drawn from that play's answer too)
        row = page.evaluate("document.querySelectorAll('#installInfo dd')[3].textContent")
        assert row.endswith(f"({installed['map']}), lighting not baked"), row
        page.locator('#buildClose').click()
        assert '1 map record' in undo_everything()
    page.close()
    assert not errors, errors


def check_squad_run(ctx):
    """The squad check; with --squad (the server's --squad a scratch file) it saves too and puts the squad back."""
    check_squad(ctx.page, saves=ctx.args.squad)
    # (with --squad its save from elsewhere is refused on purpose: the 409 the page logs is the check's own)
    if ctx.args.squad:
        ctx.errors.difference_update({e for e in ctx.errors if '409' in e and ('/squad.json' in e or e.startswith('Failed to load resource'))})
