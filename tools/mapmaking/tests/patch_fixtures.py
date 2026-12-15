"""What the tests of project_patch.py and patch_ops.py share: project and prefab documents the editor's server
takes, a map picture, two real editor servers on a made-up game (a workspace's own and one standing for the user's
editor), the steps an agent and a user take through them (`Steps`), and a loopback proxy in front of a server that
passes requests on, or loses, refuses or drops the ones a rule names, or runs a change just before passing one on. No
game install is read, and nothing talks to the main editor's port."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import uuid

import mapmaking_fixtures as fx      # (puts tools/ and the suite's folders on the path)
from editor_client import EditorClient
import outputnames
import projects
import prefabs
import workspace
import workspace_server

PL = 'TheWorld.PersistentLevel.'
WORK_PORTS, USER_PORTS = range(8792, 8794), range(8794, 8796)       # this suite's: away from the other tests' servers
SOURCE = dict(map='URB_Bar', package='URB_Bar.upk', sha256='a' * 64, exporterVersion=60)


def output_of(name):
    """The output names a new project named `name` takes when nothing holds them (outputnames.allocate's first)."""
    ship = outputnames.convert(name)[:outputnames.LIMIT]
    return dict(shipAs=ship, patch=outputnames.patch_name(ship))


def piece(serial, source, location, rotation=(0, 0, 0), **more):
    """An added copy of the base map's actor `source` (XComDestructibleActor_20), its serial `serial`."""
    record = dict(id='00000000-0000-4000-8000-%012d' % serial, actor='%s%s_copy%d' % (PL, source, serial),
                  components=['%s%s.StaticMeshComponent_0' % (PL, source)], location=list(location), rotation=list(rotation))
    record['from'] = dict(package='URB_Bar', level='base', actor=PL + source)
    record.update(more)
    return record


def cover(serial, location, kind='high'):
    return dict(id='00000000-0000-4000-8000-%012d' % serial, actor='%sCoverBlock_copy%d' % (PL, serial),
                template=dict(kind='cover', version=1), cover=dict(type=kind, size=[96, 96], heights=[0, 128]),
                location=list(location), rotation=[0, 0, 0])


def made_wall(serial, location, free=True, sides=None):
    wall = dict(x0=0, x1=192, y0=-8, y1=8, z0=0, z1=128, look=dict(mesh='WallMesh_Brick'))
    if free: wall['free'] = 1
    if sides: wall['sides'] = sides
    record = piece(serial, 'XComFracLevelActor_7', location, generated=dict(kind='fracWall', version=5 if free else 3, wall=wall))
    return record


def project(project_id, name='Freight Yard', **changes):
    """A project of the schema the editor writes, on the Bar: pieces (a crate, a car of two parts, a made wall), a
    cover block, an override, a group, a building, a landing zone, missions and the sun, with `changes` over it."""
    doc = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
               source=dict(SOURCE), output=output_of(name),
               overrides=[dict(target=dict(package='URB_Bar', level='base', actor=PL + 'StaticMeshActor_105'), deleted=True)],
               added=[piece(1, 'XComDestructibleActor_20', [96, 192, 0]),
                      piece(2, 'XComDestructibleActor_31', [480, 96, 0], prefab='copy2:PrefabInstance_3'),
                      piece(3, 'XComLevelActor_44', [480, 96, 0], prefab='copy2:PrefabInstance_3'),
                      cover(4, [96, 192, 0]),
                      made_wall(5, [0, 576, 0]),
                      piece(6, 'XComDestructibleActor_22', [288, 288, 0])],
               groups=[dict(id='a1b2c3d4-0000-4000-8000-000000000001', locked=True, breakTogether=False,
                            members=[dict(added=PL + 'XComDestructibleActor_20_copy1'), dict(added=PL + 'XComDestructibleActor_22_copy6')])],
               buildings=[dict(id='b1', name='Workshop', kind='building', floors=[dict(boxes=[[0, 0, 0, 384, 384, 192]])]),
                          dict(id='b2', name='Shed', kind='building', floors=[dict(boxes=[[384, 0, 0, 576, 192, 192]]),
                                                                            dict(boxes=[[384, 0, 192, 576, 192, 384]])])],
               landingZones=[dict(id='lz1', location=[1000, 1000, 64], direction='north', kind='normal')],
               missions=[dict(record=0)], sun=dict(time=19.5, heading=40, timeOfDay='auto',
                                                   light=dict(rotation=[-4000, 8000, 0], color=[255, 200, 160], brightness=2.0)),
               nextSerial=6, view=dict(camera=[0, 0, 0], target=[0, 0, 0]))
    doc.update(changes)
    return doc


