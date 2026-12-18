"""A placed model of the user's assets in the map view and the prefab builder (browser_smoke.py --only models; the asset
library plan, stage L2a). On the Bar: the Add panel's Models tab lists the generated model and finds it by its name,
a row puts it on the pointer and a click places it, twice; both draw in its own mesh, one geometry between them; one is
sized (its scale, never sizeBy) and mirrored (a factor's sign), undone and redone, moved; Select all of a kind takes
both; the project saved and opened again keeps each pose and number and draws both in their meshes. A model whose
asset is missing opens as its dashed box, is picked, says so, is refused by Drop to surface, and is saved with its
reference. In the builder: the model placed, sized, the prefab saved and opened again; the prefab placed on the Bar
draws it from its asset.

The model is generated (shared_fixtures.box_model) into the server's scratch assets folder by --all's models run
(fixture_assets), never the owner's: a server without it skips the check."""
import json
import sys
import time
from pathlib import Path

from browser_common import open_viewer, project_url, set_snap, skip, type_pose, type_project_name
from browser_walls import key

HERE = Path(__file__).resolve().parent
FIXTURE, NAME, MISSING = 'smoke-crate', 'Smoke crate', 'smoke-missing'

MODELS = """() => [...viewer.roots.values()].filter(r => !r.userData.deleted && r.userData.source.added?.generated?.kind === 'model')
  .map(r => r.userData.source.id)"""


def fixture_assets(folder):
    """The scratch assets folder `folder` with the generated model (a box a tile by two thirds of one, 32 units high:
    1.5 by 1 by 0.5 metres), once."""
    sys.path.insert(0, str(HERE.parent))
    sys.path.insert(0, str(HERE.parents[1] / 'tests'))
    import shared_fixtures as sf
    from asset_store import AssetStore
    store = AssetStore(Path(folder))
    if not store.record_path('model', FIXTURE).exists():
        store.import_model(sf.box_model(size=(1.5, 0.5, 1.0)), name=NAME, asset_id=FIXTURE, file_name='smoke-crate.glb',
                           tags=['Prop', 'Smoke'])


def view_click(page, fx, fy):
    box = page.locator('#viewport > canvas').bounding_box()
    page.mouse.move(box['x'] + box['width'] * fx, box['y'] + box['height'] * fy)
    page.wait_for_timeout(200)
    page.mouse.click(box['x'] + box['width'] * fx, box['y'] + box['height'] * fy)


def models_tab(page):
    """The Add panel shown on its Models tab, its rows read."""
    page.evaluate("() => { viewer.showPieces(true); viewer.setLibraryScope('models'); }")
    page.wait_for_function("() => document.querySelectorAll('#modelList .libitem').length > 0", timeout=60000)


def place_from_tab(page, at, count):
    """The model's row clicked, then the view at `at`: `count` models placed in all."""
    page.locator('#modelList .libitem', has_text=NAME).click()
    page.wait_for_function("() => viewer.placing()?.fromList", timeout=60000)
    assert f'Placing {NAME}' in page.locator('#dragHint').inner_text()      # (the placement banner: hints.js)
    view_click(page, *at)
    page.wait_for_function(f'() => ({MODELS})().length === {count}', timeout=60000)


def model_of(page, piece):
    return page.evaluate('id => viewer.modelOf(id)', piece)


def wait_drawn(page):
    page.wait_for_function('() => viewer.modelsReady()', timeout=60000)


