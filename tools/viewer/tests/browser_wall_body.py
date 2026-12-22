"""A made wall's trims and body apart from its faces in the page (the asset library plan, 12.2 and 12.3; stage M3b).

check_wall_body (on the Bar, its server given the game install, so the zones are lowered and drawn): each face's Trims
line (As the look, None, Choose…): None drawn at once by the Build's mesh (the wall 4 thinner on that face), one undo
step, undone and redone; Choose… opening the picker in face mode with its Looks side (another look's side for the
trims) and its Materials side (a material on the trims alone), the line's Reset taking that material back; As the look
back; the Body fold's Top and trims and Inside rows and its Fragments choice (Smaller, Larger, As the look, each one
undo step); copy and paste and Mirror across the wall keeping them; Select all of a kind setting the Fragments of every
made wall it picks; a room's Inside row giving every wall of the room a material in one undo step. Run by
browser_smoke.py (the `materials` run of --all).
"""
import json

from browser_common import open_viewer, type_project_name
from browser_material_pick import ENTRY, PASTE, ROWS, SHAPE, STATE, WALL, choose_card, open_materials, paste, row
from browser_walls import draw_room, key, room_walls

NUMBERS = """async id => (await import('/made_free.js')).freeNumbers('fracWall', viewer.wallState(id).generated.wall)"""
SIDES = "id => viewer.wallState(id).generated.wall.sides ?? null"
FRAGS = "id => viewer.wallState(id).generated.wall.fragments ?? null"


def trims_button(page, X, which):
    return page.locator(f'#wallBox .trimsrow[data-zone="{X}.trim"] .trimseg button[data-trims="{which}"]')


def wait_sides(page, wall, want, timeout=30000):
    page.wait_for_function(f"([id, want]) => JSON.stringify(({SIDES})(id)) === want", arg=[wall, json.dumps(want, separators=(',', ':'))],
                           timeout=timeout)
    page.wait_for_function("id => viewer.wallMeshReady(id)", arg=wall, timeout=90000)


