"""The steps only the editor's page can take, each named, each checked through the server afterwards (the agent map
making plan, sections 4 and 5.2): Clear map, a prefab pasted, a building saved as a prefab, and a project saved in
the schema the editor writes now.

Every step takes an open `PageSession` (page_runner.py) on the workspace's test server. A step waits for what it
asked for, never for a length of time, and fails on a missing anchor, a piece left out, a part of a paste that did
not arrive or a save the server refused. No step runs a script of the caller's in the page.
"""
import uuid

from command_results import CONFLICT, FAILED, Result, Stop
import game_scene
import map_runs
from page_runner import PageSession
import workspace
import workspace_server

CLEAR = """
const [name, dims] = arg;
const size = dims ?? [...viewer.data.tileGrid.dimensions];
viewer.clearMap(size, true);
await new Promise((resolve, reject) => {
  const end = Date.now() + 60000;
  const tick = () => viewer.cleared() ? resolve() : Date.now() > end ? reject(Error('Clear map did not finish')) : setTimeout(tick, 100);
  tick();
});
const map = viewer.data.name;
const asked = await fetch('/projects/output-names', {method: 'POST', headers: {'Content-Type': 'application/json'},
                                                     body: JSON.stringify({name, map, target: null})});
const names = await asked.json();
if (!asked.ok || !names.output) return {refused: names.reason ?? names.error ?? 'the name gives no map name', names};
if ((names.conflicts ?? []).length) return {refused: 'the map name is taken: ' + JSON.stringify(names.conflicts), names};
if (!await viewer.saveProject({name, output: names.output})) return {refused: 'the page did not save the project'};
const project = viewer.project();
const state = viewer.editState();
return {id: project.id, revision: project.revision, names, grid: viewer.gridNow?.() ?? null,
        zones: (state.landingZones ?? []).length, overrides: state.overrides.length, changes: viewer.changes()};
"""

SAVE = """
viewer.select?.(null);
const before = viewer.project();
if (!before) return {refused: 'no project is open'};
if (!await viewer.saveProject()) return {refused: 'the page did not save the project'};
const project = viewer.project();
return {id: project.id, revision: project.revision, before: before.revision, changes: viewer.changes()};
"""


def _refused(out, what):
    if not isinstance(out, dict) or out.get('refused'):
        raise Stop(FAILED, '%s: %s' % (what, (out or {}).get('refused') if isinstance(out, dict) else out))
    return out


def clear_map(page, map_id, name, size=None):
    """A new project of `map_id`: the map cleared by the page's own Clear map (every part, the scenery outside the
    grid kept) at `size` ([width, height, levels] in tiles; None keeps the map's own), named and saved. Gives
    {id, revision, names, ...}; the saved project is then read through the server by the caller."""
    page.open(map_id)
    if size is not None and (len(size) != 3 or not all(isinstance(v, int) and v > 0 for v in size)):
        raise Stop(FAILED, 'a grid size is three whole numbers of tiles (width, height, levels): %r' % (size,))
    out = _refused(page.run(CLEAR, [name, size]), 'the cleared map was not saved')
    saved = page.client.project(out['id'])
    if saved.get('revision') != out['revision'] or saved.get('name') != name:
        raise Stop(FAILED, 'the server holds revision %s of %r, not the revision %s the page saved'
                   % (saved.get('revision'), saved.get('name'), out['revision']))
    return out


def save_in_current_schema(page, map_id, project_id):
    """The project opened and saved by the page, so a project of an older schema is written in the schema the editor
    writes now (the server refuses a tool's own save of an older schema). Gives {id, revision, before, changes}. The
    saved view is the page's; a schema number is never raised by hand."""
    page.open(map_id, project=project_id)
    out = _refused(page.run(SAVE), 'the project was not saved by the page')
    saved = page.client.project(project_id)
    if saved.get('revision') != out['revision']:
        raise Stop(FAILED, 'the server holds revision %s, not the revision %s the page saved' % (saved.get('revision'), out['revision']))
    return out


