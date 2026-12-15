"""What the tests of the study commands and the pictures share (scene_study, map_pictures): a made-up map export with
the things a map places (pieces with their roles, a building's floors and kit, lights, effects, sounds, decals, a
landing, spawn points, a background sound and a Long War patch level), written into a workspace's cache; a cleared
project of it saved in the workspace's own store with its map folder; a stand-in page for the pictures; and the
command run with --json. No game install is read. Each test file imports this, never another test file."""
import base64
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import uuid

import mapmaking_fixtures as fx     # (puts tools/ and the folders the modules use on the path)
import map_runs
import projects

MAP = 'URB_Study'
SHA = hashlib.sha256(b'URB_Study').hexdigest()
EXPORTER = 40                       # an exporter version the Build takes (compiler.EXPORT_MINIMUM or newer)
ORIGIN = [-480.0, -960.0, 0.0]      # tile (0, 0)'s low corner: not the world's origin
DIMENSIONS = [12, 10, 4]
TILE, LEVEL = 96, 64
P = 'TheWorld.PersistentLevel.'


def at(i, j, z=0.0):
    """The middle of tile (i, j) (fractions allowed) at a height, in game units."""
    return [ORIGIN[0] + TILE * (i + 0.5), ORIGIN[1] + TILE * (j + 0.5), ORIGIN[2] + z]


def placed(actor, mesh, cls, location, yaw=0, roles=(), collides=False, **more):
    """One placed object of an export, as scene.json lists it; `roles` are the roles switched on."""
    flags = dict(family='plain', roles={r: ('on' if r in roles else 'off') for r in ('walking', 'cover', 'sight', 'mouse', 'floor')},
                 collides=collides)
    o = dict(actor=P + actor, component=P + actor + '.StaticMeshComponent_0', actorClass=cls, mesh=mesh, location=list(location),
             rotation=[0, yaw, 0], scale=[1, 1, 1], hidden=False, sceneryRole='interior', layer='base', pieceFlags=flags, floors=[])
    o.update(more)
    return o


