"""The EXALT view (the EXALT missions plan; a view of its own since 5 December 2026), in the browser, on a test server:
run through browser_smoke.py --only exalt on a server of its own, never the main one.

- exalt (on URB_Bar, the Police Station's capture and hold and the Liquor Store's covert extraction):
  - on Bar, which serves neither kind, the view's row and Shift+T are not there;
  - on the Police Station, Shift+T turns the view on with the header's mission switched to its data recovery (capture and hold): its
    two hold areas drawn as boxes, its arrays and reinforcement points, no pod; the Spawns view (Shift+U) shows none
    of those and none of the level's own landing. A click inside a hold area's box picks it: its panel says its place
    in the order, its box and the floor tiles it takes in (filled, as many as the compiler counts), Size dimmed; its
    east face handle dragged two tiles with tile snap (whole tiles, one undo step, the hint counting the tiles) and
    about 140 units with snap off (smoothly); its arrows move its group by whole tiles; Turns to capture typed,
    written as the stream's override, and no Order buttons (a swapped order loses the mission: F-339); As the map
    has it. The evac: read-only, no arrows, Delete leaving it, its panel saying it follows the landing. Two
    reinforcement points Shift+clicked are picked together; their X arrow dragged moves both by the same whole tiles,
    one undo step; box select (Enter) takes the markers inside; [ and Mirror leave a mission's points, the hint saying
    why; Delete writes both deleted (their stages' lists written anew without them: the EXALT stages plan, D8), one
    undo step.
  - a mission level's own landing (Part B2 and the Skyranger place plan's E1 to E3, on the Police Station's data
    recovery): drawn where the level has it while no zone ticks it, picked by a click on its badge in the normal view
    with the Landing zones switch; its panel says where it stands, with no Long War or Plain EW tick, no copy and no
    delete; its arrow dragged writes one zone of its own ticked for the level (`mission: [level]`, `lwr: false`), the
    evac's marker following, the zone's panel showing the tick; a turn changes that zone; the tick moved to zone 1 takes
    it from the zone of its own and the evac follows; the zone with the tick deleted, the landing is back where the
    level has it; Ctrl+Z.
  - a covert extraction added to Bar (the EXALT stages plan; Parts E4 and E5): its Missions panel row with a chip
    "8 to place" (its landing, the operative's start, three arrays, a point in each of five stages); ticked, the EXALT
    row comes, the list (the Views list wider while it is open) has a row for each part needed and each stage, each
    warning, and nothing of Research Outpost is drawn; its landing's Place ticks it on the zone of Bar's own landing 1
    (one undo step) and picks that zone in the Landing zones view, the list's row naming the zone, and ticked on a
    zone twelve tiles off it the panel notes the intro lands away;
    the operative's start placed by its Place and a click on the floor, three arrays by Add and a click each (each a
    number of its own), points of each stage by its + and clicks (the place mode staying on till Esc), each drawn in
    its stage's colour; then nothing is short, on the list and on the Missions panel's chip ("Placed"); an added
    point's panel says its stage in words (Wave 1) and its Stage switch moves it to another (one undo step).
  - a data recovery added to Bar: each hold area placed by its row's Place and a click starts at Police Station's size
    for it (7 by 6 and 4 by 6 tiles), 256 up from the floor.
  - on the Liquor Store, the list's stages as waves, Wave 1 (the first to come under Long War) at the top, with their
    point counts; a row's click picks its points
    (ringed), Shift+click on another adds its; a reinforcement point's panel names its stage. An array's panel names
    the reinforcements it calls; Select its points picks them; another number written as its values, one undo step.
    Ctrl+D copies an array a tile east (an added record with its template), Delete takes the copy away; Delete on the
    level's array writes it deleted (pale, Restore); the Add panel's Radar array placed with a click. An array and a
    reinforcement point picked: Ctrl+D copies both, the point a point of its stage.
"""
import math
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