PASTE = """
const [pastes, base] = arg;
const T = await import('three');
const listed = (await (await fetch('/prefabs.json')).json()).prefabs;
const plans = [];
for (const p of pastes) {
  const found = listed.filter(x => x.id === p.prefab || x.name === p.prefab);
  if (found.length !== 1) return {refused: `${found.length} prefabs are called ${p.prefab}`};
  const doc = await viewer.prefabApi.load(found[0].id), size = await viewer.prefabApi.size(doc);
  if ((size.unknown ?? []).length) return {refused: `${found[0].name}: ${size.unknown.length} piece(s) can't be read from the game's maps (${size.unknown[0]})`};
  const clip = await viewer.prefabClip({...doc, floor: {tiles: size.tiles}});
  if (clip.left.length) return {refused: `${found[0].name}: ${clip.left.length} piece(s) can't be placed in this map (${clip.left[0]})`};
  plans.push({p, doc, clip, tiles: size.tiles, id: found[0].id, name: found[0].name});
}
const out = [];
for (const {p, doc, clip, tiles, id, name} of plans) {
  // the clip stands with the prefab's own corner on the map's grid corner (`base`, game axes); the view's axes are x, up, y
  const r = p.deg * Math.PI / 180, c = Math.cos(r), s = Math.sin(r);
  let [ox, oy] = [0, 0];
  if (p.corner && Math.abs(p.deg / 90 - Math.round(p.deg / 90)) < 1e-9) {
    const w = tiles[0] * 96, h = tiles[1] * 96;
    const corners = [[0, 0], [w, 0], [0, h], [w, h]].map(([x, y]) => [x * c - y * s, x * s + y * c]);
    ox = -Math.min(...corners.map(v => v[0])); oy = -Math.min(...corners.map(v => v[1]));
  }
  // a turn about the vertical from the game's x toward its y is a turn about the view's up axis the other way
  const turn = new T.Matrix4().set(c, 0, -s, 0,  0, 1, 0, 0,  s, 0, c, 0,  0, 0, 0, 1);
  const delta = new T.Matrix4().makeTranslation(p.target[0] + ox, p.target[2], p.target[1] + oy).multiply(turn)
    .multiply(new T.Matrix4().makeTranslation(-base[0], -base[2], -base[1]));
  const before = viewer.editState(), had = new Set(before.added.map(a => a.actor));
  await viewer.pasteSnapshot(clip, delta);
  const after = viewer.editState();
  const made = after.added.filter(a => !had.has(a.actor));
  out.push({prefab: name, id, pasted: made.length, of: doc.pieces.length, buildings: after.buildings.length - before.buildings.length,
            groups: after.groups.length - before.groups.length, actors: made.map(a => a.actor), offset: [ox, oy]});
}
viewer.select?.(null);
if (!await viewer.saveProject()) return {refused: 'the page did not save the project after the paste'};
const project = viewer.project();
return {out, revision: project.revision};
"""

FROM_BUILDING = """
const [volume, name, skip, pad, dry] = arg;
const short = n => (n ?? '?').split('.').pop();
const found = viewer.data.buildings.filter(b => short(b.actor ?? b.name) === volume || (b.name ?? '') === volume);
if (found.length !== 1) return {refused: `${found.length} buildings of this map are called ${volume}`,
                                buildings: viewer.data.buildings.map(b => short(b.actor ?? b.name))};
const b = found[0], boxes = b.floors.flatMap(f => f.boxes);
const lo = [0, 1, 2].map(k => Math.min(...boxes.map(x => x.min[k]))), hi = [0, 1, 2].map(k => Math.max(...boxes.map(x => x.max[k])));
const inside = l => l[0] >= lo[0] - pad && l[0] <= hi[0] + pad && l[1] >= lo[1] - pad && l[1] <= hi[1] + pad && l[2] >= lo[2] - 70 && l[2] <= hi[2] + 10;
const ids = [], kinds = {}, left = {};
for (const [id, r] of viewer.roots) {
  const s = r.userData.source;
  if (!s || !s.location || !inside(s.location) || s.hidden || s.environment || r.userData.deleted) continue;
  const mesh = short(viewer.data.meshes[s.mesh]?.name);
  if (skip.includes(mesh)) { left[mesh] = (left[mesh] ?? 0) + 1; continue; }
  ids.push(id); kinds[s.actorClass] = (kinds[s.actorClass] ?? 0) + 1;
}
const out = {building: short(b.actor ?? b.name), floors: b.floors.map(f => f.boxes.map(x => [...x.min, ...x.max])), low: lo, high: hi,
             pieces: ids.length, kinds, skipped: left};
if (!ids.length) return {refused: 'nothing stands in the boxes of that building', ...out};
if (dry) return out;
viewer.gizmo.setSelection(ids, ids[0]);
const records = viewer.prefabRecords();
if (!records) return {refused: 'the selection gives no prefab', ...out};
out.base = records.base;        // the map's point the prefab's own corner stands at (game axes)
out.left = records.left ?? [];
const saved = await viewer.savePrefab(name, records);
if (!saved) return {refused: 'the page did not save the prefab', ...out};
out.saved = {id: saved.id, revision: saved.revision, name: saved.name};
return out;
"""


