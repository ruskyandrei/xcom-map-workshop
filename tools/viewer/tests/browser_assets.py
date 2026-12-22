"""The user's asset library in the editor (browser_smoke.py --only assets; the asset library plan, stage L2a, its second
part): on the Bar, the Open window's Assets side on an empty library; a generated .glb imported through Import… and the
Import a model window, what was found listed, imported; the card opened in the asset view (the header's Model, the map
put aside), its size changed by a white handle and its pivot by the view gizmo with Snap off (nothing rounded), one
undo step each, leaving the page asked first while it is changed (KB-190), saved as revision 2. Opened from its card on
a page with no map (one the server lacks): the Assets side stays and says how to go on; on the Bar with its layout held
back: the open waits for the map, saying so, then opens it (KB-193). Then Place: the map back and the model on the
pointer, placed with a click. Where an install is set: the project saved, Build options showing the forecast of what
the model adds, a quick Build whose window shows the measured box. The placed model's asset set to break at 22 hit
points and to block no walking, then to no collision, each saved in the asset view: the placement's Durability, Flags
and Model section follow, and it collides no more (KB-188). A rigged file refused with its remedy, leaving the library
as it was; the model deleted from its card and restored, its placement drawn as a missing box meanwhile and in its mesh
again after (KB-187). A large generated file sent with the network held back: its progress shown and moving, Cancel
closing the window and leaving nothing in the server's uploads or its library; a file dropped on the Assets side opening
the Import a model window with what was found, cancelled, nothing kept.

Then the life of a model after its import and passing it on (stage L2b): a model of two slots placed, then reimported
from its card with one slot, the preview saying the slot kept and the slot gone before Reimport saves its next revision,
its placement then drawn in the new file's mesh (KB-187); the Tiles
view (Shift+I) drawn, drawn again for another collision mode and for a quarter turn (R); the model exported from its
card as a bundle and imported into a second scratch library on a second test server (--second-port, which --all gives:
the other port of its pair), then imported again there after that library changed the model and placed, unsaved, a
cart that leaves it as its wreck: Replace's note counts that placement in what is open (KB-195), and the conflict is
kept as both. A material replacement counts placements through model and wreck slots (KB-207) and repaints them.

Its run's server starts with an empty scratch assets folder (never the owner's): a server whose library is not empty
skips the empty side's part.

check_asset_light (browser_smoke.py --only asset-light; stage L3b) opens the fixture model (browser_models.FIXTURE)
in the asset view: the Source look drawn from its file and Compare's divider dragged; Game camera's pose and its turn;
the Lightmap view at two densities; the stage's sun turned by each ring of its gizmo and the test light moved by its
own, Snap off (nothing rounded) and Snap on (the angular step). Where an install is set: a Bake preview run to its end
(the model lit by it, the Tiles view reading its build's tiles), made stale by a size change and current again on
undo; one cancelled while it builds; and one left behind by opening another model before its answer (cancelled, and
lighting nothing). Then the Game look's live light (F-630, KB-123): a plain box imported with no material, under the
stage's sun behind the battle camera, its faces read back from the frame from turns 0 and 2: each face the sun strikes
the same from both, well above a shaded face, near the Neutral look's, and where an install is set near a Bake
preview's."""
import base64
import math
import struct
import sys
import tempfile
import time
from pathlib import Path

from browser_common import open_viewer, set_snap, skip, type_project_name
from browser_walls import key

HERE = Path(__file__).resolve().parent
NAME = 'Smoke barrel'
# (a model saved elsewhere is answered 409; a refused upload 422: the check's own doing)
EXPECTED = (409, 422)


def slotted(names, size=(1.0, 1.0, 1.0)):
    """A .glb of one box a material, each material named (generated)."""
    sys.path.insert(0, str(HERE.parents[1] / 'tests'))
    import shared_fixtures as sf
    g = sf.Glb()
    roots = []
    for k, name in enumerate(names):
        pos, nrm, uv, idx = sf.box_arrays(size)
        roots.append(g.node(g.mesh(pos, idx, nrm, uv, g.material(name)), name='Part%d' % k, translation=[k * 1.5, 0, 0]))
    g.scene(roots)
    return g.data()


def fixtures(folder):
    """A box model and a rigged one, generated as .glb files into `folder`."""
    sys.path.insert(0, str(HERE.parents[1] / 'tests'))
    import shared_fixtures as sf
    good, bad = folder / 'smoke-barrel.glb', folder / 'smoke-rigged.glb'
    good.write_bytes(sf.box_model(size=(1.0, 1.0, 1.2)))
    bad.write_bytes(sf.rigged_model())
    return good, bad


def large_file(folder, megabytes=64):
    """A large .glb (a glTF container whose binary chunk is `megabytes` MiB of filler) in `folder`: sent for its
    progress and its Cancel, never read as a model."""
    size = megabytes << 20
    head = b'{"asset":{"version":"2.0"},"buffers":[{"byteLength":%d}]}' % size
    head += b' ' * (-len(head) % 4)
    path = folder / 'smoke-large.glb'
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(head) + 8 + size))
        f.write(struct.pack('<I4s', len(head), b'JSON') + head)
        f.write(struct.pack('<I4s', size, b'BIN\0'))
        block = bytes(range(256)) * 4096
        for _ in range(megabytes):
            f.write(block)
    return path


def listing(page):
    return page.evaluate("() => fetch('/assets/models.json', { cache: 'no-store' }).then(r => r.json())")


