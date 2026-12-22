"""Buildings, floor boxes, floor placement and tile checks for browser_smoke.py."""
import re

from browser_common import CAMERA, check_option, choose, look_down, settled, skip, type_pose, library_filters


def check_map_buildings(page):
    """The map's own buildings made editable (private/plans/done/map-buildings-editable-plan.md, E4): drawn as the
    project's are, a box stretched, a storey pasted on top (a new box, no volume of the map's), a building deleted and
    restored, each undone; what the project would save holds only the changed ones."""
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && viewer.data.exporterVersion >= 21"):
        return skip('map-buildings', 'needs a map (not a preview) of export 21 or later', whole=True)
    mine = "() => viewer.buildings().filter(b => b.replaces).map(b => b.id)"
    ids = page.evaluate(mine)
    if not ids: return skip('map-buildings', 'the map has no building of its own', whole=True)
    saved = "() => JSON.stringify(viewer.savedBuildings())"
    assert page.evaluate(saved) == '[]' and page.evaluate('viewer.mapEdits()') == {'changed': [], 'gone': []}
    # each editable building of the map is the export's, one id from its actor, every box naming its floor volume
    for b in page.evaluate("viewer.buildings().filter(b => b.replaces)"):
        assert b['id'].startswith('map:PersistentLevel.') and all(v for f in b['floors'] for v in f['volumes']), b
    target = ids[-1]
    if page.evaluate('viewer.data.name') in ('URB_ResearchOutpost', 'URB_ResearchOutpost_EWI'):
        # The roof building ends in a null volume slot in both packages. All its real boxes are editable.
        target = 'map:PersistentLevel.XComBuildingVolume_4'
        assert target in ids, ids
        assert page.evaluate('id => viewer.buildings().find(b => b.id === id).floors.map(f => f.boxes.length)', target) == [4, 6]
    box_of = "id => [...viewer.volumeRoots.values()].filter(r => r.userData.volume.building === id && !r.userData.deleted)" \
             ".sort((a, b) => a.userData.volume.floor - b.userData.volume.floor).map(r => [r.userData.source.id, viewer.volumeBox(r)])"
    page.evaluate('viewer.setVolumesShown(true)')
    [(first, box), *_] = page.evaluate(box_of, target)
    # stretched a tile: saved with replaces and the box's own volume; undone, nothing saved
    page.evaluate('([id, b]) => viewer.putVolume(id, [b[0], b[1], b[2], b[3] + 96, b[4], b[5]])', [first, box])
    assert page.evaluate('viewer.mapEdits()')['changed'] == [target]
    [rec] = page.evaluate('viewer.savedBuildings()')
    assert rec['replaces']['actor'].endswith(target.split('.')[-1]) and all(v for f in rec['floors'] for v in f['volumes']), rec
    page.keyboard.press('Control+z')
    assert page.evaluate(saved) == '[]'
    # a storey pasted on top of the top floor: a new box, with no volume of the map's
    *_, (top, _) = page.evaluate(box_of, target)
    page.evaluate('id => viewer.select(id)', top)
    page.keyboard.press('Control+c'); page.keyboard.press('Control+v')
    [rec] = page.evaluate('viewer.savedBuildings()')
    assert None in [v for f in rec['floors'] for v in f['volumes']], rec
    page.keyboard.press('Control+z')
    assert page.evaluate(saved) == '[]'
    # deleted (its boxes all gone: a deleted record), with no list of changed buildings in the view (taken out on
    # 23 November 2026), restored, both undone
    page.evaluate('ids => { viewer.gizmo.setSelection(ids, ids[0]); viewer.deleteVolumes(); }', [i for i, _ in page.evaluate(box_of, target)])
    assert page.evaluate('viewer.savedBuildings()') == [{'id': target, 'replaces': rec['replaces'], 'deleted': True}]
    assert page.locator('#volumeChanged').count() == 0 and 'Restore the map' not in page.locator('#volumePanel').inner_text()
    page.evaluate('id => viewer.restoreMapBuildings([id])', target)
    assert page.evaluate(saved) == '[]'
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.mapEdits()')['gone'] == [target]
    page.keyboard.press('Control+z')
    assert page.evaluate(saved) == '[]'
    # building edits alone count as changes: the chip says so and Reset all is offered; it puts the map's building
    # back and takes the project's own boxes away, as one undo step
    before = page.evaluate('viewer.changes().total')
    page.evaluate('([id, b]) => viewer.putVolume(id, [b[0], b[1], b[2], b[3] + 96, b[4], b[5]])', [first, box])
    own = page.evaluate('([b]) => viewer.addVolumes([{ box: [b[0], b[1], b[2], b[0] + 96, b[1] + 96, b[2] + 192], floor: 0 }], viewer.newBuilding()).length', [box])
    assert own == 1 and len(page.evaluate('viewer.savedBuildings()')) == 2
    count = page.evaluate('viewer.changes()')
    assert count['buildings'] == 2 and count['total'] == before + 2, count
    assert '2 buildings' in page.locator('#editCount').inner_text() and page.locator('#editResetAll').is_visible()
    page.evaluate('viewer.setVolumesShown(false)')
    page.locator('#editResetAll').click()
    assert page.evaluate(saved) == '[]' and page.evaluate('viewer.changes().buildings') == 0
    page.keyboard.press('Control+z')
    assert len(page.evaluate('viewer.savedBuildings()')) == 2
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert page.evaluate(saved) == '[]'
    page.evaluate('viewer.select(null)')
    page.evaluate('viewer.setVolumesShown(false)')
    check_van_buildings(page)