def check_trims_kept(page, wall, want, copy):
    """A wall's per-face trims (`want`, its sides) kept through a prefab made of it, Match (face 2 shown as face 1's
    side, then matched again) and a project's Save, read back from the server; its duplicate (`copy`, pasted above)
    among the walls saved."""
    out = {}
    # a prefab of the wall: its piece's faces as the wall's
    page.evaluate('id => viewer.select(id)', wall)
    saved = page.evaluate("name => viewer.savePrefab(name)", f'Trims kept {page.evaluate("Date.now()")}')
    doc = page.evaluate("id => fetch(`/prefabs/${id}/prefab.json`, { cache: 'no-store' }).then(r => r.json())", saved['id'])
    walls = [q['generated']['wall'] for q in doc['pieces'] if (q.get('generated') or {}).get('kind') == 'fracWall']
    assert len(walls) == 1 and walls[0].get('sides') == want, walls
    out['prefab'] = saved['id']
    # Match: face 2 made to show face 1's side, then matched again: face 1's trims kept through both
    page.evaluate('''async id => { const looks = await import('/looks.js'); await looks.loadLooks('wall');
      const mesh = viewer.wallState(id).generated.wall.look?.mesh ?? 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED';
      await viewer.setWallFace(id, 'B', looks.lookFromEntry('wall', looks.entryForPiece('wall', mesh)), 'A'); }''', wall)
    wait_sides(page, wall, {**want, 'B': 'A'})
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_selector('#wallFaceRows:not([hidden])')
    page.locator('#wallFaceRows [data-face=B]').click()
    page.locator('#wallFaceB .facematch').click()
    wait_sides(page, wall, want)
    out['match'] = True
    # Save: the project saved and read back from the server, the wall's faces as they were
    key(page, 'Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Smoke trims {page.evaluate("Date.now()")}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('() => viewer.project()?.revision >= 1 && !viewer.project().dirty', timeout=60000)
    pid = page.evaluate('viewer.project().id')
    doc = page.evaluate("id => fetch(`/projects/${id}/project.json`, { cache: 'no-store' }).then(r => r.json())", pid)
    faces = [a['generated']['wall'].get('sides') or {} for a in doc.get('added') or [] if (a.get('generated') or {}).get('kind') == 'fracWall']
    kept = [f for f in faces if isinstance(f.get('A'), dict) and f['A'].get('trims') == 'none']
    assert len(kept) >= 2 and all(k == want for k in kept), kept
    assert page.evaluate(SIDES, copy) == want
    out['saved'] = pid
    return out


def check_wall_body(browser, url, open_viewer_=open_viewer):
    errors = []
    page = open_viewer_(browser, url, errors)
    out = {}
    wall, = paste(page, [WALL])
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_selector('#wallFaceRows:not([hidden])')
    rows = {r['zone']: r for r in page.evaluate(ROWS)}
    assert {'A.trim', 'B.trim'} <= set(rows), rows
    assert rows['A.trim']['trims'] == 'look' and not rows['A.trim']['line'], rows['A.trim']
    assert rows['trim']['folded'] and rows['trim']['label'] == 'Top and trims' and rows['inside']['folded'], (rows['trim'], rows['inside'])
    shape, depth = page.evaluate(SHAPE, wall), page.evaluate('viewer.gizmo.undoDepth()')
    # None on face 1: drawn at once (the Bar's trims stood 4 proud of its face), one undo step, its line says so
    trims_button(page, 'A', 'none').click()
    wait_sides(page, wall, {'A': {'trims': 'none'}})
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    assert page.evaluate(NUMBERS, wall)['trims'] == {'A': 'none'}
    flat = page.evaluate(SHAPE, wall)
    spans = [(shape[4 + k] - shape[1 + k]) - (flat[4 + k] - flat[1 + k]) for k in range(3)]
    assert sorted(spans) == [0, 0, 4], (shape, flat)
    a = row(page, 'A.trim')
    assert a['trims'] == 'none' and a['line'] and a['name'] == 'None', a
    out['none'] = dict(before=shape, after=flat)
    key(page, 'Control+z')
    wait_sides(page, wall, None)
    key(page, 'Control+y')
    wait_sides(page, wall, {'A': {'trims': 'none'}})
    # Choose… on face 2's trims: the picker in face mode, both sides; a card of another look's side on the Looks side
    page.evaluate('id => viewer.select(id)', wall)
    page.locator('#wallFaceRows [data-face=B]').click()
    trims_button(page, 'B', 'choose').click()
    page.wait_for_function(f"{STATE}?.sides !== undefined", timeout=60000)
    st = page.evaluate(STATE)
    assert st['sides'] and st['title'].startswith('Trims for face 2'), st
    if st['side'] != 'looks':
        page.evaluate("viewer.pickerSide('looks')")
    page.wait_for_function(f"{STATE}?.cards?.length > 1", timeout=60000)
    own = page.evaluate("id => viewer.wallState(id).generated.wall.look?.mesh ?? null", wall)
    # (a card's key is its look's mesh and its side: look_picker.js cardKey)
    card = page.evaluate(f"own => {STATE}.cards.find(c => !c.disabled && c.side && c.key.split('|')[0] !== (own ?? 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'))", own)
    assert card, page.evaluate(STATE)['cards'][:4]
    card['mesh'] = card['key'].split('|')[0]
    page.locator(f'.lookpicker .lookcard[data-key="{card["key"]}"]').click()
    want = {'A': {'trims': 'none'}, 'B': {'trims': {'look': {'mesh': card['mesh'], 'measure': 1}, 'side': card['side']}}}
    wait_sides(page, wall, want, timeout=90000)
    b = row(page, 'B.trim')
    assert b['trims'] == 'choose' and b['line'] and b['words'] == f"side {card['side']}'s trims", b
    out['other'] = card['mesh']
    # its Materials side: a material on face 2's trims alone; the line names it, with Reset
    page.evaluate('id => viewer.select(id)', wall)
    open_materials(page, lambda: trims_button(page, 'B', 'choose').click())
    out['material'] = choose_card(page, wall, 'B.trim', lambda c: c['kind'] in ('trim', 'brick', 'concrete', 'plaster', 'paint', 'wood'))
    page.wait_for_function("() => viewer.zoneRowsState().some(r => r.zone === 'B.trim' && r.reset)", timeout=30000)
    assert page.evaluate(SIDES, wall)['B']['trims'] == want['B']['trims']
    page.locator('#wallBox .trimsrow[data-zone="B.trim"] .facereset').click()
    page.wait_for_function(f"a => ({ENTRY})(a) === null", arg=[wall, 'B.trim'], timeout=30000)
    assert page.evaluate(SIDES, wall)['B']['trims'] == want['B']['trims']
    # As the look on face 2: its trims its look's again
    page.evaluate('id => viewer.select(id)', wall)
    trims_button(page, 'B', 'look').click()
    wait_sides(page, wall, {'A': {'trims': 'none'}})
    # the Body fold's Fragments: Smaller, Larger, As the look, one undo step each
    page.evaluate('id => viewer.select(id)', wall)
    page.evaluate("document.querySelector('#wallBox .zonefold').open = true")
    assert page.evaluate('viewer.fragmentsState()')['value'] is None
    for value, label in (('smaller', 'Smaller'), ('larger', 'Larger'), (None, 'As the look')):
        depth = page.evaluate('viewer.gizmo.undoDepth()')
        page.locator('#wallBox .fragseg button', has_text=label).click()
        page.wait_for_function(f"([id, v]) => ({FRAGS})(id) === v", arg=[wall, value], timeout=30000)
        page.wait_for_function("id => viewer.wallMeshReady(id)", arg=wall, timeout=90000)
        assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1, label
        page.evaluate('id => viewer.select(id)', wall)
        st = page.evaluate('viewer.fragmentsState()')
        assert st['value'] == value and st['words'], st
        assert page.evaluate(NUMBERS, wall).get('fragments') == value
    page.locator('#wallBox .fragseg button', has_text='Smaller').click()
    page.wait_for_function(f"id => ({FRAGS})(id) === 'smaller'", arg=wall, timeout=30000)
    # copy and paste keep them; Mirror across the wall gives face 1's trims to face 2
    page.evaluate('id => viewer.select(id)', wall)
    before = set(page.evaluate('[...viewer.roots.keys()]'))
    # (a paste places a ghost under the pointer, put down by a click: browser_build_light's way)
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    key(page, 'Control+c'); page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible', timeout=30000); page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size > n', arg=len(before), timeout=30000)
    copy = next(i for i in page.evaluate('[...viewer.roots.keys()]') if i not in before)
    assert page.evaluate(SIDES, copy) == {'A': {'trims': 'none'}} and page.evaluate(FRAGS, copy) == 'smaller'
    page.keyboard.press('Escape')
    out['kept'] = check_trims_kept(page, wall, {'A': {'trims': 'none'}}, copy)
    # (the page mirrors a wall across its thickness as a mirror along it and a half turn, mirror.js: its record's faces
    # stay as they were, so the face of no trims now looks the other way, as a mirror puts it)
    page.evaluate('id => viewer.select(id)', wall)
    yaw = "() => viewer.gizmo.pose().rotation[1]"
    turn, depth = page.evaluate(yaw), page.evaluate('viewer.gizmo.undoDepth()')
    # (across its thickness: the world's axis its faces look along, by its yaw in degrees; the gizmo in the world's axes)
    page.click('#mirrorY' if round(turn) % 180 == 0 else '#mirrorX')
    page.wait_for_function(f"was => Math.abs(((({yaw})() - was) % 360 + 360) % 360 - 180) < 0.01", arg=turn, timeout=30000)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    assert page.evaluate(SIDES, wall) == {'A': {'trims': 'none'}} and page.evaluate(FRAGS, wall) == 'smaller'
    out['mirrored'] = dict(sides=page.evaluate(SIDES, wall), yaw=[turn, page.evaluate(yaw)])
    # Select all of a kind: every made wall of the look picked; Larger sets them all, one undo step
    page.evaluate('id => viewer.select(id)', wall)
    if page.locator('#editKind').is_enabled():
        page.locator('#editKind').click()
        picked = page.evaluate('viewer.gizmo.picks().ids')
        assert wall in picked and copy in picked, picked
        page.evaluate('id => viewer.gizmo.setSelection(viewer.gizmo.picks().ids, id)', wall)
        page.wait_for_selector('#wallBox:not([hidden])')
        page.evaluate("document.querySelector('#wallBox .zonefold').open = true")
        depth = page.evaluate('viewer.gizmo.undoDepth()')
        page.locator('#wallBox .fragseg button', has_text='Larger').click()
        page.wait_for_function(f"ids => ids.every(id => ({FRAGS})(id) === 'larger')", arg=[wall, copy], timeout=30000)
        assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
        out['kind'] = len(picked)
    else:
        out['kind'] = page.locator('#editKind').get_attribute('title')
    page.keyboard.press('Escape')
    # a room's Inside row: a material on every wall's inside face (face 1), one undo step
    page.evaluate('viewer.select(null)')
    made = draw_room(page, 'room')
    page.evaluate("""async ([id, mesh]) => { const looks = await import('/looks.js'); await looks.loadLooks('wall');
      viewer.setMadeLook(id, 'wall', looks.lookFromEntry('wall', looks.entryForPiece('wall', mesh))); }""",
                  [made[0], 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'])
    page.wait_for_function("!document.getElementById('roomFaceRows').hidden", timeout=90000)
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    open_materials(page, lambda: page.locator('#roomFaceA .facechoose').click())
    cards = page.evaluate(STATE)['materials']['cards']
    pick = next(c for c in cards if not c['disabled'] and c['kind'] == 'brick')
    page.locator(f'.lookpicker .matcard[data-path="{pick["path"]}"]').click()
    picked, walls = room_walls(page)
    page.wait_for_function(f"([ids, p]) => ids.every(id => ({ENTRY})([id, 'A.surface']) === p)", arg=[picked['walls'], pick['path']], timeout=60000)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    out['room'] = dict(walls=len(picked['walls']), material=pick['path'])
    page.close()
    assert not errors, errors
    return out


__all__ = ['check_wall_body', 'PASTE']
