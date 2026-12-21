"""The steps only the editor's page can take, each named, each checked through the server afterwards (the agent map
making plan, sections 4 and 5.2): Clear map, a prefab pasted, a building saved as a prefab, and a project saved in
the schema the editor writes now.

Every step takes an open `PageSession` (page_runner.py) on the workspace's test server. A step waits for what it
asked for, never for a length of time, and fails on a missing anchor, a piece left out, a part of a paste that did
not arrive or a save the server refused. No step runs a script of the caller's in the page.
"""
import collections
import json
import math
import uuid

import paths
paths.use('viewer')
import outputnames  # noqa: E402
import projects  # noqa: E402

from command_results import CONFLICT, FAILED, Result, Stop
from editor_client import MAIN
import game_scene
import map_ownership
import map_runs
from page_runner import PageSession
import workspace
import workspace_server

CLEAR = """
const [name, dims, keepLayout] = arg;
if (!keepLayout) {
const size = dims ?? [...viewer.data.tileGrid.dimensions];
viewer.clearMap(size, true);
await new Promise((resolve, reject) => {
  const end = Date.now() + 60000;
  const tick = () => viewer.cleared() ? resolve() : Date.now() > end ? reject(Error('Clear map did not finish')) : setTimeout(tick, 100);
  tick();
});
}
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


def clear_map(page, map_id, name, size=None, keep_layout=False):
    """A new project of `map_id`: the map cleared by the page's own Clear map (every part, the scenery outside the
    grid kept) at `size` ([width, height, levels] in tiles; None keeps the map's own), named and saved. Gives
    {id, revision, names, ...}; the saved project is then read through the server by the caller."""
    page.open(map_id)
    if size is not None and (len(size) != 3 or not all(isinstance(v, int) and v > 0 for v in size)):
        raise Stop(FAILED, 'a grid size is three whole numbers of tiles (width, height, levels): %r' % (size,))
    out = _refused(page.run(CLEAR, [name, size, True] if keep_layout else [name, size]), 'the map was not saved')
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
const [volume, name, skip, pad, dry, replace] = arg;
const short = n => (n ?? '?').split('.').pop();
const found = viewer.data.buildings.filter(b => short(b.actor ?? b.name) === volume || (b.name ?? '') === volume);
if (found.length !== 1) return {refused: `${found.length} buildings of this map are called ${volume}`,
                                buildings: viewer.data.buildings.map(b => short(b.actor ?? b.name))};
const b = found[0], boxes = b.floors.flatMap(f => f.boxes);
const lo = [0, 1, 2].map(k => Math.min(...boxes.map(x => x.min[k]))), hi = [0, 1, 2].map(k => Math.max(...boxes.map(x => x.max[k])));
const inside = l => l[0] >= lo[0] - pad && l[0] <= hi[0] + pad && l[1] >= lo[1] - pad && l[1] <= hi[1] + pad && l[2] >= lo[2] - 70 && l[2] <= hi[2] + 10;
// (a pivot over one of the floor boxes, across: what --pad takes besides is said, so a car beside the walls is seen)
const inBoxes = l => boxes.some(x => l[0] >= x.min[0] && l[0] <= x.max[0] && l[1] >= x.min[1] && l[1] <= x.max[1]);
const skips = skip.map(m => String(m).trim().toLowerCase()).filter(m => m);
const ids = [], kinds = {}, left = {}, outside = [];
for (const [id, r] of viewer.roots) {
  const s = r.userData.source;
  if (!s || !s.location || !inside(s.location) || s.hidden || s.environment || r.userData.deleted) continue;
  const mesh = short(viewer.data.meshes[s.mesh]?.name);
  if (skips.includes(mesh.toLowerCase())) { left[mesh] = (left[mesh] ?? 0) + 1; continue; }
  ids.push(id); kinds[s.actorClass] = (kinds[s.actorClass] ?? 0) + 1;
  if (!inBoxes(s.location)) outside.push({actor: short(s.actor), mesh, location: s.location});
}
const out = {building: short(b.actor ?? b.name), floors: b.floors.map(f => f.boxes.map(x => [...x.min, ...x.max])), low: lo, high: hi,
             pieces: ids.length, kinds, skipped: left, outside};
if (!ids.length) return {refused: 'nothing stands in the boxes of that building', ...out};
if (dry) return out;
viewer.gizmo.setSelection(ids, ids[0]);
const records = viewer.prefabRecords();
if (!records) return {refused: 'the selection gives no prefab', ...out};
out.base = records.base;        // the map's point the prefab's own corner stands at (game axes)
out.bottom = Math.min(records.size.bounds[2], lo[2] - records.base[2]);
out.left = records.left ?? [];
out.counts = records.counts ?? null;
// (`replace`: the library's prefab of that name, {id, revision}, saved over as its next revision)
const saved = await viewer.savePrefab(name, records, replace ?? null);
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


def building_ground(scene, volume):
    """How far up from its map's grid bottom (the editor's Save as prefab's height 0) a game building stands: the level
    most of the floor tiles in the ring of tiles just round its floor boxes are on (ties: the lower), in game units.
    So the pier's site office (URB_PierA) stands on the pier's deck, a level over the grid bottom (the water), and a
    boxcar of the train yard on the yard's ground, though its floor box starts on the car's deck most of a level up:
    a building's own floor is not always its ground. None when the map's export is not at hand, or no floor tile is
    round it."""
    if scene is None:
        return None
    b = next((b for b in scene.s.get('buildings') or [] if volume in (b.get('actor'), game_scene.short(b.get('name')))), None)
    boxes = [box for floor in (b or {}).get('floors') or [] for box in floor.get('boxes') or []]
    if not boxes:
        return None
    ox, oy = scene.origin[0], scene.origin[1]
    i0 = math.floor((min(x['min'][0] for x in boxes) - ox) / game_scene.TILE)
    i1 = math.floor((max(x['max'][0] for x in boxes) - ox - 0.01) / game_scene.TILE)
    j0 = math.floor((min(x['min'][1] for x in boxes) - oy) / game_scene.TILE)
    j1 = math.floor((max(x['max'][1] for x in boxes) - oy - 0.01) / game_scene.TILE)
    levels = collections.Counter()
    for t in (scene.s.get('tactical') or {}).get('floorTiles') or []:
        i, j, k = t['tile']
        if i0 - 1 <= i <= i1 + 1 and j0 - 1 <= j <= j1 + 1 and not (i0 <= i <= i1 and j0 <= j <= j1):
            levels[k] += 1
    if not levels:
        return None
    level = min(levels, key=lambda k: (-levels[k], k))
    return float(game_scene.LEVEL * level)


def prefab_from_building(page, map_id, volume, name, skip=(), pad=10, dry=False, replace=None, keep_height=False, cursor=False,
                         ground=None, ground_bottom=False):
    """Everything standing in a building's floor boxes of a game map saved as a prefab by the page's own Save as
    prefab: the pieces whose pivots are inside the boxes (`pad` units wider), but those of the meshes in `skip`.
    `volume`: the building volume's short name (mapmaker scene buildings lists them). Its height 0 is the building's
    ground, `ground` over the map's grid bottom (building_ground; the page's own save puts height 0 at the grid
    bottom, kept with `keep_height` or when `ground` is None), and the building's floor boxes go in with it
    (`cursor`: the building's floors are the cursor's, cursorFloors). `replace`: the library's prefab to save over
    ({id, revision}: its next revision). Gives what was selected and, unless `dry`, the saved prefab's {id, revision,
    name, tiles, pieces, lights, ...} and `height` {step, gridBottom, lowestFloor, kept, found}."""
    page.open(map_id)
    out = _refused(page.run(FROM_BUILDING, [volume, name, list(skip), pad, bool(dry), replace]), 'no prefab was made of %s' % volume)
    if dry:
        return out
    if out.get('left'):
        raise Stop(FAILED, '%d piece(s) of %s can\'t go into a prefab (%s): none was kept out silently, so the prefab is not used'
                   % (len(out['left']), volume, out['left'][0]), next='name their meshes in --skip, or copy the building another way')
    if replace and out['saved']['id'] != replace['id']:
        raise Stop(FAILED, 'the page saved a new prefab %s, not over %s' % (out['saved']['id'], replace['id']))
    path = '/prefabs/%s/prefab.json' % out['saved']['id']
    saved = page.client.get(path)
    base = out['base']
    if ground_bottom:
        ground = out['bottom']  # lowest measured piece or building box, relative to the map grid
    step = 0.0 if keep_height or ground is None else float(ground)
    corner = [base[0], base[1], base[2] + step]
    document = {k: v for k, v in saved.items() if k not in ('revision', 'savedAt', 'file')}
    for piece in document.get('pieces') or []:          # (everything down by the step: the floor onto height 0)
        if isinstance(piece.get('location'), list) and len(piece['location']) == 3:
            piece['location'] = [piece['location'][0], piece['location'][1], round(piece['location'][2] - step, 4)]
    for b in document.get('buildings') or []:
        for floor in b.get('floors') or []:
            floor['boxes'] = [[round(v - step, 3) if k % 3 == 2 else v for k, v in enumerate(box)] for box in floor.get('boxes') or []]
    # the building itself goes in too: its floors' boxes in the prefab's own space, so a paste brings its cutaway
    floors = [{'boxes': [[round(box[k] - corner[k % 3], 3) for k in range(6)] for box in floor]} for floor in out['floors']]
    building = {'id': str(uuid.uuid5(uuid.UUID(out['saved']['id']), volume)), 'name': name, 'kind': 'building', 'floors': floors}
    if cursor:
        building['cursorFloors'] = True
    document['buildings'] = [b for b in document.get('buildings') or [] if b.get('id') != building['id']] + [building]
    page.client.put(path, {'expectedRevision': saved['revision'], 'document': document})
    saved = page.client.get(path)
    out['saved'].update(revision=saved.get('revision'), tiles=(saved.get('floor') or {}).get('tiles'),
                        buildings=len(saved.get('buildings') or []), **piece_counts(saved))
    out['height'] = dict(step=step, gridBottom=base[2], lowestFloor=out['low'][2], kept=bool(keep_height), found=ground is not None)
    return out


def piece_counts(document):
    """A prefab's pieces counted as the library lists them (prefabs.PrefabStore.summary): {pieces (the copies, made
    pieces and blocks), lights, effects, sounds, flares}."""
    pieces = [p for p in document.get('pieces') or [] if isinstance(p, dict)]
    lights = sum(1 for p in pieces if (p.get('template') or {}).get('kind') in ('point', 'spot'))
    kinds = {k: sum(1 for p in pieces if 'template' not in p and p.get('kind') == k) for k in ('effect', 'sound', 'flare')}
    return dict(pieces=len(pieces) - lights - sum(kinds.values()), lights=lights, effects=kinds['effect'], sounds=kinds['sound'],
                flares=kinds['flare'])


def counts_words(p):
    """A prefab's counts in words, as the library lists them: '63 pieces, 8 lights'."""
    words = ['%d piece%s' % (p.get('pieces') or 0, '' if p.get('pieces') == 1 else 's')]
    for key, one in (('lights', 'light'), ('effects', 'effect'), ('sounds', 'sound'), ('flares', 'lens flare')):
        if p.get(key):
            words.append('%d %s%s' % (p[key], one, '' if p[key] == 1 else 's'))
    return ', '.join(words)


