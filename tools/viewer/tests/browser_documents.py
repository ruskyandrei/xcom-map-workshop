"""Browser checks of the project and prefab documents across pages (review findings 3, 4, 7 and 10): drafts kept for
recovery by the page session that owns them, Replace saving over the revision it showed and no other, a first-open
project link finishing as asked, and Build's status following the open project.

Only against test servers with scratch folders (they save projects and prefabs there):

    python -B tools/viewer/tests/browser_documents.py --url http://127.0.0.1:8795/ --screenshot <scratch>/documents.png
    [--cold-url http://127.0.0.1:8796/]      a server on the same projects folder and an empty scratch cache: the
                                             first-open check then really exports URB_Bar there (about a minute)

Run from browser_smoke.py too: --only documents (the warm checks).
"""
import argparse
import json
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_common import open_viewer, type_pose, type_project_name     # noqa: E402

MAP = 'URB_Bar'


def base(url):
    return url.split('?')[0]


def ready(page):
    page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=120000)


def drafts(page, project_id):
    """The project's drafts as the server lists them: (the newest's owner, how many)."""
    kept = page.evaluate("id => fetch(`/projects/${id}/recovery.json`).then(r => r.json())", project_id)
    return (None, 0) if kept is None else (kept['owner'], kept['others'] + 1)


def wait_drafts(page, project_id, want, owner=None):
    for _ in range(80):
        found = drafts(page, project_id)
        if found[1] == want and (owner is None or found[0] == owner): return found
        page.wait_for_timeout(250)
    raise AssertionError(f'drafts never became {want} (owner {owner}): {drafts(page, project_id)}')


def pieces(page):
    return page.evaluate("[...viewer.roots.keys()].filter(id => { const r = viewer.roots.get(id), o = r.userData.source;"
                         " return r.visible && !o.hidden && viewer.gizmo.linkedCount(id) === 0 && !viewer.recipeOf(id); })")


def edit(page, piece, field='posX', delta=96):
    page.evaluate('id => viewer.select(id)', piece)
    type_pose(page, field, delta)
    page.wait_for_function('viewer.project() ? viewer.project().dirty : viewer.changes().total > 0')


def save_new(page, name):
    """Ctrl+S on a page with no project: the Save dialog, a name, Enter; the project's id."""
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, name)
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    return page.evaluate('viewer.project().id')


def leave(page, discard=True):
    """Another map (the same one, no project): the leave question answered Discard when it asks."""
    old = page.url
    page.evaluate('m => void viewer.goTo({ map: m, project: null, scene: null })', MAP)
    if discard:
        page.locator('#leaveDiscard').click()
    page.wait_for_url(lambda u: str(u) != old, timeout=60000)
    ready(page)


def open_project(browser, url, project_id, errors, expected=()):
    page = open_viewer(browser, f'{base(url)}?map={MAP}&project={project_id}', errors, expected)
    page.wait_for_function('id => viewer.project()?.id === id', arg=project_id, timeout=120000)
    return page


def check_two_windows(browser, url):
    """Finding 3: two dirty pages keep a draft each; a clean third page's leaving deletes neither; a save and a discard
    delete their own page's only, in either order; a draft kept after another page saved is stale and said so; a
    draft restored in another page becomes that page's; a failed draft write is said, and reopening offers the draft
    kept before it."""
    errors = []
    a = open_viewer(browser, f'{base(url)}?map={MAP}', errors)
    visible = pieces(a)
    edit(a, visible[5])
    project_id = save_new(a, f'Two windows {time.time_ns()}')
    b = open_project(browser, url, project_id, errors, expected=(409,))
    c = open_project(browser, url, project_id, errors)
    session = {p: p.evaluate('viewer.session') for p in (a, b, c)}
    assert len(set(session.values())) == 3, session
    # two dirty pages: a draft each
    edit(a, visible[6])
    wait_drafts(a, project_id, 1, session[a])
    edit(b, visible[7])
    wait_drafts(a, project_id, 2, session[b])
    # a clean third page leaves: both stay
    leave(c, discard=False)
    assert drafts(a, project_id) == (session[b], 2)
    c.close()
    # A saves: its draft goes, B's stays
    a.keyboard.press('Control+s')
    a.wait_for_function('viewer.project()?.revision === 2 && !viewer.project().dirty')
    wait_drafts(a, project_id, 1, session[b])
    # B's next draft is kept against revision 1, now stale: kept, and said once
    edit(b, visible[8])
    b.wait_for_function("document.querySelector('#projectBanner').textContent.includes('saved elsewhere since this page opened it')")
    kept = b.evaluate("id => fetch(`/projects/${id}/recovery.json`).then(r => r.json())", project_id)
    assert (kept['owner'], kept['baseRevision']) == (session[b], 1), kept
    # B discards: its draft goes
    leave(b)
    wait_drafts(a, project_id, 0)
    b.close()
    # the other order: B (fresh, at revision 2) saves first, A discards after
    b = open_project(browser, url, project_id, errors)
    session[b] = b.evaluate('viewer.session')
    edit(a, visible[9])
    wait_drafts(a, project_id, 1, session[a])
    edit(b, visible[10])
    wait_drafts(a, project_id, 2, session[b])
    b.keyboard.press('Control+s')
    b.wait_for_function('viewer.project()?.revision === 3 && !viewer.project().dirty')
    wait_drafts(a, project_id, 1, session[a])
    leave(a)
    wait_drafts(b, project_id, 0)
    a.close()
    # a lost tab's draft, restored in another page: that page's own now, the lost one's gone
    edit(b, visible[11])
    wait_drafts(b, project_id, 1, session[b])
    lost = b.evaluate('viewer.projectState()')
    b.close()
    d = open_project(browser, url, project_id, errors)
    assert 'were kept' in d.locator('#projectBanner').inner_text()
    d.locator('#projectBanner button', has_text='Restore them').click()
    d.wait_for_function('s => viewer.projectState() === s', arg=lost)
    wait_drafts(d, project_id, 1, d.evaluate('viewer.session'))
    d.keyboard.press('Control+s')
    d.wait_for_function('viewer.project()?.revision === 4 && !viewer.project().dirty')
    wait_drafts(d, project_id, 0)
    # a draft write that fails is said; reopening offers the draft kept before it
    edit(d, visible[12])
    wait_drafts(d, project_id, 1, d.evaluate('viewer.session'))
    first = d.evaluate('viewer.projectState()')
    route = f'**/projects/{project_id}/recovery.json'
    d.route(route, lambda r: r.fulfill(status=500, json=dict(error='Simulated full disk')) if r.request.method == 'PUT' else r.continue_())
    edit(d, visible[13])
    d.wait_for_function("document.querySelector('#projectBanner').textContent.includes('could not be kept for recovery')")
    assert 'Simulated full disk' in d.locator('#projectBanner').inner_text()
    d.unroute(route)
    d.close()
    e = open_project(browser, url, project_id, errors)
    e.locator('#projectBanner button', has_text='Restore them').click()
    e.wait_for_function('s => viewer.projectState() === s', arg=first)
    leave(e)
    wait_drafts(e, project_id, 0)
    e.close()
    errors = [x for x in errors if 'Simulated full disk' not in x and 'status of 500' not in x]
    assert not errors, errors
    return dict(project=project_id, pages=5)