def model_drawn(page, key, seconds=60):
    """The entry `key` once its model is drawn (exalt_models.js: read from the server, built), waiting for it."""
    for _ in range(seconds * 4):
        e = entry(page, key)
        if e['model']: return e
        page.wait_for_timeout(250)
    raise AssertionError(f'no model drawn for {key}')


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
    assert hint_of(page).startswith('EXALT view: its list'), hint_of(page)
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
    assert 'Turns to capture' in panel['edit'] and 'Second' not in panel['edit'], panel      # (no Order: F-339)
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
    # with snap off too, a hold area's side goes to the tile lines (whole tiles only, 8 December 2026)
    page.evaluate("viewer.setSnapMode('off')")
    page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
    page.wait_for_timeout(100)
    now, _ = drag_east(140)
    assert abs(now[3] - b0[3] - 96) < 1e-2, (b0, now)
    keys(page, 'Control+z')
    assert not page.evaluate('viewer.spawnEdits()')
    # its arrows move its group by whole tiles
    page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
    assert page.evaluate('viewer.missionGizmo().enabled')
    assert page.evaluate('v => viewer.moveMissionGroup(v.stream, v.actor, [96, 0, 0])', vol)
    assert abs(entry(page, vol['key'])['box'][0] - b0[0] - 96) < 1e-3
    keys(page, 'Control+z')
    # its capture point moves by itself within the area, with its camera point, by whole tiles, held inside the box;
    # the west side then stops at it
    point = next(s for s in spawns(page) if s['group'] == vol['group'] and s['role'] == 'captured')
    camera = next((s for s in spawns(page) if s['group'] == vol['group'] and s['role'] == 'camera'), None)
    page.evaluate('k => viewer.pickSpawn(k)', point['key'])
    assert 'within its hold area' in page.evaluate('viewer.spawnPanelText()')['info'], page.evaluate('viewer.spawnPanelText()')
    depth = page.evaluate(DEPTH)
    assert page.evaluate('p => viewer.moveMissionGroup(p.stream, p.actor, [-96, 0, 0])', point)
    assert page.evaluate(DEPTH) == depth + 1
    assert abs(entry(page, point['key'])['at'][0] - point['at'][0] + 96) < 1e-3
    assert entry(page, vol['key'])['box'] == b0, entry(page, vol['key'])['box']
    if camera: assert abs(entry(page, camera['key'])['at'][0] - camera['at'][0] + 96) < 1e-3
    # (snap off now: smoothly, its model's west edge held at the west side; the model, its stream's piece, drawn in
    # place of its marker, the marker at the model's middle: the transmitter's mesh fills the tile its corner begins)
    shown_point = model_drawn(page, point['key'])
    off = [shown_point['marker'][k] - shown_point['at'][k] for k in range(2)]
    assert all(40 < v < 56 for v in off), shown_point
    page.evaluate('p => viewer.moveMissionGroup(p.stream, p.actor, [-96 * 40, 0, 0])', point)
    at = entry(page, point['key'])['at']
    assert b0[0] - 8 <= at[0] < b0[0] and at[0] - b0[0] != -96, (b0, at)       # held at the west side by its model
    page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
    page.wait_for_timeout(100)
    h = page.evaluate('viewer.spawnVolumeHandles()')['x0']
    a = page.evaluate('p => viewer.screenOf(p)', [b0[0], *mid])
    b = page.evaluate('p => viewer.screenOf(p)', [b0[0] + 300, *mid])
    page.mouse.move(*h); page.mouse.down(); page.mouse.move(h[0] + b[0] - a[0], h[1] + b[1] - a[1], steps=12); page.mouse.up()
    assert abs(entry(page, vol['key'])['box'][0] - b0[0]) < 1e-3, (entry(page, vol['key'])['box'], at)       # stopped at its model
    while page.evaluate(DEPTH) > depth:
        keys(page, 'Control+z')
    assert not page.evaluate('viewer.spawnEdits()'), page.evaluate('viewer.spawnEdits()')
    page.evaluate('s => viewer.setSnapMode(s)', snap0)
    # Turns to capture typed; no Order to choose (F-339); As the map has it
    page.evaluate('k => viewer.pickSpawn(k)', vol['key'])
    field = page.locator('#spawnEdit .valuepair input')
    field.fill('4'); field.press('Enter')
    mine = lambda: next((o for o in stream_overrides(page) if o['target']['actor'] == vol['actor']), None)      # noqa: E731
    assert mine() and mine()['values'] == {'turnsToCapture': 4}, stream_overrides(page)
    assert page.locator('#spawnEdit button', has_text='Second').count() == 0, page.evaluate('viewer.spawnPanelText()')
    assert 'The mission opens it ' in page.evaluate('viewer.spawnPanelText()')['info']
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
    # [ and Mirror leave a mission's points, the hint saying why; Delete writes both deleted (D8), one undo step
    keys(page, '[')
    assert hint_of(page).startswith('Nothing turned'), hint_of(page)
    keys(page, 'Alt+X')
    assert hint_of(page).startswith('Nothing mirrored'), hint_of(page)
    keys(page, 'Delete')
    assert sorted(o['target']['actor'] for o in stream_overrides(page) if o.get('deleted')) == sorted(entry(page, k)['actor'] for k, _ in pair), stream_overrides(page)
    assert page.evaluate(DEPTH) == depth + 1
    keys(page, 'Control+z')
    assert not stream_overrides(page)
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
    # in the normal view a click on a level's capture point, its stream's piece, picks the hold area's capture point
    # (its arrows, the tile grid round it), not the stream's piece; one under a roof or a piece in front of it isn't
    # (the floors cut to the first storey: the encoder stands indoors) (9 December 2026)
    page.evaluate('viewer.setNormalSpawns(false)')
    page.locator('#floor button[data-value="1"]').click()
    spot = None
    for cp in (s for s in spawns(page) if s['role'] == 'captured'):
        bw.look_at(page, cp['at'])
        for up in (40, 70, 100, 20):
            p = page.evaluate('p => viewer.screenOf(p)', [*cp['marker'][:2], cp['at'][2] + up])
            if p and page.evaluate('([x, y]) => viewer.exaltModelAt(x, y)', p) == cp['key']:
                spot, point = p, cp
                break
        if spot: break
    assert spot, "no point on a capture point's model picks it"
    page.mouse.click(*spot)
    assert page.evaluate('viewer.pickedSpawn()') == point['key'] and not page.evaluate('viewer.gizmo.selection().length'), page.evaluate('viewer.pickedSpawn()')
    assert page.evaluate('viewer.missionGizmo().enabled')
    grid = page.evaluate('viewer.tileGrid()')
    assert grid and len(grid['tiles']) == 1, grid       # (the encoder's or transmitter's mesh fills one tile)
    keys(page, 'Escape')
    assert page.evaluate('viewer.pickedSpawn()') is None
    page.locator('#floor button[data-value="all"]').click()
    out['addedFloor'] = added_floor_hold(page, vol)
    clear_layout(page, reopen=True)
    page.close()
    return out


