"""Prefab library and prefab effects checks for browser_smoke.py."""
import json
import urllib.request
from pathlib import Path
from urllib.parse import quote

from browser_common import RUN, choose, open_viewer, skip, type_project_name


def buildable(entry):
    """Whether a map of /maps.json is one to place a prefab in and build: exported and current, and the install's (each
    of its maps has a mission) or an imported one. A cache an earlier run's import-map wrote into keeps the export of
    the map it imported and took out (map_import.remove keeps exports); a server whose imported maps are another
    folder lists it, ready, though no Build can find its package."""
    return bool(entry.get('ready') and not entry.get('outdated') and (entry.get('missions') or entry.get('imported')))


def check_prefabs(browser, url):
    """The prefab library check (prefab_library), then the prefabs it made deleted, whether it passed or not, so that
    it runs again on the same folder (review finding 59): those the folder lists that it didn't list before."""
    base = url.split('?')[0]
    listed = lambda: json.loads(urllib.request.urlopen(base + 'prefabs.json', timeout=30).read())['prefabs']   # noqa: E731
    before = {p['id'] for p in listed()}
    try:
        return prefab_library(browser, url)
    finally:
        for p in listed():
            if p['id'] not in before:
                urllib.request.urlopen(urllib.request.Request(base + f"prefabs/{quote(p['id'])}/prefab.json", method='DELETE'), timeout=30)


def answer_prepare(page):
    """Later on the Prepare dialog when the map opened with it. The page shows it in startScene before it sets
    window.viewer, which open_viewer waits for, so once that wait is over the dialog is up or not coming."""
    if page.locator('#prepareModal').is_visible(): page.locator('#prepareLater').click()