def paste_prefabs(page, map_id, project_id, pastes, base=None):
    """Each prefab pasted into the open project by the page's own paste (its links, groups, buildings and names as
    the editor makes them), then the project saved by the page. Nothing is saved when a prefab is not there, a piece
    of one can't be read or placed here, or the save is refused. Gives [{prefab, id, pasted, of, buildings, actors}].
    `base`: the map's grid corner in game units (default: the project's map's)."""
    page.open(map_id, project=project_id)
    before = page.client.project(project_id)
    if base is None:
        base = page.run('return viewer.data.tileGrid.origin')
    out = _refused(page.run(PASTE, [pastes, list(base)]), 'the prefabs were not pasted')
    saved = page.client.project(project_id)
    if saved.get('revision') != out['revision'] or saved['revision'] == before['revision']:
        raise Stop(FAILED, 'the server holds revision %s, not the one the page saved after the paste (%s)' % (saved.get('revision'), out['revision']))
    if len(out['out']) != len(pastes):
        raise Stop(FAILED, 'the page answered for %d of the %d prefabs to paste' % (len(out['out']), len(pastes)))
    for done, asked in zip(out['out'], pastes):
        actors = set(done['actors'])
        if done['pasted'] < 1 or not actors <= {a['actor'] for a in saved.get('added') or []}:
            raise Stop(FAILED, 'the paste of %s did not reach the saved project' % done['prefab'])
        done.update(target=asked['target'], deg=asked['deg'], tag=asked.get('tag'))
    return out['out']


def prefab_from_building(page, map_id, volume, name, skip=(), pad=10, dry=False):
    """Everything standing in a building's floor boxes of a game map saved as a prefab by the page's own Save as
    prefab: the pieces whose pivots are inside the boxes (`pad` units wider), but those of the meshes in `skip`.
    `volume`: the building volume's short name (mapmaker scene buildings lists them). Gives what was selected and,
    unless `dry`, the saved prefab's {id, revision, name}."""
    page.open(map_id)
    out = _refused(page.run(FROM_BUILDING, [volume, name, list(skip), pad, bool(dry)]), 'no prefab was made of %s' % volume)
    if dry:
        return out
    if out.get('left'):
        raise Stop(FAILED, '%d piece(s) of %s can\'t go into a prefab (%s): none was kept out silently, so the prefab is not used'
                   % (len(out['left']), volume, out['left'][0]), next='name their meshes in --skip, or copy the building another way')
    # the building itself goes in too: its floors' boxes in the prefab's own space, so a paste brings its cutaway
    path = '/prefabs/%s/prefab.json' % out['saved']['id']
    saved = page.client.get(path)
    base = out['base']
    floors = [{'boxes': [[round(box[k] - base[k % 3], 3) for k in range(6)] for box in floor]} for floor in out['floors']]
    document = {k: v for k, v in saved.items() if k not in ('revision', 'savedAt', 'file')}
    document['buildings'] = list(document.get('buildings') or []) + [
        {'id': str(uuid.uuid5(uuid.UUID(out['saved']['id']), volume)), 'name': name, 'kind': 'building', 'floors': floors}]
    page.client.put(path, {'expectedRevision': saved['revision'], 'document': document})
    saved = page.client.get(path)
    out['saved'].update(revision=saved.get('revision'), tiles=(saved.get('floor') or {}).get('tiles'),
                        pieces=len(saved.get('pieces') or []), buildings=len(saved.get('buildings') or []))
    return out


# ---- commands ------------------------------------------------------------------------------------------------------

def run_new(args):
    ws = workspace.current(args)
    key = workspace.check_key(args.key or ''.join(c for c in args.name.lower().replace(' ', '-') if c.isalnum() and c.isascii() or c in '-_')[:40])
    folder = map_runs.MapFolder(ws, key)
    if folder.exists():
        raise Stop(CONFLICT, 'this workspace already has a map %r (%s)' % (key, folder.record().get('name')),
                   next='choose another --key, or work on that map')
    result = Result('new', key)
    with workspace_server.session(ws) as client:
        entry = game_scene.ensure_export(client, args.map)
        with PageSession(client) as page:
            made = clear_map(page, entry['id'], args.name, args.size or None)
        document = client.project(made['id'])
    scene = game_scene.scene_of(ws, document)
    map_runs.write_json(folder.base_file, document)
    folder.write_record(id=document['id'], name=document['name'], map=entry['id'], sha256=scene.sha256,
                        output=document.get('output'))
    result.revision = document.get('revision')
    result.data.update(id=document['id'], map=entry['id'], output=document.get('output'), folder=str(folder.folder))
    result.keep(folder.base_file, 'the cleared base')
    result.summary = '%s: a cleared project of %s (%s), kept as the base every generation starts from.' % (
        document['name'], entry['id'], entry.get('label') or '')
    result.next = 'write maps/%s/generator.py, then mapmaker generate %s' % (key, key)
    return result