def check_van_buildings(page):
    """Discord B15: the grey boxes of a van's own building show what the Build does with it: its van deleted, they go;
    moved, they follow it; copied, the copy has boxes of its own; with the map's pieces cleared, no grey box is left;
    each undone."""
    vans = [a for a in (page.evaluate('viewer.families()') or {}).get('assemblies', []) if a['family'] == 'van']
    if not vans or not any(o['van'] for o in page.evaluate('viewer.ownBoxes()')):
        return skip('map-buildings', 'the map has no van with a building of its own')
    van = vans[0]
    short = lambda a: a.split('.')[-1]  # noqa: E731
    parts = {short(m) for m in van['members']}
    [building] = page.evaluate("""parts => viewer.data.buildings.filter(b => b.van && b.floors.some(f => (f.members ?? [])
      .some(m => parts.includes(m.actor.split('.').at(-1))))).map(b => b.name)""", sorted(parts))
    pivot = page.evaluate("a => [...viewer.roots.keys()].find(k => { const o = viewer.roots.get(k).userData.source; "
                          "return !o.added && o.actor.split('.').at(-1) === a; })", short(van['pivot']))
    before = page.evaluate('viewer.ownBoxes()')
    mine = [o for o in before if o['building'] == building]
    assert mine and not any(o['moved'] for o in before), before
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    # deleted: its boxes go, the others stay; the floors code no longer has it; undone, back
    page.evaluate('id => viewer.select(id)', pivot)
    page.evaluate('document.activeElement?.blur?.()'); page.keyboard.press('Delete')
    after = page.evaluate('viewer.ownBoxes()')
    assert [o for o in after if o['building'] == building] == [] and len(after) == len(before) - len(mine), after
    assert building not in page.evaluate('viewer.allBuildings().map(b => b.name)')
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.ownBoxes()') == before
    # moved two tiles east: its boxes two tiles east, read as moved with it
    page.evaluate('id => viewer.select(id)', pivot)
    page.evaluate("async () => { const T = await import('/vendor/three/three.module.js'); viewer.gizmo.moveBy(new T.Matrix4().makeTranslation(192, 0, 0)); }")
    moved = [o for o in page.evaluate('viewer.ownBoxes()') if o['building'] == building]
    assert len(moved) == len(mine) and all(o['moved'] for o in moved), moved
    for o, m in zip(mine, moved):
        assert all(abs(m['box'][k] - o['box'][k] - (192 if k in (0, 3) else 0)) < 0.01 for k in range(6)), (o, m)
    carried = page.evaluate('n => viewer.allBuildings().find(b => b.name === n).floors[0].boxes[0].min[0]', building)
    assert abs(carried - min(o['box'][0] for o in moved if o['floor'] == 0)) < 0.01, carried
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.ownBoxes()') == before
    # copied (Ctrl+C, Ctrl+V): the copy brings a building of its own, its boxes carried from the van's to the copy
    # (the Build clones the van's building for the copy); the copy deleted, they go; both undone
    page.evaluate('id => viewer.select(id)', pivot)
    count = page.evaluate('viewer.roots.size')
    view = page.locator('#viewport > canvas').bounding_box()
    cx, cy = view['x'] + view['width'] / 2, view['y'] + view['height'] / 2
    page.keyboard.press('Control+c'); page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible'); page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size > n', arg=count)
    copy_pivot = page.evaluate("""a => [...viewer.roots.values()].find(r => r.userData.source.added
                                    && r.userData.source.added.from.actor.split('.').at(-1) === a).userData.source.id""", short(van['pivot']))
    copies = [o for o in page.evaluate('viewer.ownBoxes()') if o['copy']]
    assert len(copies) == len(mine) and all(o['building'] == building and o['van'] for o in copies), copies
    # (a piece's box is [x0, x1, y0, y1, z0, z1], a grey box [x0, y0, z0, x1, y1, z1])
    moved_by = [b - a for a, b in zip(page.evaluate('id => viewer.pieceBox(id)', pivot), page.evaluate('id => viewer.pieceBox(id)', copy_pivot))]
    shift = [moved_by[k] for k in (0, 2, 4, 1, 3, 5)]
    for o, c in zip(mine, copies):
        assert all(abs(c['box'][k] - o['box'][k] - shift[k]) < 0.5 for k in range(6)), (o, c, shift)
    assert [o for o in page.evaluate('viewer.ownBoxes()') if not o['copy']] == before
    page.evaluate('id => viewer.select(id)', copy_pivot)
    page.evaluate('document.activeElement?.blur?.()'); page.keyboard.press('Delete')
    assert not any(o['copy'] for o in page.evaluate('viewer.ownBoxes()'))
    page.keyboard.press('Control+z')
    assert len([o for o in page.evaluate('viewer.ownBoxes()') if o['copy']]) == len(mine)
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.ownBoxes()') == before
    # the map's pieces cleared: no grey box (the Build takes every building of a cleared map); undone, back
    page.evaluate('viewer.select(null)')
    dims = page.evaluate('viewer.data.tileGrid.dimensions')
    page.evaluate('dims => viewer.clearParts(["pieces"], { size: dims, ask: false })', dims)
    assert page.evaluate('viewer.ownBoxes()') == []
    page.keyboard.press('Control+z')
    assert page.evaluate('viewer.ownBoxes()') == before and not page.evaluate('viewer.cleared()')
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth


def check_cursor_floors(page):
    """A building's floors as the cursor's (the building cursor floors plan): the Buildings view's tick on a building of
    the project's, on for a new one (decision D2, since EXP-96); off, the cursor's floors over it are the map's; on, its
    own (each 2 under its box's bottom, the building's floor numbers), the panel says where they start and warns of
    none for the map's, the record says cursorFloors and the project keeps it; Ctrl+Z takes it off again. A floor
    starting under the one before it is warned of."""
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && Boolean(viewer.data.tileGrid?.origin)"
                         " && viewer.data.exporterVersion >= 20"):
        return skip('cursor-floors', 'needs a map (not a preview) with a tile grid and cursor floors', whole=True)
    page.evaluate('viewer.select(null)')
    x0, y0, z0 = (round(v) for v in page.evaluate('viewer.data.tileGrid.origin'))
    low = [x0 + 96 * 4, y0 + 96 * 4, z0, x0 + 96 * 6, y0 + 96 * 5, z0 + 160]         # floors 160 and 192 high
    high = low[:2] + [z0 + 160] + low[3:5] + [z0 + 352]
    page.evaluate('viewer.setVolumesShown(true)')
    ids = page.evaluate("boxes => viewer.addVolumes(boxes.map((box, floor) => ({ box, floor })), viewer.newBuilding())"
                        ".map(r => r.userData.source.id)", [low, high])
    page.evaluate('id => viewer.select(id)', ids[0])
    mine = "() => viewer.buildings().filter(b => !b.replaces)"
    # a new building has it on; taken off (one undo step), the map's floors are over it
    assert page.locator('#volumeCursorRow').is_visible() and page.locator('#volumeCursor').is_checked()
    assert page.evaluate(mine)[0].get('cursorFloors') is True
    page.locator('#volumeCursor').uncheck()
    assert 'cursorFloors' not in page.evaluate(mine)[0]
    over = "([x, y]) => viewer.cursorStoreys().filter(s => s.box[0] <= x && x <= s.box[3] && s.box[1] <= y && y <= s.box[4])" \
           ".map(s => [Math.round(s.box[2]), s.floor, s.building ?? null]).sort((a, b) => a[0] - b[0])"
    mid = [low[0] + 96, low[1] + 48]
    before = page.evaluate(over, mid)
    assert all(b[2] is None for b in before), before
    # ticked: one undo step; the floors over it its own, the panel's line says so
    page.locator('#volumeCursor').check()
    [rec] = page.evaluate(mine)
    assert rec['cursorFloors'] is True, rec
    assert page.evaluate(over, mid) == [[z0 - 2, 1, rec['name']], [z0 + 158, 2, rec['name']]], page.evaluate(over, mid)
    note = page.locator('#volumeNote').text_content()
    assert "are its own" in note and f'1 at {z0}, 2 at {z0 + 160}' in note, note
    assert 'mouse wheel would not stop' not in (page.locator('#volumeWarn').text_content() or '')
    assert page.evaluate('viewer.editState().buildings').__len__() >= 1
    assert any(b.get('cursorFloors') for b in page.evaluate('viewer.editState().buildings'))
    # a floor out of order is warned of: floor 2 dragged under floor 1's bottom
    page.evaluate('([id, b]) => viewer.putVolume(id, [b[0], b[1], b[2] - 200, b[3], b[4], b[5]])', [ids[1], high])
    page.evaluate('id => viewer.select(id)', ids[0])
    assert 'does not stop at it there' in page.locator('#volumeWarn').text_content()
    page.keyboard.press('Control+z')
    # saved as a prefab, the prefab's building has it; copied and pasted, the copy has it (prefab plan's clip)
    page.evaluate('viewer.select(null)')
    page.evaluate('viewer.setVolumesShown(false)')
    page.evaluate('viewer.setBoxesShown(true)')
    page.evaluate('id => viewer.select(id)', ids[0])
    doc = page.evaluate('viewer.prefabRecords()')
    assert [b.get('cursorFloors') for b in doc['buildings']] == [True], doc['buildings']
    page.keyboard.press('Control+c')
    page.keyboard.press('Control+v')
    view = page.locator('#viewport > canvas').first.bounding_box()
    page.mouse.click(view['x'] + view['width'] / 2, view['y'] + view['height'] / 2)
    page.wait_for_function('viewer.buildings().filter(b => !b.replaces).length === 2')
    copy = next(b for b in page.evaluate(mine) if b['name'].endswith(' copy'))
    assert copy.get('cursorFloors') is True, copy
    page.keyboard.press('Control+z')
    assert len(page.evaluate(mine)) == 1
    page.evaluate('viewer.select(null)')
    page.evaluate('viewer.setBoxesShown(false)')
    page.evaluate('viewer.setVolumesShown(true)')
    # Ctrl+Z takes the tick off, and once more puts it back on as the building was made
    page.keyboard.press('Control+z')
    assert 'cursorFloors' not in page.evaluate(mine)[0]
    assert page.evaluate(over, mid) == before
    page.keyboard.press('Control+z')
    assert page.evaluate(mine)[0].get('cursorFloors') is True
    page.keyboard.press('Control+z')
    assert page.evaluate(mine) == []
    page.evaluate('viewer.select(null)')
    page.evaluate('viewer.setVolumesShown(false)')


