"""What the tests of inspect, patch apply and review share (project_edits.py, change_ops.py, project_view.py): a made-up
depot map exported into a workspace's cache (a fence of three breakable sections, a car of a body and its glass,
a light and an effect of the map's own, alien spawn points), a piece library with a gate to put in the fence, and a
project of the user's fetched into the workspace (a baseline and a working copy) that holds an off-grid crate in a
group, a cover block that breaks with two fence sections, a made wall, a building, a landing zone, missions, a picture
name and a field the editor does not know. No game install is read. Each test file imports this, never another test
file."""
import copy
import json
import uuid

import mapmaking_fixtures as fx     # (puts tools/ and the folders the modules use on the path)  # noqa: F401
import spine_fixtures as sf
import map_runs

P = sf.P
MAP, SHA, ORIGIN = sf.MAP, sf.SHA, sf.ORIGIN
FENCE_Y = ORIGIN[1] + 96 * 10 + 48         # the fence's line: the middle of row 10
SPAWN = [ORIGIN[0] + 96 * 6 + 48, ORIGIN[1] + 96 * 20 + 48, ORIGIN[2] + 28]


def tile_x(i):
    return ORIGIN[0] + 96 * i + 48


VOLUME = [ORIGIN[0] + 96 * 12, ORIGIN[1] + 96 * 18, ORIGIN[2] - 16, ORIGIN[0] + 96 * 15, ORIGIN[1] + 96 * 21, ORIGIN[2] + 240]


