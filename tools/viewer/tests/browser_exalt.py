"""The EXALT view (the EXALT missions plan; a view of its own since 5 December 2026), in the browser, on a test server:
run through browser_smoke.py --only exalt on a server of its own, never the main one.

- exalt (on URB_Bar, the Police Station's capture and hold and the Liquor Store's covert extraction):
  - on Bar, which serves neither kind, the view's row and Shift+T are not there;
  - on the Police Station, Shift+T turns the view on with the header's mission switched to its data recovery (capture and hold): its
    two hold areas drawn as boxes, its arrays and reinforcement points, no pod; the Spawns view (Shift+U) shows none
    of those and none of the level's own landing. A click inside a hold area's box picks it: its panel says its place
    in the order, its box and the floor tiles it takes in (filled, as many as the compiler counts), Size dimmed; its
    east face handle dragged two tiles with tile snap (whole tiles, one undo step, the hint counting the tiles) and
    about 140 units with snap off (smoothly); its arrows move its group by whole tiles; Turns to capture typed, and
    Second chosen (the other one first: one undo step), each written as the stream's override and undone; As the map
    has it. The evac: read-only, no arrows, Delete leaving it, its panel saying it follows the landing. Two
    reinforcement points Shift+clicked are picked together; their X arrow dragged moves both by the same whole tiles,
    one undo step; box select (Enter) takes the markers inside; [ and Mirror leave a mission's points, the hint saying
    why; Delete leaves them too.
  - a mission level's own landing as a zone (Part B2, on the Police Station's data recovery): drawn in the Landing
    zones view with the header's mission, picked by a click on its badge in the normal view with the Landing zones
    switch; its panel says it is the mission's own landing and has no Long War or Plain EW tick and no copy; its arrow
    dragged writes one zone naming the level (`mission`), the evac's marker following; a second move changes that zone;
    As the level has it puts it back, the landing staying picked; Ctrl+Z.
  - a covert extraction added to Bar (Parts E4 and E5): its Missions panel row short, with a chip "0 of N placed"; ticked,
    the EXALT row comes, the view's flyout counts the donor's parts and its landing ("0 of N placed"), Points onto the
    map puts the reinforcement points that stand off Bar's grid, over no floor or in a piece on free floor tiles by
    whole tiles (one undo step); its landing starts at Bar's own landing 1, the landing's row places it there (one
    undo step) and picks it in the Landing zones view, and moved twelve tiles off it the panel notes the intro lands
    away; the landing and an array moved count 2, on the flyout and on the Missions panel's chip.
  - on the Liquor Store, the flyout lists the wave sets by what starts each with their point counts; a row's click
    picks its points (ringed), Shift+click on another adds its; a reinforcement point's panel names its sets. An
    array's panel names the reinforcements it calls; Select its points picks them; another number written as its
    values, one undo step. Ctrl+D copies an array a tile east (an added record with its template), Delete takes the
    copy away; Delete on the level's array writes it deleted (pale, Restore); the Add panel's Radar array placed with
    a click. An array and a reinforcement point picked: Ctrl+D copies the array alone, the hint naming the point left.
"""
import re

import browser_controls as bc
import browser_walls as bw

DEPTH = '() => viewer.gizmo.undoDepth()'
EXALT_KINDS = {'capturePoint', 'radar', 'operative', 'dropIn', 'evac'}


def hint_of(page):
    return page.locator('#dragHint').text_content()


def keys(page, *pressed):
    page.evaluate('document.activeElement?.blur?.()')
    for k in pressed:
        page.keyboard.press(k)
        page.wait_for_timeout(60)


def spawns(page):
    return page.evaluate('viewer.spawns()')


def entry(page, key):
    return next(s for s in spawns(page) if s['key'] == key)


def stream_overrides(page):
    return page.evaluate("viewer.editState().overrides.filter(o => o.target.level === 'stream')")