def assets_side(page):
    page.evaluate("() => viewer.showOpen('assets')")
    page.wait_for_selector('#openAssetDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => viewer.assetWindow.count !== null", timeout=30000)


def import_file(page, path):
    """The file chosen through the Assets side's Import… (the window's file box): the Import a model window opened and
    its check finished."""
    with page.expect_file_chooser() as chooser:
        page.locator('#openAssetImport').click()
    chooser.value.set_files(str(path))
    page.wait_for_selector('#assetImportDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => !document.querySelector('#assetImportFound').hidden || !document.querySelector('#assetImportRefused').hidden",
                           timeout=120000)


def check_import(page, good):
    assets_side(page)
    if not listing(page)['models']:
        assert page.evaluate('viewer.assetWindow.count') == 0
        assert 'No assets yet' in page.locator('#openAssetCards').inner_text()
    else:
        skip('assets', 'the empty Assets side: the server\'s library is not empty')
    ids = [m['id'] for m in listing(page)['models']]
    before = len(ids)
    import_file(page, good)
    page.locator('#assetImportFound details summary').click()
    found = page.locator('#assetImportFound').inner_text()
    for row in ('Size', 'Triangles', 'Materials', 'Collision', 'Light'):
        assert row in found, (row, found)
    page.locator('#assetImportName').fill(NAME)
    page.locator('#assetImportOk').click()
    page.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
    models = listing(page)['models']
    assert len(models) == before + 1
    [aid] = {m['id'] for m in models} - set(ids)
    page.wait_for_selector(f'#openAssetCards .card[data-id="{aid}"]', timeout=60000)
    return aid


# whether the page asks before it is left (a reload, a tab closed): its unload checks given the browser's event
LEAVE = "() => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; }"


def check_view(page, aid):
    """The card opened in the asset view; size by a handle and pivot by the gizmo (Snap off); leaving the page with it
    changed asked first; saved."""
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').dblclick()
    page.wait_for_function('() => viewer.assetView.isOpen', timeout=60000)
    assert page.locator('#assetTitle').inner_text().startswith(NAME)
    assert page.locator('#mapButton').is_hidden() and page.locator('#assetPanel').is_visible()
    set_snap(page, 'off')
    first = page.evaluate('() => viewer.assetView.info()')
    assert first['id'] == aid and first['revision'] == 1 and not first['dirty']
    # the size: the top handle dragged up
    key(page, 'h')
    page.wait_for_function("() => viewer.assetView.info().mode === 'size'")
    x, y = page.evaluate("() => viewer.assetView.handlePoint('z')")
    page.mouse.move(x, y); page.wait_for_timeout(150)
    page.mouse.down(); page.mouse.move(x, y - 37, steps=8)
    said = page.locator('#dragHint').inner_text()
    assert 'smoothly' in said and 'about its pivot' in said, said        # (Snap off: by no step)
    page.mouse.up()
    sized = page.evaluate('() => viewer.assetView.info()')
    assert sized['dirty'] and sized['edit']['size'] > 1, sized
    # the pivot: the model dragged on it by the gizmo's middle
    key(page, 'g')
    x, y = page.evaluate('() => viewer.assetView.gizmoPoint()')
    page.mouse.move(x, y); page.wait_for_timeout(150)
    page.mouse.down(); page.mouse.move(x + 50, y + 4, steps=8); page.mouse.up()
    moved = page.evaluate('() => viewer.assetView.info()')
    assert moved['edit']['pivot'] != sized['edit']['pivot'], moved
    # one undo step each, and back
    key(page, 'Control+z')
    assert page.evaluate('() => viewer.assetView.info().edit.pivot') == sized['edit']['pivot']
    key(page, 'Control+y')
    assert page.evaluate('() => viewer.assetView.info().edit.pivot') == moved['edit']['pivot']
    # the Collision view: its row in the Views list, its solids drawn
    key(page, 'Shift+O')
    on = page.evaluate('() => viewer.assetView.info()')
    assert on['collision'] and on['solids'] >= 1, on
    key(page, 'Shift+N')
    # leaving the page with the model's edit not saved, over a map with none: asked first (KB-190)
    assert not page.evaluate('() => viewer.changes().total'), 'the map has no changes of its own'
    assert page.evaluate(LEAVE), 'a reload or a tab closed with the model changed is asked first'
    key(page, 'Control+s')
    page.wait_for_function('() => viewer.assetView.info()?.revision === 2 && !viewer.assetView.info().dirty', timeout=60000)
    assert not page.evaluate(LEAVE), 'saved: nothing to ask'
    saved = page.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert saved['size'] == moved['edit']['size'] and saved['pivot'] == moved['edit']['pivot'], (saved['size'], saved['pivot'])


def check_before_a_map(ctx, aid):
    """KB-193: a model opened from its card on a page that has no map open. On a map the server lacks (Choose a base map)
    the card's Open keeps the Assets side open and says how to go on, nothing broken, never an empty view; on the Bar
    while its layout is held back, the open waits for the map and says so, then opens the model."""
    base = ctx.page.url.split('?')[0]
    errors = []
    page = ctx.browser.new_page(viewport=dict(width=1600, height=1000), device_scale_factor=1)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'status of 404' not in m.text else None)
    try:
        page.goto(base + '?map=SmokeNoSuchMap')
        page.wait_for_selector('#mapForm:not([hidden])', timeout=60000)
        page.locator('#mapForm .opensides button[data-side="assets"]').click()
        page.wait_for_selector(f'#openAssetCards .card[data-id="{aid}"]', timeout=60000)
        page.locator(f'#openAssetCards .card[data-id="{aid}"]').dblclick()
        page.wait_for_timeout(1500)
        state = page.evaluate("""() => ({ open: !document.querySelector('#openAssetDialog').hidden, note: document.querySelector('#openAssetNote').hidden ? ''
          : document.querySelector('#openAssetNote').textContent, model: document.body.classList.contains('assetmode') })""")
        assert not errors, errors
        assert state['open'] and not state['model'] and 'map' in state['note'] and 'Maps side' in state['note'], state
    finally:
        page.close()
    # the Bar opening, its layout held back: the open waits for it, saying so, then the model opens
    errors.clear()
    page = ctx.browser.new_page(viewport=dict(width=1600, height=1000), device_scale_factor=1)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'status of 404' not in m.text else None)
    held = []
    page.route('**/cache/URB_Bar/scene.json', lambda route: held.append(route))
    try:
        page.goto(base + '?map=URB_Bar')
        page.wait_for_function('() => !!document.querySelector("#openAssets")', timeout=60000)
        end = time.time() + 60
        while not held and time.time() < end:
            page.wait_for_timeout(200)
        assert held, 'the layout asked for'
        page.evaluate("() => document.querySelector('#openAssets').click()")
        page.wait_for_selector(f'#openAssetCards .card[data-id="{aid}"]', timeout=60000)
        page.locator(f'#openAssetCards .card[data-id="{aid}"]').dblclick()
        page.wait_for_function("() => /once .* has opened/.test(document.querySelector('#dragHint').textContent)", timeout=20000)
        assert not page.evaluate("() => document.body.classList.contains('assetmode')")
        held[0].continue_()
        page.wait_for_function(f"() => window.viewer && document.querySelector('#loading').hidden && viewer.assetView.info()?.id === {aid!r}",
                               timeout=180000)
        assert page.locator('#assetPanel').is_visible()
        assert not errors, errors
    finally:
        page.close()


def check_place(page, aid):
    """Place: the map back as it was, the model on the pointer, a click places it."""
    page.locator('#assetPanel button', has_text='Place').click()
    page.wait_for_function('() => !viewer.assetView.isOpen && viewer.placing()?.fromList', timeout=60000)
    assert page.locator('#mapButton').is_visible()
    box = page.locator('#viewport > canvas').bounding_box()
    page.mouse.move(box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.5); page.wait_for_timeout(200)
    page.mouse.click(box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.5)
    page.wait_for_function(f"""() => [...viewer.roots.values()].some(r => !r.userData.deleted
      && r.userData.source.added?.generated?.model?.asset === {aid!r})""", timeout=60000)
    key(page, 'Escape')