def check_replace_confirmed(browser, url):
    """Finding 4: Replace saves over the revision the question showed. One saved since is asked about again, with its
    revision now, and keeps its changes until the new choice; then Replace saves over that one. The same for a prefab
    file imported over one of the library's."""
    errors = []
    a = open_viewer(browser, f'{base(url)}?map={MAP}', errors)
    visible = pieces(a)
    edit(a, visible[3])
    name = f'Replace target {time.time_ns()}'
    target = save_new(a, name)
    a.close()
    # a page with edits of its own, saving as the target's name: the question shows revision 1
    p = open_viewer(browser, f'{base(url)}?map={MAP}', errors)
    edit(p, visible[4], 'posY', -96)
    mine = p.evaluate('viewer.projectState()')
    p.locator('#projectButton').click(); p.locator('#projectSaveAs').click()
    p.wait_for_selector('#fileDialog:not([hidden]) .filerow')
    type_project_name(p, name)
    p.locator('#fileName').press('Enter')
    assert 'revision 1' in p.locator('#fileConfirm').inner_text()
    # meanwhile another page saves the target again
    other = open_project(browser, url, target, errors)
    other.evaluate('id => viewer.select(id)', visible[15]); other.keyboard.press('Delete')
    other.keyboard.press('Control+s')
    other.wait_for_function('viewer.project()?.revision === 2')
    theirs = other.evaluate('viewer.projectState()')
    other.close()
    # Replace: asked again, revision 2 shown, nothing saved over it
    p.locator('#fileConfirm button.primary').click()
    p.wait_for_function("document.querySelector('#fileConfirm').textContent.includes('saved again meanwhile')")
    assert 'revision 2' in p.locator('#fileConfirm').inner_text() and p.locator('#fileDialog').is_visible()
    saved = p.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json())", target)
    assert saved['revision'] == 2 and len(saved['overrides']) == 2, saved['overrides']
    # Don't replace leaves it; asked again and confirmed, revision 2 is replaced
    p.locator('#fileConfirm button', has_text="Don't replace").click()
    assert p.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json()).then(d => d.revision)", target) == 2
    p.locator('#fileName').press('Enter')
    assert 'revision 2' in p.locator('#fileConfirm').inner_text()
    p.locator('#fileConfirm button.primary').click()
    p.wait_for_function('id => viewer.project()?.id === id && viewer.project().revision === 3 && !viewer.project().dirty', arg=target)
    assert p.evaluate('viewer.projectState()') == mine and mine != theirs
    p.close()
    # a prefab file over one of the library's: Replace replaces the revision it showed
    q = open_viewer(browser, f'{base(url)}?map={MAP}', errors, expected=(409,))
    doc = q.evaluate('''async () => {
      const { newPrefab } = await import('/prefabs.js');
      const id = crypto.randomUUID();
      const doc = newPrefab(id, 'Imported twice ' + Date.now(), { tiles: [1, 1], groups: [], donors: [], pieces: [],
        buildings: [{ id: 'b1', name: 'Box', kind: 'building', floors: [{ boxes: [[0, 0, 0, 96, 96, 192]] }] }] });
      await viewer.prefabApi.importFile(doc);
      return doc;
    }''')
    q.evaluate('viewer.showOpen("prefabs")')       # (the library's files: the Open window's Prefabs side)
    q.wait_for_selector('#openPrefabDialog:not([hidden])')
    path = Path(__file__).resolve().parents[3] / '.scratch' / 'imported-twice.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(doc, name=doc['name'] + ' (theirs)')), encoding='utf8', newline='\n')
    q.locator('#openPrefabFile').set_input_files(str(path))
    q.locator('#openPrefabNote', has_text='(revision 1)').wait_for()
    # saved again meanwhile (another page renames it)
    q.evaluate("async id => { const d = await viewer.prefabApi.load(id); await viewer.prefabApi.save(id, { ...d, name: d.name + ' (renamed)' }, d.revision); }", doc['id'])
    q.locator('#openPrefabNote button', has_text='Replace it').click()
    q.locator('#openPrefabNote', has_text='saved again meanwhile').wait_for()
    assert '(revision 2)' in q.locator('#openPrefabNote').inner_text()
    assert q.evaluate("id => viewer.prefabApi.load(id).then(d => d.name)", doc['id']).endswith('(renamed)')
    q.locator('#openPrefabNote button', has_text='Replace it').click()
    q.wait_for_function("id => viewer.prefabApi.load(id).then(d => d.revision === 3 && d.name.endsWith('(theirs)'))", arg=doc['id'])
    q.close()
    assert not errors, errors
    return dict(project=target, prefab=doc['id'])


