"""Pieces sized and mirrored in the page (the size tool plan), in the browser, on a test server: run through
browser_smoke.py --only <name> on a server of its own, never the main one.

- sized-pieces (stage Z1): one of the map's own plain props sized about its pivot (`sizeBy`, through the test hook
  sizePiece) keeps its pose, its drawn box grows by the size on its own axes, and the project records the size alone
  (an override with no pose); moved, it keeps its size and records both; mirrored (one axis negative), its matrix turns
  over (a negative determinant) and a click on its middle still picks it, by its near face; copied, the copy's record
  has the size and the copy stands sized; the state read back (applyState) puts every piece where it stood at its size;
  Reset pose keeps the size, and undo takes the size back.
- mirror (stage M): a turned prop already sized mirrored by the Place fold's Mirror X about its own pivot with the
  world's axes, and Mirror Y with its own axes (the X key): each mirrors one of its own axes and keeps it a rotation, the
  box reflected across the pivot's plane; twice each, it stands as it stood. A door is mirrored by its place and facing
  only (no size). Shift+click makes a mirrored copy, the original staying, the copy picked: one undo step; a copy made
  at twice its width and its size reset is copied mirrored at the size it has now. Undo takes a mirror back; the state
  read back holds every mirror.
- mirror-building (stage M): a building of the map picked whole outside the Buildings view (the pieces in its boxes,
  then one of its boxes, which picks all of them) shows the boxes' panel with its own Mirror row; Mirror X there
  reflects every box and the pieces across one plane through the tile line or tile middle nearest the pivot, the
  pieces' matrices turned over, one undo step; undo puts all back; Alt+Z and Shift+Alt+Z leave it as it is (a box
  has a floor and a ceiling), the hint saying why. A ladder mirrored alone turns to face the mirrored wall: its box is
  the reflection of its box.
- mirror-builder (stage M): in the prefab builder, a made wall drawn there is mirrored by Alt+X (one undo step) and
  copied mirrored by Shift+Alt+X, and the Size button is dimmed for it with the reason, as in a map.
- mirror-tiles (the size tool review): Mirror on what the game keeps per tile, picked in its view. Two diagonal cover
  marks side by side change tiles across the tile line between them, their corners mirrored, full and half kept.
  Shift makes mirrored copies and leaves what is picked: marks' copies on free tiles (refused whole onto a mark), a
  landing zone's on the zone facing the mirrored way (none where its facing stays), a spawn point's none. A deleted
  pod and a mission's object (on the police station) are left as they are, the hint saying why, and a piece picked
  another way lets a picked spawn point go.
"""

# One of the map's own pieces that sizes plainly: a single-component level piece or static mesh, drawn, not linked to
# others, not named by the map's Kismet.
PLAIN_PROP = """() => {
  const all = [...viewer.roots.values()], count = new Map();
  for (const r of all) { const k = r.userData.source.actor; count.set(k, (count.get(k) ?? 0) + 1); }
  const ok = r => { const s = r.userData.source, b = viewer.pieceBox(s.id);
    return !s.added && r.visible && !s.hidden && !s.environment && count.get(s.actor) === 1 && !s.prefab && !s.partner
      && ['XComLevelActor', 'StaticMeshActor'].includes(s.actorClass) && !(s.referencedBy ?? []).length && b
      && Math.min(b[1] - b[0], b[3] - b[2], b[5] - b[4]) > 20 && Math.max(b[1] - b[0], b[3] - b[2], b[5] - b[4]) < 200
      && (s.rotation[1] % 16384) !== 0; };
  return (all.find(ok) ?? all.find(r => { const s = r.userData.source; return ok({ ...r, userData: { source: { ...s, rotation: [0, 1, 0] } } }); }))?.userData.source.id;
}"""

STATE_OF = """id => { const r = viewer.roots.get(id), s = r.userData.source, pose = viewer.gizmo.pose();
  return { matrix: [...r.matrix.elements], det: r.matrix.determinant(), sizeBy: viewer.sizeOf(id), box: viewer.pieceBox(id), pose,
           override: viewer.editState().overrides.find(o => o.target.actor === s.actor) ?? null }; }"""


def close(a, b, tol=1e-3):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def extent(box):
    return [box[1] - box[0], box[3] - box[2], box[5] - box[4]]