def check_build(page):
    """Where an install is set: the project saved, the forecast in Build options, a quick Build's measured box."""
    sys.path.insert(0, str(HERE.parent))
    from settings import load_settings
    if not load_settings().get('game'):
        return skip('assets', 'the Build of what the model adds: needs a game install in the settings')
    key(page, 'Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Smoke assets {int(time.time())}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('() => viewer.project()?.revision === 1 && !viewer.project().dirty', timeout=60000)
    key(page, 'Control+b')
    page.wait_for_selector('#buildWeight:not([hidden])', timeout=120000)
    page.locator('#buildWeight summary').click()
    forecast = page.locator('#buildWeight').inner_text()
    assert 'a forecast' in forecast.lower() and NAME in forecast and '≈' in forecast, forecast
    page.locator('#buildWeight summary').click()
    page.locator('#buildOptionsOk').click()
    page.wait_for_selector('#buildClose:not([hidden])', timeout=900000)
    page.locator('#buildResultWeight summary').click()
    measured = page.locator('#buildResultWeight').inner_text()
    assert 'Estimated' in measured and NAME in measured and 'of map file' in measured, measured
    page.locator('#buildResultWeight [data-rank=disk]').click()
    assert 'MB' in page.locator('#buildResultWeight .weightrank').first.inner_text()
    page.locator('#buildClose').click()
    # Build options again: the forecast asked of the document as the Build reads it (its records' own ids, the map),
    # so the unchanged placement's light is the build's just made (KB-194)
    with page.expect_response(lambda r: r.url.endswith('/assets/weight') and r.request.method == 'POST', timeout=120000) as answer:
        key(page, 'Control+b')
    sent, box = answer.value.request.post_data_json, answer.value.json()
    record = next(r for r in page.evaluate('() => viewer.editState().added') if r.get('generated', {}).get('kind') == 'model')
    assert [r['id'] for r in sent['document']['added'] if r['generated']['kind'] == 'model'] == [record['id']], sent
    assert sent['document'].get('source') == dict(map='URB_Bar'), sent['document'].get('source')
    assert box['light']['known'] == 1 and box['light']['left'] == 0, box['light']
    page.wait_for_selector('#buildWeight:not([hidden])', timeout=120000)
    page.locator('#buildOptionsCancel').click()
    page.wait_for_selector('#buildOptions', state='hidden', timeout=20000)


# the placement of a model on the map (its piece's id), and what it is drawn as and what its panels say of it
PLACED = """aid => [...viewer.roots.values()].find(r => !r.userData.deleted && r.userData.source.added?.generated?.model?.asset === aid)
  ?.userData.source.id ?? null"""
PLACEMENT = """id => { const o = viewer.roots.get(id).userData.source;
  return { mesh: o.mesh, box: Boolean(viewer.roots.get(id).userData.modelBox), missing: Boolean(o.model?.missing), ready: viewer.modelMeshReady(id),
           breaks: o.model?.breaks ?? null, collision: o.model?.collision?.mode ?? null, collides: o.collides,
           hp: document.querySelector('#durabilityMode option')?.textContent ?? null, durability: document.querySelector('#durabilityNote')?.textContent ?? '',
           words: document.querySelector('#modelBreak')?.hidden ? '' : document.querySelector('#modelBreak')?.textContent ?? '',
           flags: Object.fromEntries([...document.querySelectorAll('#flagsRows .flagrow')].map(l => [l.dataset.name, l.querySelector('input').checked])) }; }"""


def placement(page, pid):
    """The placement `pid` picked, its Flags group open: PLACEMENT's look at it."""
    page.evaluate('id => viewer.select(id)', pid)
    page.evaluate("document.getElementById('flagsBox').open = true")
    page.wait_for_function("() => document.querySelectorAll('#flagsRows .flagrow').length > 0", timeout=20000)
    return page.evaluate(PLACEMENT, pid)


def check_saved_follows(page, aid):
    """KB-188: the placed model's asset set to break at 22 hit points and to block no walking, saved in the asset view;
    back on the map the placement's Durability, Flags and Model section say so, as a reopened project would; then its
    collision set to None and saved: the placement collides no more."""
    pid = page.evaluate(PLACED, aid)
    assert pid, 'the model placed on the map'
    before = placement(page, pid)
    assert before['breaks'] is None and before['flags'].get('Blocks walking') is True and before['collides'], before
    open_model(page, aid)
    page.locator('#assetPanel summary', has_text='Breaking').click()
    page.locator('#assetPanel select.breakleft').select_option('nothing')
    page.wait_for_function("() => viewer.assetView.info().breaking.breaks?.hitPoints > 0", timeout=20000)
    hp = page.locator('#assetPanel .hpinput')
    hp.fill('22'); hp.press('Enter')
    page.wait_for_function("() => viewer.assetView.info().breaking.breaks.hitPoints === 22", timeout=10000)
    page.locator('#assetPanel summary', has_text='Flags').click()
    page.locator('#assetPanel label.check', has_text='blocks walking').locator('input').uncheck()
    page.wait_for_function("() => viewer.assetView.info().edit.flags?.walking === false", timeout=10000)
    revision = asset_info(page)['revision']
    key(page, 'Control+s')
    page.wait_for_function(f"() => viewer.assetView.info()?.revision === {revision + 1} && !viewer.assetView.info().dirty", timeout=60000)
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    page.wait_for_function('id => viewer.modelMeshReady(id)', arg=pid, timeout=60000)
    after = placement(page, pid)
    assert after['breaks'] == dict(hitPoints=22), after
    assert after['hp'] == 'Default (22 HP)' and 'Breaks at 22 HP' in after['words'], after
    assert after['flags'].get('Blocks walking') is False, after
    # its collision None, saved: the placement collides no more
    open_model(page, aid)
    page.locator('#assetPanel button', has_text='Show collision').click()
    page.locator('#assetPanel [aria-label="Collision mode"]').select_option('none')
    page.wait_for_function("() => viewer.assetView.info().edit.collision.mode === 'none'", timeout=10000)
    key(page, 'Control+s')
    page.wait_for_function(f"() => viewer.assetView.info()?.revision === {revision + 2} && !viewer.assetView.info().dirty", timeout=60000)
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    page.wait_for_function('id => viewer.modelMeshReady(id)', arg=pid, timeout=60000)
    none = placement(page, pid)
    assert none['collision'] == 'none' and none['collides'] is False, none
    key(page, 'Escape')


def check_refused_and_restore(page, bad, aid, errors):
    """A rigged file refused with its remedy, the library as it was; the model deleted from its card and restored, its
    placement drawn as a missing box meanwhile and in its mesh again after (KB-187). `errors`: the page's, from which
    the one 404 of the deleted model's record, read again for its placement, is the check's own doing."""
    pid = page.evaluate(PLACED, aid)
    assert pid, 'the model placed on the map'
    drawn = page.evaluate(PLACEMENT, pid)
    assert drawn['ready'] and not drawn['box'], drawn
    assets_side(page)
    before = listing(page)['models']
    import_file(page, bad)
    said = page.locator('#assetImportRefused').inner_text()
    assert 'Choose another file' in said and 'How to export from Blender' in said, said
    assert page.locator('#assetImportOk').is_hidden()
    page.locator('#assetImportCancel').click()
    page.wait_for_selector('#assetImportDialog', state='hidden')
    assert [m['id'] for m in listing(page)['models']] == [m['id'] for m in before]
    # deleted from its card, under Deleted, restored
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').click()
    seen = len(errors)
    page.locator('#openAssetActs .fileactions summary').click()
    page.locator('#openAssetActs button', has_text='Delete').click()
    page.locator('#openAssetActs button', has_text='Delete it').click()
    page.wait_for_function(f"async () => !(await (await fetch('/assets/models.json', {{ cache: 'no-store' }})).json()).models.some(m => m.id === {aid!r})",
                           timeout=30000)
    # (its placement drawn as its missing box, as the project opened again draws it)
    page.wait_for_function(f"id => {{ const p = ({PLACEMENT})(id); return p.box && p.missing; }}", arg=pid, timeout=30000)
    gone = [k for k, e in enumerate(errors) if k >= seen and 'status of 404' in e]
    assert len(gone) <= 1, errors[seen:]
    for k in reversed(gone):
        errors.pop(k)
    page.locator('#openAssetFilters summary').click()
    page.locator('#openAssetMore button', has_text='Deleted').click()
    page.locator('#openAssetCards .card.deletedcard', has_text=aid).first.click()
    page.locator('#openAssetActs button', has_text='Restore').click()
    page.wait_for_function(f"async () => (await (await fetch('/assets/models.json', {{ cache: 'no-store' }})).json()).models.some(m => m.id === {aid!r})",
                           timeout=30000)
    # (and in its own mesh again, the asset's as it was)
    page.wait_for_function(f"id => {{ const p = ({PLACEMENT})(id); return p.ready && !p.box && !p.missing; }}", arg=pid, timeout=60000)
    key(page, 'Escape')


def uploads_of(page):
    """The names of the files waiting in the server's uploads (its assets folder, the agents' listing names it)."""
    sys.path.insert(0, str(HERE.parent))
    import asset_store
    root = page.evaluate("() => fetch('/assets/library.json?weight=0', { cache: 'no-store' }).then(r => r.json()).then(r => r.folder)")
    folder = Path(root) / asset_store.STATE / 'uploads' if root else None
    return sorted(p.name for p in folder.iterdir()) if folder and folder.is_dir() else []


def settled(page, before, seconds=30):
    """The server's uploads back as they were `before` (an aborted send is let go when its connection closes)."""
    end = time.time() + seconds
    while time.time() < end and uploads_of(page) != before:
        time.sleep(0.5)
    return uploads_of(page)


def check_progress_and_cancel(page, large):
    """A large file sent with the network held back: its progress moves, Cancel closes the window and keeps nothing."""
    assets_side(page)
    before, models = uploads_of(page), [m['id'] for m in listing(page)['models']]
    cdp = page.context.new_cdp_session(page)
    cdp.send('Network.enable')
    cdp.send('Network.emulateNetworkConditions', dict(offline=False, latency=0, downloadThroughput=-1, uploadThroughput=8 << 20))
    try:
        with page.expect_file_chooser() as chooser:
            page.locator('#openAssetImport').click()
        chooser.value.set_files(str(large))
        page.wait_for_selector('#assetImportDialog:not([hidden])', timeout=20000)
        sent = "() => +(/: (\\d+)%/.exec(document.querySelector('#assetImportProgressText').textContent) ?? [0, -1])[1]"
        page.wait_for_function(f"() => ({sent})() >= 1", timeout=60000)
        first = page.evaluate(sent)
        page.wait_for_function(f"() => ({sent})() > {first}", timeout=60000)
        later = page.evaluate(sent)
        assert 0 < first < later < 100, (first, later)
        assert page.locator('#assetImportProgress').is_visible() and 'Sending smoke-large.glb' in page.locator('#assetImportProgressText').inner_text()
        page.locator('#assetImportStop').click()
        page.wait_for_selector('#assetImportDialog', state='hidden', timeout=20000)
    finally:
        cdp.send('Network.emulateNetworkConditions', dict(offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1))
        cdp.detach()
    assert settled(page, before) == before, uploads_of(page)
    assert [m['id'] for m in listing(page)['models']] == models


def check_dropped(page, good):
    """A file dropped on the Assets side: the drop zone while it is over, the Import window with what was found;
    cancelled, nothing kept."""
    assets_side(page)
    before, models = uploads_of(page), [m['id'] for m in listing(page)['models']]
    zone = page.evaluate("""([name, data]) => {
      const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
      const dt = new DataTransfer(); dt.items.add(new File([bytes], name, { type: 'model/gltf-binary' }));
      const form = document.querySelector('#openAssetForm');
      for (const type of ['dragenter', 'dragover']) form.dispatchEvent(new DragEvent(type, { dataTransfer: dt, bubbles: true, cancelable: true }));
      const shown = !document.querySelector('#openAssetDrop').hidden;
      form.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
      return shown && document.querySelector('#openAssetDrop').hidden; }""", ['smoke-dropped.glb', base64.b64encode(good.read_bytes()).decode()])
    assert zone, 'the drop zone shows while a file is over the window, and goes when it is dropped'
    page.wait_for_selector('#assetImportDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => !document.querySelector('#assetImportFound').hidden", timeout=120000)
    assert 'smoke-dropped.glb' in page.locator('#assetImportDialog').inner_text()
    page.locator('#assetImportFound details summary').click()
    assert 'Collision' in page.locator('#assetImportFound').inner_text()
    page.locator('#assetImportCancel').click()
    page.wait_for_selector('#assetImportDialog', state='hidden', timeout=20000)
    assert settled(page, before) == before, uploads_of(page)
    assert [m['id'] for m in listing(page)['models']] == models
    key(page, 'Escape')


def check_reimport(page, folder):
    """A model of two slots reimported from its card with one: the preview says Wood kept and Metal gone, and nothing is
    saved until Reimport, which saves its next revision of one slot."""
    first, second = folder / 'smoke-crate.glb', folder / 'smoke-crate v2.glb'
    first.write_bytes(slotted(['Wood', 'Metal']))
    second.write_bytes(slotted(['Wood'], size=(2.0, 1.0, 1.0)))
    assets_side(page)
    import_file(page, first)
    page.locator('#assetImportName').fill('Smoke crate')
    page.locator('#assetImportOk').click()
    page.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
    aid = next(m['id'] for m in listing(page)['models'] if m['name'] == 'Smoke crate')
    page.wait_for_selector(f'#openAssetCards .card[data-id="{aid}"]', timeout=60000)
    # (placed on the map first: its placement follows the reimport from the card, KB-187)
    page.locator('#openAssetClose').click()
    page.wait_for_selector('#openAssetDialog', state='hidden', timeout=20000)
    place_model(page, 'Smoke crate', (0.42, 0.62))
    pid = page.evaluate(PLACED, aid)
    old = page.evaluate(PLACEMENT, pid)
    assets_side(page)
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').click()
    with page.expect_file_chooser() as chooser:
        page.locator('#openAssetActs .fileactions summary').click()
        page.locator('#openAssetActs button', has_text='Reimport').click()
    chooser.value.set_files(str(second))
    page.wait_for_selector('#assetImportDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => !document.querySelector('#assetImportFound').hidden", timeout=120000)
    assert page.locator('#assetImportTitle').inner_text() == 'Reimport Smoke crate'
    said = page.locator('#assetImportFound').inner_text()
    assert '“Wood” kept' in said and '“Metal” gone' in said, said
    record = page.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert record['revision'] == 1, record['revision']
    page.locator('#assetImportOk').click()
    page.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
    record = page.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert record['revision'] == 2 and [s['name'] for s in record['slots']] == ['Wood'], (record['revision'], record['slots'])
    # its placement drawn in the new file's mesh (twice as long), not the old one's
    page.wait_for_function(f"id => {{ const p = ({PLACEMENT})(id); return p.ready && p.mesh.includes({record['digest']!r}); }}", arg=pid, timeout=60000)
    assert page.evaluate(PLACEMENT, pid)['mesh'] != old['mesh']
    return aid


def place_model(page, name, at):
    """The model `name` placed from the Add panel's Models tab at `at` (fractions of the view) and drawn."""
    page.evaluate("() => { viewer.showPieces(true); viewer.setLibraryScope('models'); }")
    page.wait_for_function("() => document.querySelectorAll('#modelList .libitem').length > 0", timeout=60000)
    count = "() => [...viewer.roots.values()].filter(r => !r.userData.deleted && r.userData.source.added?.generated?.kind === 'model').length"
    before = page.evaluate(count)
    page.locator('#modelList .libitem', has_text=name).click()
    page.wait_for_function("() => viewer.placing()?.fromList", timeout=60000)
    box = page.locator('#viewport > canvas').bounding_box()
    x, y = box['x'] + box['width'] * at[0], box['y'] + box['height'] * at[1]
    page.mouse.move(x, y); page.wait_for_timeout(250); page.mouse.click(x, y)
    page.wait_for_function(f"() => ({count})() === {before + 1}", timeout=60000)
    key(page, 'Escape')
    page.wait_for_function('() => viewer.modelsReady()', timeout=60000)


def check_tiles(page, aid):
    """The Tiles view: drawn, drawn again for the hulls and for a quarter turn, and gone with Shift+N."""
    assets_side(page)
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').dblclick()
    page.wait_for_function('() => viewer.assetView.isOpen', timeout=60000)
    key(page, 'Shift+I')
    page.wait_for_function("() => viewer.assetView.info().tilesDrawn === 'boxes|24|0'", timeout=60000)
    assert page.evaluate("() => !document.querySelector('#editTiles').hidden && document.querySelector('#editTiles').classList.contains('on')")
    assert 'Tiles view' in page.locator('#dragHint').inner_text()
    page.locator('#assetPanel button', has_text='Show collision').click()
    page.locator('#assetPanel [aria-label="Collision mode"]').select_option('hulls')
    page.locator('#assetPanel button', has_text='Show tiles').click()
    page.wait_for_function("() => viewer.assetView.info().tilesDrawn === 'hulls||0'", timeout=60000)
    counts = page.evaluate('viewer.assetView.info().tiles.counts')
    assert page.locator('#assetPanel .tilecounts strong').all_inner_texts() == [str(counts[k]) for k in ('filled', 'partly', 'covered')]
    key(page, 'r')
    page.wait_for_function("() => viewer.assetView.info().tilesDrawn === 'hulls||1'", timeout=60000)
    assert abs(page.evaluate('() => viewer.assetView.info().turned') + 3.14159 / 2) < 0.01
    key(page, 'Shift+N')
    page.wait_for_function('() => !viewer.assetView.info().tilesView && viewer.assetView.info().turned === 0', timeout=20000)
    key(page, 'Control+z')
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)


def second_server(ctx):
    """A second test server on --second-port with a scratch library of its own and the first one's cache, or None
    (skipped, with why)."""
    port = getattr(ctx.args, 'second_port', None)
    folder = Path(ctx.args.screenshot).parent if ctx.args.screenshot else None
    settings = folder / 'settings.json' if folder else None
    if not port or not settings or not settings.is_file():
        skip('assets', 'a bundle imported into a second library: needs --second-port and the run\'s settings (--all gives both)')
        return None
    import json
    smoke = __import__('browser_smoke')
    cache = json.loads(settings.read_text(encoding='utf-8'))['cache']
    second = folder / 'second-library'
    second.mkdir(exist_ok=True)
    proc, log = smoke.start_server(port, second, Path(cache))
    return port, proc, log, smoke


def check_wreck_placed(page, wreck, folder):
    """A cart that leaves the model `wreck` as its wreck (sent, saved and set to break through the server's routes
    before the page reads it), placed on the map from the Models tab and not saved, the wreck placed nowhere of its own:
    the cart's id."""
    data = base64.b64encode(slotted(['Wood'], size=(1.5, 1.0, 1.0))).decode('ascii')
    revision = next(m['revision'] for m in listing(page)['models'] if m['id'] == wreck)
    saved = page.evaluate("""async ([data, wreck, revision]) => {
      const json = { 'Content-Type': 'application/json' };
      const sent = await fetch('/assets/uploads?name=smoke-cart.glb', { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' },
                                                                        body: Uint8Array.from(atob(data), c => c.charCodeAt(0)) }).then(r => r.json());
      const made = await fetch(`/assets/uploads/${sent.upload}/save`, { method: 'POST', headers: json,
                                                                         body: JSON.stringify({ name: 'Smoke cart', tags: [] }) }).then(r => r.json());
      return fetch(`/assets/models/${made.id}.json`, { method: 'PUT', headers: json, body: JSON.stringify({ expectedRevision: made.revision,
        changes: { breaks: { hitPoints: 20, wreck: { asset: wreck, revision } } } }) }).then(r => r.json());
    }""", [data, wreck, revision])
    assert saved.get('revision') == 2, saved
    cart = saved['id']
    if page.locator('#openAssetDialog').is_visible():
        page.locator('#openAssetClose').click()
        page.wait_for_selector('#openAssetDialog', state='hidden', timeout=20000)
    page.evaluate('() => viewer.modelsTab.refresh()')
    place_model(page, 'Smoke cart', (0.5, 0.6))
    assert page.evaluate("id => [...viewer.roots.values()].filter(r => !r.userData.deleted && r.userData.source.added?.generated?.model?.asset === id).length",
                         wreck) == 0
    return cart


def check_material_exchange(page, folder):
    """A material used by an unsaved placement's wreck alone, then by a direct placement too. The replacement
    warning follows the open document. Choosing Keep both clears it. Replacing redraws the existing placement."""
    sys.path.insert(0, str(HERE.parent))
    sys.path.insert(0, str(HERE.parents[1] / 'tests'))
    import asset_bundles
    from asset_store import AssetStore
    import shared_fixtures as sf
    source, incoming = AssetStore(folder / 'painted'), AssetStore(folder / 'repainted')
    sf.save_material(source, 'wagon-paint', colour=(80, 20, 10))
    sf.save_material(incoming, 'wagon-paint', colour=(30, 80, 200))
    source.import_model(slotted(['Paint']), name='Old timber', asset_id='timber', file_name='timber.glb')
    timber = source.load('model', 'timber')
    timber['slots'][0]['material'] = dict(asset='wagon-paint', revision=1)
    source.save('model', 'timber', timber, expected=1)
    source.import_model(slotted(['Wood'], size=(1.8, 1.0, 1.1)), name='Freight wagon', asset_id='wagon', file_name='wagon.glb')
    wagon = source.load('model', 'wagon')
    wagon['breaks'] = dict(hitPoints=20, wreck=dict(asset='timber', revision=2))
    source.save('model', 'wagon', wagon, expected=1)
    models, paint = folder / 'wagon.zip', folder / 'new-paint.zip'
    models.write_bytes(asset_bundles.of_model(source, 'wagon')[0])
    paint.write_bytes(asset_bundles.of_material(incoming, 'wagon-paint')[0])
    assets_side(page)
    import_file(page, models)
    page.locator('#assetImportOk').click()
    page.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
    page.locator('#openAssetClose').click()
    for name, count, at in [('Freight wagon', '1 piece', (0.54, 0.57)), ('Old timber', '2 pieces', (0.42, 0.56))]:
        place_model(page, name, at)
        if name == 'Old timber':
            cart = page.evaluate(PLACED, 'wagon')
            page.evaluate('id => viewer.select(id)', cart)
            page.locator('#modelWreck').click()
            page.wait_for_function("id => viewer.modelWreck.info().shown.some(s => s.id === id)", arg=cart)
        assets_side(page)
        import_file(page, paint)
        row = page.locator('#assetImportFound .importrow[data-key="material/wagon-paint"]')
        assert row.locator('.bundlechoice button.on').inner_text() == 'Keep both', row.inner_text()
        row.locator('button', has_text='Replace yours').click()
        said = row.locator('.replacenote').inner_text()
        assert f'{count} in what is open' in said and 'new material' in said, said
        if name == 'Freight wagon':
            row.locator('button', has_text='Keep both').click()
            assert row.locator('.replacenote').count() == 0
            page.locator('#assetImportCancel').click()
            page.locator('#openAssetClose').click()
    pid = page.evaluate(PLACED, 'timber')
    old = page.evaluate('id => viewer.roots.get(id).userData.source.materials[0]', pid)
    wreck_material = """id => { let material;
        viewer.roots.get(id).getObjectByName('shown wreck')?.traverse(m => { if (m.isMesh) material = m.material.uuid; });
        return material; }"""
    previous = page.evaluate(wreck_material, cart)
    assert previous
    page.locator('#assetImportOk').click()
    page.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
    record = page.evaluate("() => fetch('/assets/models/timber.json', { cache: 'no-store' }).then(r => r.json())")
    new = record['slots'][0]['material']
    assert new != old, (new, old)
    page.wait_for_function('([id, value]) => viewer.roots.get(id).userData.source.materials.includes(value)',
                           arg=[pid, new], timeout=30000)
    page.wait_for_function(f"([id, before]) => {{ const now = ({wreck_material})(id); return now && now !== before; }}",
                           arg=[cart, previous], timeout=10000)


def check_prefab_material_export(page, folder):
    """The step has no model. Its picture material must still be offered and included in the ZIP."""
    import json
    import uuid
    import asset_bundles
    import prefabs
    import shared_fixtures as sf
    pid = str(uuid.uuid4())
    doc = dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=pid, name='Painted step',
               floor=dict(tiles=[2, 2]), pieces=[sf.ground_piece('wagon-paint', revision=2)], groups=[],
               buildings=[], donors=[], mission=None)
    if page.locator('#openAssetDialog').is_visible():
        page.locator('#openAssetClose').click()
    page.evaluate("() => viewer.showOpen('prefabs')")
    page.wait_for_selector('#openPrefabDialog:not([hidden])')
    page.locator('#openPrefabFile').set_input_files(dict(name='Step.json', mimeType='application/json',
                                                       buffer=json.dumps(doc).encode()))
    page.locator(f'#openPrefabCards .card[data-id="{pid}"]').click()
    acts = page.locator('#openPrefabActs')
    acts.locator('.fileactions summary').click()
    export = acts.get_by_role('button', name='Export', exact=True)
    export.click()
    box = acts.locator('.exportwith input')
    assert box.is_checked() and '1 material' in acts.inner_text(), acts.inner_text()
    box.click()
    assert not box.is_checked() and 'materials in their library' in acts.inner_text()
    box.click()
    assert box.is_checked()
    with page.expect_download() as download:
        export.click()
    bundle = folder / download.value.suggested_filename
    download.value.save_as(str(bundle))
    manifest = asset_bundles.read(bundle)['manifest']
    assert [(c['kind'], c['id']) for c in manifest['contents']] == [('material', 'wagon-paint'), ('prefab', pid)]
    assert not manifest['missing']
    page.locator('#openPrefabCancel').click()


def check_exchange(ctx, page, aid, folder):
    """The model exported from its card, imported into a second library on a second server; imported there again after
    that library changed the model and placed a cart leaving it as its wreck, unsaved: Replace's note counts the cart
    in what is open (KB-195), and the conflict is kept as both."""
    assets_side(page)
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').click()
    with page.expect_download() as download:
        page.locator('#openAssetActs .fileactions summary').click()
        page.locator('#openAssetActs button', has_text='Export').click()
    bundle = folder / download.value.suggested_filename
    download.value.save_as(str(bundle))
    assert bundle.suffix == '.zip' and bundle.stat().st_size > 0, bundle
    key(page, 'Escape')
    started = second_server(ctx)
    if not started:
        return
    port, proc, log, smoke = started
    errors = []
    other = None
    try:
        other = open_viewer(ctx.browser, f'http://127.0.0.1:{port}/?map=URB_Bar', errors, expected=EXPECTED)
        assets_side(other)
        assert not listing(other)['models'], 'the second library starts empty'
        import_file(other, bundle)
        assert other.locator('#assetImportTitle').inner_text() == 'Import a bundle'
        rows = other.locator('#assetImportFound').inner_text()
        assert 'A new model' in rows, rows
        other.locator('#assetImportOk').click()
        other.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
        assert [m['id'] for m in listing(other)['models']] == [aid], listing(other)
        # the second library changes it, then takes the bundle again: a conflict, kept as both (the window's start)
        other.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ method: 'PUT', headers: {{ 'Content-Type': 'application/json' }}, "
                       f"body: JSON.stringify({{ expectedRevision: 1, changes: {{ size: 2 }} }}) }}).then(r => r.json())")
        cart = check_wreck_placed(other, aid, folder)
        assets_side(other)
        import_file(other, bundle)
        row = other.locator(f'#assetImportFound .importrow[data-key="model/{aid}"]')
        assert row.locator('.bundlechoice button.on').inner_text() == 'Keep both', row.inner_text()
        assert 'Replace yours' in row.inner_text()
        # Replace counts what is open that uses it: the cart placed, unsaved, leaving it as its wreck (KB-195)
        row.locator('.bundlechoice button', has_text='Replace yours').click()
        said = row.locator('.replacenote').inner_text()
        assert said.startswith('Replacing it changes 1 placement in what is open'), said
        row.locator('.bundlechoice button', has_text='Keep both').click()
        assert row.locator('.replacenote').count() == 0, row.inner_text()
        other.locator('#assetImportOk').click()
        other.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
        assert sorted(m['id'] for m in listing(other)['models']) == sorted([aid, f'{aid}-2', cart]), listing(other)
        other.locator('#openAssetClose').click()
        check_material_exchange(other, folder)
        check_prefab_material_export(other, folder)
        assert not errors, errors
    finally:
        if other is not None:
            other.close()
        smoke.stop_server(proc, log, port)


