"""The server's guards on every request (review findings 45 and 46): the static routes refuse an absolute, drive or
network path before anything is joined or opened, every request's Host (and Origin, when sent) is checked in one
place, any failure of a route is answered as a JSON 500 with its reason, and a raw body's Content-Length is checked."""
from functools import partial
import http.client
import json
import os
import socket
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalogue import load_catalogue  # noqa: E402
from projects import ProjectStore  # noqa: E402
from viewer import Handler, LocalServer, contained  # noqa: E402


class Contained(unittest.TestCase):
    """viewer.contained: the joined path or root/.denied, worked out from the text alone."""

    def test_absolute_drive_and_network_parts_are_refused_without_touching_them(self):
        root = Path(tempfile.gettempdir()).resolve() / 'served'
        denied = str(root / '.denied')
        touched = []
        def spy(*args, **kwargs):
            touched.append(args)
            raise AssertionError('the path was touched')
        with mock.patch.object(os, 'stat', spy), mock.patch.object(os, 'lstat', spy), \
                mock.patch.object(Path, 'resolve', spy), mock.patch.object(os.path, 'realpath', spy):
            for rel in ('\\\\host\\share\\f', '//host/share/f', '/host/share/f', '\\host\\share\\f', 'C:/Windows/win.ini',
                        'C:\\Windows\\win.ini', 'C:win.ini', 'mesh.glb:stream', '..\\..\\x', '../x', 'a/../../x', 'a\x00b'):
                self.assertEqual(contained(root, rel), denied, rel)
            self.assertEqual(contained(root, 'mesh-1.glb'), str(root / 'mesh-1.glb'))
            self.assertEqual(contained(root, 'vendor/three/three.module.js'), str(root / 'vendor' / 'three' / 'three.module.js'))
            self.assertEqual(contained(root, 'a/../mesh-1.glb'), str(root / 'mesh-1.glb'))
            self.assertEqual(contained(root, ''), str(root))
        self.assertEqual(touched, [])


