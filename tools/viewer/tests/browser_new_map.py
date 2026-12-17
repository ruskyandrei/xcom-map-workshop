"""New map and Map identity in a real page on a temporary project server, starting on Bar."""
from browser_common import RUN, open_viewer, save_dialog, wait_opened


def identity(page):
    return page.evaluate('viewer.editState().mapIdentity ?? null')


def saved(page, project_id):
    return page.evaluate("id => fetch('/projects/' + id + '/project.json').then(r => r.json())", project_id)


def settings(page):
    page.locator('#mapButton').click()
    page.locator('#mapSettingsOpen').click()
    if not page.locator('#mapIdentity').evaluate('fold => fold.open'):
        page.locator('#mapIdentity summary').click()
    page.wait_for_selector('#identityIndependent:visible')


def done(page):
    page.locator('#mapSettingsDone').click()
    page.wait_for_selector('#mapSettings', state='hidden')


def save_copy(page, name):
    current = page.evaluate('viewer.project()?.id ?? null')
    save_dialog(page, name)
    page.locator('#fileName').press('Enter')
    page.wait_for_function('old => viewer.project()?.revision === 1 && viewer.project().id !== old', arg=current)
    doc = page.evaluate('viewer.project().doc')
    assert doc['name'] == name and 'project=' + doc['id'] in page.url
    stored = saved(page, doc['id'])
    for key in ('name', 'source', 'output', 'mapIdentity', 'blankBase'):
        assert stored.get(key) == doc.get(key), key
    return stored


def reload_project(page, doc):
    page.reload()
    wait_opened(page, doc['id'])
    assert page.evaluate('viewer.project().doc') == doc
    assert not page.evaluate('viewer.project().dirty')
    assert identity(page) == doc['mapIdentity']


def ordinary(page):
    assert identity(page) is None
    settings(page)
    box = page.locator('#identityIndependent')
    assert not box.is_checked() and box.is_enabled()
    box.check()
    page.locator('#identityTitle').fill('Old Docks')
    page.locator('#identityTitle').press('Tab')
    page.locator('#identityRules').check()
    page.wait_for_function("document.querySelector('#identityRecords').textContent.includes('Old Docks')")
    done(page)
    expected = dict(mode='independent', title='Old Docks', includeMiniMods=True)
    assert identity(page) == expected
    page.locator('#editResetAll').click()
    assert identity(page) is None
    page.keyboard.press('Control+z')
    assert identity(page) == expected
    doc = save_copy(page, 'Test docks ' + RUN)
    assert 'blankBase' not in doc and doc['source']['map'] == 'URB_Bar'
    reload_project(page, doc)

    # A settings-only edit must still trigger the leave prompt.
    settings(page)
    box.uncheck()
    done(page)
    assert identity(page) is None and page.evaluate('viewer.project().dirty')
    return doc


def new_dialog(page, old):
    page.evaluate("viewer.showOpen('maps')")
    search = page.locator('#mapSearch')
    search.fill('Bar')
    page.locator('#mapNew').click()
    assert page.locator('#newMapCreate').is_disabled()
    page.locator('#newMapName').fill('Discarded preview')
    page.locator('#newMapBack').click()
    assert search.input_value() == 'Bar' and page.evaluate("document.activeElement.id === 'mapNew'")
    page.locator('#mapNew').click()
    assert page.locator('#newMapName').input_value() == ''
    page.locator('#newMapWidth').select_option('45')
    page.locator('#newMapDepth').select_option('54')
    page.locator('#newMapName').fill('Fresh docks ' + RUN)
    page.locator('#newMapTitle').fill('East Quay')
    page.wait_for_selector('#newMapCreate:enabled')
    preview = page.locator('#newMapPreview').inner_text()
    assert 'East Quay, Abduction' in preview, preview
    page.locator('#newMapCreate').click()
    page.locator('#leaveCancel').click()
    page.wait_for_selector('#newMapCreate:enabled')
    assert page.locator('#newMapPreview').inner_text() == preview
    assert page.evaluate('viewer.project().id') == old['id'] and identity(page) is None
    return preview