def check_floor_boxes(page):
    """View options' Floor boxes: off at first; on, the project's floor boxes are drawn in the normal view, where a
    click on a box's edge or the select box takes the whole building. It moves as the snap setting says (a drag of
    its arrows: smoothly with snap off, by levels at tile snap) and turns by quarter turns with what is picked, is
    copied with a piece as a new building, and deleted; each one undo step."""
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && Boolean(viewer.data.tileGrid?.origin)"):
        return skip('floor-boxes', 'needs a map (not a preview) with a tile grid', whole=True)
    state = page.evaluate('viewer.projectState()')
    page.evaluate('viewer.select(null)')
    assert not page.evaluate('viewer.boxesShown()') and not page.locator('#boxesToggle').is_checked()
    x0, y0, z0 = (round(v) for v in page.evaluate('viewer.data.tileGrid.origin'))
    low = [x0 + 96 * 4, y0 + 96 * 4, z0, x0 + 96 * 6, y0 + 96 * 5, z0 + 192]         # two tiles by one
    high = low[:2] + [z0 + 192] + low[3:5] + [z0 + 384]
    ids = page.evaluate("boxes => viewer.addVolumes(boxes.map((box, floor) => ({ box, floor }))).map(r => r.userData.source.id)", [low, high])
    page.evaluate('viewer.select(null)')
    boxes = "() => viewer.buildings().filter(b => !b.replaces).map(b => b.floors.map(f => f.boxes))"
    assert page.evaluate(boxes) == [[[low], [high]]]
    shown = "ids => ids.map(id => viewer.volumeRoots.get(id).visible)"
    assert page.evaluate(shown, ids) == [False, False] and page.evaluate('([x, y]) => viewer.pickVolumeEdge(x, y)', [10, 10]) is None
    # on: drawn, and an edge picks the building whole
    # (the Normal view's switches stand under its row in the rail's Views list, shown while the pointer is over it)
    page.locator('#viewsButton').hover()
    assert page.locator('#normalFlyout').is_visible()
    page.locator('#boxesToggle').check()
    page.mouse.move(700, 500)
    assert page.locator('#normalFlyout').is_hidden()
    assert page.evaluate('viewer.boxesShown()') and page.evaluate(shown, ids) == [True, True]
    page.evaluate('id => viewer.frame(viewer.volumeRoots.get(id))', ids[0])
    settled(page, CAMERA)
    edge = page.evaluate('p => viewer.screenOf(p)', [(low[0] + low[3]) / 2, low[1], low[5]])
    assert page.evaluate('([x, y]) => viewer.pickVolumeEdge(x, y)', edge) in ids
    picked = "() => viewer.gizmo.selection().map(r => r.userData.source.id).sort()"
    page.evaluate('id => viewer.select(id)', ids[0])
    assert page.evaluate(picked) == sorted(ids)
    assert page.locator('#volumePanel').is_visible() and page.locator('#volumeHead').text_content().startswith('Building')
    assert page.locator('#volumeNew').is_hidden() and page.locator('#volumeFloor').is_disabled() and page.locator('#inspector').is_hidden()
    # moved by a tile, then turned a quarter turn about the picked box's middle: both boxes follow, and stay boxes
    at = page.evaluate('viewer.gizmo.pose().location')
    page.evaluate('at => viewer.gizmo.setPose(at, null)', [at[0] + 96, at[1], at[2]])
    shift = lambda b, dx: [b[0] + dx, b[1], b[2], b[3] + dx, b[4], b[5]]
    assert page.evaluate(boxes) == [[[shift(low, 96)], [shift(high, 96)]]]
    page.evaluate('viewer.gizmo.setPose(null, [0, 77, 0])')         # rounded to a quarter turn
    turned = page.evaluate(boxes)[0]
    for (b,), was in zip(turned, (low, high)):
        assert [b[3] - b[0], b[4] - b[1], b[5] - b[2]] == [was[4] - was[1], was[3] - was[0], 192], (b, was)
    assert (turned[0][0][0] + turned[0][0][3]) / 2 == (low[0] + low[3]) / 2 + 96
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert page.evaluate(boxes) == [[[low], [high]]]
    # a drag of its up arrow, as TransformControls makes one, goes as the snap setting says (until 29 November 2026 a
    # building went by whole tiles and levels whatever the snap): 56 up is 56 with snap off, the nearest level at tile
    lift = lambda dz: page.evaluate('''dz => { const c = viewer.gizmo.controls, p = c.object; c.dispatchEvent({type: 'mouseDown'});
        p.position.y += dz; p.updateMatrixWorld(true); c.dispatchEvent({type: 'objectChange'}); c.dispatchEvent({type: 'mouseUp'}); }''', dz)
    up = lambda b, dz: [b[0], b[1], b[2] + dz, b[3], b[4], b[5] + dz]
    snap_was = page.evaluate('viewer.gizmo.snap')
    page.evaluate('id => viewer.select(id)', ids[0])
    for snap, dz in (('off', 56), ('fine', 48), ('tile', 64)):
        page.evaluate('s => viewer.setSnapMode(s)', snap)
        lift(56)
        assert page.evaluate(boxes) == [[[up(low, dz)], [up(high, dz)]]], (snap, page.evaluate(boxes))
        page.keyboard.press('Control+z')
    page.evaluate('s => viewer.setSnapMode(s)', snap_was)
    assert page.evaluate(boxes) == [[[low], [high]]]
    # in the Buildings view the top's handle, dragged 40 up with the mouse, stretches it 40 with snap off (to the
    # levels whatever the snap until 29 November 2026) and to a level at tile snap
    page.evaluate('viewer.setVolumesShown(true)')
    page.evaluate('id => viewer.select(id)', ids[0])
    top = [(low[0] + low[3]) / 2, (low[1] + low[4]) / 2, low[5]]
    rise = [b - a for a, b in zip(page.evaluate('p => viewer.screenOf(p)', top), page.evaluate('p => viewer.screenOf(p)', top[:2] + [top[2] + 40]))]
    for snap in ('off', 'tile'):
        page.evaluate('s => viewer.setSnapMode(s)', snap)
        x, y = page.evaluate("viewer.volumeHandle('z1')")
        page.mouse.move(x, y); page.mouse.down()
        page.mouse.move(x + rise[0], y + rise[1], steps=6)
        page.mouse.up()
        got = page.evaluate(boxes)[0][0][0][5]
        if snap == 'off':
            assert abs(got - (low[5] + 40)) < 4, (snap, got, low)
        else:
            assert abs(got - (low[5] + 40)) > 10, (snap, got, low)
        page.keyboard.press('Control+z')
        assert page.evaluate(boxes) == [[[low], [high]]]
    page.evaluate('s => viewer.setSnapMode(s)', snap_was)
    page.evaluate('viewer.setVolumesShown(false)')
    # the select box takes it, with the pieces
    page.evaluate('viewer.select(null)')
    page.evaluate('box => viewer.setPickBox(box)', [low[0] + 80, low[1] + 30, low[2] + 80, low[0] + 110, low[1] + 60, low[2] + 110])
    assert ids[0] in page.evaluate('viewer.pickHits()') and 'floor box' in page.locator('#boxBarText').inner_text()
    page.keyboard.press('Enter')
    assert set(ids) <= set(page.evaluate(picked))
    # Floor boxes alone now copy too (prefab builder W); with a piece they still make a new building.
    page.evaluate('id => viewer.select(id)', ids[0])
    page.keyboard.press('Control+c')
    assert '1 building' in page.locator('#dragHint').inner_text()
    assert page.evaluate('viewer.snapshot().entries.length === 0 && viewer.snapshot().volumes.length === 2')
    piece = page.evaluate("[...viewer.roots.keys()].find(k => { const r = viewer.roots.get(k), o = r.userData.source;"
                          " return r.visible && !o.hidden && !o.environment && !o.added && !o.stream && viewer.gizmo.linkedCount(k) === 0 && !viewer.recipeOf(k); })")
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [piece, ids[0]])
    assert len(page.evaluate(picked)) == 3
    page.keyboard.press('Control+c')
    assert '1 building' in page.locator('#dragHint').inner_text()
    page.keyboard.press('Control+v')
    view = page.locator('#viewport > canvas').first.bounding_box()
    page.mouse.click(view['x'] + view['width'] / 2, view['y'] + view['height'] / 2)
    page.wait_for_function('viewer.buildings().filter(b => !b.replaces).length === 2')
    copy = next(b for b in page.evaluate('viewer.buildings()') if b['name'].endswith(' copy'))
    assert [len(f['boxes']) for f in copy['floors']] == [1, 1]
    assert [b - a for a, b in zip(copy['floors'][0]['boxes'][0][:3], copy['floors'][0]['boxes'][0][3:])] == [192, 96, 192]
    assert len(page.evaluate(picked)) == 3 and len(page.evaluate('viewer.editState().added')) >= 1
    page.keyboard.press('Control+z')
    assert page.evaluate(boxes) == [[[low], [high]]]
    # deleted, and back
    page.evaluate('id => viewer.select(id)', ids[1])
    page.keyboard.press('Delete')
    assert page.evaluate(boxes) == [] and '1 building' in page.locator('#dragHint').inner_text()
    page.keyboard.press('Control+z')
    assert page.evaluate(boxes) == [[[low], [high]]]
    # the map's buildings that stay fixed (a van's) show in grey here too: picked by an edge or the select box, and
    # copied with a piece as a building of the project; they are never moved or deleted
    own = page.evaluate('viewer.ownBoxes()')
    if own:
        page.evaluate('viewer.select(null); viewer.frame()')
        settled(page, CAMERA)
        spot = None
        for o in own:
            b = o['box']
            x, y = page.evaluate('p => viewer.screenOf(p)', [(b[0] + b[3]) / 2, b[1], b[5]])
            if 320 < x < 1150 and 150 < y < 800 and page.evaluate('([x, y]) => viewer.ownEdge(x, y)', [x, y]) == o['building']:
                spot = (o, x, y); break
        assert spot, 'no box of the map has an edge in view'
        o, x, y = spot
        page.mouse.click(x, y)
        assert page.evaluate('viewer.ownSelected()') == [o['building']] and page.evaluate(picked) == []
        assert page.locator('#volumePanel').is_visible() and "The map's box" in page.locator('#volumeTitle').text_content()
        assert 'building of your own' in page.locator('#volumeNote').text_content()
        page.keyboard.press('Delete')
        assert 'not deleted' in page.locator('#dragHint').inner_text()
        page.keyboard.press('Escape')
        assert page.evaluate('viewer.ownSelected()') == [] and page.locator('#volumePanel').is_hidden()
        b = o['box']
        mid = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2]
        page.evaluate('box => viewer.setPickBox(box)', [mid[0] - 1, mid[1] - 1, mid[2] - 1, mid[0] + 1, mid[1] + 1, mid[2] + 1])
        assert any(i.startswith('own:') for i in page.evaluate('viewer.pickHits()')) and 'floor box' in page.locator('#boxBarText').inner_text()
        page.keyboard.press('Enter')
        assert o['building'] in page.evaluate('viewer.ownSelected()')
        # with a piece (Ctrl+click on the edge adds it), a copy has a building of the project with the same boxes
        page.evaluate('id => viewer.select(id)', piece)
        assert page.evaluate('viewer.ownSelected()') == []
        page.keyboard.press('v')        # (no gizmo in the way of the click)
        page.keyboard.down('Control'); page.mouse.click(x, y); page.keyboard.up('Control')
        page.keyboard.press('g')
        assert page.evaluate('viewer.ownSelected()') == [o['building']] and page.evaluate(picked) == [piece]
        page.keyboard.press('Control+c')
        assert '1 building' in page.locator('#dragHint').inner_text()
        page.keyboard.press('Control+v')
        view = page.locator('#viewport > canvas').first.bounding_box()
        page.mouse.click(view['x'] + view['width'] / 2, view['y'] + view['height'] / 2)
        page.wait_for_function('viewer.buildings().filter(b => !b.replaces).length === 2')
        copy = next(c for c in page.evaluate('viewer.buildings()') if c['name'].endswith(' copy'))
        assert sum(len(f['boxes']) for f in copy['floors']) == sum(1 for q in own if q['building'] == o['building']), copy
        assert copy['name'] == o['building'].split('.')[-1] + ' copy' and page.evaluate('viewer.ownBoxes()') == own
        page.keyboard.press('Control+z')
        assert page.evaluate(boxes) == [[[low], [high]]]
        page.evaluate('viewer.select(null)')
    # grouped with a piece, the building is a member: the piece takes it along, the boxes drawn or not
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [ids[0], piece])
    page.keyboard.press('Control+g')
    [g] = page.evaluate('viewer.editState().groups')
    building = page.evaluate('viewer.buildings().find(b => !b.replaces).id')
    assert {'building': building} in g['members'] and len(g['members']) == 2, g
    assert '1 piece and 1 building' in page.locator('#groupTitle').text_content()
    page.evaluate('viewer.setBoxesShown(false)')
    page.evaluate('id => viewer.select(id)', piece)
    assert set(ids) <= set(page.evaluate(picked)) and page.evaluate(shown, ids) == [False, False]
    at = page.evaluate('viewer.gizmo.pose().location')
    page.evaluate('at => viewer.gizmo.setPose(at, null)', [at[0] + 96, at[1], at[2]])
    assert page.evaluate(boxes) == [[[shift(low, 96)], [shift(high, 96)]]]
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert page.evaluate(boxes) == [[[low], [high]]] and page.evaluate('viewer.editState().groups') == []
    page.evaluate('viewer.setBoxesShown(true)')
    # a light is a member as a piece is: grouped with a piece, the piece takes it along with the lights hidden
    lamp = page.evaluate("[...viewer.lightRoots.values()].find(r => r.userData.source.role === 'static' && r.userData.source.layer === 'base'"
                         " && !r.userData.source.referencedBy?.length)?.userData.source")
    if lamp:
        page.locator('#viewsButton').hover()
        page.locator('#normalLights').check()
        page.mouse.move(700, 500)
        assert page.evaluate('viewer.normalLights() && viewer.lightsShown() && !viewer.lightsOn()')
        page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [lamp['id'], piece])
        if len(page.evaluate(picked)) == 2:      # (a light shown to be read only joins no selection)
            page.keyboard.press('Control+g')
            [g] = page.evaluate('viewer.editState().groups')
            assert {'package': lamp['sourcePackage'], 'level': 'base', 'actor': lamp['actor']} in g['members'], g
            assert '1 piece and 1 light' in page.locator('#groupTitle').text_content()
            page.evaluate('viewer.setNormalLights(false)')
            page.evaluate('id => viewer.select(id)', piece)
            assert lamp['id'] in page.evaluate(picked)
            # the Lights view: only lights are picked, and a grouped light moves on its own
            page.keyboard.press('Shift+L')
            assert page.evaluate('viewer.lightsOn()') and page.evaluate(picked) == []
            assert 'on' in page.locator('#editLights').get_attribute('class') and 'on' not in page.locator('#editNormal').get_attribute('class')
            assert page.evaluate(shown, ids) == [False, False]
            view = page.locator('#viewport > canvas').first.bounding_box()
            page.mouse.click(view['x'] + view['width'] / 2, view['y'] + view['height'] / 2)
            assert all(i.startswith('light') for i in page.evaluate(picked)), page.evaluate(picked)
            page.evaluate('id => viewer.select(id)', lamp['id'])
            assert page.evaluate(picked) == [lamp['id']]
            page.evaluate('box => viewer.setPickBox(box)', [lamp['location'][0] - 20, lamp['location'][1] - 20, lamp['location'][2] - 20,
                                                             lamp['location'][0] + 20, lamp['location'][1] + 20, lamp['location'][2] + 20])
            assert page.evaluate('viewer.pickHits()') == [lamp['id']]
            page.keyboard.press('Escape')
            # a piece picked from a list leaves the view; Shift+N is the normal view's key
            page.evaluate('id => viewer.select(id)', piece)
            assert not page.evaluate('viewer.lightsOn()') and 'on' in page.locator('#editNormal').get_attribute('class')
            page.keyboard.press('Shift+L'); page.keyboard.press('Shift+B')
            assert page.evaluate('viewer.volumesOn() && !viewer.lightsOn() && !viewer.lightsShown()')
            page.keyboard.press('Shift+N')
            assert not page.evaluate('viewer.volumesOn() || viewer.lightsOn()')
            page.keyboard.press('Control+z')
            assert page.evaluate('viewer.editState().groups') == []
        page.evaluate('viewer.setNormalLights(false)')
        page.evaluate('viewer.select(null)')
    # off: the boxes go from the view and from the selection, the piece stays
    page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [piece, ids[0]])
    page.locator('#viewsButton').hover()
    page.locator('#boxesToggle').uncheck()
    page.mouse.move(700, 500)
    assert page.evaluate(shown, ids) == [False, False] and page.evaluate(picked) == [piece]
    # the Buildings view still has each box on its own
    page.evaluate('viewer.setVolumesShown(true)')
    page.evaluate('id => viewer.select(id)', ids[0])
    assert page.evaluate(picked) == [ids[0]] and page.locator('#volumeHead').text_content().startswith('Buildings view')
    assert page.locator('#volumeNew').is_visible() and not page.locator('#volumeFloor').is_disabled()
    page.evaluate('viewer.setVolumesShown(false)')
    page.keyboard.press('Control+z')
    assert page.evaluate(boxes) == [] and page.evaluate('viewer.projectState()') == state