def clear_layout(page, reopen=False):
    """Clear only the current mission, including copies. A kept objective can be placed again after reopening."""
    before = page.evaluate('viewer.editState()')
    listed = page.evaluate('viewer.exaltList()')
    depth = page.evaluate(DEPTH)
    open_views(page)
    if reopen:
        page.locator('#clearExalt').press('Enter')
    else:
        page.locator('#clearExalt').click()
    assert page.evaluate(DEPTH) == depth + 1
    cleared = page.evaluate('viewer.editState()')
    assert page.locator('#clearExalt').is_disabled()
    assert not any(s['count'] for s in page.evaluate('viewer.exaltList().stages'))
    assert not any(s['marked'] or s['model'] for s in spawns(page)
                   if s['stream'] == listed['stream'] and s['kind'] in EXALT_KINDS - {'evac'})
    assert not [a for a in cleared['added'] if a.get('from', {}).get('package') == listed['stream']]
    for key in ('missions', 'landingZones', 'exaltCleanup'):
        assert cleared.get(key) == before.get(key)
    if listed['added']:
        assert not stream_overrides(page)
    else:
        assert not page.locator('#exaltShowDeleted').is_checked()
        assert all(o['deleted'] for o in stream_overrides(page))
    page.keyboard.press('Control+z')  # Undo immediately, without moving focus first.
    assert page.evaluate('viewer.editState()') == before
    assert page.evaluate('viewer.exaltList()') == listed
    if not reopen:
        return
    keys(page, 'Control+y')
    page.evaluate('async () => { await viewer.applyState(viewer.editState()); viewer.setExaltShown(true); }')
    assert page.evaluate('viewer.editState()') == cleared
    assert not any(s['marked'] or s['model'] for s in spawns(page) if s['kind'] == 'capturePoint')
    for part in ('hold:1', 'operative'):
        open_views(page)
        row = page.locator(f'#exaltFlyout [data-part="{part}"]')
        row.get_by_role('button', name='Place', exact=True).click()
        page.mouse.move(700, 500)
        page.evaluate('viewer.placeSpawn(innerWidth / 2, innerHeight / 2)')
        assert next(p for p in page.evaluate('viewer.exaltList().parts') if p['id'] == part)['ok']
    assert any(s['model'] for s in spawns(page) if s['role'] == 'captured')


