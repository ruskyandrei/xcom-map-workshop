"""What the tests of prefab_doc, prefab_commands and map_settings share: a made-up map export in a workspace's cache, a
project and the prefab library kept in the workspace's own stores by the editor's own store classes (so a save is
checked as the server checks it), a stand-in editor serving them with the prefab tests' routes, a client that loses
answers, a page that pastes as the editor's does, a page whose time bar and dial behave as the editor's, and resolved
sources. No game install is read. Each test file imports this, never another test file."""
import contextlib
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path
import uuid
from unittest import mock

import mapmaking_fixtures as fx     # (puts tools/ and the folders the modules use on the path)
from editor_client import EditorClient, EditorError
import installs
import map_runs
import page_steps
import prefabs
import projects
import workspace_server

MAP = 'URB_Plaza'
SHA = hashlib.sha256(b'URB_Plaza').hexdigest()
DONOR = 'URB_Depot'
DONOR_SHA = hashlib.sha256(b'URB_Depot').hexdigest()
EXPORTER = 59
ORIGIN = [-2016.0, -1440.0, -8.0]       # tile (0, 0)'s low corner: not the world's origin
DIMENSIONS = [40, 30, 6]
P = 'TheWorld.PersistentLevel.'
OWN_SOUND = 'SoundPlaza.PlazaAmbienceCue'
STAGE_SHIFT = [384.0, -576.0, 0.0]      # where the made-up test stage puts a prefab's origin


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---- a map's export --------------------------------------------------------------------------------------------------

def scene_data(sound=True, exporter=EXPORTER):
    """A small export with what the settings read: its tile grid, its dominant light, its fog and colour, its background
    sound (or none), its missions and landings."""
    data = dict(schemaVersion=1, exporterVersion=exporter, name=MAP, scope='map', source=dict(file='<game>/%s.upk' % MAP, sha256=SHA),
                tileGrid=dict(origin=list(ORIGIN), dimensions=list(DIMENSIONS), size=[96, 96, 64]), meshes={}, objects=[], buildings=[],
                lights=[dict(actor=P + 'DominantDirectionalLight_0', kind='directional', role='dominant', rotation=[-2882, -55770, 0],
                             color=[1.0, 0.5, 0.2, 1.0], brightness=1.5)],
                atmosphere=dict(world=dict(fog=dict(LightInscatteringColor=[0.3, 0.26, 0.31, 1.0], OppositeLightColor=[0.2, 0.2, 0.3, 1.0],
                                                    FogDensity=0.01),
                                           postProcess=dict(Scene_Colorize=[1.2, 1.0, 1.1], Scene_Shadows=[0.0, 0.0, 0.0]))),
                missions=[dict(type='Abduction', label='Abduction'), dict(type='TerrorSite', label='Terror')],
                landings=[dict(prefab='PrefabInstance_1'), dict(prefab='PrefabInstance_2')])
    data['backgroundSound'] = dict(cue=OWN_SOUND, volume=None) if sound else None
    return data


def write_scene(cache, data=None):
    """The export written into a cache as the exporter publishes it: <cache>/<map>/<digest>-v<version>-map/scene.json."""
    data = data or scene_data()
    folder = Path(cache) / data['name'] / ('%s-v%d-map' % (data['source']['sha256'][:16], data['exporterVersion']))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'scene.json'
    path.write_text(json.dumps(data), encoding='utf-8', newline='\n')
    return path


def project_document(project_id, name='Prefab Plaza', **more):
    """A minimal project as the editor saves one: a cleared map with one landing zone and nothing added."""
    d = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
             source=dict(map=MAP, sha256=SHA, exporterVersion=EXPORTER), overrides=[], added=[], groups=[], buildings=[],
             cleared=dict(pieces={}, lights={}, effects={}, triggers={}),
             landingZones=[dict(id='start-1', location=[100.0, -900.0, 56.0], direction='east', kind='normal')],
             missions=[dict(record=0)], spawnRules=None, output=dict(shipAs='Prefab_Plaza', patch='Prefab_Plaza_patch'),
             view=dict(camera=[0, 3000, 0], target=[0, 0, 0]), nextSerial=0)
    d.update(more)
    return d


# ---- resolved sources ------------------------------------------------------------------------------------------------