def check_sized(browser, url, open_viewer):
    errors = []
    page = open_viewer(browser, url, errors)
    pid = page.evaluate(PLAIN_PROP)
    assert pid, 'no plain prop to size on this map'
    page.evaluate('id => viewer.select(id)', pid)
    before = page.evaluate(STATE_OF, pid)
    assert before['sizeBy'] is None and before['override'] is None, before
    # sized about its pivot: its pose kept, its box grown, its size alone recorded
    assert page.evaluate('id => viewer.sizePiece(id, [1.5, 2, 0.5])', pid)
    sized = page.evaluate(STATE_OF, pid)
    assert sized['sizeBy'] == [1.5, 2, 0.5], sized['sizeBy']
    assert close(sized['pose']['location'], before['pose']['location']) and close(sized['pose']['rotation'], before['pose']['rotation']), (before['pose'], sized['pose'])
    assert extent(sized['box'])[2] < extent(before['box'])[2] * 0.6, ('its height halved', before['box'], sized['box'])
    assert sized['override'] == dict(target=sized['override']['target'], sizeBy=[1.5, 2, 0.5]), sized['override']
    # moved: the size kept, both recorded
    page.evaluate("() => viewer.gizmo.moveBy(new viewer.camera.matrix.constructor().makeTranslation(96, 0, 0))")
    moved = page.evaluate(STATE_OF, pid)
    assert moved['sizeBy'] == [1.5, 2, 0.5] and close(moved['pose']['rotation'], before['pose']['rotation']), moved
    assert abs(moved['pose']['location'][0] - before['pose']['location'][0] - 96) < 1e-3, moved['pose']
    assert moved['override']['sizeBy'] == [1.5, 2, 0.5] and moved['override']['rotation'] == page.evaluate(
        'id => viewer.roots.get(id).userData.source.rotation', pid), moved['override']
    assert close(extent(moved['box']), extent(sized['box'])), 'a move keeps its box'
    # mirrored: its matrix turns over, its pose and box kept, and a click on its middle picks it (its near face)
    assert page.evaluate('id => viewer.sizePiece(id, [-1.5, 2, 0.5])', pid)
    mirrored = page.evaluate(STATE_OF, pid)
    assert mirrored['det'] < 0 < moved['det'], (moved['det'], mirrored['det'])
    assert close(mirrored['pose']['rotation'], before['pose']['rotation']) and close(mirrored['pose']['location'], moved['pose']['location'])
    assert close(extent(mirrored['box']), extent(moved['box']), 0.5), (moved['box'], mirrored['box'])
    b = mirrored['box']
    middle = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2]
    page.evaluate('id => viewer.frame(viewer.roots.get(id))', pid)
    page.wait_for_timeout(300)
    x, y = page.evaluate('p => viewer.clientAt(p)', middle)
    hits = [h for h in page.evaluate('([x, y]) => viewer.hitsAt(x, y)', [x, y]) if h['id'] == pid]
    centre = page.evaluate('p => viewer.camera.position.distanceTo(new viewer.camera.position.constructor(p[0], p[2], p[1]))', middle)
    assert hits and hits[0]['distance'] < centre, ('its near face first', hits, centre)
    # the copy: its record has the size, and it stands sized where it was dropped
    page.evaluate('id => viewer.select(id)', pid)
    page.evaluate("async () => { await viewer.pasteSnapshot(viewer.snapshot(), new viewer.camera.matrix.constructor().makeTranslation(0, 0, 192)); }")
    copy = page.evaluate("""id => { const s = viewer.roots.get(id).userData.source;
      const r = [...viewer.roots.values()].find(r => r.userData.source.added && r.userData.source.added.from.actor === s.actor);
      const rec = viewer.editState().added.find(a => a.actor === r.userData.source.actor);
      return { id: r.userData.source.id, sizeBy: viewer.sizeOf(r.userData.source.id), det: r.matrix.determinant(), box: viewer.pieceBox(r.userData.source.id), record: rec }; }""", pid)
    assert copy['sizeBy'] == [-1.5, 2, 0.5] and copy['record']['sizeBy'] == [-1.5, 2, 0.5] and copy['det'] < 0, copy
    assert copy['record']['rotation'] == page.evaluate('id => viewer.roots.get(id).userData.source.rotation', pid), copy['record']
    assert close(extent(copy['box']), extent(mirrored['box']), 0.5), (copy['box'], mirrored['box'])
    # the state read back: each piece where it stood at its size
    state = page.evaluate('() => viewer.editState()')
    page.evaluate('async s => { await viewer.applyState(s); }', state)
    again = page.evaluate(STATE_OF, pid)
    assert again['sizeBy'] == [-1.5, 2, 0.5] and close(again['matrix'], mirrored['matrix'], 1e-2), (again['matrix'], mirrored['matrix'])
    back = page.evaluate("""a => { const r = [...viewer.roots.values()].find(r => r.userData.source.added && r.userData.source.actor === a);
      return { sizeBy: viewer.sizeOf(r.userData.source.id), box: viewer.pieceBox(r.userData.source.id) }; }""", copy['record']['actor'])
    assert back['sizeBy'] == [-1.5, 2, 0.5] and close(back['box'], copy['box'], 0.5), (back, copy['box'])
    assert page.evaluate('() => viewer.editState()') == state, 'the state read back writes the same'
    # Reset pose keeps the size; undo (after the history restarts) takes nothing; a new size undone goes back
    page.evaluate('id => viewer.select(id)', pid)
    page.evaluate('() => viewer.gizmo.resetSelection()')
    reset = page.evaluate(STATE_OF, pid)
    assert reset['sizeBy'] == [-1.5, 2, 0.5] and close(reset['pose']['location'], before['pose']['location']), reset['pose']
    assert reset['override'] == dict(target=reset['override']['target'], sizeBy=[-1.5, 2, 0.5]), reset['override']
    assert page.evaluate('id => viewer.sizePiece(id, [1, 1, 1])', pid)
    assert page.evaluate(STATE_OF, pid)['override'] is None, 'back to 1 where the map has it: no override'
    page.evaluate('() => viewer.gizmo.undo()')
    assert page.evaluate('id => viewer.sizeOf(id)', pid) == [-1.5, 2, 0.5]
    # a ladder sized taller: its end marks count its height times the Z multiplier, its reach along its facing as it
    # was (the Build sizes a ladder on its mesh component: F-322), as the compiler's ladder check does
    ladder = page.evaluate("() => [...viewer.roots.values()].find(r => r.visible && !r.userData.source.added && r.userData.source.actorClass === 'XComLadder')?.userData.source.id ?? null")
    ladder_ends = None
    if ladder:
        page.evaluate('id => viewer.select(id)', ladder)
        plain = page.evaluate('id => viewer.ladderEnds(id)', ladder)
        assert page.evaluate('id => viewer.sizePiece(id, [1, 1, 1.15])', ladder)
        tall = page.evaluate('id => viewer.ladderEnds(id)', ladder)
        rise = tall['top'][2] - plain['top'][2]
        assert abs(rise - 0.15 * (plain['top'][2] - plain['foot'][2])) < 2, (plain['top'], tall['top'])
        assert close(tall['top'][:2], plain['top'][:2], 1e-3) and close(tall['foot'], plain['foot'], 1e-3), (plain, tall)
        ladder_ends = dict(plain=plain['topTile'], tall=tall['topTile'], climbs=tall['climbs'])
    page.close()
    assert not errors, errors
    return dict(piece=pid, near=round(hits[0]['distance'], 1), centre=round(centre, 1), ladder=ladder_ends)


MATRIX = "id => [...viewer.roots.get(id).matrix.elements]"
BOX_OF = "id => viewer.pieceBox(id)"


def mirrored_x(box, at):
    return [2 * at - box[1], 2 * at - box[0]] + box[2:]