def check_floor_on_no_collision(page, count):
    """A piece that collides with nothing is no ground, as the game's floor trace passes through it (LSmallScout_River's
    background mountains, scaled 80 times, wrap the map in a hull whose top is 10526 up: an invisible floor from the Add
    panel went up there); a floor placed with the cursor on such a piece stands on its top all the same (a locomotive
    that collides with nothing, Bar's bus stop here). Undone after."""
    # (the largest such prop, 1 to 8 levels tall, standing on other ground, measured with it hidden; then, shown, it
    # changes nothing: the ground under it is what the game finds, not its roof)
    piece = page.evaluate("""() => {
      const out = [];
      for (const r of viewer.roots.values()) {
        const s = r.userData.source, b = r.visible && s.collides === false && !s.environment && !s.cover && !s.added
          && r.userData.parts?.length && viewer.pieceBox(s.id);
        if (!b || b[1] - b[0] < 150 || b[3] - b[2] < 150 || b[5] - b[4] > 512) continue;
        const at = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2];
        r.visible = false;
        const below = viewer.groundAt(at[0], at[1], b[5] + 96);
        r.visible = true;
        if (below != null && b[5] - below >= 64 && Math.abs(b[4] - below) <= 64)
          out.push({ id: s.id, at, top: b[5], below, ground: viewer.groundAt(at[0], at[1], b[5] + 96), area: (b[1] - b[0]) * (b[3] - b[2]) });
      }
      return out.sort((a, b) => b.area - a.area)[0] ?? null; }""")
    if not piece:
        return skip('cover-no-collision', 'the map has no piece that collides with nothing standing over other ground')
    assert piece['ground'] == piece['below'], piece
    page.evaluate('viewer.select(null)')
    page.keyboard.press('p')
    library_filters(page)
    page.locator('#libKind').select_option('Invisible')
    page.locator('.libitem[data-id="invisible-floor"]').click()
    look_down(page, [*piece['at'], piece['top']], 900)
    at = page.evaluate('p => viewer.screenOf(p)', [*piece['at'], piece['top']])
    under = page.evaluate('([x, y]) => { const h = viewer.pick(x, y); return h ? viewer.roots.get(h.object.userData.objectId)?.userData.source.id : null; }', at)
    assert under == piece['id'], (under, piece)
    page.mouse.move(*at)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(*at)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count)
    # (the Add panel closed again, as the cover check closes it after each placing: P toggles it, and floor-placing's P
    # after this check closed it)
    page.keyboard.press('p')
    assert page.locator('#library').is_hidden()
    top = page.evaluate('viewer.editState().added[0].location[2]')      # (a floor's location is its top)
    assert piece['ground'] + 32 < top <= piece['top'] + 1.5, (top, piece)
    page.evaluate('document.activeElement?.blur?.()')
    page.keyboard.press('Control+z')
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.roots.size') == count and page.evaluate('viewer.changes().total') == 0