def pack_fixture(folder):
    sys.path.insert(0, str(HERE.parent))
    sys.path.insert(0, str(HERE.parents[1] / 'tests'))
    import shared_fixtures as sf
    from asset_store import AssetStore
    sf.pack_library(AssetStore(folder))


def check_asset_packs(ctx):
    """The selected cards are independent of focus and filters. Only saved assets are shared."""
    import json
    import zipfile
    page = ctx.page
    assets_side(page)
    page.locator('#assetPackStart').click()
    assert page.locator('#assetPackReview').is_disabled()
    page.locator('#openAssetFilter').fill('Freight')
    page.locator('#assetPackAll').click()
    page.wait_for_function("() => !document.querySelector('#assetPackReview').disabled")
    assert '3 included automatically' in page.locator('#assetPackExtra').inner_text()
    page.locator('#openAssetFilter').fill('')
    page.locator('#openAssetChips [data-chip="looks"]').click()
    assert '2 hidden' in page.locator('#assetPackCount').inner_text()
    page.locator('#openAssetCards [data-id="look:wall-a"]').press('Space')
    page.locator('#openAssetCards [data-id="look:wall-b"]').click()
    page.wait_for_function("() => !document.querySelector('#assetPackReview').disabled")
    assert '7 assets' in page.locator('#assetPackTotal').inner_text()
    page.locator('#openAssetChips [data-chip="all"]').click()
    assert page.locator('#openAssetCards input:checked').count() == 4

    def widths(label):
        for width in (1280, 1024, 800):
            page.set_viewport_size(dict(width=width, height=768))
            form = page.locator('#openAssetForm')
            assert form.evaluate('e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight + 1'), width
            form.screenshot(path=str(ctx.shot(f'{label}-{width}')))

    widths('selection')
    page.locator('#assetPackReview').click()
    assert 'bundle version 2' in page.locator('#assetPackNote').inner_text()
    page.locator('#assetPackName').press('Escape')
    assert '4 selected' in page.locator('#assetPackCount').inner_text()
    page.locator('#assetPackReview').click()
    page.locator('#assetPackName').fill('Freight yard')
    widths('review')
    with page.expect_download() as download:
        page.locator('#assetPackExport').click()
    assert download.value.suggested_filename == 'Freight yard.zip'
    path = ctx.args.screenshot.with_name(download.value.suggested_filename)
    download.value.save_as(str(path))
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read('bundle.json'))
    assert len(manifest['contents']) == 7 and len(manifest['selected']) == 4
    page.locator('#assetPackStart').click()
    page.locator('#openAssetCards [data-id="material:paint"]').click()
    page.locator('#assetPackReview').click()
    page.locator('#assetPackName').fill('Paint')
    with page.expect_download() as only_paint:
        page.locator('#assetPackExport').click()
    material = path.with_name('Paint.zip')
    only_paint.value.save_as(str(material))
    page.locator('#openAssetClose').click()
    page.set_viewport_size(dict(width=1600, height=1000))
    started = second_server(ctx)
    assert started, 'asset-packs requires a second scratch server'
    port, proc, log, smoke = started
    errors, other = [], None
    try:
        other = open_viewer(ctx.browser, f'http://127.0.0.1:{port}/?map=URB_Bar', errors)
        assets_side(other)
        other.locator('#openAssetFilter').fill('a filter that hides everything')
        import_file(other, path)
        assert other.locator('#assetImportTitle').inner_text() == 'Import asset pack'
        assert '7 new' in other.locator('#assetImportNote').inner_text()
        other.locator('#assetImportForm').screenshot(path=str(ctx.shot('import')))
        other.locator('#assetImportCancel').click()
        assert not listing(other)['models']
        import_file(other, path)
        other.locator('#assetImportOk').click()
        other.wait_for_function("() => viewer.assetWindow.state().chip === 'pack' && viewer.assetWindow.state().cards.length === 7")
        assert other.evaluate('viewer.assetWindow.state().chosen') == manifest['selected'][0].split('/')[1]
        assert other.locator('#openAssetFilter').input_value() == ''
        import_file(other, path)
        assert '7 reused' in other.locator('#assetImportNote').inner_text()
        other.locator('#assetImportOk').click()
        other.locator('#assetImportDialog').wait_for(state='hidden')
        import_file(other, material)
        other.locator('#assetImportOk').click()
        other.wait_for_function("() => viewer.assetWindow.state().chosen === 'material:paint' && viewer.assetWindow.state().cards.length === 1")
        other.locator('#openAssetChips [data-chip="all"]').click()
        other.locator('#openAssetClose').click()
        place_model(other, 'Freight crate', (0.5, 0.6))
        assert other.evaluate(PLACED, 'crate')
        # The ID now belongs to a different local model. Preview replacement, then protect the placed one.
        assert other.evaluate("""() => fetch('/assets/models/crate.json', {method:'PUT', headers:{'Content-Type':'application/json'},
           body:JSON.stringify({expectedRevision:1, changes:{size:2}})}).then(r=>r.ok)""")
        assets_side(other)
        import_file(other, path)
        row = other.locator('#assetImportFound .importrow').first
        assert row.get_attribute('data-key') == 'model/crate'
        assert row.locator('.bundlechoice button.on').inner_text() == 'Keep both'
        row.locator('[data-choice="replace"]').click()
        assert '1 placement in what is open' in row.locator('.replacenote').inner_text()
        assert other.locator('#assetImportOk').inner_text() == 'Import and replace'
        row.locator('[data-choice="keep"]').click()
        other.locator('#assetImportForm').screenshot(path=str(ctx.shot('conflict')))
        other.locator('#assetImportOk').click()
        other.wait_for_function("() => viewer.assetWindow.state().cards.some(r => r.key === 'crate-2')")
        assert other.evaluate(PLACED, 'crate')
        assert not other.evaluate(PLACED, 'crate-2')
        assert not errors, errors
    finally:
        if other:
            other.close()
        smoke.stop_server(proc, log, port)