def scene_data(spawn_kit=False):
    """The spine's export with a fence of three sections along row 10 (tiles 2 to 4), a car (its body naming its glass:
    one of the map's assemblies), a light, an effect and two alien pods. `spawn_kit`: the pods with the values export
    33 reads (the second the commander's place), a Meld point and a no-spawn volume."""
    data = sf.scene_data()
    z = ORIGIN[2]
    data['meshes']['13'] = dict(name='Fences.Meshes.FenceSection', bounds=[0, 0, 60, 48, 4, 60, 80])
    data['meshes']['14'] = dict(name='Fences.Meshes.FenceGate', bounds=[0, 0, 60, 48, 6, 60, 80])
    data['meshes']['15'] = dict(name='Cars.Meshes.SedanBody', bounds=[0, 0, 60, 100, 50, 60, 130])
    data['meshes']['16'] = dict(name='Cars.Meshes.SedanGlass', bounds=[0, 0, 90, 60, 45, 30, 80])
    for k, i in ((70, 2), (71, 3), (72, 4)):
        data['objects'].append(sf.placed('XComDestructibleActor_%d' % k, '13', 'XComDestructibleActor', (tile_x(i), FENCE_Y, z)))
    # (the first fence's sections' materials, by the export's keys: inspect --target names them slot by slot)
    data.setdefault('materials', {}).update({'m-fence': dict(name='Fences.Materials.Chainlink'), 'm-post': dict(name='Fences.Materials.Post')})
    data['objects'][-3]['materials'] = ['m-fence', 'm-post', 'm-gone']
    data['objects'].append(sf.placed('XComDestructibleActor_80', '14', 'XComDestructibleActor', (tile_x(12), ORIGIN[1] + 96 * 25 + 48, z)))
    car = (tile_x(8), ORIGIN[1] + 96 * 14 + 48, z)
    data['objects'].append(sf.placed('XComDestructibleActor_90', '15', 'XComDestructibleActor', car, yaw=16384, partner=P + 'XComFracLevelActor_91'))
    data['objects'].append(sf.placed('XComFracLevelActor_91', '16', 'XComFracLevelActor', (car[0], car[1], z + 40), yaw=16384))
    # (a light the editor may change, baked into the map; and one made by the bake for a glowing surface, view only)
    data['lights'] = [dict(actor=P + 'PointLight_3', kind='point', layer='base', role='area', location=[tile_x(5), FENCE_Y + 200, z + 300],
                           rotation=[0, 0, 0], color=[1, 1, 1, 1], brightness=1.0, radius=512),
                      dict(actor=P + 'PointLight_5', id='light-5', kind='point', layer='base', role='static', location=[tile_x(7), FENCE_Y + 200, z + 280],
                           rotation=[0, 0, 0], color=[1, 0.8, 0.6, 1], brightness=2.0, radius=640, falloffExponent=2.0, enabled=True,
                           lightmapGuid='00000000-0000-0000-0000-000000000005', bakedInto=['Lightmap_1'])]
    data['effects'] = [dict(actor=P + 'Emitter_4', location=[tile_x(9), FENCE_Y + 400, z], rotation=[0, 0, 0], system='FX.Fire.FireSmall')]
    data['sounds'] = [dict(actor=P + 'AmbientSound_6', location=[tile_x(9), FENCE_Y + 500, z + 64], rotation=[0, 0, 0], cue='Amb.Wind')]
    data['spawns'] = [dict(actor=P + 'XComAlienPod_0', kind='pod', location=list(SPAWN), rotation=[0, 0, 0]),
                      dict(actor=P + 'XComAlienPod_1', kind='pod', location=[SPAWN[0] + 96 * 4, SPAWN[1], SPAWN[2]], rotation=[0, 16384, 0])]
    data['missions'] = [dict(type='Abduction', label='Abduction'), dict(type='TerrorSite', label='Terror')]
    if spawn_kit:
        value = lambda v: dict(value=v, **{'from': 'map'})      # noqa: E731
        data['spawns'][0].update(actorClass='XComAlienPod', listed=True, values=dict(commander=value(False), secondary=value(False), use=value(True)))
        data['spawns'][1].update(actorClass='XComAlienPod', listed=True, values=dict(commander=value(True), secondary=value(False), use=value(True)))
        data['spawns'] += [
            dict(actor=P + 'XComMeldContainerSpawnPoint_2', kind='meld', actorClass='XComMeldContainerSpawnPoint', listed=True,
                 location=[SPAWN[0] - 96 * 3, SPAWN[1], SPAWN[2]], rotation=[0, 0, 0],
                 values=dict(difficulty=value('Easy'), destroyedOnTurn=value(5), spawnGroup=value(1))),
            dict(actor=P + 'XComNoSpawnVolume_3', kind='noSpawn', actorClass='XComNoSpawnVolume', listed=True,
                 location=[(VOLUME[0] + VOLUME[3]) / 2, (VOLUME[1] + VOLUME[4]) / 2, VOLUME[2]], rotation=[0, 0, 0],
                 box=dict(min=VOLUME[:3], max=VOLUME[3:]), values=dict(aliens=value(True), civilians=value(True)))]
    return data


def library():
    """The spine's library with the gate: FenceGate, placed once on the depot map."""
    lib = sf.Library()
    lib.entries.append(sf.entry('gate', 'FenceGate', MAP, 'XComDestructibleActor_80', 1, mesh='FenceGate'))
    lib.records[(MAP, 'XComDestructibleActor_80')] = [sf.part('XComDestructibleActor_80', (tile_x(12), ORIGIN[1] + 96 * 25 + 48, ORIGIN[2]))]
    lib.boxes['XComDestructibleActor_80'] = [-48, 48, -6, 6, 0, 120]
    # (looks name their meshes by path, as the catalogue does and the compiler's free form asks)
    for kind in ('walls', 'slabs', 'ground'):
        for look in lib.looks[kind]:
            look['mesh'] = 'Looks.Meshes.' + look['mesh']
    return lib


def crate(serial, location, **more):
    record = dict(id='00000000-0000-4000-8000-%012d' % serial, actor='%sXComLevelActor_7_copy%d' % (P, serial),
                  components=[P + 'XComLevelActor_7.StaticMeshComponent_0'], location=list(location), rotation=[0, 0, 0],
                  prefab=None, partner=None, **{'from': dict(package=sf.OTHER, level='base', actor=P + 'XComLevelActor_7')})
    record.update(more)
    return record