# ---- commands ------------------------------------------------------------------------------------------------------

# what a map's record says of the project its base was: dropped when --replace starts the base over (the revisions it
# names are the old project's)
OLD_PROJECT_FIELDS = ('generated', 'settingsSaved')


def replaceable(folder):
    """The map record of a map whose base `new --replace` may start over: one `mapmaker new` made here and never tied to
    the user's editor by a fetch, a publish or a transfer (map_ownership.py, the rule generate shares). Stop (conflict)
    otherwise: a new base would cut a map of the user's off from their project."""
    return map_ownership.expect(folder, 'new --replace').record


class SetAside:
    """The project a `new --replace` replaces, taken out of the workspace's store before the new one is made, so the
    map names it holds (its output, its builds' folders) are free for the new project: its file, its folder of state
    (earlier revisions, its picture) and the builds made of it are moved, never deleted, into a run of the map
    (replaced/), and the run keeps the project's bytes. It is the workspace's own draft (replaceable: made here, never
    tied to the user's editor). Put back whole when the new base is not made."""

    def __init__(self, ws, folder, old):
        self.moved, self.run = [], None
        store = projects.ProjectStore(ws.projects)
        try:
            path = store.path(old['id'])
        except projects.ProjectError:
            self.why = 'the workspace\'s store no longer has it'
            return
        if map_ownership.draft(ws, old['id']) is not None:
            self.why = 'a page keeps unsaved changes of it'
            return
        self.why = None
        data = path.read_bytes()
        self.run = folder.new_run()
        self.run.record.update(command='new --replace', replaced=dict(id=old['id'], name=old.get('name')))
        self.run.keep_saved(data)
        home = self.run.folder / 'replaced'
        builds = [p for p in sorted(ws.builds.iterdir()) if p.is_dir() and not p.name.startswith('.')
                  and ((outputnames.read_manifest(p) or {}).get('project') or {}).get('id') == old['id']] if ws.builds.is_dir() else []
        moves = [(path, home / 'project' / path.name), (store.state(old['id']), home / 'state')]
        moves.extend((b, home / 'builds' / b.name) for b in builds)
        # Persist the whole journal before moving the first file.
        moves = [(src, dst) for src, dst in moves if src.exists()]
        self.run.record['setAside'] = [dict(was=str(src), now=str(dst.relative_to(self.run.folder))) for src, dst in moves]
        self.run.save()
        try:
            for src, dst in moves:
                dst.parent.mkdir(parents=True, exist_ok=True)
                src.rename(dst)
                self.moved.append((src, dst))
        except OSError:
            self.restore()
            raise

    def restore(self):
        """Everything moved put back where it was (the new base was not made)."""
        for src, dst in reversed(self.moved):
            if dst.exists() and not src.exists():
                src.parent.mkdir(parents=True, exist_ok=True)
                dst.replace(src)
        self.moved = []
        if self.run is not None:
            self.run.record['setAside'] = []
            self.run.record['restored'] = True
            self.run.save()