def run_from_building(args):
    ws = workspace.current(args)
    result = Result('prefab from-building', args.name)
    with workspace_server.session(ws, timeout=600) as client:
        entry = game_scene.ensure_export(client, args.map)
        if not args.dry and any(p.get('name') == args.name for p in client.get('/prefabs.json').get('prefabs') or []):
            raise Stop(CONFLICT, 'the workspace\'s prefab library already has a prefab called %r' % args.name,
                       next='use it (mapmaker prefab list), or choose another name')
        with PageSession(client) as page:
            out = prefab_from_building(page, entry['id'], args.volume, args.name, args.skip.split(',') if args.skip else (), args.pad, args.dry)
    result.data.update(out)
    kinds = ', '.join('%d %s' % (n, k) for k, n in sorted(out['kinds'].items(), key=lambda kv: -kv[1]))
    if args.dry:
        result.summary = '%s of %s holds %d pieces (%s) on %d floor(s); nothing was saved.' % (out['building'], entry['id'], out['pieces'], kinds, len(out['floors']))
    else:
        saved = out['saved']
        result.summary = 'The prefab %s: %d pieces, %d building(s), %s by %s tiles (%s).' % (
            saved['name'], saved['pieces'], saved['buildings'], *(saved.get('tiles') or ['?', '?']), kinds)
        result.next = 'in a generator: ctx.paste(%r, d.x(i), d.y(j), 0)' % saved['name']
    return result


def run_prefab_list(args):
    ws = workspace.current(args)
    result = Result('prefab list')
    with workspace_server.session(ws) as client:
        prefabs = client.get('/prefabs.json').get('prefabs') or []
    result.data['prefabs'] = prefabs
    result.summary = '\n'.join('%-40s %3s x %-3s tiles  %4d pieces  %d building(s)  %s' % (
        (p.get('name') or '')[:40], *(p.get('tiles') or ['?', '?']), p.get('pieces') or 0, p.get('buildings') or 0, p['id'])
        for p in prefabs) or 'The workspace\'s prefab library is empty.'
    return result


def add_commands(commands):
    p = commands.leaf('new', run_new, 'Start a map: a base map cleared by the editor\'s own Clear map and saved here',
                      description='Open the base map headless on this workspace\'s server, clear it with the editor\'s own Clear '
                      'map (every part of the play area; the scenery outside the grid, the sky, the light and the sound stay), '
                      'and save it as a new project with a fresh id. The saved document is kept as maps/<key>/base.json: '
                      'every generation starts from it.')
    p.add_argument('map', help='the base map\'s id, as mapmaker maps lists it')
    p.add_argument('name', help='the new project\'s name (the map\'s name in the game is made from it)')
    p.add_argument('size', nargs='*', type=int, metavar='tiles', help='the cleared grid: width height levels, in tiles (default: the map\'s own)')
    p.add_argument('--key', help='the map\'s folder name under maps/ (default: made from the name)')
    commands.group('prefab', 'Prefabs: a building saved as one, pasted, checked and tested')
    p = commands.leaf('from-building', run_from_building, 'Save a building of a game map as a prefab in the workspace\'s library',
                      group='prefab', description='Open a game map headless, select everything standing in one building\'s floor '
                      'boxes and save it with the editor\'s own Save as prefab: its pieces, lights, floors and groups as the '
                      'editor records them. mapmaker scene buildings <map> lists a map\'s buildings.')
    p.add_argument('map', help='the map the building is in')
    p.add_argument('volume', help='the building volume\'s short name, such as XComBuildingVolume_0')
    p.add_argument('name', help='the prefab\'s name')
    p.add_argument('--skip', help='mesh names to leave out, separated by commas')
    p.add_argument('--pad', type=float, default=10, help='how far outside the boxes a pivot may stand (default 10 units)')
    p.add_argument('--dry', action='store_true', help='only say what would be selected')
    commands.leaf('list', run_prefab_list, 'List the workspace\'s prefab library', group='prefab')
