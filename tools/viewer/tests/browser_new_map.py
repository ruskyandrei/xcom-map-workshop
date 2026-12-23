"""New map and Map identity in a real page on a temporary project server, starting on Bar."""
from browser_common import RUN, open_viewer, save_dialog, wait_opened
from browser_clear import drag_grid, open_grid


SIZE = [47, 53, 14]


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
    assert page.locator('#identityTitle').count() == 0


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
    for key in ('name', 'source', 'output', 'mapIdentity', 'blankBase', 'loadoutArea'):
        assert stored.get(key) == doc.get(key), key
    return stored


def reload_project(page, doc):
    page.reload()
    wait_opened(page, doc['id'])
    assert page.evaluate('viewer.project().doc') == doc
    assert not page.evaluate('viewer.project().dirty')
    assert identity(page) == doc['mapIdentity']


def legacy_project(page, doc, title):
    """Seed a previous editor's saved title in the scratch store, then open it normally."""
    status = page.evaluate("""async ([document, title]) => {
      document.mapIdentity.title = title;
      const result = await fetch('/projects/' + document.id + '/project.json', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ expectedRevision: document.revision, document })
      });
      return result.status;
    }""", [doc, title])
    assert status == 200
    legacy = saved(page, doc['id'])
    assert legacy['mapIdentity'] == dict(doc['mapIdentity'], title=title)
    reload_project(page, legacy)
    return legacy


def ordinary(page):
    assert identity(page) is None
    settings(page)
    box = page.locator('#identityIndependent')
    assert not box.is_checked() and box.is_enabled()
    box.check()
    page.locator('#identityRules').check()
    page.wait_for_function("document.querySelector('#identityRecords').textContent.includes('ExampleMap (Abduction)')")
    done(page)
    assert identity(page) == dict(mode='independent', includeMiniMods=True)
    doc = save_copy(page, 'Test docks ' + RUN)
    assert 'blankBase' not in doc and doc['source']['map'] == 'URB_Bar'
    assert doc['mapIdentity'] == dict(mode='independent', includeMiniMods=True)

    # Changing a different identity option must preserve the old record name.
    legacy = legacy_project(page, doc, 'Old Docks')
    settings(page)
    page.locator('#identityRules').uncheck()
    page.wait_for_function("document.querySelector('#identityRecords').textContent.includes('(Old Docks, Abduction)')")
    done(page)
    expected = dict(mode='independent', title='Old Docks')
    assert identity(page) == expected and page.evaluate('viewer.project().dirty')
    page.keyboard.press('Control+s')
    page.wait_for_function('n => viewer.project().revision === n', arg=legacy['revision'] + 1)
    doc = saved(page, legacy['id'])
    assert doc['mapIdentity'] == expected
    reload_project(page, doc)
    page.locator('#editResetAll').click()
    assert identity(page) is None
    page.keyboard.press('Control+z')
    assert identity(page) == expected

    # A settings-only edit must still trigger the leave prompt.
    settings(page)
    box.uncheck()
    box.check()
    assert identity(page) == expected and not page.evaluate('viewer.project().dirty')
    box.uncheck()
    done(page)
    assert identity(page) is None and page.evaluate('viewer.project().dirty')
    return doc


def new_dialog(page, old):
    page.evaluate("viewer.showOpen('maps')")
    search = page.locator('#mapSearch')
    search.fill('Bar')
    page.locator('#mapNew').click()
    assert page.locator('#newMapTitle').count() == 0
    assert page.locator('#newMapCreate').is_disabled()
    page.locator('#newMapName').fill('Discarded preview')
    page.locator('#newMapBack').click()
    assert search.input_value() == 'Bar' and page.evaluate("document.activeElement.id === 'mapNew'")
    page.locator('#mapNew').click()
    assert page.locator('#newMapName').input_value() == ''
    page.locator('#newMapName').fill('Fresh docks ' + RUN)
    fields = [page.locator('#newMap' + part) for part in ('Width', 'Depth', 'Levels')]
    assert [int(f.input_value()) for f in fields] == [54, 54, 12]
    fields[2].fill('21')
    page.locator('#newMapForm [data-map-size="45"]').click()
    assert [int(f.input_value()) for f in fields] == [45, 45, 21]
    page.wait_for_selector('#newMapWarnings:visible')
    assert 'crash' in page.locator('#newMapWarnings').inner_text()
    assert page.locator('#newMapCreate').is_enabled()
    for field, value in zip(fields, SIZE):
        field.fill('5.5')
        assert page.locator('#newMapCreate').is_disabled()
        field.fill(str(value))
    page.wait_for_selector('#newMapCreate:enabled')
    assert page.locator('#newMapWarnings').is_hidden()
    preview = page.locator('#newMapPreview').inner_text()
    assert ' (Abduction)' in preview, preview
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
    assert doc['blankBase']['grid'] == SIZE
    assert doc['missions'] == [{'record': 0}]
    assert len(doc['overrides']) == 36 and all(r['deleted'] for r in doc['overrides'])
    patch, = doc['added']
    assert patch['id'] == 'starter-ground'
    assert patch['generated']['ground'] == dict(plain=True, free=1, shape='patch', x0=0, y0=0,
                                              x1=SIZE[0] * 96, y1=SIZE[1] * 96, z0=-6, z1=0)
    assert page.evaluate("viewer.editState().added[0].generated.ground.plain")
    label = page.locator('#editCount').inner_text()
    assert 'ground patch' in label and 'deleted' not in label and 'added' not in label, label
    assert doc['mapIdentity'] == dict(mode='independent')
    assert page.evaluate('viewer.project().doc') == doc and not page.evaluate('viewer.project().dirty')
    assert result['identityPreview']['rows'][0]['display'] in preview
    assert page.evaluate('viewer.data.tileGrid.dimensions') == SIZE
    assert page.evaluate('viewer.data.source.sha256') == doc['source']['sha256']
    assert page.evaluate('viewer.data.objects.length') == 40  # 6 × 6 floor pieces and four other objects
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