def check_failed_save_waits(browser, url):
    """Finding 34: a map change that waits for a project's first save waits on through a failed save: the next save
    that succeeds goes on to it."""
    errors = []
    p = open_viewer(browser, f'{base(url)}?map={MAP}', errors, expected=(500,))
    edit(p, pieces(p)[2])
    p.evaluate('void viewer.goTo({ prefab: "new" })')
    p.locator('#leaveSave').click()
    p.locator('#fileDialog').wait_for(state='visible')
    # the save refused as its map name was taken meanwhile (the dialog stays open with the name it would get now)
    route = '**/projects/*/project.json'

    def taken(r):
        if r.request.method != 'PUT': r.continue_(); return
        output = json.loads(r.request.post_data)['document']['output']
        r.fulfill(status=409, json=dict(error='Simulated: the map name was taken meanwhile',
                                        proposal=dict(output=output, reason='the name as typed', limit=24)))
    p.route(route, taken)
    type_project_name(p, f'Waiting change {time.time_ns()}')
    p.locator('#fileName').press('Enter')
    p.locator('#fileMessage', has_text='Simulated: the map name was taken').wait_for()
    assert p.locator('#fileDialog').is_visible() and 'map=' in p.url
    p.unroute(route)
    p.locator('#fileOk').click()
    p.wait_for_url('**/?prefab=new', timeout=60000)
    ready(p)
    p.close()
    errors = [x for x in errors if 'status of 409' not in x]
    assert not errors, errors
    return dict(waited=True)


def check_build_binding(browser, url):
    """Finding 10: a project's build status is its own. A copy saved from a project with a package of revision 1 is at
    revision 1 too, and shows no package: the one saved from's is not taken for its own."""
    errors = []
    a = open_viewer(browser, f'{base(url)}?map={MAP}', errors)
    visible = pieces(a)
    edit(a, visible[2])
    first = save_new(a, f'Build binding {time.time_ns()}')
    # the first project's last package, of its revision 1, as the server would say it (nothing is built here)
    package = dict(folder='<builds>/BuildBinding', buildId='BuildBinding-1', builtAt='2026-11-20T10:00:00', seconds=5,
                   quick=True, times=dict(quick=5), foreignPieces=0, foreignEffects=0, donors=[], revision=1, files=[])

    def status(route):
        answer = route.fetch(); body = answer.json(); body['package'] = package
        route.fulfill(response=answer, json=body)
    a.route(f'**/projects/{first}/build.json', status)
    a.reload(); ready(a)
    a.wait_for_function("id => viewer.lastBuild()?.project === id && viewer.lastBuild().package?.revision === 1", arg=first)
    a.locator('#projectButton').click(); a.locator('#projectSaveAs').click()
    a.wait_for_selector('#fileDialog:not([hidden]) .filerow')
    type_project_name(a, f'Build binding copy {time.time_ns()}')
    a.locator('#fileName').press('Enter')
    a.wait_for_function('id => viewer.project()?.id !== id && viewer.project().revision === 1', arg=first)
    copy = a.evaluate('viewer.project().id')
    a.wait_for_function("id => viewer.lastBuild()?.project === id", arg=copy)
    status = a.evaluate('viewer.lastBuild()')
    assert not status.get('package'), status
    a.close()
    assert not errors, errors
    return dict(first=first, copy=copy)