def png(colour=(40, 90, 160)):
    """A map picture as the editor keeps one: an opaque 512 x 256 PNG written clean (pictures.clean), so its hash is
    the one a server answers for it."""
    from PIL import Image
    import pictures
    image = Image.new('RGB', (512, 256), colour)
    image.paste((200, 180, 60), (128, 64, 256, 128))
    out = io.BytesIO()
    image.save(out, 'PNG')
    return pictures.clean(out.getvalue())


def prefab(prefab_id, name='Loading dock'):
    """A prefab the editor's library takes: two copied pieces and a cover block on a 4 x 3 floor."""
    return dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=prefab_id, name=name, floor=dict(tiles=[4, 3]),
                pieces=[dict(actor=PL + 'Crate_1_copy1', components=[PL + 'Crate_1.StaticMeshComponent_3'], location=[96, 48, 0],
                             rotation=[0, 16384, 0], prefab=None, partner=None, **{'from': dict(package='URB_Bar', level='base', actor=PL + 'Crate_1')}),
                        dict(actor=PL + 'CoverBlock_copy2', template=dict(kind='cover', version=1),
                             cover=dict(width=1, length=1, type='high', height=1), location=[96, 48, 0], rotation=[0, 0, 0])],
                groups=[], buildings=[], donors=[dict(package='URB_Bar', sha256='a' * 64)], mission=None)


# ---- two real editors -----------------------------------------------------------------------------------------------