def added_floor_hold(page, vol):
    """Move a hold above the car park and open the saved state again. The added plate is its only floor."""
    x, y, z = 2016, -1536, 464
    key = vol['key']
    box = [x, y, z, x+96, y+96, z+192]
    edit = dict(target=dict(package=vol['stream'], level='stream', actor=vol['actor']), box=box)
    plate = dict(id='0c0ffee0-0000-4000-8000-000000000001', actor='TheWorld.PersistentLevel.Cover_copy1',
                 template=dict(kind='cover', version=1), cover=dict(type='floor', size=[192, 96]),
                 location=[x, y, z], rotation=[0, 0, 0])

    def show(parts):
        page.evaluate("""async state => {
            await viewer.applyState({ ...viewer.editState(), ...state });
            viewer.setExaltShown(true);
        }""", dict(overrides=[edit], added=parts))
        page.evaluate('k=>viewer.pickSpawn(k)', key)
        return page.evaluate('k=>viewer.holdTiles(k)', key)

    assert show([]) == []
    assert show([plate]) == [[39, 10, 8]]
    info = page.evaluate('viewer.spawnPanelText().info')
    assert '1 floor tile (filled)' in info and 'all at 464 up' in info, info
    # The second tile of the same plate comes in as the white handle crosses it.
    assert screen_point_inside(page, box, key)
    page.evaluate("viewer.setSnapMode('tile')")
    h = page.evaluate("viewer.spawnVolumeHandles().x1")
    a, b = [page.evaluate('p=>viewer.screenOf(p)', [x+dx, y+48, z+96]) for dx in (96, 192)]
    page.mouse.move(*h)
    page.mouse.down()
    page.mouse.move(h[0]+b[0]-a[0], h[1]+b[1]-a[1], steps=12)
    assert '2 floor tiles' in hint_of(page), hint_of(page)
    page.mouse.up()
    for keypress, expected in (('Control+z', 1), ('Control+y', 2)):
        keys(page, keypress)
        assert len(page.evaluate('k=>viewer.holdTiles(k)', key)) == expected
    page.evaluate('async () => { await viewer.applyState(viewer.editState()); viewer.setExaltShown(true); }')
    assert page.evaluate('k=>viewer.holdTiles(k)', key) == [[39, 10, 8], [40, 10, 8]]
    assert show([]) == []
    return 2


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
    # the list's stages by what starts each (a kept mission: nothing short), a row's click picking its points
    # (ringed); Shift+click adds another's
    listed = page.evaluate('viewer.exaltList()')
    assert listed['missing'] == 0 and not listed['added'], listed
    rows = [r for r in page.evaluate('viewer.exaltFlyout()') if r['stage']]
    # (a covert extraction's sets as its waves, Wave 1 at the top: the first to come under Long War's clock)
    assert rows and [r['text'][:6] for r in rows] == ['Wave %d' % (k + 1) for k in range(len(rows))], rows
    assert all(not r['warn'] and r['button'] == '+' and 'usually' in r['count'] for r in rows), rows
    out['stages'] = [r['text'] for r in rows]
    open_views(page)
    assert page.evaluate("document.querySelector('#exaltFlyout').closest('.viewrows').offsetWidth") >= 368
    stage0 = f'#exaltFlyout .exaltrow[data-stage="{rows[0]["stage"]}"]'
    page.locator(stage0).locator('.exaltname').click()
    count = int(rows[0]['count'].split()[0])
    picked = page.evaluate('viewer.spawnPicks()')
    assert len(picked) == count and page.evaluate('viewer.pickedWaveSet()').endswith(rows[0]['stage']), (picked, rows[0])
    ringed = page.evaluate('viewer.spawnLayer.children.filter(m => m.userData.ring && m.userData.ring.material.color.getHex() === 0x82d5ce).map(m => m.userData.spawn)')
    assert sorted(ringed) == sorted(picked), (ringed, picked)
    assert 'on' in page.locator(stage0).get_attribute('class')
    page.locator(f'#exaltFlyout .exaltrow[data-stage="{rows[1]["stage"]}"]').locator('.exaltname').click(modifiers=['Shift'])
    more = page.evaluate('viewer.spawnPicks()')
    page.mouse.move(700, 500)
    assert set(picked) < set(more), (picked, more)
    # a reinforcement point's panel names its stage, with no wave or group numbers; it is drawn in its stage's colour
    page.evaluate('k => viewer.pickSpawn(k)', picked[0])
    panel = page.evaluate('viewer.spawnPanelText()')
    assert panel['title'].startswith('Reinforcement point') and 'Wave 1: under Long War its waves come' in panel['info'] and 'plain Enemy Within' in panel['info'] and ' group ' not in panel['info'], panel
    tint = page.evaluate("k => '#' + viewer.spawnLayer.children.find(m => m.userData.spawn === k).userData.colour.getHexString()", picked[1])
    assert tint == listed['stages'][0]['colour'], (tint, listed['stages'][0])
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
    # its model drawn in place of its marker (the game's ExaltTriArray, from its content package), its marker at its
    # middle; with snap off its arrows move it smoothly (8 December 2026)
    shown_arr = model_drawn(page, arr['key'])
    assert all(abs(shown_arr['marker'][k] - shown_arr['at'][k]) < 8 for k in range(2)), shown_arr
    snap0 = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.setSnapMode('off')")
    page.evaluate('k => viewer.pickSpawn(k)', arr['key'])
    assert 'Snap setting' in page.evaluate('viewer.spawnPanelText()')['info'], page.evaluate('viewer.spawnPanelText()')
    assert page.evaluate('a => viewer.moveMissionGroup(a.stream, a.actor, [30.5, 0, 0])', arr)
    assert abs(entry(page, arr['key'])['at'][0] - arr['at'][0] - 30.5) < 1e-3, entry(page, arr['key'])
    keys(page, 'Control+z')
    assert not stream_overrides(page)
    page.evaluate('s => viewer.setSnapMode(s)', snap0)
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
    assert not entry(page, arr['key'])['marked'] and entry(page, arr['key'])['deleted']
    open_views(page)
    page.locator('#exaltShowDeleted').check()
    assert entry(page, arr['key'])['marked']
    page.mouse.move(700, 500)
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
    # an array and a reinforcement point picked: Ctrl+D copies both, the point a point of its stage (the EXALT stages
    # plan)
    point = next(s for s in shown if s['kind'] == 'dropIn' and page.evaluate("a => viewer.exaltList().stages.some(s => s.actors.includes(a))", s['actor']))
    page.evaluate('ks => viewer.pickSpawns(ks)', [arr['key'], point['key']])
    keys(page, 'Control+d')
    added = page.evaluate('viewer.editState().added')
    assert sorted(a['kind'] for a in added) == ['dropIn', 'radar'] and next(a for a in added if a['kind'] == 'dropIn')['stage'], added
    clear_layout(page)
    keys(page, 'Control+z')
    # the tile grid round the picked array's model, as round a piece selected; out of the EXALT view its model stays
    # drawn, as a piece is, and a click on it in the normal view picks it, its arrows and panel shown, the grid round
    # it; a click beside it lets it go (9 December 2026)
    page.evaluate('k => viewer.pickSpawn(k)', arr['key'])
    grid = page.evaluate('viewer.tileGrid()')
    assert grid and grid['tiles'], grid
    page.evaluate('viewer.pickSpawn(null)')
    page.evaluate('viewer.setExaltShown(false)')
    page.evaluate('viewer.setNormalSpawns(false)')
    assert not page.evaluate('viewer.exaltOn()') and not page.evaluate('viewer.spawnLayer.visible')
    assert model_drawn(page, arr['key'])['model']
    assert page.evaluate('viewer.tileGrid()') is None
    spot = None
    for a in arrays:        # (one under a roof or a piece in front of it isn't picked)
        bw.look_at(page, a['at'])
        for up in (80, 120, 160, 40):
            p = page.evaluate('p => viewer.screenOf(p)', [*entry(page, a['key'])['marker'][:2], a['at'][2] + up])
            if p and page.evaluate('([x, y]) => viewer.exaltModelAt(x, y)', p) == a['key']:
                spot, arr = p, a
                break
        if spot: break
    assert spot, "no point on an array's model picks it"
    page.mouse.click(*spot)
    assert page.evaluate('viewer.pickedSpawn()') == arr['key'], page.evaluate('viewer.pickedSpawn()')
    assert page.evaluate('viewer.missionGizmo().enabled') and page.locator('#spawnPanel').is_visible()
    grid = page.evaluate('viewer.tileGrid()')
    assert grid and grid['tiles'], grid
    page.mouse.click(*page.evaluate('p => viewer.screenOf(p)', [arr['at'][0] + 250, arr['at'][1] - 250, arr['at'][2]]))
    assert page.evaluate('viewer.pickedSpawn()') is None
    out['arrays'] = len(arrays)
    page.close()
    return out


# the colour of a zone missions land at and of a level's own landing (zones_wiring.js ZONE_LEVEL)
VIOLET = 0xa55eea
BADGE_OF = """id => { let b = null; viewer.landingLayer.traverse(o => { if (o.userData.zoneBadge && o.parent?.userData.zoneId === id) b = o; });
  return b && viewer.screenOf([b.position.x, b.position.z, b.position.y]); }"""