def study_scene():
    """A map of 12 by 10 tiles: ground under it all (too large for a plan mark), four crates (low cover, one hidden
    piece beside them), a brick wall on the low-i side of tiles (8, 2) and (8, 3), a shed (one building of two floors)
    whose kit is three wall panels in a row 96 apart, a door and a window, a lamp post outside the grid, a point light
    and the sun, a fire effect beside the crates, a camp fire sound, a decal; a landing of two soldier places; a pod, an
    alien spawn point and a no-spawn volume; a background sound, a Long War patch level and some triggers."""
    z = ORIGIN[2]
    meshes = {
        '1': dict(name='Crates.Meshes.WoodenCrateA', bounds=[0, 0, 40, 40, 40, 40, 70]),       # 80 x 80 x 80, its pivot low in the middle
        '2': dict(name='Walls.Meshes.BrickWallA', bounds=[0, 96, 128, 8, 96, 128, 160]),       # 16 x 192 x 256, along y from its pivot
        '3': dict(name='Shed.Meshes.ShedWallPanel', bounds=[48, 0, 96, 48, 6, 96, 100]),       # 96 x 12 x 192, along x
        '4': dict(name='Shed.Meshes.ShedDoorA', bounds=[48, 0, 100, 48, 4, 100, 100]),
        '5': dict(name='Shed.Meshes.ShedWindowGlass', bounds=[48, 0, 80, 48, 2, 40, 60]),
        '6': dict(name='Ground.Meshes.ConcreteGround', bounds=[0, 0, -4, 2000, 2000, 4, 2800]),
        '7': dict(name='Street.Meshes.LampPost', bounds=[0, 0, 200, 10, 10, 200, 200]),
    }
    objects = [
        placed('XComLevelActor_1', '6', 'XComLevelActor', at(6, 5)),
        placed('XComDestructibleActor_10', '1', 'XComDestructibleActor', at(2, 2), roles=('cover', 'walking', 'sight'), collides=True),
        placed('XComDestructibleActor_11', '1', 'XComDestructibleActor', at(3, 2), roles=('cover', 'walking', 'sight'), collides=True),
        placed('XComDestructibleActor_12', '1', 'XComDestructibleActor', at(2, 3), yaw=16384, roles=('cover', 'walking', 'sight'), collides=True),
        placed('XComDestructibleActor_13', '1', 'XComDestructibleActor', at(3, 3), roles=('cover', 'walking', 'sight'), collides=True),
        placed('XComLevelActor_14', '1', 'XComLevelActor', at(4, 2), hidden=True),
        placed('XComLevelActor_20', '2', 'XComLevelActor', [ORIGIN[0] + 8 * TILE, ORIGIN[1] + 2 * TILE, z], roles=('cover', 'walking', 'sight'),
               collides=True),
        placed('XComLevelActor_40', '7', 'XComLevelActor', [ORIGIN[0] - 600, ORIGIN[1] + 300, z], sceneryRole='backdrop'),
    ]
    # the shed: tiles 4 to 6 by 6 to 8, its front wall along x at tile 6's low side, made of three panels 96 apart
    shed = [placed('XComLevelActor_%d' % (30 + k), '3', 'XComLevelActor', [ORIGIN[0] + TILE * (4 + k), ORIGIN[1] + 6 * TILE, z],
                   roles=('cover', 'walking', 'sight'), collides=True, floors=[dict(building=7, floor=0)]) for k in range(3)]
    shed += [placed('XComLevelActor_33', '4', 'XComDoor', [ORIGIN[0] + 5 * TILE, ORIGIN[1] + 9 * TILE, z], floors=[dict(building=7, floor=0)]),
             placed('XComLevelActor_34', '5', 'XComLevelActor', [ORIGIN[0] + 4 * TILE, ORIGIN[1] + 9 * TILE, z + 60],
                    floors=[dict(building=7, floor=0)])]
    objects += shed

    def box(lo, hi):
        return dict(min=list(lo), max=list(hi))
    x0, y0 = ORIGIN[0] + 4 * TILE, ORIGIN[1] + 6 * TILE
    buildings = [dict(id=7, actor='XComBuildingVolume_7', name=P + 'XComBuildingVolume_7', isUfo=False,
                      floors=[dict(index=0, bottom=z, top=z + 192, boxes=[box((x0, y0, z), (x0 + 3 * TILE, y0 + 3 * TILE, z + 192))]),
                              dict(index=1, bottom=z + 192, top=z + 384, boxes=[box((x0, y0, z + 192), (x0 + 3 * TILE, y0 + 3 * TILE, z + 384))])])]
    floor_tiles = [dict(tile=[i, j, 0], location=at(i, j)[:2] + [z], actor=None) for i in range(DIMENSIONS[0]) for j in range(DIMENSIONS[1])]
    floor_tiles += [dict(tile=[i, j, 3], location=at(i, j)[:2] + [z + 192], actor=None) for i in range(4, 7) for j in range(6, 9)]
    return dict(
        schemaVersion=1, exporterVersion=EXPORTER, name=MAP, scope='map', source=dict(file='<game>/%s.upk' % MAP, sha256=SHA),
        tileGrid=dict(origin=list(ORIGIN), dimensions=list(DIMENSIONS), size=[TILE, TILE, LEVEL]),
        playableBounds=dict(min=[ORIGIN[0] - 200, -100, ORIGIN[1] - 200], max=[ORIGIN[0] + 12 * TILE + 200, 1000, ORIGIN[1] + 10 * TILE + 200]),
        meshes=meshes, objects=objects, buildings=buildings, materials={'9': dict(name='Decals.Materials.OilStain')},
        tactical=dict(floorTiles=floor_tiles),
        lights=[dict(actor=P + 'PointLight_1', actorClass='PointLight', kind='point', role=None, location=at(3, 2, 200), layer='base',
                     color=[255, 200, 150], brightness=2, radius=512),
                dict(actor=P + 'DominantDirectionalLight_0', actorClass='DominantDirectionalLight', kind='directional', role='dominant',
                     location=[0, 0, 2000], layer='base')],
        effects=[dict(actor=P + 'Emitter_1', actorClass='Emitter', template='FX_Fire.Particles.P_FireSmall', location=at(4, 3), layer='base')],
        sounds=[dict(actor=P + 'AmbientSoundSimple_1', actorClass='AmbientSoundSimple', cue=dict(path='SoundAmb.CampFireCue', private=False),
                     location=at(4, 3, 20), layer='base')],
        decals=[dict(actor=P + 'DecalActor_1', actorClass='DecalActor', material=9, location=at(9, 7), layer='base')],
        landings=[dict(prefab='Landing', actors=[dict(role='soldier1', path=P + 'XComSpawnPoint_1', location=at(10, 8, 48)),
                                                 dict(role='soldier2', path=P + 'XComSpawnPoint_2', location=at(11, 8, 48))])],
        spawns=[dict(kind='pod', actor=P + 'XComAlienPod_1', location=at(9, 1, 64)),
                dict(kind='point', actor=P + 'XComSpawnPoint_7', location=at(10, 1, 64)),
                dict(kind='noSpawn', actor=P + 'XComNoSpawnVolume_1', box=box(at(0, 8)[:2] + [z], at(1, 9)[:2] + [z + 128]))],
        triggerCounts=dict(Trigger=2), backgroundSound=dict(cue='SoundAmb.StudyAmbienceCue'),
        streams={'URB_Study_LWR_Patch': dict(kind='lwr', objects=[dict(actor='a'), dict(actor='b')])})


