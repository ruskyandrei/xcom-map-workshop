"""Pictures of one of the workspace's models in the editor's asset view (the asset library plan, 22.2, stage L3b),
taken in the editor's own page on the workspace's test server, as `shots prefab` takes a prefab:

    mapmaker shots asset <id> [--type model|material] [--map <map>] [--light stage|map] [--turn <0-7>] [--baked] [--wreck]

A material made from pictures is taken in the material view instead (material_shots.py: its samples).

Each picture is the asset view's canvas with its panels, gizmos and the stage light's markers put away:

    game.png        the Game look from the battle camera at the game's own zoom
    game-close.png  the Game look from the battle camera as near as the game's zoom goes with the model in sight
    source.png      the Source look (the file as a glTF viewer draws it), near
    collision.png   the Collision view, near
    tiles.png       the Tiles view (the forecast, or a Bake preview's build's tiles), near
    lightmap.png    the Lightmap view at the model's density, near
    baked.png, baked-close.png (--baked)
                    the Game look lit by a Bake preview: the Build's relight of the model alone on the blank stage,
                    under the light chosen; a kept preview of the same inputs is taken as it is, else one is baked
                    (it takes a Build's time: the answer says how long)
    wreck.png (--wreck, a model that leaves a wreck)
                    the Wreck view, near: the wreck solid where it stands against the model (its offset), the whole
                    model as an outline, and the wreck's tiles and cover on the floor (asset_wreck_view.js)

The light is the stage's own (its sun at its start, no fill but the floor's), or with --light map the map's the page
opens (--map), as its view draws it. A Bake preview always bakes on the blank stage: with --light map it bakes the
map's sun there, not its sky light, its scenery's shade or its lamps, and the answer says so. The pictures go into study/asset-<id>/<moment>/ with
shots.json listing each one's look, view, camera and light, and a contact sheet.
"""
import time

from command_results import FAILED, UNAVAILABLE, USAGE, Result, Stop, progress
import game_scene
import map_pictures
import workspace

WIDTH, HEIGHT = 1600, 1000      # the page's size; the pictures are its view, the editor's panels hidden
BAKE_SECONDS = 1800             # the longest a Bake preview is waited for

# The asset view opened on a model, once its file, its layout, its solids and its forecast are read.
OPEN = """
const [id] = arg;
await viewer.assetView.open(id);
const end = performance.now() + 120000;
const opened = () => { const i = viewer.assetView.info(); return i && i.id === id && ['ready', 'failed'].includes(i.source.status); };
while (!opened()) {
  if (performance.now() > end) throw Error('the asset view did not open ' + id + ' in two minutes');
  await new Promise(resolve => setTimeout(resolve, 100));
}
// (the Build's counts of the mesh come with its light layout: waited for a while, the pictures taken without them)
const counted = performance.now() + 30000;
while (viewer.assetView.info().counts === null && performance.now() < counted) await new Promise(resolve => setTimeout(resolve, 100));
const i = viewer.assetView.info();
return {id: i.id, revision: i.revision, box: i.box, counts: i.counts, notes: i.notes, source: i.source, stage: i.stage};
"""

# The view made ready for pictures: the editor's panels hidden (the picture is the canvas), the gizmos and the stage
# light's markers put away, the light as asked. Gives the canvas's place.
READY = """
const [mode] = arg;
if (!document.getElementById('mapmakerShots')) {
  const style = document.createElement('style');
  style.id = 'mapmakerShots';
  style.textContent = '#viewport > :not(canvas) { visibility: hidden !important; }';
  document.head.append(style);
}
viewer.assetView.stageLight.setMode(mode);
viewer.assetView.forPicture(true);
const r = viewer.renderer.domElement.getBoundingClientRect();
return {canvas: {x: r.left, y: r.top, width: r.width, height: r.height}, stage: viewer.assetView.info().stage};
"""