def level_landing(browser, base, open_viewer, errors):
    """A mission level's own landing (Part B2; the Skyranger place plan, E1 to E3), on the Police Station's data
    recovery."""
    page = open_viewer(browser, base + '?map=URB_PoliceStation', errors)
    out = {}
    assert page.evaluate('viewer.levelZones()') == []          # (the header's first mission, its abduction, brings none)
    cnh = page.evaluate("viewer.headerMissions().find(m => m.label === 'Data recovery').value")
    page.locator('#mission').select_option(cnh)
    level = page.evaluate('viewer.levelZones()')
    assert len(level) == 1 and level[0]['level'] == 'URB_PoliceStation_CNH' and level[0]['id'] == 'level:URB_PoliceStation_CNH', level
    lz = level[0]
    zones = page.evaluate('viewer.zones()')
    evac = lambda: next(s for s in spawns(page) if s['kind'] == 'evac')['at']      # noqa: E731
    evac0 = evac()
    ticked = lambda: [z for z in page.evaluate('viewer.zones()') if z.get('mission')]      # noqa: E731
    # the normal view with the Landing zones switch: drawn in the missions' violet, EXALT its badge; a click on the
    # badge picks it
    page.evaluate('viewer.setNormalZones(true)')
    marks = lambda: {m['id']: m for m in page.evaluate('viewer.zoneMarks()')}      # noqa: E731
    assert marks()[lz['id']]['color'] == VIOLET and marks()[lz['id']]['mark'] == 'EXALT', marks()
    bw.look_at(page, lz['zone']['location'])
    at = page.evaluate(BADGE_OF, lz['id'])
    assert at, 'no badge for the level\'s landing'
    page.mouse.click(*at)
    assert page.evaluate('viewer.pickedZone()') == lz['id'] and not page.evaluate('viewer.zonesOn()'), page.evaluate('viewer.pickedZone()')
    page.evaluate('viewer.setZonesShown(true)')
    page.evaluate('id => viewer.pickZone(id)', lz['id'])
    assert page.locator('#landingTitle').text_content() == "Data recovery's own landing"
    info = page.locator('#landingInfo').text_content()
    assert "Where URB_PoliceStation_CNH has it: the squad lands here on that mission" in info, info
    assert page.locator('#landingPanel .landingusers').first.is_hidden() and page.locator('#landingMissions').is_hidden()
    assert page.locator('#landingCopy').is_disabled() and page.locator('#landingDelete').is_disabled() and page.locator('#landingPlay').is_hidden()
    keys(page, 'Control+d')
    assert page.evaluate('viewer.zones()') == zones and hint_of(page).startswith('Not copied'), hint_of(page)
    # its arrow dragged: one zone of its own ticked for the level, the evac following
    snap0 = page.evaluate('viewer.gizmo.snap')
    page.evaluate("viewer.setSnapMode('tile')")
    bw.look_at(page, page.evaluate('viewer.zoneGizmo().at'))
    depth = page.evaluate(DEPTH)
    x, y, ux, uy = bc.arrow(page, page.evaluate('viewer.zoneGizmo().at'), 'viewer.zoneGizmo().axis')
    page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + ux * 160, y + uy * 160, steps=10); page.mouse.up()
    page.wait_for_timeout(150)
    assert page.evaluate(DEPTH) == depth + 1
    mine = ticked()
    assert len(mine) == 1 and mine[0]['mission'] == ['URB_PoliceStation_CNH'] and mine[0]['lwr'] is False \
        and set(mine[0]) == {'id', 'location', 'direction', 'kind', 'mission', 'lwr'}, mine
    moved = mine[0]['location'][0] - lz['zone']['location'][0]
    assert abs(moved) > 90 and abs(moved / 96 - round(moved / 96)) < 1e-3, mine
    assert page.evaluate('viewer.pickedZone()') == mine[0]['id'] and page.evaluate('viewer.levelZones()') == []
    assert abs(evac()[0] - evac0[0] - moved) < 1e-2 and abs(evac()[1] - evac0[1]) < 1e-2, (evac0, evac())
    n = len(page.evaluate('viewer.zones()'))
    assert page.locator('#landingTitle').text_content() == f'Landing zone {n} of {n}', page.locator('#landingTitle').text_content()
    tick = page.locator('#landingMissions label', has_text='Data recovery lands here')
    assert tick.count() == 1 and tick.locator('input').is_checked()
    # a turn changes that zone, no second one
    keys(page, ']')
    mine = ticked()
    assert len(mine) == 1 and mine[0]['direction'] != lz['zone']['direction'], mine
    # the tick moved to zone 1: taken from the zone of its own, the evac following the level's landing there
    first = page.evaluate('viewer.zones()')[0]
    page.evaluate('id => viewer.pickZone(id)', first['id'])
    page.locator('#landingMissions label', has_text='Data recovery lands here').locator('input').check()
    mine = ticked()
    assert [z['id'] for z in mine] == [first['id']] and mine[0]['mission'] == ['URB_PoliceStation_CNH'], mine
    assert len(page.evaluate('viewer.zones()')) == n           # (the zone of its own stays, with no tick)
    # the zone ticked drawn in the missions' violet, EXALT beside its number; the zone of its own, now without the
    # tick, in its own colour with no mark
    m = marks()
    assert m[first['id']]['color'] == VIOLET and m[first['id']]['mark'] == 'EXALT', m[first['id']]
    assert all(v['mark'] is None and v['color'] != VIOLET for k, v in m.items() if k != first['id']), m
    keys(page, 'Control+z')
    assert [z['id'] for z in ticked()] != [first['id']] and len(ticked()) == 1
    # the zone with the tick deleted: the landing back where the level has it
    page.evaluate('id => viewer.pickZone(id)', ticked()[0]['id'])
    page.locator('#landingDelete').click()
    assert not ticked() and evac() == evac0 and len(page.evaluate('viewer.levelZones()')) == 1, (ticked(), evac())
    assert 'lands at no zone now' in hint_of(page), hint_of(page)
    keys(page, 'Control+z')
    assert len(ticked()) == 1
    keys(page, 'Control+z', 'Control+z')
    assert not ticked() and evac() == evac0
    page.evaluate('s => viewer.setSnapMode(s)', snap0)
    out['moved'] = moved
    page.close()
    return out