CRATE_GROUP = 'c0000000-0000-4000-8000-000000000001'
PAIR_GROUP = 'c0000000-0000-4000-8000-000000000002'


def project_document(project_id, name='Depot'):
    """The user's project: the crate off the grid and its neighbour in a group, a low cover block breaking with fence
    sections 71 and 72, a made wall, a building, a landing zone, two missions, a picture and a field of its own."""
    z = ORIGIN[2]
    block = dict(id='00000000-0000-4000-8000-000000000003', actor=P + 'CoverBlock_copy3', template=dict(kind='cover', version=2),
                 cover=dict(type='low', size=[192, 16], heights=[-12, 84]), location=[tile_x(3) - 48, FENCE_Y - 8, z], rotation=[0, 0, 0])
    wall = crate(4, [tile_x(14) - 48, ORIGIN[1] + 96 * 4, z], generated=dict(kind='fracWall', version=5, wall=dict(
        x0=0, x1=384, y0=-8, y1=8, z0=-16, z1=256, free=1, tall='repeat', seed=100005, look=dict(mesh='Looks.Meshes.BrickWall256', measure=1),
        openings=[dict(x0=96, x1=192, z0=0, z1=200)])))
    wall['actor'] = P + 'XComLevelActor_31_copy4'
    wall['from'] = dict(package=MAP, level='base', actor=P + 'XComLevelActor_31')
    wall['components'] = [P + 'XComLevelActor_31.StaticMeshComponent_0']
    base = lambda actor: dict(package=MAP, level='base', actor=P + actor)    # noqa: E731
    doc = sf.project_document(
        project_id, name,
        added=[crate(1, [109.37, 2789.5, z]), crate(2, [300, 2789.5, z]), block, wall],
        groups=[dict(id=CRATE_GROUP, locked=True, breakTogether=False,
                     members=[dict(added=P + 'XComLevelActor_7_copy1'), dict(added=P + 'XComLevelActor_7_copy2')]),
                dict(id=PAIR_GROUP, locked=True, breakTogether=True,
                     members=sorted([dict(added=P + 'CoverBlock_copy3'), base('XComDestructibleActor_71'), base('XComDestructibleActor_72')],
                                    key=lambda m: json.dumps(m, sort_keys=True)))],
        overrides=[dict(target=base('XComLevelActor_60'), deleted=True)],
        buildings=[dict(id='shed', name='Shed', kind='building', floors=[dict(boxes=[[ORIGIN[0] + 960, ORIGIN[1] + 960, z, ORIGIN[0] + 1344,
                                                                                         ORIGIN[1] + 1344, z + 192]])])],
        landingZones=[dict(id='lz1', location=[tile_x(10), ORIGIN[1] + 96 * 2 + 48, z + 64], direction='north', kind='normal')],
        missions=[dict(record=0), dict(kind='TerrorSite')], nextSerial=4,
        picture=dict(sha256='ab' * 32), futureField=dict(kept=[1, 2.5, 'three']))
    from patch_ops import sort_records
    return sort_records(doc)


def fetched(ws, stand, key='depot', spawn_kit=False):
    """The user's project as a fetch leaves it in the workspace: the export in the cache, the working copy saved in the
    workspace's store (a project file), the baseline in maps/<key>/published and map.json's copy record; no cleared
    base. Gives (folder, the saved copy)."""
    sf.write_scene(ws.cache, scene_data(spawn_kit))
    document = project_document(str(uuid.uuid4()))
    saved = stand.projects.add(document)
    data = ws_file(ws, saved['id']).read_bytes()
    folder = map_runs.MapFolder(ws, key)
    folder.published.mkdir(parents=True)
    (folder.published / 'baseline.json').write_bytes(data)
    map_runs.write_json(folder.published / 'record.json', dict(how='fetch', id=saved['id'], revision=saved['revision'], sha256=sf.sha256(data)))
    folder.write_record(id=saved['id'], name=saved['name'], map=MAP, sha256=SHA, editor='http://127.0.0.1:8797',
                        copy=dict(sha256=sf.sha256(data), base=saved['revision']))
    return folder, saved


