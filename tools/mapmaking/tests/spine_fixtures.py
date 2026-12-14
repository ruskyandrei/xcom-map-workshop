"""What the tests of the generator spine share (game_scene, piece_sources, map_doc, map_generator, map_runs,
page_steps): a made-up map export written into a workspace's cache, a stand-in piece library (its index, its pieces'
records and the boxes the editor's measure gives them), a minimal project saved in the workspace's own store, a
made-up built package, and the routes those modules ask of a stand-in editor (mapmaking_fixtures.FakeEditor). No game
install is read. Each test file imports this, never another test file."""
import contextlib
import copy
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import sys
import uuid
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import mapmaking_fixtures as fx     # (puts tools/ and the folders the modules use on the path)
from editor_client import EditorClient
import installs
import map_runs
import projects
import workspace_server

MAP, OTHER = 'URB_Spine', 'URB_Other'
SHA = hashlib.sha256(b'URB_Spine').hexdigest()
OTHER_SHA = hashlib.sha256(b'URB_Other').hexdigest()
EXPORTER = 40                       # an exporter version the Build takes (compiler.EXPORT_MINIMUM or newer)
ORIGIN = [-1104.0, 2352.0, -32.0]   # tile (0, 0)'s low corner: not the world's origin
DIMENSIONS = [24, 30, 4]
P = 'TheWorld.PersistentLevel.'
VARIANT = 'Spine_Yard'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---- a map's export ------------------------------------------------------------------------------------------------

def placed(actor, mesh, cls, location, yaw=0, scale=(1, 1, 1), **more):
    """One placed object of an export, as scene.json lists it."""
    o = dict(actor=P + actor, component=P + actor + '.StaticMeshComponent_0', actorClass=cls, mesh=mesh, location=list(location),
             rotation=[0, yaw, 0], scale=list(scale), hidden=False, sceneryRole='interior', prefab=None, partner=None)
    o.update(more)
    return o


def scene_data(name=MAP, sha=SHA, origin=ORIGIN, dimensions=DIMENSIONS):
    """A small export: crates of one mesh in two classes (one scaled, two in the backdrop), a rail turned a quarter and
    stretched, a hidden crate, a piece whose mesh has no bounds, and three buildings (one with no floor boxes, one a
    UFO)."""
    z = origin[2]
    meshes = {
        '10': dict(name='Crates.Meshes.CrateA', bounds=[0, 0, 40, 40, 30, 40, 60]),         # 80 by 60 by 80, its pivot low in the middle
        '11': dict(name='Rails.Meshes.RailLong', bounds=[100, 0, 5, 100, 10, 5, 101]),     # 200 by 20 by 10, its pivot at one end
        '12': dict(name='Props.Meshes.NoBounds'),
    }
    objects = [
        placed('XComDestructibleActor_1', '10', 'XComDestructibleActor', (100, 2600, z), scale=(2, 2, 2)),
        placed('XComLevelActor_2', '10', 'XComLevelActor', (300, 2600, z)),
        placed('XComDestructibleActor_3', '10', 'XComDestructibleActor', (500, 2600, z)),
        placed('XComLevelActor_4', '10', 'XComLevelActor', (-5000, 2600, z), sceneryRole='backdrop'),
        placed('XComLevelActor_5', '10', 'XComLevelActor', (-5200, 2600, z), sceneryRole='backdrop'),
        placed('XComLevelActor_9', '11', 'XComLevelActor', (-600, 3000, z), yaw=16384, scale=(1, 2, 1)),
        placed('XComLevelActor_50', '10', 'XComLevelActor', (700, 2600, z), hidden=True),
        placed('XComLevelActor_60', '12', 'XComLevelActor', (900, 2600, z)),
    ]

    def box(lo, hi):
        return dict(min=list(lo), max=list(hi))
    buildings = [
        dict(actor='XComBuildingVolume_3', name=P + 'XComBuildingVolume_3', isUfo=False,
             floors=[dict(bottom=z, boxes=[box((250, 2550, z), (550, 2650, z + 192))]),
                     dict(bottom=z + 192, boxes=[box((250, 2550, z + 192), (550, 2650, z + 384))])]),
        dict(actor='XComBuildingVolume_0', name=P + 'XComBuildingVolume_0', isUfo=False, floors=[]),
        dict(actor='XComBuildingVolume_7', name=P + 'XComBuildingVolume_7', isUfo=True,
             floors=[dict(bottom=z, boxes=[box((-1000, 4000, z), (-800, 4200, z + 192)), box((-800, 4000, z), (-600, 4100, z + 192))])]),
    ]
    return dict(schemaVersion=1, exporterVersion=EXPORTER, name=name, scope='map',
                source=dict(file='<game>/%s.upk' % name, sha256=sha),
                tileGrid=dict(origin=list(origin), dimensions=list(dimensions), size=[96, 96, 64]),
                meshes=meshes, objects=objects, buildings=buildings)


