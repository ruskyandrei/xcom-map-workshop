"""Invisible ladders on the page (the invisible ladder plan, stage L3), in the browser, on a test server: run through
browser_smoke.py --only ladders on a server of its own, never the main one.

- ladders (on URB_Bar): the Add panel's Invisible kind has Invisible ladder, its picture drawn; placed with snap off it
  stands at the middle of the tile under the cursor, facing a quarter turn, three storeys tall, picked, with its section
  (Ladder on, Height 192, 3 storeys, a sentence of what the game does) and no Flags group, and the project records it
  as the compiler reads it; the rail's Size is dimmed with its reason. Moved beside the Bar's own ladder up the bar's
  wall and given the climb's height (a busy corner: the wall, the ladder, a car), it climbs there: its ends marked green
  and the sentence says the storeys; a click on its column picks it. Its top handle there sizes it with snap off
  (smoothly), at 24 (steps of 24) and at 96 (a storey), each one undo step; held under one storey it stops at 64, the
  hint saying why; Esc puts it back; the Height field takes a typed height. The three animations, each one undo step.
  A quarter turn, Mirror X (its facing reflected, its height kept, one undo step) and a mirrored copy. Copy and paste
  make a second one alike; Select all of a kind takes both; Ctrl+G groups them; Delete and Ctrl+Z; the state read back
  holds both as they were. Off the map's floor, both its end marks are red and the sentence says there is no climb.
- ladder-prefab (stage L4, on URB_Bar, a server with --projects): two saved as a prefab are kept as ladder records;
  placed again each is as it was; the placed prefab's mirrored copy carries each to the mirrored place and facing; the
  prefab builder picks one with its section and changes its animation, one undo step; one copied on the Bar is carried
  to the Police Station and placed there by Ctrl+V.
"""
import math
from browser_common import library_filters

GREEN, RED = 0x5ad17a, 0xe0605a
DEPTH = "() => viewer.gizmo.undoDepth()"
RECORDS = "() => viewer.editState().added.filter(a => a.template?.kind === 'ladder').sort((a, b) => a.actor < b.actor ? -1 : 1)"
MARKS = "() => viewer.ladderMarks.visible ? viewer.ladderMarks.children.map(m => m.material.color.getHex()) : null"
CORNER = "() => viewer.data.tileGrid.tiles ?? viewer.data.tileGrid.origin.map(v => v - 1)"
WHY = 'an invisible ladder keeps its own white handle at its top'
# the camera `back` units in front of a game point, looking along the way [fx, fy] at it, a little from above
# its marker's parts: the column it is picked by and the lines (the spine, the chevrons, the foot's arrow)
PARTS = "id => viewer.roots.get(id).children.map(c => c.isLineSegments ? 'lines' : c.isMesh ? 'column' : 'other')"
LOOK_AT = """([c, [fx, fy], back]) => { viewer.controls.target.set(c[0], c[2], c[1]);
  viewer.camera.position.set(c[0] - fx * back, c[2] + back * 0.25, c[1] - fy * back); viewer.camera.lookAt(c[0], c[2], c[1]); viewer.controls.update(); }"""


def set_snap(page, mode):
    """The rail's snap button pressed until the snap is `mode` ('off', 'fine' or 'tile')."""
    for _ in range(3):
        if page.evaluate('viewer.gizmo.snap') == mode: return
        page.locator('#editSnap').click()
    assert page.evaluate('viewer.gizmo.snap') == mode


def hint_of(page):
    return page.locator('#dragHint').text_content()


def keys(page, *pressed):
    page.evaluate('document.activeElement?.blur?.()')
    for k in pressed:
        page.keyboard.press(k)


def drag_top(page, tiles, held=None):
    """The picked invisible ladder's top handle dragged up `tiles` tiles (down: below 0); `held(page)` runs before the
    button is let go, and what it gives back is returned."""
    x, y, x1, y1 = page.evaluate('t => viewer.coverHandles(t)', tiles)['top']
    assert abs(x1 - x) + abs(y1 - y) > 20, (x, y, x1, y1)      # far enough on the screen to drag by
    page.mouse.move(x, y); page.mouse.down()
    page.mouse.move(x1, y1, steps=6)
    got = held(page) if held else None
    page.mouse.up()
    return got


