"""`mapmaker doctor` (workspace_doctor.py, page_runner.probe): each cause it tells apart, from the evidence it has (no
game, the browser driver missing or not starting, no working browser, a page or WebGL2 failing, this
computer's address blocked, workspace files this session can't read or write), the sandbox named first where it
could be the cause, and files one run writes read by a later run in a process of its own. On a scratch computer; no
game install is read, no sandbox or browser setting is changed."""
import tempfile
from types import SimpleNamespace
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
import browser_choice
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
        result = workspace_doctor.doctor(ws, browser=lambda: dict(ok=False, code='no-browser-installed', detail='no supported browser'),
                                         server=lambda w: dict(state='stopped', detail='no test server'))
        found = {code: f['level'] for code, f in codes(result).items()}
        self.assertEqual(found.get('no-game'), 'error')
        self.assertEqual(found.get('skill-outdated'), 'warning')
        self.assertEqual(found.get('no-browser-installed'), 'warning')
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
        certain = {'no-driver': 'install the editor again', 'no-browser-installed': 'choose a browser'}
        uncertain = ('driver-failed', 'no-browser', 'page-failed', 'no-webgl2')
        for code in list(certain) + list(uncertain):
            probe = dict(ok=False, code=code, detail='seen: %s' % code, next=certain.get(code))
            result = workspace_doctor.doctor(ws, browser=lambda: probe)
            finding = codes(result)[code]
            self.assertEqual(finding['level'], 'warning', code)
            self.assertIn('seen: %s' % code, finding['message'])
            self.assertIn('review --no-pictures', finding['message'])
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

    @unittest.skipUnless(os.name == 'nt', 'the build queue\'s byte lock is Windows\'s (elsewhere flock, which a read passes)')
    def test_the_build_queue_lock_its_own_server_holds_is_not_unreadable(self):
        # (KB-205, F-983) a running test server holds <builds>/.work/build-queue.lock with a byte lock: the file opens,
        # and reading its first byte fails with errno 13 and no winerror; the doctor named it unreadable and pointed at
        # the sandbox. Read past the locked byte, it reads. The same for a variant's publication lock and the asset
        # store's, a lock taken in this process or in another (the server's own)
        import publication
        ws = self.workspace()
        paths = [Path(ws.builds) / '.work' / 'build-queue.lock', publication.lock_path(ws.builds, 'Yard'),
                 Path(ws.state) / 'store.lock']
        locks = [publication.FileLock(path) for path in paths]
        try:
            self.assertTrue(all(lock.acquire() for lock in locks))
            with open(paths[0], 'rb') as stream:            # (what the doctor met)
                with self.assertRaises(PermissionError) as met:
                    stream.read(1)
            self.assertEqual((met.exception.errno, getattr(met.exception, 'winerror', None)), (13, None))
            found = workspace_doctor.file_access(ws)
        finally:
            for lock in locks:
                lock.release()
        self.assertEqual(found['unreadable'], [])
        self.assertEqual(codes(workspace_doctor.doctor(ws, files=lambda w: found)).get('files', {}).get('level'), 'note')
        # (held by another process, as the workspace's server holds it)
        script = ('import sys; sys.path.insert(0, sys.argv[1]); import publication; '
                  'lock = publication.FileLock(sys.argv[2]); print(lock.acquire(), flush=True); sys.stdin.read()')
        holder = subprocess.Popen([sys.executable, '-B', '-c', script, str(fx.HERE.parents[1] / 'viewer'), str(paths[0])],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(holder.stdout.readline().strip(), 'True')
            found = workspace_doctor.file_access(ws)
        finally:
            holder.stdin.close()
            holder.wait(timeout=30)
        self.assertEqual(found['unreadable'], [])

    def test_a_file_no_byte_of_which_reads_is_still_named(self):
        # (F-983, the other way) a read refused with errno 13 at its first byte and past it too, or refused another way,
        # is this session's: named unreadable, as a file it may not open is
        ws = self.workspace()
        locked, broken = Path(ws.maps) / 'locked.bin', Path(ws.maps) / 'broken.bin'
        for path in (locked, broken):
            path.write_bytes(b'xy')

        class Refusing:
            def __init__(self, error):
                self.error = error
            def __enter__(self):
                return self
            def __exit__(self, *exc):
                return False
            def read(self, n):
                raise self.error
            def seek(self, at):
                return at

        def opener(path, mode):
            if Path(path) == locked:
                return Refusing(PermissionError(13, 'Permission denied'))
            if Path(path) == broken:
                return Refusing(OSError(5, 'Input/output error'))
            return open(path, mode)
        found = workspace_doctor.file_access(ws, opener=opener)
        self.assertEqual(sorted(path for path, _ in found['unreadable']), sorted([str(locked), str(broken)]))

    def test_a_look_cut_short_says_so(self):
        ws = self.workspace()
        found = workspace_doctor.file_access(ws, limit=3)
        self.assertEqual((found['checked'], found['complete']), (3, False))
        result = workspace_doctor.doctor(ws, files=lambda w: found)
        self.assertIn('stopped looking after 3 files', codes(result)['files']['message'])


class FakeDriver:
    """Record each launch, page check and cleanup without depending on installed browsers."""

    def __init__(self, start=None, outcomes=()):
        self.calls, self.closed = [], []
        owner = self
        results = iter(outcomes)

        class Engine:
            def __init__(self, name):
                self.name = name
                self.executable_path = 'missing'

            def launch(self, *, executable_path, headless):
                owner.calls.append((self.name, Path(executable_path), headless))
                outcome = next(results, 'ok')
                if outcome == 'launch':
                    raise RuntimeError('browser closed unexpectedly')

                def page():
                    if outcome == 'page':
                        raise RuntimeError('target crashed')
                    return SimpleNamespace(evaluate=lambda script: outcome != 'webgl')

                context = SimpleNamespace(new_page=page, close=lambda: owner.closed.append('context'))
                return SimpleNamespace(version='140', new_context=lambda: context,
                                       close=lambda: owner.closed.append('browser'))

        self.pw = SimpleNamespace(**{name: Engine(name) for name in ('chromium', 'firefox', 'webkit')})

        class Manager:
            def __enter__(self):
                if start: raise start
                return owner.pw

            def __exit__(self, *exc): owner.closed.append('driver')
        self.factory = Manager


class Probe(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = {'ProgramFiles': str(self.root)}
        self.edge = self.root / 'Microsoft/Edge/Application/msedge.exe'
        self.chrome = self.root / 'Google/Chrome/Application/chrome.exe'
        self.brave = self.root / 'BraveSoftware/Brave-Browser/Application/brave.exe'
        self.chromium = self.root / 'Chromium/Application/chrome.exe'

    def install(self, *paths):
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def probe(self, fake, env=None):
        with mock.patch.object(page_runner, 'driver', return_value=fake.factory), \
                mock.patch.object(browser_choice.os, 'environ', self.env if env is None else env):
            return page_runner.probe()

    def test_local_page_requires_the_browser_to_reach_it(self):
        from urllib.request import urlopen
        def local(url, timeout):
            with urlopen(url, timeout=timeout / 1000) as response:
                value = response.read().decode()
            return SimpleNamespace(text=lambda: value)
        browser = SimpleNamespace(new_page=lambda: SimpleNamespace(goto=local))
        page_runner.browser_loopback(browser)
        with self.assertRaises(Stop) as fail:
            page_runner.browser_loopback(SimpleNamespace(new_page=lambda: None))
        self.assertEqual(fail.exception.code, 'browser-loopback')

    def test_each_cause_has_its_code(self):
        with mock.patch.object(page_runner, 'driver', side_effect=Stop(UNAVAILABLE, 'missing', code='no-driver')):
            self.assertEqual(page_runner.probe()['code'], 'no-driver')
        said = self.probe(FakeDriver(start=RuntimeError('spawn EPERM')))
        self.assertEqual((said['code'], said['ok']), ('driver-failed', False))
        self.assertIn('spawn EPERM', said['detail'])
        self.assertEqual(self.probe(FakeDriver())['code'], 'no-browser-installed')
        self.install(self.edge)
        for outcome, code in [('launch', 'no-browser'), ('page', 'page-failed'), ('webgl', 'no-webgl2')]:
            fake = FakeDriver(outcomes=[outcome])
            said = self.probe(fake)
            self.assertEqual(said['code'], code)
            self.assertIn('msedge.exe', said['detail'])
            self.assertEqual(fake.closed, ['driver'] if outcome == 'launch' else ['browser', 'driver'])

    def test_automatic_order_skips_absent_and_closes_broken_browsers(self):
        self.install(self.edge, self.chrome, self.brave, self.chromium)
        fake = FakeDriver(outcomes=['launch', 'page', 'webgl', 'ok'])
        said = self.probe(fake, dict(self.env, LOCALAPPDATA=str(self.root)))
        self.assertTrue(said['ok'])
        self.assertEqual(said['name'], 'Chromium')
        self.assertEqual([f['code'] for f in said['attempts']], ['no-browser', 'page-failed', 'no-webgl2'])
        self.assertEqual(fake.calls, [('chromium', p, True) for p in (self.edge, self.chrome, self.brave, self.chromium)])
        self.assertEqual(fake.closed, ['browser', 'browser', 'context', 'browser', 'driver'])
        fake = FakeDriver()
        self.assertEqual(self.probe(fake)['name'], 'Edge')
        self.assertEqual(len(fake.calls), 1)

    def test_chrome_and_brave_with_no_edge_and_an_explicit_choice(self):
        self.install(self.chrome, self.brave)
        self.assertEqual(self.probe(FakeDriver(), {'PROGRAMFILES(X86)': str(self.root)})['name'], 'Chrome')
        self.assertEqual(self.probe(FakeDriver(), {'LOCALAPPDATA': str(self.root), 'XCOM_MAP_BROWSER': 'brAVe'})['name'], 'Brave')
        fake = FakeDriver(outcomes=['launch'])
        said = self.probe(fake, dict(self.env, XCOM_MAP_BROWSER='chrome'))
        self.assertEqual(said['code'], 'no-browser')
        self.assertEqual(len(fake.calls), 1)

    def test_custom_absolute_path_and_invalid_override(self):
        self.install(self.edge)
        portable = self.root / 'other browser' / 'browse.exe'
        self.install(portable)
        self.assertEqual(self.probe(FakeDriver(), {'XCOM_MAP_BROWSER': str(portable)})['path'], str(portable))
        for path in ('browser.exe', 'chrome', str(self.root / 'missing.exe'), str(self.root)):
            fake = FakeDriver()
            self.assertEqual(self.probe(fake, dict(self.env, XCOM_MAP_BROWSER=path))['code'], 'browser-choice')
            self.assertFalse(fake.calls)

    def test_locally_available_playwright_engines(self):
        for engine in ('chromium', 'firefox', 'webkit'):
            fake = FakeDriver()
            path = self.root / engine / 'browser.exe'
            self.install(path)
            getattr(fake.pw, engine).executable_path = str(path)
            self.assertEqual(self.probe(fake)['engine'], engine)
            self.assertEqual(fake.calls, [(engine, path, True)])

    def test_session_launcher_uses_the_same_fallback_and_keeps_the_test_server_boundary(self):
        self.install(self.chrome, self.brave)
        fake = FakeDriver(outcomes=['webgl', 'ok'])
        with mock.patch.object(browser_choice.os, 'environ', self.env):
            browser = browser_choice.launch(fake.pw)
        self.assertEqual([c[1] for c in fake.calls], [self.chrome, self.brave])
        browser.close()
        self.assertEqual(fake.closed, ['browser', 'context', 'browser'])
        with self.assertRaises(Stop):
            page_runner.PageSession(SimpleNamespace(base=page_runner.MAIN))


class Sessions(fx.Computer):
    """Runs in processes of their own, as one session and then a later one run the command."""

    def test_upgrade_to_optional_map_review_from_a_making_only_workspace(self):
        ws = self.workspace()
        old = ws.load()
        old.pop('reviewSkill')
        for home in workspace.REVIEW_HOMES:
            shutil.rmtree(ws.root / home)
            old['managed'] = {k: v for k, v in old['managed'].items() if not k.startswith(home + '/')}
        ws.manifest_file.write_bytes(json.dumps(old).encode())
        (ws.root / 'LESSONS.md').write_bytes(b'local lesson')
        (ws.maps / 'yard').mkdir()
        (ws.maps / 'yard' / 'brief.md').write_bytes(b'keep my yard')
        code, doctor = mapmaker('doctor', '--no-browser', '--workspace', ws.root, '--json')
        self.assertEqual(code, 0, doctor)
        self.assertIn('skill-outdated', {f['code'] for f in doctor['findings']})
        args = ('skill', 'update', '--workspace', ws.root, '--json')
        code, preview = mapmaker(*args)
        self.assertEqual(code, 0, preview)
        self.assertEqual(preview['data']['actions']['add'], 2 * len(workspace.skill_files(workspace.REVIEW_SKILL)))
        self.assertEqual(ws.load(), old)
        self.assertFalse(any((ws.root / home).exists() for home in workspace.REVIEW_HOMES))
        code, applied = mapmaker(*args, '--apply')
        self.assertEqual(code, 0, applied)
        for home in workspace.REVIEW_HOMES:
            self.assertEqual(workspace.skill_files(ws.root / home), workspace.skill_files(workspace.REVIEW_SKILL))
        self.assertEqual(ws.load()['skill'], old['skill'])
        self.assertEqual(ws.load()['reviewSkill'], preview['data']['reviewSkill'])
        self.assertEqual((ws.root / 'LESSONS.md').read_bytes(), b'local lesson')
        self.assertEqual((ws.maps / 'yard' / 'brief.md').read_bytes(), b'keep my yard')
        self.assertEqual(mapmaker(*args)[1]['summary'], 'Nothing to update.')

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