def write_scene(cache, data=None, version=EXPORTER):
    """The export written into a cache as the exporter publishes it: <cache>/<map>/<digest>-v<version>-map/scene.json."""
    data = data or study_scene()
    folder = Path(cache) / data['name'] / ('%s-v%d-map' % (data['source']['sha256'][:16], version))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'scene.json'
    path.write_text(json.dumps(dict(data, exporterVersion=version)), encoding='utf-8', newline='\n')
    return path


def cleared_project(ws, key='study', name='Study Yard', **more):
    """A cleared project of the map saved in the workspace's own store, with its map folder as `mapmaker new` leaves
    it (map.json naming it). Gives the saved document."""
    project_id = str(uuid.uuid4())
    d = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
             source=dict(map=MAP, sha256=SHA, exporterVersion=EXPORTER), overrides=[], added=[], groups=[],
             cleared=dict(pieces=dict(keepOutside=True), lights=dict(keepOutside=True), effects=dict(keepOutside=True),
                          triggers=dict(keepOutside=True)),
             landingZones=[], output=dict(shipAs='Study_Yard', patch='Study_Yard_patch'),
             view=dict(camera=[0, 3000, 0], target=[0, 0, 0]), nextSerial=0)
    d.update(more)
    store = projects.ProjectStore(ws.projects)
    store.save(project_id, d, 0)
    saved = store.load(project_id)
    folder = map_runs.MapFolder(ws, key)
    map_runs.write_json(folder.base_file, saved)
    folder.write_record(id=project_id, name=name, map=MAP, sha256=SHA, output=d['output'])
    return saved


def deleted(actor):
    """A project's override taking a piece of the map out."""
    return dict(target=dict(package=MAP, level='base', actor=P + actor), deleted=True)


def run_main(*argv):
    """mapmaker.main with --json: (exit code, the answer, what went to the error stream)."""
    import mapmaker
    out, err, real = io.StringIO(), io.StringIO(), (sys.stdout, sys.stderr)
    sys.stdout, sys.stderr = out, err
    try:
        code = mapmaker.main([str(a) for a in argv] + ['--json'])
    finally:
        sys.stdout, sys.stderr = real
    return code, json.loads(out.getvalue()), err.getvalue()


def library_index():
    """A piece library's index with two entries holding 'crate' (one placed in two maps) and one fire effect."""
    donors = [dict(package=MAP, sha256=SHA, role='map'), dict(package='URB_Other', sha256='0' * 64, role='map')]
    entry = dict(family='plain', kind='Destructible', actorClass='XComDestructibleActor', size=[80, 80, 80], placeable=True, reason=None)
    return dict(version=1, donors=donors, entries=[
        dict(entry, key='crate', name='WoodenCrateA', mesh='WoodenCrateA', source=dict(kind='map', package=MAP, level='base', actor='XComDestructibleActor_10'),
             placed={'count': 9, 'maps': 2, 'in': [0, 1]}),
        dict(entry, key='crate-big', name='WoodenCrateBig', mesh='WoodenCrateBig', source=dict(kind='map', package='URB_Other', level='base', actor='X_1'),
             placed={'count': 2, 'maps': 1, 'in': [1]}),
        dict(entry, key='fire', name='P_FireSmall', mesh=None, kind='Effect', actorClass='Emitter', system='FX_Fire.Particles.P_FireSmall',
             source=dict(kind='map', package=MAP, level='base', actor='Emitter_1'), placed={'count': 1, 'maps': 1, 'in': [0]})])