def restore_replaced(args):
    from pathlib import Path
    ws = workspace.current(args)
    folder = map_runs.map_of(ws, args.key)
    old = replaceable(folder)
    pid = old['id']
    run = next((r for r in folder.all_runs() if r.record.get('command') == 'new --replace'
                and (r.record.get('replaced') or {}).get('id') == pid and r.record.get('setAside')), None)
    if not run or map_runs.current_save(ws, pid) is not None:
        raise Stop(CONFLICT, 'No interrupted replacement of the current project to restore.')
    store = projects.ProjectStore(ws.projects)
    claims = outputnames.Claims(store, ws.builds, project_id=pid)
    if claims.conflicts(list((old.get('output') or {}).values())):
        raise Stop(CONFLICT, 'Another project or build now uses these output names.')
    home = run.folder / 'replaced'
    moves = []
    for entry in run.record['setAside']:
        src, dst = Path(entry['was']), run.folder / entry['now']
        if dst.parent == home / 'project' and dst.suffix == '.json':
            expected = ws.projects / dst.name
            if not dst.is_file() or map_runs.sha256(dst.read_bytes()) != run.record['project']['sha256']:
                raise Stop(CONFLICT, 'The set-aside project is missing or changed.')
        elif dst == home / 'state':
            expected = store.state(pid)
        elif dst.parent == home / 'builds':
            expected = ws.builds / dst.name
        else:
            raise Stop(CONFLICT, 'Unknown set-aside location.')
        if (src != expected or src.name in ('', '.', '..') or src.resolve() != src.absolute()
                or dst.resolve() != dst.absolute() or dst.exists() == src.exists()):
            raise Stop(CONFLICT, 'Restore would replace newer work or use an unexpected path.')
        if dst.exists():
            moves.append((dst, src))
    if not moves or moves[0][0].parent != home / 'project':
        raise Stop(CONFLICT, 'The project file is not in the replacement journal.')
    result = Result('restore-replaced', args.key)
    result.run = run.name
    result.data['files'] = [str(src) for dst, src in moves]
    if not args.apply:
        result.summary = 'Would restore %s and its saved files from run %s.' % (old['name'], run.name)
        result.next = 'mapmaker restore-replaced %s --apply' % args.key
        return result
    for dst, src in reversed(moves):
        src.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            raise Stop(CONFLICT, 'Restore stopped because a destination is now occupied.')
        dst.rename(src)
    run.record.update(setAside=[], restored=True)
    run.save()
    result.summary = 'Restored the original project and its set-aside files.'
    return result


