"""The material picker and the made pieces' zone rows in the page (the asset library plan, 10.3 to 10.5; stage M4).

check_material_pick (on the Bar, its server given the game install, so the zones are lowered and drawn): a made wall's
rows (its faces' surfaces, a band, the trims and, under Body, what a break shows, settable); face 1's Choose…
with its Looks and Materials sides; the Materials side's groups, status line, Mine's line and a sample drawn; a card
chosen: the face's surface named and drawn in that material, one undo step, undone, redone, and the row's Reset; a
band's and the trims' rows on the Materials side alone; a floor's top and a ground shape's top; the eyedropper (I with a
row picked) on a game piece whose material a wall's face takes, and on one it doesn't (the hint says why, nothing
changes); Mirror keeps the zones; a material never changes the piece's shape. check_material_builder: a wall in the
prefab builder takes a material from its face row. Run by browser_smoke.py (the `materials` run of --all).
"""
from browser_common import open_viewer
from browser_walls import key

WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0, x1=384, y0=-8, y1=8, z0=-16, z1=384, tall='repeat', seed=3, openings=[]))
SLAB = dict(kind='fracSlab', version=4, slab=dict(free=1, x0=0, x1=384, y0=0, y1=384, z0=-2, z1=2, holes=[], seed=1, look='floor'))
GROUND = dict(kind='ground', version=5, ground=dict(free=1, x0=0, x1=384, y0=0, y1=384, z0=-8, z1=0, shape='patch', seed=1))
PASTE = """async ([made, at]) => {
  const T = await import('/vendor/three/three.module.js');
  const frac = [...viewer.roots.values()].find(r => !r.userData.source.added && !r.userData.deleted && r.visible
    && ['XComFracLevelActor', 'XComDecoFracLevelActor'].includes(r.userData.source.actorClass)
    && viewer.data.meshes[r.userData.source.mesh]?.sections?.some(s => s.fragments?.length));
  const entries = made.map(generated => ({ source: frac.userData.source, matrix: frac.matrix.clone(),
    state: { tinted: false, flags: null, generated, blasts: null, breaksFurther: false } }));
  await viewer.pasteSnapshot({ entries, pivotIndex: 0, name: 'made pieces' }, new T.Matrix4().makeTranslation(...at));
  return viewer.gizmo.picks().ids;
}"""
STATE = 'viewer.lookPickerState()'
ROWS = 'viewer.zoneRowsState()'
ENTRY = "([id, zone]) => viewer.zoneMaterialOf(id, zone)?.entry?.material?.game ?? null"
# the drawn materials' names of a zone's slots, and the piece's parts and bounds (its shape)
DRAWN = "([id, zone]) => (viewer.zoneMaterialOf(id, zone)?.drawn ?? []).map(d => d.name)"
SHAPE = """id => { const r = viewer.roots.get(id); return [r.userData.parts.length,
  ...['min', 'max'].flatMap(k => { const b = new (r.userData.parts[0].geometry.boundingBox.constructor)().setFromObject(r); return b[k].toArray().map(v => Math.round(v)); })]; }"""


def paste(page, made, at=(0, 0, 400)):
    ids = page.evaluate(PASTE, [made, list(at)])
    for pid in ids:
        page.wait_for_function("id => viewer.wallMeshReady(id)", arg=pid, timeout=90000)
    return ids


def open_materials(page, opener, both=True):
    """The picker opened by `opener` (a click), shown on its Materials side once its list is read: its state."""
    opener()
    page.wait_for_function(f"{STATE}?.materials || {STATE}?.sides !== undefined", timeout=60000)
    st = page.evaluate(STATE)
    assert st['sides'] == both, st
    if st['side'] != 'materials':
        page.evaluate("viewer.pickerSide('materials')")
    page.wait_for_function(f"{STATE}?.materials?.ready || {STATE}?.materials?.error", timeout=60000)
    m = page.evaluate(STATE)['materials']
    assert not m['error'], f"the game's materials are not indexed in the run's cache: {m['error']}"
    return page.evaluate(STATE)