def part(actor, location, yaw=0, package=DONOR, prefab=None, partner=None, cls='XComDestructibleActor', pitch=0, roll=0):
    """One part of a resolved source (piece_sources.part_of's record)."""
    return dict(actor=P + actor, component=P + actor + '.StaticMeshComponent_0', cls=cls, loc=list(location), rot=[pitch, yaw, roll],
                scale=[1, 1, 1], package=package, prefab=prefab, partner=partner and P + partner)


def source(name, parts, box, kind='piece', packages=None, **more):
    import piece_sources
    return dict(name=name, kind=kind, parts=parts, packages=packages or {DONOR: DONOR_SHA}, tool=piece_sources.VERSION, box=list(box),
                size=[box[1] - box[0], box[3] - box[2], box[5] - box[4]], **more)


def kept_sources(client=None):
    """A piece_sources.Sources with no file, holding resolved sources: a crate (its pivot off its box's middle, turned in
    its map), a car of three parts (its body naming its glass), a tilted sign, and a wall, a slab and a ground look."""
    import piece_sources
    sources = piece_sources.Sources(None, client)
    crate = source('CrateA', [part('XComDestructibleActor_7', (1210, -340, 16), yaw=16384)], [-40, 40, -30, 50, 0, 80])
    car = source('SedanA', [part('XComDestructibleActor_20', (1000, 3000, 0), yaw=16384, prefab='PrefabInstance_4', partner='XComFracLevelActor_22'),
                            part('XComDestructibleActor_21', (1000, 3060, 10), yaw=16384 + 8192, prefab='PrefabInstance_4'),
                            part('XComFracLevelActor_22', (1000, 3000, 40), yaw=16384, prefab='PrefabInstance_4', cls='XComFracLevelActor')],
                 [-100, 100, -50, 50, 0, 120])
    sign = source('SignA', [part('XComLevelActor_9', (1300, -300, 120), yaw=8192, pitch=1820, roll=-910, cls='XComLevelActor')],
                  [-10, 10, -60, 60, 0, 90])
    looks = {}
    for of, look, actor, mesh in (('wall', 'Depot Brick', 'XComDecoFracLevelActor_31', 'BrickWall256'),
                                  ('slab', 'Depot Floor', 'XComDecoFracLevelActor_32', 'ConcreteSlab'),
                                  ('ground', 'Depot Dirt', 'XComLevelActor_33', 'DirtPatch')):
        donor = source('%s:%s' % (DONOR, actor), [part(actor, (0, 0, 0), cls='XComLevelActor')], [0, 256, -8, 8, 0, 256])
        looks[donor['name']] = donor
        looks['look:%s:%s' % (of, look)] = dict(donor, name='look:%s:%s' % (of, look), kind='look', of=of, look=look, donor=donor['name'],
                                                 mesh=mesh, material='Ground.Dirt' if of == 'ground' else None)
    sources.kept['sources'].update({'CrateA': crate, 'SedanA': car, 'SignA': sign, **looks})
    return sources


# ---- a stand-in editor -----------------------------------------------------------------------------------------------

def quick_waits(client, step=1):
    """The client's waits made instant: no sleep between polls, and a clock that moves `step` seconds a poll."""
    real, clock = client.follow, itertools.count(0, step)

    def follow(path, done, timeout, every=1.0, progress=None, **unused):
        return real(path, done, timeout, every=every, progress=progress, clock=lambda: next(clock), sleep=lambda s: None)
    client.follow = follow
    return client


class LosingClient(EditorClient):
    """A client whose answer to some requests is lost after the server took them: `lose[(method, path)]` says how many
    times."""

    def __init__(self, base, **more):
        super().__init__(base, **more)
        self.lose = {}

    def request(self, method, path, body=None, raw=None, kind='application/json', timeout=None, query=None):
        answer = super().request(method, path, body, raw, kind, timeout, query)
        if self.lose.get((method, path)):
            self.lose[(method, path)] -= 1
            raise EditorError(0, 'no answer from the editor at %s (the test lost it)' % self.base, None, method, path)
        return answer


def answer_of(act):
    try:
        return act()
    except projects.ProjectError as error:
        return error.status, dict(error=error.message, **error.extra)