def check_mirror(browser, url, open_viewer):
    errors = []
    page = open_viewer(browser, url, errors)
    pid = page.evaluate(PLAIN_PROP)
    assert pid, 'no plain prop to mirror on this map'
    page.evaluate('id => viewer.select(id)', pid)
    assert page.evaluate('id => viewer.sizePiece(id, [1.25, 1, 1])', pid)
    start, box = page.evaluate(MATRIX, pid), page.evaluate(BOX_OF, pid)
    at = page.evaluate("() => viewer.gizmo.pose().location[0]")
    # Mirror X with the world's axes, about its own pivot: the box reflected across x = the pivot's x
    assert page.evaluate("() => viewer.gizmo.space") == 'world'
    page.click('#mirrorX')
    once = page.evaluate(STATE_OF, pid)
    assert once['det'] < 0 and once['sizeBy'] and sum(1 for v in once['sizeBy'] if v < 0) == 1, once['sizeBy']
    assert close(once['box'], mirrored_x(box, at), 0.5), (box, once['box'], at)
    assert once['override']['sizeBy'] == once['sizeBy'], once['override']
    page.click('#mirrorX')
    assert close(page.evaluate(MATRIX, pid), start, 1e-3) and page.evaluate('id => viewer.sizeOf(id)', pid) == [1.25, 1, 1], 'twice: as it stood'
    # Mirror Y with its own axes (the X key toggles them): its own Y flipped, its rotation unchanged
    page.evaluate("() => viewer.gizmo.toggleSpace()")
    rotation = page.evaluate("() => viewer.gizmo.pose().rotation")
    page.click('#mirrorY')
    own = page.evaluate(STATE_OF, pid)
    assert own['sizeBy'] == [1.25, -1, 1] and close(own['pose']['rotation'], rotation, 1e-3), own
    page.click('#mirrorY')
    assert close(page.evaluate(MATRIX, pid), start, 1e-3), 'twice on its own axis: as it stood'
    page.evaluate("() => viewer.gizmo.toggleSpace()")
    # undo takes the last mirror back; redo does it again
    page.evaluate("() => viewer.gizmo.undo()")
    assert page.evaluate('id => viewer.sizeOf(id)', pid) == [1.25, -1, 1]
    page.evaluate("() => viewer.gizmo.redo()")
    assert page.evaluate('id => viewer.sizeOf(id)', pid) == [1.25, 1, 1]
    # a mirrored copy: the original stays, the copy is picked, mirrored, one undo step
    depth = page.evaluate("() => viewer.gizmo.undoDepth()")
    page.click('#mirrorX', modifiers=['Shift'])
    page.wait_for_function("id => viewer.gizmo.picks().ids.length && viewer.gizmo.picks().ids[0] !== id", arg=pid)
    copy = page.evaluate("""() => { const id = viewer.gizmo.picks().ids[0], r = viewer.roots.get(id);
      return { id, added: Boolean(r.userData.source.added), sizeBy: viewer.sizeOf(id), det: r.matrix.determinant(), box: viewer.pieceBox(id) }; }""")
    assert copy['added'] and copy['det'] < 0 and copy['sizeBy'] and sum(1 for v in copy['sizeBy'] if v < 0) == 1, copy
    assert close(copy['box'], mirrored_x(box, at), 0.5), (copy['box'], box)
    assert close(page.evaluate(MATRIX, pid), start, 1e-3), 'the original stays'
    assert page.evaluate("() => viewer.gizmo.undoDepth()") == depth + 1, 'one undo step'
    # the state read back holds the copy's mirror
    state = page.evaluate('() => viewer.editState()')
    page.evaluate('async s => { await viewer.applyState(s); }', state)
    assert page.evaluate('() => viewer.editState()') == state
    # a copy made at twice its width, its size reset: its mirrored copy is the mirror of what it is now, 1 on each
    # axis (review finding 2: it took back the size its source was made at, [-2, 1, 1], drawn at 1 and saved at 2)
    page.evaluate('id => viewer.select(id)', pid)
    page.evaluate("""async () => { const clip = viewer.snapshot(); clip.entries.forEach(e => { e.state = { ...e.state, sizeBy: [2, 1, 1] }; });
      await viewer.pasteSnapshot(clip, new viewer.camera.matrix.constructor().makeTranslation(0, 0, 300)); }""")
    wide = page.evaluate('() => viewer.gizmo.picks().ids[0]')
    assert page.evaluate('id => viewer.sizeOf(id)', wide) == [2, 1, 1] and page.evaluate('() => viewer.resetSize()')
    assert page.evaluate('id => viewer.sizeOf(id)', wide) is None
    reset_box, reset_at = page.evaluate(BOX_OF, wide), page.evaluate("() => viewer.gizmo.pose().location[0]")
    page.click('#mirrorX', modifiers=['Shift'])
    page.wait_for_function("id => viewer.gizmo.picks().ids.length && viewer.gizmo.picks().ids[0] !== id", arg=wide)
    again = page.evaluate("""() => { const id = viewer.gizmo.picks().ids[0], a = viewer.roots.get(id).userData.source.actor;
      return { sizeBy: viewer.sizeOf(id), box: viewer.pieceBox(id), record: viewer.editState().added.find(x => x.actor === a)?.sizeBy ?? null }; }""")
    assert again['sizeBy'] and sorted(abs(v) for v in again['sizeBy']) == [1, 1, 1] and again['record'] == again['sizeBy'], again
    assert close(again['box'], mirrored_x(reset_box, reset_at), 0.5), (reset_box, again['box'], reset_at)
    # a door: its place and facing only, no size
    door = page.evaluate("""() => [...viewer.roots.values()].find(r => !r.userData.source.added && r.visible
      && r.userData.source.actorClass === 'XComInteractiveLevelActor')?.userData.source.id ?? null""")
    result = dict(piece=pid, copy=copy['sizeBy'])
    # a light picked with the prop, mirrored by Alt+X: its place reflected across the prop's pivot plane and its forward
    # axis the mirrored direction, its matrix still a rotation (a light has no left and right)
    page.evaluate('viewer.setNormalLights(true)')
    lamp = page.evaluate("""() => [...viewer.lightRoots.values()].find(r => r.visible && r.userData.source.layer === 'base'
      && !r.userData.source.referencedBy?.length && r.userData.source.kind === 'spot')?.userData.source.id ?? null""")
    if lamp:
        page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [pid, lamp])
        if len(page.evaluate('() => viewer.gizmo.picks().ids')) == 2:
            light = "id => { const m = viewer.lightRoots.get(id).matrix, e = m.elements; return { at: [e[12], e[14], e[13]], forward: [e[0], e[2], e[1]], det: m.determinant() }; }"
            was, pivot = page.evaluate(light, lamp), page.evaluate("() => viewer.gizmo.pose().location")
            page.evaluate('document.activeElement?.blur?.()')
            page.keyboard.press('Alt+X')
            now = page.evaluate(light, lamp)
            assert abs(now['at'][0] - (2 * pivot[0] - was['at'][0])) < 1e-2 and close(now['at'][1:], was['at'][1:], 1e-2), (was, now, pivot)
            assert close(now['forward'], [-was['forward'][0]] + was['forward'][1:], 1e-4) and now['det'] > 0, (was, now)
            page.keyboard.press('Control+z')
            assert close(page.evaluate(light, lamp)['at'], was['at'], 1e-3)
            result['light'] = lamp
    page.evaluate('viewer.setNormalLights(false)')
    # a drop-in point picked in the Spawns view: on its own tile it stays, facing the mirrored way (one undo step)
    page.evaluate('viewer.select(null); viewer.setSpawnsShown(true)')
    drop = page.evaluate("""() => { const s = viewer.spawns().find(s => s.kind === 'dropIn' && s.layer === 'base');
      const o = s && (viewer.data.spawns ?? []).find(o => o.actor === s.actor); return s && o ? { key: s.key, actor: s.actor, yaw: Math.round(o.rotation?.[1] ?? 0) } : null; }""")
    if drop:
        page.evaluate('k => viewer.pickSpawn(k)', drop['key'])
        page.evaluate('document.activeElement?.blur?.()')
        page.keyboard.press('Alt+X')
        moved = page.evaluate("a => viewer.missionMoves().find(m => m.actor === a) ?? null", drop['actor'])
        want = (32768 - drop['yaw']) % 65536
        if want != drop['yaw'] % 65536:
            assert moved and moved['rotation'][1] % 65536 == want, (drop, moved)
        page.keyboard.press('Control+z')
        result['dropIn'] = drop['actor']
    page.evaluate('viewer.pickSpawn(null); viewer.setSpawnsShown(false)')
    if door:
        page.evaluate('id => viewer.select(id)', door)
        page.click('#mirrorX')
        d = page.evaluate("""id => { const s = viewer.roots.get(id).userData.source; return { sizes: [...viewer.roots.values()]
          .filter(r => r.userData.source.actor === s.actor).map(r => r.userData.sizeBy ?? null), det: viewer.roots.get(id).matrix.determinant() }; }""", door)
        assert all(s is None for s in d['sizes']) and d['det'] > 0, d
        result['door'] = door
    page.close()
    assert not errors, errors
    return result