def run_new(args):
    ws = workspace.current(args)
    key = workspace.check_key(args.key or ''.join(c for c in args.name.lower().replace(' ', '-') if c.isalnum() and c.isascii() or c in '-_')[:40])
    folder = map_runs.MapFolder(ws, key)
    old = None
    if folder.exists():
        if not args.replace:
            raise Stop(CONFLICT, 'this workspace already has a map %r (%s)' % (key, folder.record().get('name')),
                       next='choose another --key, work on that map, or start its base over with --replace (its '
                       'generator, sources, marks and runs are kept)')
        old = replaceable(folder)
    if args.keep_layout and args.size:
        raise Stop('usage', '--keep-layout keeps the original grid. Omit the size or start a cleared map.')
    result = Result('new', key)
    aside = SetAside(ws, folder, old) if old is not None else None      # (its map names freed for the new project)
    try:
        with workspace_server.session(ws) as client:
            entry = game_scene.ensure_export(client, args.map)
            if entry.get('blankBase'):
                raise Stop('usage', 'This package belongs to a New map project. Use blank or variant to start another.',
                           code='managed-base')
            with PageSession(client) as page:
                if args.keep_layout:
                    made = clear_map(page, entry['id'], args.name, keep_layout=True)
                else:
                    made = clear_map(page, entry['id'], args.name, args.size or None)
            document = client.project(made['id'])
            kept = old is not None and client.project_or_none(old['id']) is not None
    except BaseException:
        if aside is not None:
            aside.restore()
        raise
    scene = game_scene.scene_of(ws, document)
    map_runs.write_json(folder.base_file, document)
    if old is not None:
        # (the record of the project the map was: what it says of that project's revisions goes with it)
        map_runs.write_json(folder.record_file, {k: v for k, v in old.items() if k not in OLD_PROJECT_FIELDS})
    folder.write_record(id=document['id'], name=document['name'], map=entry['id'], sha256=scene.sha256,
                        output=document.get('output'),
                        **({'replaced': dict(id=old['id'], name=old.get('name'), map=old.get('map'), at=map_runs.now()),
                            'replacedIds': list(old.get('replacedIds') or []) + [old['id']]} if old else {}))
    result.revision = document.get('revision')
    result.data.update(id=document['id'], map=entry['id'], output=document.get('output'), folder=str(folder.folder))
    result.keep(folder.base_file, 'the original layout' if args.keep_layout else 'the cleared base')
    result.summary = '%s: a cleared project of %s (%s), kept as the base every generation starts from.' % (
        document['name'], entry['id'], entry.get('label') or '')
    if args.keep_layout:
        result.summary = '%s keeps the original layout of %s.' % (document['name'], entry['id'])
    result.data['keptLayout'] = args.keep_layout
    if old is not None:
        names = ', '.join(str(v) for v in (document.get('output') or {}).values()) or 'not set'
        result.data['replaced'] = dict(id=old['id'], name=old.get('name'), kept=kept,
                                       setAside=aside.run.name if aside.moved else None)
        result.note('base-replaced', 'maps/%s now names the new project %s; its generator, sources, marks and earlier runs '
                    'are kept, and its next generation starts from the new base' % (key, document['id']))
        if aside.moved:
            result.note('old-project-set-aside', 'the project it named before, %r (%s), was moved out of the workspace\'s store '
                        'into the run %s (replaced/: its file, its state and %d build(s) of it), so its map names are free: '
                        'the new project\'s are %s' % (old.get('name'), old['id'], aside.run.name,
                                                      sum(1 for _, dst in aside.moved if dst.parent.name == 'builds'), names))
            result.keep(aside.run.folder / 'project.json', 'the replaced project, as it was saved')
        elif kept:
            result.warn('old-project-kept', 'the project it named before, %r (%s), stays in the workspace\'s store (%s): it '
                        'keeps its map names, and the new project\'s are %s' % (old.get('name'), old['id'], aside.why, names))
        result.summary = '%s It replaces the base of maps/%s.' % (result.summary, key)
    result.next = ('mapmaker generate %s (the generator is kept: check that its tiles fit the new grid)' % key if old is not None
                   else 'write maps/%s/generator.py, then mapmaker generate %s' % (key, key))
    if args.keep_layout:
        result.next = 'mapmaker inspect %s, then mapmaker patch apply %s <changes.json>' % (key, key)
    return result