def check_first_open(browser, url, project_id=None, cold_url=None):
    """Finding 7: a project link opened on a map not prepared yet opens the project once the map is (its mission
    too); an export that fails and is tried again opens it too; a map chosen by hand meanwhile opens that map alone.
    Warm: the server's map list is answered as if URB_Bar were not prepared, and its export stood in for. Cold (with
    cold_url, a server on the same projects folder and an empty scratch cache): URB_Bar really exported."""
    errors = []
    page = open_viewer(browser, f'{base(url)}?map={MAP}', errors)
    if project_id is None:
        edit(page, pieces(page)[1])
        project_id = save_new(page, f'First open {time.time_ns()}')
    state = page.evaluate('viewer.projectState()')
    missions = page.evaluate('viewer.data.missions?.length ?? 0')
    mission = '1' if missions > 1 else '0'
    page.close()
    result = dict(project=project_id, mission=mission)

    def unprepared(page, fail_first=False):
        stage = dict(asked=0, posted=0, done=False)

        def maps(route):
            answer = route.fetch(); body = answer.json()
            if not stage['done']:
                for m in body['maps']:
                    if m['id'] == MAP: m['ready'] = False
            route.fulfill(response=answer, json=body)

        def export(route):
            stage['posted'] += 1
            if fail_first and stage['posted'] == 1: route.fulfill(status=500, json=dict(error='Simulated export failure'))
            else: route.fulfill(json=dict(state='running'))

        def export_status(route):
            stage['asked'] += 1
            if stage['asked'] < 2: route.fulfill(json=dict(state='running', progress=dict(fraction=0.5, what='its pieces', done=1, total=2)))
            else: stage['done'] = True; route.fulfill(json=dict(state='ready'))
        page.route('**/maps.json', maps)
        page.route(f'**/maps/{MAP}/export', export)
        page.route(f'**/maps/{MAP}/export.json', export_status)
        return stage

    def fresh():
        p = browser.new_page(viewport=dict(width=1600, height=1000), device_scale_factor=1)
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'status of 500' not in m.text else None)
        p.on('dialog', lambda d: d.accept())
        return p

    link = f'?map={MAP}&project={project_id}&mission={mission}'
    # warm: prepared (stood in for), then the project opens with its mission
    p = fresh(); unprepared(p)
    p.goto(base(url) + link)
    p.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id",
                        arg=project_id, timeout=120000)
    assert f'project={project_id}' in p.url and f'mission={mission}' in p.url, p.url
    assert p.evaluate('viewer.projectState()') == state
    p.close()
    # an export that fails, then tried again
    p = fresh(); unprepared(p, fail_first=True)
    p.goto(base(url) + link)
    p.locator('#mapMessage', has_text='could not be prepared').wait_for(timeout=60000)
    p.locator('#mapOk').click()
    p.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id",
                        arg=project_id, timeout=120000)
    assert f'mission={mission}' in p.url, p.url
    p.close()
    # another map chosen by hand while it prepares: that map, without the project
    p = fresh(); stage = unprepared(p)
    stage['asked'] = -1000        # (it stays preparing)
    p.goto(base(url) + link)
    p.locator('#mapMessage', has_text='Preparing').wait_for(timeout=60000)
    other = p.evaluate("[...document.querySelectorAll('.maprow')].find(r => r.dataset.id !== 'URB_Bar' && !r.dataset.id.startsWith('prefab:')"
                       " && r.querySelector('.mstate.ready, .mstate.checked'))?.dataset.id")
    assert other, 'no other prepared map to choose'
    p.locator(f'.maprow[data-id="{other}"]').first.dblclick()
    p.wait_for_url(lambda u: f'map={other}' in str(u), timeout=60000)
    ready(p)
    assert p.evaluate('viewer.project()') is None and 'project=' not in p.url, p.url
    result['otherMap'] = other
    p.close()
    if cold_url:
        # cold: the map really exported into the cold server's scratch cache, then the project opens there
        p = fresh()
        started = time.monotonic()
        p.goto(base(cold_url) + link)
        p.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id",
                            arg=project_id, timeout=600000)
        assert f'mission={mission}' in p.url, p.url
        assert p.evaluate('viewer.projectState()') == state
        result['coldSeconds'] = round(time.monotonic() - started)
        p.close()
    assert not errors, errors
    return result


def check_live_matches(page):
    """Typing only filters. Arrows and clicks select and frame actors without closing the list."""
    def view():
        return page.evaluate('[viewer.gizmo.active, viewer.controls.target.toArray()]')

    def same_view(expected):
        # OrbitControls can change the last floating-point bit of a framed target on the next draw.
        actual = view()
        assert actual[0] == expected[0], (actual, expected)
        assert all(abs(a - b) < 1e-9 for a, b in zip(actual[1], expected[1])), (actual, expected)

    page.keyboard.press('Control+f')
    query = page.locator('#actorQuery')
    results = page.locator('#actorResults')
    rows = results.get_by_role('option')
    before = view()
    query.fill('  x ')
    assert results.is_hidden() and page.is_hidden('#actorMiss') and rows.count() == 0
    query.fill('xc')
    count = int(page.locator('#actorCount').inner_text().split()[0])
    assert count > 50 and 0 < rows.count() < count
    assert query.get_attribute('aria-expanded') == 'true'
    same_view(before)
    assert results.bounding_box()['y'] >= query.bounding_box()['y'] + query.bounding_box()['height']
    assert results.bounding_box()['y'] + results.bounding_box()['height'] <= page.viewport_size['height']
    query.press('ArrowUp')
    assert rows.last.get_attribute('aria-posinset') == str(count)
    assert rows.last.get_attribute('aria-selected') == 'true'
    offset = results.evaluate('el => el.scrollTop')
    assert offset > 0
    rows.nth(-2).click()
    assert results.is_visible() and results.evaluate('el => el.scrollTop') == offset
    assert rows.nth(-2).get_attribute('aria-selected') == 'true'
    assert query.input_value() == 'xc' and page.locator('#actorQuery:focus').count()
    before = view()
    query.fill('NoSuchActor_999')
    assert page.is_visible('#actorMiss') and results.is_hidden() and rows.count() == 0
    query.fill('l')
    assert page.is_hidden('#actorMiss') and results.is_hidden()
    query.press('a')
    assert results.is_visible()
    query.fill('ladder')
    assert rows.count() >= 2
    same_view(before)
    clicked = []
    for index in (0, 1):
        row = rows.nth(index)
        actor = row.locator('small').inner_text().split(' · ')[0]
        row.click()
        assert query.input_value() == 'ladder' and results.is_visible()
        assert row.get_attribute('aria-selected') == 'true' and query.get_attribute('aria-activedescendant') == row.get_attribute('id')
        assert page.evaluate("viewer.roots.get(viewer.gizmo.active).userData.source.actor.split('.').at(-1)") == actor
        clicked.append(view())
    assert clicked[1][1] != before[1] and clicked[0][1] != clicked[1][1]
    for key, index in (('ArrowUp', 0), ('ArrowDown', 1)):
        page.keyboard.press(key)
        assert results.is_visible() and page.locator('#actorQuery:focus').count()
        assert rows.nth(index).get_attribute('aria-selected') == 'true'
        same_view(clicked[index])
    page.click('#selected')
    assert page.is_hidden('#actorSearch') and not rows.count()
    page.keyboard.press('Control+f')
    assert query.input_value() == 'ladder' and results.is_visible()
    query.press('ArrowDown')
    active = query.get_attribute('aria-activedescendant')
    expected = page.locator('#' + active + ' small').inner_text().split(' · ')[0]
    query.press('Enter')
    assert page.evaluate("viewer.roots.get(viewer.gizmo.active).userData.source.actor.split('.').at(-1)") == expected