def edit_missions(page, lwr):
    page.locator('#mapButton').click()
    page.locator('#projectMissions').click()
    rows = page.locator('#missionsList label')
    first = rows.first.locator('input')
    assert first.is_checked() and first.is_enabled()
    bomb = rows.filter(has=page.locator('strong', has_text='Council bomb')).locator('input')
    assert bomb.is_enabled() == lwr
    if lwr:
        bomb.check()
        assert page.locator('#missionsOk').is_enabled()
        bomb.uncheck()
    for text in ('Crashed UFO', 'Landed UFO'):
        assert rows.filter(has=page.locator('strong', has_text=text)).locator('input').is_disabled()
    for text in ('Data recovery', 'Covert extraction'):
        row = rows.filter(has=page.locator('strong', has_text=text))
        assert row.locator('input').is_enabled()
        assert 'to place' in row.inner_text()
    first.uncheck()
    assert page.locator('#missionsOk').is_disabled()
    rows.filter(has=page.locator('strong', has_text='Terror')).locator('input').check()
    page.locator('#missionsOk').click()
    assert page.evaluate('viewer.editState().missions') == [{'kind': 'TerrorSite'}]
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.editState().missions') == [{'record': 0}]
    assert not page.evaluate('viewer.project().dirty')


def shrink_grid(page):
    open_grid(page)
    patch = page.evaluate('viewer.editState().added')
    assert drag_grid(page, 0, 50)[0] > SIZE[0]
    assert page.evaluate('viewer.stage().ground') is False
    assert page.locator('#gridGroundRow').is_hidden()
    assert page.evaluate('viewer.editState().added') == patch
    page.keyboard.press('Control+z')
    assert drag_grid(page, 0, -500)[0] < SIZE[0] // 2
    assert 'outside' in page.locator('#gridNotes').inner_text()
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.stage()') is None
    for k in range(3):
        dims = drag_grid(page, k, -42)
        assert 0 < dims[k] < SIZE[k], (k, dims)
    page.locator('#gridOwn').click()
    assert page.evaluate('viewer.stage()') is None
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.stage()') == dict(grid=dims)
    assert page.evaluate('viewer.editState().added') == patch
    page.locator('#gridDone').click()
    return dims


def ship_missions(page, lwr):
    page.evaluate("""() => {
      const [x, y, z] = viewer.data.tileGrid.origin;
      viewer.setVolumesShown(true);
      const [v] = viewer.addVolumes([{box: [x+384, y+384, z, x+960, y+960, z+192], floor: 0}], viewer.newBuilding());
      viewer.select(v.userData.source.id);
    }""")
    page.locator('#volumeKind').select_option('ufo')
    page.evaluate('viewer.setVolumesShown(false)')
    page.locator('#mapButton').click()
    page.locator('#projectMissions').click()
    rows = page.locator('#missionsList label')
    for label in ('Crashed UFO', 'Landed UFO'):
        rows.filter(has=page.locator('strong', has_text=label)).locator('input').check()
    page.locator('#missionsList select.missionship').last.select_option('eShip_UFOSupply')
    if lwr:
        rows.filter(has=page.locator('strong', has_text='Council bomb')).locator('input').check()
    page.locator('#missionsOk').click()
    missions = page.evaluate('viewer.editState().missions')
    assert dict(kind='Crash', ship='eShip_UFOSmallScout') in missions
    assert dict(kind='LandedUFO', ship='eShip_UFOSupply') in missions
    settings(page)
    page.wait_for_function("document.querySelector('#identityRecords').textContent.includes('Supply Ship')")
    preview = page.locator('#identityRecords').inner_text()
    assert 'Small Scout' in preview and preview.count('_Bomb') == int(lwr), preview
    done(page)
    for _ in range(3):
        page.keyboard.press('Control+z')
    assert not page.evaluate('viewer.project().dirty')