def prefab_library(browser, url):
    """The prefab library (prefab plan stage P; prefabs.js, tools/viewer/prefabs.py). Only against a test server whose
    --projects is a scratch folder (its prefabs folder is beside it) and whose game install is set. On a map with a
    car: a car, a prop, a light and a building, the car and the prop grouped, saved as a prefab from the dialog;
    placed twice, once turned, each one group marked with the prefab, by whole tiles, one undo step; a prefab with two
    of the same car places two cars that move apart (the link tag), and so does a copy of both; the tab's Rename,
    Duplicate, Export, Delete and Import with its choice; then the prefab placed in another map, its pieces read from
    their home map, saved and built without baking."""
    errors = []
    page = open_viewer(browser, url, errors, expected=(409, 422))
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && Boolean(viewer.data.tileGrid?.origin)"):
        return skip('prefabs', 'needs a map (not a preview) with a tile grid', page, whole=True)
    car = page.evaluate("(viewer.families()?.assemblies ?? []).find(a => a.family === 'car' && a.members.length > 1) ?? null")
    if not car: return skip('prefabs', 'the map has no car of more than one piece', page, whole=True)
    here = page.evaluate('viewer.data.name')
    assert page.evaluate("fetch('/prefabs.json').then(r => r.json())")['prefabs'] == [], 'the prefabs folder is not a fresh one'
    page.evaluate("localStorage.removeItem('workshop.libraryScope')")
    page.keyboard.press('p')
    choose(page, 'libScope', 'prefabs')
    assert page.locator('#libPrefabs').is_visible() and page.locator('#libMap').is_hidden() and page.locator('#libAll').is_hidden()
    page.wait_for_function("document.getElementById('prefabFoot').textContent.startsWith('No prefabs yet')")
    # nothing selected: nothing to save
    page.evaluate('viewer.select(null)')
    page.locator('#libPrefabs .fileactions summary').click()
    page.locator('#prefabSave').click()
    assert page.locator('#prefabDialog').is_hidden() and 'Select what should be the prefab' in page.locator('#dragHint').inner_text()
    page.keyboard.press('p')
    # the car (its parts come as one), a prop of the map near it, a light, and a building round them
    ids = page.evaluate("""car => {
      const roots = [...viewer.roots.values()].filter(r => r.userData.source.layer === 'base' && !r.userData.source.hidden && !r.userData.source.environment);
      const body = roots.find(r => r.userData.source.actor === car.pivot), at = body.userData.source.location;
      const far = r => Math.hypot(r.userData.source.location[0] - at[0], r.userData.source.location[1] - at[1]);
      const prop = roots.filter(r => r.userData.source.actorClass === 'XComLevelActor' && !car.members.includes(r.userData.source.actor) && !viewer.recipeOf(r.userData.source.id))
        .sort((a, b) => far(a) - far(b))[0];
      const lamp = kind => [...viewer.lightRoots.values()].filter(r => r.userData.source.kind === kind && r.userData.source.role === 'static' && !r.userData.source.added
        && r.userData.source.layer === 'base' && !viewer.families().lightRules?.[r.userData.source.id]).sort((a, b) => far(a) - far(b))[0]?.userData.source.id ?? null;
      return { body: body.userData.source.id, prop: prop.userData.source.id, light: lamp('spot'), point: lamp('point'), at,
               parts: roots.filter(r => car.members.includes(r.userData.source.actor)).length, cars: car.members.length };
    }""", car)
    gx, gy, gz = (round(v) for v in page.evaluate('viewer.data.tileGrid.origin'))
    tx, ty = round((ids['at'][0] - gx) / 96), round((ids['at'][1] - gy) / 96)
    box = [gx + (tx - 2) * 96, gy + (ty - 2) * 96, gz, gx + (tx + 2) * 96, gy + (ty + 2) * 96, gz + 192]
    roof = box[:2] + [gz + 192] + box[3:5] + [gz + 256]
    volumes = page.evaluate("boxes => viewer.addVolumes(boxes.map((box, floor) => ({ box, floor }))).map(r => r.userData.source.id)", [box, roof])
    building = page.evaluate('viewer.buildings()[0].id')
    page.evaluate("viewer.setBoxesShown(true)")
    if ids['light'] or ids['point']: page.evaluate('viewer.setNormalLights(true)')
    page.evaluate("ids => { viewer.select(ids.body); viewer.select(ids.prop, true); }", ids)
    page.keyboard.press('Control+g')
    assert len(page.evaluate('viewer.groupList()')) == 1
    page.evaluate("([ids, volume]) => { for (const id of [ids.light, ids.point]) if (id) viewer.select(id, true); viewer.select(volume, true); }", [ids, volumes[0]])
    records = page.evaluate("(() => { const r = viewer.prefabRecords(); return { tiles: r.tiles, pieces: r.pieces, groups: r.groups, buildings: r.buildings, donors: r.donors, left: r.left, counts: r.counts }; })()")
    lights = sum(1 for k in ('light', 'point') if ids[k])
    assert records['counts'] == dict(pieces=ids['cars'] + 1, lights=lights, effects=0, sounds=0, flares=0, buildings=1, tiles=records['tiles']), records['counts']
    assert records['left'] == [] and [d['package'] for d in records['donors']] == [here] and len(records['donors'][0]['sha256']) == 64
    # in a space of its own: whole tiles from the origin, a tile corner at the building's ground; the floors as they were
    (low,), (high,) = (f['boxes'] for f in records['buildings'][0]['floors'])
    # (how far in depends on how near the map's nearest lights are: inside the prefab's tiles, on any map)
    assert low[0] >= 0 and low[1] >= 0 and low[0] % 96 == 0 and low[1] % 96 == 0, records['buildings']
    assert low[3] <= records['tiles'][0] * 96 and low[4] <= records['tiles'][1] * 96, (records['buildings'], records['tiles'])
    # W's physical envelope includes geometry below the boxes; selection saves normalize
    # from the lowest physical content, so both floors may stand above prefab ground.
    assert [low[3] - low[0], low[4] - low[1], low[5] - low[2]] == [384, 384, 192] and low[2] >= 0
    assert high == low[:2] + [low[2] + 192] + low[3:5] + [low[2] + 256], records['buildings']
    assert records['tiles'][0] >= 4 and records['tiles'][1] >= 4
    parts = [p for p in records['pieces'] if p.get('from') and p['from']['actor'] in car['members']]
    assert len(parts) == ids['cars'] and len({p['prefab'] for p in parts}) == 1 and parts[0]['prefab'].startswith('copy1:'), parts
    assert all(p['from'] == dict(package=here, level='base', actor=p['from']['actor']) and p['actor'].startswith(p['from']['actor'] + '_copy') for p in parts)
    # the car and the prop are a group of the prefab; the light and the building stand beside it
    assert len(records['groups']) == 1 and len(records['groups'][0]['members']) == ids['cars'] + 1, records['groups']
    # the lights are recipe lights, with every value, so they need no map: a spot light, and a point light without cones
    lamps = {p['template']['kind']: p for p in records['pieces'] if p.get('template')}
    assert sorted(lamps) == sorted(k for k, i in (('spot', ids['light']), ('point', ids['point'])) if i), lamps
    if ids['light']:
        assert lamps['spot']['template'] == dict(kind='spot', version=1) and sorted(lamps['spot']['light']) == sorted(['color', 'brightness', 'radius', 'falloffExponent', 'innerConeAngle', 'outerConeAngle', 'enabled'])
    if ids['point']:
        assert lamps['point']['template'] == dict(kind='point', version=1) and lamps['point']['rotation'] == [0, 0, 0] \
            and sorted(lamps['point']['light']) == sorted(['color', 'brightness', 'radius', 'falloffExponent', 'enabled']), lamps['point']
    # the dialog: what goes in, a name to start from, and the save
    # (with a floor box picked last the building's panel is up: its button saves the same selection)
    assert page.locator('#selectionPrefab').is_hidden() and page.locator('#volumePrefab').is_visible()
    page.locator('#volumePrefab').click()
    page.wait_for_selector('#prefabDialog:not([hidden])')
    what = page.locator('#prefabWhat').inner_text()
    assert f"{ids['cars'] + 1} pieces" in what and '1 building' in what and here in what and '1 group' in what, what
    assert page.locator('#prefabLeft').is_hidden() and page.locator('#prefabOk').inner_text() == 'Save prefab'
    page.locator('#prefabName').fill('')
    assert page.locator('#prefabOk').is_disabled()
    assert not page.is_checked('#prefabBottom')
    original = page.evaluate('viewer.editState()')
    shift = page.evaluate('viewer.prefabRecords().size.bounds[2]')
    page.check('#prefabBottom')
    page.locator('#prefabName').fill('Smoke prefab')
    page.locator('#prefabName').press('Enter')
    page.wait_for_selector('#prefabDialog', state='hidden')
    # the banner says so, with Edit in the builder (the prefab menus plan, P8)
    banner = page.locator('#projectBanner')
    assert banner.is_visible() and 'Saved the prefab Smoke prefab' in banner.inner_text(), banner.inner_text()
    assert banner.get_by_role('button', name='Edit in the builder').is_visible()
    listed = lambda: page.evaluate("fetch('/prefabs.json').then(r => r.json())")['prefabs']
    saved, = listed()
    assert (saved['name'], saved['revision'], saved['pieces'], saved['lights'], saved['buildings'], saved['maps']) == ('Smoke prefab', 1, ids['cars'] + 1, lights, 1, [here]), saved
    doc = page.evaluate('id => viewer.prefabApi.load(id)', saved['id'])
    assert page.evaluate('viewer.editState()') == original
    assert page.evaluate('viewer.prefabRecords({groundBottom: true}).size.bounds[2]') == 0
    for p, q in zip(doc['pieces'], records['pieces']):
        assert abs(p['location'][2] - (q['location'][2] - shift)) < 0.001
    assert abs(doc['buildings'][0]['floors'][0]['boxes'][0][2] - (records['buildings'][0]['floors'][0]['boxes'][0][2] - shift)) < 0.001
    # its picture is drawn from the selection and kept
    page.wait_for_function("fetch('/prefabs.json').then(r => r.json()).then(a => a.prefabs[0].picture)", timeout=20000)
    # the same name again offers to replace it: the next revision of the same prefab
    page.locator('#volumePrefab').click()
    page.wait_for_selector('#prefabDialog:not([hidden])')
    assert not page.is_checked('#prefabBottom')
    page.locator('#prefabName').fill('smoke PREFAB')
    page.wait_for_function("document.getElementById('prefabOk').textContent === 'Replace'")
    assert 'revision 1' in page.locator('#prefabStatus').inner_text()
    page.locator('#prefabOk').click()
    page.wait_for_selector('#prefabDialog', state='hidden')
    saved, = listed()
    assert (saved['id'], saved['name'], saved['revision']) == (saved['id'], 'smoke PREFAB', 2), saved
    page.evaluate("id => viewer.prefabApi.load(id).then(d => viewer.prefabApi.save(id, { ...d, name: 'Smoke prefab' }, d.revision))", saved['id'])
    state = page.evaluate('viewer.editState()')
    assert len(state['added']) == 0 and len(state['buildings']) == 1 and len(state['groups']) == 1
    # placed from the tab: a preview with the building's boxes, at tile snap by whole tiles and levels (whatever the
    # snap until 29 November 2026; now as the snap setting says); one group, marked with the prefab
    snap_was = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.setSnapMode('tile')")
    count, lit = page.evaluate('viewer.roots.size'), page.evaluate('viewer.lightRoots.size')
    page.evaluate('viewer.select(null)')
    page.keyboard.press('p')
    page.wait_for_selector('#prefabList .libitem')
    row = page.locator('#prefabList .libitem').first
    assert 'Smoke prefab' in row.inner_text() and '1 building' in row.get_attribute('title')
    page.evaluate("viewer.frame('playable')")
    canvas = page.locator('#viewport > canvas').bounding_box()
    spot = lambda fx, fy: (canvas['x'] + canvas['width'] * fx, canvas['y'] + canvas['height'] * fy)

    def click_placement(at, turns=0):
        page.mouse.move(*at)
        page.wait_for_function('viewer.placing()?.ghost.visible')
        for _ in range(turns): page.keyboard.press('r')
        if page.evaluate('at => viewer.placementProblem(at)', list(at)):
            candidates = [spot(x, y) for y in (0.5, 0.6, 0.7, 0.8, 0.4, 0.3) for x in (0.62, 0.72, 0.52, 0.82, 0.42)]
            at = next((p for p in candidates if page.evaluate('at => viewer.placementProblem(at)', list(p)) is None), None)
            assert at is not None, 'No visible placement fits the destination map'
            page.mouse.move(*at)
        before = page.evaluate('viewer.roots.size')
        page.mouse.click(*at)
        page.wait_for_function('n => viewer.roots.size > n', arg=before)

    def place(at, turns=0):
        page.locator('#prefabList .libitem').first.click()
        page.wait_for_function('viewer.placing()?.fromList', timeout=60000)
        assert 'on' in page.locator('#prefabList .libitem').first.get_attribute('class').split()
        click_placement(at, turns)
        page.wait_for_function("document.querySelector('#dragHint').textContent.startsWith('Placed')")

    place(spot(0.62, 0.5))
    assert page.evaluate('viewer.roots.size') == count + ids['parts'] + 1 and page.evaluate('viewer.lightRoots.size') == lit + lights
    state = page.evaluate('viewer.editState()')
    assert len(state['buildings']) == 2 and sorted(b['name'] for b in state['buildings'])[-1] != ''
    made = sorted(e['template']['kind'] for e in state['added'] if e.get('template'))
    assert made == sorted(lamps), made
    if ids['point']:    # the point light placed keeps the values it was saved with
        assert next(e for e in state['added'] if e.get('template', {}).get('kind') == 'point')['light'] == lamps['point']['light']
    added = [e for e in state['added'] if e.get('from')]
    assert len(added) == ids['cars'] + 1 and all(e['from']['package'] == here for e in added), added
    wheels = [e for e in added if e['from']['actor'] in car['members']]
    assert len({e['prefab'] for e in wheels}) == 1 and wheels[0]['prefab'].startswith('copy'), wheels
    originals = {o['actor']: o for o in page.evaluate("viewer.data.objects.filter(o => o.layer === 'base').map(o => ({ actor: o.actor, location: o.location, rotation: o.rotation }))")}
    for e in wheels:       # the car keeps the pose rule: whole tiles and storeys from where its original stands
        moved = [a - b for a, b in zip(e['location'], originals[e['from']['actor']]['location'])]
        assert abs(moved[0] / 96 - round(moved[0] / 96)) < 1e-3 and abs(moved[1] / 96 - round(moved[1] / 96)) < 1e-3 and abs(moved[2] / 64 - round(moved[2] / 64)) < 1e-3, (e, moved)
        assert e['rotation'] == originals[e['from']['actor']]['rotation']
    groups = page.evaluate('viewer.groupList()')
    outer, = [g for g in groups if g['prefab']]
    assert outer['prefab'] == dict(id=saved['id'], name='Smoke prefab', revision=3) and len(groups) == 3, groups
    assert len(outer['members']) == 2 + lights and sum(m.startswith('group|') for m in outer['members']) == 1 \
        and sum(m.startswith('building|') for m in outer['members']) == 1, outer
    # it is selected whole, and the panel says what it is
    assert page.evaluate('viewer.gizmo.selection().length') == ids['parts'] + 1 + lights + 2
    assert page.locator('#groupTitle').inner_text().upper().startswith('PREFAB · SMOKE PREFAB')
    assert 'Placed from the prefab Smoke prefab (revision 3)' in page.locator('#groupText').inner_text()
    # and offers the prefab in the builder while the library has it (the prefab menus plan)
    assert page.locator('#groupPrefabOpen').is_visible() and page.locator('#groupPrefabOpen').inner_text() == 'Open Smoke prefab in the builder'
    # two loose pieces picked after it: the section reads Not grouped, without the prefab's row (B23: the row stayed
    # with the prefab picked before); the prefab picked again: the row is back
    placed_pick, placed_count = page.evaluate('viewer.gizmo.active'), page.evaluate('viewer.gizmo.selection().length')
    loose = page.evaluate('''() => { const ids = [...viewer.roots.values()].filter(r => !r.userData.deleted
        && r.userData.source.layer === 'base').map(r => r.userData.source.id);
      for (let i = 0; i < ids.length && i < 200; i++) for (let j = i + 1; j < Math.min(ids.length, i + 40); j++) {
        viewer.select(ids[i]); viewer.select(ids[j], true);
        if (!document.getElementById('groupBox').hidden && document.getElementById('groupTitle').textContent === 'Not grouped') return [ids[i], ids[j]];
      }
      return null; }''')
    assert loose, 'no two loose pieces of the map make a Not grouped selection'
    assert page.locator('#groupMake').is_visible() and page.locator('#groupPrefabRow').is_hidden()
    page.evaluate('id => viewer.select(id)', placed_pick)
    assert page.evaluate('viewer.gizmo.selection().length') == placed_count
    assert page.locator('#groupPrefabOpen').is_visible() and page.locator('#groupPrefabOpen').inner_text() == 'Open Smoke prefab in the builder'
    # one undo step takes all of it back; redo brings it again
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == count and len(page.evaluate('viewer.editState().buildings')) == 1 and len(page.evaluate('viewer.groupList()')) == 1
    page.keyboard.press('Control+y')
    page.wait_for_function('n => viewer.roots.size > n', arg=count)
    assert len(page.evaluate('viewer.groupList()')) == 3
    # again, turned a quarter turn: a second car with a link tag of its own, turned with everything else
    place(spot(0.42, 0.62), turns=1)
    state = page.evaluate('viewer.editState()')
    wheels = [e for e in state['added'] if e.get('from') and e['from']['actor'] in car['members']]
    assert len(wheels) == 2 * ids['cars'] and len({e['prefab'] for e in wheels}) == 2, wheels
    yaw = lambda e: (e['rotation'][1] - originals[e['from']['actor']]['rotation'][1]) % 65536
    assert sorted({yaw(e) for e in wheels}) == [0, 16384], sorted({yaw(e) for e in wheels})
    assert len(state['buildings']) == 3 and len({b['name'] for b in state['buildings']}) == 3
    turned = [b for b in state['buildings'] if b['id'] != building][-1]
    assert all(len(f['boxes']) == 1 for b in state['buildings'] for f in b['floors'])
    assert len([g for g in page.evaluate('viewer.groupList()') if g['prefab']]) == 2
    # a copy of both placed cars pasted together: two cars still (each set of linked pieces has a tag of its own)
    bodies = page.evaluate("pivot => [...viewer.roots.values()].filter(r => r.userData.source.added && r.userData.source.added.from.actor === pivot).map(r => r.userData.source.id)", car['pivot'])
    assert len(bodies) >= 2
    page.keyboard.press('p')
    page.evaluate("ids => { viewer.select(ids[0]); viewer.select(ids[1], true); }", bodies)
    page.keyboard.press('Control+c')
    page.keyboard.press('Control+v')
    click_placement(spot(0.5, 0.4))
    wheels = [e for e in page.evaluate('viewer.editState().added') if e.get('from') and e['from']['actor'] in car['members']]
    assert len(wheels) == 4 * ids['cars'] and len({e['prefab'] for e in wheels}) == 4, sorted({e['prefab'] for e in wheels})
    page.keyboard.press('Control+z')
    # with snap off the prefab with the building goes where the cursor is, its ground on the point under it (what a
    # clip of nothing held by its own point is placed at); at tile snap by whole tiles and levels from its pivot
    page.evaluate("viewer.setSnapMode('off')")
    assert page.evaluate("id => viewer.choosePrefab(viewer.prefabs.list().find(p => p.id === id)).then(c => Boolean(c?.entries.length))", saved['id'])
    page.wait_for_function('viewer.placing()?.fromList')
    at = spot(0.6, 0.55)
    frames = lambda: page.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
    # (where the preview puts the prefab's pivot: the preview's move, unturned, plus the pivot; game axes)
    target = lambda: page.evaluate('''() => { const m = viewer.placing().ghost.matrix.elements, p = viewer.clipboard().pivot;
        return [m[12] + p[0], m[14] + p[1], m[13] + p[2]]; }''')
    page.mouse.move(*at); page.wait_for_function('viewer.placing()?.ghost.visible'); frames()
    hit = page.evaluate('at => { const h = viewer.pick(...at); return h && [h.point.x, h.point.z, h.point.y]; }', list(at))
    free = target()
    assert hit and max(abs(a - b) for a, b in zip(hit, free)) < 1e-3, (hit, free)
    page.evaluate("viewer.setSnapMode('tile')"); frames()
    held, pivot = target(), page.evaluate('viewer.clipboard().pivot')
    assert all(abs((held[k] - pivot[k]) / step - round((held[k] - pivot[k]) / step)) < 1e-3 for k, step in ((0, 96), (1, 96), (2, 64))), (held, pivot)
    page.keyboard.press('Escape')
    page.evaluate('s => viewer.setSnapMode(s)', snap_was)
    # a prefab with two of the same car, written by hand and imported: two cars, each moving on its own
    doc = page.evaluate("id => viewer.prefabApi.load(id)", saved['id'])
    one = [p for p in doc['pieces'] if p.get('from') and p['from']['actor'] in car['members']]
    two = [dict(p, actor=p['actor'] + '0', location=[p['location'][0] + 384, p['location'][1], p['location'][2]], prefab='copy9:second',
                partner=(p['partner'] + '0') if p.get('partner') else None) for p in one]
    twin = dict(schema=doc['schema'], schemaVersion=1, id='0f8b2c4e-1d2a-4b6c-8e9f-123456789abc', name='Two cars',
                floor=dict(tiles=[doc['floor']['tiles'][0] + 4, doc['floor']['tiles'][1]]), pieces=one + two, groups=[], buildings=[],
                donors=doc['donors'], mission=None)
    taken = page.evaluate("doc => viewer.prefabApi.importFile(doc)", twin)
    assert taken['revision'] == 1 and len(listed()) == 2
    before = page.evaluate('viewer.roots.size')
    clip = page.evaluate("id => viewer.choosePrefab(viewer.prefabs.list().find(p => p.id === id) ?? { id, name: 'Two cars' }).then(c => ({ entries: c.entries.length, left: c.left }))", twin['id'])
    # (placed as the snap setting says: a prefab of pieces with a pose rule is held to whole tiles no longer, since
    # 21 November 2026, and one with floor boxes since 29 November; Align to game pose puts a piece on its rule)
    assert clip == dict(entries=2 * ids['parts'], left=[]), clip
    click_placement(spot(0.55, 0.45))
    assert page.evaluate('viewer.roots.size') == before + 2 * ids['parts']
    fresh = [e for e in page.evaluate('viewer.editState().added') if e.get('from') and e['from']['actor'] in car['members']][-2 * ids['cars']:]
    marked = [g for g in page.evaluate('viewer.groupList()') if g['prefab'] and g['prefab']['name'] == 'Two cars']
    assert len(marked) == 1 and len(marked[0]['members']) == 2 * ids['cars'], marked
    tags = page.evaluate("pivot => [...viewer.roots.values()].filter(r => r.userData.source.added?.from.actor === pivot).map(r => r.userData.source.prefab)", car['pivot'])
    assert len(set(tags)) == len(tags) == 4, tags
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == before
    page.keyboard.press('Escape')
    # ---- the tab: filter, a row's Edit alone; the Open window's Prefabs side (All prefabs…, the prefab menus plan's
    # decision P9): rename, duplicate, export, delete, import with its choice, the tab hearing of each
    page.evaluate('viewer.select(null)')
    page.keyboard.press('p')
    page.wait_for_function("document.querySelectorAll('#prefabList .libitem').length === 2")
    page.locator('#prefabFilter').fill('two')
    assert page.locator('#prefabList .libitem').count() == 1 and '1 of 2 prefabs' in page.locator('#prefabFoot').inner_text()
    assert page.locator('#prefabList .libitem').first.locator('.prefabacts button').get_attribute('title') == 'Edit prefab'
    page.locator('#prefabList .libitem').first.focus()
    assert page.locator('#prefabDetails summary').is_visible()
    page.locator('#prefabFilter').fill('')
    page.locator('#prefabAll').click()
    page.wait_for_selector('#openPrefabDialog:not([hidden])')
    page.wait_for_function("document.querySelectorAll('#openPrefabCards .card:not(.newcard)').length === 2")
    card = lambda prefab_id: page.locator(f'#openPrefabCards .card[data-id="{prefab_id}"]')     # noqa: E731
    acts = page.locator('#openPrefabActs')
    page.locator('#openPrefabFilter').fill('two')
    assert page.locator('#openPrefabCards .card:not(.newcard)').count() == 1 and '1 of 2 prefabs' in page.locator('#openPrefabCount').inner_text()
    assert page.locator('#openPrefabNew').is_visible()
    page.locator('#openPrefabCards .card:not(.newcard)').first.click()
    acts.locator('.fileactions summary').click()
    acts.get_by_role('button', name='Rename').click()
    acts.locator('.prefabrename').fill('Two sedans')
    acts.locator('.prefabrename').press('Enter')
    page.locator('#openPrefabFilter').fill('')
    page.wait_for_function("[...document.querySelectorAll('#openPrefabCards .card strong')].some(s => s.textContent === 'Two sedans')")
    page.wait_for_function("[...document.querySelectorAll('#prefabList .libitem strong')].some(s => s.textContent === 'Two sedans')")
    assert sorted(p['name'] for p in listed()) == ['Smoke prefab', 'Two sedans']
    sedans = next(p['id'] for p in listed() if p['name'] == 'Two sedans')
    card(sedans).click()
    acts.locator('.fileactions summary').click()
    acts.get_by_role('button', name='Duplicate').click()
    page.wait_for_function("document.querySelectorAll('#openPrefabCards .card:not(.newcard)').length === 3")
    page.wait_for_function("document.querySelectorAll('#prefabList .libitem').length === 3")
    assert sorted(p['name'] for p in listed()) == ['Smoke prefab', 'Two sedans', 'Two sedans copy']
    card(saved['id']).click()
    with page.expect_download() as download:
        acts.locator('.fileactions summary').click()
        acts.get_by_role('button', name='Export').click()
    exported = json.loads(Path(download.value.path()).read_text(encoding='utf8'))
    assert download.value.suggested_filename == 'Smoke prefab.json' and exported['id'] == saved['id'] and exported['schema'] == 'xcom-map-workshop/prefab'
    assert 'mesh' not in json.dumps(exported).lower().replace('meshcomponent', '')     # references and numbers only
    copy = next(p['id'] for p in listed() if p['name'] == 'Two sedans copy')
    card(copy).click()
    acts.locator('.fileactions summary').click()
    acts.get_by_role('button', name='Delete').click()
    assert 'Delete Two sedans copy?' in acts.inner_text()
    acts.get_by_role('button', name='Keep it').click()
    assert len(listed()) == 3
    acts.locator('.fileactions summary').click()
    acts.get_by_role('button', name='Delete').click()
    acts.get_by_role('button', name='Delete it').click()
    page.wait_for_function("document.querySelectorAll('#openPrefabCards .card:not(.newcard)').length === 2")
    page.wait_for_function("document.querySelectorAll('#prefabList .libitem').length === 2")
    assert sorted(p['name'] for p in listed()) == ['Smoke prefab', 'Two sedans']
    # a file from elsewhere: one the library has already asks; Keep both stores it beside
    sent = dict(exported, name='Smoke prefab, sent back')
    payload = dict(name='sent.json', mimeType='application/json', buffer=json.dumps(sent).encode())
    page.locator('#openPrefabFile').set_input_files(payload)
    page.wait_for_function("document.getElementById('openPrefabNote').textContent.includes('already has this prefab')")
    assert 'Smoke prefab' in page.locator('#openPrefabNote').inner_text() and len(listed()) == 2
    page.locator('#openPrefabNote').get_by_role('button', name='Keep both').click()
    page.wait_for_function("document.querySelectorAll('#openPrefabCards .card:not(.newcard)').length === 3")
    assert 'Smoke prefab, sent back (imported)' in [p['name'] for p in listed()]
    # one that is no prefab says why and changes nothing
    page.locator('#openPrefabFile').set_input_files(dict(name='bad.json', mimeType='application/json', buffer=json.dumps(dict(sent, pieces=[dict(actor='<b>')])).encode()))
    page.wait_for_function("document.getElementById('openPrefabNote').textContent.startsWith('Not imported')")
    assert len(listed()) == 3
    page.locator('#openPrefabNote button').click()
    page.locator('#openPrefabCancel').click()
    page.wait_for_selector('#openPrefabDialog', state='hidden')
    page.keyboard.press('p')
    # ---- in another map: a prefab of the car and the prop alone, read from their home map, saved and built
    maps = page.evaluate("fetch('/maps.json').then(r => r.json())")['maps']
    ready = [m['id'] for m in maps if buildable(m) and m['id'] != page.evaluate('viewer.mapId')]
    other = next((m for m in ('URB_PoliceStation', 'URB_Bar') if m in ready), ready[0] if ready else None)
    plain = dict(schema=doc['schema'], schemaVersion=1, id='1a2b3c4d-5e6f-4a1b-8c2d-3e4f5a6b7c8d', name='Car and prop',
                 floor=doc['floor'], pieces=[p for p in doc['pieces'] if p.get('from')], groups=doc['groups'], buildings=[],
                 donors=doc['donors'], mission=None)
    page.evaluate("doc => viewer.prefabApi.importFile(doc)", plain)
    assert not errors, errors
    page.close()
    if not other: return skip('prefabs', 'placed in another map: no other map is ready')
    page = open_viewer(browser, url.split('?')[0] + f'?map={other}', errors)
    answer_prepare(page)
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && Boolean(viewer.data.tileGrid?.origin)"):
        return skip('prefabs', f'placed in another map: {other} has no tile grid', page)
    count = page.evaluate('viewer.roots.size')
    # (placed under tile snap, as the user keeps pieces with a pose rule on the grid: a prefab of such pieces follows
    # the snap setting since 21 November 2026, smoothly with snap off)
    page.evaluate("viewer.setSnapMode('tile')")
    page.keyboard.press('p')
    choose(page, 'libScope', 'prefabs')
    page.wait_for_selector('#prefabList .libitem')
    page.locator('#prefabList .libitem', has_text='Car and prop').click()
    page.wait_for_function('viewer.placing()?.fromList', timeout=180000)
    page.evaluate("viewer.frame('playable')")
    canvas = page.locator('#viewport > canvas').bounding_box()
    at = (canvas['x'] + canvas['width'] * 0.6, canvas['y'] + canvas['height'] / 2)
    if page.evaluate('at=>viewer.placementProblem(at)', list(at)):
        points = [(canvas['x']+canvas['width']*x, canvas['y']+canvas['height']*y) for y in (0.5,0.6,0.7,0.4,0.3) for x in (0.6,0.7,0.5,0.8,0.4)]
        # (a place inside the map's grid if the view has one; outside it the prefab is placed with a warning, not
        # refused: plan "sturdier prefabs", R7)
        at = next((p for p in points if page.evaluate('at=>viewer.placementProblem(at)', list(p)) is None), at)
    page.mouse.move(*at)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(*at)
    page.wait_for_function('n => viewer.roots.size > n', arg=count)
    assert page.evaluate('viewer.roots.size') == count + ids['parts'] + 1
    state = page.evaluate('viewer.editState()')
    assert len(state['added']) == ids['cars'] + 1 and all(e['from']['package'] == here for e in state['added']), state['added']
    assert len({e['prefab'] for e in state['added'] if e['from']['actor'] in car['members']}) == 1
    marked, = [g for g in page.evaluate('viewer.groupList()') if g['prefab']]
    assert marked['prefab']['name'] == 'Car and prop'
    assert page.evaluate("[...viewer.roots.values()].filter(r => r.userData.source.foreign).length") == ids['parts'] + 1
    # every piece that keeps the pose rule stands on this map's grid as it stood on its own
    assert page.evaluate("[...viewer.roots.values()].filter(r => r.userData.source.added).every(r => { const m = viewer.gridNow(r.userData.source.id); return !m || m.valid; })")
    page.evaluate("viewer.setSnapMode('off')")
    page.keyboard.press('p')
    page.keyboard.press('Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Prefab smoke {RUN}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('viewer.project()?.revision === 1')
    project = page.evaluate('viewer.project().id')
    saved_groups = page.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json()).then(d => d.groups)", project)
    assert any(g.get('prefab', {}).get('name') == 'Car and prop' for g in saved_groups), saved_groups
    # reopened: the same state, the mark kept
    key = page.evaluate('viewer.projectState()')
    page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=180000)
    assert page.evaluate('viewer.projectState()') == key and not any(page.evaluate('viewer.project().carried').values())
    assert [g for g in page.evaluate('viewer.groupList()') if g['prefab']]
    page.keyboard.press('Control+b')
    page.wait_for_selector('#buildOptions:not([hidden])')
    page.locator('#buildOptionsOk').click()
    page.locator('#buildModal').wait_for(state='visible')
    page.wait_for_function("!document.getElementById('buildTitle').textContent.startsWith('Building')", timeout=600000)
    assert page.locator('#buildTitle').inner_text().startswith(f'Built Prefab smoke {RUN}'), page.locator('#buildModal').inner_text()
    build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", project)
    assert build['state'] == 'built' and build['package']['foreignPieces'] == ids['cars'] + 1, build
    assert [d['map'] for d in build['package']['donors']] == [here], build['package']['donors']
    page.locator('#buildClose').click()
    assert not errors, errors
    page.close()