# ---- a stand-in page for the pictures ------------------------------------------------------------------------------

def png_bytes(size=(64, 40), colour=(40, 60, 80), varied=True):
    """A small PNG: a plain colour, or with a bright square in it."""
    from PIL import Image
    im = Image.new('RGB', size, colour)
    if varied:
        for x in range(size[0] // 4, size[0] // 2):
            for y in range(size[1] // 4, size[1] // 2):
                im.putpixel((x, y), (250, 240, 200))
    out = io.BytesIO()
    im.save(out, format='PNG')
    return out.getvalue()


class FakePlaywright:
    """The Playwright page under a FakePage: a screenshot writes a small picture."""

    def __init__(self, picture):
        self.picture, self.shots, self.went = picture, [], []

    def goto(self, url):
        self.went.append(url)

    def wait_for_function(self, script, timeout=None):
        return True

    def screenshot(self, path, clip=None):
        self.shots.append(dict(path=path, clip=clip))
        Path(path).write_bytes(self.picture)


class FakePage:
    """A page_runner.PageSession stand-in for the pictures: `run` answers each step by what its script asks (the
    view's set-up, the look, the wait for a frame, the view's picture, the projection of points), noting each."""

    def __init__(self, game_look=True, floors=('1', '2'), picture=None, plain_picture=False, buildings=()):
        self.game_look, self.floor_values, self.buildings = game_look, list(floors), [copy.deepcopy(b) for b in buildings]
        self.ran, self.look_asked, self.opened = [], [], []
        self.picture = picture or png_bytes(varied=not plain_picture)
        self.page = FakePlaywright(self.picture)
        self.floor = 'all'

    def open(self, map_id, project=None, prefab=None, mission=None, timeout=None):
        self.opened.append(dict(map=map_id, project=project, prefab=prefab))
        return 10

    def settle(self):
        return 10

    def run(self, body, arg=None):
        self.ran.append((body, copy.deepcopy(arg)))
        if 'const [floor, scenery, markers, effects, lights] = arg;' in body:
            self.floor = arg[0] if arg[0] == 'all' or arg[0] in self.floor_values else 'all'
            return dict(floor=self.floor, scenery=arg[1], canvas=dict(x=0, y=0, width=1600, height=1000))
        if 'buildingsNow' in body:
            return copy.deepcopy(self.buildings)
        if 'builderRecords' in body:
            return dict(bounds=[0, 0, 0, 192, 288, 256], tiles=[2, 3], pieces=4)
        if 'viewer.spawns()' in body:
            return [dict(kind='pod', at=at(9, 1, 64), box=None)]
        if 'viewer.groundAt' in body:
            return 0.0
        if "area.checked = m !== 'map-no-area'" in body:
            self.look_asked.append(arg)
            self.look = 'game' if arg != 'neutral' and self.game_look else 'neutral'
            return None
        if "getElementById('lighting')" in body:
            return getattr(self, 'look', 'neutral')
        if 'requestAnimationFrame' in body:
            return dict(calls=12, triangles=3400, pixelRatio=1)
        if 'grabView' in body:
            return 'data:image/png;base64,' + base64.b64encode(self.picture).decode()
        if '.project(viewer.camera)' in body:
            return [[100 + k, 200 + k] for k, _ in enumerate(arg[0])]
        if "#floor button" in body:
            return list(self.floor_values)
        if 'const [p] = arg;' in body:          # (a piece round an eye: none)
            return dict(top=None, names=[])
        return None


class FakeSession:
    """page_runner.PageSession as the commands use it, giving a FakePage: `sessions` counts the browsers opened."""

    def __init__(self, page):
        self.page, self.sessions = page, 0

    def __call__(self, client, width=1600, height=1000):
        self.sessions += 1
        self.page.client = client
        return self

    def __enter__(self):
        return self.page

    def __exit__(self, *exc):
        return False


def serve_projects(editor, ws):
    """The project listing of the workspace's own store (map_runs.saved_file reads the file it names)."""
    store = projects.ProjectStore(ws.projects)
    editor.routes[('GET', '/projects.json')] = lambda body: dict(folder=str(ws.projects), projects=store.list())