class Tests:
    """The editor's prefab tests (prefab_tests.py) as the routes answer them: a test made by a request (the same request
    id and contents give the same test, other contents a 409), a busy server refused (409), a test followed through its
    phases to `end` (ready, with a package in the test's folder, or failed), and the check."""

    def __init__(self, stand, ws):
        self.stand, self.ws = stand, ws
        self.jobs, self.requests = {}, {}
        self.busy = None            # (code, words): the next start is refused so
        self.end = 'ready'          # how the next test ends
        self.polls = 2              # how many reads of a test's status it takes to end
        self.issues = [dict(code='floor-headroom', message='PrefabTest_copy2 has PrefabTest_copy1 less than 150 units over it'),
                       dict(code='off-grid', message='PrefabTest_copy1 is off the grid', actor=P + 'XComDestructibleActor_7_copy1')]
        self.check = dict(ready=True, refused=None, issues=copy.deepcopy(self.issues), leftOut=0, stage=[36, 36])
        stand.editor.routes[('POST', '/prefab-tests')] = self.start
        stand.editor.routes[('POST', '/prefab-tests/check')] = lambda body: copy.deepcopy(self.check)

    def start(self, body):
        snapshot, request = body['snapshot'], body['requestId']
        digest = hashlib.sha256(json.dumps([snapshot, body.get('quick', False)], sort_keys=True).encode()).hexdigest()
        if request in self.requests:
            job = self.jobs[self.requests[request]]
            if job['hash'] != digest:
                return 409, dict(error='That request ID already belongs to different test contents.', code='request-conflict')
            return 202, self.view(job)
        if self.busy:
            return 409, dict(error=self.busy[1], code=self.busy[0])
        test = str(uuid.uuid4())
        job = dict(id=test, hash=digest, snapshot=snapshot, quick=body.get('quick', False), phase='preparing', reads=0, end=self.end,
                   snapshotHash=sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()))
        self.jobs[test] = job
        self.requests[request] = test
        self.stand.editor.routes[('GET', '/prefab-tests/%s.json' % test)] = lambda body, test=test: self.status(test)
        return 202, self.view(job)

    def status(self, test):
        job = self.jobs[test]
        job['reads'] += 1
        if job['phase'] in ('preparing', 'building') and job['reads'] >= self.polls:
            if job['end'] == 'ready':
                self.finish(job)
            else:
                job.update(phase='failed', issues=[dict(code='build-failed', message='The test did not produce a new package.')])
        elif job['phase'] == 'preparing':
            job['phase'] = 'building'
        return self.view(job)

    def finish(self, job):
        """The test's project and its package written where the editor's are: <builds>/.prefab-tests/<short>/."""
        short = job['id'].replace('-', '')[:12]
        folder = self.ws.builds / '.prefab-tests' / short
        variant = 'pt_' + short
        space = uuid.UUID(job['id'])
        added = [dict(id=str(uuid.uuid5(space, 'actor:' + p['actor'])), actor=P + 'PrefabTest_copy%d' % k, location=p['location'])
                 for k, p in enumerate(job['snapshot']['pieces'], 1)]
        map_runs.write_json(folder / 'project.json', dict(id=job['id'], added=added))
        map_runs.write_json(folder / 'compile-report.json', dict(warnings=[]))
        cooked = folder / 'artifacts' / variant / 'CookedPCConsole'
        cooked.mkdir(parents=True, exist_ok=True)
        blob = ('the stage with the prefab, test %s' % job['id']).encode()
        (cooked / (variant + '.upk')).write_bytes(blob)
        build = '%s-20261214-000000-%s' % (variant, short[:8])
        manifest = dict(schema=installs.PACKAGE_SCHEMA, schemaVersion=1, buildId=build, quick=job['quick'], variant=variant,
                        project=dict(id=job['id'], revision=1), prefabTest=dict(id=job['id'], snapshotHash=job['snapshotHash']),
                        source=dict(map='CB2_MP_Blank', sha256=SHA), files={'CookedPCConsole/%s.upk' % variant: sha256(blob)})
        map_runs.write_json(folder / 'artifacts' / variant / 'manifest.json', manifest)
        job.update(phase='ready', buildId=build, variant=variant, issues=copy.deepcopy(self.issues),
                   placement=dict(translation=list(STAGE_SHIFT), grid=[36, 36], tile=[4, 6], bounds=[0, 0, 0, 96, 96, 96]))

    def view(self, job):
        out = {k: copy.deepcopy(v) for k, v in job.items() if k not in ('hash', 'snapshot', 'reads', 'end')}
        out.update(source=dict(id=job['snapshot']['id'], revision=job['snapshot'].get('revision')), label=job['snapshot']['name'],
                   leftOut=0, createdAt='2026-12-14T00:00:00Z')
        return out