def write_scene(cache, data=None, version=EXPORTER):
    """The export written into a cache as the exporter publishes it: <cache>/<map>/<digest>-v<version>-map/scene.json."""
    data = data or scene_data()
    folder = Path(cache) / data['name'] / ('%s-v%d-map' % (data['source']['sha256'][:16], version))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'scene.json'
    path.write_text(json.dumps(dict(data, exporterVersion=version)), encoding='utf-8', newline='\n')
    return path


# ---- the piece library ---------------------------------------------------------------------------------------------

def entry(key, name, package, actor, count, maps=1, placeable=True, mesh=None, kind='Destructible', **more):
    """One entry of the library's index, as library.py writes it."""
    e = dict(key=key, name=name, family='plain', kind=kind, actorClass='XComDestructibleActor', mesh=mesh, size=[80, 60, 80],
             source=dict(kind='map', package=package, level='base', actor=actor), placeable=placeable,
             reason=None if placeable else 'a piece the editor holds back', placed=dict(count=count, maps=maps, **{'in': [package]}))
    e.update(more)
    return e


def part(actor, location, yaw=0, cls='XComDestructibleActor', prefab=None, partner=None):
    """One object of a piece's record (GET /library/piece.json)."""
    return dict(actor=P + actor, component=P + actor + '.StaticMeshComponent_0', actorClass=cls, location=list(location),
                rotation=[0, yaw, 0], scale=[1, 1, 1], prefab=prefab, partner=partner and P + partner)


