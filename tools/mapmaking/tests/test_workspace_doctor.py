"""`mapmaker doctor` (workspace_doctor.py, page_runner.probe): each cause it tells apart, from the evidence it has (no
game, the browser driver missing or not starting, Edge not installed or not starting, a page or WebGL2 failing, this
computer's address blocked, workspace files this session can't read or write), the sandbox named first where it
could be the cause, and files one run writes read by a later run in a process of its own. On a scratch computer; no
game install is read, no sandbox or browser setting is changed."""
import contextlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import unittest
from unittest import mock

import mapmaking_fixtures as fx
from command_results import UNAVAILABLE, Stop
import page_runner
import workspace
import workspace_doctor

MAPMAKER = fx.HERE.parent / 'mapmaker.py'
SANDBOX_WORDS = 'if this agent runs its commands in a sandbox, check first'


def codes(result, level=None):
    return {f['code']: f for f in result.findings if level is None or f['level'] == level}


def mapmaker(*args, cwd=None):
    """The command in a process of its own, as a later session runs it: (exit code, its --json answer)."""
    done = subprocess.run([sys.executable, '-B', str(MAPMAKER), *[str(a) for a in args]], capture_output=True, cwd=cwd,
                          env=dict(os.environ, PYTHONIOENCODING='utf-8'), timeout=600)
    out = done.stdout.decode('utf-8').strip()
    return done.returncode, json.loads(out.splitlines()[-1]) if '--json' in args and out else out


class Doctor(fx.Computer):
    def test_a_fresh_workspace_is_ready(self):
        ws = self.workspace()
        result = workspace_doctor.doctor(ws)
        self.assertEqual(result.outcome(), 'ok', result.lines())
        found = codes(result)
        self.assertEqual(found['loopback']['level'], 'note')
        self.assertEqual(found['files']['level'], 'note')
        self.assertGreater(result.data['files']['checked'], 10)

    def test_a_moved_editor_is_said(self):
        ws = self.workspace(command=dict(python=str(self.home / 'gone' / 'python.exe'), script=str(self.home / 'gone' / 'mapmaker.py')))
        result = workspace_doctor.doctor(ws)
        self.assertEqual([f['code'] for f in result.findings if f['level'] == 'error'], ['editor-moved'])
        # init again, from this editor, binds it
        again = workspace.init(ws.root)
        self.assertIn('rebound', [f['code'] for f in again.findings])
        self.assertEqual(workspace_doctor.doctor(ws).outcome(), 'ok')
        self.assertIn(str(Path(workspace.HERE / 'mapmaker.py')), (ws.root / 'mapmaker.cmd').read_text(encoding='utf-8'))

    def test_an_older_skill_and_a_lost_game_are_said(self):
        ws = self.workspace()
        manifest = json.loads(ws.manifest_file.read_text(encoding='utf-8'))
        manifest['editor'] = '0.0.1'
        ws.manifest_file.write_text(json.dumps(manifest), encoding='utf-8')
        shutil.rmtree(self.game)
        result = workspace_doctor.doctor(ws, browser=lambda: dict(ok=False, code='no-edge', detail='Edge is not installed'),
                                         server=lambda w: dict(state='stopped', detail='no test server'))
        found = {code: f['level'] for code, f in codes(result).items()}
        self.assertEqual(found.get('no-game'), 'error')
        self.assertEqual(found.get('skill-outdated'), 'warning')
        self.assertEqual(found.get('no-edge'), 'warning')
        self.assertEqual(found.get('server-stopped'), 'note')

    def test_this_computers_address_works_here(self):
        self.assertTrue(workspace_doctor.loopback_check()['ok'])

    def test_a_blocked_address_is_said_with_the_sandbox_first(self):
        def refused(self, address):
            raise PermissionError(13, 'An attempt was made to access a socket in a way forbidden by its access permissions')
        with mock.patch.object(socket.socket, 'bind', refused):
            near = workspace_doctor.loopback_check()
        self.assertEqual((near['ok'], near['step']), (False, 'listen'))
        self.assertIn('forbidden', near['detail'])
        ws = self.workspace()
        result = workspace_doctor.doctor(ws, loopback=lambda: near)
        finding = codes(result, 'error')['loopback-blocked']
        self.assertIn('forbidden', finding['message'])
        self.assertTrue(finding['next'].startswith(SANDBOX_WORDS), finding['next'])
        self.assertIn('reinstalling', finding['next'])
        self.assertEqual(result.outcome(), 'failed')

    def test_each_browser_failure_is_told_apart(self):
        ws = self.workspace()
        certain = {'no-driver': 'install the editor again', 'no-edge': 'install Microsoft Edge'}
        uncertain = ('driver-failed', 'no-browser', 'page-failed', 'no-webgl2')
        for code in list(certain) + list(uncertain):
            probe = dict(ok=False, code=code, detail='seen: %s' % code, next=certain.get(code))
            result = workspace_doctor.doctor(ws, browser=lambda: probe)
            finding = codes(result)[code]
            self.assertEqual(finding['level'], 'warning', code)
            self.assertIn('seen: %s' % code, finding['message'])
            self.assertIn('the other commands can', finding['message'])
            if code in certain:
                self.assertEqual(finding['next'], certain[code])
            else:
                self.assertTrue(finding['next'].startswith(SANDBOX_WORDS), code)
            self.assertEqual(result.data['browser'], probe)
        result = workspace_doctor.doctor(ws, browser=lambda: dict(ok=True, code='browser', detail='Edge 140, WebGL2'))
        self.assertEqual(codes(result)['browser']['level'], 'note')

    def test_a_sandbox_named_by_the_environment_is_said(self):
        ws = self.workspace()
        result = workspace_doctor.doctor(ws, env={'CODEX_SANDBOX_NETWORK_DISABLED': '1', 'PATH': 'x'})
        self.assertIn('CODEX_SANDBOX_NETWORK_DISABLED=1', codes(result)['sandbox']['message'])
        self.assertNotIn('sandbox', codes(workspace_doctor.doctor(ws, env={'PATH': 'x'})))

    def test_files_that_cant_be_read_or_written_are_named(self):
        ws = self.workspace()
        (ws.maps / 'yard').mkdir()
        closed = ws.maps / 'yard' / 'brief.md'
        busy = ws.maps / 'yard' / 'generator.py'
        for path in (closed, busy):
            path.write_text('x', encoding='utf-8')

        def opener(path, mode):
            if Path(path) == closed: raise PermissionError(13, 'Access is denied')
            if Path(path) == busy:
                error = PermissionError(13, 'in use')
                error.winerror = workspace_doctor.SHARING_VIOLATION
                raise error
            return open(path, mode)
        real_write = Path.write_bytes

        def write_bytes(path, data):
            if path.parent == ws.maps / 'yard': raise PermissionError(13, 'Access is denied')
            return real_write(path, data)
        with mock.patch.object(Path, 'write_bytes', write_bytes):
            result = workspace_doctor.doctor(ws, files=lambda w: workspace_doctor.file_access(w, opener=opener))
        errors = codes(result, 'error')
        self.assertEqual(errors['unreadable']['paths'], [str(closed)])        # (one held by another program is not)
        self.assertEqual(errors['unwritable']['paths'], [str(ws.maps / 'yard')])
        for code in ('unreadable', 'unwritable'):
            self.assertTrue(errors[code]['next'].startswith(SANDBOX_WORDS), code)
        self.assertNotIn('files', codes(result))
        self.assertEqual([p.name for p in (ws.maps / 'yard').iterdir() if p.suffix == '.tmp'], [])

    def test_a_look_cut_short_says_so(self):
        ws = self.workspace()
        found = workspace_doctor.file_access(ws, limit=3)
        self.assertEqual((found['checked'], found['complete']), (3, False))
        result = workspace_doctor.doctor(ws, files=lambda w: found)
        self.assertIn('stopped looking after 3 files', codes(result)['files']['message'])


