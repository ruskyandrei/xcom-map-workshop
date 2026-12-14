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


def scene_data():
    """The spine's export with a fence of three sections along row 10 (tiles 2 to 4), a car (its body naming its glass:
    one of the map's assemblies), a light, an effect and two alien pods."""
    data = sf.scene_data()
    z = ORIGIN[2]
    data['meshes']['13'] = dict(name='Fences.Meshes.FenceSection', bounds=[0, 0, 60, 48, 4, 60, 80])
    data['meshes']['14'] = dict(name='Fences.Meshes.FenceGate', bounds=[0, 0, 60, 48, 6, 60, 80])
    data['meshes']['15'] = dict(name='Cars.Meshes.SedanBody', bounds=[0, 0, 60, 100, 50, 60, 130])
    data['meshes']['16'] = dict(name='Cars.Meshes.SedanGlass', bounds=[0, 0, 90, 60, 45, 30, 80])
    for k, i in ((70, 2), (71, 3), (72, 4)):
        data['objects'].append(sf.placed('XComDestructibleActor_%d' % k, '13', 'XComDestructibleActor', (tile_x(i), FENCE_Y, z)))
    data['objects'].append(sf.placed('XComDestructibleActor_80', '14', 'XComDestructibleActor', (tile_x(12), ORIGIN[1] + 96 * 25 + 48, z)))
    car = (tile_x(8), ORIGIN[1] + 96 * 14 + 48, z)
    data['objects'].append(sf.placed('XComDestructibleActor_90', '15', 'XComDestructibleActor', car, yaw=16384, partner=P + 'XComFracLevelActor_91'))
    data['objects'].append(sf.placed('XComFracLevelActor_91', '16', 'XComFracLevelActor', (car[0], car[1], z + 40), yaw=16384))
    data['lights'] = [dict(actor=P + 'PointLight_3', kind='point', location=[tile_x(5), FENCE_Y + 200, z + 300], rotation=[0, 0, 0],
                           color=[1, 1, 1, 1], brightness=1.0, radius=512)]
    data['effects'] = [dict(actor=P + 'Emitter_4', location=[tile_x(9), FENCE_Y + 400, z], rotation=[0, 0, 0], system='FX.Fire.FireSmall')]
    data['spawns'] = [dict(actor=P + 'XComAlienPod_0', kind='pod', location=list(SPAWN), rotation=[0, 0, 0]),
                      dict(actor=P + 'XComAlienPod_1', kind='pod', location=[SPAWN[0] + 96 * 4, SPAWN[1], SPAWN[2]], rotation=[0, 16384, 0])]
    data['missions'] = [dict(type='Abduction', label='Abduction'), dict(type='TerrorSite', label='Terror')]
    return data


def library():
    """The spine's library with the gate: FenceGate, placed once on the depot map."""
    lib = sf.Library()
    lib.entries.append(sf.entry('gate', 'FenceGate', MAP, 'XComDestructibleActor_80', 1, mesh='FenceGate'))
    lib.records[(MAP, 'XComDestructibleActor_80')] = [sf.part('XComDestructibleActor_80', (tile_x(12), ORIGIN[1] + 96 * 25 + 48, ORIGIN[2]))]
    lib.boxes['XComDestructibleActor_80'] = [-48, 48, -6, 6, 0, 120]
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
        x0=0, x1=384, y0=-8, y1=8, z0=-16, z1=256, free=1, tall='repeat', seed=100005, look=dict(mesh='BrickWall256', measure=1),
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


def fetched(ws, stand, key='depot'):
    """The user's project as a fetch leaves it in the workspace: the export in the cache, the working copy saved in the
    workspace's store (a project file), the baseline in maps/<key>/published and map.json's copy record; no cleared
    base. Gives (folder, the saved copy)."""
    sf.write_scene(ws.cache, scene_data())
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


def unrelated(document, keys):
    """The serialised text of each top-level key of a document but `keys`: what must be byte for byte as it was."""
    return {k: json.dumps(v, indent=1, ensure_ascii=False) for k, v in document.items() if k not in set(keys) | {'revision', 'savedAt'}}