def asset_info(page):
    return page.evaluate('() => viewer.assetView.info()')


def open_model(page, aid):
    page.evaluate(f"() => viewer.assetView.open({aid!r})")
    page.wait_for_function(f"() => viewer.assetView.info()?.id === {aid!r}", timeout=60000)


def check_source_and_camera(page):
    """Source: the file in its own standard materials; Compare: the divider dragged; Game camera: the pose and a turn."""
    page.locator('#lighting button[data-value="source"]').click()
    page.wait_for_function("() => viewer.assetView.info().source.status === 'ready'", timeout=60000)
    src = asset_info(page)['source']
    assert src['meshes'] >= 1 and src['standard'] == src['meshes'], src
    assert page.locator('#lookCompare').is_disabled()
    page.wait_for_function("() => document.querySelector('#dragHint').textContent.includes('glTF viewer')", timeout=20000)
    page.locator('#lighting button[data-value="game"]').click()
    page.wait_for_function("() => !document.querySelector('#lookCompare').disabled", timeout=10000)
    page.locator('#lookCompare').click()
    page.wait_for_function('() => viewer.assetView.info().source.comparing', timeout=10000)
    grip = page.locator('.lookdividergrip').bounding_box()
    x, y = grip['x'] + grip['width'] / 2, grip['y'] + grip['height'] / 2
    page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x - 120, y, steps=6); page.mouse.up()
    split = asset_info(page)['source']['split']
    assert split < 0.48, split
    page.locator('#lookCompare').click()
    page.wait_for_function('() => !viewer.assetView.info().source.comparing && document.querySelector(".lookdivider").hidden', timeout=10000)
    # Game camera: the battle camera's field across, 1256 from the model's foot; C again turns it 45 degrees
    page.locator('#gameCamera').click()
    cam = asset_info(page)['camera']
    w, h = page.evaluate('() => [innerWidth, innerHeight]')
    aspect = page.evaluate('() => viewer.camera.aspect')
    expected = 2 * math.degrees(math.atan(math.tan(math.radians(35)) / aspect))
    assert abs(cam['fov'] - expected) < 1e-6 and cam['turn'] == 0, (cam, expected, w, h)
    assert abs(math.dist(cam['at'], cam['target']) - 1256) < 1e-6, cam
    key(page, 'c')
    assert asset_info(page)['camera']['turn'] == 1
    key(page, 'f')
    assert asset_info(page)['camera']['turn'] == -1


