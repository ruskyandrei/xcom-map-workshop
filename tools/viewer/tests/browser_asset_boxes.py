"""A model's own collision boxes in the asset view (browser_smoke.py --only asset-boxes; the asset library's stage C1).
A copy of the run's fixture model (browser_models.FIXTURE) made through the page's routes is opened in the asset view;
its Collision fold's My boxes chosen, Add box puts a box a tile across at its middle, picked, in the Collision view;
the box moved by the view's gizmo with Snap off (as dragged, nothing rounded) and Snap on (its steps), turned by the
ring (any angle with Snap off, the step with it on) and by ] a quarter, sized by a white handle on a face (the opposite
face staying), its numbers typed (as typed with Snap off), a copy dragged off with Shift, Ctrl+C and Ctrl+V, Delete,
undone and redone; a click on nothing lets go, a click on a box picks it. The forecast of the tiles follows the boxes
before any save; saved, the record keeps them and opened again draws them. Start from… the filled boxes gives boxes
of the user's own, one undo step. Where a game install is set: placed on the Bar, the project saved and built quick,
and the built map's mesh read back (its body setup's boxes those of the record, a turned one a hull).

The run's server holds the fixture model in its scratch assets folder (ALL_RUNS: assets=True); a server without it
skips the check. Every model it makes is named after the run, so it runs again on the same server."""
import sys
import time
from pathlib import Path

from browser_common import open_viewer, set_snap, skip, type_project_name
from browser_walls import key

HERE = Path(__file__).resolve().parent


def info(page):
    return page.evaluate('() => viewer.assetView.info().boxes')


def drag(page, at, dx, dy, shift=False):
    x, y = at
    page.mouse.move(x, y); page.wait_for_timeout(150)
    if shift:
        page.keyboard.down('Shift')
    page.mouse.down(); page.mouse.move(x + dx, y + dy, steps=8); page.mouse.up()
    if shift:
        page.keyboard.up('Shift')
    page.wait_for_timeout(250)


def make_model(page, fixture, stamp):
    name = f'Own boxes crate {stamp}'
    aid = page.evaluate("""([fixture, name]) => fetch(`/assets/models/${fixture}/duplicate`, { method: 'POST',
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) }).then(r => r.json()).then(j => j.id)""", [fixture, name])
    return aid, name


def record_of(page, aid):
    return page.evaluate("id => fetch(`/assets/models/${id}.json`, { cache: 'no-store' }).then(r => r.json())", aid)


def open_model(page, aid):
    page.evaluate(f"() => viewer.assetView.open({aid!r})")
    page.wait_for_function(f"() => viewer.assetView.info()?.id === {aid!r}", timeout=60000)


def collision_fold(page):
    panel = page.locator('#assetPanel')
    if panel.get_attribute('data-mode') != 'Collision':
        panel.locator('button', has_text='Show collision').click()
    return panel.locator('.modebody')


def tiles_counts(page):
    return page.evaluate('() => viewer.assetView.info().tiles?.counts ?? null')