PANEL = "() => ['sizeX', 'sizeY', 'sizeZ'].map(id => Number(document.getElementById(id).value))"


def handles(page):
    return {h['key']: h for h in page.evaluate('() => viewer.sizeHandles()')}


def drag_out(page, hs, key, pixels):
    """Drag the handle `key` out from the piece by `pixels` along the line from its opposite handle to it."""
    h = hs[key]
    other = hs[key[0] + ('1' if key.endswith('-1') else '-1')]
    (x, y), (ox, oy) = h['screen'], other['screen']
    d = ((x - ox) ** 2 + (y - oy) ** 2) ** 0.5
    ux, uy = (x - ox) / d, (y - oy) / d
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + ux * pixels / 2, y + uy * pixels / 2, steps=4)
    page.mouse.move(x + ux * pixels, y + uy * pixels, steps=4)
    page.mouse.up()


def check_size_tool(browser, url, open_viewer):
    errors = []
    page = open_viewer(browser, url, errors)
    pid = page.evaluate(PLAIN_PROP)
    assert pid, 'no plain prop to size on this map'
    page.evaluate('id => { viewer.select(id); viewer.frame(viewer.roots.get(id)); }', pid)
    page.wait_for_timeout(300)
    page.evaluate('document.activeElement?.blur?.()')
    page.keyboard.press('h')
    assert page.evaluate("() => viewer.gizmo.mode") == 'size' and 'on' in page.locator('#editSize').get_attribute('class')
    assert not page.evaluate("() => viewer.gizmo.controls.enabled"), 'the arrows step aside'
    hs = handles(page)
    assert len(hs) == 6, hs
    keys = sorted(hs)
    # with Snap off: a face dragged out sizes it smoothly, the opposite face's handle staying where it was
    page.evaluate("viewer.setSnapMode('off')")
    hs = handles(page)
    before, depth = page.evaluate(PANEL), page.evaluate("() => viewer.gizmo.undoDepth()")
    plus = next(k for k in keys if k.startswith('0') and not k.endswith('-1'))
    minus = next(k for k in keys if k.startswith('0') and k.endswith('-1'))
    stay = hs[minus]['screen']
    drag_out(page, hs, plus, 40)
    after = page.evaluate(PANEL)
    assert after[0] > before[0] + 1 and abs(after[1] - before[1]) < 0.05 and abs(after[2] - before[2]) < 0.05, (before, after)
    moved = handles(page)[minus]['screen']
    assert abs(moved[0] - stay[0]) < 1.5 and abs(moved[1] - stay[1]) < 1.5, ('the opposite face stays', stay, moved)
    assert page.evaluate("() => viewer.gizmo.undoDepth()") == depth + 1, 'one undo step a drag'
    size = page.evaluate('id => viewer.sizeOf(id)', pid)
    assert size and abs(size[0] - after[0] / before[0]) < 1e-3 and size[1] == 1 and size[2] == 1, size
    # tile snap: about a tile's drag of the other side grows it by exactly a tile
    page.evaluate("viewer.setSnapMode('tile')")
    hs = handles(page)
    side = next(k for k in keys if k.startswith('2') and not k.endswith('-1'))     # (the viewer's z: the piece's own Y)
    other = next(k for k in keys if k.startswith('2') and k.endswith('-1'))
    (x, y), (ox, oy) = hs[side]['screen'], hs[other]['screen']
    per = ((x - ox) ** 2 + (y - oy) ** 2) ** 0.5 / max(before[1], 1)        # (pixels per unit, roughly)
    was = page.evaluate(PANEL)
    drag_out(page, hs, side, per * 96 * 1.1)
    now = page.evaluate(PANEL)
    assert abs(now[1] - was[1] - 96) < 0.05 or abs(now[1] - was[1] - 192) < 0.05, ('by whole tiles', was, now)
    # a typed size, with snap off: taken as typed
    page.evaluate("viewer.setSnapMode('off')")
    page.fill('#sizeZ', '33.3')
    page.press('#sizeZ', 'Enter')
    assert abs(page.evaluate(PANEL)[2] - 33.3) < 0.05, page.evaluate(PANEL)
    # saved and read back
    state = page.evaluate('() => viewer.editState()')
    override = next(o for o in state['overrides'] if o['target']['actor'] == page.evaluate('id => viewer.roots.get(id).userData.source.actor', pid))
    assert override['sizeBy'] == page.evaluate('id => viewer.sizeOf(id)', pid), override
    page.evaluate('async s => { await viewer.applyState(s); }', state)
    page.evaluate('id => viewer.select(id)', pid)
    assert page.evaluate('() => viewer.editState()') == state
    # Reset size: the map's own size where it stands
    page.click('#sizeReset')
    assert page.evaluate('id => viewer.sizeOf(id)', pid) is None and close(page.evaluate(PANEL), before, 0.05), page.evaluate(PANEL)
    # a mirror alone is no size to reset (the button off); a mirror sized resets to the mirror alone
    assert page.evaluate('id => viewer.sizePiece(id, [-1, 1, 1])', pid)
    assert page.locator('#sizeReset').is_disabled(), 'a mirror alone: nothing to reset'
    page.check('#sizeLink')
    for value in ['2', '1.375']:
        page.fill('#sizeKX', value)
        page.press('#sizeKX', 'Enter')
        assert close(page.evaluate('id => viewer.sizeOf(id)', pid), [-float(value), float(value), float(value)], 1e-5)
    page.fill('#sizeKX', '7')
    page.press('#sizeKX', 'Escape')
    assert page.locator('#sizeKX').input_value() == '1.375'
    page.uncheck('#sizeLink')
    page.click('#sizeReset')
    page.evaluate("viewer.setSnapMode('tile')")
    page.fill('#sizeKZ', str(1 + 72 / before[2]))
    page.press('#sizeKZ', 'Enter')
    assert abs(page.evaluate(PANEL)[2] - before[2] - 64) < 0.05
    page.evaluate("viewer.setSnapMode('off')")
    assert page.evaluate('id => viewer.sizePiece(id, [-2, 1, 1])', pid)
    assert page.locator('#sizeReset').is_enabled()
    page.click('#sizeReset')
    assert page.evaluate('id => viewer.sizeOf(id)', pid) == [-1, 1, 1], page.evaluate('id => viewer.sizeOf(id)', pid)
    assert page.evaluate('id => viewer.sizePiece(id, [1, 1, 1])', pid) and page.evaluate('id => viewer.sizeOf(id)', pid) is None
    # two pieces turned differently: a drag along one axis would need shear, and changes nothing; with Link axes they
    # size in proportion
    second = page.evaluate("""id => { const s = viewer.roots.get(id).userData.source, all = [...viewer.roots.values()];
      const r = all.find(r => !r.userData.source.added && r.visible && !r.userData.source.hidden && r.userData.source.id !== id
        && ['XComLevelActor', 'StaticMeshActor'].includes(r.userData.source.actorClass) && !r.userData.source.prefab && !r.userData.source.partner
        && ((r.userData.source.rotation[1] - s.rotation[1]) % 16384) !== 0 && all.filter(x => x.userData.source.actor === r.userData.source.actor).length === 1);
      return r?.userData.source.id ?? null; }""", pid)
    result = dict(piece=pid, width=[round(before[0], 2), round(after[0], 2)])
    if second:
        page.evaluate('([a, b]) => { viewer.select(a); viewer.select(b, true); }', [pid, second])
        page.evaluate("viewer.gizmo.toggleSpace(); if (viewer.gizmo.space !== 'world') viewer.gizmo.toggleSpace();")
        # (typed in the panel, which takes the drag's rule: the pieces may stand off the screen)
        depth, width = page.evaluate("() => viewer.gizmo.undoDepth()"), page.evaluate(PANEL)[0]
        assert not page.evaluate('w => viewer.typedSize(0, w + 50)', width), 'a size that would need shear changes nothing'
        assert page.evaluate("() => viewer.gizmo.undoDepth()") == depth
        page.check('#sizeLink')
        assert page.evaluate('w => viewer.typedSize(0, w + 50)', width)
        sizes = [page.evaluate('id => viewer.sizeOf(id)', i) for i in (pid, second)]
        assert all(s and abs(s[0] - s[1]) < 1e-6 and abs(s[1] - s[2]) < 1e-6 and s[0] > 1 for s in sizes), sizes
        page.uncheck('#sizeLink')
        result['linked'] = sizes[0][0]
    # a light picked: the Size button dimmed, saying why
    page.evaluate('viewer.setNormalLights(true)')
    lamp = page.evaluate("() => [...viewer.lightRoots.values()].find(r => r.visible && r.userData.source.layer === 'base')?.userData.source.id ?? null")
    if lamp:
        page.evaluate('id => viewer.select(id)', lamp)
        page.wait_for_timeout(100)
        assert 'dim' in page.locator('#editSize').get_attribute('class') and 'light' in page.locator('#editSize').get_attribute('title')
    page.evaluate('viewer.setNormalLights(false)')
    page.keyboard.press('g')
    page.close()
    assert not errors, errors
    return result