def check_floor_paste(page, cx, cy):
    """KB-4: the selected two-tile invisible floor copied and pasted elsewhere stands 1 unit over the highest ground under
    its tiles' centres, as Fit to ground puts it (a paste had no ground measure); a typed Z and a Shift+drag copy keep
    the height they are given. Everything undone after."""
    depth, n = page.evaluate('viewer.gizmo.undoDepth()'), page.evaluate('viewer.roots.size')
    page.keyboard.press('f')
    settled(page, CAMERA)
    page.evaluate('document.activeElement?.blur?.()')
    page.keyboard.press('Control+c'); page.keyboard.press('Control+v')
    page.mouse.move(cx + 140, cy + 60)
    page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(cx + 140, cy + 60)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=n)
    note = page.locator('#coverNote').inner_text()
    assert re.search(r'Its top is 1 unit( to [\d.]+ units)? over the ground', note) and 'Below the ground' not in note, note
    pasted = page.evaluate('viewer.gizmo.pose()')['location']
    # a typed Z keeps the height typed: the floor 20 units higher, nothing fitted
    page.locator('#posZ').fill(str(pasted[2] + 20)); page.locator('#posZ').press('Enter')
    note = page.locator('#coverNote').inner_text()
    assert re.search(r'Its top is 21 units', note), note
    page.evaluate('document.activeElement?.blur?.()'); page.keyboard.press('Control+z')
    # a Shift+drag copy along X keeps the height it was dragged at
    if page.evaluate("viewer.gizmo.mode !== 'translate'"): page.evaluate("viewer.gizmo.setMode('translate')")
    if page.evaluate("viewer.gizmo.space !== 'world'"): page.evaluate('viewer.gizmo.toggleSpace()')
    ends = page.evaluate("""async () => { const T = await import('/vendor/three/three.module.js');
      const c = viewer.gizmo.controls, at = c.object.getWorldPosition(new T.Vector3()), box = viewer.renderer.domElement.getBoundingClientRect();
      const screen = v => { const p = v.clone().project(viewer.camera); return [box.left + (p.x + 1) / 2 * box.width, box.top + (1 - p.y) / 2 * box.height]; };
      return [screen(at), screen(at.clone().add(new T.Vector3(viewer.camera.position.distanceTo(at) * 0.1, 0, 0)))]; }""")
    (x0, y0), (x1, y1) = ends
    length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    for d in range(20, 140, 6):
        page.mouse.move(x0 + ux * d, y0 + uy * d)
        if page.evaluate('viewer.gizmo.controls.axis') == 'X': break
    assert page.evaluate('viewer.gizmo.controls.axis') == 'X', ends
    hx, hy = x0 + ux * d, y0 + uy * d
    page.keyboard.down('Shift'); page.mouse.down(); page.mouse.move(hx + ux * 80, hy + uy * 80, steps=5)
    page.mouse.up(); page.keyboard.up('Shift')
    page.wait_for_function('n => viewer.roots.size === n + 2', arg=n)
    dragged = page.evaluate('viewer.gizmo.pose()')['location']
    assert abs(dragged[2] - pasted[2]) < 0.01 and abs(dragged[0] - pasted[0]) > 1, (pasted, dragged)
    page.evaluate('document.activeElement?.blur?.()')
    while page.evaluate('viewer.gizmo.undoDepth()') > depth:
        page.keyboard.press('Control+z')
    assert page.evaluate('viewer.roots.size') == n


