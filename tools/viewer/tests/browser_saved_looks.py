"""Saved looks in the editor (browser_smoke.py --only saved-looks; the asset library plan, 12.4, mock 8A; stage M6). On
the Bar, four made walls pasted: the first dressed with game materials on face 1's surface, its band and the trims
(per-face trims too, where the tree has them), then saved as a look through Save as look… (the window saying what it
keeps and what it leaves); the look given to a shorter second wall from its picker's Looks side under Yours (one undo
step, the wall keeping its own size and break pattern, undone and redone) and to the third and fourth at once (one
undo step for both); the Assets side's Looks chip showing the card and In this map; the look renamed, exported as a
bundle, imported into a second clean library (--second-port), and deleted, every wall given it unchanged; and where a
game install is set, the project saved, built quick and its built map read back: each of the four walls has a
fracturing component holding the three materials the look set.

The run's server is given the settings' game install, read only (browser_smoke.py ALL_RUNS: install=True), so the
game's materials are lowered and drawn and the quick Build runs; a server without it skips the parts that need it.
Every look and project it makes is named after the run, so it runs again on the same server."""
import json
import sys
import time
from pathlib import Path

from browser_common import open_viewer, skip, type_project_name
from browser_walls import key
import browser_material_pick as bmp

HERE = Path(__file__).resolve().parent
EXPECTED = (400, 404, 409, 422)
GENERATED = "id => structuredClone(viewer.roots.get(id).userData.source.added.generated)"
# (a look given makes each wall again on the base look's donor: a new piece in the old one's place, the old one deleted;
# undo brings the old one back)
SHOWN = """([id, g]) => { const r = viewer.roots.get(id);
  return Boolean(r && !r.userData.deleted && JSON.stringify(r.userData.source.added.generated) === JSON.stringify(g)); }"""
GONE = "id => !viewer.roots.get(id) || viewer.roots.get(id).userData.deleted"
LISTING = "() => fetch('/assets/looks.json', { cache: 'no-store' }).then(r => r.json())"
# (the wall's free-form numbers each wall keeps of its own: the listing's `left`)
OWN = ('x0', 'x1', 'y0', 'y1', 'z0', 'z1', 'seed', 'openings', 'tall', 'cap')


def own(generated):
    w = generated['wall']
    return {k: w.get(k) for k in OWN}


def dress(page, wall):
    """Face 1's surface a brick, its band a tile, wood or paint, the trims a trim (each an offered card of the
    picker's Materials side); a per-face trims row where the tree has one (a later stage's), else said. Gives
    {zone: path}."""
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_selector('#wallFaceRows:not([hidden])')
    chosen = {}
    bmp.open_materials(page, lambda: page.locator('#wallFaceA .facechoose').click())
    chosen['A.surface'] = bmp.choose_card(page, wall, 'A.surface', lambda c: c['kind'] == 'brick')
    for zone, kinds in (('A.band', ('tiles', 'wood', 'paint')), ('trim', ('trim',))):
        page.evaluate('id => viewer.select(id)', wall)
        page.wait_for_function("z => viewer.zoneRowsState().some(r => r.zone === z)", arg=zone, timeout=10000)
        if zone == 'trim':          # (the wall's top and the trims no face names: in the Body fold since stage M3b)
            page.evaluate("document.querySelector('#wallBox .zonefold').open = true")
        bmp.open_materials(page, lambda: page.locator(f'.lightbox:not([hidden]) .zonerow[data-zone="{zone}"] .zonechoose').click(), both=False)
        chosen[zone] = bmp.choose_card(page, wall, zone, lambda c, k=kinds: c['kind'] in k)
    rows = [r['zone'] for r in page.evaluate(bmp.ROWS)]
    per_face = [z for z in rows if z.startswith('A.') and 'trim' in z]
    if per_face:
        page.evaluate('id => viewer.select(id)', wall)
        # (a face's Trims line: its Choose… opens the picker in face mode, a material on that face's trims alone on its
        #  Materials side)
        bmp.open_materials(page, lambda: page.locator(
            f'#wallBox .trimsrow[data-zone="{per_face[0]}"] .trimseg button[data-trims="choose"]').click())
        chosen[per_face[0]] = bmp.choose_card(page, wall, per_face[0], lambda c: c['kind'] == 'trim')
    else:
        skip('saved-looks', 'per-face trims: this tree keeps one trims zone for the whole wall (set above)')
    key(page, 'Escape')
    return chosen


