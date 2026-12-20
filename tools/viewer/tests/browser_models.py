"""A placed model of the user's assets in the map view and the prefab builder (browser_smoke.py --only models; the asset
library plan, stage L2a). On the Bar: the Add panel's Models tab lists the generated model and finds it by its name,
a row puts it on the pointer and a click places it, twice; both draw in its own mesh, one geometry between them; one is
sized (its scale, never sizeBy) and mirrored (a factor's sign), undone and redone, moved; Select all of a kind takes
both; the project saved and opened again keeps each pose and number and draws both in their meshes. A model whose
asset is missing opens as its dashed box, is picked, says so, is refused by Drop to surface, and is saved with its
reference. A model saved standing on floor 1 of the bar, its `from` naming the deck the map saves on floor 2, listed
in the cutaway on floor 1 by its own box, with the bar as the map has it and while the project changes it (KB-202). In
the builder: the model placed, sized, the prefab saved and opened again; the prefab placed on the Bar draws it from
its asset.

A placed model's baked light (stage L3a, check_light): two placements on the Bar, one sized and mirrored, saved; live
light and why before any Build (the Game look off, then no baked Build); a made-up baked Build of the project (the
page's routes answered here, as browser_build_light.py's: its light names each placement's part, its light layout the
server's own and its lightmap a lightmapped piece of the map's) lights both part by part in the Game look, marked 5 to
7, the Model section says so; a move or a size makes the moved one live at once and says why, Undo brings the Build's
light back. With a game install on the server, a real baked Build of the project does the same, and a quick Build after
it leaves both live, saying so; without one that part is skipped. In the builder a model says the builder draws live
light.

The model is generated (shared_fixtures.box_model) into the server's scratch assets folder by --all's models run
(fixture_assets), never the owner's: a server without it skips the check."""
import json
import sys
import time
from pathlib import Path

from browser_common import RUN, choose, open_viewer, project_url, set_snap, skip, type_pose, type_project_name
from browser_walls import key

HERE = Path(__file__).resolve().parent
FIXTURE, NAME, MISSING = 'smoke-crate', 'Smoke crate', 'smoke-missing'
PL = 'TheWorld.PersistentLevel.'
DECK = PL + 'XComLevelActor_4'      # (the Bar's deck: its map saves it on the bar's floor 2, where the rule gives 1)
LIGHT_BUILD = 'ModelLightSmoke-20261218-120000-0a1b2c3d'
# a part's mark at its first vertex (baked_light.js: 4 live, 5 to 7 a Build's lightmap)
MARK = "id => viewer.roots.get(id).userData.parts[0].geometry.attributes.bakedScale0?.getW(0) ?? null"
LIGHT = 'id => viewer.modelLight(id)'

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


def check_cutaway(browser, page, errors, pid):
    """KB-202, on the Bar: a model saved standing on floor 1 of the bar (XComBuildingVolume_0) alone, its record's
    `from` naming the deck XComLevelActor_4, which the map saves on floor 2 where the rule gives floor 1. The cutaway
    lists it on floor 1 by its own box, with the bar as the map has it and while the project changes the bar, as the
    Build does (tools/bake/tests/test_model_floors.py's EditDeck): never the deck's listing carried."""
    if page.evaluate('viewer.data.name') != 'URB_Bar':
        return skip('models', 'a model on the bar\'s deck in the cutaway: URB_Bar only')
    deck = page.evaluate(f"""() => {{ const o = [...viewer.roots.values()].map(r => r.userData.source)
      .find(o => o.actor === '{DECK}' && !o.added); return o && {{ id: o.id, component: o.component, floors: o.floors }}; }}""")
    bar = page.evaluate(f"() => viewer.data.buildings.find(b => (b.name ?? b.actor) === '{PL}XComBuildingVolume_0')?.id")
    if not deck or [(l['building'], l['floor']) for l in deck['floors']] != [(bar, 2)]:
        return skip('models', 'a model on the bar\'s deck in the cutaway: the deck is not saved on the bar\'s floor 2 in this export')
    status = page.evaluate("""async ([pid, asset, deck, component]) => {
      const doc = await (await fetch(`/projects/${pid}/project.json`)).json();
      doc.added.push({ id: crypto.randomUUID(), actor: `${deck}_copy1`, from: { package: 'URB_Bar', level: 'base', actor: deck },
                       components: [component], location: [-1000, 600, 220], rotation: [0, 0, 0], prefab: null, partner: null,
                       generated: { kind: 'model', version: 1, model: { asset, revision: 1 } } });
      return (await fetch(`/projects/${pid}/project.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ expectedRevision: doc.revision, document: doc }) })).status;
    }""", [pid, FIXTURE, DECK, deck['component']])
    assert status == 200, status
    again = open_viewer(browser, project_url(page, pid), errors, expected=(404,))
    try:
        wait_drawn(again)
        model = again.evaluate(f"() => ({MODELS})().find(id => viewer.modelOf(id).from?.actor === '{DECK}')")
        assert model, again.evaluate(MODELS)
        listed = lambda: sorted((l['building'], l['floor'], l['cutdownFloor']) for l in again.evaluate('id => viewer.listingsNow(id)', model))  # noqa: E731
        # (the bar as the map has it: by the model's own box, floors.js madeShapeListings)
        assert listed() == [(bar, 1, 0)], listed()
        # the bar changed (its top floor's first box a tile longer): the project's listing, still floor 1
        again.evaluate('viewer.setVolumesShown(true)')
        top = again.evaluate(f"""() => [...viewer.volumeRoots.values()].filter(r => r.userData.volume.building === 'map:PersistentLevel.XComBuildingVolume_0'
          && !r.userData.deleted).sort((a, b) => b.userData.volume.floor - a.userData.volume.floor).map(r => [r.userData.source.id, viewer.volumeBox(r)])[0]""")
        again.evaluate('([id, b]) => viewer.putVolume(id, [b[0], b[1], b[2], b[3] + 96, b[4], b[5]])', top)
        assert again.evaluate('viewer.mapEdits()')['changed'] == ['map:PersistentLevel.XComBuildingVolume_0'], again.evaluate('viewer.mapEdits()')
        assert listed() == [('project:map:PersistentLevel.XComBuildingVolume_0', 1, 0)], listed()
        key(again, 'Control+z')
        again.evaluate('viewer.setVolumesShown(false)')
        assert listed() == [(bar, 1, 0)], listed()
    finally:
        again.close()