def quoted(name):
    """A name as a command line shows it: in double quotes when it has a space."""
    return '"%s"' % name if ' ' in name else name


def skip_names(text):
    """--skip's mesh names: separated by commas, blanks round them dropped."""
    return [n.strip() for n in (text or '').split(',') if n.strip()]


# what the answer of from-building says of the height to paste at: a prefab's height 0 is its ground, so it goes on the
# map's ground where it stands, which is the grid's bottom only on some maps
PASTE_Z = ('z', 'z: the top of the map\'s ground where it stands, d.z(<that ground\'s level>) plus what laid ground stands '
           'over it (d.z(0) only where the ground is the grid\'s bottom; mapmaker scene plan <map> gives each level\'s z)')


def paste_words(name):
    """How a prefab of the workspace's library is pasted, each way for its own case: by a generator, on a map the
    workspace makes; by a change list's paste operation, on a map fetched from or published to the user's editor
    (which no generator runs over). `z` in both is the height of the ground where its corner goes."""
    return ('in a generator (a map made here): ctx.paste(%r, d.x(i), d.y(j), z); on a map fetched or published (no '
            'generator runs over it): a change list\'s paste, {"op": "paste", "prefab": %s, "tile": [i, j], "z": z} '
            '(mapmaker patch apply --help)' % (name, json.dumps(name)))