def ladder(page, lid):
    return page.evaluate('id => viewer.ladderOf(id)', lid)


def check_ladders(browser, url, open_viewer):
    errors, result = [], {}
    page = open_viewer(browser, url.split('?')[0] + '?map=URB_Bar', errors)
    # ---- the Add panel's entry, placed with snap off at the middle of the tile under the cursor
    set_snap(page, 'off')
    page.evaluate('viewer.select(null)')
    keys(page, 'p')
    library_filters(page)
    page.locator('#libKind').select_option('Invisible')
    names = page.locator('.libitem strong').all_inner_texts()
    assert sorted(names) == ['Cover block', 'Invisible floor', 'Invisible ladder'], names
    page.wait_for_function("[...document.querySelectorAll('.libitem canvas')].every(c => c.dataset.drawn)", timeout=30000)
    page.locator('.libitem[data-id="invisible-ladder"]').click()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.47, box['y'] + box['height'] * 0.55
    page.mouse.move(cx, cy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    count = page.evaluate('viewer.roots.size')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    keys(page, 'p')
    lid = page.evaluate('viewer.gizmo.active')
    (rec,) = page.evaluate(RECORDS)
    assert rec['template'] == dict(kind='ladder', version=1) and rec['ladder'] == dict(type='ladder', height=192), rec
    assert rec['rotation'] == [0, 0, 0] and rec['actor'].startswith('TheWorld.PersistentLevel.InvisibleLadder_copy'), rec
    assert not {'from', 'components', 'cover', 'flags', 'sizeBy', 'prefab'} & set(rec), rec
    corner = page.evaluate(CORNER)
    assert all(abs((rec['location'][k] - corner[k]) % 96 - 48) < 1e-3 for k in (0, 1)), (rec['location'], corner)
    result['placed'] = rec['location']
    # its panel and its section
    assert page.locator('#details h2').inner_text() == 'Invisible ladder'
    assert page.locator('#details .sub').inner_text().endswith('ladder · 3 storeys'), page.locator('#details .sub').inner_text()
    assert page.locator('#ladderBox').is_visible() and not page.locator('#coverBox').is_visible()
    assert page.locator('#ladderType button.on').inner_text() == 'Ladder'
    assert page.locator('#ladderHeight').input_value() == '192' and page.locator('#ladderStoreys').inner_text() == '3 storeys'
    assert page.locator('#flagsBox').is_hidden()
    words = page.locator('#ladderNote').inner_text()
    assert words.startswith(('No climb', 'Soldiers climb')) and 'untried' not in words, words
    assert page.evaluate('viewer.sizeWhy()') == WHY
    assert 'dim' in page.locator('#editSize').get_attribute('class') and WHY in page.locator('#editSize').get_attribute('title')

    # ---- beside the Bar's own ladder up its wall, at the climb's height: it climbs, both ends green
    real = page.evaluate("""() => { const r = [...viewer.roots.values()].find(r => r.userData.source.actor === 'TheWorld.PersistentLevel.XComLadder_3');
      const e = viewer.ladderEnds(r.userData.source.id); return { location: r.userData.source.location, yaw: r.userData.source.rotation[1], storeys: e.linkedTop[2] - e.footTile[2] }; }""")
    page.evaluate('([id, h]) => viewer.setLadder(id, { type: "ladder", height: h })', [lid, real['storeys'] * 64])
    ends = None
    for dy in (96, -96, 192, -192):
        page.evaluate('([l, yaw]) => viewer.gizmo.setPose(l, [0, yaw * 360 / 65536, 0])', [[real['location'][0], real['location'][1] + dy, real['location'][2]], real['yaw']])
        ends = page.evaluate('id => viewer.ladderEnds(id)', lid)
        if ends['climbs']:
            break
    assert ends and ends['climbs'], ends
    storeys = ends['linkedTop'][2] - ends['footTile'][2]
    note = page.locator('#ladderNote').inner_text()
    assert note == f'Soldiers climb from its foot to the floor at its top here, {storeys} storeys.', note
    assert page.evaluate(MARKS) == [GREEN, GREEN], page.evaluate(MARKS)
    result['climbs'] = storeys
    # looked at from the street in front of it, up at the wall it climbs: a click on its column picks it (the wall, the
    # Bar's ladder a tile along and the street around it)
    h = ladder(page, lid)['height']
    pose = page.evaluate('viewer.gizmo.pose()')
    yaw = math.radians(pose['rotation'][1])
    mid = [pose['location'][0] + 32 * math.cos(yaw), pose['location'][1] + 32 * math.sin(yaw), pose['location'][2] + h * 0.6]
    page.evaluate(LOOK_AT, [mid, [math.cos(yaw), math.sin(yaw)], 700])
    page.wait_for_timeout(300)
    page.evaluate('viewer.select(null)')
    sx, sy = page.evaluate('p => viewer.screenOf(p)', mid)
    page.mouse.click(sx, sy)
    assert page.evaluate('viewer.gizmo.active') == lid, ('a click on its column', page.evaluate('viewer.gizmo.active'))
    page.wait_for_function("(() => { try { return Boolean(viewer.coverHandles().top); } catch { return false; } })()")

    # ---- its top handle: snap off smooth, 24 in steps of 24, 96 a storey; each one undo step
    base, depth = h, page.evaluate(DEPTH)
    set_snap(page, 'off')
    drag_top(page, 0.5)
    got = ladder(page, lid)['height']
    assert base + 40 < got < base + 56, (base, got)
    assert page.evaluate(DEPTH) == depth + 1 and '.' in page.locator('#ladderStoreys').inner_text()
    keys(page, 'Control+z')
    assert ladder(page, lid)['height'] == base
    set_snap(page, 'fine')
    drag_top(page, 0.3)
    got = ladder(page, lid)['height']
    assert got > base and (got - base) % 24 == 0, (base, got)
    keys(page, 'Control+z')
    set_snap(page, 'tile')
    drag_top(page, 1.3)
    assert ladder(page, lid)['height'] == base + 128, ladder(page, lid)
    assert page.evaluate(DEPTH) == depth + 1
    keys(page, 'Control+z')
    # under one storey it stops at 64, the hint saying so
    said = drag_top(page, -base / 96 - 2, held=hint_of)
    assert ladder(page, lid)['height'] == 64 and 'one storey (64) is the least it climbs' in said, (ladder(page, lid), said)
    assert page.locator('#ladderStoreys').inner_text() == '1 storey'
    keys(page, 'Control+z')
    # Esc during a drag puts it back, no step made
    drag_top(page, 1.3, held=lambda p: p.keyboard.press('Escape'))
    assert ladder(page, lid)['height'] == base and page.evaluate(DEPTH) == depth, (ladder(page, lid), page.evaluate(DEPTH), depth)
    # the Height field: a typed height (snap off: as typed)
    set_snap(page, 'off')
    page.locator('#ladderHeight').fill('300'); page.locator('#ladderHeight').press('Enter')
    assert ladder(page, lid)['height'] == 300 and page.locator('#ladderStoreys').inner_text() == '4.69 storeys'
    keys(page, 'Control+z')
    assert ladder(page, lid)['height'] == base and page.evaluate(DEPTH) == depth
    # Esc in the field puts the height back and commits nothing
    page.locator('#ladderHeight').fill('300'); page.locator('#ladderHeight').press('Escape')
    assert ladder(page, lid)['height'] == base and page.evaluate(DEPTH) == depth, (ladder(page, lid), page.evaluate(DEPTH))
    assert page.locator('#ladderHeight').input_value() == str(int(base)), page.locator('#ladderHeight').input_value()

    # ---- the three animations, each one undo step
    assert sorted(page.evaluate(PARTS, lid)) == ['column', 'lines'], page.evaluate(PARTS, lid)
    page.locator('#ladderType button[data-value="pipe"]').click()
    assert ladder(page, lid)['type'] == 'pipe' and 'as a drain pipe' in page.locator('#ladderNote').inner_text()
    # its marker drawn whole again: the lines kept with the column
    assert sorted(page.evaluate(PARTS, lid)) == ['column', 'lines'], page.evaluate(PARTS, lid)
    page.locator('#ladderType button[data-value="lift"]').click()
    assert ladder(page, lid)['type'] == 'lift' and "alien lift's beam" in page.locator('#ladderNote').inner_text()
    assert page.evaluate(RECORDS)[0]['ladder'] == dict(type='lift', height=base)
    assert page.evaluate(DEPTH) == depth + 2
    keys(page, 'Control+z', 'Control+z')
    assert ladder(page, lid)['type'] == 'ladder' and page.locator('#ladderType button.on').inner_text() == 'Ladder'

    # ---- a quarter turn; R the ring (it turns); Mirror X: its facing reflected about its own place, its height kept
    at = page.evaluate(RECORDS)[0]
    keys(page, ']')
    turned = page.evaluate(RECORDS)[0]
    assert (turned['rotation'][1] - at['rotation'][1]) % 65536 in (16384,), (at['rotation'], turned['rotation'])
    assert page.evaluate(DEPTH) == depth + 1
    keys(page, 'Control+z', 'r')
    assert page.evaluate('viewer.gizmo.controls.mode') == 'rotate' and 'dim' not in (page.locator('#editRotate').get_attribute('class') or '')
    keys(page, 'g', 'Alt+X')
    mirrored = page.evaluate(RECORDS)[0]
    assert (mirrored['rotation'][1] - (32768 - at['rotation'][1])) % 65536 == 0, (at['rotation'], mirrored['rotation'])
    assert all(abs(a - b) < 1e-3 for a, b in zip(mirrored['location'], at['location'])) and mirrored['ladder'] == at['ladder'], mirrored
    assert 'sizeBy' not in mirrored and 'moved to the mirrored place and facing' in hint_of(page), (mirrored, hint_of(page))
    assert page.evaluate(DEPTH) == depth + 1
    keys(page, 'Control+z')
    keys(page, 'Shift+Alt+X')
    two = page.evaluate(RECORDS)
    assert len(two) == 2 and page.evaluate(DEPTH) == depth + 1, two
    copy = next(r for r in two if r['actor'] != at['actor'])
    assert copy['ladder'] == at['ladder'] and (copy['rotation'][1] - (32768 - at['rotation'][1])) % 65536 == 0, copy
    keys(page, 'Control+z')
    assert len(page.evaluate(RECORDS)) == 1
    page.evaluate('id => viewer.select(id)', lid)

    # ---- copy and paste: a second one alike, placed where clicked
    keys(page, 'Control+c', 'Control+v')
    sx, sy = box['x'] + box['width'] * 0.35, box['y'] + box['height'] * 0.7
    page.mouse.move(sx, sy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(sx, sy)
    page.wait_for_function('() => viewer.editState().added.filter(a => a.template?.kind === "ladder").length === 2')
    a, b = page.evaluate(RECORDS)
    assert a['ladder'] == b['ladder'] == dict(type='ladder', height=base) and a['actor'] != b['actor'] and a['id'] != b['id'], (a, b)
    other = page.evaluate('viewer.gizmo.active')
    assert other != lid
    # the clip holds the ladder as it was copied: the original changed after, a paste is still the copied one
    page.evaluate('id => viewer.select(id)', lid)
    keys(page, 'Control+c')
    page.evaluate('([id, h]) => viewer.setLadder(id, { type: "lift", height: h })', [lid, base + 192])
    keys(page, 'Control+v')
    page.mouse.move(sx + 40, sy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(sx + 40, sy)
    page.wait_for_function('() => viewer.editState().added.filter(a => a.template?.kind === "ladder").length === 3')
    third = page.evaluate('viewer.gizmo.active')
    assert ladder(page, third) == dict(type='ladder', height=base), ladder(page, third)
    keys(page, 'Control+z', 'Control+z')
    assert len(page.evaluate(RECORDS)) == 2 and ladder(page, lid) == dict(type='ladder', height=base), (page.evaluate(RECORDS), ladder(page, lid))
    # Select all of a kind takes both; Ctrl+G groups them, one undo step
    page.evaluate('id => viewer.select(id)', lid)
    assert page.locator('#editKindCount').inner_text() == '2'
    page.locator('#editKind').click()
    assert sorted(page.evaluate('viewer.gizmo.picks().ids')) == sorted([lid, other])
    before = page.evaluate(DEPTH)
    keys(page, 'Control+g')
    group = page.evaluate('id => viewer.groupOf(id)', lid)
    assert group and len(group['keys']) == 2, group
    keys(page, 'Control+z')
    assert page.evaluate('id => viewer.groupOf(id)', lid) is None and page.evaluate(DEPTH) == before
    # Delete, and Ctrl+Z brings it back
    page.evaluate('id => viewer.select(id)', other)
    keys(page, 'Delete')
    assert len(page.evaluate(RECORDS)) == 1
    keys(page, 'Control+z')
    assert len(page.evaluate(RECORDS)) == 2
    # the state read back holds both as they were
    state = page.evaluate(RECORDS)
    page.evaluate('async () => { await viewer.applyState(viewer.editState()); }')
    assert page.evaluate(RECORDS) == state, (state, page.evaluate(RECORDS))
    result['records'] = len(state)

    # ---- off the map's floor: both ends red, and no climb said
    lid = page.evaluate("() => [...viewer.roots.values()].find(r => r.userData.source.ladder && !r.userData.deleted)?.userData.source.id")
    page.evaluate('id => viewer.select(id)', lid)
    page.evaluate('c => viewer.gizmo.setPose([c[0] - 96 * 3 + 48, c[1] - 96 * 3 + 48, -200], null)', corner)
    ends = page.evaluate('id => viewer.ladderEnds(id)', lid)
    assert not ends['climbs'] and ends['why'] == ['foot', 'top'], ends
    assert page.evaluate(MARKS) == [RED, RED], page.evaluate(MARKS)
    assert page.locator('#ladderNote').inner_text() == 'No climb: there is no floor at its foot or its top.'
    page.close()
    assert not errors, errors
    return result


def place_ladder(page, at, yaw, height, kind='ladder'):
    """An invisible ladder from the Add panel, then put at the game point `at` turned `yaw` (rotator units) with its
    animation and height: its id."""
    page.evaluate('viewer.select(null)')
    keys(page, 'p')
    library_filters(page)
    page.locator('#libKind').select_option('Invisible')
    page.locator('.libitem[data-id="invisible-ladder"]').click()
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.47, box['y'] + box['height'] * 0.55
    page.mouse.move(cx, cy)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    count = page.evaluate('viewer.roots.size')
    page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    keys(page, 'p')
    lid = page.evaluate('viewer.gizmo.active')
    page.evaluate('([l, yaw]) => viewer.gizmo.setPose(l, [0, yaw * 360 / 65536, 0])', [at, yaw])
    page.evaluate('([id, l]) => viewer.setLadder(id, l)', [lid, dict(type=kind, height=height)])
    return lid


def check_ladder_prefab(browser, url, open_viewer):
    """Invisible ladders in prefabs (stage L4; a server that saves: --projects): two on the Bar saved as a prefab, kept
    as ladder records (schema 9); placed again, each as it was and where it was against the other; the placed prefab
    mirrored by Shift+Alt+X carries each to the mirrored place and facing, its height and animation kept; the prefab
    builder opens them, picks one with its section and changes its animation there as in a map, one undo step; one
    copied on the Bar comes along to the Police Station and Ctrl+V places it there as it was."""
    errors, result = [], {}
    page = open_viewer(browser, url.split('?')[0] + '?map=URB_Bar', errors)
    set_snap(page, 'off')
    real = page.evaluate("""() => [...viewer.roots.values()].find(r => r.userData.source.actor === 'TheWorld.PersistentLevel.XComLadder_3').userData.source.location""")
    a = place_ladder(page, [real[0], real[1] + 96, real[2]], 0, 384)
    b = place_ladder(page, [real[0] - 192, real[1] - 96, real[2]], 16384, 200, 'pipe')
    before = page.evaluate(RECORDS)
    assert sorted((r['ladder']['type'], r['ladder']['height']) for r in before) == [('ladder', 384), ('pipe', 200)], before
    page.evaluate('ids => viewer.gizmo.setSelection(ids, ids[0])', [a, b])
    records = page.evaluate('() => { const r = viewer.prefabRecords(); return { pieces: r.pieces, left: r.left }; }')
    assert records['left'] == [] and len(records['pieces']) == 2, records
    saved = page.evaluate("async () => viewer.savePrefab('Ladder prefab check')")
    doc = page.evaluate('id => viewer.prefabApi.load(id)', saved['id'])
    assert doc['schemaVersion'] == 13, doc['schemaVersion']      # (13 since ground strokes)
    kept = sorted(doc['pieces'], key=lambda p: p['ladder']['type'])
    assert [set(p) for p in kept] == [{'actor', 'template', 'ladder', 'location', 'rotation'}] * 2, kept
    assert [(p['template'], p['ladder'], p['rotation']) for p in kept] == [
        (dict(kind='ladder', version=1), dict(type='ladder', height=384), [0, 0, 0]),
        (dict(kind='ladder', version=1), dict(type='pipe', height=200), [0, 16384, 0])], kept
    # placed again: each as it was, and where it was against the other
    placed = page.evaluate("""async id => {
      const T = await import('/vendor/three/three.module.js'), doc = await viewer.prefabApi.load(id), clip = await viewer.prefabClip(doc);
      if (clip.left.length) return { left: clip.left };
      await viewer.pasteSnapshot(clip, new T.Matrix4().makeTranslation(0, 0, 0));
      return { ids: viewer.gizmo.picks().ids };
    }""", saved['id'])
    assert 'ids' in placed, placed
    now = page.evaluate(RECORDS)
    assert len(now) == 4, now
    old = sorted(before, key=lambda r: r['ladder']['type'])
    fresh = sorted((r for r in now if r['actor'] not in {x['actor'] for x in before}), key=lambda r: r['ladder']['type'])
    assert [(r['ladder'], r['rotation'][1] % 65536) for r in fresh] == [(r['ladder'], r['rotation'][1] % 65536) for r in old], (fresh, old)
    apart = lambda rs: [rs[1]['location'][k] - rs[0]['location'][k] for k in range(3)]      # noqa: E731
    assert all(abs(u - v) < 1e-2 for u, v in zip(apart(fresh), apart(old))), (fresh, old)
    # the placed prefab mirrored (a mirrored copy, Shift+Alt+X) across X: each ladder at the mirrored place and facing
    # (the one facing along X is the active one, so the gizmo's X is the world's in either space)
    ids = page.evaluate("""ids => ids.filter(id => viewer.ladderOf(id))
      .sort((p, q) => viewer.roots.get(p).userData.source.rotation[1] - viewer.roots.get(q).userData.source.rotation[1])""", placed['ids'])
    assert len(ids) == 2, ids
    page.evaluate('ids => viewer.gizmo.setSelection(ids, ids[0])', ids)
    pivot = page.evaluate('(() => { const f = viewer.gizmo.pivotFrame(); return [f.position.x, f.position.z, f.position.y]; })()')
    keys(page, 'Shift+Alt+X')
    after = page.evaluate(RECORDS)
    assert len(after) == 6, after
    copies = [r for r in after if r['actor'] not in {x['actor'] for x in now}]
    for c in copies:
        twin = next(r for r in fresh if r['ladder'] == c['ladder'])
        assert abs(c['location'][0] - (2 * pivot[0] - twin['location'][0])) < 1e-2, (c, twin, pivot)
        assert abs(c['location'][1] - twin['location'][1]) < 1e-2 and abs(c['location'][2] - twin['location'][2]) < 1e-2, (c, twin)
        assert (c['rotation'][1] - (32768 - twin['rotation'][1])) % 65536 == 0, (c['rotation'], twin['rotation'])
    assert sorted(c['ladder']['type'] for c in copies) == ['ladder', 'pipe'], copies
    result['mirrored'] = sorted(c['rotation'][1] % 65536 for c in copies)
    # the prefab builder: both drawn, one picked with its section, its animation changed as in a map, one undo step
    builder = open_viewer(browser, url.split('?')[0] + f"?prefab={saved['id']}", errors)
    builder.wait_for_function('viewer.builderMode && viewer.builderDocument().pieces.length === 2', timeout=120000)
    pieces = builder.evaluate('viewer.builderDocument().pieces')
    assert sorted(p['ladder']['type'] for p in pieces) == ['ladder', 'pipe'] and builder.evaluate('viewer.dirty()') is False, pieces
    pid = builder.evaluate("() => [...viewer.roots.values()].find(r => r.userData.source.ladder?.type === 'pipe').userData.source.id")
    builder.evaluate('id => viewer.select(id)', pid)
    assert builder.locator('#details h2').inner_text() == 'Invisible ladder'
    assert builder.locator('#ladderBox').is_visible() and builder.locator('#ladderType button.on').inner_text() == 'Drain pipe'
    note = builder.locator('#ladderNote').inner_text()
    assert note.startswith(('Soldiers climb it as a drain pipe', 'No climb')), note
    builder.locator('#ladderType button[data-value="lift"]').click()
    assert sorted(p['ladder']['type'] for p in builder.evaluate('viewer.builderDocument().pieces')) == ['ladder', 'lift']
    assert builder.evaluate('viewer.dirty()') is True
    keys(builder, 'Control+z')
    assert sorted(p['ladder']['type'] for p in builder.evaluate('viewer.builderDocument().pieces')) == ['ladder', 'pipe']
    result['builder note'] = note
    builder.close()
    page.evaluate('id => viewer.prefabApi.remove(id)', saved['id'])
    # ---- the copy carried to another map: copied on the Bar, Ctrl+V on the Police Station places it as it was
    page.evaluate('id => viewer.select(id)', a)
    keys(page, 'Control+c')
    page.evaluate('q => { void viewer.goTo(q); }', {'map': 'URB_PoliceStation'})
    try: page.locator('#leaveDiscard').click(timeout=4000)
    except Exception: pass      # (nothing unsaved: no question)
    page.wait_for_function("new URLSearchParams(location.search).get('map') === 'URB_PoliceStation'", timeout=60000)
    page.wait_for_function("window.viewer && document.querySelector('#loading').hidden", timeout=180000)
    page.wait_for_timeout(500)
    assert page.locator('#dragHint').inner_text() == 'The copy came along: Ctrl+V places it here', hint_of(page)
    keys(page, 'Control+v')
    page.wait_for_function('viewer.placing()', timeout=60000)
    box = page.locator('#viewport > canvas').bounding_box()
    point = (box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.55)
    page.mouse.move(*point)
    page.wait_for_function('viewer.placing()?.ghost.visible', timeout=30000)
    page.mouse.click(*point)
    page.wait_for_function('!viewer.placing()', timeout=60000)
    (carried,) = page.evaluate(RECORDS)
    assert carried['ladder'] == dict(type='ladder', height=384) and carried['template'] == dict(kind='ladder', version=1), carried
    result['carried'] = carried['location']
    page.close()
    assert not errors, errors
    return result