# a made wall with a gap off its middle, and a floor with a hole off its middle (made from one of the map's fracturing
# pieces, as the editing checks make them)
MADE_WALL = dict(kind='fracWall', version=4, wall=dict(x0=0, x1=288, openings=[dict(x0=48, x1=144, z0=-16, z1=208)], seed=3))
MADE_FLOOR = dict(kind='fracSlab', version=3, slab=dict(x0=0, x1=192, y0=0, y1=288, holes=[dict(x0=96, x1=192, y0=0, y1=96)], seed=1))
PASTE_MADE = """async made => {
  const T = await import('/vendor/three/three.module.js');
  const frac = [...viewer.roots.values()].find(r => !r.userData.source.added && !r.userData.deleted && r.visible
    && ['XComFracLevelActor', 'XComDecoFracLevelActor'].includes(r.userData.source.actorClass)
    && viewer.data.meshes[r.userData.source.mesh]?.sections?.some(s => s.fragments?.length));
  if (!frac) return null;
  const entries = made.map(generated => ({ source: frac.userData.source, matrix: frac.matrix.clone(),
    state: { tinted: false, flags: null, generated, blasts: null, breaksFurther: false } }));
  await viewer.pasteSnapshot({ entries, pivotIndex: 0, name: 'made pieces' }, new T.Matrix4().makeTranslation(0, 0, 400));
  return viewer.gizmo.picks().ids;
}"""
# where a made piece's gap (a wall) or hole (a floor) has its middle in the map (game units), from its numbers now
CUT_AT = """id => { const r = viewer.roots.get(id), g = r.userData.source.added.generated;
  const c = g.kind === 'fracWall' ? (o => [(o.x0 + o.x1) / 2, 0, (o.z0 + o.z1) / 2])(g.wall.openings[0])
          : (h => [(h.x0 + h.x1) / 2, (h.y0 + h.y1) / 2, 0])(g.slab.holes[0]);
  r.updateMatrixWorld(true);
  const v = new viewer.camera.position.constructor(c[0], c[2], c[1]).applyMatrix4(r.matrixWorld);
  return [v.x, v.z, v.y]; }"""


def check_mirror_made(browser, url, open_viewer):
    errors = []
    page = open_viewer(browser, url, errors)
    ids = page.evaluate(PASTE_MADE, [MADE_WALL, MADE_FLOOR])
    assert ids, 'this map has no fracturing piece to make pieces from'
    wall = next(i for i in ids if page.evaluate("id => viewer.roots.get(id).userData.source.added.generated.kind", i) == 'fracWall')
    floor = next(i for i in ids if i != wall)
    result = {}
    for name, pid in (('wall', wall), ('floor', floor)):
        for axis, button in ((0, '#mirrorX'), (1, '#mirrorY')):
            page.wait_for_function("id => viewer.roots.get(id)?.userData.source.added?.generated", arg=pid)
            page.evaluate('id => viewer.select(id)', pid)
            pivot, cut = page.evaluate("() => viewer.gizmo.pose().location"), page.evaluate(CUT_AT, pid)
            depth = page.evaluate("() => viewer.gizmo.undoDepth()")
            page.click(button)
            now = page.evaluate(CUT_AT, pid)
            want = list(cut)
            want[axis] = 2 * pivot[axis] - cut[axis]
            assert close(now, want, 0.5), (name, axis, cut, now, want, page.locator('#dragHint').text_content())
            assert page.evaluate("() => viewer.gizmo.undoDepth()") == depth + 1
            result[f'{name}{"XY"[axis]}'] = [round(v, 1) for v in now]
    # Mirror Z: the wall has a top and a bottom, so it is left as it is, and the hint says why
    page.evaluate('id => viewer.select(id)', wall)
    before, depth = page.evaluate(CUT_AT, wall), page.evaluate("() => viewer.gizmo.undoDepth()")
    page.click('#mirrorZ')
    assert page.evaluate("() => viewer.gizmo.undoDepth()") == depth and close(page.evaluate(CUT_AT, wall), before, 1e-3)
    assert 'not mirrored' in page.locator('#dragHint').text_content(), page.locator('#dragHint').text_content()
    page.close()
    assert not errors, errors
    return result