class Library:
    """A stand-in for the editor's library of the game's pieces: its index (entries and donors), each piece's record
    by (map, actor) and the box about its pivot the editor's prefab measure gives each source actor. A test changes
    them to make a donor change, a piece go missing or a measure fail."""

    def __init__(self):
        self.donors = {MAP: SHA, OTHER: OTHER_SHA}
        self.entries = [
            entry('crate-spine', 'CrateA', MAP, 'XComDestructibleActor_3', 5, 2, mesh='CrateA'),
            entry('crate-other', 'CrateA', OTHER, 'XComLevelActor_7', 9, 1, mesh='CrateA'),
            entry('crate-held', 'CrateA', OTHER, 'XComLevelActor_8', 40, 3, placeable=False, mesh='CrateA'),
            entry('crate-big', 'CrateBig', MAP, 'XComLevelActor_2', 3, mesh='CrateA'),
            entry('sedan', 'SedanA', MAP, 'XComDestructibleActor_20', 4, mesh='SedanBody', kind='Car', family='car',
                  assembly=dict(members=3)),
            entry('fire', 'FireSmall', MAP, 'Emitter_1', 2, mesh=None, system='FX.Fire.FireSmall', kind='Effect'),
            entry('rail', 'RailLong', MAP, 'XComLevelActor_9', 6, mesh='RailLong', kind='Scenery'),
        ]
        z = ORIGIN[2]
        self.records = {
            (MAP, 'XComDestructibleActor_3'): [part('XComDestructibleActor_3', (500, 2600, z))],
            (MAP, 'XComDestructibleActor_1'): [part('XComDestructibleActor_1', (100, 2600, z))],
            (MAP, 'XComLevelActor_2'): [part('XComLevelActor_2', (300, 2600, z), cls='XComLevelActor')],
            (OTHER, 'XComLevelActor_7'): [part('XComLevelActor_7', (10, 20, 0), yaw=8192, cls='XComLevelActor')],
            (MAP, 'XComLevelActor_9'): [part('XComLevelActor_9', (-600, 3000, z), yaw=16384, cls='XComLevelActor')],
            # a car: its body (the pivot), a door turned an eighth more, and its glass, which the body names as partner
            (MAP, 'XComDestructibleActor_20'): [
                part('XComDestructibleActor_20', (1000, 3000, z), yaw=16384, prefab='PrefabInstance_4', partner='XComFracLevelActor_22'),
                part('XComDestructibleActor_21', (1000, 3060, z + 10), yaw=16384 + 8192, prefab='PrefabInstance_4'),
                part('XComFracLevelActor_22', (1000, 3000, z + 40), yaw=16384, cls='XComFracLevelActor', prefab='PrefabInstance_4')],
            (MAP, 'XComLevelActor_31'): [part('XComLevelActor_31', (0, 0, z), cls='XComLevelActor')],
            (MAP, 'XComLevelActor_32'): [part('XComLevelActor_32', (0, 0, z), cls='XComLevelActor')],
            (MAP, 'XComLevelActor_33'): [part('XComLevelActor_33', (0, 0, z), cls='XComLevelActor')],
        }
        self.boxes = {'XComDestructibleActor_3': [-40, 40, -30, 30, 0, 80], 'XComDestructibleActor_1': [-40, 40, -30, 30, 0, 80],
                      'XComLevelActor_2': [-40, 40, -30, 30, 0, 80], 'XComLevelActor_7': [-10, 70, -30, 50, 5, 85],
                      'XComLevelActor_9': [0, 200, -10, 10, 0, 10], 'XComDestructibleActor_20': [-100, 100, -50, 50, 0, 120],
                      'XComDestructibleActor_21': [0, 40, -5, 5, 0, 90], 'XComFracLevelActor_22': [-60, 60, -45, 45, 0, 40],
                      'XComLevelActor_31': [0, 256, -8, 8, 0, 256], 'XComLevelActor_32': [0, 96, 0, 96, -2, 2],
                      'XComLevelActor_33': [0, 96, 0, 96, -5, 3]}
        self.looks = {'walls': [dict(name='Warehouse Brick', setting='Industrial', mesh='BrickWall256', map=MAP, actor='XComLevelActor_31',
                                     facts=dict(material='Bricks.Warehouse', size=dict(length=256, height=256, thickness=16))),
                                dict(name='Warehouse Brick Dark', setting='Industrial', mesh='BrickWall256B', map=MAP, actor='XComLevelActor_31'),
                                dict(name='Office Plaster', setting='Office', mesh='PlasterWall', map=MAP, actor='XComLevelActor_31'),
                                dict(name='Office Plaster Cracked', setting='Office', mesh='PlasterWallB', map=MAP, actor='XComLevelActor_31')],
                      'slabs': [dict(name='Concrete Floor', setting='Industrial', mesh='ConcreteSlab', map=MAP, actor='XComLevelActor_32')],
                      'ground': [dict(name='Dirt Ground', setting='Farm', mesh='DirtPatch', map=MAP, actor='XComLevelActor_33',
                                      facts=dict(material='Ground.Dirt'))]}
        self.unknown = set()        # source actors (short names) the measure can't read
        self.status = dict(ready=True, stale=None, scan=dict(state='idle'), summary=dict(entries=len(self.entries), donors=2))
        self.measured = []          # the documents POST /prefabs/size was sent

    def index(self):
        return dict(version=1, entries=copy.deepcopy(self.entries),
                    donors=[dict(package=p, sha256=s, role='map') for p, s in sorted(self.donors.items())])

    def record(self, package, actor):
        key = next((k for k in self.records if k[0].lower() == package.lower() and k[1] == actor), None)
        if key is None:
            return None
        return dict(version=1, key=None, source=dict(kind='map', package=key[0], level='base', actor=actor, sha256=self.donors[key[0]]),
                    objects=copy.deepcopy(self.records[key]))

    def size(self, document):
        """What POST /prefabs/size answers for a prefab: the bounds of its pieces' boxes (at their places; a turn is
        not applied, enough for a copy measured unturned), or the pieces it can't read."""
        self.measured.append(copy.deepcopy(document))
        unknown, bounds = [], None
        for piece in document['pieces']:
            actor = piece['from']['actor'].split('.')[-1]
            if actor in self.unknown or actor not in self.boxes:
                unknown.append(piece['actor'])
                continue
            b, (x, y, z) = self.boxes[actor], piece['location']
            box = [x + b[0], y + b[2], z + b[4], x + b[1], y + b[3], z + b[5]]
            bounds = box if bounds is None else [min(bounds[k], box[k]) if k < 3 else max(bounds[k], box[k]) for k in range(6)]
        bounds = bounds or [0, 0, 0, 0, 0, 0]
        tiles = [max(1, math.ceil((bounds[3 + k] - bounds[k]) / 96)) for k in range(2)]
        return dict(bounds=bounds, tiles=tiles, unknown=unknown, errors=[], warnings=[], supported=True, verified=not unknown)