def check_floor_placing(page, is_bar):
    """Floor pieces on the map: the piece list's Floors (flat pieces carrying the saved floor tiles, not decorations);
    one is placed as any piece is (Level snap went on 21 November 2026: the custom geometry improvements plan, D5), and
    the piece panel's Align to Level puts it at its height in its map moved by whole levels, the nearest (Bar: a
    sidewalk dropped on a sidewalk stacks on it, and Level puts it back at the sidewalks' height); a pasted floor piece
    is known as one too; a decoration (Bar's rug) is no floor piece. Moved up with the gizmo with snap off, a floor
    piece moves freely, and Level puts it back on a level."""
    count, original = page.evaluate('viewer.roots.size'), page.evaluate('viewer.gizmo.active')
    info = page.evaluate('viewer.floorPieces()')
    if not info['supports']: return skip('floor-placing', 'the map has no floor pieces to stand on', whole=True)
    kind_of = lambda suffix: next((k for a, k in info['kinds'].items() if a.endswith(suffix)), None)
    if is_bar:
        assert kind_of('.XComLevelActor_133') == 'floor', kind_of('.XComLevelActor_133')
        rugs = page.evaluate("""() => [...new Set(viewer.data.objects.filter(o => viewer.data.meshes[o.mesh].name.endsWith('RugRedPlane')).map(o => o.actor))]""")
        assert rugs and all(info['kinds'].get(a) == 'decoration' for a in rugs), (rugs, [info['kinds'].get(a) for a in rugs])
    # the piece list's Floors: every floor stamp's entry, each saying its size in tiles
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('p')
    page.wait_for_selector('#library:not([hidden])')
    floors = page.evaluate('viewer.pieces.entries().filter(e => e.floor).map(e => e.name)')
    assert floors, 'no floor entries'
    assert page.locator('#libKind option[value=floors]').inner_text() == f'Floors ({len(floors)})'
    library_filters(page)
    page.locator('#libKind').select_option('floors')
    rows = page.locator('#libList .libitem')
    assert rows.count() == len(floors), (rows.count(), floors)
    assert all('floor, ' in t for t in rows.all_inner_texts())
    if is_bar:
        assert 'SidewalkStrA8x4' in floors and not any('Rug' in n for n in floors), floors
        assert 'floor, 8 × 4 tiles' in page.locator('#libList .libitem', has_text='SidewalkStrA8x4').first.inner_text()
    # the floor piece to place, and a saved floor tile to drop it on with the cursor on that floor: Bar's sidewalk on
    # the top of another sidewalk (XComLevelActor_133); elsewhere the first floor entry on one of its own kind's
    # tiles on another level if there is one
    target = page.evaluate("""(isBar) => {
      const entries = viewer.pieces.entries().filter(e => e.floor), kinds = viewer.floorPieces().kinds;
      const entry = isBar ? entries.find(e => e.name === 'SidewalkStrA8x4') : entries[0];
      const src = entry.sources[entry.pivotIndex], tiles = viewer.data.tactical.floorTiles.filter(t => kinds[t.actor] === 'floor');
      const mine = tiles.filter(t => isBar ? t.actor.endsWith('.XComLevelActor_133') : true);
      const level = Math.round(src.location[2] / 64);
      mine.sort((a, b) => (Math.abs(Math.round(b.location[2] / 64) - level) - Math.abs(Math.round(a.location[2] / 64) - level)));
      return { name: entry.name, pivot: src.location, tiles: mine.slice(0, 400).map(t => t.location) }; }""", is_bar)
    page.locator('#libList .libitem', has_text=target['name']).first.click()
    placing = page.evaluate('({ name: viewer.placing()?.name, floor: viewer.placing()?.floor })')
    assert placing['floor'] is not None, placing
    assert 'a floor piece' in page.locator('#dragHint').inner_text()
    if is_bar: assert placing['floor'] == 16, placing
    support = placing['floor']
    spot = None
    for loc in target['tiles']:
        look_down(page, loc, 2200)
        at = page.evaluate('p => viewer.screenOf(p)', loc)
        hit = page.evaluate('([x, y]) => { const h = viewer.pick(x, y); return h ? h.point.y : null; }', at)
        if hit is not None and abs(hit - loc[2]) < 4: spot = (loc, at); break
    assert spot, 'no saved floor tile clear under the cursor'
    loc, at = spot
    page.mouse.move(*at); page.wait_for_function('viewer.placing()?.ghost.visible')
    page.mouse.click(*at)
    page.wait_for_function('viewer.editState().added.length === 1')
    added_z = lambda: page.evaluate('viewer.editState().added[0].location[2]')
    expect = target['pivot'][2] + round((loc[2] - target['pivot'][2]) / 64) * 64
    if is_bar: assert added_z() > 10, added_z()       # placed as any piece: on the sidewalk's top, 16 to 18 up
    # Align to Level (the piece panel's Align section): its height in its map moved by whole levels, the nearest
    page.wait_for_selector('#alignLevel:not([hidden])')
    page.locator('#alignLevel').click()
    z = added_z()
    assert abs((z - target['pivot'][2]) / 64 - round((z - target['pivot'][2]) / 64)) < 1e-6, (z, target['pivot'])
    assert abs(z - expect) <= 64, (z, expect, loc, support, target['pivot'])
    if is_bar: assert abs(z) < 0.01, z     # at the sidewalks' height, not stacked 16 to 18 units up
    page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
    assert page.evaluate('viewer.changes().total') == 0
    # a decoration (Bar's rug) and a piece that isn't a floor are no floor pieces
    if is_bar:
        page.locator('#libKind').select_option('all')
        page.locator('#libFilter').fill('rug')
        page.locator('#libList .libitem', has_text='RugRedPlane').first.click()
        assert page.evaluate('viewer.placing()?.floor') is None and 'a floor piece' not in page.locator('#dragHint').inner_text()
        page.locator('#libFilter').fill('')
    page.keyboard.press('Escape')
    page.keyboard.press('p')
    assert page.locator('#library').is_hidden()
    # a floor piece copied and pasted is one too
    if is_bar:
        side = page.evaluate("""() => [...viewer.roots.values()].find(r => r.userData.source.actor.endsWith('.XComLevelActor_133')).userData.source.id""")
        page.evaluate('id => viewer.select(id)', side)
        page.evaluate('document.activeElement && document.activeElement.blur()')
        page.keyboard.press('Control+c'); page.keyboard.press('Control+v')
        assert page.evaluate('viewer.placing()?.floor') == 16
        page.keyboard.press('Escape')
        # Moved up with the gizmo's up arrow (snap off), the sidewalk moves freely; Level puts it back on a level
        page.evaluate('id => { viewer.select(id); viewer.frame(viewer.roots.get(id)); }', side)
        page.evaluate('document.activeElement && document.activeElement.blur()')
        page.keyboard.press('g')
        page.wait_for_timeout(200)      # (a frame drawn where it was framed, before the screen points)
        z0 = page.evaluate('viewer.gizmo.pose().location[2]')
        p0 = page.evaluate('viewer.screenOf(viewer.gizmo.pose().location)')
        up = page.evaluate('p => viewer.screenOf([p[0], p[1], p[2] + 100])', page.evaluate('viewer.gizmo.pose().location'))
        n = ((up[0] - p0[0]) ** 2 + (up[1] - p0[1]) ** 2) ** 0.5
        d = [(up[0] - p0[0]) / n, (up[1] - p0[1]) / n]
        grab = None
        for r in range(20, 160, 6):
            pt = [p0[0] + d[0] * r, p0[1] + d[1] * r]
            page.mouse.move(*pt)    # (the gizmo takes its hovered axis in its pointermove listener)
            if page.evaluate('viewer.gizmo.controls.axis') == 'Y': grab = pt; break
        assert grab, "the gizmo's up arrow not found"
        page.mouse.down(); page.mouse.move(grab[0] + d[0] * 140, grab[1] + d[1] * 140, steps=8); page.mouse.up()
        rise = page.evaluate('viewer.gizmo.pose().location[2]') - z0
        assert rise > 1 and abs(rise / 64 - round(rise / 64)) > 1e-3, rise
        page.locator('#alignLevel').click()
        rise = page.evaluate('viewer.gizmo.pose().location[2]') - z0
        assert abs(rise / 64 - round(rise / 64)) < 1e-6, rise
        page.keyboard.press('Control+z'); page.keyboard.press('Control+z')
        assert page.evaluate('viewer.changes().total') == 0
        page.keyboard.press('v')
    assert page.evaluate('viewer.changes().total') == 0 and page.evaluate('viewer.roots.size') == count
    page.evaluate('id => viewer.select(id)', original)