def check_prefab_effects(browser, url):
    """The prefab-effects check (prefab_effects), then the prefabs it made deleted, whether it passed or not, as
    check_prefabs does: a failure leaves no prefab behind for the prefab library check, which wants a fresh folder."""
    base = url.split('?')[0]
    listed = lambda: json.loads(urllib.request.urlopen(base + 'prefabs.json', timeout=30).read())['prefabs']   # noqa: E731
    before = {p['id'] for p in listed()}
    try:
        return prefab_effects(browser, url)
    finally:
        for p in listed():
            if p['id'] not in before:
                urllib.request.urlopen(urllib.request.Request(base + f"prefabs/{quote(p['id'])}/prefab.json", method='DELETE'), timeout=30)


def prefab_effects(browser, url):
    """Effects and sounds in a prefab (effects and sounds plan, stage FX6a), on URB_Bar against check_prefabs' kind of
    test server, after it (its prefab is deleted at the end): a prop, a free effect and a sound grouped and saved as
    a prefab (schema 3, each of its kind with its source, counted, no footprint from the sound's reach); placed in
    this map (copies of their kinds, one group marked with the prefab, the effect's likeness with the cursor); then
    in another map, read from their home map, saved, reopened and built without baking."""
    errors = []
    page = open_viewer(browser, url, errors, expected=(409, 422))
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && viewer.data.exporterVersion >= 29 && viewer.data.source.file.toLowerCase().endsWith('urb_bar.upk')"):
        return skip('prefab-effects', 'URB_Bar (not a preview) of export 29 or later only', page, whole=True)
    here = page.evaluate('viewer.data.name')
    page.evaluate('viewer.setNormalEffects(true)')
    ids = page.evaluate("""(() => { viewer.effectMarkers();
      const free = kind => [...viewer.effectRoots.values()].find(r => { const o = r.userData.source; return !o.stream && o.layer === 'base' && o.kind === kind
        && !o.carriedBy && !o.landingActor && !viewer.effectState(o.id).viewOnly && (kind !== 'effect' || viewer.data.effectSystems[o.system]?.emitters.some(e => e.draw)); });
      const fx = free('effect'), snd = free('sound');
      if (!fx || !snd) return null;
      const at = fx.userData.source.location, far = r => Math.hypot(r.userData.source.location[0] - at[0], r.userData.source.location[1] - at[1]);
      const prop = [...viewer.roots.values()].filter(r => { const o = r.userData.source; return o.layer === 'base' && o.actorClass === 'XComLevelActor' && !o.hidden && !o.environment
        && !viewer.recipeOf(o.id) && !(viewer.families()?.assemblies ?? []).some(a => a.members.includes(o.actor)); }).sort((a, b) => far(a) - far(b))[0];
      return { fx: fx.userData.source.id, snd: snd.userData.source.id, prop: prop.userData.source.id,
               fxActor: fx.userData.source.actor, sndActor: snd.userData.source.actor, sndAt: snd.userData.source.location, fxAt: at }; })()""")
    if not ids: return skip('prefab-effects', 'the Bar has no free effect and sound to group', page, whole=True)
    page.evaluate("ids => { viewer.select(ids.prop); viewer.select(ids.fx, true); viewer.select(ids.snd, true); }", ids)
    page.keyboard.press('Control+g')
    assert len(page.evaluate('viewer.groupList()')) == 1
    records = page.evaluate("(() => { const r = viewer.prefabRecords(); return { tiles: r.tiles, pieces: r.pieces, groups: r.groups, donors: r.donors, left: r.left, counts: r.counts }; })()")
    assert records['left'] == [] and {k: records['counts'][k] for k in ('pieces', 'lights', 'effects', 'sounds')} == dict(pieces=1, lights=0, effects=1, sounds=1), records
    fx, = [p for p in records['pieces'] if p.get('kind') == 'effect']
    snd, = [p for p in records['pieces'] if p.get('kind') == 'sound']
    assert fx['from'] == dict(package=here, level='base', actor=ids['fxActor']) and snd['from'] == dict(package=here, level='base', actor=ids['sndActor'])
    assert all(sorted(p) == ['actor', 'from', 'kind', 'location', 'rotation'] and p['actor'].startswith(p['from']['actor'] + '_copy') for p in (fx, snd)), (fx, snd)
    # they are where they stand: the footprint spans the three places, not the sound's reach
    reach = max(abs(ids['sndAt'][k] - ids['fxAt'][k]) for k in (0, 1)) / 96 + 12
    assert max(records['tiles']) <= reach, (records['tiles'], reach)
    assert len(records['groups']) == 1 and sorted(m['added'] for m in records['groups'][0]['members']) == sorted(p['actor'] for p in records['pieces'])
    assert [d['package'] for d in records['donors']] == [here]
    saved = page.evaluate("n => viewer.savePrefab(n).then(s => ({ id: s.id, revision: s.revision }))", f'Smoke effects {RUN}')
    listed = lambda: page.evaluate("fetch('/prefabs.json').then(r => r.json())")['prefabs']
    row, = [p for p in listed() if p['id'] == saved['id']]
    assert (row['pieces'], row['lights'], row['effects'], row['sounds'], row['maps']) == (1, 0, 1, 1, [here]), row
    doc = page.evaluate('id => viewer.prefabApi.load(id)', saved['id'])
    # (effects and sounds came with schema 4; later schemas keep them)
    assert doc['schemaVersion'] >= 4 and sorted(p.get('kind', 'piece') for p in doc['pieces']) == ['effect', 'piece', 'sound']
    page.keyboard.press('p')
    choose(page, 'libScope', 'prefabs')
    page.wait_for_selector('#prefabList .libitem')
    assert '1 piece, 1 effect and 1 sound' in page.locator('#prefabList .libitem', has_text=f'Smoke effects {RUN}').get_attribute('title')

    def place(page):
        count, fxs = page.evaluate('viewer.roots.size'), page.evaluate('viewer.effectRoots.size')
        page.locator('#prefabList .libitem', has_text=f'Smoke effects {RUN}').click()
        page.wait_for_function('viewer.placing()?.fromList', timeout=180000)
        page.evaluate("viewer.frame('playable')")
        canvas = page.locator('#viewport > canvas').bounding_box()
        points = [(canvas['x'] + canvas['width'] * x, canvas['y'] + canvas['height'] * y) for y in (0.5, 0.6, 0.7, 0.4, 0.3) for x in (0.6, 0.7, 0.5, 0.8, 0.4)]
        at = next((p for p in points if page.evaluate('at=>viewer.placementProblem(at)', list(p)) is None), points[0])
        page.mouse.move(*at)
        page.wait_for_function('viewer.placing()?.ghost.visible')
        page.wait_for_function('viewer.ghostLikenesses() >= 1')      # the effect's likeness comes with the cursor
        page.mouse.click(*at)
        page.wait_for_function('n => viewer.effectRoots.size === n + 2', arg=fxs)
        assert page.evaluate('viewer.roots.size') == count + 1
        added = page.evaluate('viewer.editState().added')
        assert sorted(a.get('kind', 'piece') for a in added) == ['effect', 'piece', 'sound'], added
        assert all(a['from']['package'] == here for a in added) and {a['from']['actor'] for a in added if a.get('kind')} == {ids['fxActor'], ids['sndActor']}
        marked, = [g for g in page.evaluate('viewer.groupList()') if g['prefab']]
        assert marked['prefab']['name'] == f'Smoke effects {RUN}' and len(marked['members']) == 3, marked
        return added

    here_added = place(page)
    # each copy is its own: the copies stand apart from their originals as the prop's copy does from the prop
    assert page.evaluate("[...viewer.effectRoots.values()].filter(r => r.userData.source.added).length") == 2
    page.keyboard.press('Control+z')
    page.wait_for_function("![...viewer.effectRoots.values()].some(r => r.userData.source.added && !r.userData.deleted && r.parent)")
    assert not errors, errors
    maps = page.evaluate("fetch('/maps.json').then(r => r.json())")['maps']
    ready = [m['id'] for m in maps if buildable(m) and m['id'] != page.evaluate('viewer.mapId')]
    page.close()
    other = ready[0] if ready else None
    if other:
        page = open_viewer(browser, url.split('?')[0] + f'?map={other}', errors, expected=(409, 422))
        answer_prepare(page)
        if page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && Boolean(viewer.data.tileGrid?.origin)"):
            page.keyboard.press('p')
            choose(page, 'libScope', 'prefabs')
            page.wait_for_selector('#prefabList .libitem')
            added = place(page)
            assert page.evaluate("[...viewer.effectRoots.values()].filter(r => r.userData.source.added && r.userData.source.foreign?.package).length") == 2
            page.keyboard.press('p')
            page.keyboard.press('Control+s')
            page.wait_for_selector('#fileDialog:not([hidden])')
            type_project_name(page, f'Prefab effects smoke {RUN}')
            page.locator('#fileName').press('Enter')
            page.wait_for_function('viewer.project()?.revision === 1')
            project = page.evaluate('viewer.project().id')
            key = page.evaluate('viewer.projectState()')
            page.reload(); page.wait_for_function("window.viewer && document.querySelector('#loading').hidden && viewer.project()", timeout=180000)
            assert page.evaluate('viewer.projectState()') == key and not any(page.evaluate('viewer.project().carried').values())
            page.keyboard.press('Control+b')
            page.wait_for_selector('#buildOptions:not([hidden])')
            page.locator('#buildOptionsOk').click()
            page.locator('#buildModal').wait_for(state='visible')
            page.wait_for_function("!document.getElementById('buildTitle').textContent.startsWith('Building')", timeout=600000)
            assert page.locator('#buildTitle').inner_text().startswith(f'Built Prefab effects smoke {RUN}'), page.locator('#buildModal').inner_text()
            build = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", project)
            donor, = build['package']['donors']
            assert build['state'] == 'built' and donor['map'] == here and donor['effects'] == 2 and build['package']['foreignPieces'] == 1, build['package']
            page.locator('#buildClose').click()
        assert not errors, errors
        page.evaluate('id => viewer.prefabApi.remove(id)', saved['id'])
        page.close()
    else:
        page = open_viewer(browser, url, errors)
        page.evaluate('id => viewer.prefabApi.remove(id)', saved['id'])
        page.close()