def check_mesh_search(browser, url, page, errors):
    """Find the same mesh by its displayed name and exact identifier in a map and a saved prefab."""
    def find(p, query, keyboard=False):
        p.keyboard.press('Control+f')
        field = p.locator('#actorQuery')
        field.fill(query)
        option = p.locator('#actorResults').get_by_role('option').first
        assert option.locator('strong').inner_text() == 'Dumpster A', query
        if keyboard:
            assert field.get_attribute('aria-activedescendant') == option.get_attribute('id')
            field.press('Enter')
        else:
            active = p.evaluate('viewer.gizmo.active')
            option.hover()
            assert option.get_attribute('title').splitlines()[0] == 'Dumpster_A'
            assert p.evaluate('viewer.gizmo.active') == active
            option.click()
            assert p.is_visible('#actorSearch') and option.get_attribute('aria-selected') == 'true', query
            field.press('Escape')
        assert p.is_hidden('#actorSearch'), query
        heading = p.locator('#details h2')
        assert heading.inner_text() == 'Dumpster A'
        assert heading.get_attribute('title') == 'Dumpster_A'
        return p.evaluate('viewer.gizmo.active')

    assert find(page, 'Dumpster A') == find(page, 'dUmPsTeR_a', keyboard=True)
    assert 'dumpster' not in page.evaluate('viewer.roots.get(viewer.gizmo.active).userData.source.actor').lower()
    prefab = page.evaluate("name => viewer.savePrefab(name)", f'Mesh lookup {time.time_ns()}')
    assert page.evaluate('viewer.changes().total') == 0
    builder = open_viewer(browser, base(url) + '?prefab=' + prefab['id'], errors)
    selected = find(builder, 'umpste')
    assert find(builder, 'Dumpster_A') == find(builder, 'Dumpster A', keyboard=True) == selected
    assert builder.evaluate('!viewer.dirty()')
    builder.close()


def check_normal_switches(page, lights, boxes, effects):
    """Check the controls and what the scene shows, even before opening the Views list."""
    switches = ['#normalLights', '#boxesToggle', '#normalEffects']
    assert [page.is_checked(s) for s in switches] == [lights, boxes, effects]
    assert page.evaluate('[viewer.normalLights(), viewer.boxesShown(), viewer.normalEffects()]') == [lights, boxes, effects]
    assert page.evaluate('viewer.lightsShown()') == lights