def open_views(page):
    """The Views list opened by the pointer on its button (the EXALT view's flyout is in it, under the view's row)."""
    page.mouse.move(700, 500); page.wait_for_timeout(200)
    b = page.evaluate("(() => { const r = document.querySelector('#viewsButton').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })()")
    page.mouse.move((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); page.wait_for_timeout(400)
    assert page.locator('#exaltFlyout').is_visible()


def screen_point_inside(page, box, key):
    """A screen point whose ray goes into the box `key` and near no marker (the camera put above it first)."""
    page.evaluate('''b => { const c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2]]; viewer.controls.target.set(c[0], c[2], c[1]);
        viewer.camera.position.set(c[0] + 400, c[2] + 1100, c[1] + 700); viewer.camera.lookAt(c[0], c[2], c[1]); viewer.controls.update(); }''', box)
    page.wait_for_timeout(300)
    for fx in (0.2, 0.35, 0.65, 0.8, 0.5):
        for fy in (0.25, 0.5, 0.75):
            p = page.evaluate('p => viewer.screenOf(p)', [box[0] + (box[3] - box[0]) * fx, box[1] + (box[4] - box[1]) * fy, box[5]])
            if not p: continue
            picks = page.evaluate('([x, y]) => viewer.spawnPicksAt(x, y)', p)
            if not picks['markers'] and picks['boxes'][:1] == [key]: return p
    return None


def check_exalt(browser, url, open_viewer):
    errors, result = [], {}
    base = url.split('?')[0]
    # Bar: neither kind served, no row, no key
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    assert not page.evaluate('viewer.exaltServed()') and not page.evaluate('viewer.exaltRowShown()')
    keys(page, 'Shift+T')
    assert not page.evaluate('viewer.exaltOn()') and not page.evaluate('viewer.spawnsOn()')
    page.close()
    result['police'] = police_station(browser, base, open_viewer, errors)
    result['liquor'] = liquor_store(browser, base, open_viewer, errors)
    result['levelLanding'] = level_landing(browser, base, open_viewer, errors)
    result['added'] = added_kind(browser, base, open_viewer, errors)
    assert not errors, errors
    return result


def police_station(browser, base, open_viewer, errors):
    page = open_viewer(browser, base + '?map=URB_PoliceStation', errors)
    out = {}
    assert page.evaluate('viewer.exaltServed()') and page.evaluate('viewer.exaltRowShown()')
    page.locator('#mission').select_option('0')
    keys(page, 'Shift+T')
    assert page.evaluate('viewer.exaltOn()') and page.locator('#editExalt').get_attribute('aria-pressed') == 'true'
    assert page.locator('#editSpawns').get_attribute('aria-pressed') == 'false'
    label = page.evaluate("viewer.headerMissions().find(m => m.value === document.querySelector('#mission').value)?.label")
    assert label == 'Data recovery', label
    assert hint_of(page).startswith('EXALT view: 2 hold areas'), hint_of(page)
    shown = [s for s in spawns(page) if s['marked']]
    kinds = {s['kind'] for s in shown}
    assert kinds <= EXALT_KINDS and {'capturePoint', 'radar', 'dropIn'} <= kinds, kinds
    volumes = [s for s in shown if s['kind'] == 'capturePoint' and s['role'] == 'volume']
    assert len(volumes) == 2 and all(v['box'] for v in volumes), volumes
    stream = volumes[0]['stream']
    out['shown'] = {k: sum(1 for s in shown if s['kind'] == k) for k in sorted(kinds)}
    # the Spawns view: the level's pods, none of the EXALT view's parts, none of the level's own landing
    keys(page, 'Shift+U')
    assert page.evaluate('viewer.spawnsOn()') and not page.evaluate('viewer.exaltOn()')
    landing = set(page.evaluate("s => (viewer.data.streams[s].landings ?? []).flatMap(l => (l.actors ?? []).map(a => a.path))", stream))
    in_spawns = [s for s in spawns(page) if s['marked'] and s['stream'] == stream]
    assert not any(s['kind'] in EXALT_KINDS for s in in_spawns), in_spawns
    assert not any(s['actor'] in landing for s in spawns(page)), landing
    keys(page, 'Shift+T')
    assert page.evaluate('viewer.exaltOn()')
    # a hold area: a click inside its box picks it; its panel, its floor tiles, Size dimmed
    vol = volumes[0]
    at = screen_point_inside(page, vol['box'], vol['key'])
    assert at, 'no point inside the hold area clear of the markers'
    page.mouse.move(*at); page.mouse.click(*at)
    assert page.evaluate('viewer.pickedSpawn()') == vol['key'], page.evaluate('viewer.pickedSpawn()')
    panel = page.evaluate('viewer.spawnPanelText()')
    assert re.match(r'Hold area [12] of 2', panel['title']), panel
    tiles = page.evaluate('k => viewer.holdTiles(k)', vol['key'])
    assert tiles and f'it takes in {len(tiles)} floor tile' in panel['info'], (len(tiles), panel['info'])
    assert 'Turns to capture' in panel['edit'] and 'First' in panel['edit'] and 'Second' in panel['edit'], panel
    assert 'dim' in page.locator('#editSize').get_attribute('class')
    out['tiles'] = len(tiles)
    # one hold area takes neither Delete nor Ctrl+D, and Ctrl+C says why once (KB-58): nothing changes
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    keys(page, 'Delete')
    assert "not deleted: a mission's object is the mission's own" in hint_of(page), hint_of(page)
    keys(page, 'Control+d')
    assert "not copied: a mission's object is the mission's own" in hint_of(page), hint_of(page)
    keys(page, 'Control+c')
    assert hint_of(page) == "It isn't copied: a mission's object is the mission's own", hint_of(page)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth and page.evaluate('viewer.pickedSpawn()') == vol['key']
    # its east face: whole tiles with tile snap, one undo step; smoothly with snap off
    snap0 = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.setSnapMode('tile')")
    page.wait_for_timeout(100)
    handles = page.evaluate('viewer.spawnVolumeHandles()')
    assert handles and sorted(handles) == ['x0', 'x1', 'y0', 'y1', 'z0', 'z1'], handles
    b0 = vol['box']
    mid = [(b0[1] + b0[4]) / 2, (b0[2] + b0[5]) / 2]

    def drag_east(units):
        h = page.evaluate('viewer.spawnVolumeHandles()')['x1']
        a = page.evaluate('p => viewer.screenOf(p)', [b0[3], *mid])
        b = page.evaluate('p => viewer.screenOf(p)', [b0[3] + units, *mid])
        page.mouse.move(*h)
        page.mouse.down(); page.mouse.move(h[0] + b[0] - a[0], h[1] + b[1] - a[1], steps=12)
        words = hint_of(page)
        page.mouse.up()
        return entry(page, vol['key'])['box'], words
    depth = page.evaluate(DEPTH)
    now, words = drag_east(192)
    assert all(abs(now[k] - b0[k] - (192 if k == 3 else 0)) < 1e-2 for k in range(6)), (b0, now)
    assert 'floor tile' in words, words
    assert page.evaluate(DEPTH) == depth + 1
    assert [o['box'] for o in stream_overrides(page) if o['target']['actor'] == vol['actor']] == [now], stream_overrides(page)
    keys(page, 'Control+z')
    assert not page.evaluate('viewer.spawnEdits()')
    page.evaluate("viewer.setSnapMode('off')")
    page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
    page.wait_for_timeout(100)
    now, _ = drag_east(140)
    grown = now[3] - b0[3]
    assert 115 < grown < 165 and min(grown % 24, 24 - grown % 24) > 0.01, (b0, now)
    keys(page, 'Control+z')
    assert not page.evaluate('viewer.spawnEdits()')
    page.evaluate('s => viewer.setSnapMode(s)', snap0)
    # its arrows move its group by whole tiles
    page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
    assert page.evaluate('viewer.missionGizmo().enabled')
    assert page.evaluate('v => viewer.moveMissionGroup(v.stream, v.actor, [96, 0, 0])', vol)
    assert abs(entry(page, vol['key'])['box'][0] - b0[0] - 96) < 1e-3
    keys(page, 'Control+z')
    # Turns to capture typed; Second chosen (the other first), one undo step; As the map has it
    page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
    field = page.locator('#spawnEdit .valuepair input')
    field.fill('4'); field.press('Enter')
    mine = lambda: next((o for o in stream_overrides(page) if o['target']['actor'] == vol['actor']), None)      # noqa: E731
    assert mine() and mine()['values'] == {'turnsToCapture': 4}, stream_overrides(page)
    seq = 0 if panel['title'].startswith('Hold area 1') else 1
    depth = page.evaluate(DEPTH)
    page.locator('#spawnEdit .seg button', has_text='Second' if seq == 0 else 'First').click()
    assert page.evaluate(DEPTH) == depth + 1
    values = {o['target']['actor']: o.get('values') for o in stream_overrides(page)}
    other = next(v for v in volumes if v['key'] != vol['key'])
    assert values[vol['actor']].get('sequence') == 1 - seq and values[other['actor']] == {'sequence': seq}, values
    assert page.evaluate('viewer.spawnPanelText()')['title'].startswith(f'Hold area {2 - seq} of 2')
    keys(page, 'Control+z')
    assert mine()['values'] == {'turnsToCapture': 4} and len(stream_overrides(page)) == 1, stream_overrides(page)
    page.locator('#spawnEdit button', has_text='As the map has it').click()
    assert not stream_overrides(page), stream_overrides(page)
    keys(page, 'Control+z', 'Control+z')
    assert not stream_overrides(page)
    # the evac: read-only, no arrows, Delete leaves it
    evac = next((s for s in shown if s['kind'] == 'evac'), None)
    if evac:
        page.evaluate('k => viewer.pickSpawn(k)', evac['key'])
        panel = page.evaluate('viewer.spawnPanelText()')
        assert panel['title'] == 'The evac' and 'follows the landing' in panel['info'], panel
        assert not page.evaluate('viewer.missionGizmo().enabled')
        depth = page.evaluate(DEPTH)
        keys(page, 'Delete')
        assert page.evaluate(DEPTH) == depth and not page.evaluate('viewer.spawnEdits()')
        out['evac'] = True
    # two reinforcement points Shift+clicked; their arrow moves both by whole tiles, one undo step
    page.evaluate('viewer.pickSpawn(null)')
    points = [s for s in shown if s['kind'] == 'dropIn']
    bw.look_at(page, points[0]['at'])
    pair = clickable_pair(page, points)
    assert pair, 'no two reinforcement points apart on the screen'
    for i, (key, xy) in enumerate(pair):
        page.mouse.move(*xy)
        if i == 0: page.mouse.click(*xy)
        else: page.keyboard.down('Shift'); page.mouse.click(*xy); page.keyboard.up('Shift')
    assert sorted(page.evaluate('viewer.spawnPicks()')) == sorted(k for k, _ in pair), page.evaluate('viewer.spawnPicks()')
    assert page.evaluate('viewer.spawnPanelText()')['title'] == '2 picked: 2 drop-in points', page.evaluate('viewer.spawnPanelText()')
    before = {k: entry(page, k)['at'] for k, _ in pair}
    bw.look_at(page, page.evaluate('viewer.missionGizmo().at'))
    depth = page.evaluate(DEPTH)
    x, y, ux, uy = bc.arrow(page, page.evaluate('viewer.missionGizmo().at'), 'viewer.missionGizmo().axis')
    page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + ux * 160, y + uy * 160, steps=10); page.mouse.up()
    page.wait_for_timeout(150)
    moved = [[entry(page, k)['at'][i] - before[k][i] for i in range(3)] for k, _ in pair]
    # (to a hundredth: the map keeps -863.9998 for -864)
    assert all(abs(a - b) < 1e-2 for a, b in zip(*moved)) and abs(moved[0][0]) > 90 and abs(moved[0][0] / 96 - round(moved[0][0] / 96)) < 1e-3, moved
    assert page.evaluate(DEPTH) == depth + 1
    keys(page, 'Control+z')
    assert not page.evaluate('viewer.spawnEdits()')
    # [ and Mirror leave a mission's points, the hint saying why; Delete leaves them
    keys(page, '[')
    assert hint_of(page).startswith('Nothing turned'), hint_of(page)
    keys(page, 'Alt+X')
    assert hint_of(page).startswith('Nothing mirrored'), hint_of(page)
    keys(page, 'Delete')
    assert "mission's object" in hint_of(page) and page.evaluate(DEPTH) == depth, hint_of(page)
    # box select takes the markers inside
    a, b = (entry(page, k)['at'] for k, _ in pair)
    page.evaluate('viewer.pickSpawn(null)')
    page.evaluate('b => viewer.setPickBox(b)', [min(a[0], b[0]) - 20, min(a[1], b[1]) - 20, min(a[2], b[2]) - 20,
                                                 max(a[0], b[0]) + 20, max(a[1], b[1]) + 20, max(a[2], b[2]) + 20])
    inside = page.locator('#boxBarText').inner_text()
    assert re.match(r'\d+ inside: ', inside), inside
    keys(page, 'Enter')
    picked = page.evaluate('viewer.spawnPicks()')
    assert {k for k, _ in pair} <= set(picked), (picked, pair)
    out['boxed'] = len(picked)
    page.evaluate('viewer.pickSpawn(null)')
    keys(page, 'Shift+T')
    assert not page.evaluate('viewer.exaltOn()') and not page.evaluate('viewer.spawnsOn()')
    page.close()
    return out