def check_map(page, errors):
    models_tab(page)
    # the find box finds it by its name, and an empty find shows every model again
    page.locator('#modelFilter').fill('smoke cra')
    page.wait_for_function("() => document.querySelectorAll('#modelList .libitem').length === 1")
    page.locator('#modelFilter').fill('no such model')
    page.wait_for_function("() => document.querySelectorAll('#modelList .libitem').length === 0")
    page.locator('#modelFilter').fill('')
    row = page.locator('#modelList .libitem', has_text=NAME)
    assert '1 × 0.7 tiles' in row.inner_text(), row.inner_text()
    place_from_tab(page, (0.55, 0.55), 1)
    place_from_tab(page, (0.62, 0.6), 2)
    first, second = page.evaluate(MODELS)
    wait_drawn(page)
    a, b = model_of(page, first), model_of(page, second)
    assert not a['box'] and not b['box'] and a['mesh'] == b['mesh'], (a, b)
    assert page.evaluate('id => viewer.modelMeshReady(id)', first)
    # its panel: its name and revision, its Model section
    page.evaluate('id => viewer.select(id)', first)
    assert page.locator('#details h2').inner_text() == NAME
    assert 'Model · revision 1' in page.locator('#details .sub').inner_text()
    assert 'triangles' in page.locator('#modelFacts').inner_text() and page.locator('#modelBox').is_visible()
    # Select all of a kind: both, by the asset
    assert page.locator('#editKindCount').inner_text() == '2'
    # Size: its scale, never sizeBy; the other placement keeps its mesh
    # (snap off: the typed length is taken as it is, nothing rounded; the hook's typedSize types a length)
    set_snap(page, 'off')
    assert page.evaluate('() => viewer.sizeWhy()') is None
    assert page.evaluate('() => viewer.typedSize(0, 192)')
    page.wait_for_function('id => viewer.modelOf(id).generated.scale?.[0] === 2 && viewer.modelMeshReady(id)', arg=first, timeout=60000)
    assert page.evaluate('id => viewer.sizeOf(id)', first) is None
    assert model_of(page, second)['mesh'] == b['mesh'] and model_of(page, first)['mesh'] != b['mesh']
    assert 'another mesh' in page.locator('#modelExtra').inner_text()
    # Mirror (Alt+Y): one factor's sign; undone and redone
    key(page, 'Alt+y')
    page.wait_for_function('id => viewer.modelOf(id).generated.scale?.[1] === -1', arg=first, timeout=60000)
    key(page, 'Control+z')
    page.wait_for_function('id => viewer.modelOf(id).generated.scale?.[1] === 1', arg=first, timeout=60000)
    key(page, 'Control+y')
    page.wait_for_function('id => viewer.modelOf(id).generated.scale?.[1] === -1', arg=first, timeout=60000)
    type_pose(page, 'posX', 96)
    wait_drawn(page)
    assert 'drawn as its box' not in page.evaluate('() => viewer.dropToSurface().message')
    key(page, 'Control+z')
    return first, second


def check_saved(browser, page, errors, first, second):
    poses = {i: page.evaluate('id => ({ ...viewer.modelOf(id), matrix: viewer.roots.get(id).matrix.toArray() })', i) for i in (first, second)}
    key(page, 'Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Smoke models {int(time.time())}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('() => viewer.project()?.revision === 1 && !viewer.project().dirty', timeout=60000)
    pid = page.evaluate('viewer.project().id')
    doc = page.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json())", pid)
    saved = [a for a in doc['added'] if (a.get('generated') or {}).get('kind') == 'model']
    assert len(saved) == 2 and sorted(str(a['generated'].get('scale')) for a in saved) == ['None', '[2, -1, 1]'], saved
    # opened again: each pose and number kept, both drawn in their meshes
    again = open_viewer(browser, project_url(page, pid), errors)
    wait_drawn(again)
    ids = again.evaluate(MODELS)
    order = lambda t: json.dumps(t[0], sort_keys=True)      # noqa: E731
    now = sorted(((again.evaluate('id => viewer.modelOf(id).generated', i), again.evaluate('id => viewer.roots.get(id).matrix.toArray()', i))
                  for i in ids), key=order)
    was = sorted(((p['generated'], p['matrix']) for p in poses.values()), key=order)
    assert [n[0] for n in now] == [w[0] for w in was], (now, was)
    for (_, m1), (_, m2) in zip(now, was):
        assert all(abs(x - y) < 1e-3 for x, y in zip(m1, m2)), (m1, m2)
    assert all(not again.evaluate('id => viewer.modelOf(id).box', i) for i in ids)
    again.close()
    # its asset missing: opens as its box, picked, says so, Drop refuses it, saved with its reference
    status = page.evaluate("""async ([id, missing]) => {
      const doc = await (await fetch(`/projects/${id}/project.json`)).json();
      const m = doc.added.find(a => a.generated?.kind === 'model' && !a.generated.scale);
      m.generated.model.asset = missing;
      return (await fetch(`/projects/${id}/project.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ expectedRevision: doc.revision, document: doc }) })).status;
    }""", [pid, MISSING])
    assert status == 200
    gone = open_viewer(browser, project_url(page, pid), errors, expected=(404,))
    lost = gone.evaluate(f"() => ({MODELS})().find(id => viewer.modelOf(id).generated.model.asset === '{MISSING}')")
    assert lost and gone.evaluate('id => viewer.modelOf(id).box', lost)
    gone.evaluate('id => viewer.select(id)', lost)
    assert 'Missing' in gone.locator('#details .chips').inner_text() and gone.locator('#modelMissing').is_visible()
    assert 'drawn as its box' in gone.evaluate('() => viewer.dropToSurface().message')
    type_pose(gone, 'posY', 96)
    key(gone, 'Control+s')
    gone.wait_for_function('() => !viewer.project().dirty', timeout=60000)
    kept = gone.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json())", pid)
    assert MISSING in [a['generated']['model']['asset'] for a in kept['added'] if (a.get('generated') or {}).get('kind') == 'model']
    gone.close()