def light_of(page, piece):
    return page.evaluate(LIGHT, piece)


def wait_light(page, piece, test, timeout=60000):
    """Until the placement's light state (viewer.modelLight) passes `test` (JavaScript over `s`)."""
    try:
        page.wait_for_function(f'id => {{ const s = viewer.modelLight(id); return {test}; }}', arg=piece, timeout=timeout)
    except Exception as error:
        raise AssertionError(f'{piece}: not {test} but {light_of(page, piece)}') from error
    return light_of(page, piece)


def made_up_light(page, doc, actors):
    """A baked Build's light of the saved project `doc` as build-light.json gives it (build_light.py), made up: each
    placed model's one part a built actor of its own, its light layout the server's own for the asset and scale it is
    drawn at (model_light.py), its lightmap a lightmapped piece of the map's in atlases of the Build's (the map's
    files under names of the Build's)."""
    template = page.evaluate("""() => { const o = viewer.data.objects.find(o => o.lightmap && !o.hidden && o.layer === 'base');
      const t = viewer.data.textures;
      return o ? [o.lightmap, { colour: t[o.lightmap.colour], directions: t[o.lightmap.directions] }] : null; }""")
    if not template:
        return None
    lightmap, textures = template
    placements, built_actors, records = [], {}, {}
    for k, actor in enumerate(actors):
        rec = next(a for a in doc['added'] if a['actor'] == actor)
        scale = ','.join(str(v) for v in (rec['generated'].get('scale') or [1, 1, 1]))
        layout = page.evaluate("s => fetch(`/assets/models/smoke-crate/light.json?scale=${s}`).then(r => r.json())", scale)
        built = PL + 'XComLevelActor_%d' % (9100 + k)
        built_actors[rec['actor']] = built
        parts = []
        for c in layout['cuts']:
            component = built + '.StaticMeshComponent_%d' % c['cut']
            records[component] = dict(lightmap=dict(lightmap, colour='build-901', directions='build-902'), sunIrrelevant=True)
            parts.append(dict(cut=c['cut'], actor=built, component=component, layout=c['layout'], rect=c['rect'], triangles=c['triangles']))
        placements.append(dict(placement=rec['id'], actor=rec['actor'], asset=FIXTURE, digest=layout['digest'],
                               scale=layout['scale'], key=layout['key'], parts=parts))
    return dict(buildId=LIGHT_BUILD, builtAt='2026-12-18T12:00:00', revision=doc['revision'], map=page.evaluate('viewer.data.name'),
                actors=built_actors, project=doc, models=dict(version=1, placements=placements), pieces=records,
                textures={'build-901': dict(textures['colour'], name='ModelLightSmokeColour'),
                          'build-902': dict(textures['directions'], name='ModelLightSmokeDirections')},
                base='/cache/%s/' % page.evaluate('encodeURIComponent(viewer.mapId)'))