def clickable_pair(page, points):
    """Two markers whose screen points are on the canvas, apart, each the nearest marker to its own point."""
    found = []
    for s in spawns(page):
        if s['key'] not in {p['key'] for p in points} or not s['screen']: continue
        x, y = s['screen']
        if not (40 < x < 1200 and 80 < y < 900): continue
        if page.evaluate('([x, y]) => viewer.spawnPicksAt(x, y)', [x, y])['markers'][:1] != [s['key']]: continue
        if any(abs(x - fx) + abs(y - fy) < 40 for _, (fx, fy) in found): continue
        found.append((s['key'], (x, y)))
        if len(found) == 2: return found
    return None


def liquor_store(browser, base, open_viewer, errors):
    page = open_viewer(browser, base + '?map=URB_LiquorStore', errors)
    out = {}
    page.evaluate('viewer.setExaltShown(true)')
    assert page.evaluate('viewer.exaltOn()')
    label = page.evaluate("viewer.headerMissions().find(m => m.value === document.querySelector('#mission').value)?.label")
    assert label == 'Covert extraction', label
    shown = [s for s in spawns(page) if s['marked']]
    arrays = [s for s in shown if s['kind'] == 'radar' and s['layer'] == 'stream']
    assert len(arrays) >= 2, arrays
    # the wave sets by what starts each, a row's click picking its points (ringed); Shift+click adds another's
    rows = [r for r in page.evaluate('viewer.exaltFlyout()') if r['set']]
    assert rows and any(r['text'].startswith('By turns') for r in rows) and any(r['text'].startswith('Array ') for r in rows), rows
    out['sets'] = [r['text'] for r in rows]
    open_views(page)
    page.locator(f'#exaltFlyout button[data-set="{rows[0]["set"]}"]').click()
    count = int(rows[0]['count'])
    picked = page.evaluate('viewer.spawnPicks()')
    assert len(picked) == count and page.evaluate('viewer.pickedWaveSet()') == rows[0]['set'], (picked, rows[0])
    ringed = page.evaluate('viewer.spawnLayer.children.filter(m => m.userData.ring).map(m => m.userData.spawn)')
    assert sorted(ringed) == sorted(picked), (ringed, picked)
    assert page.locator(f'#exaltFlyout button[data-set="{rows[0]["set"]}"]').get_attribute('class') == 'on'
    page.locator(f'#exaltFlyout button[data-set="{rows[1]["set"]}"]').click(modifiers=['Shift'])
    more = page.evaluate('viewer.spawnPicks()')
    page.mouse.move(700, 500)
    assert set(picked) < set(more), (picked, more)
    # a reinforcement point's panel names its sets
    page.evaluate('k => viewer.pickSpawn(k)', picked[0])
    info = page.evaluate('viewer.spawnPanelText()')['info']
    assert 'Wave sets' in info and rows[0]['text'] in info, info
    # an array: its reinforcements, Select its points, another number
    arr = arrays[0]
    page.evaluate('k => viewer.pickSpawn(k)', arr['key'])
    panel = page.evaluate('viewer.spawnPanelText()')
    assert 'Its reinforcements' in panel['info'] and 'Select its points' in panel['edit'], panel
    page.locator('#spawnEdit button', has_text='Select its points').click()
    assert len(page.evaluate('viewer.spawnPicks()')) > 1 and page.evaluate('viewer.pickedWaveSet()'), page.evaluate('viewer.spawnPicks()')
    page.evaluate('k => viewer.pickSpawn(k)', arr['key'])
    select = page.locator('#spawnEdit select')
    numbers = select.evaluate('s => [...s.options].map(o => o.value)')
    now = select.input_value()
    other = next(n for n in numbers if n != now)
    depth = page.evaluate(DEPTH)
    select.select_option(other)
    assert page.evaluate(DEPTH) == depth + 1
    assert [o['values'] for o in stream_overrides(page)] == [{'array': int(other)}], stream_overrides(page)
    keys(page, 'Control+z')
    assert not stream_overrides(page)
    # Ctrl+D: a copy a tile east, an added record; Delete takes the copy away
    page.evaluate('k => viewer.pickSpawn(k)', arr['key'])
    keys(page, 'Control+d')
    copy = page.evaluate('viewer.pickedSpawn()')
    c = entry(page, copy)
    assert c['layer'] == 'added' and c['marked'] and abs(c['at'][0] - arr['at'][0] - 96) < 1e-3, c
    added = page.evaluate("viewer.editState().added.filter(a => a.kind === 'radar')")
    assert len(added) == 1 and added[0]['from'] == {'package': arr['stream'], 'level': 'stream', 'actor': arr['actor']}, added
    keys(page, 'Delete')
    assert not page.evaluate("viewer.editState().added.filter(a => a.kind === 'radar')")
    # Delete on the level's array: written deleted, drawn pale, Restore
    page.evaluate('k => viewer.pickSpawn(k)', arr['key'])
    keys(page, 'Delete')
    assert [o.get('deleted') for o in stream_overrides(page)] == [True], stream_overrides(page)
    assert entry(page, arr['key'])['marked'] and entry(page, arr['key'])['deleted']
    page.evaluate('k => viewer.pickSpawn(k)', arr['key'])
    page.locator('#spawnEdit button', has_text='Restore').click()
    assert not stream_overrides(page), stream_overrides(page)
    keys(page, 'Control+z', 'Control+z')
    assert not stream_overrides(page)
    # the Add panel's Radar array, placed with a click
    assert 'Radar array' in page.evaluate('viewer.spawnAddEntries().map(e => e.name)')
    page.evaluate('viewer.pickSpawn(null)')
    bw.look_at(page, arr['at'])
    page.evaluate("viewer.startSpawnPlacing('radar')")
    x, y = page.evaluate("(() => { const r = viewer.renderer.domElement.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    page.mouse.click(x + 60, y + 30)
    added = page.evaluate("viewer.editState().added.filter(a => a.kind === 'radar')")
    assert len(added) == 1 and entry(page, page.evaluate('viewer.pickedSpawn()'))['layer'] == 'added', added
    keys(page, 'Control+z')
    # an array and a reinforcement point picked: Ctrl+D copies the array alone, the hint naming the point left
    point = next(s for s in shown if s['kind'] == 'dropIn')
    page.evaluate('ks => viewer.pickSpawns(ks)', [arr['key'], point['key']])
    keys(page, 'Control+d')
    assert len(page.evaluate("viewer.editState().added.filter(a => a.kind === 'radar')")) == 1
    assert 'drop-in point not copied' in hint_of(page), hint_of(page)
    keys(page, 'Control+z')
    out['arrays'] = len(arrays)
    page.close()
    return out


BADGE_OF = """id => { let b = null; viewer.landingLayer.traverse(o => { if (o.userData.zoneBadge && o.parent?.userData.zoneId === id) b = o; });
  return b && viewer.screenOf([b.position.x, b.position.z, b.position.y]); }"""


def level_landing(browser, base, open_viewer, errors):
    """A mission level's own landing as a zone (Part B2), on the Police Station's data recovery."""
    page = open_viewer(browser, base + '?map=URB_PoliceStation', errors)
    out = {}
    assert page.evaluate('viewer.levelZones()') == []          # (the header's first mission, its abduction, brings none)
    cnh = page.evaluate("viewer.headerMissions().find(m => m.label === 'Data recovery').value")
    page.locator('#mission').select_option(cnh)
    level = page.evaluate('viewer.levelZones()')
    assert len(level) == 1 and level[0]['level'] == 'URB_PoliceStation_CNH' and not level[0]['saved'], level
    lz = level[0]
    zones = page.evaluate('viewer.zones()')
    evac = lambda: next(s for s in spawns(page) if s['kind'] == 'evac')['at']      # noqa: E731
    evac0 = evac()
    # the normal view with the Landing zones switch: a click on its badge picks it
    page.evaluate('viewer.setNormalZones(true)')
    bw.look_at(page, lz['zone']['location'])
    at = page.evaluate(BADGE_OF, lz['id'])
    assert at, 'no badge for the level\'s landing'
    page.mouse.click(*at)
    assert page.evaluate('viewer.pickedZone()') == lz['id'] and not page.evaluate('viewer.zonesOn()'), page.evaluate('viewer.pickedZone()')
    page.evaluate('viewer.setZonesShown(true)')
    page.evaluate('id => viewer.pickZone(id)', lz['id'])
    assert page.locator('#landingTitle').text_content() == "Data recovery's own landing"
    info = page.locator('#landingInfo').text_content()
    assert "the squad lands here on that mission; Long War's lines are not used on it" in info, info
    assert page.locator('#landingPanel .landingusers').is_hidden() and page.locator('#landingCopy').is_disabled()
    assert page.locator('#landingDelete').is_disabled() and page.locator('#landingPlay').is_hidden()
    keys(page, 'Control+d')
    assert page.evaluate('viewer.zones()') == zones and hint_of(page).startswith('Not copied'), hint_of(page)
    # its arrow dragged: one zone naming the level, the evac following
    snap0 = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.setSnapMode('tile')")
    bw.look_at(page, page.evaluate('viewer.zoneGizmo().at'))
    depth = page.evaluate(DEPTH)
    x, y, ux, uy = bc.arrow(page, page.evaluate('viewer.zoneGizmo().at'), 'viewer.zoneGizmo().axis')
    page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + ux * 160, y + uy * 160, steps=10); page.mouse.up()
    page.wait_for_timeout(150)
    assert page.evaluate(DEPTH) == depth + 1
    mine = [z for z in page.evaluate('viewer.zones()') if z.get('mission')]
    assert len(mine) == 1 and mine[0]['mission'] == 'URB_PoliceStation_CNH' and set(mine[0]) == {'id', 'location', 'direction', 'kind', 'mission'}, mine
    moved = mine[0]['location'][0] - lz['zone']['location'][0]
    assert abs(moved) > 90 and abs(moved / 96 - round(moved / 96)) < 1e-3, mine
    assert page.evaluate('viewer.pickedZone()') == mine[0]['id']
    assert abs(evac()[0] - evac0[0] - moved) < 1e-2 and abs(evac()[1] - evac0[1]) < 1e-2, (evac0, evac())
    assert 'Moved from where URB_PoliceStation_CNH has it' in page.locator('#landingInfo').text_content()
    # a turn changes that zone, no second one
    keys(page, ']')
    mine = [z for z in page.evaluate('viewer.zones()') if z.get('mission')]
    assert len(mine) == 1 and mine[0]['direction'] != lz['zone']['direction'], mine
    # As the level has it: the zone gone, the landing still picked where the level has it
    page.locator('#landingDelete').click()
    assert not [z for z in page.evaluate('viewer.zones()') if z.get('mission')]
    assert page.evaluate('viewer.pickedZone()') == lz['id'] and evac() == evac0, (page.evaluate('viewer.pickedZone()'), evac())
    keys(page, 'Control+z')
    assert len([z for z in page.evaluate('viewer.zones()') if z.get('mission')]) == 1
    keys(page, 'Control+z', 'Control+z')
    assert not [z for z in page.evaluate('viewer.zones()') if z.get('mission')] and evac() == evac0
    page.evaluate('s => viewer.setSnapMode(s)', snap0)
    out['moved'] = moved
    page.close()
    return out