# One picture's view: its look, its view (none, collision, tiles, lightmap) and the battle camera's turn and zoom;
# waited for until what it shows is drawn. Gives what the page did.
SHOT = """
const [look, view, turn, zoom] = arg;
const av = viewer.assetView;
const button = document.querySelector(`#lighting button[data-value="${look}"]`);
if (!button) throw Error('the Look has no ' + look);
if (!button.classList.contains('on')) button.click();
av.setCollision(view === 'collision'); av.setTiles(view === 'tiles'); av.setLightmap(view === 'lightmap'); av.setWreck(view === 'wreck');
av.forPicture(true);
const camera = av.gameCamera({turn, zoom});
const end = performance.now() + 120000;
const ready = () => { const i = av.info();
  // (the sun's shadow drawn for the light and the model as they are now; the Source look draws its file without it)
  if (look !== 'source' && i.stage?.shadows === 'asked') return false;
  if (view === 'lightmap') return Boolean(i.lightmap && (i.lightmap.drawn >= 1 || i.lightmap.error));
  if (view === 'tiles') return i.tilesDrawn !== null;
  if (view === 'wreck') return i.breaking.wreckView.drawn && i.breaking.wreckView.wreckForecast;
  if (look === 'source') return i.source.status !== 'loading';
  return true; };
while (!ready()) {
  if (performance.now() > end) return {late: 'the ' + (view || look) + ' picture was not drawn in two minutes'};
  await new Promise(resolve => setTimeout(resolve, 100));
}
if (look === 'game') {
  while (!viewer.post.ready()) {
    if (performance.now() > end) return {late: 'the Game look\\'s shaders were not ready in two minutes'};
    await new Promise(resolve => requestAnimationFrame(resolve));
  }
}
for (let k = 0; k < 4; k++) await new Promise(resolve => requestAnimationFrame(resolve));
const i = av.info();
return {look: document.getElementById('lighting').value, camera, lightmap: i.lightmap, source: i.source, builtTiles: i.builtTiles !== null,
        wreck: view === 'wreck' ? {wreck: i.breaking.wreckView.wreck, offset: i.breaking.wreckView.offset, tiles: i.breaking.wreckView.forecasts.wreck} : null,
        bakePreview: {shown: i.bakePreview.shown, chip: i.bakePreview.chip, stale: i.bakePreview.stale},
        calls: viewer.renderer.info.render.calls};
"""

# A Bake preview of the model as it is: a kept one of the same inputs taken, else one baked and waited for.
BAKE = """
const [seconds] = arg;
const av = viewer.assetView;
const end = performance.now() + seconds * 1000;
const wait = async test => { while (!test()) {
  if (performance.now() > end) return false;
  await new Promise(resolve => setTimeout(resolve, 250)); } return true; };
// (the button finds a kept one of the same inputs, else starts a job)
let b = av.info().bakePreview;
if (!b.shown) {
  document.getElementById('assetBake').click();
  await wait(() => av.info().bakePreview.job?.state === 'running' || av.info().bakePreview.shown || av.info().bakePreview.error);
  if (!await wait(() => { const x = av.info().bakePreview; return !x.job && (x.shown || x.error); }))
    return {late: true, info: av.info().bakePreview};
}
b = av.info().bakePreview;
return {shown: b.shown, error: b.error, key: b.key, chip: b.chip, light: b.light, tiles: b.tiles, estimate: b.estimate};
"""

SETS = (
    dict(out='game.png', look='game', view=None, zoom=1, what='the Game look from the battle camera at the game\'s own zoom'),
    dict(out='game-close.png', look='game', view=None, zoom='fit', what='the Game look from the battle camera, near'),
    dict(out='source.png', look='source', view=None, zoom='fit', what='the Source look: the file as a glTF viewer draws it'),
    dict(out='collision.png', look='neutral', view='collision', zoom='fit', what='the Collision view'),
    dict(out='tiles.png', look='neutral', view='tiles', zoom='fit', what='the Tiles view'),
    dict(out='lightmap.png', look='neutral', view='lightmap', zoom='fit', what='the Lightmap view at the model\'s density'),
)
BAKED = (
    dict(out='baked.png', look='game', view=None, zoom=1, what='lit by a Bake preview, from the battle camera at the game\'s own zoom'),
    dict(out='baked-close.png', look='game', view=None, zoom='fit', what='lit by a Bake preview, near'),
)
WRECK = (
    dict(out='wreck.png', look='neutral', view='wreck', zoom='fit', what='the Wreck view: its wreck where it stands against the model, '
         'and the wreck\'s tiles and cover'),
)


def take(page, canvas, shot, turn, path):
    """One picture: the view set as `shot` says, waited for and kept as `path`. Gives what the page did."""
    got = page.run(SHOT, [shot['look'], shot['view'], turn, shot['zoom']])
    if got.get('late'):
        raise Stop(FAILED, '%s: %s' % (shot['out'], got['late']))
    path.parent.mkdir(parents=True, exist_ok=True)
    page.page.screenshot(path=str(path), clip=dict(x=canvas['x'], y=canvas['y'], width=canvas['width'], height=canvas['height']))
    return got