def save_look(page, wall, stamp):
    """Save as look… from the dressed wall: the window says what it keeps and leaves, names it, saves. Gives the
    listing's row."""
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_selector('#wallLookSave', state='visible', timeout=20000)
    page.locator('#wallLookSave').click()
    page.wait_for_selector('#lookDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => viewer.lookWindow.state()?.rows?.length", timeout=30000)
    st = page.evaluate('viewer.lookWindow.state()')
    assert st['mode'] == 'save' and st['title'] == 'Save as look', st
    rows = '\n'.join(st['rows'])
    assert 'Face 1' in rows and 'band' in rows and 'trims' in rows.lower(), st['rows']
    assert 'size' in st['refs'] or 'size' in rows, st                # (what it leaves to each wall, said)
    assert not st['warn'], st['warn']                                # (game materials alone: nothing to warn of)
    name = f'Smoke look {stamp}'
    page.locator('#lookName').fill(name)
    page.locator('#lookOk').click()
    page.wait_for_selector('#lookDialog', state='hidden', timeout=30000)
    listed = page.evaluate(LISTING)
    row = next(r for r in listed['looks'] if r['name'] == name)
    assert row['state'] == 'ok' and row['revision'] == 1, row
    return row, st['rows']


def open_yours(page, wall):
    """The wall's picker on its Looks side, its Yours group read."""
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_timeout(300)
    if page.locator('#wallLookChange').is_visible():
        page.locator('#wallLookChange').click()
    else:
        page.locator('#wallFaceA .facechoose').click()
        page.wait_for_function("() => viewer.lookPickerState()", timeout=60000)
        page.evaluate("viewer.pickerSide('looks')")
    page.wait_for_function("() => viewer.lookPickerState()?.cards?.some(c => c.saved)", timeout=60000)


def count_line(st):
    """The picker's count line read: (yours, the game's shown, all the game's), each as the cards are."""
    import re
    got = re.match(r'(?:(\d[\d,]*) of yours · )?(\d[\d,]*) of (\d[\d,]*) (faces of looks|looks)', st['status'])
    assert got, st['status']
    return tuple(int((g or '0').replace(',', '')) for g in got.groups()[:3])


def check_face_count(page, wall):
    """A face's Choose… with a saved look: the picker in face mode, Yours counted apart from the game's faces."""
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_timeout(300)
    page.locator('#wallFaceA .facechoose').click()
    page.wait_for_function("() => viewer.lookPickerState()", timeout=60000)
    page.evaluate("viewer.pickerSide('looks')")
    page.wait_for_function("() => viewer.lookPickerState()?.side === 'looks' && viewer.lookPickerState().cards.length > 600", timeout=60000)
    page.wait_for_function("() => viewer.lookPickerState().cards.some(c => c.saved)", timeout=30000)
    st = page.evaluate('viewer.lookPickerState()')
    mine, game, every = count_line(st)
    saved = [c for c in st['cards'] if c.get('saved')]
    assert mine == len(saved) and game == len(st['cards']) - len(saved) and game <= every, (
        st['status'], len(st['cards']), len(saved), st.get('chip'), [c for c in st['cards'][:3]])
    page.locator('.lookpicker button[aria-label="Close"]').click()
    page.wait_for_function("() => !viewer.lookPickerState()", timeout=10000)
    return st['status']


def give(page, wall, look, more=()):
    """The look given from `wall`'s picker under Yours (with `more` selected beside it): one undo step. Gives the new
    pieces' ids in the order of `wall` and `more`, matched by their own seeds."""
    open_yours(page, wall)
    for other in more:
        page.evaluate('id => viewer.select(id, true)', other)
    st = page.evaluate('viewer.lookPickerState()')
    saved = [c for c in st['cards'] if c.get('saved')]
    assert saved and st['chip'] is not None, st
    assert st['cards'].index(saved[0]) < next(k for k, c in enumerate(st['cards']) if not c.get('saved')), 'Yours comes first'
    # (the count line: yours counted apart, the game's looks or faces of looks shown of all of them)
    mine, game, every = count_line(st)
    assert mine == len(saved) and game == len(st['cards']) - len(saved) and game <= every, st['status']
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    olds = (wall, *more)
    seeds = [page.evaluate(GENERATED, w)['wall']['seed'] for w in olds]
    page.locator(f'.lookpicker .lookcard.savedlook[data-key="{next(c["key"] for c in saved if c["saved"] == look["id"])}"]').click()
    page.wait_for_function("d => viewer.gizmo.undoDepth() > d", arg=depth, timeout=60000)
    for pid in olds:
        page.wait_for_function(GONE, arg=pid, timeout=60000)
    picked = page.evaluate('viewer.gizmo.picks().ids')
    by_seed = {page.evaluate(GENERATED, n)['wall']['seed']: n for n in picked}
    news = [by_seed[s] for s in seeds]
    for pid in news:
        page.wait_for_function("id => viewer.wallMeshReady(id)", arg=pid, timeout=90000)
    page.wait_for_timeout(500)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1, 'one undo step'
    return news


def check_given(page, wall, before, dressed, look):
    """The wall now shows the look: the dressed wall's sides and materials, its own numbers kept."""
    now = page.evaluate(GENERATED, wall)
    assert own(now) == own(before), (own(now), own(before))
    for k in ('sides', 'materials', 'look'):
        assert now['wall'].get(k) == dressed['wall'].get(k), (k, now['wall'].get(k), dressed['wall'].get(k))
    assert page.evaluate("([id, row]) => viewer.savedLooks.list().then(a => viewer.savedLooks.here(a.looks.find(l => l.id === row.id), a.left))",
                         [wall, look]) >= 2
    return now


def check_one(page, second, dressed, look):
    """Given to the shorter second wall; undone (the wall as it was back); redone. Gives the new wall's id."""
    before = page.evaluate(GENERATED, second)
    new, = give(page, second, look)
    now = check_given(page, new, before, dressed, look)
    key(page, 'Control+z')
    page.wait_for_function(SHOWN, arg=[second, before], timeout=30000)
    assert page.evaluate(GONE, new)
    key(page, 'Control+y')
    page.wait_for_function(SHOWN, arg=[new, now], timeout=30000)
    assert page.evaluate(GONE, second)
    return new


def check_two(page, third, fourth, dressed, look):
    """Given to the third and fourth walls selected together: one undo step for both; undone together; redone."""
    befores = [page.evaluate(GENERATED, w) for w in (third, fourth)]
    news = give(page, third, look, more=(fourth,))
    nows = [check_given(page, w, b, dressed, look) for w, b in zip(news, befores)]
    key(page, 'Control+z')
    for w, b in zip((third, fourth), befores):
        page.wait_for_function(SHOWN, arg=[w, b], timeout=30000)
    key(page, 'Control+y')
    for w, n in zip(news, nows):
        page.wait_for_function(SHOWN, arg=[w, n], timeout=30000)
    return news


def assets_side(page):
    page.evaluate("() => viewer.showOpen('assets')")
    page.wait_for_selector('#openAssetDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => viewer.assetWindow.count !== null", timeout=30000)
    page.evaluate("() => viewer.assetWindow.setChip('looks')")
    page.wait_for_timeout(300)


def close_assets(page):
    page.locator('#openAssetClose').click()
    page.wait_for_selector('#openAssetDialog', state='hidden', timeout=10000)


def card(page, look):
    c = page.locator(f'#openAssetCards .card[data-id="look:{look["id"]}"]')
    c.wait_for(timeout=30000)
    return c


def check_card_and_rename(page, look, stamp):
    """The Looks chip's card, its In this map count; Rename through its acts, the walls keeping theirs."""
    assets_side(page)
    st = page.evaluate('viewer.assetWindow.state()')
    mine = next(c for c in st['cards'] if c['key'] == f'look:{look["id"]}')
    assert all(c['kind'] == 'look' for c in st['cards'] if c['key'] != '+import'), st['cards']
    page.evaluate("() => viewer.assetWindow.setChip('here')")
    page.wait_for_timeout(300)
    assert f'look:{look["id"]}' in {c['key'] for c in page.evaluate('viewer.assetWindow.state()')['cards']}, 'In this map'
    page.evaluate("() => viewer.assetWindow.setChip('looks')")
    page.wait_for_timeout(300)
    # The search tip describes the Looks scope.
    place = page.locator('#openAssetFilter').get_attribute('title')
    assert place.startswith('A look') and '.glb' not in place, place
    card(page, look).click()
    page.locator('#openAssetActs .fileactions summary').click()
    page.locator('#openAssetActs button', has_text='Rename').click()
    box = page.locator('#openAssetActs input.prefabrename')
    box.fill(f'Renamed look {stamp}')
    box.press('Enter')
    page.wait_for_function(f"() => fetch('/assets/looks.json', {{ cache: 'no-store' }}).then(r => r.json())"
                           f".then(a => a.looks.find(l => l.id === {look['id']!r})?.name === {f'Renamed look {stamp}'!r})", timeout=30000)
    return mine


def export_look(page, look, folder):
    """The look's card's Export: its bundle saved into `folder`."""
    card(page, look).click()
    with page.expect_download() as download:
        page.locator('#openAssetActs .fileactions summary').click()
        page.locator('#openAssetActs button', has_text='Export').click()
    bundle = folder / download.value.suggested_filename
    download.value.save_as(str(bundle))
    assert bundle.suffix == '.zip' and bundle.stat().st_size > 0, bundle
    return bundle


def delete_look(page, look):
    card(page, look).click()
    page.locator('#openAssetActs .fileactions summary').click()
    page.locator('#openAssetActs button', has_text='Delete').first.click()
    page.locator('#openAssetActs button', has_text='Delete it').click()
    page.wait_for_function(f"() => fetch('/assets/looks.json', {{ cache: 'no-store' }}).then(r => r.json())"
                           f".then(a => !a.looks.some(l => l.id === {look['id']!r}))", timeout=30000)


def check_open_and_restore(page, look, name):
    """The deleted look restored from the Deleted chip (its name and choices back), then its card's Open: the look
    opened read only, its name said, and closed again."""
    gone = next(d for d in page.evaluate("() => fetch('/assets/deleted.json', { cache: 'no-store' }).then(r => r.json()).then(a => a.deleted)")
                if d['id'] == look['id'])
    page.evaluate("() => viewer.assetWindow.setChip('deleted')")
    page.locator(f'#openAssetCards .card[data-id="{gone["entry"]}"]').click()
    page.locator('#openAssetActs button', has_text='Restore').click()
    page.wait_for_function(f"([id, name]) => fetch('/assets/looks.json', {{ cache: 'no-store' }}).then(r => r.json())"
                           f".then(a => a.looks.some(l => l.id === id && l.name === name && l.state === 'ok'))", arg=[look['id'], name], timeout=30000)
    back = next(r for r in page.evaluate(LISTING)['looks'] if r['id'] == look['id'])
    assert back['choices'] == look['choices'], (back['choices'], look['choices'])
    page.evaluate("() => viewer.assetWindow.setChip('looks')")
    page.wait_for_timeout(300)
    card(page, look).click()
    page.locator('#openAssetOk').click()
    page.wait_for_function("() => viewer.lookWindow.state()?.mode === 'open'", timeout=30000)
    shown = page.evaluate('viewer.lookWindow.state()')
    assert shown['title'] == f'Look · {name}' and shown['pictures'] == 2 and shown['rows'], shown
    page.locator('#lookDialogClose').click()
    page.wait_for_function("() => !viewer.lookWindow.isOpen", timeout=10000)
    return back


def second_library(ctx):
    """A second test server on --second-port with a scratch library of its own and the first one's cache, or None
    (skipped, with why)."""
    port = getattr(ctx.args, 'second_port', None)
    folder = Path(ctx.args.screenshot).parent if ctx.args.screenshot else None
    settings = folder / 'settings.json' if folder else None
    if not port or not settings or not settings.is_file():
        skip('saved-looks', 'the bundle imported into a second library: needs --second-port and the run\'s settings (--all gives both)')
        return None
    smoke = __import__('browser_smoke')
    cache = json.loads(settings.read_text(encoding='utf-8'))['cache']
    second = folder / f'second-looks-{time.strftime("%H%M%S")}'
    second.mkdir()
    proc, log = smoke.start_server(port, second, Path(cache))
    return port, proc, log, smoke


def check_import(ctx, bundle, look, renamed):
    """The bundle taken by a second, clean library through its Assets side's Import…: one new look, its choices the
    same."""
    started = second_library(ctx)
    if not started:
        return None
    port, proc, log, smoke = started
    from browser_assets import import_file
    errors, other = [], None
    try:
        other = open_viewer(ctx.browser, f'http://127.0.0.1:{port}/?map=URB_Bar', errors, expected=EXPECTED)
        assert not other.evaluate(LISTING)['looks'], 'the second library starts empty'
        assets_side(other)
        import_file(other, bundle)
        assert other.locator('#assetImportTitle').inner_text() == 'Import a bundle'
        rows = other.locator('#assetImportFound').inner_text()
        assert 'A new look' in rows, rows
        other.locator('#assetImportOk').click()
        other.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
        theirs = other.evaluate(LISTING)['looks']
        assert [(r['id'], r['name']) for r in theirs] == [(look['id'], renamed)], theirs
        assert theirs[0]['choices'] == look['choices'], 'the same choices'
        assert not errors, errors
        return dict(port=port, rows=rows.splitlines()[:2])
    finally:
        if other is not None:
            other.close()
        smoke.stop_server(proc, log, port)


def used_materials(path):
    """{component's path: [its slots' materials' names]} of the built map's fracturing components."""
    for folder in (HERE.parents[1] / 'bake', HERE.parents[1], HERE.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    from package import Package
    q = Package(str(path))
    out = {}
    for i in range(1, len(q.exports) + 1):
        if q.cls(i) != 'FracturedStaticMeshComponent':
            continue
        raw = q.effective(i, 'Materials')
        if raw:
            out[q.name(i)] = [q.name(m).split('.')[-1] if m else '' for m in q.refs(raw)]
    return out


def check_build(page, walls, chosen, stamp):
    """Where a game install is set: the project saved, built quick, and the built map read back: each of the `walls`
    made walls showing the look (the one it was saved from and those given it) a fracturing component holding the
    materials the look set."""
    game = page.evaluate("fetch('/setup.json?checks=0').then(r => r.ok ? r.json() : null).then(s => s?.game?.folder ?? null)")
    if not game:
        return skip('saved-looks', 'the quick Build read back: needs a test server given a game install')
    key(page, 'Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Smoke looks {stamp}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('() => viewer.project()?.revision >= 1 && !viewer.project().dirty', timeout=60000)
    pid = page.evaluate('viewer.project().id')
    from browser_models import wait_build
    from browser_breaking import read_back_path
    package = wait_build(page, pid, True, None, timeout=1200)
    report = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", pid)
    path = read_back_path(report)
    if path is None:
        return skip('saved-looks', f'the quick Build\'s package was not found to read back ({sorted(package)})')
    used = used_materials(path)
    names = {z: p.split('.')[-1] for z, p in chosen.items()}
    holding = {c: m for c, m in used.items() if set(names.values()) <= set(m)}
    # (the Build names its actors afresh: the dressed wall and the three given the look, each one fracturing component
    # holding the three materials the look set)
    assert len(holding) == walls, (names, holding, used)
    return dict(components=len(holding), slots=next(iter(holding.values())))


def check_saved_looks(ctx):
    errors = []
    if not ctx.args.projects:
        return skip('saved-looks', 'saves looks and a project: needs --projects', whole=True)
    page = open_viewer(ctx.browser, ctx.page.url, errors, expected=EXPECTED)
    out = {}
    try:
        offer = page.evaluate("() => fetch('/materials/offer.json', { method: 'POST', headers: { 'Content-Type': 'application/json' }, "
                              "body: JSON.stringify({ on: 'wall' }) }).then(r => r.ok ? r.json() : null).catch(() => null)")
        if not offer or not offer.get('rows'):
            return skip('saved-looks', 'the game\'s materials are not indexed or no install is set: the run gives the server the settings\' install',
                        whole=True)
        stamp = time.strftime('%H%M%S')
        # The source and third walls have different joined caps. The second and fourth have none.
        cap = dict(height=12, overhang=5, end=6)
        own_cap = dict(height=8.5, overhang=1.25, start=3)
        first, = bmp.paste(page, [dict(bmp.WALL, wall=dict(bmp.WALL['wall'], cap=cap))])
        short = dict(bmp.WALL, wall=dict(bmp.WALL['wall'], x1=192, seed=9, openings=[dict(x0=48, x1=144, z0=0, z1=200)]))
        second, = bmp.paste(page, [short], at=(0, 700, 400))
        third, fourth = bmp.paste(page, [dict(bmp.WALL, wall=dict(bmp.WALL['wall'], seed=11, cap=own_cap)),
                                         dict(bmp.WALL, wall=dict(bmp.WALL['wall'], x0=480, x1=672, seed=12))], at=(0, 1400, 400))
        key(page, 'Escape')
        out['dressed'] = chosen = dress(page, first)
        dressed = page.evaluate(GENERATED, first)
        look, out['keeps'] = save_look(page, first, stamp)
        assert dressed['wall']['cap'] == cap and 'cap' not in look['choices'], look['choices']
        assert page.evaluate(GENERATED, third)['wall']['cap'] == own_cap
        out['faceCount'] = check_face_count(page, first)
        assert look['choices'].get('sides') == dressed['wall'].get('sides'), (look['choices'], dressed)
        second = check_one(page, second, dressed, look)
        third, fourth = check_two(page, third, fourth, dressed, look)
        key(page, 'Escape')
        walls = {w: page.evaluate(GENERATED, w) for w in (first, second, third, fourth)}
        check_card_and_rename(page, look, stamp)
        folder = Path(ctx.args.screenshot).parent if ctx.args.screenshot else Path(__import__('tempfile').mkdtemp(prefix='looks-'))
        bundle = export_look(page, look, folder)
        delete_look(page, look)
        # (restored from Deleted, then opened read only from its card: the window closes the Open window)
        check_open_and_restore(page, look, f'Renamed look {stamp}')
        for w, g in walls.items():
            assert page.evaluate(GENERATED, w) == g, f'a wall changed with its look renamed or deleted: {w}'
        out['imported'] = check_import(ctx, bundle, look, f'Renamed look {stamp}')
        out['build'] = check_build(page, len(walls), chosen, stamp)
        out['look'] = look['id']
        assert not errors, errors
    finally:
        page.close()
    return out