def check_edits(page):
    """Added, moved Snap off and on, turned, sized, typed, copied and deleted, undone and redone, picked and let go."""
    fold = collision_fold(page)
    fold.locator('[aria-label="Collision mode"]').select_option('own')
    page.wait_for_function("() => viewer.assetView.info().edit.collision.mode === 'own'", timeout=10000)
    assert 'No boxes yet' in collision_fold(page).inner_text()
    collision_fold(page).locator('button', has_text='Add box').click()
    page.wait_for_function("() => { const b = viewer.assetView.info().boxes; return b.on && b.count === 1 && b.picked === 0 && b.drawn === 1; }", timeout=15000)
    box = info(page)['boxes'][0]
    assert box['size'] == [96, 96, 96], box
    page.wait_for_function("() => document.querySelector('#dragHint').textContent.includes('box 1')", timeout=10000)
    # moved by the gizmo with Snap off: as dragged, nothing rounded
    set_snap(page, 'off')
    key(page, 'g')
    at = page.evaluate('() => viewer.assetView.boxes.gizmoPoint()')
    assert at, 'the box\'s gizmo is up'
    drag(page, at, 43, 7)
    moved = info(page)['boxes'][0]['centre']
    delta = [b - a for a, b in zip(box['centre'], moved)]
    assert any(abs(d) > 1 for d in delta) and any(abs(d - round(d)) > 1e-6 for d in delta), delta
    # with Snap on: in its steps across (fine: 24 units, at size one)
    set_snap(page, 'fine')
    drag(page, page.evaluate('() => viewer.assetView.boxes.gizmoPoint()'), -160, 24)
    stepped = info(page)['boxes'][0]['centre']
    delta = [b - a for a, b in zip(moved, stepped)]
    assert any(abs(d) > 1 for d in delta) and all(abs(d / 24 - round(d / 24)) < 1e-6 for d in delta), delta
    key(page, 'Control+z')
    page.wait_for_function("was => viewer.assetView.info().boxes.boxes[0].centre.every((v, i) => Math.abs(v - was[i]) < 1e-9)", arg=moved, timeout=10000)
    key(page, 'Control+y')
    page.wait_for_function("was => viewer.assetView.info().boxes.boxes[0].centre.every((v, i) => Math.abs(v - was[i]) < 1e-9)", arg=stepped, timeout=10000)
    # turned by the ring: any angle with Snap off, by the step with it on; ] a quarter
    set_snap(page, 'off')
    key(page, 'r')
    page.wait_for_function("() => viewer.assetView.info().boxes.mode === 'rotate'", timeout=10000)
    ring = page.evaluate('() => viewer.assetView.boxes.ringPoint()')
    assert ring, 'the ring is up'
    drag(page, ring, 37, 4)
    turn = info(page)['boxes'][0].get('turn', 0)
    assert turn and abs(turn - round(turn)) > 1e-6, turn
    set_snap(page, 'fine')
    drag(page, page.evaluate('() => viewer.assetView.boxes.ringPoint()'), 60, 0)
    turned = info(page)['boxes'][0].get('turn', 0)
    step = (turned - turn) % 360
    assert turned != turn and min(step % 15, 15 - step % 15) < 1e-6, (turn, turned)
    key(page, ']')
    page.wait_for_function("t => Math.abs(((viewer.assetView.info().boxes.boxes[0].turn ?? 0) - t - 90 + 540) % 360 - 180) < 1e-6", arg=turned, timeout=10000)
    key(page, 'Control+z')
    # sized by a white handle on its +x face, the opposite face staying (Snap off: as dragged)
    set_snap(page, 'off')
    key(page, 'h')
    page.wait_for_function("() => viewer.assetView.info().boxes.sizing", timeout=10000)
    before = info(page)['boxes'][0]
    at = page.evaluate("() => viewer.assetView.boxes.handlePoint('z+')")
    assert at, 'the top face\'s handle is in sight'
    drag(page, at, 0, -23)
    after = info(page)['boxes'][0]
    assert after['size'][2] != before['size'][2] and abs(after['size'][2] - round(after['size'][2])) > 1e-6, after
    low = lambda b: b['centre'][2] - b['size'][2] / 2
    assert abs(low(after) - low(before)) < 1e-6, (before, after)
    # its numbers typed: Snap off as typed
    key(page, 'v')
    fold = collision_fold(page)
    width = fold.locator('input[aria-label="Box 1 width"]')
    # Hold the width's tile forecast until the next number has been typed. The response must not
    # replace the focused field, even though it refreshes the panel's collision summary.
    pending = []
    route = '**/assets/models/*/collision.json'
    page.route(route, lambda request: pending.append(request), times=1)
    width.fill('41.25'); width.press('Enter')
    page.wait_for_function("() => Math.abs(viewer.assetView.info().boxes.boxes[0].size[0] - 41.25) < 1e-9", timeout=10000)
    t = fold.locator('input[aria-label="Box 1 turn about the up axis"]')
    t.fill('12.5')
    assert len(pending) == 1, 'the width edit requested a forecast'
    pending[0].continue_()
    page.wait_for_function("() => viewer.assetView.info().tiles?.filled > 0", timeout=60000)
    assert t.evaluate("el => el === document.activeElement && el.value === '12.5'"), 'a late forecast lost the typed turn'
    t.press('Enter')
    page.wait_for_function("() => viewer.assetView.info().boxes.boxes[0].turn === 12.5", timeout=10000)
    # the forecast of the tiles follows the boxes before any save
    page.wait_for_function("() => viewer.assetView.info().tiles?.filled > 0", timeout=60000)
    # a copy dragged off with Shift: the original stays, the copy picked; Ctrl+C and Ctrl+V; Delete; undone
    key(page, 'g')
    drag(page, page.evaluate('() => viewer.assetView.boxes.gizmoPoint()'), 70, 0, shift=True)
    page.wait_for_function("() => { const b = viewer.assetView.info().boxes; return b.count === 2 && b.picked === 1; }", timeout=10000)
    key(page, 'Control+c')
    key(page, 'Control+v')
    page.wait_for_function("() => viewer.assetView.info().boxes.count === 3", timeout=10000)
    key(page, 'Delete')
    page.wait_for_function("() => { const b = viewer.assetView.info().boxes; return b.count === 2 && b.picked === null; }", timeout=10000)
    key(page, 'Control+z')
    page.wait_for_function("() => viewer.assetView.info().boxes.count === 3", timeout=10000)
    key(page, 'Control+z')
    page.wait_for_function("() => viewer.assetView.info().boxes.count === 2", timeout=10000)
    # a click on nothing lets go; a click on a box picks it
    canvas = page.locator('#viewport > canvas').bounding_box()
    page.mouse.click(canvas['x'] + 30, canvas['y'] + canvas['height'] - 30)
    page.wait_for_function("() => viewer.assetView.info().boxes.picked === null", timeout=10000)
    at = page.evaluate('() => viewer.assetView.boxes.boxPoint(0)')
    page.mouse.click(*at)
    page.wait_for_function("() => viewer.assetView.info().boxes.picked !== null", timeout=10000)
    key(page, 'Escape')
    page.wait_for_function("() => viewer.assetView.info().boxes.picked === null", timeout=10000)
    return info(page)['boxes']