def chosen_map(client, asked):
    """The map the page opens beneath the model: the one asked for (prepared), else the blank stage if prepared,
    else the first prepared map. A new map's blank base (`blankBase`) opens only with its project, so it is never
    chosen, and one asked for is refused at once (the page would ask for another map and wait)."""
    if asked:
        entry = game_scene.listed(client, asked)
        if entry.get('blankBase'):
            raise Stop(USAGE, 'the map %s is a new map\'s blank base: the editor opens it only with its project, not '
                       'beneath an asset' % entry['id'], code='blank-base', next='mapmaker shots asset <id> --map CB2_MP_Blank '
                       '(after mapmaker prepare CB2_MP_Blank), or another prepared map')
        if not entry.get('ready') or entry.get('outdated'):
            raise Stop(UNAVAILABLE, 'the map %s is not prepared in this workspace' % entry['id'], code='not-prepared',
                       next='mapmaker prepare %s' % entry['id'])
        return entry['id']
    listed = [m for m in client.get('/maps.json').get('maps') or [] if m.get('ready') and not m.get('outdated')]
    maps = [m for m in listed if not m.get('blankBase')]
    if not maps:
        raise Stop(UNAVAILABLE, 'no map is prepared in this workspace%s: the asset view opens over one' % (
            ' but a new map\'s blank base, which the editor opens only with its project' if listed else ''),
            code='not-prepared', next='mapmaker prepare CB2_MP_Blank')
    blank = next((m for m in maps if m['id'].lower() == 'cb2_mp_blank'), None)
    return (blank or maps[0])['id']


def run_asset(args):
    """`shots asset <id>`: a model of the workspace's assets in the asset view (the module's notes)."""
    import workspace_server
    from page_runner import PageSession
    if args.turn is not None and not 0 <= args.turn <= 7:
        raise Stop(USAGE, '--turn is one of the battle camera\'s eight turns, 0 to 7')
    ws = workspace.current(args)
    with workspace_server.session(ws, timeout=600) as client:
        models = (client.get('/assets/models.json').get('models') or []) if args.type != 'material' else []
        found = next((m for m in models if m.get('id') == args.id), None)
        if found is None and args.type != 'model':
            materials = client.get('/assets/materials.json').get('materials') or []
            if any(m.get('id') == args.id for m in materials):
                import material_shots
                return material_shots.run_material(args, client, ws, chosen_map(client, args.map))
        if found is None:
            raise Stop(UNAVAILABLE, 'the workspace has no %s %s' % (args.type or 'model or material', args.id), code='no-asset',
                       next='mapmaker asset list')
        if getattr(args, 'wreck', False) and not ((found.get('breaks') or {}).get('wreck')):
            raise Stop(USAGE, 'the model %s leaves no wreck when it breaks: --wreck takes the Wreck view of one that does' % args.id,
                       code='no-wreck', next='mapmaker asset set %s --wreck <another model\'s id>' % args.id)
        map_id = chosen_map(client, args.map)
        folder = map_pictures.study_folder(ws, 'asset-' + args.id)
        result = Result('shots asset', args.id)
        light = args.light or 'stage'
        turn = args.turn or 0
        taken, listing = [], []
        with PageSession(client, WIDTH, HEIGHT) as page:
            page.open(map_id)
            opened = page.run(OPEN, [args.id])
            canvas = page.run(READY, [light])['canvas']
            if not canvas['width'] or not canvas['height']:
                raise Stop(FAILED, 'the editor\'s view has no size in the headless page')
            shots = list(SETS)
            baked = None
            if args.baked:
                progress('  a Bake preview (a kept one is taken as it is; a new one takes a Build\'s time)')
                started = time.time()
                baked = page.run(BAKE, [args.timeout])
                if baked.get('late'):
                    raise Stop(FAILED, 'the Bake preview did not end in %d seconds' % args.timeout, code='bake-late',
                               next='mapmaker shots asset %s --baked --timeout <seconds>' % args.id)
                if baked.get('error') or not baked.get('shown'):
                    raise Stop(FAILED, 'the Bake preview failed: %s' % (baked.get('error') or 'it lit nothing'), code='bake-failed')
                baked['seconds'] = round(time.time() - started, 1)
                shots += list(BAKED)
            if getattr(args, 'wreck', False):
                shots += list(WRECK)
            for shot in shots:
                progress('  %s' % shot['out'])
                path = folder / 'shots' / shot['out']
                got = take(page, canvas, shot, turn, path)
                entry = dict(out=shot['out'], file='shots/' + shot['out'], what=shot['what'], look=got['look'], view=shot['view'],
                             camera=dict(turn=turn, zoom=got['camera']['zoom'], fov=round(got['camera']['fov'], 4)),
                             light=light, baked=bool(got['bakePreview']['shown']))
                if shot['look'] == 'source' and got['source'].get('error'):
                    entry['note'] = 'the Source look could not read the file: %s' % got['source']['error']
                if shot['view'] == 'tiles':
                    entry['tiles'] = 'the Bake preview\'s build' if got['builtTiles'] else 'the forecast'
                if shot['view'] == 'wreck':
                    entry['wreck'] = got.get('wreck')
                if shot['view'] == 'lightmap' and got.get('lightmap'):
                    entry['lightmap'] = {k: got['lightmap'].get(k) for k in ('density', 'cuts', 'charts', 'edges', 'error')}
                listing.append(entry)
                taken.append((entry, path))
            page.run('viewer.assetView.forPicture(false);')
        map_pictures.map_runs.write_json(folder / 'shots.json', dict(
            asset=args.id, revision=opened['revision'], map=map_id, light=light, turn=turn,
            counts=opened.get('counts'), notes=opened.get('notes'), bakePreview=baked, preview=PREVIEW, shots=listing))
    for entry, path in taken:
        result.keep(path, '%s (%s look)' % (entry['what'], entry['look']))
        if map_pictures.plain(path):
            result.warn('blank-picture', '%s is all of one colour: the view drew nothing there' % path.name, entry['out'])
        if entry.get('note'):
            result.note('picture', entry['note'], entry['out'])
    if args.baked and args.light == 'map':
        result.note('baked-stage', 'a Bake preview bakes on the blank stage: under --light map it bakes the map\'s sun there, '
                    'not its sky light, its scenery\'s shade or its lamps')
    result.keep(folder / 'shots.json', 'the shot list')
    sheet = map_pictures.contact_sheet([(p, '%s [%s look]' % (e['what'], e['look'])) for e, p in taken], folder / 'sheet.png',
                                       'Model %s in the asset view: the editor\'s preview, not the game' % args.id)
    result.keep(sheet, 'the contact sheet')
    result.revision = opened['revision']
    result.summary = '%d picture(s) of the model %s (revision %d) in %s, over %s%s.' % (
        len(taken), args.id, opened['revision'], folder, map_id,
        ', with a Bake preview (%s s)' % baked['seconds'] if baked else '')
    result.data.update(folder=str(folder), map=map_id, light=light, turn=turn,
                       shots=listing, counts=opened.get('counts'), bakePreview=baked)
    return result