def run_from_building(args):
    ws = workspace.current(args)
    result = Result('prefab from-building', args.name)
    with workspace_server.session(ws, timeout=600) as client:
        entry = game_scene.ensure_export(client, args.map)
        replace = None
        same = [p for p in client.get('/prefabs.json').get('prefabs') or [] if p.get('name') == args.name]
        if not args.dry and same and not args.replace:
            raise Stop(CONFLICT, 'the workspace\'s prefab library already has a prefab called %r' % args.name,
                       next='use it (mapmaker prefab list); --replace saves this over it, mapmaker prefab delete %s takes it out, '
                       'or choose another name' % quoted(args.name))
        if not args.dry and same:
            if len(same) > 1:
                raise Stop(CONFLICT, '%d prefabs are called %r (%s): --replace replaces one, so it can\'t choose'
                           % (len(same), args.name, ', '.join(p['id'] for p in same)), code='prefab-name',
                           next='mapmaker prefab delete takes one out by its id')
            # (the revision it is saved over: read from the prefab itself, now)
            replace = dict(id=same[0]['id'], revision=client.get('/prefabs/%s/prefab.json' % same[0]['id']).get('revision'))
        try:
            scene = game_scene.open_scene(ws, entry['id'])
        except Stop:
            scene = None        # (no export at hand: height 0 stays the grid bottom, and that is said)
        ground = building_ground(scene, args.volume)
        with PageSession(client) as page:
            out = prefab_from_building(page, entry['id'], args.volume, args.name, skip_names(args.skip), args.pad,
                                       args.dry, replace=replace, keep_height=args.keep_height, cursor=args.cursor,
                                       ground=ground, ground_bottom=args.ground_bottom)
    result.data.update(out)
    kinds = ', '.join('%d %s' % (n, k) for k, n in sorted(out['kinds'].items(), key=lambda kv: -kv[1]))
    skipped = {m.lower() for m in out.get('skipped') or {}}
    unmatched = [n for n in skip_names(args.skip) if n.lower() not in skipped]
    if unmatched:
        result.warn('skip-unmatched', '--skip %s matched no piece standing in %s\'s boxes (names are whole mesh names, in any '
                    'case: mapmaker scene kit %s --building %s lists the building\'s)' % (
                        ', '.join(unmatched), out['building'], entry['id'], out['building']))
    outside = out.get('outside') or []
    if outside:
        result.note('pad-outside', '%d piece(s) taken stand outside the building\'s floor boxes, within --pad %g of them: %s%s '
                    '(--skip <mesh> or a smaller --pad leaves them out)' % (
                        len(outside), args.pad, ', '.join('%s (%s)' % (o['actor'], o['mesh']) for o in outside[:12]),
                        ', ...' if len(outside) > 12 else ''))
    if args.dry:
        result.summary = '%s of %s holds %d pieces (%s) on %d floor(s); nothing was saved.' % (out['building'], entry['id'], out['pieces'], kinds, len(out['floors']))
        return result
    saved, height = out['saved'], out['height']
    result.revision = saved.get('revision')
    floor_at = height['lowestFloor'] - height['gridBottom'] - height['step']
    if args.ground_bottom:
        where = 'its lowest piece or floor box is at height 0 (%g above the source grid bottom)' % height['step']
    elif height['kept'] or not height['found']:
        where = ('its height 0 is %s\'s grid bottom, as the editor\'s Save as prefab has it%s; its lowest floor box starts %g '
                 'over it' % (entry['id'], '' if height['kept'] else ' (no floor tile of the map is round it to find its ground)',
                              round(floor_at, 2)))
    else:
        where = ('its height 0 is its own ground, the level the map\'s floor tiles round it are on: %g over %s\'s grid bottom '
                 '(its lowest floor box starts %g over height 0)' % (height['step'], entry['id'], round(floor_at, 2)))
    corner = taken_from(out['base'], height['step'], scene.origin if scene is not None else None)
    if corner is not None:
        result.data['corner'] = corner
    result.summary = ('The prefab %s%s: %s, %d building(s)%s, %s by %s tiles (%s); %s. It is at revision %s: the page\'s '
                      'Save as prefab saves it, then this command saves its building and height into it.%s' % (
                          saved['name'], ' (replacing the one of that name)' if replace else '',
                          counts_words(saved), saved['buildings'], ' with its floors the cursor\'s' if args.cursor else '',
                          *(saved.get('tiles') or ['?', '?']), kinds, where, saved.get('revision'),
                          (' It was taken from %s with its corner at tile %s, its height 0 at %s (z %g): pasted there on a map '
                           'of %s, it stands where the game has it.' % (entry['id'], corner['words'], corner['height'],
                                                                          corner['at'][2], entry['id'])) if corner else ''))
    result.next = ('mapmaker prefab check %s, mapmaker prefab test %s --quick; %s, %s%s' % (
        quoted(saved['name']), quoted(saved['name']), paste_words(saved['name']), PASTE_Z[1],
        ('; back where the game has it, on a map of %s: ctx.paste(%r, %g, %g, %g), or {"op": "paste", "prefab": %s, "at": %s}'
         % (entry['id'], saved['name'], *corner['at'], json.dumps(saved['name']), json.dumps(corner['at'])))
        if corner else ''))
    return result


