"""Pictures of one of the workspace's materials made from pictures in the editor's material view (the asset library
plan, stage L4b), taken in the editor's own page on the workspace's test server, as `shots asset` takes a model:

    mapmaker shots asset <material id> [--map <map>] [--light stage|map] [--turn <0-7>]

The view draws the material on its three samples as the Build writes them: a wall panel with a band at its foot (the
band along the wall and fitted once up it for a material mapped Along), a floor slab and a patch of ground. Each
picture is the view's canvas with its panels, its repeat boxes and the stage light's markers put away:

    game.png        the Game look from the battle camera at the game's own zoom, the three samples
    game-close.png  the Game look from the battle camera as near as the samples allow
    wall.png        the Game look near the wall panel, square to its face (its band at its foot)
    floor.png       the Game look near the floor slab, from above
    ground.png      the Game look near the ground patch, from above
    neutral.png     the Neutral look from the battle camera, near: the material's colours under a plain light

The light is the stage's own (its sun at its start, no fill but the floor's), or with --light map the map's the page
opens (--map), as the view draws it. The pictures go into study/asset-<id>/<moment>/ with shots.json listing each one's
look, camera and light, the material's repeat, mapping and weight, and a contact sheet.
"""
from command_results import FAILED, USAGE, Result, Stop, progress
import map_pictures

WIDTH, HEIGHT = 1600, 1000      # the page's size; the pictures are its view, the editor's panels hidden

# The material view opened on a saved material, once its page record is read and its samples are drawn in it.
OPEN = """
const [id] = arg;
if (!await viewer.materialView.open(id)) throw Error('the material view did not open ' + id + ': ' + (document.getElementById('banner')?.textContent ?? ''));
const end = performance.now() + 120000;
while (!viewer.materialView.info()?.drawnNow) {
  if (performance.now() > end) throw Error('the material view did not draw ' + id + ' in two minutes: ' + (viewer.materialView.info()?.drawError ?? ''));
  await new Promise(resolve => setTimeout(resolve, 100));
}
const i = viewer.materialView.info();
return {id: i.id, revision: i.revision, edit: i.edit, page: i.page};
"""

# The view made ready for pictures: the editor's panels hidden (the picture is the canvas), the repeat boxes and the
# stage light's markers put away, the light as asked. Gives the canvas's place.
READY = """
const [mode] = arg;
if (!document.getElementById('mapmakerShots')) {
  const style = document.createElement('style');
  style.id = 'mapmakerShots';
  style.textContent = '#viewport > :not(canvas) { visibility: hidden !important; }';
  document.head.append(style);
}
viewer.assetView.stageLight.setMode(mode);
viewer.materialView.forPicture(true);
const r = viewer.renderer.domElement.getBoundingClientRect();
return {canvas: {x: r.left, y: r.top, width: r.width, height: r.height}};
"""

# One picture's view: its look and its camera (the battle camera's turn and zoom, or near one sample); waited for until
# the samples are drawn in the material and the Game look's shaders are ready. Gives what the page did.
SHOT = """
const [look, sample, turn, zoom] = arg;
const mv = viewer.materialView;
const button = document.querySelector(`#lighting button[data-value="${look}"]`);
if (!button) throw Error('the Look has no ' + look);
if (!button.classList.contains('on')) button.click();
mv.forPicture(true);
const camera = sample ? mv.closeOn(sample) : mv.gameCamera({turn, zoom});
const end = performance.now() + 120000;
// (drawn in the material, and the sun's shadow map drawn over them since the last change: asset_stage_light.js)
while (!mv.info()?.drawnNow || mv.info().shadows === 'asked') {
  if (performance.now() > end) return {late: 'the samples were not drawn in the material in two minutes'};
  await new Promise(resolve => setTimeout(resolve, 100));
}
if (look === 'game') {
  while (!viewer.post.ready()) {
    if (performance.now() > end) return {late: 'the Game look\\'s shaders were not ready in two minutes'};
    await new Promise(resolve => requestAnimationFrame(resolve));
  }
}
for (let k = 0; k < 4; k++) await new Promise(resolve => requestAnimationFrame(resolve));
return {look: document.getElementById('lighting').value, camera};
"""