class Stand:
    """A stand-in editor for a test over the workspace's own stores: the FakeEditor, a client of it (a LosingClient,
    with instant waits), its project routes over the projects folder (projects.ProjectStore), its prefab routes over the
    prefabs folder (prefabs.PrefabStore, measuring a prefab by `size`), the prefab tests' routes (`tests`) and the
    stage map's export routes. `serving()` makes every command's workspace_server.session answer with this client."""

    def __init__(self, test, ws):
        self.ws = ws
        self.editor = fx.FakeEditor()
        test.addCleanup(self.editor.close)
        self.client = quick_waits(LosingClient(self.editor.url, timeout=20))
        self.projects = projects.ProjectStore(ws.projects)
        self.prefabs = prefabs.PrefabStore(ws.prefabs)
        self.size = None            # what POST /prefabs/size and a prefab's save answer (default: the declared footprint)
        routes = self.editor.routes
        routes[('GET', '/projects.json')] = lambda body: dict(folder=str(ws.projects), projects=self.projects.list())
        routes[('GET', '/prefabs.json')] = lambda body: dict(folder=str(ws.prefabs), prefabs=self.prefabs.list())
        routes[('POST', '/prefabs/size')] = lambda body: self.measure(body['document'])
        routes[('GET', '/maps.json')] = lambda body: dict(maps=[dict(id='CB2_MP_Blank', ready=True)])
        # (the piece library, read: a kept source is current while its donor's hash is the library's)
        routes[('GET', '/library.json')] = lambda body: dict(
            status=dict(ready=True, stale=None, scan=dict(state='idle'), summary=dict(entries=0, donors=1)),
            index=dict(version=1, entries=[], donors=[dict(package=DONOR, sha256=DONOR_SHA, role='map')]))
        self.tests = Tests(self, ws)

    def measure(self, document):
        if self.size is not None: return copy.deepcopy(self.size)
        tiles = document['floor']['tiles']
        return dict(bounds=[0, 0, 0, tiles[0] * 96, tiles[1] * 96, 128], tiles=list(tiles), unknown=[], outside=[], warnings=[],
                    errors=[], supported=True, verified=True)

    def serve_project(self, project_id):
        path = '/projects/%s/project.json' % project_id
        self.editor.routes[('GET', path)] = lambda body: answer_of(lambda: self.projects.load(project_id))
        self.editor.routes[('PUT', path)] = lambda body: answer_of(
            lambda: self.projects.save(project_id, body['document'], body['expectedRevision']))

    def serve_prefab(self, prefab_id):
        path = '/prefabs/%s/prefab.json' % prefab_id

        def put(body):
            def act():
                self.prefabs.validate(body['document'], prefab_id)
                saved = self.prefabs.save(prefab_id, body['document'], body['expectedRevision'])
                return dict(saved, size=self.measure(body['document']), recipes={})
            return answer_of(act)
        self.editor.routes[('GET', path)] = lambda body: answer_of(lambda: self.prefabs.load(prefab_id))
        self.editor.routes[('PUT', path)] = put

    def add_project(self, document):
        self.projects.save(document['id'], document, 0)
        self.serve_project(document['id'])
        return self.projects.load(document['id'])

    def add_prefab(self, document):
        self.prefabs.save(document['id'], document, 0)
        self.serve_prefab(document['id'])
        return self.prefabs.load(document['id'])

    def asked(self, method=None, path=None):
        return [c for c in self.editor.calls if (method is None or c[0] == method) and (path is None or c[1].startswith(path))]

    @contextlib.contextmanager
    def serving(self):
        client = self.client

        @contextlib.contextmanager
        def session(ws, timeout=60):
            yield client
        with mock.patch.object(workspace_server, 'session', session):
            yield client