def check_find_defaults(browser, url):
    """Search and the finished log frame real actors. Preferences stay in this browser context."""
    errors = []
    page = open_viewer(browser, base(url) + '?map=URB_Bar', errors)
    piece = pieces(page)[0]
    actor = page.evaluate('id => viewer.roots.get(id).userData.source.actor', piece)
    short = actor.split('.')[-1]
    target = page.evaluate('viewer.controls.target.toArray()')
    assert not page.locator('#mapMenu #actorQuery').count()
    assert page.locator('#rail #findButton use').get_attribute('href') == '#i-search'
    for width, height in ((1280, 760), (1024, 640), (800, 560)):
        page.set_viewport_size(dict(width=width, height=height))
        if width == 1280:
            page.click('#findButton')
        else:
            page.keyboard.press('Control+f')
        assert page.locator('#actorQuery:focus').count()
        assert page.get_attribute('#findButton', 'aria-expanded') == 'true'
        assert page.eval_on_selector('#findActor', 'e => e.scrollWidth <= e.clientWidth')
        for selector in ('#findButton', '#actorSearch'):
            rect = page.locator(selector).bounding_box()
            assert rect['y'] + rect['height'] <= height and rect['x'] + rect['width'] <= width, rect
        page.fill('#actorQuery', 'NoSuchActor_999')
        page.press('#actorQuery', 'Enter')
        assert page.is_visible('#actorMiss')
        page.fill('#actorQuery', short.lower() if width == 1280 else actor)
        page.press('#actorQuery', 'Enter')
        assert page.is_hidden('#actorSearch') and page.get_attribute('#findButton', 'aria-expanded') == 'false'
        assert page.evaluate('viewer.roots.get(viewer.gizmo.active).userData.source.actor') == actor
    assert page.evaluate('viewer.controls.target.toArray()') != target
    check_live_matches(page)
    check_mesh_search(browser, url, page, errors)
    page.keyboard.press('Control+f')
    page.fill('#actorQuery', 'ladder')
    page.keyboard.press('Enter')
    first = page.evaluate('viewer.gizmo.active')
    page.keyboard.press('Control+f')
    assert page.eval_on_selector('#actorQuery', "e => e.value === 'ladder' && e.selectionStart === 0 && e.selectionEnd === 6")
    page.click('#findActor button')
    second = page.evaluate('viewer.gizmo.active')
    assert first and second and first != second
    page.keyboard.press('Control+f')
    page.keyboard.press('Escape')
    assert page.is_hidden('#actorSearch') and page.locator('#findButton:focus').count()
    assert page.evaluate('viewer.gizmo.active') == second
    page.click('#mapButton')
    page.click('#openMaps')
    page.wait_for_selector('#mapDialog')
    page.keyboard.press('Control+f')
    assert page.locator('#mapSearch:focus').count() and page.is_hidden('#actorSearch')
    page.keyboard.press('Escape')
    page.wait_for_selector('#mapDialog', state='hidden')
    assert page.evaluate('viewer.changes().total') == 0
    page.set_viewport_size(dict(width=1280, height=800))
    check_normal_switches(page, False, False, False)
    page.click('#viewsButton')
    page.check('#normalLights')
    page.check('#normalSpawns')
    page.uncheck('#normalZones')
    page.click('#settingsButton')
    assert not page.is_checked('#keepView') and not page.is_checked('#saveDefault')
    page.check('#keepView')
    page.check('#saveDefault')
    page.click('#settingsButton')
    # Lights was already on at opt-in. The other two change afterwards.
    page.click('#viewsButton')
    page.check('#boxesToggle')
    page.check('#normalEffects')
    page.click('#editSnap')
    page.click('#scenery [data-value="interior"]')
    page.click('#lighting [data-value="game"]')
    page.reload()
    ready(page)
    assert page.evaluate('viewer.gizmo.snap') == 'fine'
    assert page.eval_on_selector('#lighting', 'e => e.value') == 'game'
    assert page.eval_on_selector('#scenery', 'e => e.value') == 'interior'
    check_normal_switches(page, True, True, True)
    assert page.evaluate('viewer.effectMarkers().length > 0 && [...viewer.volumeRoots.values()].some(r => r.visible)')
    assert page.evaluate('[...viewer.lightRoots.values()].some(r => r.visible && r.parent.visible)')
    assert page.evaluate('viewer.changes().total') == 0
    page.click('#projectPlay')
    page.wait_for_selector('#buildSaving')
    assert page.is_checked('#buildSaving')
    page.click('#buildOptionsCancel')
    # Same browser, another document. Only the switch changes the default, even if a paste shows lights.
    map_url = page.url
    page.goto(base(url) + '?prefab=new')
    ready(page)
    check_normal_switches(page, True, True, True)
    page.click('#viewsButton')
    page.uncheck('#normalLights')
    page.evaluate('viewer.setNormalLights(true)')
    page.reload()
    ready(page)
    check_normal_switches(page, False, True, True)
    page.click('#settingsButton')
    page.uncheck('#keepView')
    page.uncheck('#saveDefault')
    page.goto(map_url)
    ready(page)
    assert page.evaluate('viewer.gizmo.snap') == 'off'
    assert page.eval_on_selector('#lighting', 'e => e.value') == 'neutral'
    check_normal_switches(page, False, False, False)
    assert page.is_checked('#normalSpawns') and not page.is_checked('#normalZones')
    page.click('#projectPlay')
    page.wait_for_selector('#buildSaving')
    assert not page.is_checked('#buildSaving')
    page.click('#buildOptionsCancel')
    edit(page, pieces(page)[2])
    pid = save_new(page, f'Actor lookup {time.time_ns()}')
    job = dict(project=pid, name='Actor lookup', attempt='a1', startedAt='2026-12-15T01:00:00',
               quick=True, revision=1, lines=['warning: ' + short + ' has no collision'])
    page.route(f'**/projects/{pid}/build', lambda route: route.fulfill(status=202, json=dict(state='running', job=job)))
    page.route(f'**/projects/{pid}/build.json', lambda route: route.fulfill(json=dict(state='failed', job=job)))
    page.click('#projectBuild')
    page.click('#buildOptionsOk')
    page.locator('#buildLog button', has_text=short).click(timeout=12000)
    assert page.is_hidden('#buildModal')
    assert page.evaluate('viewer.roots.get(viewer.gizmo.active).userData.source.actor') == actor
    page.close()
    page = open_viewer(browser, base(url) + '?prefab=new', errors)
    page.evaluate("""async () => {
      const doc = viewer.builderDocument();
      doc.pieces = [{actor:'TheWorld.PersistentLevel.PointLight_copy40',template:{kind:'point',version:1},
        light:structuredClone(viewer.families().lightRecipes.point.values),location:[0,0,160],rotation:[0,0,0]}];
      await viewer.applyPrefabDocument(doc);
    }""")
    before = page.evaluate('viewer.builderRecords()')
    page.keyboard.press('Control+f')
    assert page.locator('#actorQuery:focus').count()
    page.fill('#actorQuery', 'PointLight_copy40')
    page.keyboard.press('ArrowDown')
    assert page.is_visible('#actorResults') and page.evaluate('!!viewer.gizmo.active')
    page.locator('#actorResults').get_by_role('option', name='PointLight_copy40').click()
    assert page.is_visible('#actorSearch') and page.evaluate('!!viewer.gizmo.active')
    page.click('#mapButton')
    assert page.is_hidden('#actorSearch') and page.is_visible('#mapMenu')
    assert page.evaluate('viewer.builderRecords()') == before
    page.close()
    assert not errors, errors
    return dict(actor=short)