ROW_OF = """label => { const row = [...document.querySelectorAll('#missionsList .missionrow')].find(r => r.querySelector('strong').textContent === label);
  return row && { chip: row.querySelector('.chip')?.textContent ?? null, words: row.querySelector('small').textContent, ticked: row.querySelector('input').checked }; }"""


def cleanup_choices(page):
    """The Bar's fog pod and vapour follow the mission, View options' ghosts tick and individual edits: what the
    mission takes out is not drawn, or drawn as ghosts (the pod faint and picked as a piece, the vapour a faint
    marker with no likeness)."""
    state = page.evaluate('viewer.projectState()')
    visible = """() => {
      const actor = (roots, name) => [...roots.values()].find(r => r.userData.source.actor.endsWith('.' + name));
      const pod = actor(viewer.roots, 'XComLevelActor_349'), vapour = actor(viewer.effectRoots, 'Emitter_21');
      let faint = false;
      pod.traverse(part => { if (part.isMesh && part.material.transparent && part.material.opacity < 0.5 && !part.castShadow) faint = true; });
      return [pod.visible, vapour.userData.there, pod.visible && faint, Boolean(vapour.userData.marker.userData.exaltGhost)];
    }"""
    def expect(pod, vapour, pod_ghost=False, vapour_ghost=False):
        page.wait_for_function('want => JSON.stringify((' + visible + ')()) === JSON.stringify(want)', arg=[pod, vapour, pod_ghost, vapour_ghost])
    ghosts = lambda on: page.evaluate("""on => { const tick = document.getElementById('exaltGhosts');
      if (tick.checked !== on) tick.click(); return !document.getElementById('exaltGhostsRow').hidden; }""", on)
    assert not page.evaluate("document.getElementById('exaltGhosts').checked")
    expect(False, False)
    open_views(page)
    assert page.locator('.cleanupSettings input').count() == 0     # (the tick is View options')
    page.locator('.cleanupSettings select').select_option('keep')
    expect(True, True)
    page.locator('.cleanupSettings select').select_option('game')
    expect(False, False)
    # ghosts: the pod drawn faint, the vapour's marker a ghost with no likeness; the project unchanged
    assert ghosts(True), 'the ghosts tick is hidden on a map with an EXALT mission'
    assert 'drawn as ghosts' in hint_of(page), hint_of(page)
    page.mouse.move(700, 500)
    page.evaluate('viewer.setExaltShown(false)')
    expect(True, False, True, True)
    assert page.evaluate('viewer.projectState()') == state
    # a ghost is picked as a piece, and kept: solid again, its vapour with it
    page.evaluate("""viewer.select([...viewer.roots.values()].find(r =>
        r.userData.source.actor.endsWith('.XComLevelActor_349')).userData.source.id)""")
    page.locator('#cleanupPiece select').select_option('keep')
    page.locator('#mission').select_option('0')
    expect(True, True)
    page.locator('#mission').select_option('kind:CovertOpsExtraction')
    expect(True, True)
    page.evaluate('viewer.setEffectsShown(true)')
    page.wait_for_function("viewer.effectsOn()")
    page.evaluate("""viewer.select([...viewer.effectRoots.values()].find(r =>
        r.userData.source.actor.endsWith('.Emitter_21')).userData.source.id)""")
    page.locator('#cleanupEffect select').select_option('remove')
    # (its marker stays, a ghost, and stays picked)
    expect(True, False, False, True)
    assert page.evaluate("""[...viewer.effectRoots.values()].find(r => r.userData.source.actor.endsWith('.Emitter_21')).visible""")
    page.keyboard.press('Control+z')
    expect(True, True)
    page.keyboard.press('Control+z')
    expect(True, False, True, True)
    # the tick off: neither is drawn
    assert ghosts(False)
    expect(False, False)
    assert page.evaluate('viewer.projectState()') == state
    page.evaluate('viewer.setExaltShown(true)')