def source(library, name, keys, kind='piece', box=None, **more):
    """A source as piece_sources keeps one resolved, made from the stand-in library's records and boxes without a
    server: the first key's whole record (an assembly keeps its parts), or one object of each key for a set."""
    import piece_sources
    if len(keys) == 1:
        parts = [piece_sources.part_of(o, keys[0][0]) for o in library.records[keys[0]]]
    else:
        parts = [piece_sources.part_of(library.records[k][0], k[0]) for k in keys]
    box = list(box or library.boxes[keys[0][1]])
    return dict(name=name, kind=kind, parts=parts, packages={k[0]: library.donors[k[0]] for k in keys}, tool=piece_sources.VERSION,
                box=box, size=[box[1] - box[0], box[3] - box[2], box[5] - box[4]], **more)


def kept_sources(library=None):
    """A piece_sources.Sources with no file and no server, holding resolved sources: CrateA (one part, its box off its
    pivot), SedanA (a car of three parts), set:Pair (two placings kept together) and a look of each kind."""
    import piece_sources
    library = library or Library()
    sources = piece_sources.Sources(None)
    crate = source(library, 'CrateA', [(OTHER, 'XComLevelActor_7')])
    sedan = source(library, 'SedanA', [(MAP, 'XComDestructibleActor_20')], box=[-100, 100, -50, 50, 0, 120])
    pair = source(library, 'set:Pair', [(MAP, 'XComLevelActor_2'), (MAP, 'XComDestructibleActor_3')], kind='set', box=[-40, 240, -30, 30, 0, 80])
    looks = {}
    for of, look, key, mesh, material in (('wall', 'Warehouse Brick', 'XComLevelActor_31', 'BrickWall256', 'Bricks.Warehouse'),
                                          ('slab', 'Concrete Floor', 'XComLevelActor_32', 'ConcreteSlab', None),
                                          ('ground', 'Dirt Ground', 'XComLevelActor_33', 'DirtPatch', 'Ground.Dirt')):
        donor = source(library, '%s:%s' % (MAP, key), [(MAP, key)])
        looks[donor['name']] = donor
        looks['look:%s:%s' % (of, look)] = dict(donor, name='look:%s:%s' % (of, look), kind='look', of=of, look=look, donor=donor['name'],
                                                 mesh=mesh, material=material)
    sources.kept['sources'].update({'CrateA': crate, 'SedanA': sedan, 'set:Pair': pair, **looks})
    return sources


def query(editor):
    """The query of the request a route is answering (FakeEditor gives a route the body alone)."""
    return {k: v[0] for k, v in parse_qs(urlsplit(editor.calls[-1][1]).query).items()}