ROW_OF = """label => { const row = [...document.querySelectorAll('#missionsList .missionrow')].find(r => r.querySelector('strong').textContent === label);
  return row && { chip: row.querySelector('.chip')?.textContent ?? null, words: row.querySelector('small').textContent, ticked: row.querySelector('input').checked }; }"""


def added_kind(browser, base, open_viewer, errors):
    """A covert extraction added to Bar (Parts E4 and E5): the Missions panel's chip, the flyout's count, Points onto the
    map and the landing's row."""
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    out = {}
    label = 'Covert extraction (added)'
    page.evaluate('viewer.showMissions()')
    page.wait_for_selector('#missionsDialog:not([hidden])')
    row = page.evaluate(ROW_OF, label)
    assert row and row['chip'] and row['chip'].startswith('0 of ') and row['chip'].endswith(' placed'), row
    assert 'EXALT view' in row['words'] and len(row['words']) < 200, row
    total = int(row['chip'].split()[2])
    page.locator('#missionsList .missionrow', has_text=label).locator('input').check()
    page.locator('#missionsOk').click()
    assert page.evaluate('viewer.exaltServed()') and page.evaluate('viewer.exaltRowShown()')
    page.evaluate('viewer.setExaltShown(true)')
    assert page.evaluate("document.querySelector('#mission').value") == 'kind:CovertOpsExtraction'
    flyout = lambda: page.evaluate('viewer.exaltFlyout()')      # noqa: E731
    texts = [r['text'] for r in flyout()]
    assert f'Covert extraction (added) · 0 of {total} placed' in texts, texts
    # (its landing, not placed, starts at Bar's own landing 1 as the zones have it, where the intro lands)
    lz = page.evaluate('viewer.levelZones()')
    first = page.evaluate('viewer.zones()')[0]
    assert len(lz) == 1 and not lz[0]['saved'] and lz[0]['zone']['location'] == first['location'] \
        and lz[0]['zone']['direction'] == first['direction'], (lz, first)
    landing = next(r for r in flyout() if r['text'] == 'Its landing')
    assert landing['count'] == '0 of 1', landing
    assert any(r['text'] == 'Reinforcement points' for r in flyout()), texts
    # Points onto the map: the reinforcement points standing off the grid, over no floor or in a piece, onto free
    # floor tiles by whole tiles, one undo step
    open_views(page)
    depth = page.evaluate(DEPTH)
    page.locator('#exaltFlyout button', has_text='Points onto the map').click()
    page.mouse.move(700, 500)
    moves = [m for m in page.evaluate('viewer.spawnEdits()') if m.get('stream') == 'URB_ResearchOutpost_CovExt']
    if moves:
        assert page.evaluate(DEPTH) == depth + 1 and hint_of(page).startswith('Put '), hint_of(page)
        records = {o['actor']: o for o in page.evaluate("viewer.data.donors.CovertOpsExtraction.missionObjects")}
        for m in moves:
            d = [m['location'][k] - records[m['actor']]['location'][k] for k in range(3)]
            assert all(abs(d[k] / (96 if k < 2 else 64) - round(d[k] / (96 if k < 2 else 64))) < 1e-3 for k in range(3)), (m, d)
        assert sorted(page.evaluate('viewer.spawnPicks()')) == sorted(f"URB_ResearchOutpost_CovExt|{m['actor']}" for m in moves)
        keys(page, 'Control+z')
        assert not page.evaluate('viewer.spawnEdits()')
    out['ontoMap'] = len(moves)
    # the landing's row picks it in the Landing zones view; turned, it counts; an array moved counts
    open_views(page)
    depth = page.evaluate(DEPTH)
    page.locator('#exaltFlyout button', has_text='Its landing').click()
    page.mouse.move(700, 500)
    mine = [z for z in page.evaluate('viewer.zones()') if z.get('mission')]
    assert len(mine) == 1 and mine[0]['mission'] == 'URB_ResearchOutpost_CovExt' and mine[0]['location'] == first['location'], mine
    assert page.evaluate(DEPTH) == depth + 1 and page.evaluate('viewer.zonesOn()') and page.evaluate('viewer.pickedZone()') == mine[0]['id']
    assert page.locator('#landingInfo').text_content().count('Placed: the Build puts URB_ResearchOutpost_CovExt') == 1
    assert page.locator('#landingNotes').is_hidden() or 'tiles from the map' not in page.locator('#landingNotes').text_content()
    keys(page, ']')
    assert [z['mission'] for z in page.evaluate('viewer.zones()') if z.get('mission')] == ['URB_ResearchOutpost_CovExt']
    # moved twelve tiles off, the panel notes the intro's dropship lands away from it (stream_edits.py intro_apart)
    page.evaluate("z => viewer.setZones(viewer.zones().map(v => v.id === z.id ? { ...v, location: [v.location[0] + 12 * 96, v.location[1], v.location[2]] } : v))", mine[0])
    page.evaluate('id => viewer.pickZone(id)', mine[0]['id'])
    assert '12 tiles from the map\'s landing 1' in page.locator('#landingNotes').text_content(), page.locator('#landingNotes').text_content()
    keys(page, 'Control+z')
    page.evaluate('viewer.setExaltShown(true)')
    arr = next(s for s in spawns(page) if s['marked'] and s['kind'] == 'radar' and s['layer'] == 'donor')
    assert page.evaluate('a => viewer.moveMissionGroup(a.stream, a.actor, [96, 0, 0])', arr)
    texts = [r['text'] for r in flyout()]
    assert f'Covert extraction (added) · 2 of {total} placed' in texts, texts
    page.evaluate('viewer.showMissions()')
    page.wait_for_selector('#missionsDialog:not([hidden])')
    row = page.evaluate(ROW_OF, label)
    assert row['chip'] == f'2 of {total} placed' and row['ticked'], row
    page.locator('#missionsCancel').click()
    out['placed'] = row['chip']
    page.close()
    return out