def check_lightmap(page):
    """The Lightmap view: a row of the Views list, the layout at the density saved and at another chosen."""
    key(page, 'Shift+M')
    page.wait_for_function("() => viewer.assetView.info().lightmap?.cuts >= 1", timeout=60000)
    lm = asset_info(page)['lightmap']
    assert lm['edges']['boundary'] > 0 and lm['drawn'] >= 1 and lm['error'] is None, lm
    assert page.evaluate("() => document.querySelector('#editLightmap').classList.contains('on')")
    assert 'Lightmap view' in page.locator('#dragHint').inner_text()
    assert page.locator('#assetPanel .lightplots').is_visible()
    # (the panel is drawn again as the layout comes: a click on a button it has just replaced is tried again)
    for _ in range(5):
        page.locator('#assetPanel .seg button', has_text='0.8').click()
        page.wait_for_timeout(300)
        if asset_info(page)['edit']['light']['density'] == 0.8:
            break
    page.wait_for_function("() => viewer.assetView.info().lightmap?.density === 0.8", timeout=60000)
    assert 'Lightmap at 0.8 texels a unit' in page.locator('#assetPanel .lightplots').get_attribute('title')
    key(page, 'Control+z')
    key(page, 'Shift+N')
    page.wait_for_function('() => viewer.assetView.info().lightmap === null', timeout=10000)