def create(page, preview):
    page.locator('#newMapCreate').click()
    with page.expect_response(lambda r: r.url.endswith('/projects/new-map') and r.request.post_data_json.get('preview') is False,
                              timeout=180000) as response:
        page.locator('#leaveDiscard').click()
    result = response.value.json()
    assert response.value.ok, result
    doc = result['project']
    wait_opened(page, doc['id'])
    assert doc['blankBase']['grid'] == [45, 54, 12]
    assert doc['missions'] == [{'record': 0}] and doc['overrides'] == [] and doc['added'] == []
    assert doc['mapIdentity'] == dict(mode='independent', title='East Quay')
    assert page.evaluate('viewer.project().doc') == doc and not page.evaluate('viewer.project().dirty')
    assert result['identityPreview']['rows'][0]['display'] in preview
    assert page.evaluate('viewer.data.tileGrid.dimensions') == [45, 54, 12]
    assert page.evaluate('viewer.data.source.sha256') == doc['source']['sha256']
    assert page.evaluate('viewer.data.objects.length') == 34
    assert page.evaluate('viewer.data.objects.filter(o => o.environment).length') == 2
    assert page.evaluate("viewer.data.lights.some(light => light.kind === 'sky')")
    assert len(doc['landingZones']) == 1
    page.evaluate('viewer.setZonesShown(true)')
    assert page.evaluate('viewer.skyranger().place.how') == 'flight'
    page.evaluate("viewer.pickZone('skyranger')")
    assert page.locator('#skyrangerFlight').is_visible()
    page.evaluate("id => viewer.pickZone(id)", doc['landingZones'][0]['id'])
    page.locator('#landingIntro').select_option('rope')
    assert page.evaluate('viewer.skyranger().record') == dict(rope=True)
    assert page.evaluate('viewer.skyranger().place') is None
    page.keyboard.press('Control+z')
    assert page.locator('#landingIntro').input_value() == 'default'
    page.evaluate('viewer.setZonesShown(false)')
    assert not page.evaluate('viewer.project().dirty')
    return doc


def verify_copy(page, starter):
    page.locator('#mapButton').click()
    page.locator('#projectMissions').click()
    only = page.locator('#missionsList input')
    assert only.count() == 1 and only.is_checked() and only.is_disabled()
    page.locator('#missionsOk').click()
    assert page.evaluate('viewer.editState().missions') == [{'record': 0}]
    assert not page.evaluate('viewer.project().dirty')
    settings(page)
    box = page.locator('#identityIndependent')
    assert box.is_checked() and box.is_disabled()
    assert page.locator('#identityBorrow').is_hidden()
    assert page.locator('#identityTitle').input_value() == 'East Quay'
    page.wait_for_function("document.querySelector('#identityRecords').textContent.includes('East Quay, Abduction')")
    done(page)
    page.locator('#editResetAll').click()
    assert identity(page) == dict(mode='independent')
    assert page.evaluate('viewer.editState().missions') == [{'record': 0}]
    page.keyboard.press('Control+z')
    assert identity(page) == starter['mapIdentity'] and not page.evaluate('viewer.project().dirty')
    copy = save_copy(page, 'Quay copy ' + RUN)
    assert copy['output'] != starter['output']
    for key in ('source', 'blankBase', 'mapIdentity', 'missions'):
        assert copy[key] == starter[key], key
    reload_project(page, copy)
    return copy


def check_new_map(browser, url):
    errors, writes = [], []
    page = open_viewer(browser, url, errors)

    def creation(request):
        if request.url.endswith('/projects/new-map') and request.method == 'POST':
            if request.post_data_json.get('preview') is False:
                writes.append(request.post_data_json)

    page.on('request', creation)
    try:
        old = ordinary(page)
        preview = new_dialog(page, old)
        assert not writes, 'Back and Cancel must leave the old document open without creating a project'
        starter = create(page, preview)
        assert len(writes) == 1 and writes[0]['expectedOutput'] == starter['output']['shipAs']
        copy = verify_copy(page, starter)
        for doc in (old, starter, copy):
            assert saved(page, doc['id']) == doc
        assert not errors, errors
        return dict(grid=starter['blankBase']['grid'], created=starter['output']['shipAs'], copy=copy['output']['shipAs'])
    finally:
        page.close()