PREVIEW = ('Pictures of the editor\'s asset view, not of the game: the Game look is the editor\'s likeness of the game\'s '
           'light, the Source look the file as a glTF viewer draws it, and a Bake preview the Build\'s own relight of the '
           'model alone on the blank stage.')


def add_commands(commands):
    p = commands.leaf('asset', run_asset, 'A model of the workspace in the asset view (its looks, views and a Bake preview), '
                      'or a material made from pictures in the material view (its samples)',
                      group='shots', description='Open one of the workspace\'s models in the editor\'s asset view and take it '
                      'in the Game look from the battle camera (at the game\'s own zoom and near), in the Source look (the '
                      'file as a glTF viewer draws it), and in the Collision, Tiles and Lightmap views, with a contact sheet. '
                      '--baked also lights it by a Bake preview (the Build\'s relight of the model alone on the blank stage; '
                      'a kept one of the same inputs is taken as it is, else one is baked, which takes a Build\'s time) and '
                      'takes it so. --wreck also takes the Wreck view of a model that leaves a wreck: the wreck where it stands '
                      'against the model, and its tiles and cover. A material made from pictures is taken in the material view: '
                      'its wall panel (a band at its foot), floor slab and ground patch as the Build writes them, in the Game '
                      'look from the battle camera and near each sample, and in the Neutral look. The pictures go into '
                      'study/asset-<id>/<moment>/, listed in its shots.json.')
    p.add_argument('id', help='the model\'s or material\'s id (mapmaker asset list)')
    p.add_argument('--type', choices=('model', 'material'), help='its kind (default: a model, or a material of that id)')
    p.add_argument('--map', help='the prepared map the page opens beneath the model (default: the blank stage, CB2_MP_Blank, '
                   'if prepared, else the first prepared map); its light is the one --light map takes')
    p.add_argument('--light', choices=('stage', 'map'), help='the stage\'s own light (the default) or the map\'s, as its view '
                   'draws it')
    p.add_argument('--turn', type=int, help='the battle camera\'s turn, 0 to 7 (45 degrees each; default 0)')
    p.add_argument('--baked', action='store_true', help='light the model by a Bake preview too (on the blank stage, under '
                   'the stage\'s sun or with --light map the map\'s)')
    p.add_argument('--wreck', action='store_true', help='take the Wreck view too (a model that leaves a wreck): its wreck where '
                   'it stands against the model, its offset, and the wreck\'s tiles and cover')
    p.add_argument('--timeout', type=int, default=BAKE_SECONDS, help='how long a Bake preview is waited for, in seconds '
                   '(default %d)' % BAKE_SECONDS)