def taken_from(base, step, origin):
    """Where a prefab from a building stood in its map: {at (the world point of its corner, height 0 at its ground:
    where a paste puts it back), tile [i, j] of the map's grid (fractions kept), level (of height 0, or a fraction),
    words, height}, or None when the map's grid is not at hand (no export)."""
    if origin is None or not (isinstance(base, list) and len(base) == 3):
        return None
    at = [int(v) if float(v).is_integer() else v for v in (round(base[0], 4), round(base[1], 4), round(base[2] + step, 4))]
    tile = [round((at[0] - origin[0]) / game_scene.TILE, 4) + 0, round((at[1] - origin[1]) / game_scene.TILE, 4) + 0]
    level = round((at[2] - origin[2]) / game_scene.LEVEL, 4) + 0
    tile = [int(v) if float(v).is_integer() else v for v in tile]
    whole = float(level).is_integer()
    level = int(level) if whole else level
    return dict(at=at, tile=tile, level=level, words='%g, %g' % tuple(tile),
                height='level %g' % level if whole else 'height %g over the grid\'s bottom' % (at[2] - origin[2]))


def run_prefab_list(args):
    if getattr(args, 'editor', None) is not None:
        import editor_reads         # (the user's library, read only: a family of its own)
        return editor_reads.run_editor_prefab_list(args)
    ws = workspace.current(args)
    result = Result('prefab list')
    with workspace_server.session(ws) as client:
        prefabs = client.get('/prefabs.json').get('prefabs') or []
    result.data['prefabs'] = prefabs
    result.summary = '\n'.join('%-40s %3s x %-3s tiles  %-38s %d building(s)  revision %-3s %s' % (
        (p.get('name') or '')[:40], *(p.get('tiles') or ['?', '?']), counts_words(p), p.get('buildings') or 0, p.get('revision'), p['id'])
        for p in prefabs) or 'The workspace\'s prefab library is empty.'
    for p in prefabs:
        if p.get('missingMaps'):
            result.note('missing-maps', '%s lacks a source for pieces from %s.' % (p['name'], ', '.join(p['missingMaps'])))
    return result