def pieces_of(page, actors):
    """The page's ids of the placements of these actors (a page gives an added piece an id of its own as it opens)."""
    return page.evaluate('actors => actors.map(a => [...viewer.roots.values()].find(r => r.userData.source.actor === a)?.userData.source.id ?? null)',
                         actors)


def open_project(browser, url, errors, pid):
    page = open_viewer(browser, url, errors)
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id", arg=pid, timeout=120000)
    return page


def check_made_up_light(browser, url, errors, pid, actors):
    """The page's binding on a made-up baked Build of the project (no game install needed): both placements lit by its
    light part by part, the moved or sized one live at once and why, Undo bringing the Build's light back."""
    page = open_project(browser, url, errors, pid)
    doc = page.evaluate("id => fetch(`/projects/${id}/project.json`).then(r => r.json())", pid)
    light = made_up_light(page, doc, actors)
    if light is None:
        return skip('models', 'the map\'s export has no lightmaps: the made-up Build\'s light is not drawn', page)

    def status(route):
        route.fulfill(json=dict(state='idle', job=None, busy=False, output='', package=dict(
            folder='', buildId=LIGHT_BUILD, builtAt=light['builtAt'], seconds=60, quick=False, times=dict(full=60), foreignPieces=0,
            foreignEffects=0, donors=[], revision=doc['revision'], files=[], light=True)))
    page.route('**/projects/*/build.json', status)
    page.route('**/projects/*/build-light.json', lambda route: route.fulfill(json=light))
    page.reload()
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id", arg=pid, timeout=120000)
    wait_drawn(page)
    pieces = pieces_of(page, actors)
    choose(page, 'lighting', 'game')
    for piece in pieces:
        s = wait_light(page, piece, 's.baked', 120000)
        assert s['parts'] and s['words'].startswith("Baked light: the last Build's"), s
    page.wait_for_function('viewer.post.baked()?.build?.models === 2', timeout=60000)
    for piece in pieces:
        assert 5 <= page.evaluate(MARK, piece) <= 7, (piece, page.evaluate(MARK, piece))
    first = pieces[0]
    page.evaluate('id => viewer.select(id)', first)
    assert page.locator('#modelLight').inner_text().startswith("Baked light: the last Build's")
    # moved since: live at once, and why; Undo: the Build's light again
    type_pose(page, 'posX', 48)
    s = wait_light(page, first, "s.reason === 'moved'")
    assert page.evaluate(MARK, first) == 4 and 'moved or turned since the last Build' in page.locator('#modelLight').inner_text(), s
    assert light_of(page, pieces[1])['baked']
    key(page, 'Control+z')
    wait_light(page, first, 's.baked')
    assert 5 <= page.evaluate(MARK, first) <= 7
    # sized since: its scale is not the one built, so its light is not drawn on it
    set_snap(page, 'off')
    assert page.evaluate('() => viewer.typedSize(2, 64)')
    wait_light(page, first, "s.reason === 'sized'")
    assert page.evaluate(MARK, first) == 4
    key(page, 'Control+z')
    wait_light(page, first, 's.baked')
    page.close()


def wait_build(page, pid, quick, before, timeout=600):
    """A Build of the project started on the server and waited for: its package's summary once it is the new one."""
    status = page.evaluate("([id, quick]) => fetch(`/projects/${id}/build`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, "
                           "body: JSON.stringify(quick ? { quick: true } : {}) }).then(r => r.status)", [pid, quick])
    assert status == 202, status
    end = time.time() + timeout
    while time.time() < end:
        got = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", pid)
        if got['state'] not in ('running', 'queued') and (got.get('package') or {}).get('buildId') not in (None, before):
            return got['package']
        if got['state'] == 'failed' or (got.get('job') or {}).get('state') == 'failed':
            raise AssertionError(f"the Build failed: {(got.get('job') or {}).get('lines', [])[-5:]}")
        page.wait_for_timeout(2000)
    raise AssertionError('the Build did not end in %d s' % timeout)