class FakeDriver:
    """Playwright as the probe sees it, failing where a test says: the driver's start, Edge's launch, a page, WebGL2."""

    def __init__(self, start=None, launch=None, page=None, webgl=True):
        self.start, self.launch_error, self.page_error, self.webgl = start, launch, page, webgl
        self.closed = []
        outer = self

        class Page:
            def evaluate(self, script): return outer.webgl

        class Context:
            def new_page(self):
                if outer.page_error: raise outer.page_error
                return Page()

        class Browser:
            version = '140.0'
            def new_context(self): return Context()
            def close(self): outer.closed.append('browser')

        class Chromium:
            def launch(self, channel, headless):
                if outer.launch_error: raise outer.launch_error
                return Browser()

        class Playwright:
            chromium = Chromium()

        class Manager:
            def __enter__(self):
                if outer.start: raise outer.start
                return Playwright()

            def __exit__(self, *exc): outer.closed.append('driver')
        self.factory = lambda: Manager()


class Probe(unittest.TestCase):
    def probe(self, fake=None, edge=Path('installed edge', 'msedge.exe'), missing=False):
        def driver():
            if missing:
                raise Stop(UNAVAILABLE, 'the browser driver (Playwright) is not installed', code='no-driver', next='install it')
            return fake.factory
        with mock.patch.object(page_runner, 'driver', driver), mock.patch.object(page_runner, 'installed_edge', lambda env=None: edge):
            return page_runner.probe()

    def test_each_cause_has_its_code(self):
        self.assertEqual(self.probe(missing=True)['code'], 'no-driver')
        started = FakeDriver(start=RuntimeError('spawn EPERM'))
        said = self.probe(started)
        self.assertEqual((said['code'], said['ok']), ('driver-failed', False))
        self.assertIn('spawn EPERM', said['detail'])
        # Edge failing to start: absent where it is looked for, or installed and failing
        said = self.probe(FakeDriver(launch=RuntimeError('Chromium distribution msedge is not found')), edge=None)
        self.assertEqual((said['code'], said['edge']), ('no-edge', None))
        fake = FakeDriver(launch=RuntimeError('Browser closed unexpectedly'))
        said = self.probe(fake)
        self.assertEqual(said['code'], 'no-browser')
        self.assertIn('msedge.exe', said['detail'])
        self.assertEqual(fake.closed, ['driver'])
        fake = FakeDriver(page=RuntimeError('Target crashed'))
        self.assertEqual(self.probe(fake)['code'], 'page-failed')
        self.assertEqual(fake.closed, ['browser', 'driver'])
        self.assertEqual(self.probe(FakeDriver(webgl=False))['code'], 'no-webgl2')
        said = self.probe(FakeDriver())
        self.assertEqual((said['ok'], said['code']), (True, 'browser'))

    def test_the_installed_edge_is_found_where_the_driver_looks(self):
        with contextlib.ExitStack() as stack:
            import tempfile
            root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            edge = root / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
            self.assertIsNone(page_runner.installed_edge({'ProgramFiles': str(root)}))
            edge.parent.mkdir(parents=True)
            edge.write_bytes(b'')
            self.assertEqual(page_runner.installed_edge({'LOCALAPPDATA': str(root / 'none'), 'ProgramFiles': str(root)}), edge)
            # an environment copied into a plain dict on Windows has its names in capitals: still found
            self.assertEqual(page_runner.installed_edge({'PROGRAMFILES': str(root)}), edge)