def check_saved(page, aid, boxes):
    key(page, 'Control+s')
    page.wait_for_function("() => !viewer.assetView.info().dirty", timeout=30000)
    record = record_of(page, aid)
    assert record['collision']['mode'] == 'own' and record['collision']['boxes'] == boxes, (record['collision'], boxes)
    assert len(record['collision']['solids']) == 2
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    open_model(page, aid)
    key(page, 'Shift+O')
    page.wait_for_function("() => { const b = viewer.assetView.info().boxes; return b.on && b.drawn === 2; }", timeout=30000)
    # Start from… the filled boxes: boxes of the user's own in their place, one undo step
    fold = collision_fold(page)
    fold.locator('button', has_text='Start from').click()
    fold.locator('button', has_text='Filled boxes of').click()
    page.wait_for_function("() => viewer.assetView.info().boxes.count === 1", timeout=30000)
    key(page, 'Control+z')
    page.wait_for_function("() => viewer.assetView.info().boxes.count === 2", timeout=10000)
    assert not page.evaluate('() => viewer.assetView.info().dirty')
    key(page, 'Shift+N')
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    return record


def check_build(page, aid, name, record, stamp):
    """Where a game install is set: placed, saved, built quick, and its mesh's body setup read back."""
    sys.path.insert(0, str(HERE.parent))
    from settings import load_settings
    if not load_settings().get('game'):
        return skip('asset-boxes', 'the quick Build read back: needs a game install in the settings')
    from browser_breaking import place, read_back_path
    place(page, name, (0.5, 0.55))
    key(page, 'Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Smoke own boxes {stamp}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('() => viewer.project()?.revision === 1 && !viewer.project().dirty', timeout=60000)
    pid = page.evaluate('viewer.project().id')
    from browser_models import wait_build
    wait_build(page, pid, True, None, timeout=1200)
    path = read_back_path(page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", pid))
    if path is None:
        return skip('asset-boxes', 'the quick Build\'s package was not found to read back')
    for folder in (HERE.parents[1] / 'bake', HERE.parents[1], HERE.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import paths  # noqa: F401
    import made_model
    import model_collision
    import tile_world
    from package import Package
    q = Package(str(path))
    stem = made_model.mesh_name(aid, 'x').rsplit('_', 1)[0]
    meshes = [i + 1 for i in range(len(q.exports)) if q.cls(i + 1) == 'StaticMesh' and q.name(i + 1).split('.')[-1].startswith(stem + '_')]
    assert len(meshes) == 1, len(meshes)
    solids = tile_world.MeshCollision(q, meshes[0]).solids
    want = model_collision.own_boxes(record['collision']['boxes'], record['size'], record['pivot'])
    assert len(solids) == len(want), (len(solids), want)
    # (each a convex element of its eight corners, as the Build writes every box; a turned one turned)
    assert all(len(v) == 8 for v, *_ in solids), [len(v) for v, *_ in solids]


def check_asset_boxes(ctx):
    errors = []
    if not ctx.args.projects:
        return skip('asset-boxes', 'saves a model and a project: needs --projects', whole=True)
    from browser_models import FIXTURE
    from browser_assets import listing
    page = open_viewer(ctx.browser, ctx.page.url, errors)
    try:
        if not any(r['id'] == FIXTURE for r in listing(page)['models']):
            return skip('asset-boxes', f'the fixture model {FIXTURE}: the run puts it in the server\'s scratch assets folder', whole=True)
        stamp = time.strftime('%H%M%S')
        aid, name = make_model(page, FIXTURE, stamp)
        open_model(page, aid)
        boxes = check_edits(page)
        record = check_saved(page, aid, boxes)
        check_build(page, aid, name, record, stamp)
        assert not errors, errors
    finally:
        page.close()