def select_area(page, lwr):
    settings(page)
    area = page.locator('#loadoutArea')
    page.wait_for_function("document.querySelector('#identityRecords').textContent.includes('East Quay')")
    if lwr:
        assert area.locator('option').count() == 11 and area.input_value() == ''
        for value in ('0', '8'):
            area.select_option(value)
            page.wait_for_function("n => document.querySelector('#identityRecords').textContent.includes('|' + n)", arg=value)
            assert page.evaluate('viewer.editState().loadoutArea') == int(value)
        assert area.locator('option:checked').inner_text() == 'Railway'
        assert page.locator('#loadoutAreaText').inner_text()
        area.select_option('')
        assert not page.evaluate('viewer.project().dirty')
    else:
        assert area.is_hidden()
    done(page)
    if lwr:
        page.keyboard.press('Control+z')
        assert page.evaluate('viewer.editState().loadoutArea') == 8 and page.evaluate('viewer.project().dirty')


def verify_copy(page, starter):
    lwr = starter['blankBase']['game'] == 'lwr'
    edit_missions(page, lwr)
    ship_missions(page, lwr)
    settings(page)
    page.wait_for_function('viewer.mapSettings().choices.length > 0')
    assert page.locator('#mapSound').input_value() == '' and page.locator('#mapSoundVolume').is_disabled()
    forest = 'SoundAmbience-NorthAmerica.ForestAmbienceCue'
    if not page.locator('#mapSoundSection').evaluate('e => e.open'):
        page.locator('#mapSoundSection > summary').click()
    page.select_option('#mapSound', forest)
    assert page.evaluate('viewer.backgroundSound()') == dict(cue=forest)
    assert page.locator('#mapSoundVolume').is_enabled()
    page.select_option('#mapSound', '')
    assert page.evaluate('viewer.backgroundSound()') is None
    box = page.locator('#identityIndependent')
    assert box.is_checked() and box.is_disabled()
    assert page.locator('#identityPicture').is_hidden() and page.locator('#identityRules').is_hidden()
    page.wait_for_function("document.querySelector('#identityRecords').textContent.includes('East Quay, Abduction')")
    done(page)
    page.locator('#editResetAll').click()
    page.wait_for_function("!document.body.inert && viewer.editState().backgroundSound == null")
    reset = page.evaluate('viewer.editState()')
    assert len(reset['overrides']) == 36
    assert len(reset['added']) == 1
    for key in ('id', 'generated', 'location', 'from', 'components'):
        assert reset['added'][0][key] == starter['added'][0][key], (key, reset['added'][0], starter['added'][0])
    assert identity(page) == starter['mapIdentity']
    assert page.evaluate('viewer.editState().missions') == [{'record': 0}]
    page.keyboard.press('Control+z')
    assert identity(page) == starter['mapIdentity'] and not page.evaluate('viewer.project().dirty')
    select_area(page, lwr)
    dims = shrink_grid(page)
    page.locator('#mapButton').click()
    page.locator('#projectMissions').click()
    page.locator('#missionsList label').filter(has=page.locator('strong', has_text='Terror')).locator('input').check()
    page.locator('#missionsOk').click()
    copy = save_copy(page, 'Quay copy ' + RUN)
    assert copy['output'] != starter['output']
    for key in ('source', 'blankBase', 'mapIdentity'):
        assert copy[key] == starter[key], key
    assert copy['missions'] == [{'record': 0}, {'kind': 'TerrorSite'}]
    assert copy['stage']['grid'] == dims and not copy.get('cleared')
    assert copy['landingZones'] == starter['landingZones']
    reload_project(page, copy)
    if lwr:
        assert copy['loadoutArea'] == page.evaluate('viewer.editState().loadoutArea') == 8
    assert page.evaluate('viewer.stage()') == dict(grid=dims)
    assert page.evaluate('viewer.data.tileGrid.dimensions') == dims
    assert page.evaluate('viewer.editState().missions') == copy['missions']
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
        assert 'title' not in writes[0]
        starter = legacy_project(page, starter, 'East Quay')
        copy = verify_copy(page, starter)
        for doc in (old, starter, copy):
            assert saved(page, doc['id']) == doc
        assert not errors, errors
        return dict(grid=starter['blankBase']['grid'], created=starter['output']['shipAs'], copy=copy['output']['shipAs'])
    finally:
        page.close()