def make_map(ws, stand, key='plaza', **more):
    """A map folder as `mapmaker new` leaves it: the export in the cache, the cleared project saved, base.json and
    map.json. Gives (folder, the saved project)."""
    write_scene(ws.cache, more.pop('scene', None))
    saved = stand.add_project(project_document(str(uuid.uuid4()), **more))
    folder = map_runs.MapFolder(ws, key)
    map_runs.write_json(folder.base_file, saved)
    folder.write_record(id=saved['id'], name=saved['name'], map=MAP, sha256=SHA, output=saved['output'])
    return folder, saved


def prefab_document(prefab_id=None, name='Loading Dock', pieces=None, buildings=None, groups=None, tiles=(3, 2)):
    """A small prefab as the editor saves one: two crates, a light and a building of one floor."""
    pieces = pieces if pieces is not None else [
        dict(actor=P + 'XComDestructibleActor_7_copy1', **{'from': dict(package=DONOR, level='base', actor=P + 'XComDestructibleActor_7')},
             components=[P + 'XComDestructibleActor_7.StaticMeshComponent_0'], location=[48.0, 48.0, 0.0], rotation=[0, 0, 0],
             prefab=None, partner=None),
        dict(actor=P + 'XComDestructibleActor_7_copy2', **{'from': dict(package=DONOR, level='base', actor=P + 'XComDestructibleActor_7')},
             components=[P + 'XComDestructibleActor_7.StaticMeshComponent_0'], location=[144.0, 48.0, 0.0], rotation=[0, 16384, 0],
             prefab=None, partner=None),
        dict(actor=P + 'PointLight_copy3', template=dict(kind='point', version=1),
             light=dict(color=[255, 200, 150], brightness=1.0, radius=400, falloffExponent=2, enabled=True),
             location=[96.0, 96.0, 200.0], rotation=[0, 0, 0])]
    return dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=prefab_id or str(uuid.uuid4()), name=name,
                floor=dict(tiles=list(tiles)), pieces=pieces,
                buildings=buildings if buildings is not None else [dict(id='dock-building', name='Dock', kind='building',
                                                                         floors=[dict(boxes=[[0, 0, -10, 288, 192, 204]])])],
                groups=groups if groups is not None else [], donors=[dict(package=DONOR, sha256=DONOR_SHA)], mission=None)


# ---- a page ----------------------------------------------------------------------------------------------------------

class PastingPage:
    """A page_runner.PageSession stand-in whose paste is the editor's in what it saves: each prefab piece copied to the
    target (unturned; a turn is the page's to make), named <its source>_copy<n> from the project's counter, its
    buildings anew and one group holding them all marked with the prefab, saved through the projects store. Use as
    `session=` of prefab_commands.paste."""

    def __init__(self, stand, fail=None):
        self.stand, self.fail = stand, fail
        self.client = stand.client
        self.opened = []

    def __call__(self, client):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def open(self, map_id, project=None, prefab=None, mission=None, timeout=None):
        self.opened.append(dict(map=map_id, project=project))
        self.project = project
        return 0

    def run(self, body, arg=None):
        if body.strip().startswith('return viewer.data.tileGrid.origin'):
            return list(ORIGIN)
        if body is not page_steps.PASTE:
            raise AssertionError('a step this page does not know')
        if self.fail:
            return dict(refused=self.fail)
        pastes, base = arg
        doc = self.stand.projects.load(self.project)
        out = []
        for p in pastes:
            prefab = self.stand.prefabs.load(p['prefab'])
            shift = [p['target'][k] - base[k] for k in range(3)]
            actors, members = [], []
            serial = doc.get('nextSerial', 0)
            names = {}
            for piece in prefab['pieces']:
                serial += 1
                base_name = (piece.get('from') or {}).get('actor') or piece['actor'].rsplit('_copy', 1)[0]
                names[piece['actor']] = '%s_copy%d' % (base_name, serial)
            for piece in prefab['pieces']:
                record = dict(copy.deepcopy(piece), id=str(uuid.uuid4()), actor=names[piece['actor']],
                              location=[piece['location'][k] + shift[k] for k in range(3)])
                if record.get('partner'): record['partner'] = names.get(record['partner'])
                record.pop('recipe', None)
                doc['added'].append(record)
                actors.append(record['actor'])
                members.append(dict(added=record['actor']))
            for b in prefab.get('buildings') or []:
                bid = str(uuid.uuid4())
                doc.setdefault('buildings', []).append(dict(id=bid, name=b.get('name'), kind=b.get('kind', 'building'),
                                                            floors=[dict(boxes=[[v + shift[k % 3] for k, v in enumerate(box)] for box in f['boxes']])
                                                                    for f in b['floors']]))
                members.append(dict(building=bid))
            doc['groups'].append(dict(id=str(uuid.uuid4()), locked=True, breakTogether=False,
                                      prefab=dict(id=prefab['id'], name=prefab['name'], revision=prefab['revision']), members=members))
            doc['nextSerial'] = serial
            out.append(dict(prefab=prefab['name'], id=prefab['id'], pasted=len(actors), of=len(prefab['pieces']),
                            buildings=len(prefab.get('buildings') or []), groups=1, actors=actors, offset=[0, 0]))
        body = {k: v for k, v in doc.items() if k not in ('revision', 'savedAt', 'file')}
        saved = self.stand.projects.save(self.project, body, doc['revision'])
        return dict(out=out, revision=saved['revision'])


