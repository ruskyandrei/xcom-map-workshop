"""A workspace's own test server (workspace_server.py): the editor's real server started on a made-up game folder
and an empty cache, told apart from other listeners, and stopped. The user's stores, a foreign listener and a second
start are left as they were. No game install is read."""
import json
import os
import socket
import threading
import time
import unittest

import mapmaking_fixtures as fx
from command_results import CONFLICT, UNAVAILABLE, Stop
from editor_client import EditorClient, EditorError
import procs
import workspace_server

PORTS = range(8796, 8800)       # away from the ports other checks' servers take by default


def free_ports():
    return [p for p in PORTS if not workspace_server.port_taken(p)]


@unittest.skipUnless(fx.VENDOR.is_file(), 'the page\'s three.js is not installed (python tools/viewer/setup_vendor.py)')
class RealServer(fx.Computer):
    def setUp(self):
        super().setUp()
        if not free_ports(): self.skipTest('no test port of %d-%d is free' % (PORTS[0], PORTS[-1]))
        self.ws = self.workspace()
        self.addCleanup(self.stop_quietly)

    def stop_quietly(self):
        try: workspace_server.stop(self.ws)
        except Stop: pass

    def test_start_use_and_stop(self):
        before = sorted(p.name for p in self.user.iterdir())
        result = workspace_server.start(self.ws, ports=PORTS)
        self.assertTrue(result.data['started'])
        record = workspace_server.read_record(self.ws)
        self.assertIn(record['port'], PORTS)
        self.assertEqual(workspace_server.status(self.ws)['state'], 'running')
        client = workspace_server.client_of(self.ws)
        identity = client.identity()
        # the server reads the workspace's settings and keeps its projects in the workspace
        self.assertEqual(os.path.normcase(identity['settingsFile']), os.path.normcase(str(self.ws.settings_file)))
        self.assertEqual(os.path.normcase(identity['projects']), os.path.normcase(str(self.ws.projects)))
        self.assertEqual(client.get('/projects.json')['projects'], [])
        self.assertEqual(client.get('/prefabs.json')['folder'].lower(), str(self.ws.prefabs).lower())
        # Play in game is off: its target is the workspace's empty folder, never the game
        play = client.get('/play.json')
        self.assertEqual(os.path.normcase(play['install']['folder']), os.path.normcase(str(self.ws.install)))
        self.assertFalse(play['install']['ready'])
        # a second start says the one running, and starts nothing
        again = workspace_server.start(self.ws, ports=PORTS)
        self.assertFalse(again.data['started'])
        self.assertEqual(again.data['port'], record['port'])
        # the stop route takes this server's token only
        with self.assertRaises(EditorError) as refused:
            client.post('/server/stop', {'token': 'not-it'})
        self.assertEqual(refused.exception.status, 403)
        self.assertEqual(workspace_server.status(self.ws)['state'], 'running')
        stopped = workspace_server.stop(self.ws)
        self.assertEqual(stopped.outcome(), 'ok')
        self.assertEqual(stopped.count('warning'), 0, stopped.lines())      # it ended when asked, not as a process
        self.assertIsNone(procs.identity(record['pid']) if procs.identity(record['pid']) != record['created'] else None)
        self.assertEqual(workspace_server.status(self.ws)['state'], 'stopped')
        self.assertFalse(workspace_server.port_taken(record['port']))
        # nothing was written in the user's own folders
        self.assertEqual(sorted(p.name for p in self.user.iterdir()), before)

    def test_open_start_gives_an_address_that_answers_and_the_server_stays(self):
        import map_runs
        folder = map_runs.MapFolder(self.ws, 'yard')
        folder.write_record(id='00000000-0000-4000-8000-0000000000ab', name='Yard', map='URB_Bar', sha256='a' * 64)
        before = workspace_server.reopening(self.ws, 'yard')
        self.assertEqual((before.data['server'], before.data['address']), ('stopped', None))
        self.assertFalse(self.ws.server_record.exists())       # (asked without --start: nothing started)
        result = workspace_server.reopening(self.ws, 'yard', start_server=True,
                                            starter=lambda ws: workspace_server.start(ws, ports=PORTS))
        record = workspace_server.read_record(self.ws)
        self.assertFalse(record['session'])                    # started by name: it stays until server stop
        self.assertEqual(result.data['address'], '%s/?map=URB_Bar&project=00000000-0000-4000-8000-0000000000ab' % record['url'])
        self.assertIn('not-saved-here', [f['code'] for f in result.findings])    # (no project of that id was saved here)
        import urllib.request
        with urllib.request.urlopen(result.data['address'], timeout=30) as answer:
            self.assertEqual(answer.status, 200)
            self.assertIn(b'<html', answer.read().lower())
        self.assertEqual(workspace_server.status(self.ws)['state'], 'running')

    def test_a_session_starts_and_stops_its_own(self):
        with workspace_server.session(self.ws) as client:
            port = client.port
            self.assertEqual(workspace_server.status(self.ws)['state'], 'running')
        self.assertEqual(workspace_server.status(self.ws)['state'], 'stopped')
        self.assertFalse(workspace_server.port_taken(port))

    def test_a_server_that_exports_no_maps_is_stopped_after_its_command(self):
        # a game folder whose map list can't be read (here a made-up one without DefaultMaps.ini): the server lists the
        # maps its cache holds and exports none, so it is preparing nothing, and the session that started it stops it
        import spine_fixtures as sf
        sf.write_scene(self.ws.cache, sf.scene_data())
        with workspace_server.session(self.ws) as client:
            port = client.port
            self.assertIn(sf.MAP, [m['id'] for m in client.get('/maps.json')['maps']])
            self.assertEqual(workspace_server.busy(client), [])
        self.assertEqual(workspace_server.status(self.ws)['state'], 'stopped')
        self.assertFalse(workspace_server.port_taken(port))

    def test_commands_side_by_side_share_one_server_and_the_last_stops_it(self):
        with workspace_server.session(self.ws) as first:
            with workspace_server.session(self.ws) as second:
                self.assertEqual(second.port, first.port)
                self.assertEqual(len(workspace_server.users(self.ws)), 2)
            # the second ended while the first still uses it: left running
            self.assertEqual(workspace_server.status(self.ws)['state'], 'running')
            self.assertEqual(first.get('/projects.json')['projects'], [])
        self.assertEqual(workspace_server.status(self.ws)['state'], 'stopped')
        self.assertEqual(workspace_server.users(self.ws), [])

    def test_a_server_started_by_name_outlives_the_commands_that_use_it(self):
        workspace_server.start(self.ws, ports=PORTS)
        with workspace_server.session(self.ws):
            pass
        self.assertEqual(workspace_server.status(self.ws)['state'], 'running')
        workspace_server.stop(self.ws)
        # and one a command started for itself stays once it is asked for by name
        with workspace_server.session(self.ws):
            self.assertFalse(workspace_server.start(self.ws, ports=PORTS).data['started'])
        self.assertEqual(workspace_server.status(self.ws)['state'], 'running')
        self.assertEqual(workspace_server.stop(self.ws).outcome(), 'ok')
        self.assertEqual(workspace_server.status(self.ws)['state'], 'stopped')

    def test_a_foreign_listener_is_passed_over_and_left_alone(self):
        ports = free_ports()
        if len(ports) < 2: self.skipTest('two free test ports are needed')
        foreign = fx.FakeEditor({('GET', '/setup.json'): lambda body: dict(name='another editor', settingsFile='elsewhere', game={}),
                                 ('GET', '/projects.json'): lambda body: dict(folder='elsewhere', projects=[])}, port=ports[0])
        self.addCleanup(foreign.close)
        result = workspace_server.start(self.ws, ports=ports)
        self.assertEqual(result.data['port'], ports[1])
        self.assertIn(ports[0], result.data['occupied'])
        self.assertIn('occupied-ports', [f['code'] for f in result.findings])
        self.assertFalse([c for c in foreign.calls if c[0] != 'GET'])
        workspace_server.stop(self.ws)
        # the foreign listener still answers
        self.assertEqual(EditorClient(foreign.url).get('/setup.json')['name'], 'another editor')

    def test_no_free_port(self):
        holders = []
        for port in free_ports():
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(('127.0.0.1', port)); s.listen(1)
            holders.append(s)
        self.addCleanup(lambda: [s.close() for s in holders])
        with self.assertRaises(Stop) as stop:
            workspace_server.start(self.ws, ports=PORTS)
        self.assertEqual(stop.exception.status, UNAVAILABLE)
        self.assertIsNone(workspace_server.read_record(self.ws))