def check_stage_gizmos(page):
    """The stage's sun turned by its heading's ring and its height's, and the test light moved, Snap off and on."""
    set_snap(page, 'off')
    page.evaluate("() => viewer.assetView.stageLight.setMode('stage')")
    key(page, 'c')      # (the battle camera's distance: the sun's marker in sight)
    page.evaluate("() => viewer.assetView.stageLight.set({ sun: { heading: 225, height: 50 }, test: { on: true } })")
    page.wait_for_timeout(300)
    at = asset_info(page)['stage']['sunAt']
    assert at, 'the sun\'s marker is in sight'
    page.mouse.click(*at)
    page.wait_for_function("() => viewer.assetView.info().stage.picked === 'sun'", timeout=10000)
    # (its marker and rings drawn, frame after frame: not put aside with the map's things, F-819)
    page.wait_for_timeout(300)
    assert page.evaluate('() => viewer.assetView.stageLight.shown()') == dict(markers=True, rings=True, arrows=False)
    for axis, field, dx, dy in (('Y', 'heading', 37, 0), ('X', 'height', 0, -29)):
        before = asset_info(page)['stage']['sun']
        x, y = page.evaluate(f"() => viewer.assetView.stageLight.ringPoint('{axis}')")
        page.mouse.move(x, y); page.wait_for_timeout(150)
        page.mouse.down(); page.mouse.move(x + dx, y + dy, steps=8); page.mouse.up()
        page.wait_for_timeout(150)
        after = asset_info(page)['stage']['sun']
        assert after[field] != before[field], (axis, before, after)
        # (Snap off: as dragged, not stepped to a whole degree)
        assert abs(after[field] - round(after[field])) > 1e-6, (axis, after)
    # Snap on: the change in the angular step
    set_snap(page, 'fine')
    before = asset_info(page)['stage']['sun']
    x, y = page.evaluate("() => viewer.assetView.stageLight.ringPoint('Y')")
    page.mouse.move(x, y); page.wait_for_timeout(150)
    page.mouse.down(); page.mouse.move(x + 60, y, steps=8); page.mouse.up()
    after = asset_info(page)['stage']['sun']
    turned = (after['heading'] - before['heading']) % 360
    assert after['heading'] != before['heading'] and min(turned % 15, 15 - turned % 15) < 0.01, (before, after)
    set_snap(page, 'off')
    key(page, 'Escape')
    page.wait_for_function("() => viewer.assetView.info().stage.picked === 'model'", timeout=10000)
    # T picks the sun too, and Esc lets it go again
    key(page, 't')
    page.wait_for_function("() => viewer.assetView.info().stage.picked === 'sun'", timeout=10000)
    key(page, 'Escape')
    page.wait_for_function("() => viewer.assetView.info().stage.picked === 'model'", timeout=10000)
    # the test light: picked by its bulb, moved by its gizmo's middle
    page.evaluate("""() => { const b = viewer.assetView.info().box;
      viewer.assetView.stageLight.set({ test: { on: true, at: [b[3] + 40, (b[1] + b[4]) / 2, b[5] + 30] } }); }""")
    page.wait_for_timeout(300)
    page.mouse.click(*asset_info(page)['stage']['lightAt'])
    page.wait_for_function("() => viewer.assetView.info().stage.picked === 'light'", timeout=10000)
    before = asset_info(page)['stage']['test']['at']
    x, y = page.evaluate('() => viewer.assetView.stageLight.gizmoPoint()')
    page.mouse.move(x, y); page.wait_for_timeout(150)
    page.mouse.down(); page.mouse.move(x + 33, y + 7, steps=8); page.mouse.up()
    after = asset_info(page)['stage']['test']['at']
    assert after != before and any(abs(v - round(v)) > 1e-6 for v in after), (before, after)
    key(page, 'Escape')
    # its switch, colour and brightness in the Light section, and what a Bake preview is given of it
    inputs = asset_info(page)['stage']['inputs']
    assert inputs['light'] and inputs['light']['location'] == [round(v, 4) for v in after], inputs


def bake_job(page):
    page.wait_for_function("() => viewer.assetView.info().bakePreview.job?.state === 'running'", timeout=60000)
    return asset_info(page)['bakePreview']['job']['id']


def job_state(page, job):
    return page.evaluate(f"() => fetch('/assets/bakes/{job}.json', {{ cache: 'no-store' }}).then(r => r.json())")['state']


def check_bake(page, other):
    """Bake preview: run to its end, stale after a size change and current again on undo; cancelled; left behind."""
    sys.path.insert(0, str(HERE.parent))
    from settings import load_settings
    if not load_settings().get('game'):
        return skip('asset-light', 'Bake preview builds: needs a game install in the settings')
    # (inputs of this run's own: a kept preview of another run's is not this check's)
    page.evaluate("() => viewer.assetView.stageLight.set({ test: { on: true, at: [150 + Math.random() * 50, -120, 140] } })")
    assert 'Bake preview: about' in page.locator('#assetBake').get_attribute('title')
    page.locator('#assetBake').click()
    job = bake_job(page)
    assert page.locator('#assetBakeCancel').is_visible() and page.locator('#assetLightChip').inner_text().startswith('Baking')
    page.wait_for_function('() => { const b = viewer.assetView.info().bakePreview; return !b.job && (b.shown || b.error); }', timeout=600000)
    b = asset_info(page)['bakePreview']
    assert b['shown'] and not b['error'] and b['light']['build']['models'] == 1, b
    assert page.locator('#assetLightChip').inner_text() == 'Baked' and job_state(page, job) == 'ready'
    # the Tiles view reads its build's tiles, and says so
    key(page, 'Shift+I')
    page.wait_for_function('() => viewer.assetView.info().builtTiles !== null', timeout=20000)
    assert 'Built tiles · Bake preview' in page.locator('#assetPanel').inner_text()
    key(page, 'Shift+N')
    # stale after a size change (the top handle dragged), current again on undo
    key(page, 'h')
    x, y = page.evaluate("() => viewer.assetView.handlePoint('z')")
    page.mouse.move(x, y); page.wait_for_timeout(150)
    page.mouse.down(); page.mouse.move(x, y - 30, steps=6); page.mouse.up()
    page.wait_for_function("() => viewer.assetView.info().bakePreview.stale.includes('its size')", timeout=10000)
    assert not asset_info(page)['bakePreview']['shown'] and page.locator('#assetLightChip').inner_text() == 'Live light'
    assert 'Stale: its size changed' in page.locator('#assetBakeLine').inner_text() or page.locator('#assetBakeLine').is_hidden()
    key(page, 'Control+z')
    page.wait_for_function('() => viewer.assetView.info().bakePreview.shown', timeout=30000)
    key(page, 'g')
    # cancelled while it builds: the server's job says so, the model lit as before
    page.evaluate("() => viewer.assetView.stageLight.set({ sun: { heading: 100 + Math.random() * 60 } })")
    page.locator('#assetBake').click()
    job = bake_job(page)
    page.locator('#assetBakeCancel').click()
    page.wait_for_function('() => !viewer.assetView.info().bakePreview.job', timeout=120000)
    assert job_state(page, job) == 'cancelled', job_state(page, job)
    assert not asset_info(page)['bakePreview']['shown']
    # another model opened before the answer: the job cancelled, its answer lighting nothing
    page.evaluate("() => viewer.assetView.stageLight.set({ sun: { heading: 10 + Math.random() * 60 } })")
    page.locator('#assetBake').click()
    job = bake_job(page)
    open_model(page, other)
    end = time.time() + 120
    while job_state(page, job) == 'running' and time.time() < end:
        page.wait_for_timeout(500)
    assert job_state(page, job) == 'cancelled', job_state(page, job)
    page.wait_for_timeout(1500)
    b = asset_info(page)['bakePreview']
    assert not b['shown'] and not b['job'] and asset_info(page)['id'] == other, b