def ws_file(ws, project_id):
    """The working copy's file in the workspace's projects folder."""
    import projects
    return projects.ProjectStore(ws.projects).path(project_id)


def copy_now(ws, project_id):
    """(document, bytes, sha256) of the working copy as its file holds it."""
    data = ws_file(ws, project_id).read_bytes()
    return json.loads(data), data, sf.sha256(data)


def change_list(ws, project_id, operation, changes, snap=None, sha=None, revision=None):
    """A change list against the working copy as it is now (its sha256 and revision, unless given)."""
    document, _, digest = copy_now(ws, project_id)
    value = dict(format='mapmaker-changes', version=1, project=project_id,
                 copy=dict(sha256=sha or digest, revision=revision if revision is not None else document['revision']),
                 operation=operation, changes=copy.deepcopy(changes))
    if snap:
        value['snap'] = snap
    return value


def write_list(folder, value, name='changes.json'):
    path = folder / name
    path.write_text(json.dumps(value, indent=1), encoding='utf-8', newline='\n')
    return path


def by_actor(document, short):
    return next(r for r in document['added'] if r['actor'].endswith('.' + short))


def override_of(document, short):
    return next((o for o in document.get('overrides') or [] if o['target']['actor'].endswith('.' + short)), None)


def text_of(answer):
    """A --json answer as mapmaker prints it without --json: its lines."""
    from command_results import Result
    result = Result(answer['command'], answer.get('target'))
    result.status = None if answer['status'] == 'ok' else answer['status']
    result.revision, result.run, result.summary, result.next = (answer.get(k) for k in ('revision', 'run', 'summary', 'next'))
    result.findings, result.evidence = answer['findings'], answer['evidence']
    return result.lines()


def unrelated(document, keys):
    """The serialised text of each top-level key of a document but `keys`: what must be byte for byte as it was."""
    return {k: json.dumps(v, indent=1, ensure_ascii=False) for k, v in document.items() if k not in set(keys) | {'revision', 'savedAt'}}


# ---- prefabs pasted by a page --------------------------------------------------------------------------------------

SHELL = {'skins': [{'look': {'mesh': 'Looks.Meshes.BrickWall256', 'material': 'Bricks.Warehouse'}, 'map': {'mode': 'run'}}],
         'parts': [{'kind': 'plate', 'outline': [[0, 0], [96, 0], [96, 96], [0, 96]], 'z0': 0, 'z1': 8, 'skin': 0}], 'role': 'structure'}


def prefab(ws, name='Loading Dock'):
    """A prefab of the workspace's library: two crates, a made wall in a look of its own, and a building of one floor
    (its cutaway). Gives the saved prefab."""
    import prefabs
    import prefab_fixtures as pfx
    document = pfx.prefab_document(name=name)
    wall = crate(9, [0, 144, 0], generated=dict(kind='fracWall', version=5, wall=dict(
        x0=0, x1=288, y0=-8, y1=8, z0=-16, z1=200, free=1, tall='repeat', seed=100009, look=dict(mesh='Looks.Meshes.BrickWall256B', measure=1))))
    wall['actor'] = P + 'XComLevelActor_31_copy9'
    wall['from'] = dict(package=MAP, level='base', actor=P + 'XComLevelActor_31')
    wall['components'] = [P + 'XComLevelActor_31.StaticMeshComponent_0']
    wall.pop('id')
    document['pieces'] = [p for p in document['pieces'] if 'template' not in p] + [wall]
    document['donors'].append(dict(package=MAP, sha256=SHA))
    store = prefabs.PrefabStore(ws.prefabs)
    store.save(document['id'], document, 0)
    return store.load(document['id'])