def added_kind(browser, base, open_viewer, errors):
    """A covert extraction added to Bar (the EXALT stages plan; Parts E4 and E5): the Missions panel's chip, the list's
    rows, nothing drawn till placed, the landing's Place, the operative's start, three arrays and a point a stage placed
    through the list, each point in its stage's colour, an added point's Stage; then a data recovery's hold areas at
    their default sizes."""
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    out = {}
    label = 'Covert extraction (added)'
    page.evaluate('viewer.showMissions()')
    page.wait_for_selector('#missionsDialog:not([hidden])')
    row = page.evaluate(ROW_OF, label)
    assert row and row['chip'] == '8 to place', row
    assert 'EXALT view' in row['words'] and len(row['words']) < 220, row
    page.locator('#missionsList .missionrow', has_text=label).locator('input').check()
    page.locator('#missionsOk').click()
    assert page.evaluate('viewer.exaltServed()') and page.evaluate('viewer.exaltRowShown()')
    page.evaluate('viewer.setExaltShown(true)')
    assert page.evaluate("document.querySelector('#mission').value") == 'kind:CovertOpsExtraction'
    cleanup_choices(page)
    flyout = lambda: page.evaluate('viewer.exaltFlyout()')      # noqa: E731
    listed = page.evaluate('viewer.exaltList()')
    stream = listed['stream']
    assert listed['added'] and listed['missing'] == 8, listed
    assert [r['part'] for r in flyout() if r['part']] == ['landing', 'operative', 'arrays'], flyout()
    assert all(r['warn'] for r in flyout()) and len([r for r in flyout() if r['stage']]) == 5, flyout()
    # nothing of Research Outpost drawn till placed (D2)
    assert not [s for s in spawns(page) if s['marked'] and s['stream'] == stream], [s for s in spawns(page) if s['marked']]
    # (its landing, with no zone ticked, is not drawn: the Skyranger place plan, E4; the row says what it needs)
    assert page.evaluate('viewer.levelZones()') == []
    landing = next(r for r in flyout() if r['part'] == 'landing')
    assert landing['count'] == 'no zone ticked', landing
    first = page.evaluate('viewer.zones()')[0]
    # the landing's Place ticks it on the zone of Bar's landing 1 and picks that zone in the Landing zones view
    open_views(page)
    depth = page.evaluate(DEPTH)
    page.locator('#exaltFlyout [data-part="landing"] button').click()
    page.mouse.move(700, 500)
    mine = [z for z in page.evaluate('viewer.zones()') if z.get('mission')]
    assert len(mine) == 1 and mine[0]['id'] == first['id'] and mine[0]['mission'] == [stream] and mine[0]['location'] == first['location'], mine
    assert page.evaluate(DEPTH) == depth + 1 and page.evaluate('viewer.zonesOn()') and page.evaluate('viewer.pickedZone()') == first['id']
    assert page.locator('#landingMissions label', has_text=f'{label} lands here').locator('input').is_checked()
    assert next(r for r in flyout() if r['part'] == 'landing')['count'] == 'Landing zone 1', flyout()
    # ticked on a zone twelve tiles off, the panel notes the intro's dropship lands away from it, at the Skyranger
    # (stream_edits.py intro_apart)
    page.evaluate('''([z, s]) => viewer.setZones([...viewer.zones().map(v => (v.id === z.id ? { ...v, mission: undefined } : v)).map(v => JSON.parse(JSON.stringify(v))),
        { id: 'far', location: [z.location[0] + 12 * 96, z.location[1], z.location[2]], direction: z.direction, kind: 'normal', lwr: false, mission: [s] }])''', [mine[0], stream])
    page.evaluate("viewer.pickZone('far')")
    ship = page.evaluate('viewer.skyranger().place')['location']
    far = page.evaluate("viewer.zones().find(v => v.id === 'far').location")
    words = '%d tiles from the Skyranger, where the intro' % round(math.hypot(far[0] - ship[0], far[1] - ship[1]) / 96)
    assert words in page.locator('#landingNotes').text_content(), (words, page.locator('#landingNotes').text_content())
    keys(page, 'Control+z')
    page.evaluate('viewer.setExaltShown(true)')
    # the operative's start, three arrays and a point a stage (two in the first), through the list's modes and clicks
    page.evaluate('''() => { const g = viewer.data.tileGrid, c = [g.origin[0] + g.dimensions[0] * 48, g.origin[1] + g.dimensions[1] * 48];
        viewer.controls.target.set(c[0], 0, c[1]); viewer.camera.position.set(c[0], 3200, c[1] + 900); viewer.camera.lookAt(c[0], 0, c[1]); viewer.controls.update(); }''')
    page.wait_for_timeout(300)
    spots = page.evaluate(FLOOR_SPOTS, 16)
    assert len(spots) == 16, spots
    k = iter(spots)
    open_views(page)
    page.locator('#exaltFlyout [data-part="operative"] button').click()
    page.mouse.move(700, 500)
    page.evaluate('([x, y]) => viewer.placeSpawn(x, y)', next(k))
    for _ in range(3):
        page.evaluate("viewer.startSpawnPlacing('radar')")
        page.evaluate('([x, y]) => viewer.placeSpawn(x, y)', next(k))
    for n, st in enumerate(listed['stages']):
        system, number = st['key'].split('|')
        page.evaluate('p => viewer.startExaltPlacing(p)', dict(exalt='point', stream=stream, stage=dict(system=system, set=int(number)), label=st['words']))
        for _ in range(2 if n == 0 else 1):
            page.evaluate('([x, y]) => viewer.placeSpawn(x, y)', next(k))
        assert page.evaluate('viewer.spawnPlacing()'), 'the place mode stays on for the next point'
        keys(page, 'Escape')
    listed = page.evaluate('viewer.exaltList()')
    assert listed['missing'] == 0 and [s['count'] for s in listed['stages']] == [2, 1, 1, 1, 1], listed
    numbers = [a.get('values', {}).get('array') for a in page.evaluate("viewer.editState().added.filter(a => a.kind === 'radar')")]
    assert len(numbers) == 3 and len(set(numbers)) == 3, numbers        # (each its own: None is the template's own number)
    colours = dict(page.evaluate("viewer.spawnLayer.children.filter(m => m.userData.colour).map(m => [m.userData.spawn, '#' + m.userData.colour.getHexString()])"))
    for st in listed['stages']:
        assert all(colours[f'{stream}|{a}'] == st['colour'] for a in st['added']), (st, colours)
    page.evaluate('viewer.showMissions()')
    page.wait_for_selector('#missionsDialog:not([hidden])')
    assert page.evaluate(ROW_OF, label)['chip'] == 'Placed', page.evaluate(ROW_OF, label)
    page.locator('#missionsCancel').click()
    # an added point's panel: its stage in words, and its Stage switch moves it to another (one undo step)
    point = listed['stages'][0]['added'][0]
    page.evaluate('k => viewer.pickSpawn(k)', f'{stream}|{point}')
    panel = page.evaluate('viewer.spawnPanelText()')
    assert panel['title'] == 'Reinforcement point · Wave 1' and 'Stage' in panel['edit'], panel
    depth = page.evaluate(DEPTH)
    last = listed['stages'][-1]['key']
    page.locator('#spawnEdit select').select_option(last)
    assert page.evaluate(DEPTH) == depth + 1
    moved = next(a for a in page.evaluate('viewer.editState().added') if a['actor'] == point)
    assert moved['stage'] == {'system': last.split('|')[0], 'set': int(last.split('|')[1])}, moved
    keys(page, 'Control+z')
    clear_layout(page)
    out['placed'] = listed['missing']
    page.close()
    out['holds'] = added_holds(browser, base, open_viewer, errors)
    return out