# A plain box imported with no material (glTF's default: white): the model whose sun-facing faces F-630 read black in
# the Game look's live light. The stage's sun 40 degrees up behind the battle camera's turn 0 (which looks north-west
# and down), so that camera sees three faces the sun strikes at a slant; turn 2 sees two of them and a shaded one.
PLAIN = 'Smoke plain box'
PLAIN_SUN = dict(heading=139, height=40)
FACES = """async ([look, turn]) => {
  const av = viewer.assetView;
  const button = document.querySelector(`#lighting button[data-value="${look}"]`);
  if (!button.classList.contains('on')) button.click();
  av.forPicture(true);
  av.gameCamera({ turn, zoom: 0.6 });
  // (read once the Game look's shaders are compiled and the sun's shadow map has been drawn for the sun and the model as
  // they are now, the stage light's `shadows` (F-870): a frame of the draw loop at least, which poses the sun)
  const end = performance.now() + 120000;
  const ready = () => (look !== 'game' || viewer.post.ready()) && av.info().stage.shadows !== 'asked';
  do await new Promise(r => requestAnimationFrame(r)); while (!ready() && performance.now() < end);
  if (!ready()) throw new Error(`not drawn in two minutes: ${JSON.stringify({ post: viewer.post.ready(), shadows: av.info().stage.shadows })}`);
  // the frame drawn as the view draws it (its Bake preview's light lent) and read back at once
  const canvas = viewer.renderer.domElement, cam = viewer.camera, V = cam.position.constructor;
  av.draw(() => viewer.post.draw(false));
  const copy = document.createElement('canvas');
  copy.width = canvas.width; copy.height = canvas.height;
  const g = copy.getContext('2d', { willReadFrequently: true });
  g.drawImage(canvas, 0, 0);
  const b = av.info().box, toSun = viewer.sun.position.clone().sub(viewer.sun.target.position).normalize();
  const eye = [cam.position.x, cam.position.z, cam.position.y], out = {};
  for (const [name, axis, side] of [['+x', 0, 1], ['-x', 0, -1], ['+y', 1, 1], ['-y', 1, -1], ['+z', 2, 1]]) {
    const c = [0, 1, 2].map(k => (b[k] + b[k + 3]) / 2);
    c[axis] = side > 0 ? b[axis + 3] : b[axis];
    if ((eye[axis] - c[axis]) * side <= 0) continue;                 // (a face turned from the camera)
    const p = new V(c[0], c[2], c[1]).project(cam);
    const x = Math.round((p.x + 1) / 2 * copy.width), y = Math.round((1 - p.y) / 2 * copy.height);
    const px = g.getImageData(x - 4, y - 4, 9, 9).data;
    let sum = 0;
    for (let i = 0; i < px.length; i += 4) sum += 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2];
    const n = [0, 0, 0]; n[axis] = side;
    out[name] = { luma: sum / (px.length / 4), sun: n[0] * toSun.x + n[1] * toSun.z + n[2] * toSun.y };
  }
  return out;
}"""


def plain_box(page):
    """The plain box imported through the server's upload routes (the Import a model window's), once: its id."""
    have = [m['id'] for m in listing(page)['models'] if m['name'] == PLAIN]
    if have:
        return have[0]
    sys.path.insert(0, str(HERE.parents[1] / 'tests'))
    import shared_fixtures as sf
    data = base64.b64encode(sf.box_model(size=(1.3, 1.0, 0.6), pictures=False)).decode('ascii')
    return page.evaluate("""async ([b64, name]) => {
      const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
      const up = await fetch('/assets/uploads?name=smoke-plain.glb', { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' },
                                                                      body: bytes }).then(r => r.json());
      const checked = await fetch(`/assets/uploads/${up.upload}.json`, { cache: 'no-store' }).then(r => r.json());
      if (!checked.ok) throw new Error(`the plain box was refused: ${JSON.stringify(checked.refused)}`);
      const saved = await fetch(`/assets/uploads/${up.upload}/save`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                                                     body: JSON.stringify({ name, tags: ['Smoke'] }) }).then(r => r.json());
      return saved.id;
    }""", [data, PLAIN])


def check_live_light(page):
    """The Game look's live light on a model (F-630, KB-123; F-632): a plain box under the stage's sun, from the battle
    camera's turns 0 and 2. Each face the sun strikes reads the same from both, well above a shaded face, near the
    Neutral look's, and (where an install is set) near a Bake preview's of the same face. Its program's normal had been
    the camera's reflection, which drew such faces black from one turn and lit from another."""
    aid = plain_box(page)
    open_model(page, aid)
    page.wait_for_function("() => viewer.assetView.info().source.status !== 'loading'", timeout=60000)
    # The sun first on the far side, in the Game look, its shadow drawn; then turned behind the camera and read at once:
    # the shadow map is drawn again for the turned sun before the frame is read (F-870: it had stayed the far sun's for up
    # to a second, the draw loop drawing it once a second, and the sun-facing faces read 0 in its shadow).
    page.evaluate("s => { viewer.assetView.stageLight.setMode('stage'); viewer.assetView.stageLight.set({ sun: s, test: { on: false } }); }",
                  dict(heading=(PLAIN_SUN['heading'] + 180) % 360, height=PLAIN_SUN['height']))
    page.evaluate(FACES, ['game', 0])
    asked = page.evaluate("s => { viewer.assetView.stageLight.set({ sun: s }); return viewer.assetView.info().stage.shadows; }", PLAIN_SUN)
    assert asked == 'asked', asked
    read = {(look, turn): page.evaluate(FACES, [look, turn]) for look in ('game', 'neutral') for turn in (0, 2)}
    lit = lambda faces: {f: v['luma'] for f, v in faces.items() if v['sun'] > 0.3}     # noqa: E731
    shaded = [v['luma'] for (look, _), faces in read.items() if look == 'game' for v in faces.values() if v['sun'] < -0.3]
    assert shaded, read
    game = {turn: lit(read[('game', turn)]) for turn in (0, 2)}
    assert len(game[0]) == 3 and len(game[2]) == 2, read            # (+x, -y and the top; then +x and the top)
    for turn in (0, 2):
        neutral = lit(read[('neutral', turn)])
        for face, luma in game[turn].items():
            assert luma > max(shaded) + 60, (turn, face, luma, shaded, read)
            assert luma > 0.6 * neutral[face], (turn, face, luma, neutral[face], read)
    for face in set(game[0]) & set(game[2]):
        a, b = game[0][face], game[2][face]
        assert abs(a - b) <= 0.1 * max(a, b) + 3, (f'{face} turns with the camera', a, b, read)
    sys.path.insert(0, str(HERE.parent))
    from settings import load_settings
    if not load_settings().get('game'):
        return skip('asset-light', 'the live light against a Bake preview: needs a game install in the settings')
    page.evaluate("() => viewer.assetView.gameCamera({ turn: 0, zoom: 0.6 })")
    page.locator('#assetBake').click()
    page.wait_for_function('() => { const b = viewer.assetView.info().bakePreview; return !b.job && (b.shown || b.error); }', timeout=600000)
    assert asset_info(page)['bakePreview']['shown'], asset_info(page)['bakePreview']
    for turn in (0, 2):
        baked = lit(page.evaluate(FACES, ['game', turn]))
        for face, luma in game[turn].items():
            assert 0.6 * baked[face] < luma < 1.6 * baked[face], (turn, face, luma, baked)


def check_asset_light(ctx):
    """Stage L3b in the asset view (the module's notes)."""
    errors = []
    if not ctx.args.projects:
        return skip('asset-light', 'needs --projects', whole=True)
    page = open_viewer(ctx.browser, ctx.page.url, errors, expected=EXPECTED)
    try:
        from browser_models import FIXTURE
        if not any(m['id'] == FIXTURE for m in listing(page)['models']):
            return skip('asset-light', f'the fixture model {FIXTURE}: the run puts it in the server\'s scratch assets folder', whole=True)
        other = page.evaluate(f"""() => fetch('/assets/models/{FIXTURE}/duplicate', {{ method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
                                     body: JSON.stringify({{ name: 'Smoke crate other' }}) }}).then(r => r.json()).then(j => j.id)""")
        open_model(page, FIXTURE)
        check_source_and_camera(page)
        check_lightmap(page)
        check_stage_gizmos(page)
        check_bake(page, other)
        check_live_light(page)
        # (the stage's sun picked as the model is closed: its marker and rings go with it, F-819)
        page.evaluate("() => viewer.assetView.stageLight.setMode('stage')")
        key(page, 't')
        page.wait_for_function("() => viewer.assetView.info().stage.picked === 'sun'", timeout=10000)
        page.wait_for_timeout(300)
        page.locator('#assetButton').click()
        page.locator('#assetClose').click()
        page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
        page.wait_for_timeout(300)
        assert page.evaluate('() => viewer.assetView.stageLight.shown()') == dict(markers=False, rings=False, arrows=False)
        assert page.evaluate("() => document.querySelector('#lighting').value") in ('game', 'neutral')
        assert not errors, errors
    finally:
        page.close()


def check_assets(ctx):
    errors = []
    if not ctx.args.projects:
        return skip('assets', 'saves a project: needs --projects', whole=True)
    page = open_viewer(ctx.browser, ctx.page.url, errors, expected=EXPECTED)
    try:
        with tempfile.TemporaryDirectory(prefix='smoke-assets-') as folder:
            good, bad = fixtures(Path(folder))
            aid = check_import(page, good)
            check_view(page, aid)
            check_before_a_map(ctx, aid)
            check_place(page, aid)
            check_build(page)
            check_saved_follows(page, aid)
            check_refused_and_restore(page, bad, aid, errors)
            check_progress_and_cancel(page, large_file(Path(folder)))
            check_dropped(page, good)
            crate = check_reimport(page, Path(folder))
            check_tiles(page, crate)
            check_exchange(ctx, page, crate, Path(folder))
        assert not errors, errors
    finally:
        page.close()