# a building of the map picked whole as a user picks it outside the Buildings view: the pieces standing in its boxes,
# then one of its boxes (which picks all of them); the building with the fewest pieces that has a fracturing piece, else
# the one with the fewest pieces
BUILDING_PICK = """() => {
  const by = viewer.buildingsNow().map(b => {
    const boxes = b.floors.flat(), u = [Math.min(...boxes.map(x => x[0])), Math.max(...boxes.map(x => x[3])),
                                         Math.min(...boxes.map(x => x[1])), Math.max(...boxes.map(x => x[4]))];
    const pieces = [...viewer.roots.values()].filter(r => { const s = r.userData.source;
      if (s.added || !r.visible || s.hidden || s.isVolume || s.isLight || s.isEffect) return false;
      const x = viewer.pieceBox(s.id); if (!x) return false; const cx = (x[0] + x[1]) / 2, cy = (x[2] + x[3]) / 2;
      return cx >= u[0] && cx <= u[1] && cy >= u[2] && cy <= u[3]; }).map(r => r.userData.source.id);
    const volumes = [...viewer.volumeRoots.values()].filter(r => String(r.userData.volume.building).endsWith(b.name) && !r.userData.deleted)
      .map(r => r.userData.source.id);
    const frac = pieces.filter(id => ['XComFracLevelActor', 'XComDecoFracLevelActor'].includes(viewer.roots.get(id).userData.source.actorClass));
    const plain = pieces.filter(id => !['XComInteractiveLevelActor', 'XComLadder', 'KAsset'].includes(viewer.roots.get(id).userData.source.actorClass));
    return { name: b.name, pieces, volumes, frac, plain };
  }).filter(b => b.plain.length && b.volumes.length).sort((a, b) => (b.frac.length > 0) - (a.frac.length > 0) || a.pieces.length - b.pieces.length);
  return by[0] ?? null;
}"""
BOXES_OF = "name => viewer.buildingsNow().find(b => b.name === name).floors.flat().map(x => x.map(v => Math.round(v * 100) / 100))"


def check_mirror_building(browser, url, open_viewer):
    errors = []
    page = open_viewer(browser, url, errors)
    pick = page.evaluate(BUILDING_PICK)
    assert pick, 'no building of the map with a piece in it'
    page.evaluate("ids => { viewer.select(ids[0]); for (const id of ids.slice(1)) viewer.select(id, true); }", pick['pieces'])
    page.evaluate('id => viewer.select(id, true)', pick['volumes'][0])
    assert page.evaluate("() => viewer.gizmo.selection().length") == len(pick['pieces']) + len(pick['volumes']), 'the building whole'
    # the boxes' panel shows, with its own Mirror row (the piece panel's Place fold is not shown for boxes)
    assert page.locator('#volumeMirrorX').is_visible() and page.locator('#volumeMirrorY').is_visible()
    page.evaluate("() => { viewer.gizmo.setPivot('centre', true); if (viewer.gizmo.space !== 'world') viewer.gizmo.toggleSpace(); }")
    pivot = page.evaluate("() => viewer.gizmo.pivotFrame().position.x")
    boxes, piece = page.evaluate(BOXES_OF, pick['name']), pick['plain'][0]     # (doors, ladders, physics assets: place only)
    before = page.evaluate(BOX_OF, piece)
    depth = page.evaluate("() => viewer.gizmo.undoDepth()")
    page.click('#volumeMirrorX')
    after = page.evaluate(BOXES_OF, pick['name'])
    # every box reflected across one plane square to x, through the tile line or tile middle nearest the pivot, and
    # the piece across the same plane, its matrix turned over
    at = (min(b[0] for b in after) + max(b[3] for b in boxes)) / 2     # (the boxes' whole reflected: their order may change)
    assert abs(at - pivot) <= 24.01, (at, pivot)
    mirrored = sorted(tuple(round(v, 1) for v in (2 * at - b[3], b[1], b[2], 2 * at - b[0], b[4], b[5])) for b in boxes)
    assert close([v for b in sorted(tuple(round(v, 1) for v in b) for b in after) for v in b], [v for b in mirrored for v in b], 0.2), (boxes, after, at)
    assert close(page.evaluate(BOX_OF, piece), mirrored_x(before, at), 0.5), (before, page.evaluate(BOX_OF, piece), at)
    assert page.evaluate("id => viewer.roots.get(id).matrix.determinant()", piece) < 0
    assert page.evaluate("() => viewer.gizmo.undoDepth()") == depth + 1, 'one undo step'
    # its fracturing pieces, mirrored across a tile line or tile middle, stay on their pose rule's grid (poserule.js
    # gridMove with the size: no Off the grid chip, no off-grid warning in the Build)
    off = [page.evaluate('id => viewer.gridNow(id)', f) for f in pick['frac']]
    assert all(m and m['valid'] for m in off), [m for m in off if not (m and m['valid'])][:3]
    # undo: the boxes and the piece as they stood
    page.evaluate("() => viewer.gizmo.undo()")
    assert sorted(map(tuple, page.evaluate(BOXES_OF, pick['name']))) == sorted(map(tuple, boxes))
    assert close(page.evaluate(BOX_OF, piece), before, 1e-3) and page.evaluate("id => viewer.roots.get(id).matrix.determinant()", piece) > 0
    # Alt+Z and Shift+Alt+Z leave a selection with floor boxes as it is, the hint saying why (review finding 9: the
    # keys turned the boxes upside down, a storey under the one it stood on)
    page.evaluate("ids => { viewer.select(ids[0]); for (const id of ids.slice(1)) viewer.select(id, true); }", pick['pieces'] + pick['volumes'][:1])
    count = page.evaluate("() => viewer.roots.size + viewer.volumeRoots.size")
    page.evaluate('document.activeElement?.blur?.()')
    for keys in ('Alt+Z', 'Shift+Alt+Z'):
        page.keyboard.press(keys)
        page.wait_for_timeout(200)
        assert sorted(map(tuple, page.evaluate(BOXES_OF, pick['name']))) == sorted(map(tuple, boxes)), (keys, page.evaluate(BOXES_OF, pick['name']))
        assert close(page.evaluate(BOX_OF, piece), before, 1e-3), keys
        assert page.evaluate("() => viewer.gizmo.undoDepth()") == depth and page.evaluate("() => viewer.roots.size + viewer.volumeRoots.size") == count, keys
        assert 'X or Y only' in page.locator('#dragHint').text_content(), page.locator('#dragHint').text_content()
    # a ladder mirrored alone about its own pivot: it stands ahead of its pivot against the wall it climbs, so mirrored
    # it turns to face the mirrored wall, its box the reflection of its box (it is the same left and right)
    ladder = page.evaluate("() => [...viewer.roots.values()].find(r => r.visible && !r.userData.source.added && r.userData.source.actorClass === 'XComLadder')?.userData.source.id ?? null")
    if ladder:
        page.evaluate('id => viewer.select(id)', ladder)
        page.evaluate("() => viewer.gizmo.setPivot('origin', true)")
        lbox, lat = page.evaluate(BOX_OF, ladder), page.evaluate("() => viewer.gizmo.pose().location[0]")
        page.click('#mirrorX')
        assert close(page.evaluate(BOX_OF, ladder), mirrored_x(lbox, lat), 0.5), (lbox, page.evaluate(BOX_OF, ladder), lat)
        assert page.evaluate("id => viewer.roots.get(id).matrix.determinant()", ladder) > 0, 'a ladder is turned, not mirrored'
    page.close()
    assert not errors, errors
    return dict(building=pick['name'], pieces=len(pick['pieces']), boxes=len(boxes), plane=at, fracturing=len(pick['frac']), ladder=bool(ladder))


