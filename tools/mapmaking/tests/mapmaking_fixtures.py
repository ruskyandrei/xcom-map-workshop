"""What the map maker's tests share: a scratch folder standing for a user's computer (a made-up game folder, the
user's editor settings and stores), a workspace in it, and a small stand-in editor server. Each test file imports
this, never another test file. No game install is read."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('mapmaking', 'viewer', 'editor')

import workspace  # noqa: E402

REPO = HERE.parents[2]
VENDOR = REPO / 'tools' / 'viewer' / 'web' / 'vendor' / 'three' / 'three.module.js'
sys.path.insert(0, str(REPO / 'tools' / 'tests'))
from shared_fixtures import Glb, box_model  # noqa: E402,F401  (a model made in code, as every suite makes it)


def fake_game(root, kind='lwr'):
    """A folder the settings take for a game install: its cooked and config folders, empty."""
    game = Path(root)
    (game / 'XEW' / 'XComGame' / 'CookedPCConsole').mkdir(parents=True)
    config = game / 'XEW' / 'XComGame' / 'Config'
    config.mkdir(parents=True)
    if kind == 'lwr':
        (config / 'DefaultLWRebalance.ini').write_bytes(b'')
    return game


class Computer(unittest.TestCase):
    """A test with a scratch computer: `self.home` (a temporary folder), `self.game` (a made-up game folder), the
    user's editor settings in `self.home/user` naming it (XCOM_MAP_WORKSHOP_SETTINGS points there while the test
    runs), and `self.workspace()` to make a workspace."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix='mapmaking-'))
        self.addCleanup(shutil.rmtree, self.home, True)
        self.game = fake_game(self.home / 'game' / 'XCom-Enemy-Unknown')
        self.user = self.home / 'user'
        self.user.mkdir()
        self.user_settings = self.user / 'settings.json'
        # (the assets named too: unset, they are the real Documents' library, which a test never reaches)
        stores = {key: str(self.user / name) for key, name in (('projects', 'projects'), ('output', 'builds'), ('cache', 'cache'),
                                                               ('assets', 'assets'))}
        self.user_settings.write_text(json.dumps(dict(stores, game=str(self.game))), encoding='utf-8', newline='\n')
        before = os.environ.get('XCOM_MAP_WORKSHOP_SETTINGS')
        os.environ['XCOM_MAP_WORKSHOP_SETTINGS'] = str(self.user_settings)
        self.addCleanup(lambda: os.environ.pop('XCOM_MAP_WORKSHOP_SETTINGS', None) if before is None
                        else os.environ.__setitem__('XCOM_MAP_WORKSHOP_SETTINGS', before))

    def workspace(self, name='work space', **more):
        folder = self.home / name
        workspace.init(folder, **more)
        return workspace.Workspace(folder)


class FakeEditor:
    """A stand-in editor on a loopback port: `routes[(method, path)]` is a function of the request's JSON body (or
    None) giving (status, answer); an answer that is bytes is sent as a PNG, any other as JSON. `calls` lists what
    was asked, [(method, path with its query, body)]."""

    def __init__(self, routes=None, port=0):
        self.routes, self.calls = dict(routes or {}), []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, *args): pass

            def answer(self):
                length = int(self.headers.get('Content-Length') or 0)
                raw = self.rfile.read(length) if length else b''
                try: body = json.loads(raw) if raw and self.headers.get('Content-Type', '').startswith('application/json') else (raw or None)
                except ValueError: body = raw
                outer.calls.append((self.command, self.path, body))
                route = outer.routes.get((self.command, self.path.split('?')[0]))
                if route is None:
                    status, value, headers = 404, dict(error='No such route.'), {}
                else:
                    out = route(body)
                    status, value, headers = (out + ({},))[:3] if isinstance(out, tuple) else (200, out, {})
                payload = value if isinstance(value, bytes) else json.dumps(value).encode('utf-8')
                self.send_response(status)
                self.send_header('Content-Type', 'image/png' if isinstance(value, bytes) else 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                for key, text in headers.items(): self.send_header(key, text)
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_PUT = do_POST = do_DELETE = answer

        self.server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_port
        self.url = 'http://127.0.0.1:%d' % self.port
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