def check_manager_selection(browser, url):
    """Exercise folder, search and batch scopes. Intercept the export before it reaches the server."""
    errors, requests = [], []
    page = open_viewer(browser, base(url) + '?map=' + MAP, errors)
    projects = [dict(id=str(i), name=f'Map {i}', map=MAP, revision=1, folder='City' if i < 4 else '',
                     build=dict(revision=1, independent=i == 0, pairedCouncil=i == 4, imported=i == 5))
                for i in range(8)]
    projects[3]['build'] = None
    projects[6]['building'] = True
    projects[7]['build']['editorVersion'] = '1'
    record = dict(folder='Older', name='Older', version=1, maps=[dict(project='0', mode='replace')])
    page.route('**/manager.json', lambda route: route.fulfill(json=dict(
        folders=['City'], projects=projects, editorVersion='2', install=dict(ready=False, why='Missing target'))))
    page.route('**/manager/packs.json', lambda route: route.fulfill(json=dict(packs=[record])))

    def intercept(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json=dict(name='Block', packed=projects[:3], notes=[], skipped=[], folder='Block',
                               version=1, size=64, zip='Block.zip'))

    page.route('**/manager/pack', intercept)
    find = page.locator
    try:
        page.click('#projectButton')
        page.click('#projectManage')
        city = '#managerList [data-folder="City"]'
        page.click(city + ' .foldertoggle')
        page.click('#managerShow [data-show=ready]')
        page.click(city + ' input')
        assert find(city + ' input').evaluate('e => document.activeElement === e')
        assert '3 of 3 matches selected' in find(city).inner_text()
        assert find('#managerCount').inner_text() == '3 selected · 3 hidden'
        whole = find(city + ' .folderwhole')
        assert whole.inner_text() == 'Whole folder (4)'
        whole.press('Enter')
        assert find('#managerCount').inner_text() == '4 selected · 4 hidden'
        assert whole.inner_text() == 'Clear folder (4)'
        whole.click()
        assert find('#managerCount').inner_text() == '0 selected'
        find('#managerSearch').fill('Map 2')
        assert find('#managerList .mrow').count() == 1
        whole.click()
        assert find('#managerCount').inner_text() == '4 selected · 3 hidden'
        whole.click()
        find('#managerSearch').fill('')
        page.click(city + ' input')
        page.click('#managerShow [data-show=all]')
        assert find(city + ' input').evaluate('e => e.indeterminate')
        find('#managerAll').check()
        assert find('#managerCount').inner_text() == '7 selected · 3 hidden'
        find('#managerSearch').fill('City')
        assert find('#managerList .mrow').count() == 4
        find('#managerAll').check()
        find('#managerSearch').fill('')
        assert find(city + ' .foldertoggle').get_attribute('aria-expanded') == 'false'
        page.click('#managerForm [data-job=install]')
        assert find('#managerInstall').is_disabled() and 'Missing target' in find('#managerWhere').inner_text()
        find('#managerAllModes').select_option('replace')
        page.click('#managerForm [data-job=pack]')
        find('#managerPackName').fill('Block')
        for width, height in [(1280, 800), (800, 636), (1024, 768)]:
            page.set_viewport_size(dict(width=width, height=height))
            assert find('#managerPackName').input_value() == 'Block'
            assert find('#managerPack').inner_text() == 'Export map pack (6)'
            assert find('#managerCount').inner_text() == '8 selected · 4 hidden'
            assert '3 hidden · included' in find('.pmscope').inner_text()
            assert find('#managerPicked select').evaluate_all('rows => rows.every(e => e.value === "replace")')
            assert find('#managerPicked .pmfixed').count() == 3
        page.click('#managerPack')
        find('#managerMessage .pmresult').wait_for()
        assert requests[0]['modes'] == {'0': 'additional', '1': 'replace', '2': 'replace',
                                         '4': 'replace', '5': 'additional', '7': 'replace'}
        assert sorted(requests[0]['projects']) == sorted(requests[0]['modes'])
        find('#managerPackChoice').select_option('Older')
        assert find('#managerPack').is_disabled() and find('#managerPicked .pmwarn').is_visible()
        find('#managerPicked select').select_option('additional')
        assert find('#managerPack').is_enabled() and find('#managerPicked .pmfixed').is_visible()
        assert not errors, errors
        return len(projects)
    finally:
        page.close()