class BarPage:
    """A page_runner.PageSession stand-in for the Map settings window's Sun, moon and sky section: a time bar and a dial
    that answer the mouse and keys as the editor's (sun_settings.js): the bar's time is the pointer's place across it in
    whole minutes, the arrow keys move it five minutes (an hour with Shift); the dial's heading follows the pointer's
    angle about its middle from where it was pressed. `whole` makes pointer places whole pixels, as a browser without
    fractional coordinates gives them. `run` answers map_settings.SUN_NOW."""

    def __init__(self, width=420.0, whole=True, time=13.0, heading=40.0):
        self.page = self
        self.mouse, self.keyboard = self, self
        self.bar = dict(x=601.3, y=300.0, width=width, height=18.0)
        self.dial = dict(x=1100.0, y=280.0, width=64.0, height=64.0)
        self.viewport_size = dict(width=1600, height=1000)
        self.whole, self.time, self.heading = whole, time, heading
        self.held = self.focus_on = None
        self.presses = []

    # (the Playwright surface map_settings drives)
    def locator(self, selector):
        page = self

        class Located:
            def bounding_box(self):
                return dict(page.bar if selector == '#mapTimeBar' else page.dial)

            def focus(self):
                page.focus_on = selector
        return Located()

    def _at(self, x, y):
        return (math.floor(x), math.floor(y)) if self.whole else (x, y)

    def move(self, x, y, steps=1):
        x, y = self._at(x, y)
        if self.held == 'bar':
            self.time = round(min(1439, max(0, (x - self.bar['x']) / self.bar['width'] * 1440))) / 60
        elif self.held == 'dial':
            self.heading = (self.held_from + self._angle(x, y) - self.held_angle) % 360
        self.pointer = (x, y)

    def down(self):
        x, y = self.pointer
        b, d = self.bar, self.dial
        if b['x'] <= x <= b['x'] + b['width'] and b['y'] <= y <= b['y'] + b['height']:
            self.held = 'bar'
            self.move(x, y)
        elif d['x'] <= x <= d['x'] + d['width'] and d['y'] <= y <= d['y'] + d['height']:
            self.held, self.held_from, self.held_angle = 'dial', self.heading, self._angle(x, y)

    def up(self):
        self.held = None

    def _angle(self, x, y):
        cx, cy = self.dial['x'] + self.dial['width'] / 2, self.dial['y'] + self.dial['height'] / 2
        return (math.degrees(math.atan2(x - cx, -(y - cy))) + 360) % 360

    def press(self, key):
        self.presses.append(key)
        minutes = (60 if key.startswith('Shift+') else 5) * (1 if key.endswith('ArrowRight') else -1)
        self.time = ((round(self.time * 60) + minutes) % 1440) / 60

    def run(self, body, arg=None):
        return dict(time=self.time, heading=self.heading, record=None, words='', light='', hour='', gameTime='auto')
