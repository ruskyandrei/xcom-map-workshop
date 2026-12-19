"""The user's asset library in the editor (browser_smoke.py --only assets; the asset library plan, stage L2a, its second
part): on the Bar, the Open window's Assets side on an empty library; a generated .glb imported through Import… and the
Import a model window, what was found listed, imported; the card opened in the asset view (the header's Model, the map
put aside), its size changed by a white handle and its pivot by the view gizmo with Snap off (nothing rounded), one
undo step each, saved as revision 2, then Place: the map back and the model on the pointer, placed with a click. Where
an install is set: the project saved, Build options showing the forecast of what the model adds, a quick Build whose
window shows the measured box. A rigged file refused with its remedy, leaving the library as it was; the model deleted
from its card and restored. A large generated file sent with the network held back: its progress shown and moving,
Cancel closing the window and leaving nothing in the server's uploads or its library; a file dropped on the Assets side
opening the Import a model window with what was found, cancelled, nothing kept.

Then the life of a model after its import and passing it on (stage L2b): a model of two slots reimported from its card
with one slot, the preview saying the slot kept and the slot gone before Reimport saves its next revision; the Tiles
view (Shift+I) drawn, drawn again for another collision mode and for a quarter turn (R); the model exported from its
card as a bundle and imported into a second scratch library on a second test server (--second-port, which --all gives:
the other port of its pair), then imported again there after that library changed the model, the conflict kept as
both.

Its run's server starts with an empty scratch assets folder (never the owner's): a server whose library is not empty
skips the empty side's part."""
import base64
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


def check_view(page, aid):
    """The card opened in the asset view; size by a handle and pivot by the gizmo (Snap off); saved."""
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
    key(page, 'Control+s')
    page.wait_for_function('() => viewer.assetView.info()?.revision === 2 && !viewer.assetView.info().dirty', timeout=60000)
    saved = page.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert saved['size'] == moved['edit']['size'] and saved['pivot'] == moved['edit']['pivot'], (saved['size'], saved['pivot'])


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
    forecast = page.locator('#buildWeight').inner_text()
    assert 'a forecast' in forecast and NAME in forecast and 'about' in forecast, forecast
    page.locator('#buildOptionsOk').click()
    page.wait_for_selector('#buildClose:not([hidden])', timeout=900000)
    measured = page.locator('#buildResultWeight').inner_text()
    assert 'measured in the built map' in measured and NAME in measured and 'of the map' in measured, measured
    page.locator('#buildClose').click()


def check_refused_and_restore(page, bad, aid):
    """A rigged file refused with its remedy, the library as it was; the model deleted from its card and restored."""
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
    page.locator('#openAssetActs button', has_text='Delete').click()
    page.locator('#openAssetActs button', has_text='Delete it').click()
    page.wait_for_function(f"async () => !(await (await fetch('/assets/models.json', {{ cache: 'no-store' }})).json()).models.some(m => m.id === {aid!r})",
                           timeout=30000)
    page.locator('#openAssetChips button', has_text='Deleted').click()
    page.locator('#openAssetCards .card.deletedcard', has_text=aid).first.click()
    page.locator('#openAssetActs button', has_text='Restore').click()
    page.wait_for_function(f"async () => (await (await fetch('/assets/models.json', {{ cache: 'no-store' }})).json()).models.some(m => m.id === {aid!r})",
                           timeout=30000)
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
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').click()
    with page.expect_file_chooser() as chooser:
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
    return aid


def check_tiles(page, aid):
    """The Tiles view: drawn, drawn again for the hulls and for a quarter turn, and gone with Shift+N."""
    assets_side(page)
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').dblclick()
    page.wait_for_function('() => viewer.assetView.isOpen', timeout=60000)
    key(page, 'Shift+I')
    page.wait_for_function("() => viewer.assetView.info().tilesDrawn === 'boxes|24|0'", timeout=60000)
    assert page.evaluate("() => !document.querySelector('#editTiles').hidden && document.querySelector('#editTiles').classList.contains('on')")
    assert 'Tiles view' in page.locator('#dragHint').inner_text()
    page.locator('#assetPanel summary', has_text='Collision').click()
    page.locator('#assetPanel .seg button', has_text='Hulls').click()
    page.wait_for_function("() => viewer.assetView.info().tilesDrawn === 'hulls||0'", timeout=60000)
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


def check_exchange(ctx, page, aid, folder):
    """The model exported from its card, imported into a second library on a second server; imported there again after
    that library changed the model, the conflict kept as both."""
    assets_side(page)
    page.locator(f'#openAssetCards .card[data-id="{aid}"]').click()
    with page.expect_download() as download:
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
        import_file(other, bundle)
        row = other.locator(f'#assetImportFound .importrow[data-key="model/{aid}"]')
        assert row.locator('.bundlechoice button.on').inner_text() == 'Keep both', row.inner_text()
        assert 'Replace yours' in row.inner_text()
        other.locator('#assetImportOk').click()
        other.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
        assert sorted(m['id'] for m in listing(other)['models']) == [aid, f'{aid}-2'], listing(other)
        assert not errors, errors
    finally:
        if other is not None:
            other.close()
        smoke.stop_server(proc, log, port)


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
            check_place(page, aid)
            check_build(page)
            check_refused_and_restore(page, bad, aid)
            check_progress_and_cancel(page, large_file(Path(folder)))
            check_dropped(page, good)
            crate = check_reimport(page, Path(folder))
            check_tiles(page, crate)
            check_exchange(ctx, page, crate, Path(folder))
        assert not errors, errors
    finally:
        page.close()