SETS = (
    dict(out='game.png', look='game', sample=None, zoom=1, what='the Game look from the battle camera at the game\'s own zoom'),
    dict(out='game-close.png', look='game', sample=None, zoom='fit', what='the Game look from the battle camera, near'),
    dict(out='wall.png', look='game', sample='wall', zoom=None, what='the wall panel near, its band at its foot'),
    dict(out='floor.png', look='game', sample='floor', zoom=None, what='the floor slab near, from above'),
    dict(out='ground.png', look='game', sample='ground', zoom=None, what='the ground patch near, from above'),
    dict(out='neutral.png', look='neutral', sample=None, zoom='fit', what='the Neutral look from the battle camera, near'),
)

PREVIEW = ('Pictures of the editor\'s material view, not of the game: the Game look is the editor\'s likeness of the game\'s '
           'light on the samples as the Build writes them, the Neutral look the material\'s colours under a plain light.')


def run_material(args, client, ws, map_id):
    """`shots asset <id>` for a material made from pictures (the module's notes); `client` the workspace's server,
    `map_id` the prepared map the page opens beneath the view."""
    if args.baked or getattr(args, 'wreck', False):
        raise Stop(USAGE, '%s is a material: --baked and --wreck take a model' % args.id, code='not-a-model',
                   next='mapmaker shots asset %s' % args.id)
    from page_runner import PageSession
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
        for shot in SETS:
            progress('  %s' % shot['out'])
            got = page.run(SHOT, [shot['look'], shot['sample'], turn, shot['zoom']])
            if got.get('late'):
                raise Stop(FAILED, '%s: %s' % (shot['out'], got['late']))
            path = folder / 'shots' / shot['out']
            path.parent.mkdir(parents=True, exist_ok=True)
            page.page.screenshot(path=str(path), clip=dict(x=canvas['x'], y=canvas['y'], width=canvas['width'], height=canvas['height']))
            cam = got['camera'] or {}
            entry = dict(out=shot['out'], file='shots/' + shot['out'], what=shot['what'], look=got['look'], light=light,
                         camera=dict(sample=shot['sample']) if shot['sample'] else dict(turn=turn, zoom=cam.get('zoom'),
                                                                                         fov=round(cam.get('fov') or 0, 4)))
            listing.append(entry)
            taken.append((entry, path))
        page.run('viewer.materialView.forPicture(false);')
    edit = opened.get('edit') or {}
    facts = dict(repeat=edit.get('repeat'), mapping=edit.get('mapping'), surface=edit.get('surface'),
                 weight=(opened.get('page') or {}).get('weight'))
    map_pictures.map_runs.write_json(folder / 'shots.json', dict(
        asset=args.id, kind='material', revision=opened['revision'], map=map_id, light=light, turn=turn,
        preview=PREVIEW, shots=listing, **facts))
    for entry, path in taken:
        result.keep(path, '%s (%s look)' % (entry['what'], entry['look']))
        if map_pictures.plain(path):
            result.warn('blank-picture', '%s is all of one colour: the view drew nothing there' % path.name, entry['out'])
    result.keep(folder / 'shots.json', 'the shot list')
    sheet = map_pictures.contact_sheet([(p, '%s [%s look]' % (e['what'], e['look'])) for e, p in taken], folder / 'sheet.png',
                                       'Material %s in the material view: the editor\'s preview, not the game' % args.id)
    result.keep(sheet, 'the contact sheet')
    result.revision = opened['revision']
    result.summary = '%d picture(s) of the material %s (revision %d) in %s, over %s.' % (
        len(taken), args.id, opened['revision'], folder, map_id)
    result.data.update(kind='material', folder=str(folder), map=map_id, light=light, turn=turn, shots=listing, **facts)
    return result