# The floor tile tip shown and saying `arg` (the draw loop writes it once the pointer has moved)
TIP_SAYS = "t => !document.getElementById('floorTip').hidden && document.getElementById('floorTip').textContent.includes(t)"


def check_floor_tiles(page, is_bar):
    """View options, Floor tiles (private/plans/done/floor-brush-plan.md, 3.7): the saved floor tiles in one batched mesh, a
    deleted piece's hatched, a tile's piece named on hover and selected on a click; and a copy's building-floor
    listings following where it stands (3.8), on Bar's floor pieces."""
    total = page.evaluate('viewer.data.tactical?.floorTiles?.length ?? 0')
    if not total: return skip('floor-tiles', 'the export has no saved floor tiles', whole=True)
    original = page.evaluate('viewer.gizmo.active')
    check_option(page, 'floorTiles', True)
    page.keyboard.press('Escape')
    drawn = page.evaluate('viewer.floorTiles()')
    assert 0.5 * total < drawn <= total, (drawn, total)
    assert page.evaluate("viewer.world.children.some(g => g.userData.tiles && g.children.filter(c => c.isMesh).length === 1)")
    # a tile's piece: hovered, named; deleted, its tiles hatched and still drawn; a click on another tile selects its piece
    # a tile whose piece is the first thing under it from above (no prop standing on it)
    t = None
    for k in range(0, 400, 7):
        t = page.evaluate("""(k) => { const tiles = viewer.data.tactical.floorTiles.filter(f => [...viewer.roots.values()].some(r => r.userData.source.actor === f.actor && r.visible && !r.userData.source.added));
          const f = tiles[k % tiles.length], r = [...viewer.roots.values()].find(r => r.userData.source.actor === f.actor && !r.userData.source.added && r.visible);
          return { tile: f, id: r.userData.source.id }; }""", k)
        look_down(page, t['tile']['location'], 2400)
        if page.evaluate("""f => { const h = viewer.pick(...viewer.screenOf(f.location)); return h && viewer.roots.get(h.object.userData.objectId).userData.source.actor === f.actor; }""", t['tile']): break
    else: raise AssertionError('no clear floor tile')
    page.mouse.move(*page.evaluate('p => viewer.screenOf(p)', t['tile']['location']))
    page.wait_for_function(TIP_SAYS, arg=t['tile']['actor'].split('.')[-1])
    assert page.locator('#floorTip').is_visible() and t['tile']['actor'].split('.')[-1] in page.locator('#floorTip').inner_text()
    page.evaluate('id => viewer.select(id)', t['id'])
    page.keyboard.press('Delete')
    assert page.evaluate('viewer.floorTiles()') == drawn
    assert page.evaluate("viewer.world.children.some(g => g.userData.tiles && g.children.some(c => c.isLineSegments))")
    page.mouse.move(10, 10); page.mouse.move(*page.evaluate('p => viewer.screenOf(p)', t['tile']['location']))
    page.wait_for_function(TIP_SAYS, arg='deleted since')
    assert 'deleted since' in page.locator('#floorTip').inner_text()
    page.keyboard.press('Control+z')
    page.evaluate('viewer.select(null)')
    page.mouse.click(*page.evaluate('p => viewer.screenOf(p)', t['tile']['location']))
    assert page.evaluate('viewer.roots.get(viewer.gizmo.active)?.userData.source.actor') == t['tile']['actor']
    check_option(page, 'floorTiles', False)
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.floorTiles()') is None
    if is_bar and page.evaluate('viewer.data.exporterVersion >= 15'):
        # Bar's XComLevelActor_104 is in floor 0 of XComBuildingVolume_0's cutaway: its copy beside it, in the same floor
        # volume, is listed there; out on the road, nowhere; back where its original stands, there again
        src = page.evaluate("""() => { const r = [...viewer.roots.values()].find(r => r.userData.source.actor.endsWith('.XComLevelActor_104')); viewer.select(r.userData.source.id);
          return [r.userData.source.id, r.userData.source.location, r.userData.source.floors]; }""")
        page.locator('#editCopy').click()
        box = page.locator('#viewport > canvas').bounding_box()
        page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        page.keyboard.press('Control+v')
        page.wait_for_function('viewer.placing()?.ghost.visible')
        page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        page.wait_for_function('viewer.gizmo.selection().every(r => r.userData.source.added)')
        copy, steps = page.evaluate('viewer.gizmo.active'), 1
        for (x, y, z), expect in (((src[1][0] + 96, src[1][1], src[1][2]), src[2]), ((-2600, -1800, 0), [])):
            for k, (field, value) in enumerate((('posX', x), ('posY', y), ('posZ', z))):
                delta = value - page.evaluate(f'viewer.gizmo.pose().location[{k}]')
                if abs(delta) > 0.01: type_pose(page, field, delta); steps += 1
            assert page.evaluate('id => viewer.listingsNow(id)', copy) == expect, (x, y, page.evaluate('id => viewer.listingsNow(id)', copy), expect)
        for _ in range(steps): page.keyboard.press('Control+z')
        assert page.evaluate('viewer.changes().total') == 0, page.evaluate('viewer.changes()')
    if original: page.evaluate('id => viewer.select(id)', original)