def check_builder_mirror(browser, url, open_viewer):
    """Mirror and Size in the prefab builder (the same commands as in a map): a made wall drawn there, mirrored by
    Alt+X as one undo step and copied mirrored by Shift+Alt+X; the Size button dimmed for it with the reason."""
    import browser_walls as bw
    errors = []
    page = open_viewer(browser, url.split('?')[0] + '?prefab=new', errors)
    assert page.evaluate('viewer.builderMode')
    bw.build_menu(page, 'wall')
    bw.look_at(page, [-192, 0, 0])
    bw.drag(page, bw.ground_point(page, [-192, 0, 0]), bw.ground_point(page, [192, 0, 0]))
    page.wait_for_function("viewer.wallState(viewer.gizmo.active)?.generated?.kind === 'fracWall'", timeout=60000)
    page.keyboard.press('Escape')
    wall = page.evaluate("[...viewer.roots.values()].find(r => r.userData.source.added?.generated?.kind === 'fracWall').userData.source.id")
    page.evaluate('id => viewer.select(id)', wall)
    page.evaluate('document.activeElement?.blur?.()')
    assert 'dim' in page.locator('#editSize').get_attribute('class') and 'made' in page.locator('#editSize').get_attribute('title')
    depth = page.evaluate("() => viewer.gizmo.undoDepth()")
    page.keyboard.press('Alt+x')
    page.wait_for_function('d => viewer.gizmo.undoDepth() === d + 1', arg=depth, timeout=10000)
    assert page.evaluate("id => viewer.wallState(id)?.generated?.kind", wall) == 'fracWall'
    page.keyboard.press('Shift+Alt+x')
    page.wait_for_function("() => [...viewer.roots.values()].filter(r => !r.userData.deleted && r.userData.source.added?.generated?.kind === 'fracWall').length === 2", timeout=10000)
    page.close()
    assert not errors, errors
    return dict(builder=True)


# marks of the project's own put on tiles of the grid (`marks`: [tile, toward, low]), as a project saves them
PUT_MARKS = """async marks => {
  const g = viewer.data.tileGrid, c = g.tiles ?? g.origin.map(v => v - 1), at = t => t.map((v, k) => c[k] + [96, 96, 64][k] * (v + 0.5));
  const s = viewer.editState();
  s.diagonalCover = { marks: marks.map(([t, toward, low]) => ({ at: at(t), toward, ...(low.length ? { low } : {}) })), removed: [] };
  await viewer.applyState(s);
}"""
MARKS_NOW = "() => viewer.diagonalMarks().filter(m => m.kind !== 'deleted').map(m => [m.key, m.toward, m.low]).sort()"
DEPTH = "() => viewer.gizmo.undoDepth()"


def hint_of(page):
    return page.locator('#dragHint').text_content()