def add_commands(commands):
    import blank_maps
    blank_maps.add_command(commands)
    p = commands.leaf('restore-replaced', restore_replaced, 'Preview restoration after new --replace was interrupted before saving')
    p.add_argument('key')
    p.add_argument('--apply', action='store_true', help='restore the missing workspace project and builds')
    p = commands.leaf('new', run_new, 'Start a map: a base map cleared by the editor\'s own Clear map and saved here',
                      description='Open the base map headless on this workspace\'s server, clear it with the editor\'s own Clear '
                      'map (every part of the map\'s whole play area, its ground pieces too, even past a smaller grid; the scenery '
                      'outside the play area, the sky, the light and the sound stay: mapmaker scene left <key> shows what '
                      'is left), and save it as a new project with a fresh id. The saved document is kept as '
                      'maps/<key>/base.json: every generation starts from it.')
    p.add_argument('map', help='the base map\'s id, as mapmaker maps lists it')
    p.add_argument('name', help='the new project\'s name (the map\'s name in the game is made from it)')
    p.add_argument('size', nargs='*', type=int, metavar='tiles', help='the cleared grid: width height levels, in tiles (default: the map\'s own)')
    p.add_argument('--keep-layout', action='store_true', help='save the intact game map for edits, keeping its grid')
    p.add_argument('--key', help='the map\'s folder name under maps/ (default: made from the name)')
    p.add_argument('--replace', action='store_true', help='start an existing map\'s base over (another base map or grid): a '
                   'new cleared project, which maps/<key> then names, its generator.py, sources.json, marks.json and runs '
                   'kept. The old project (the workspace\'s own draft) is moved out of the workspace\'s store, with its '
                   'builds, into a run of the map (replaced/), never deleted, so the new one takes its map names; it stays '
                   'in the store where a page keeps unsaved changes of it. Not for a map fetched from or published to the '
                   'user\'s editor')
    commands.group('prefab', 'Prefabs: a building saved as one, pasted, checked and tested')
    p = commands.leaf('from-building', run_from_building, 'Save a building of a game map as a prefab in the workspace\'s library',
                      group='prefab', description='Open a game map headless, select everything standing in one building\'s floor '
                      'boxes and save it with the editor\'s own Save as prefab: its pieces, lights, floors and groups as the '
                      'editor records them, and the building with its floor boxes. Its height 0 is the building\'s own ground, '
                      'the level most of the map\'s floor tiles round it are on (the answer says how far over the map\'s grid '
                      'bottom that is), so a paste on a map\'s ground stands on it. mapmaker scene buildings <map> lists a '
                      'map\'s buildings.')
    p.add_argument('map', help='the map the building is in')
    p.add_argument('volume', help='the building volume\'s short name, such as XComBuildingVolume_0')
    p.add_argument('name', help='the prefab\'s name')
    p.add_argument('--skip', help='mesh names to leave out, separated by commas: whole names in any case (mapmaker scene kit '
                   '<map> --building <volume> lists them); a name that leaves nothing out is warned of')
    p.add_argument('--pad', type=float, default=10, help='how far outside the boxes a pivot may stand (default 10 units; '
                   'more takes what stands against the outside walls, such as a ladder up to the roof; the answer names '
                   'each piece taken that stands outside the boxes)')
    p.add_argument('--cursor', action='store_true', help='make the building\'s floors the cursor\'s (cursorFloors): the mouse '
                   'wheel stops at each of its floors where it is pasted, as the editor\'s Buildings view sets it')
    p.add_argument('--replace', action='store_true', help='save over the library\'s prefab of that name, as its next revision')
    heights = p.add_mutually_exclusive_group()
    heights.add_argument('--ground-bottom', action='store_true', help='set the lowest piece or floor box to height 0, '
                         'moving the whole saved selection together')
    heights.add_argument('--keep-height', action='store_true', help='keep the editor\'s height 0, the map\'s grid bottom, under '
                   'the building (a building whose floor is a level over that stands a level over any ground it is pasted on)')
    p.add_argument('--dry', action='store_true', help='only say what would be selected')
    p = commands.leaf('list', run_prefab_list, 'List the workspace\'s prefab library: each prefab\'s size, pieces, lights, '
                      'buildings, revision and id; with --editor, the user\'s editor\'s (read only)', group='prefab',
                      description='List the workspace\'s own prefab library: each prefab\'s size, pieces, lights, buildings, '
                      'revision and id. With --editor, list the user\'s editor\'s library instead, only reading there and '
                      'copying nothing (prefab fetch copies one from it into the workspace; prefab import sends one of the '
                      'workspace\'s to it): each prefab\'s id, exact name, revision, tiles, whether a page keeps unsaved '
                      'changes of it, how many share its name (any case) and what the workspace holds of it; a file the '
                      'editor lists but can\'t read is said apart, by its file name. Both lists report missing source maps '
                      '(missingMaps in JSON) using the current game and imports when available.')
    p.add_argument('--editor', nargs='?', const=MAIN, metavar='<url>',
                   help='list the user\'s editor\'s library, on this computer (alone: %s, the editor the user keeps open)' % MAIN)