def serve_library(editor, library):
    """The library's routes: its state and index, a scan, a piece's record, the prefab measure and the looks."""
    def piece(body):
        asked = query(editor)
        record = library.record(asked.get('package', ''), asked.get('actor', ''))
        return record if record is not None else (404, dict(error='The map %s has no piece %s.' % (asked.get('package'), asked.get('actor')),
                                                             code='piece-missing'))
    editor.routes.update({
        ('GET', '/library.json'): lambda body: dict(status=copy.deepcopy(library.status),
                                                    index=library.index() if library.status.get('ready') else None),
        ('GET', '/library/piece.json'): piece,
        ('POST', '/prefabs/size'): lambda body: library.size(body['document']),
    })
    for kind, looks in library.looks.items():
        editor.routes[('GET', '/looks/%s.json' % kind)] = lambda body, kind=kind: dict(looks=copy.deepcopy(library.looks[kind]))


def scripted(answers):
    """A route that gives each answer in turn and keeps giving the last one."""
    answers = list(answers)

    def route(body):
        out = answers.pop(0) if len(answers) > 1 else answers[0]
        return out(body) if callable(out) else copy.deepcopy(out)
    return route


# ---- a project, saved in the workspace's own store -----------------------------------------------------------------

def project_document(project_id, name='Spine Yard', **more):
    """A minimal project as the editor saves one (projects.validate takes it): a cleared map with nothing added."""
    d = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
             source=dict(map=MAP, sha256=SHA, exporterVersion=EXPORTER), overrides=[], added=[], groups=[],
             cleared=dict(pieces={}, lights={}, effects={}, triggers={}), landingZones=[],
             output=dict(shipAs=VARIANT, patch=VARIANT + '_patch'), view=dict(camera=[0, 3000, 0], target=[0, 0, 0]), nextSerial=0)
    d.update(more)
    return d


class Projects:
    """The project routes over the editor's own store (projects.ProjectStore) in the workspace's projects folder: the
    listing, a project read and a project saved with its expected revision (409 on another; the store's own checks
    refuse a document of the wrong shape)."""

    def __init__(self, editor, root):
        self.editor, self.store = editor, projects.ProjectStore(root)
        self.puts = []
        editor.routes[('GET', '/projects.json')] = lambda body: dict(folder=str(root), projects=self.store.list())

    def _answer(self, act):
        try:
            return act()
        except projects.ProjectError as error:
            return error.status, dict(error=error.message, **error.extra)

    def serve(self, project_id):
        path = '/projects/%s/project.json' % project_id

        def put(body):
            self.puts.append(body)
            return self._answer(lambda: self.store.save(project_id, body['document'], body['expectedRevision']))
        self.editor.routes[('GET', path)] = lambda body: self._answer(lambda: self.store.load(project_id))
        self.editor.routes[('PUT', path)] = put

    def add(self, document):
        self.store.save(document['id'], document, 0)
        self.serve(document['id'])
        return self.store.load(document['id'])


def make_map(ws, key='yard', name='Spine Yard', store=None, scene=None, **more):
    """A map folder as `mapmaker new` leaves it: the base map's export in the cache, the cleared project saved (in
    `store`, a Projects, when given; else as the base alone), maps/<key>/base.json and map.json. Gives (folder, base)."""
    write_scene(ws.cache, scene)
    document = project_document(str(uuid.uuid4()), name, **more)
    if store is not None:
        base = store.add(document)
    else:
        base = dict(document, revision=1, savedAt='2026-12-14T10:00:00Z', created='2026-12-14T10:00:00Z')
    folder = map_runs.MapFolder(ws, key)
    map_runs.write_json(folder.base_file, base)
    folder.write_record(id=base['id'], name=name, map=MAP, sha256=SHA, output=base['output'])
    return folder, base


# ---- a built package -----------------------------------------------------------------------------------------------