# screen points of n floor tiles of the map near its middle, spread out
FLOOR_SPOTS = """n => { const g = viewer.data.tileGrid, mid = [g.dimensions[0] / 2, g.dimensions[1] / 2];
  const near = viewer.data.tactical.floorTiles.filter(t => t.tile[2] <= 1 && Math.abs(t.tile[0] - mid[0]) < 14 && Math.abs(t.tile[1] - mid[1]) < 10);
  const out = []; for (let k = 0; k < n && near.length; k++) { const t = near[(k * 37) % near.length];
    const p = [g.origin[0] + (t.tile[0] + 0.5) * g.size[0], g.origin[1] + (t.tile[1] + 0.5) * g.size[1], g.origin[2] + t.tile[2] * g.size[2] + 16];
    const s = viewer.screenOf(p); if (s) out.push(s); } return out; }"""


def added_holds(browser, base, open_viewer, errors):
    """A data recovery added to Bar: each hold area placed by the list starts at Police Station's size for it (7 by 6
    and 4 by 6 tiles), 256 up from the floor, its group with it."""
    page = open_viewer(browser, base + '?map=URB_Bar', errors)
    page.evaluate('viewer.showMissions()')
    page.wait_for_selector('#missionsDialog:not([hidden])')
    assert page.evaluate(ROW_OF, 'Data recovery (added)')['chip'] == '6 to place', page.evaluate(ROW_OF, 'Data recovery (added)')
    page.locator('#missionsList .missionrow', has_text='Data recovery (added)').locator('input').check()
    page.locator('#missionsOk').click()
    page.evaluate('viewer.setExaltShown(true)')
    page.evaluate('''() => { const g = viewer.data.tileGrid, c = [g.origin[0] + g.dimensions[0] * 48, g.origin[1] + g.dimensions[1] * 48];
        viewer.controls.target.set(c[0], 0, c[1]); viewer.camera.position.set(c[0], 3200, c[1] + 900); viewer.camera.lookAt(c[0], 0, c[1]); viewer.controls.update(); }''')
    page.wait_for_timeout(300)
    listed = page.evaluate('viewer.exaltList()')
    spots = page.evaluate(FLOOR_SPOTS, 8)
    sizes = {}
    # on the tile lines with Snap off too, the capture point on a tile corner as Police Station has it (whole tiles
    # only, 8 December 2026)
    page.evaluate("viewer.setSnapMode('off')")
    origin = page.evaluate('viewer.data.tileGrid.origin')
    on_line = lambda v, k: abs((v - origin[k]) / 96 - round((v - origin[k]) / 96)) < 1e-3      # noqa: E731

    def place(part, spot):
        depth = page.evaluate(DEPTH)
        page.evaluate('p => viewer.startExaltPlacing(p)', dict(exalt='hold', stream=listed['stream'], actor=part['actors'][0], label=part['id']))
        page.evaluate('([x, y]) => viewer.placeSpawn(x, y)', spot)
        assert page.evaluate(DEPTH) == depth + 1
        s = entry(page, f"{listed['stream']}|{part['actors'][0]}")
        point = next(p for p in spawns(page) if p['group'] == s['group'] and p['role'] == 'captured')
        assert s['marked'] and all(on_line(s['box'][k], k % 3) for k in (0, 1, 3, 4)), s
        assert on_line(point['at'][0], 0) and on_line(point['at'][1], 1), point
        return s, point
    for n, part in enumerate(p for p in listed['parts'] if p['id'].startswith('hold:')):
        s, point = place(part, spots[n * 3])
        # its capture point drawn as its model (the donor's piece, from the library), its marker in the middle of the
        # tile the model fills
        shown_point = model_drawn(page, point['key'])
        assert all(abs((shown_point['marker'][k] - origin[k]) % 96 - 48) < 6 for k in range(2)), shown_point
        sizes[part['id']] = [round((s['box'][3] - s['box'][0]) / 96, 2), round((s['box'][4] - s['box'][1]) / 96, 2), round(s['box'][5] - s['box'][2])]
    assert sizes == {'hold:1': [7.0, 6.0, 256], 'hold:2': [4.0, 6.0, 256]}, sizes
    # the last one's capture point moved within it, the area placed again: the point back where the level has it in it
    offset = [point['at'][k] - s['box'][k] for k in range(2)]
    assert page.evaluate('p => viewer.moveMissionGroup(p.stream, p.actor, [96, 96, 0])', point)
    s, point = place(part, spots[1])
    assert [point['at'][k] - s['box'][k] for k in range(2)] == offset, (offset, point, s)
    assert [p['ok'] for p in page.evaluate('viewer.exaltList()')['parts'] if p['id'].startswith('hold:')] == [True, True]
    page.close()
    return sizes