def check_real_build(browser, url, errors, pid, actors):
    """With a game install on the server: a real baked Build of the project lights both placements by its own light
    part by part; a quick Build after it leaves both live, saying it was a quick build."""
    page = open_project(browser, url, errors, pid)
    game = page.evaluate("fetch('/setup.json?checks=0').then(r => r.ok ? r.json() : null).then(s => s?.game?.folder ?? null)")
    if not game:
        return skip('models', 'a real baked Build of placed models needs a game install on the server (the made-up Build\'s light was drawn)', page)
    package = wait_build(page, pid, False, None)
    assert not package['quick'] and package.get('light'), package
    light = page.evaluate("id => fetch(`/projects/${id}/build-light.json`).then(r => r.json())", pid)
    assert len(light['models']['placements']) == 2, light.get('models')
    page.reload()
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id", arg=pid, timeout=120000)
    wait_drawn(page)
    pieces = pieces_of(page, actors)
    choose(page, 'lighting', 'game')
    for piece in pieces:
        s = wait_light(page, piece, 's.baked', 180000)
        assert 5 <= page.evaluate(MARK, piece) <= 7, (piece, s)
    package = wait_build(page, pid, True, package['buildId'])
    assert package['quick'], package
    page.reload()
    page.wait_for_function("id => window.viewer && document.querySelector('#loading').hidden && viewer.project()?.id === id", arg=pid, timeout=120000)
    wait_drawn(page)
    pieces = pieces_of(page, actors)
    choose(page, 'lighting', 'game')
    for piece in pieces:
        wait_light(page, piece, "s.reason === 'quick'", 120000)
    page.evaluate('id => viewer.select(id)', pieces[0])
    assert 'a quick build' in page.locator('#modelLight').inner_text()
    page.close()


def check_light(browser, page, errors):
    """Stage L3a: two placements, the second sized and mirrored, saved; live light and why before a Build; then the
    made-up Build's light, and a real one where the server has a game install (the module's notes)."""
    # (the map alone, not the project the page saved by now)
    fresh = open_viewer(browser, page.url.split('?')[0] + f"?map={page.evaluate('viewer.mapId')}", errors)
    models_tab(fresh)
    place_from_tab(fresh, (0.55, 0.55), 1)
    place_from_tab(fresh, (0.68, 0.62), 2)
    pieces = fresh.evaluate(MODELS)
    wait_drawn(fresh)
    fresh.evaluate('id => viewer.select(id)', pieces[1])
    set_snap(fresh, 'off')
    assert fresh.evaluate('() => viewer.typedSize(0, 192)')
    fresh.wait_for_function('id => viewer.modelOf(id).generated.scale?.[0] === 2 && viewer.modelMeshReady(id)', arg=pieces[1], timeout=60000)
    key(fresh, 'Alt+y')
    fresh.wait_for_function('id => viewer.modelOf(id).generated.scale?.[1] === -1 && viewer.modelMeshReady(id)', arg=pieces[1], timeout=60000)
    # each copied from a piece with a texture lightmap, so that a baked Build gives it a lightmap of its own (F-572)
    assert all(fresh.evaluate("id => { const a = viewer.roots.get(id).userData.source.added.from.actor;"
                              " return Boolean(viewer.data.objects.find(o => o.actor === a && o.layer === 'base')?.lightmap); }", p)
               for p in pieces), 'a model on a donor with no lightmap'
    # before any Build: live, and why (the Game look off; then no baked Build of a project not saved yet)
    assert light_of(fresh, pieces[0])['reason'] == 'look'
    fresh.evaluate('id => viewer.select(id)', pieces[0])
    assert fresh.locator('#modelLight').inner_text() == 'Live light: the Game look draws a baked Build\'s light'
    key(fresh, 'Control+s')
    fresh.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(fresh, f'Smoke model light {RUN}')
    fresh.locator('#fileName').press('Enter')
    fresh.wait_for_function('() => viewer.project()?.revision === 1 && !viewer.project().dirty', timeout=60000)
    pid = fresh.evaluate('viewer.project().id')
    actors = fresh.evaluate('ids => ids.map(id => viewer.roots.get(id).userData.source.actor)', pieces)
    choose(fresh, 'lighting', 'game')
    for piece in pieces:
        wait_light(fresh, piece, "s.reason === 'unbuilt'")
    assert 'the project has no baked Build' in fresh.locator('#modelLight').inner_text()
    fresh.close()
    url = project_url(page, pid)
    check_made_up_light(browser, url, errors, pid, actors)
    check_real_build(browser, url, errors, pid, actors)


def check_builder(browser, page, errors):
    builder = open_viewer(browser, page.url.split('?')[0] + '?prefab=new', errors)
    models_tab(builder)
    place_from_tab(builder, (0.5, 0.55), 1)
    [piece] = builder.evaluate(MODELS)
    wait_drawn(builder)
    # (the builder draws live light: a prefab's test build is not drawn there; placed in a map, the map's Build's)
    assert light_of(builder, piece)['reason'] == 'builder'
    builder.evaluate('id => viewer.select(id)', piece)
    assert 'prefab builder draws live light' in builder.locator('#modelLight').inner_text()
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
        check_cutaway(ctx.browser, page, errors, page.evaluate('viewer.project().id'))
        check_builder(ctx.browser, page, errors)
        check_light(ctx.browser, page, errors)
        assert not errors, errors
    finally:
        page.close()