def check_floors_cut(ctx):
    """The floor picker cuts the buildings: on Bar (export 4) the roof's fracturing piece drawn opaque and hidden on
    the ground floor, the pieces cut by height; elsewhere fewer pieces drawn on the ground floor and all again."""
    page = ctx.page
    if ctx.is_bar and page.evaluate("viewer.data.exporterVersion >= 4 && viewer.data.buildings.length > 0"):
        assert page.evaluate("""() => {
          const roof=[...viewer.roots.values()].find(r => r.userData.source.actor.endsWith('.XComFracLevelActor_3'));
          if (!roof) return false;
          const materials=[]; roof.traverse(o=>{if(o.isMesh) materials.push(o.material)});
          return roof.visible && materials.every(m=>m.alphaTest===0 && !m.transparent && (!m.map || m.map.flipY===false));
        }""")
        choose(page,'floor','1')
        assert page.evaluate("""() => ![...viewer.roots.values()].find(r=>r.userData.source.actor.endsWith('.XComFracLevelActor_3')).visible""")
        assert page.evaluate("[...viewer.roots.values()].some(r=>r.visible && Number.isFinite(r.userData.cutHeight))")
        page.wait_for_timeout(300)      # (a frame drawn cut for the picture)
        page.screenshot(path=str(ctx.shot('ground')))
        choose(page,'floor','all')
    elif page.evaluate('viewer.data.buildings.length > 0'):
        before=page.evaluate('[...viewer.roots.values()].filter(r=>r.visible).length')
        choose(page,'floor','1')
        after=page.evaluate('[...viewer.roots.values()].filter(r=>r.visible).length')
        assert 0 < after <= before,(before,after)
        if ctx.is_temple: assert after < before,(before,after)
        page.screenshot(path=str(ctx.shot('ground')))
        choose(page,'floor','all')
        assert page.evaluate('[...viewer.roots.values()].filter(r=>r.visible).length')==before
    else:
        return skip('floors-cut', 'the map has no buildings', whole=True)