class TwoEditors(unittest.TestCase):
    """A class whose tests share a scratch computer with two real editor servers: the workspace's own (`self.ws`,
    `self.work`, a client of it) and one standing for the user's editor (`self.user_ws`, `self.editor`, its address
    `self.editor_url`), each with stores of its own, both reading one made-up game folder."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not fx.VENDOR.is_file():
            raise unittest.SkipTest('the page\'s three.js is not installed (python tools/viewer/setup_vendor.py)')
        for ports in (WORK_PORTS, USER_PORTS):
            if all(workspace_server.port_taken(p) for p in ports):
                raise unittest.SkipTest('no port of %d-%d is free' % (ports[0], ports[-1]))
        cls.home = Path(tempfile.mkdtemp(prefix='mapmaking-patch-'))
        cls.before_env = os.environ.get('XCOM_MAP_WORKSHOP_SETTINGS')
        user = cls.home / 'user'
        user.mkdir()
        cls.game = fx.fake_game(cls.home / 'game' / 'XCom-Enemy-Unknown')
        (user / 'settings.json').write_text(json.dumps(dict(game=str(cls.game), projects=str(user / 'projects'))),
                                            encoding='utf-8', newline='\n')
        os.environ['XCOM_MAP_WORKSHOP_SETTINGS'] = str(user / 'settings.json')
        cls.started = []
        try:
            cls.ws = cls._workspace('work space')
            cls.user_ws = cls._workspace('user editor')
            for ws, ports in ((cls.ws, WORK_PORTS), (cls.user_ws, USER_PORTS)):
                workspace_server.start(ws, ports=ports)
                cls.started.append(ws)
        except BaseException:
            cls._clean()
            raise
        cls.work = workspace_server.client_of(cls.ws)
        cls.editor_url = workspace_server.read_record(cls.user_ws)['url']
        cls.editor = EditorClient(cls.editor_url)

    @classmethod
    def _workspace(cls, name):
        workspace.init(cls.home / name, game=cls.game, stores={})
        return workspace.Workspace(cls.home / name)

    @classmethod
    def _clean(cls):
        for ws in cls.started:
            try: workspace_server.stop(ws, wait=30)
            except Exception: pass      # noqa: BLE001 (the rest is still cleaned)
        if cls.before_env is None: os.environ.pop('XCOM_MAP_WORKSHOP_SETTINGS', None)
        else: os.environ['XCOM_MAP_WORKSHOP_SETTINGS'] = cls.before_env
        shutil.rmtree(cls.home, True)

    @classmethod
    def tearDownClass(cls):
        cls._clean()
        super().tearDownClass()

    # ---- what the tests do through the servers ----------------------------------------------------------------------
    def save_new(self, client, document, picture=None):
        """A new project saved on a server as the page saves one: first without its picture, then the picture, then
        with it. Gives the saved document."""
        first = {k: v for k, v in document.items() if k != 'picture'}
        made = client.save_project(document['id'], first, 0)
        if picture is not None:
            digest = client.put_bytes('/projects/%s/picture.png' % document['id'], picture)['sha256']
            made = client.save_project(document['id'], dict(first, picture=dict(sha256=digest)), made['revision'])
        return client.project(document['id'])

    def edit(self, client, project_id, change):
        """The project saved again on a server after `change(document)` changed it, as a user's save in the editor."""
        doc = client.project(project_id)
        change(doc)
        client.save_project(project_id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
        return client.project(project_id)

    def editor_files(self):
        """Every file of the user's editor's stores, with its bytes: what a test compares to say nothing was written."""
        out = {}
        for store in (self.user_ws.projects, self.user_ws.prefabs):
            for path in sorted(store.rglob('*')):
                if path.is_file(): out[str(path)] = path.read_bytes()
        return out


def changed(before, after):
    """The files of two `editor_files` that differ, by path: (added, changed, removed), each sorted."""
    return (sorted(set(after) - set(before)), sorted(p for p in set(before) & set(after) if before[p] != after[p]),
            sorted(set(before) - set(after)))


class Steps:
    """What the transfer tests do as an agent and a user would, for a TwoEditors class (a mixin, no TestCase): run
    mapmaker, make a project in the workspace, publish it, edit it by hand in the user's editor, put a proxy in front
    of the user's editor."""

    def mm(self, *argv):
        """mapmaker run as an agent runs it: (exit status, its JSON answer)."""
        import mapmaker
        out, err, real = io.StringIO(), io.StringIO(), (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = out, err
        try: code = mapmaker.main(['--json', '--workspace', str(self.ws.root)] + [str(a) for a in argv])
        finally: sys.stdout, sys.stderr = real
        answer = json.loads(out.getvalue())
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err.getvalue())
        return code, answer

    def approved(self, *args):
        """Run both halves of a reviewed transfer. Negative tests use mm directly."""
        code, preview = self.mm(*args)
        self.assertEqual(code, 0, preview)
        return self.mm(*args, '--proposal', preview['data']['proposal'], '--apply')

    def codes(self, answer):
        return [f['code'] for f in answer['findings']]

    def made_here(self, name, picture=True, **changes):
        """A project made in the workspace (as `new` and `generate` make one): saved on the workspace's server with
        its picture, its map folder recording it. Gives (key, id)."""
        import project_patch
        from map_runs import MapFolder
        project_id = str(uuid.uuid4())
        self.save_new(self.work, project(project_id, name, **changes), png() if picture else None)
        key = 'k' + project_id[:8]
        MapFolder(self.ws, key).write_record(id=project_id, name=name, map='URB_Bar',
                                             copy=dict(sha256=project_patch.Copy(self.ws, project_id).sha256, base=None))
        return key, project_id

    def published(self, name):
        key, project_id = self.made_here(name)
        code, answer = self.approved('publish', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        return key, project_id

    def by_hand(self, project_id, client=None):
        """The user's edits in the editor: a crate moved off the grid with Snap off, and a mission added."""
        def change(doc):
            crate = next(r for r in doc['added'] if r['actor'].endswith('XComDestructibleActor_20_copy1'))
            crate['location'] = [109.37, 189.5, 0]
            doc['missions'] = [dict(record=0), dict(kind='TerrorSite')]
        return self.edit(client or self.editor, project_id, change)

    def crate(self, doc, short='XComDestructibleActor_20_copy1'):
        return next(r for r in doc['added'] if r['actor'].endswith(short))

    def proxy(self, target=None):
        proxy = Proxy(target or self.editor_url)
        self.addCleanup(proxy.close)
        return proxy

    def draft(self, project_id, base_revision, client=None):
        """A page's unsaved changes of the project, kept by the user's editor (as its autosave keeps them)."""
        (client or self.editor).put('/projects/%s/recovery.json' % project_id,
                                    dict(owner=str(uuid.uuid4()), baseRevision=base_revision, document={}))


# ---- a proxy that loses what it is told to ---------------------------------------------------------------------------

class Proxy:
    """A loopback server passing each request on to `target` and its answer back, except where a rule says otherwise
    (`rule`): 'refuse' answers with a status of its own, 'drop-before' closes the connection without passing the
    request on, 'drop-after' passes it on and closes the connection without passing the answer back (a write made
    whose answer was lost), 'pass' passes it on (a rule that only counts, or holds a `before`). A rule's `before`, a
    function, runs just before the request is passed on: the user's save, a draft or a changed working copy landing
    between a command's read and its write. `calls` lists [(method, path, what was done)]."""

    def __init__(self, target):
        self.target, self.rules, self.calls = target, [], []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *args): pass

            def handle_one(self):
                length = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(length) if length else None
                path = self.path.split('?')[0]
                rule = next((r for r in outer.rules if r['times'] and r['method'] == self.command and r['path'] == path), None)
                action = rule['action'] if rule else 'pass'
                if rule: rule['times'] -= 1
                outer.calls.append((self.command, self.path, action))
                if action in ('drop-before',):
                    self.close_connection = True
                    return
                if action == 'refuse':
                    return self.send(rule['status'], json.dumps(dict(error=rule['words'])).encode(), 'application/json')
                if rule and rule.get('before'): rule['before']()
                status, kind, payload = outer.forward(self.command, self.path, body, self.headers.get('Content-Type'))
                if action == 'drop-after':
                    self.close_connection = True
                    return
                self.send(status, payload, kind)

            def send(self, status, payload, kind):
                self.send_response(status)
                self.send_header('Content-Type', kind or 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_PUT = do_POST = do_DELETE = handle_one

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        self.url = 'http://127.0.0.1:%d' % self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def rule(self, method, path, action, times=1, status=500, words='refused by the test', before=None):
        self.rules.append(dict(method=method, path=path, action=action, times=times, status=status, words=words, before=before))

    def forward(self, method, path, body, kind):
        request = urllib.request.Request(self.target + path, data=body, method=method,
                                         headers={'Content-Type': kind} if kind and body is not None else {})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=60) as answer:
                return answer.status, answer.headers.get('Content-Type'), answer.read()
        except urllib.error.HTTPError as error:
            return error.code, error.headers.get('Content-Type'), error.read()

    def writes(self):
        """The requests that change something, as passed on: [(method, path without its query)]."""
        return [(m, p.split('?')[0]) for m, p, action in self.calls if m in ('PUT', 'DELETE', 'POST') and action in ('pass', 'drop-after')
                and p.split('?')[0] != '/projects/output-names']

    def close(self):
        self.server.shutdown()
        self.server.server_close()