def check_mirror_tiles(browser, url, open_viewer):
    """Mirror on the things the game keeps per tile, picked in their views (the size tool review):
    - two diagonal cover marks side by side mirrored across the tile line between them change tiles, each with its
      corners mirrored and its full or half cover kept, as one undo step (finding 7: each was refused, the other
      standing on its tile);
    - Shift makes mirrored copies and leaves what is picked as it was (finding 6: the originals were mirrored and no
      copy made): marks' copies on the mirrored tiles, picked, one undo step, refused whole where a copy would land on a
      mark; a landing zone's copy on the zone's own place facing the mirrored way, picked, one undo step, none where its
      facing doesn't change; a spawn point's none, the hint saying why;
    - a spawn point the project doesn't edit as it stands (a deleted pod), and a mission's object (on the police
      station), are left as they are,
      the hint saying why, and a piece selected another way lets a picked spawn point go (finding 8)."""
    errors = []
    page = open_viewer(browser, url, errors)
    result = {}
    page.evaluate(PUT_MARKS, [[[10, 10, 0], [[-1, -1]], []], [[11, 10, 0], [[1, 1]], [[1, 1]]], [[12, 12, 0], [[-1, 1]], []]])
    page.evaluate('viewer.setDiagonalShown(true)')
    assert page.evaluate('k => viewer.pickMarks(k)', ['10,10,0', '11,10,0']) == ['10,10,0', '11,10,0']
    before, depth = page.evaluate(MARKS_NOW), page.evaluate(DEPTH)
    page.evaluate('document.activeElement?.blur?.()')
    page.keyboard.press('Alt+X')
    swapped = page.evaluate(MARKS_NOW)
    assert swapped == [['10,10,0', [[-1, 1]], [[-1, 1]]], ['11,10,0', [[1, -1]], []], ['12,12,0', [[-1, 1]], []]], (swapped, hint_of(page))
    assert page.evaluate(DEPTH) == depth + 1 and sorted(page.evaluate('viewer.pickedMarks()')) == ['10,10,0', '11,10,0']
    page.keyboard.press('Control+z')
    assert page.evaluate(MARKS_NOW) == before
    result['marks'] = swapped
    # their mirrored copies would land on each other: refused whole, nothing changed
    page.keyboard.press('Shift+Alt+X')
    assert page.evaluate(MARKS_NOW) == before and page.evaluate(DEPTH) == depth, page.evaluate(MARKS_NOW)
    assert hint_of(page).startswith('Not mirrored across X'), hint_of(page)
    # two marks in rows of their own: their copies on the free mirrored tiles, picked, the originals as they were
    assert page.evaluate('k => viewer.pickMarks(k)', ['10,10,0', '12,12,0']) == ['10,10,0', '12,12,0']
    page.keyboard.press('Shift+Alt+X')
    copies = page.evaluate(MARKS_NOW)
    assert copies == sorted(before + [['12,10,0', [[1, -1]], []], ['10,12,0', [[1, 1]], []]]), (copies, hint_of(page))
    assert page.evaluate(DEPTH) == depth + 1 and sorted(page.evaluate('viewer.pickedMarks()')) == ['10,12,0', '12,10,0']
    page.keyboard.press('Control+z')
    assert page.evaluate(MARKS_NOW) == before
    result['markCopies'] = len(copies) - len(before)
    page.evaluate('viewer.setDiagonalShown(false)')
    # a landing zone's mirrored copy: on the zone, facing the mirrored way, picked; the zone as it was; one undo step
    page.evaluate('viewer.setZonesShown(true)')
    zones = page.evaluate('viewer.zones()')
    z = next(z for z in zones if z['direction'] in ('north', 'south'))
    page.evaluate('id => viewer.pickZone(id)', z['id'])
    depth = page.evaluate(DEPTH)
    page.keyboard.press('Shift+Alt+X')
    after = page.evaluate('viewer.zones()')
    copy = next((x for x in after if x['id'] not in {y['id'] for y in zones}), None)
    assert copy and len(after) == len(zones) + 1, (len(zones), len(after), hint_of(page))
    assert next(x for x in after if x['id'] == z['id'])['direction'] == z['direction'], 'the zone as it was'
    assert copy['direction'] == {'north': 'south', 'south': 'north'}[z['direction']] and copy['location'] == z['location'], copy
    assert page.evaluate('viewer.pickedZone()') == copy['id'] and page.evaluate(DEPTH) == depth + 1
    page.keyboard.press('Control+z')
    assert len(page.evaluate('viewer.zones()')) == len(zones)
    # across Y it faces as it faced: no copy, the hint says why
    page.evaluate('id => viewer.pickZone(id)', z['id'])
    page.keyboard.press('Shift+Alt+Y')
    assert len(page.evaluate('viewer.zones()')) == len(zones) and page.evaluate(DEPTH) == depth, hint_of(page)
    assert hint_of(page).startswith('Not copied'), hint_of(page)
    result['zone'] = [z['direction'], copy['direction']]
    page.evaluate('viewer.pickZone(null); viewer.setZonesShown(false)')
    # a spawn point's mirrored copy would stand on it (a pod has no facing; a drop-in point is moved, not copied): none
    page.evaluate('viewer.setSpawnsShown(true)')
    spawns = page.evaluate('viewer.spawns()')
    for kind in ('pod', 'dropIn'):
        s = next((s for s in spawns if s['layer'] == 'base' and s['kind'] == kind), None)
        if not s:
            continue
        page.evaluate('k => viewer.pickSpawn(k)', s['key'])
        moves = page.evaluate('viewer.missionMoves().length')
        page.keyboard.press('Shift+Alt+X')
        assert page.evaluate('viewer.missionMoves().length') == moves and page.evaluate(DEPTH) == depth, (kind, hint_of(page))
        assert hint_of(page).startswith('Not copied'), (kind, hint_of(page))
        result[kind] = hint_of(page)
    # a point the project doesn't edit as it stands (a pod it deleted) is left as it is, the hint saying why (finding 8:
    # it fell through to "Pick something to mirror first")
    pod = next(s for s in spawns if s['layer'] == 'base' and s['kind'] == 'pod')
    page.evaluate('k => viewer.deleteSpawn(k)', pod['key'])
    page.evaluate("viewer.setSpawnFilter('deleted', true)")      # (the flyout's Deleted points: drawn, so picked)
    page.evaluate('k => viewer.pickSpawn(k)', pod['key'])
    assert page.evaluate('viewer.pickedSpawn()') == pod['key']
    depth = page.evaluate(DEPTH)
    page.keyboard.press('Alt+X')
    assert hint_of(page).startswith('Not mirrored: it is deleted'), hint_of(page)
    assert page.evaluate(DEPTH) == depth
    page.keyboard.press('Control+z')
    assert not any(m.get('deleted') for m in page.evaluate('viewer.missionMoves()')), 'the pod back'
    page.evaluate("viewer.setSpawnFilter('deleted', false)")
    # one thing picked at a time: a piece selected another way (a list, a paste) lets the picked spawn point go, so
    # Mirror and every other control act on what shows picked (finding 8: both showed picked, Mirror took the piece)
    page.evaluate('k => viewer.pickSpawn(k)', pod['key'])
    page.evaluate('id => viewer.select(id)', page.evaluate(PLAIN_PROP))
    assert page.evaluate('viewer.pickedSpawn()') is None and not page.evaluate('viewer.missionGizmo().enabled')
    page.evaluate('viewer.select(null); viewer.setSpawnsShown(false)')
    page.close()
    # a mission's object picked (a capture point of the police station's Capture and Hold): left as the mission has it,
    # the hint saying why, and not copied (finding 8: it fell through to "Pick something to mirror first")
    page = open_viewer(browser, url.split('?')[0] + '?map=URB_PoliceStation', errors)
    found = page.evaluate("""() => {
      for (const [k, m] of (viewer.data.missions ?? []).entries())
        for (const s of m.streams ?? []) {
          const o = (viewer.data.streams[s]?.missionObjects ?? []).find(x => x.group && ['powerNode', 'bomb', 'capturePoint'].includes(x.kind));
          if (o) return { mission: k, stream: s, actor: o.actor };
        }
      return null; }""")
    if found:
        if page.evaluate('viewer.data.missions.length') > 1:
            page.locator('#mission').select_option(str(found['mission']))
        page.evaluate('viewer.setNormalSpawns(true)')
        page.evaluate('o => viewer.setPickedMission({ stream: o.stream, actor: o.actor })', found)
        assert page.evaluate('viewer.pickedMission()') == dict(stream=found['stream'], actor=found['actor'])
        depth = page.evaluate(DEPTH)
        page.evaluate('document.activeElement?.blur?.()')
        page.keyboard.press('Alt+X')
        assert hint_of(page).startswith("Not mirrored: a mission's object"), hint_of(page)
        page.keyboard.press('Shift+Alt+X')
        assert hint_of(page).startswith("Not copied: a mission's object"), hint_of(page)
        assert page.evaluate(DEPTH) == depth and page.evaluate('viewer.missionMoves().length') == 0
        result['missionObject'] = found['actor'].split('.')[-1]
    page.close()
    assert not errors, errors
    return result