class Sessions(fx.Computer):
    """Runs in processes of their own, as one session and then a later one run the command."""

    def test_files_one_run_writes_a_later_run_reads(self):
        ws = self.home / 'later run \u00e9'
        code, answer = mapmaker('init', ws, '--json')
        self.assertEqual(code, 0, answer)
        (ws / 'maps' / 'yard').mkdir()
        (ws / 'maps' / 'yard' / 'brief.md').write_text('a yard\n', encoding='utf-8')
        if fx.VENDOR.is_file():
            # the workspace's own test server, started and stopped by runs of their own, writes its logs and stores
            code, answer = mapmaker('server', 'start', '--workspace', ws, '--json')
            self.assertEqual(code, 0, answer)
            code, answer = mapmaker('server', 'stop', '--workspace', ws, '--wait', '60', '--json')
            self.assertEqual(code, 0, answer)
            self.assertTrue(any((ws / '.mapmaker' / 'logs').iterdir()))
        code, answer = mapmaker('doctor', '--no-browser', '--workspace', ws, '--json')
        self.assertEqual(code, 0, answer)
        found = {f['code'] for f in answer['findings']}
        self.assertFalse(found & {'unreadable', 'unwritable', 'loopback-blocked'}, answer['findings'])
        files = sum(1 for p in ws.rglob('*') if p.is_file())
        self.assertEqual(answer['data']['files'], dict(checked=files, complete=True))

    @unittest.skipUnless(sys.platform == 'win32', 'a file closed to this account by its access list (icacls) is Windows\'')
    def test_a_file_this_session_may_not_read_is_named(self):
        ws = self.workspace('closed files \u00e9')
        (ws.maps / 'yard').mkdir()
        closed = ws.maps / 'yard' / 'brief.md'
        closed.write_text('a yard\n', encoding='utf-8')

        def deny(path):
            # everyone's right to read the file's data taken away, as a sandbox's own account may leave a file it
            # wrote; given back before the scratch folder is removed
            done = subprocess.run(['icacls', str(path), '/deny', '*S-1-1-0:(RD)'], capture_output=True)
            if done.returncode: self.skipTest('icacls could not change the scratch file\'s access list')
            self.addCleanup(subprocess.run, ['icacls', str(path), '/reset'], capture_output=True)
        deny(closed)
        with self.assertRaises(PermissionError):
            closed.read_bytes()
        code, answer = mapmaker('doctor', '--no-browser', '--workspace', ws.root, '--json')
        self.assertEqual(code, 1, answer)
        finding = next(f for f in answer['findings'] if f['code'] == 'unreadable')
        self.assertEqual(finding['paths'], [str(closed)])
        self.assertTrue(finding['next'].startswith(SANDBOX_WORDS))
        # the workspace's own record closed too: commands say so, and the doctor still checks the rest
        deny(ws.manifest_file)
        code, answer = mapmaker('server', 'status', '--workspace', ws.root, '--json')
        self.assertEqual((code, answer['data'].get('code')), (4, 'unreadable'))
        self.assertIn('may read and write', answer['next'])
        code, answer = mapmaker('doctor', '--no-browser', '--workspace', ws.root, '--json')
        self.assertEqual(code, 1)
        found = {f['code']: f for f in answer['findings']}
        self.assertEqual(found['record']['level'], 'error')
        self.assertIn('may not read', found['record']['message'])
        self.assertEqual(sorted(found['unreadable']['paths']), sorted([str(closed), str(ws.manifest_file)]))
        self.assertIn('loopback', found)
        self.assertIn('game', found)


if __name__ == '__main__':
    unittest.main()