class Records(fx.Computer):
    def test_the_command_names_the_workspaces_assets(self):
        # (the asset library plan, 22.1: a workspace's Builds capture its own models, never the user's library, which
        # the editor's settings default to when a file names none)
        ws = self.workspace()
        line = workspace_server.command(ws, 8790, 'token')
        self.assertEqual(line[line.index('--assets') + 1], str(ws.assets))
        self.assertNotIn(str(self.user), ' '.join(line))
        # a settings file that names another assets folder is followed, as mapmaker asset reads it
        other = self.home / 'other assets'
        named = json.loads(ws.settings_file.read_text(encoding='utf-8'))
        ws.settings_file.write_text(json.dumps(dict(named, assets=str(other))), encoding='utf-8')
        line = workspace_server.command(ws, 8790, 'token')
        self.assertEqual(os.path.normcase(line[line.index('--assets') + 1]), os.path.normcase(str(other.resolve())))

    def test_no_record_is_stopped(self):
        ws = self.workspace()
        self.assertEqual(workspace_server.status(ws)['state'], 'stopped')
        with self.assertRaises(Stop) as stop:
            workspace_server.client_of(ws)
        self.assertEqual(stop.exception.status, UNAVAILABLE)
        self.assertEqual(workspace_server.stop(ws).outcome(), 'ok')

    def test_a_record_of_a_gone_process_is_stale_and_dropped(self):
        ws = self.workspace()
        ws.server_record.write_text(json.dumps(dict(pid=os.getpid(), created=1, port=8796, url='http://127.0.0.1:8796', token='t')),
                                    encoding='utf-8')
        self.assertEqual(workspace_server.status(ws)['state'], 'stale')
        workspace_server.stop(ws)
        self.assertFalse(ws.server_record.exists())

    def test_a_swapped_listener_is_never_used_or_stopped(self):
        ws = self.workspace()
        stops = []
        other = fx.FakeEditor({('GET', '/setup.json'): lambda body: dict(name='another editor', settingsFile='elsewhere', game={}),
                               ('GET', '/projects.json'): lambda body: dict(folder='elsewhere', projects=[]),
                               ('POST', '/server/stop'): lambda body: stops.append(body) or dict(stopping=True)})
        self.addCleanup(other.close)
        # the record names a live process (this test's own) and a port another editor answers on
        ws.server_record.write_text(json.dumps(dict(pid=os.getpid(), created=procs.identity(os.getpid()), port=other.port,
                                                    url=other.url, token='t')), encoding='utf-8')
        self.assertEqual(workspace_server.status(ws)['state'], 'foreign')
        with self.assertRaises(Stop) as stop:
            workspace_server.client_of(ws)
        self.assertEqual(stop.exception.status, CONFLICT)
        with self.assertRaises(Stop):
            workspace_server.stop(ws)
        self.assertEqual(stops, [])
        self.assertIsNotNone(procs.identity(os.getpid()))
        self.assertFalse(ws.server_record.exists())

    def test_one_starter_at_a_time(self):
        ws = self.workspace()
        with workspace_server.locked(ws):
            with self.assertRaises(Stop) as stop:
                with workspace_server.locked(ws): pass
            self.assertEqual(stop.exception.status, CONFLICT)
        self.assertFalse(ws.server_lock.exists())
        # a holder is waited for when asked: the second takes the lock when the first lets go
        held, taken = threading.Event(), []
        def hold():
            with workspace_server.locked(ws):
                held.set()
                time.sleep(1.0)
        holder = threading.Thread(target=hold)
        holder.start()
        held.wait(10)
        began = time.monotonic()
        with workspace_server.locked(ws, wait=30):
            taken.append(time.monotonic() - began)
        holder.join()
        self.assertGreater(taken[0], 0.4)
        self.assertFalse(ws.server_lock.exists())
        # a lock left by a process that is gone is taken over
        ws.server_lock.write_text(json.dumps(dict(pid=os.getpid(), created=1)), encoding='ascii')
        with workspace_server.locked(ws): pass
        self.assertFalse(ws.server_lock.exists())

    def test_a_busy_server_is_not_stopped(self):
        ws = self.workspace()
        stops = []
        routes = {('GET', '/setup.json'): lambda body: dict(name='x', settingsFile=str(ws.settings_file), game={}),
                  ('GET', '/projects.json'): lambda body: dict(folder=str(ws.projects), projects=[dict(id='p1', name='Yard')]),
                  ('GET', '/manager/queue.json'): lambda body: dict(state='idle', counts={}),
                  ('GET', '/projects/p1/build.json'): lambda body: dict(state='running'),
                  ('GET', '/library/scan.json'): lambda body: dict(state='idle'),
                  ('GET', '/precache.json'): lambda body: dict(state='idle'),
                  ('GET', '/materials/scan.json'): lambda body: dict(state='running'),
                  ('GET', '/maps.json'): lambda body: dict(defaultMap=None, maps=[]),
                  ('POST', '/server/stop'): lambda body: stops.append(body) or dict(stopping=True)}
        editor = fx.FakeEditor(routes)
        self.addCleanup(editor.close)
        ws.server_record.write_text(json.dumps(dict(pid=os.getpid(), created=procs.identity(os.getpid()), port=editor.port,
                                                    url=editor.url, token='t')), encoding='utf-8')
        self.assertEqual(workspace_server.status(ws)['state'], 'running')
        with self.assertRaises(Stop) as stop:
            workspace_server.stop(ws)
        self.assertEqual(stop.exception.status, CONFLICT)
        self.assertIn('Yard is building', stop.exception.message)
        self.assertIn("the game's materials are being read", stop.exception.message)
        self.assertEqual(stops, [])
        self.assertTrue(ws.server_record.exists())


if __name__ == '__main__':
    unittest.main()