class Server(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name) / 'URB_Bar' / 'current'
        root.mkdir(parents=True)
        (root / 'scene.json').write_text(json.dumps(dict(schemaVersion=1, exporterVersion=11, name='URB_Bar', scope='map')),
                                         encoding='utf8', newline='\n')
        (root / 'mesh-1.glb').write_bytes(b'bar')

    def serve(self, **kwargs):
        server = LocalServer(('127.0.0.1', 0), partial(Handler, catalogue=load_catalogue(self.temp.name), **kwargs))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def stop():
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.addCleanup(stop)
        self.port = server.server_port
        return f'http://127.0.0.1:{self.port}'

    def status(self, base, path, headers=None, method='GET', data=None):
        try:
            with urlopen(Request(base + path, data=data, headers=headers or {}, method=method), timeout=10) as response:
                return response.status, response.read()
        except HTTPError as error:
            return error.code, error.read()

    def test_ground_paint_uses_the_body_and_rejects_invalid_paths(self):
        base = self.serve()
        piece = json.loads(Path(__file__).with_name('surface_paint_cases.json').read_bytes())['piece']
        path = '/generated/ground.glb'
        shape = dict(piece['generated']['ground'], surfacePaint=piece['surfacePaint'])

        def post(body):
            return self.status(base, path, {'Content-Type': 'application/json'}, 'POST', json.dumps(body).encode())

        code, payload = post(dict(ground=shape))
        self.assertEqual((code, payload[:4]), (200, b'glTF'))
        self.assertEqual(post(dict(ground={}, other=True))[0], 400)
        self.assertEqual(post(dict(ground=dict(shape, surfacePaint=None)))[0], 400)
        shape['surfacePaint']['surfaces'][0]['strokes'][1]['paths'] = [[]]
        code, payload = post(dict(ground=shape))
        self.assertEqual(code, 400)
        self.assertIn('path', json.loads(payload)['error'])

    def test_only_known_paint_bytes_are_immutable(self):
        import baked_preview
        base = self.serve()
        self.addCleanup(baked_preview._cache.clear)
        row = dict(key='key', diffuse=b'd', normal=b'n', packed=b'p')
        url = next(iter(baked_preview._cache.keep([row])))['diffuse']
        with urlopen(base + url, timeout=10) as response:
            self.assertEqual(response.headers['Content-Type'], 'image/png')
            self.assertEqual(response.headers.get_all('Cache-Control'), ['private, max-age=31536000, immutable'])
            self.assertEqual(response.read(), b'd')
        with urlopen(base + '/maps.json', timeout=10) as response:
            self.assertEqual(response.headers.get_all('Cache-Control'), ['no-cache'])
        self.assertEqual(self.status(base, url + '/../scene.json')[0], 404)
        baked_preview._cache.clear()
        with self.assertRaises(HTTPError) as caught:
            urlopen(base + url, timeout=10)
        self.assertEqual(caught.exception.code, 404)
        self.assertEqual(caught.exception.headers['Cache-Control'], 'no-store')

    def test_dispatch_order_and_first_answer(self):
        orders = {
            'GET': ('imports map families collision wave background_sound atmospheres sun_curve flights patch_actions '
                    'generated looks play squad manager queue setup precache library materials assets prefabs prefab_tests '
                    'log project'),
            'HEAD': 'wave background_sound',
            'POST': ('stop imports map generated play squad manager queue setup precache library materials assets prefabs '
                     'prefab_tests log project'),
            'PUT': 'squad library assets prefabs project',
            'DELETE': 'squad assets prefabs manager project',
        }
        for method, names in orders.items():
            order = names.split()
            for stop in order + [None]:
                with self.subTest(method=method, stop=stop):
                    handler = object.__new__(Handler)
                    handler.path = '/unknown?item=/maps.json'
                    called = []

                    def answer(name, verb):
                        self.assertEqual(verb, method)
                        called.append(name)
                        return name == stop

                    for name in set(' '.join(orders.values()).split()):
                        setattr(handler, 'handle_' + name, partial(answer, name))
                    handler.send_error = mock.Mock()
                    with mock.patch('http.server.SimpleHTTPRequestHandler.do_GET') as get, \
                            mock.patch('http.server.SimpleHTTPRequestHandler.do_HEAD') as head:
                        getattr(handler, 'route_' + method)()
                    self.assertEqual(called, order[:order.index(stop) + 1] if stop else order)
                    self.assertEqual(get.called, not stop and method == 'GET')
                    self.assertEqual(head.called, not stop and method == 'HEAD')
                    if not stop and method not in ('GET', 'HEAD'):
                        handler.send_error.assert_called_once_with(405)
                    else:
                        handler.send_error.assert_not_called()

    def test_special_paths_with_queries(self):
        for method, path, target, kwargs in [
                ('GET', '/maps.json', 'map_catalogue', {}), ('HEAD', '/maps.json', 'map_catalogue', dict(body=False)),
                ('GET', '/guide.html', 'user_guide', {}), ('HEAD', '/guide.html', 'user_guide', dict(body=False)),
                ('GET', '/a.dds.png', 'dds_png', {}), ('GET', '/a.swatch.png', 'dds_png', dict(swatch=True))]:
            with self.subTest(method=method, path=path):
                handler = object.__new__(Handler)
                handler.path = path + '?cache=1'
                action = mock.Mock()
                setattr(handler, target, action)
                getattr(handler, 'route_' + method)()
                action.assert_called_once_with(**kwargs)

    def test_http_fallback_and_head_on_one_connection(self):
        self.serve()
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        self.addCleanup(conn.close)
        path = '/cache/URB_Bar/mesh-1.glb?cache=1'

        def request(method, path, headers=None):
            conn.request(method, path, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.headers, response.read()

        with mock.patch('viewer.editor_log.request') as log:
            for method in ('POST', 'PUT', 'DELETE'):
                self.assertEqual(request(method, '/unknown')[0], 405)
            code, headers, body = request('GET', path)
            self.assertEqual((code, body), (200, b'bar'))
            self.assertEqual(headers['Content-Length'], '3')
            self.assertEqual(request('GET', path, {'If-Modified-Since': headers['Last-Modified']})[0], 304)
            for target in (path, '/maps.json?q=1'):
                code, headers, body = request('GET', target)
                self.assertEqual(code, 200)
                self.assertEqual(int(headers['Content-Length']), len(body))
                status, meta, empty = request('HEAD', target)
                self.assertEqual((status, empty), (200, b''))
                for key in ('Content-Length', 'Content-Type', 'Cache-Control'):
                    self.assertEqual(meta[key], headers[key])
            self.assertEqual(request('GET', '/missing')[0], 404)
            conn.close()
            # The handler logs after it writes the last byte.
            for _ in range(100):
                if log.call_count == 10:
                    break
                threading.Event().wait(.01)
            self.assertEqual(log.call_count, 10)

    def test_static_routes_refuse_absolute_drive_and_network_paths(self):
        base = self.serve()
        self.assertEqual(self.status(base, '/cache/URB_Bar/mesh-1.glb'), (200, b'bar'))
        for path in ('/%5C%5Chost%5Cshare%5Cf', '/C:/Windows/win.ini', '/cache/URB_Bar///host/share/f',
                     '/cache/URB_Bar/%5C%5Chost%5Cshare%5Cf', '/cache/URB_Bar/C:/Windows/win.ini', '/%2F%2Fhost/share/f'):
            self.assertEqual(self.status(base, path)[0], 404, path)

    def test_every_request_checks_its_host_and_origin(self):
        base = self.serve(projects=ProjectStore(Path(self.temp.name) / 'projects'))
        own = f'127.0.0.1:{self.port}'
        self.assertEqual(self.status(base, '/projects.json')[0], 200)
        self.assertEqual(self.status(base, '/projects.json', {'Host': f'localhost:{self.port}'})[0], 200)
        self.assertEqual(self.status(base, '/projects.json', {'Origin': f'http://{own}'})[0], 200)
        for headers in ({'Host': f'evil.example:{self.port}'}, {'Host': 'evil.example'}, {'Host': '127.0.0.1'},
                        {'Origin': 'http://evil.example'}, {'Origin': 'null'}):
            for path in ('/projects.json', '/maps.json', '/cache/URB_Bar/mesh-1.glb', '/index.html', '/guide.html'):
                code, body = self.status(base, path, headers)
                self.assertEqual(code, 403, (headers, path))
                self.assertIn('error', json.loads(body))
        # a refused request's body is read, so the connection's next request starts clean
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        connection.request('POST', '/play/start', body=b'{"map": "URB_Bar"}',
                           headers={'Host': 'evil.example', 'Content-Type': 'application/json'})
        self.addCleanup(connection.close)
        refused = connection.getresponse()
        self.assertEqual(refused.status, 403)
        self.assertIn('error', json.loads(refused.read()))
        original = connection.sock
        self.assertIsNotNone(original)
        connection.request('GET', '/cache/URB_Bar/mesh-1.glb')
        following = connection.getresponse()
        self.assertEqual((following.status, following.read()), (200, b'bar'))
        self.assertIs(connection.sock, original)

    def test_connections_that_come_at_once_wait_to_be_served(self):
        """A page (or a script) that opens many connections at once, fetching the page's modules, has them wait in
        the listen queue until the server takes them, not refused: 40 connections made while the server has not yet
        taken one all go through (the queue was 5, Python's default, and Windows refused the sixth)."""
        server = LocalServer(('127.0.0.1', 0), partial(Handler, catalogue=load_catalogue(self.temp.name)))
        self.addCleanup(server.server_close)
        sockets = []
        try:
            for _ in range(40):
                sockets.append(socket.create_connection(('127.0.0.1', server.server_port), timeout=5))
        except OSError as error:
            self.fail(f'connection {len(sockets) + 1} of 40 refused while the server was busy: {error}')
        finally:
            for s in sockets: s.close()
        self.assertEqual(len(sockets), 40)

    def test_a_failing_route_answers_a_json_500_with_its_reason(self):
        class Store(ProjectStore):
            def list(self): raise RuntimeError('the disk is on fire')
            def load(self, project_id): raise OSError(28, 'No space left on device')
        base = self.serve(projects=Store(self.temp.name))
        code, body = self.status(base, '/projects.json')
        self.assertEqual(code, 500)
        self.assertIn('the disk is on fire', json.loads(body)['error'])
        code, body = self.status(base, '/projects/0f8b1234-1d2a-4b6c-8e9f-123456789abc/project.json')
        self.assertEqual(code, 500)
        self.assertIn('No space left on device', json.loads(body)['error'])
        # the server goes on answering
        self.assertEqual(self.status(base, '/cache/URB_Bar/mesh-1.glb'), (200, b'bar'))

    def test_a_raw_bodys_content_length_is_checked(self):
        class Prefabs:
            root = Path(self.temp.name)
            def save_picture(self, prefab_id, data): return dict(ok=True, length=len(data))
        class Builds:
            def start(self, project_id, quick=False): return dict(quick=quick)
        base = self.serve(prefabs=Prefabs(), projects=type('S', (), dict(root=Path(self.temp.name)))(), builds=Builds())
        for path, method in (('/prefabs/0f8b1234-1d2a-4b6c-8e9f-123456789abc/picture.png', 'PUT'),
                             ('/projects/0f8b1234-1d2a-4b6c-8e9f-123456789abc/build', 'POST')):
            for length in ('-1', 'abc', '-5'):
                connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
                connection.putrequest(method, path)
                connection.putheader('Content-Length', length)
                connection.putheader('Content-Type', 'application/json')
                connection.endheaders()
                response = connection.getresponse()
                self.assertEqual(response.status, 400, (path, length))
                self.assertIn('Content-Length', json.loads(response.read())['error'])
                connection.close()


if __name__ == '__main__':
    unittest.main()