def check_pack_notes(browser, url):
    """A large export's notes stay available without covering the controls. No files are packed or installed."""
    errors = []
    page = open_viewer(browser, base(url) + '?map=' + MAP, errors)
    projects = [dict(id=str(i), name=f'Map {i}', map=MAP, revision=1, build=dict(revision=1)) for i in range(60)]
    notes = [f'Map{i}.upk is also in another pack. The game uses one of the two files.' for i in range(59)]
    notes[-1] += ' ' + 'long-folder-' * 20
    result = dict(name='Harbour', version=2, folder='Harbour', zip='Harbour v2.zip', size=1048576, mode='additional',
                  packed=projects[:-1], notes=notes, skipped=[dict(name='Map 59', error='Missing build')])
    page.route('**/manager.json', lambda route: route.fulfill(json=dict(projects=projects)))
    packs = [dict(name='Harbour', folder='Harbour', version=2, source='record',
                  maps=[dict(project=p['id']) for p in projects])]
    page.route('**/manager/packs.json', lambda route: route.fulfill(json=dict(packs=packs)))
    page.route('**/manager/pack', lambda route: route.fulfill(json=result))
    page.locator('#projectButton').click()
    page.locator('#projectManage').click()
    page.wait_for_selector('#managerList .mrow')
    page.locator('#managerAll').check()
    page.locator('#managerForm [data-job="pack"]').click()
    page.locator('#managerPackName').fill('Harbour')
    page.locator('#managerPack').click()
    msg = page.locator('#managerMessage')
    msg.get_by_role('button').wait_for()
    summary = msg.locator('summary')
    export = page.locator('#managerPack')
    choice = page.locator('#managerPackChoice')
    picked = page.locator('#managerPicked')

    def check_fit():
        problems = msg.evaluate("""m => {
          const box = e => e.getBoundingClientRect(), side = box(document.querySelector('#managerForm .mapfoot'));
          const b = box(document.querySelector('#managerPack')), notes = m.querySelector('.pmnotes');
          const list = box(document.querySelector('#managerList')), picked = document.querySelector('#managerPicked');
          const bottom = Math.min(innerHeight, side.bottom);
          return [
            b.top < side.top || b.bottom > bottom || b.left < side.left || b.right > Math.min(innerWidth, side.right)
              ? ['export', b.toJSON(), side.toJSON(), bottom] : null,
            list.bottom > box(m).top || list.height < 40 ? ['projects', list.toJSON()] : null,
            picked.clientHeight < 28 || picked.scrollHeight <= picked.clientHeight ? ['selected', picked.clientHeight] : null,
            m.scrollWidth > m.clientWidth || notes.scrollWidth > notes.clientWidth || notes.scrollHeight <= notes.clientHeight
              ? ['overflow'] : null
          ].filter(Boolean);
        }""")
        assert not problems, (page.viewport_size, choice.input_value(), problems)

    for width, height in [(1280, 800), (1024, 768), (800, 600)]:
        page.set_viewport_size(dict(width=width, height=height))
        for enlarged in (False, True):
            style = page.add_style_tag(content='.pmdialog, .pmdialog * { font-size: 14px !important }') if enlarged else None
            assert '59 notes' in msg.inner_text() and '1 left out' in msg.inner_text()
            assert notes[0] not in msg.inner_text()
            summary.press('Enter')
            text = msg.inner_text()
            assert all(note in text for note in [*notes, 'Map 59', 'Missing build', result['zip']])
            for value in ['Harbour', '']:
                choice.select_option(value)
                check_fit()
                picked.locator('li').last.scroll_into_view_if_needed()
                assert picked.evaluate('m => m.scrollTop > 0')
            msg.get_by_text(notes[-1], exact=True).scroll_into_view_if_needed()
            assert msg.locator('.pmnotes').evaluate('m => m.scrollTop > 0')
            summary.press('Space')
            assert notes[0] not in msg.inner_text()
            summary.click()
            page.locator('#managerPackName').fill('Harbour')
            page.locator('#managerProjectFiles').press('Tab')
            assert export.evaluate('b => document.activeElement === b')
            export.press('Tab')
            assert msg.get_by_role('button').evaluate('b => document.activeElement === b')
            check_fit()
            summary.click()
            if style:
                style.evaluate('s => s.remove()')
    # Leave room for both lists with a queue and folder warning present together.
    page.evaluate("""() => {
      const queue = document.querySelector('#managerQueue'), warning = document.querySelector('#managerFolderWarning');
      queue.hidden = warning.hidden = false;
      document.querySelector('#managerQueueTitle').textContent = 'Building 1 of 60';
      warning.textContent = 'Some folders could not be read.';
    }""")
    summary.click()
    export.scroll_into_view_if_needed()
    check_fit()
    msg.get_by_role('button').click(trial=True)
    result.update(version=3, notes=[], skipped=[], packed=projects)
    export.press('Enter')
    msg.get_by_text('Harbour v3', exact=False).wait_for()
    assert '60 maps' in msg.inner_text() and 'left out' not in msg.inner_text() and notes[0] not in msg.text_content()
    assert not msg.locator('details').evaluate('d => d.open')
    assert not errors, errors
    page.close()
    return len(notes)


CHECKS = {'two-windows': ('twoWindows', check_two_windows), 'replace': ('replace', check_replace_confirmed),
          'pack-notes': ('packNotes', check_pack_notes),
          'selection': ('selection', check_manager_selection),
          'waiting-save': ('waitingSave', check_failed_save_waits), 'build-binding': ('buildBinding', check_build_binding),
          'first-open': ('firstOpen', check_first_open)}


def check_all(browser, url, only=None):
    """The warm checks (browser_smoke.py --only documents)."""
    return {key: run(browser, url) for name, (key, run) in CHECKS.items() if only is None or name in only}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', required=True, help='a test server with scratch projects (never the main one, 8768)')
    ap.add_argument('--cold-url', help='a test server on the same projects folder with an empty scratch cache')
    ap.add_argument('--screenshot', type=Path, required=True)
    ap.add_argument('--only', help=', '.join(CHECKS) + ' (comma-separated)')
    args = ap.parse_args()
    assert ':8768' not in args.url, 'only against a test server'
    only = set(args.only.split(',')) if args.only else None
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        wanted = set(CHECKS) if only is None else only
        out = check_all(browser, args.url, wanted - {'first-open'})
        if 'first-open' in wanted: out['firstOpen'] = check_first_open(browser, args.url, cold_url=args.cold_url)
        page = browser.new_page(); page.goto(args.url); page.screenshot(path=str(args.screenshot)); browser.close()
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