def write_package(builds, project_id, revision, attempt, quick=True, variant=VARIANT, data=None, project_sha=None, picture=None,
                  edit=None):
    """A variant package as a Build leaves it in the builds folder (installs.read_package takes it): the map's file in
    CookedPCConsole and a manifest naming its SHA-256, the attempt, the project's revision, the SHA-256 of the project
    file's bytes the build captured (`project_sha`), the base map and its digest, the map picture's SHA-256 when the
    project names one, and whether it is quick. `edit(manifest)` changes the manifest before it is written."""
    folder = Path(builds) / variant
    cooked = folder / 'CookedPCConsole'
    cooked.mkdir(parents=True, exist_ok=True)
    for old in cooked.glob('*'):
        old.unlink()
    blob = data if data is not None else ('a %s build of revision %s, attempt %s' % ('quick' if quick else 'full', revision, attempt)).encode()
    (cooked / (variant + '.upk')).write_bytes(blob)
    manifest = dict(schema=installs.PACKAGE_SCHEMA, schemaVersion=1, buildId='%s-%s' % (variant, attempt[:8]), quick=quick, attempt=attempt,
                    project=dict(id=project_id, revision=revision, sha256=project_sha), source=dict(map=MAP, sha256=SHA), variant=variant,
                    files={'CookedPCConsole/%s.upk' % variant: sha256(blob)}, leftOut=[])
    if picture:
        manifest['picture'] = dict(sha256=picture, format='DXT1')
    if edit is not None:
        edit(manifest)
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8', newline='\n')
    return folder, manifest


def built_attempt(run, builds, attempt='att-1', quick=True):
    """The build attempt `run` (map_runs.attempt_run) recorded as built of a package written for its snapshot, as
    build_saved records one it proved: the package names the snapshot's project, revision, bytes, base map and
    variant. Gives (the package's folder, its manifest)."""
    data = run.saved_bytes()
    document = json.loads(data)
    source, variant = document.get('source') or {}, document['output']['shipAs']
    write_package(builds, document['id'], document.get('revision'), attempt, quick=quick, variant=variant, project_sha=sha256(data),
                  edit=lambda m: m['source'].update(map=source.get('map'), sha256=source.get('sha256')))
    manifest, files, folder = map_runs.read_package(builds, variant)
    expected = map_runs.expected_identity(data, attempt, quick, manifest['buildId'])
    run.record['build'] = dict(run.record.get('build') or {}, state='built', **map_runs.build_record(manifest, files, folder, expected['sha256'], expected))
    run.save()
    return folder, manifest


# ---- the client, the session and the command ------------------------------------------------------------------------

def quick_waits(client, step=1):
    """The client's waits made instant: no sleep between polls, and a clock that moves `step` seconds a poll, so a wait
    that never ends gives up after `timeout / step` polls."""
    real, clock = client.follow, itertools.count(0, step)

    def follow(path, done, timeout, every=1.0, progress=None, **unused):
        return real(path, done, timeout, every=every, progress=progress, clock=lambda: next(clock), sleep=lambda s: None)
    client.follow = follow
    return client


class Stand:
    """A stand-in editor for a test: the FakeEditor, a client of it with instant waits, and, when given a workspace,
    its project routes over the workspace's projects folder (`projects`). `serving()` makes every command's
    workspace_server.session answer with this client."""

    def __init__(self, test, ws=None, library=None):
        self.editor = fx.FakeEditor()
        test.addCleanup(self.editor.close)
        self.client = quick_waits(EditorClient(self.editor.url, timeout=20))
        self.projects = Projects(self.editor, ws.projects) if ws is not None else None
        self.library = library
        if library is not None:
            serve_library(self.editor, library)

    def asked(self, method=None, path=None):
        """The requests made, [(method, path with its query, body)], of a method and a path's start."""
        return [c for c in self.editor.calls if (method is None or c[0] == method) and (path is None or c[1].startswith(path))]

    @contextlib.contextmanager
    def serving(self):
        client = self.client

        @contextlib.contextmanager
        def session(ws, timeout=60):
            yield client
        with mock.patch.object(workspace_server, 'session', session):
            yield client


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


class FakePage:
    """A page_runner.PageSession stand-in for the page steps: `open` notes what was opened, `run` gives the scripted
    answers in turn (a function of the step's argument, or a value)."""

    def __init__(self, client, answers):
        self.client, self.answers = client, list(answers)
        self.opened, self.ran = [], []

    def open(self, map_id, project=None, prefab=None, mission=None, timeout=None):
        self.opened.append(dict(map=map_id, project=project, prefab=prefab))
        return 0

    def run(self, body, arg=None):
        self.ran.append((body, copy.deepcopy(arg)))
        answer = self.answers.pop(0)
        return answer(arg) if callable(answer) else copy.deepcopy(answer)