def choose_card(page, pid, zone, pick=lambda c: True):
    """The first offered card `pick` takes, clicked: its path, once the zone names it."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    cards = page.evaluate(STATE)['materials']['cards']
    card = next(c for c in cards if not c['disabled'] and pick(c))
    page.locator(f'.lookpicker .matcard[data-path="{card["path"]}"]').click()
    try:
        page.wait_for_function(f"a => ({ENTRY})(a) === a[2]", arg=[pid, zone, card['path']], timeout=30000)
    except PlaywrightTimeout as error:
        actual = page.evaluate(ENTRY, [pid, zone])
        picker = page.evaluate("() => viewer.lookPickerState()?.side")
        raise AssertionError(f"{pid} {zone}: chose {card['path']}, got {actual}, picker {picker}") from error
    return card['path']


def choose_while_loading(page, wall, depth):
    """Even while the server is reading the material, the choice is saved and undoable."""
    path = next(c['path'] for c in page.evaluate(STATE)['materials']['cards'] if not c['disabled'] and c['kind'] == 'brick')
    route = '**/materials/zones.json'
    held = []
    page.route(route, lambda request: held.append(request), times=1)
    try:
        with page.expect_request(route):
            page.locator(f'.lookpicker .matcard[data-path="{path}"]').click()
        assert page.evaluate(ENTRY, [wall, 'A.surface']) == path, 'material choice missing until the server answers'
        assert held and page.evaluate("path => JSON.stringify(viewer.editState().added[0].generated).includes(JSON.stringify(path))", path), \
            'the save record must include the choice before the material is drawn'
        assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
        key(page, 'Control+z')
        assert page.evaluate(ENTRY, [wall, 'A.surface']) is None
        key(page, 'Control+y')
        assert page.evaluate(ENTRY, [wall, 'A.surface']) == path
    finally:
        for request in held:
            request.continue_()
    return path


def row(page, zone):
    return next((r for r in page.evaluate(ROWS) if r['zone'] == zone), None)


def check_material_pick(browser, url, open_viewer_=open_viewer):
    errors = []
    page = open_viewer_(browser, url, errors)
    out = {}
    wall, = paste(page, [WALL])
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_selector('#wallFaceRows:not([hidden])')
    shape = page.evaluate(SHAPE, wall)
    rows = {r['zone']: r for r in page.evaluate(ROWS)}
    assert {'A.surface', 'B.surface', 'trim', 'inside'} <= set(rows), rows
    assert not rows['inside']['later'] and rows['inside']['folded'] and rows['inside']['choose'], rows['inside']
    assert rows['trim']['chip'] == 'both faces' and rows['trim']['choose'], rows['trim']
    out['rows'] = sorted(rows)
    # face 1's Choose...: Looks and Materials; the Materials side grouped by kind, Mine empty with its line, a sample drawn
    st = open_materials(page, lambda: page.locator('#wallFaceA .facechoose').click())
    m = st['materials']
    assert st['title'] == "A material for face 1's surface" and m['groups'][0]['words'] == 'Brick', (st['title'], m['groups'][:3])
    assert "materials can go on a wall's face" in m['status'] and 'untried' not in m['status'].lower(), m['status']
    page.locator('.lookpicker .matchips button[data-chip="mine"]').click()
    assert 'None of your materials yet' in page.locator('.lookpicker .lookempty').inner_text()
    page.locator('.lookpicker .matchips button[data-chip="all"]').click()
    page.mouse.move(2, 2)
    page.wait_for_function(f"{STATE}.materials.cards.some(c => c.picture === 'shown')", timeout=90000)
    out['groups'] = m['groups'][:4]
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    brick = choose_while_loading(page, wall, depth)
    page.wait_for_function(f"a => ({DRAWN})(a).length && ({DRAWN})(a).every(n => n === a[2])", arg=[wall, 'A.surface', brick], timeout=30000)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    page.wait_for_function("() => viewer.zoneRowsState().some(r => r.zone === 'A.surface' && r.chip)", timeout=10000)
    assert row(page, 'A.surface')['reset'] and row(page, 'A.band')['chip'] == 'with the surface', page.evaluate(ROWS)
    assert page.evaluate(SHAPE, wall) == shape, 'a material changed the wall\'s shape'
    out['surface'] = brick
    # undo, redo, Reset
    key(page, 'Control+z')
    page.wait_for_function(f"a => ({ENTRY})(a) === null", arg=[wall, 'A.surface'], timeout=10000)
    key(page, 'Control+y')
    page.wait_for_function(f"a => ({ENTRY})(a) === a[2]", arg=[wall, 'A.surface', brick], timeout=10000)
    page.evaluate('id => viewer.select(id)', wall)
    page.locator('#wallFaceA .facereset').click()
    page.wait_for_function(f"a => ({ENTRY})(a) === null", arg=[wall, 'A.surface'], timeout=10000)
    # a band's row, then the trims': the Materials side alone
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_function("() => viewer.zoneRowsState().some(r => r.zone === 'A.band')", timeout=10000)
    open_materials(page, lambda: page.locator('.lightbox:not([hidden]) .zonerow[data-zone="A.band"] .zonechoose').click(), both=False)
    out['band'] = choose_card(page, wall, 'A.band', lambda c: c['kind'] in ('tiles', 'wood', 'paint'))
    page.evaluate('id => viewer.select(id)', wall)
    # (the wall's one trim zone, its top and the trims no face names, sits in the Body fold since stage M3b)
    page.evaluate("document.querySelector('#wallBox .zonefold').open = true")
    open_materials(page, lambda: page.locator('.lightbox:not([hidden]) .zonerow[data-zone="trim"] .zonechoose').click(), both=False)
    out['trim'] = choose_card(page, wall, 'trim', lambda c: c['kind'] == 'trim')
    assert page.evaluate(SHAPE, wall) == shape
    # Mirror keeps the zones (along the wall: its faces keep their sides)
    page.evaluate('id => viewer.select(id)', wall)
    page.click('#mirrorX')
    page.wait_for_timeout(500)
    assert page.evaluate(ENTRY, [wall, 'A.band']) == out['band'] and page.evaluate(ENTRY, [wall, 'trim']) == out['trim']
    # a floor's top and a ground shape's top: the Looks and Materials sides
    slab, ground = paste(page, [SLAB, GROUND], (0, 900, 400))
    for pid, word, on in ((slab, 'Top and edges', "a floor's or roof's top"), (ground, 'Top and sides', 'ground')):
        page.evaluate('id => viewer.select(id)', pid)
        page.wait_for_function("() => viewer.zoneRowsState().some(r => r.zone === 'top')", timeout=10000)
        assert row(page, 'top')['label'] == word, page.evaluate(ROWS)
        st = open_materials(page, lambda: page.locator('.lightbox:not([hidden]) .zonerow[data-zone="top"] .zonechoose').click())
        assert f'can go on {on}' in st['materials']['status'], st['materials']['status']
        out[word] = choose_card(page, pid, 'top')
    # the eyedropper: face 2's row picked, I, a click on a game piece whose material a wall's face takes
    page.evaluate('id => viewer.select(id)', wall)
    page.locator('#wallFaceRows [data-face=A]').click()
    page.locator('#wallFaceA .facetext').click()
    assert page.evaluate('viewer.zoneActive()') == {'id': wall, 'zone': 'A.surface'}
    page.locator('#wallFaceRows [data-face=B]').click()
    assert page.locator('#wallFaceA').is_hidden() and page.locator('#wallFaceB').is_visible()
    assert page.evaluate('viewer.zoneActive()') == {'id': wall, 'zone': 'B.surface'}
    offered, refused = page.evaluate(SECTIONS)
    assert offered and refused, (offered, refused)
    key(page, 'i')
    assert page.evaluate('viewer.lookPicking()')
    look_to(page, refused)
    page.mouse.click(*refused['at'])
    page.wait_for_function("() => /can't go on face 2's surface/.test(document.querySelector('#dragHint')?.textContent ?? '')", timeout=15000)
    assert page.evaluate(ENTRY, [wall, 'B.surface']) is None and page.evaluate('viewer.lookPicking()')
    look_to(page, offered)
    page.mouse.click(*offered['at'])
    page.wait_for_function(f"a => ({ENTRY})(a) === a[2]", arg=[wall, 'B.surface', offered['path']], timeout=15000)
    assert not page.evaluate('viewer.lookPicking()')
    out['eyedropper'] = dict(offered=offered['path'], refused=refused['path'], why=refused['why'])
    page.close()
    assert not errors, errors
    return out


# Two game pieces of the map with a section under their middle whose material a wall's face takes, and one it
# doesn't: { id, path, at (the screen point, the camera put on it first: look_to), why }
SECTIONS = """async () => {
  const look = c => { viewer.controls.target.set(c[0], c[2], c[1]); viewer.camera.position.set(c[0] + 300, c[2] + 500, c[1] + 500);
                      viewer.camera.lookAt(c[0], c[2], c[1]); viewer.controls.update(); viewer.camera.updateMatrixWorld(true); };
  const found = [];
  let tried = 0;
  for (const r of viewer.roots.values()) {
    const s = r.userData.source;
    if (++tried > 600) break;
    if (s.added || r.userData.deleted || !r.visible || s.isVolume || s.isLight || s.isEffect || !s.materials?.length) continue;
    const b = viewer.pieceBox(s.id);
    if (!b) continue;
    const c = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2];
    look(c);
    await new Promise(f => requestAnimationFrame(() => requestAnimationFrame(f)));
    const at = viewer.screenOf(c);
    const hit = at && viewer.pick(at[0], at[1]);
    if (!hit || hit.object.userData.objectId !== s.id) continue;
    const slot = r.userData.parts.indexOf(hit.object), name = viewer.data.materials[s.materials[slot]]?.name;
    if (name && name.includes('.')) found.push({ id: s.id, path: name, at, c });
    if (found.length >= 120) break;
  }
  const paths = [...new Set(found.map(f => f.path))].slice(0, 64);
  const rows = (await (await fetch('/materials/offer.json', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                                              body: JSON.stringify({ on: 'wall', paths }) })).json()).rows;
  const ok = found.find(f => rows[f.path]?.status === 'offered'), no = found.find(f => rows[f.path] && rows[f.path].status !== 'offered');
  return [ok ? { ...ok, why: null } : null, no ? { ...no, why: rows[no.path].why } : null];
}"""


def look_to(page, section):
    page.evaluate("""c => { viewer.controls.target.set(c[0], c[2], c[1]); viewer.camera.position.set(c[0] + 300, c[2] + 500, c[1] + 500);
      viewer.camera.lookAt(c[0], c[2], c[1]); viewer.controls.update(); }""", section['c'])
    page.wait_for_timeout(300)
    section['at'] = page.evaluate('p => viewer.screenOf(p)', section['c'])


def check_direct(browser, url, open_viewer_=open_viewer):
    """Draw with each tool in an empty prefab. The first material preview is disposable,
    and committing it promotes just the intended surfaces, including both wall faces at once."""
    import browser_walls as bw
    errors = []
    page = open_viewer_(browser, url.split('?')[0] + '?prefab=new', errors)
    results = {}
    for tool in ('wall', 'floor', 'roof', 'patch', 'block', 'ramp', 'rock'):
        group = 'wall' if tool == 'wall' else 'slab' if tool in ('floor', 'roof') else 'ground'
        kind = {'wall': 'fracWall', 'slab': 'fracSlab', 'ground': 'ground'}[group]
        bw.start_build(page, tool)
        a, b = [-192, 0, 0], [192, 0 if group == 'wall' else 384, 0]
        bw.look_at(page, a)
        bw.drag(page, bw.ground_point(page, a), bw.ground_point(page, b))
        page.wait_for_function('k => viewer.wallState(viewer.gizmo.active)?.generated?.kind === k', arg=kind, timeout=60000)
        if page.evaluate('viewer.wallDrawing()'):
            page.keyboard.press('Escape')
        piece, = bw.made_ids(page, kind)
        page.evaluate('id => viewer.select(id)', piece)
        bw.mesh_ready(page, piece)
        results[tool] = direct_choice(page, piece, group, tool)
        page.evaluate('viewer.gizmo.undo()')
        assert not bw.made_ids(page, kind), tool
        page.evaluate('viewer.select(null)')
    page.close()
    assert not errors, errors
    return results


def direct_choice(page, piece, group, tool):
    before = page.evaluate("id => viewer.wallState(id).generated", piece)
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    assert page.evaluate('id => viewer.isPlain(id)', piece)
    opener = page.locator(f'#{group}Material')
    if group == 'wall':
        page.locator('#wallLookChange').click()
        page.locator('.lookchips [data-chip=mine]').click()
        page.locator('.lookpicker input[type=search]').fill('brick')
        page.locator('.lookempty button').click()
        assert page.locator('.lookpicker input[type=search]').input_value() == 'brick'
        assert page.locator('.matchips [data-chip=mine]').get_attribute('aria-pressed') == 'true'
        page.keyboard.press('Escape')
    picker = page.locator('.directmaterial:not([hidden])')
    apply = picker.locator('.mapfoot .primary')
    choice = picker.locator('.matcard:enabled').first
    opener.click()
    picker.locator('input[type=search]').fill('Brick_BluePaint')
    choice.wait_for(timeout=60000)
    path = choice.get_attribute('data-path')
    choice.click()
    page.wait_for_selector('.directmaterial .mapfoot .primary:enabled', timeout=60000)
    if group == 'wall':
        assert picker.locator('[data-zone=both]').get_attribute('aria-pressed') == 'true'
        for zone in ('B.surface', 'A.surface'):
            picker.locator(f'[data-zone="{zone}"]').click()
        page.wait_for_selector('.directmaterial .mapfoot .primary:enabled', timeout=60000)
    assert page.evaluate('id => !!viewer.roots.get(id).userData.wholeLook', piece)
    assert page.evaluate('id => viewer.wallState(id).generated', piece) == before
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth
    page.keyboard.press('Escape')
    assert page.evaluate('id => !viewer.roots.get(id).userData.wholeLook && viewer.isPlain(id)', piece)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth
    opener.click()
    picker.locator('input[type=search]').fill('Brick_BluePaint')
    choice.wait_for()
    picker.locator('input[type=search]').press('Enter')
    apply.click(timeout=60000)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    for zone in (['A.surface', 'B.surface'] if group == 'wall' else ['top']):
        assert page.evaluate(ENTRY, [piece, zone]) == path
    page.wait_for_selector(f'#{group}Finish .finishsample', timeout=30000)
    if tool == 'floor':
        assert page.evaluate("id => viewer.wallState(id).generated.slab.look", piece) == 'floor'
    if tool == 'ramp':
        assert '14 degrees' in page.locator('#groundSlope').inner_text()
    if tool == 'rock':
        page.wait_for_function("Object.keys(viewer.wallHandles()).some(k => k.startsWith('point:'))", timeout=30000)
    key(page, 'Control+z')
    page.wait_for_function('id => viewer.isPlain(id)', arg=piece)
    assert page.evaluate('id => viewer.wallState(id).generated', piece) == before
    return path


def check_material_builder(browser, url, open_viewer_=open_viewer):
    """A made wall in the prefab builder: its face 1's Materials side, a card chosen, the record names it."""
    import browser_walls as bw
    errors = []
    page = open_viewer_(browser, url.split('?')[0] + '?prefab=new', errors)
    assert page.evaluate('viewer.builderMode')
    bw.build_menu(page, 'wall')
    bw.look_at(page, [-192, 0, 0])
    bw.drag(page, bw.ground_point(page, [-192, 0, 0]), bw.ground_point(page, [192, 0, 0]))
    page.wait_for_function("viewer.wallState(viewer.gizmo.active)?.generated?.kind === 'fracWall'", timeout=60000)
    page.keyboard.press('Escape')
    wall = page.evaluate("[...viewer.roots.values()].find(r => r.userData.source.added?.generated?.kind === 'fracWall').userData.source.id")
    # (the tool draws plain until a look is chosen: the Bar's inside wall given it, as its Look row's Choose… would)
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_timeout(300)
    if page.evaluate("document.getElementById('wallFaceRows').hidden"):
        page.evaluate("""async id => { const W = await import('/walls.js'); await viewer.setMadeLook(id, 'wall', W.WALL_LOOKS[0]); }""", wall)
        page.wait_for_function("old => viewer.gizmo.active && viewer.gizmo.active !== old && viewer.wallMeshReady(viewer.gizmo.active)", arg=wall, timeout=90000)
        wall = page.evaluate('viewer.gizmo.active')
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_selector('#wallFaceRows:not([hidden])')
    open_materials(page, lambda: page.locator('#wallFaceA .facechoose').click())
    path = choose_card(page, wall, 'A.surface')
    sides = page.evaluate("id => viewer.wallState(id).generated.wall.sides", wall)
    assert sides['A']['surface'] == {'material': {'game': path}}, sides
    page.close()
    assert not errors, errors
    return dict(builder=path)