def serve_pastes(stand, ws, project_id, operations, count=2):
    """The routes a paste on a disposable copy asks: the library's prefabs, a map name for the copy (a new one each
    time), and the copies' project routes (by the ids project_edits.scratch_id gives each operation's pastes)."""
    import prefabs
    import project_edits
    store = prefabs.PrefabStore(ws.prefabs)
    stand.editor.routes[('GET', '/prefabs.json')] = lambda body: dict(folder=str(ws.prefabs), prefabs=store.list())
    for p in store.list():
        stand.editor.routes[('GET', '/prefabs/%s/prefab.json' % p['id'])] = lambda body, pid=p['id']: store.load(pid)
    offered = iter(range(1, 1000))

    def names(body):
        n = next(offered)
        return dict(output=dict(shipAs='Scratch%d' % n, patch='Scratch%d_patch' % n), conflicts=[])
    stand.editor.routes[('POST', '/projects/output-names')] = names
    for operation in operations:
        for n in range(1, count + 1):
            stand.projects.serve(project_edits.scratch_id(project_id, operation, n))


class PastingPage:
    """A page_runner.PageSession stand-in whose paste is the editor's in what it saves (prefab_fixtures.PastingPage's
    rule, the prefab's corner at the target): each piece copied to the target plus its place in the prefab, named
    <its source>_copy<n> from the project's counter, its made numbers and links kept, its buildings anew and one group
    of them all marked with the prefab, saved through the projects store. `left` pieces of a prefab are not placed;
    `tidies`: the save writes the project's other pieces' places in whole units, as a page that tidies what it loads."""

    def __init__(self, ws, left=0, tidies=False):
        import projects
        import prefabs
        self.projects, self.prefabs, self.left = projects.ProjectStore(ws.projects), prefabs.PrefabStore(ws.prefabs), left
        self.tidies = tidies
        self.opened = []

    def __call__(self, client):
        self.client = client
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def open(self, map_id, project=None, prefab=None, mission=None, timeout=None):
        self.opened.append(dict(map=map_id, project=project))
        self.project = project

    def run(self, body, arg=None):
        if body.strip().startswith('return viewer.data.tileGrid.origin'):
            return list(ORIGIN)
        pastes, _ = arg
        doc = self.projects.load(self.project)
        if self.tidies:
            for r in doc['added']:
                if isinstance(r.get('location'), list):
                    r['location'] = [round(v) for v in r['location']]
        out = []
        for p in pastes:
            prefab = self.prefabs.load(p['prefab'])
            pieces = prefab['pieces'][:len(prefab['pieces']) - self.left]
            serial, names, members, actors = doc.get('nextSerial', 0), {}, [], []
            for piece in pieces:
                serial += 1
                names[piece['actor']] = '%s_copy%d' % ((piece.get('from') or {}).get('actor') or piece['actor'].rsplit('_copy', 1)[0], serial)
            for piece in pieces:
                record = dict(copy.deepcopy(piece), id=str(uuid.uuid4()), actor=names[piece['actor']],
                              location=[p['target'][k] + piece['location'][k] for k in range(3)])
                if record.get('partner'): record['partner'] = names.get(record['partner'])
                doc['added'].append(record)
                actors.append(record['actor'])
                members.append(dict(added=record['actor']))
            for b in prefab.get('buildings') or []:
                bid = str(uuid.uuid4())
                doc.setdefault('buildings', []).append(dict(id=bid, name=b.get('name'), kind=b.get('kind', 'building'), floors=[
                    dict(boxes=[[v + p['target'][k % 3] for k, v in enumerate(box)] for box in f['boxes']]) for f in b['floors']]))
                members.append(dict(building=bid))
            doc['groups'].append(dict(id=str(uuid.uuid4()), locked=True, breakTogether=False,
                                      prefab=dict(id=prefab['id'], name=prefab['name'], revision=prefab['revision']), members=members))
            doc['nextSerial'] = serial
            out.append(dict(prefab=prefab['name'], id=prefab['id'], pasted=len(actors), of=len(prefab['pieces']),
                            buildings=len(prefab.get('buildings') or []), groups=1, actors=actors, offset=[0, 0]))
        saved = self.projects.save(self.project, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt', 'file')}, doc['revision'])
        return dict(out=out, revision=saved['revision'])