def check_builder(browser, page, errors):
    builder = open_viewer(browser, page.url.split('?')[0] + '?prefab=new', errors)
    models_tab(builder)
    place_from_tab(builder, (0.5, 0.55), 1)
    [piece] = builder.evaluate(MODELS)
    wait_drawn(builder)
    builder.evaluate('id => viewer.select(id)', piece)
    set_snap(builder, 'off')
    assert builder.evaluate('() => viewer.typedSize(2, 16)')
    builder.wait_for_function('id => viewer.modelOf(id).generated.scale?.[2] === 0.5', arg=piece, timeout=60000)
    name = f'Smoke model prefab {int(time.time())}'
    assert builder.evaluate('name => viewer.saveBuilder({name})', name)
    prefab_id = builder.evaluate('viewer.builderDocument().id')
    doc = builder.evaluate('id => viewer.prefabApi.load(id)', prefab_id)
    assert [p['generated']['scale'] for p in doc['pieces']] == [[1, 1, 0.5]] and doc['donors'] == [], doc
    builder.close()
    reopened = open_viewer(browser, page.url.split('?')[0] + f'?prefab={prefab_id}', errors)
    wait_drawn(reopened)
    [piece] = reopened.evaluate(MODELS)
    assert reopened.evaluate('id => viewer.modelOf(id).generated.scale', piece) == [1, 1, 0.5]
    reopened.close()
    # the prefab placed on the Bar: its model drawn from its asset
    before = len(page.evaluate(MODELS))
    summary = next(p for p in page.evaluate("fetch('/prefabs.json').then(r => r.json())")['prefabs'] if p['id'] == prefab_id)
    assert page.evaluate('p => viewer.choosePrefab(p).then(c => c?.entries.length)', summary) == 1
    view_click(page, 0.45, 0.45)
    page.wait_for_function(f'() => ({MODELS})().length === {before + 1}', timeout=60000)
    wait_drawn(page)


def check_models(ctx):
    errors = []
    page = open_viewer(ctx.browser, ctx.page.url, errors)
    listing = page.evaluate("fetch('/assets/models.json').then(r => r.json())")
    if not any(m['id'] == FIXTURE for m in listing.get('models', [])):
        return skip('models', 'needs the generated model in the server\'s assets (--all\'s models run makes it)', page, whole=True)
    if not ctx.args.projects:
        return skip('models', 'saves a project: needs --projects', page, whole=True)
    try:
        first, second = check_map(page, errors)
        check_saved(ctx.browser, page, errors, first, second)
        check_builder(ctx.browser, page, errors)
        assert not errors, errors
    finally:
        page.close()
