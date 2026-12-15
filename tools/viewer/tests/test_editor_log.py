"""The editor log (editor_log.py): a session's file, written whole from several threads, with no folder of this
computer in it; the older sessions tidied; the cap; the requests written or counted by the rules; the page's posts;
what the server prints copied in; the routes; and the reader."""
from functools import partial
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import editor_log  # noqa: E402
from editor_log import Log  # noqa: E402
from projects import ProjectStore  # noqa: E402


PROFILE = '\\'.join(('C:', 'Users', 'Someone'))       # a user's folder the scrubber was not told of


def lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines()]


class Writing(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name) / 'logs'
        self.projects = Path(self.temp.name) / 'My Projects'

    def log(self, **options):
        log = Log(self.folder, dict(projects=self.projects), **options)
        self.addCleanup(log.close)
        return log

    def test_each_event_is_a_line_with_its_time_source_and_kind_and_no_folder_of_the_computer(self):
        log = self.log()
        log.write('job', job='export', map='URB_Bar', folder=str(self.projects / 'Bar remix.json'))
        profile = PROFILE      # (made of parts: the repository holds no folder of one computer)
        log.write('error', words=f'not read: {profile}\\Documents\\x.upk', stack='D:\\Games\\XCom\\a.py line 3')
        log.flush()
        first, second = lines(log.path)
        self.assertEqual((first['src'], first['kind'], first['job'], first['map']), ('server', 'job', 'export', 'URB_Bar'))
        self.assertEqual(first['folder'], str(Path('<projects>') / 'Bar remix.json'))
        self.assertTrue(first['t'][:4].isdigit() and isinstance(first['ms'], int))
        text = log.path.read_text(encoding='utf-8')
        for leak in ('Someone', 'D:\\\\Games', str(self.projects).replace('\\', '\\\\')):
            self.assertNotIn(leak, text)
        self.assertEqual(second['words'], 'not read: <folder>')      # a folder it was not told of, whole
        self.assertTrue(log.path.name.startswith('editor-') and log.path.suffix == '.jsonl')

    def test_lines_from_many_threads_are_never_mixed(self):
        log = self.log()
        def many(n):
            for k in range(200): log.write('console', stream='out', words=f'thread {n} line {k} ' + 'x' * 50)
        threads = [threading.Thread(target=many, args=(n,)) for n in range(8)]
        for t in threads: t.start()
        for t in threads: t.join()
        log.flush()
        self.assertEqual(len(lines(log.path)), 1600)

    def test_the_older_sessions_are_kept_to_a_count_an_age_and_a_size(self):
        self.folder.mkdir(parents=True)
        old = []
        for k in range(25):
            path = self.folder / f'editor-2026010{k // 10}-1200{k % 10:02d}.jsonl'
            path.write_text('{}\n' * 10, encoding='utf-8')
            old.append(path)
        os.utime(old[-1], (time.time() - 40 * 86400,) * 2)       # the newest-named one is 40 days old
        (self.folder / 'notes.txt').write_text('kept', encoding='utf-8')
        log = self.log(keep=5)
        left = sorted(p.name for p in self.folder.glob('editor-*.jsonl'))
        self.assertEqual(len(left), 5)                           # this session and the four newest of the rest
        self.assertIn(log.path.name, left)
        self.assertNotIn(old[-1].name, left)                     # too old, though newest by name
        self.assertTrue((self.folder / 'notes.txt').is_file())  # nothing but the logs is touched
        log.close()
        big = self.folder / 'editor-20260201-120000.jsonl'
        big.write_bytes(b'x' * 5000)
        Log(self.folder, total=4000).close()
        self.assertFalse(big.exists())

    def test_past_the_cap_only_errors_jobs_and_marks_are_written(self):
        log = self.log(cap=2000)
        for k in range(40): log.write('console', stream='out', words=f'line {k}')
        log.write('error', words='still written')
        log.write('console', stream='out', words='not written')
        log.flush()
        kinds = [e['kind'] for e in lines(log.path)]
        self.assertEqual(kinds.count('capped'), 1)
        self.assertEqual(kinds[-1], 'error')
        self.assertTrue(log.status()['capped'])

    def test_a_request_is_written_when_it_changed_something_failed_or_was_slow_else_counted(self):
        log = self.log()
        log.request('GET', '/build-queue.json?x=1', 200, 12)
        log.request('GET', '/cache/URB_Bar/mesh-1.glb', 200, 3, 100)
        log.request('POST', '/projects/abc/build', 202, 40, error=None)
        log.request('GET', '/maps.json', 200, 900)
        log.request('GET', '/projects/abc/project.json', 404, 2, error='No such project.')
        log.request('POST', '/log', 200, 5)
        log.flush()
        events = lines(log.path)
        written = [(e['method'], e['route'], e['status']) for e in events if e['kind'] == 'request']
        self.assertEqual(written, [('POST', '/projects/abc/build', 202), ('GET', '/maps.json', 200),
                                   ('GET', '/projects/abc/project.json', 404)])
        self.assertEqual([e.get('error') for e in events if e['kind'] == 'request'][-1], 'No such project.')
        summary = [e for e in events if e['kind'] == 'requests'][-1]
        self.assertEqual(summary['routes'], {'GET /build-queue.json': dict(n=1, ms=12), 'GET /cache': dict(n=1, ms=3)})
        log.set_detailed(True)
        log.request('GET', '/cache/URB_Bar/mesh-2.glb', 200, 3)
        log.flush()
        self.assertEqual(lines(log.path)[-1]['route'], '/cache/URB_Bar/mesh-2.glb')

    def test_the_counted_reads_are_grouped_by_their_first_part_and_the_pages_files_by_kind(self):
        group = editor_log.route_group
        self.assertEqual([group('GET', p) for p in ('/cache/URB_Bar/mesh-1.glb', '/maps.json?x=1', '/app.js', '/style.css', '/')],
                         ['GET /cache', 'GET /maps.json', 'GET /*.js', 'GET /*.css', 'GET /'])

    def test_the_pages_events_are_written_with_its_time_and_tab_and_others_dropped(self):
        log = self.log()
        at = round(time.time() * 1000) - 5000
        answer = log.page(dict(tab='a1b2', events=[
            dict(kind='edit', at=at, step='Delete 3 pieces', size=3, src='server', ms=-1),
            dict(kind='session', at=at),                                            # not the page's to write
            dict(kind='error', at=at, words='x' * 20000, stack=f'at f ({PROFILE}\\a.js:1)'),
            'not an event']))
        self.assertEqual(answer, dict(written=2, dropped=2))
        edit, error = lines(log.path)
        self.assertEqual((edit['src'], edit['tab'], edit['kind'], edit['step'], edit['size']), ('page', 'a1b2', 'edit', 'Delete 3 pieces', 3))
        self.assertLess(abs(edit['ms'] - (at / 1000 - log.wall) * 1000), 2)
        self.assertLess(len(error['words']), 8100)
        self.assertNotIn('Someone', error['stack'])
        with self.assertRaises(ValueError): log.page(dict(events=[dict(kind='edit')] * (editor_log.PAGE_EVENTS + 1)))
        with self.assertRaises(ValueError): log.page([])

    def test_what_the_server_prints_is_copied_into_the_log(self):
        raw = io.StringIO()
        editor_log.LOG = self.log()
        self.addCleanup(setattr, editor_log, 'LOG', None)
        tee = editor_log.Tee(raw, 'err')
        tee.write('Old exports: 2 removed\nhalf a ')
        tee.write('line\n')
        tee.write('\n')
        editor_log.LOG.flush()
        self.assertEqual(raw.getvalue(), 'Old exports: 2 removed\nhalf a line\n\n')
        self.assertEqual([(e['stream'], e['words']) for e in lines(editor_log.LOG.path)],
                         [('err', 'Old exports: 2 removed'), ('err', 'half a line')])

    def test_the_modules_functions_do_nothing_without_a_log_and_start_and_stop_put_things_back(self):
        editor_log.write('job', job='export')
        editor_log.request('GET', '/x', 200, 1)
        before = (sys.stdout, sys.stderr, threading.excepthook)
        log = editor_log.start(self.folder, dict(projects=self.projects), port=8790, main=False)
        try:
            self.assertIsInstance(sys.stderr, editor_log.Tee)
            failing = threading.Thread(target=lambda: 1 / 0, name='a-follower')
            failing.start()
            failing.join()
            print('a printed line')
        finally:
            editor_log.stop()
        self.assertEqual((sys.stdout, sys.stderr, threading.excepthook), before)
        self.assertIsNone(editor_log.LOG)
        events = lines(log.path)
        session = events[0]
        self.assertEqual((session['kind'], session['logVersion'], session['port'], session['main']), ('session', 1, 8790, False))
        for key in ('version', 'python', 'os', 'cpus'): self.assertIn(key, session)
        failed = next(e for e in events if e['kind'] == 'error')
        self.assertEqual((failed['where'], failed['thread']), ('thread', 'a-follower'))
        self.assertIn('ZeroDivisionError', failed['stack'])
        self.assertIn('a printed line', [e.get('words') for e in events])


class Routes(unittest.TestCase):
    """POST /log, GET /log.json and POST /log/detail, and what the server writes of its requests and failures."""

    def setUp(self):
        from catalogue import load_catalogue
        from viewer import Handler, LocalServer
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name) / 'cache' / 'URB_Bar' / 'current'
        root.mkdir(parents=True)
        (root / 'scene.json').write_text(json.dumps(dict(schemaVersion=1, exporterVersion=11, name='URB_Bar', scope='map')),
                                         encoding='utf8', newline='\n')
        self.log = editor_log.start(Path(self.temp.name) / 'logs', {})
        self.addCleanup(editor_log.stop)

        class Store(ProjectStore):
            def list(self): raise RuntimeError('the disk is on fire')
        server = LocalServer(('127.0.0.1', 0), partial(Handler, catalogue=load_catalogue(Path(self.temp.name) / 'cache'), projects=Store(self.temp.name)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def stop():
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        self.addCleanup(stop)
        self.base = f'http://127.0.0.1:{server.server_port}'

    def call(self, method, path, body=None, headers=None):
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
        request = Request(self.base + path, data=data, method=method,
                          headers={'Content-Type': 'application/json', **(headers or {})})
        try:
            with urlopen(request, timeout=10) as response: return response.status, json.loads(response.read() or b'null')
        except HTTPError as error:
            return error.code, json.loads(error.read() or b'null')

    def test_the_page_posts_its_events_and_switches_record_in_detail(self):
        status, body = self.call('POST', '/log', dict(tab='t1', events=[dict(kind='open', at=time.time() * 1000, what='map', took=1200)]))
        self.assertEqual((status, body), (200, dict(written=1, dropped=0)))
        self.assertEqual(self.call('POST', '/log', dict(events='no'))[0], 400)
        # the tab's last events, sent as it closes (sendBeacon, as plain text)
        self.assertEqual(self.call('POST', '/log', dict(tab='t1', events=[dict(kind='notice', words='closing')]),
                                   {'Content-Type': 'text/plain;charset=UTF-8'})[1], dict(written=1, dropped=0))
        self.assertEqual(self.call('POST', '/log', dict(events=[]), {'Content-Type': 'image/png'})[0], 415)
        self.assertEqual(self.call('POST', '/log', b'x' * (editor_log.PAGE_BYTES + 1))[0], 413)
        self.assertEqual(self.call('POST', '/log', dict(events=[]), {'Origin': 'http://evil.example'})[0], 403)
        status, body = self.call('GET', '/log.json')
        self.assertEqual((status, body['on'], body['detailed'], body['file']), (200, True, False, self.log.path.name))
        self.assertTrue(self.call('POST', '/log/detail', dict(on=True))[1]['detailed'])
        self.assertEqual(self.call('POST', '/log/detail', dict(on='yes'))[0], 400)
        self.log.flush()
        events = lines(self.log.path)
        self.assertEqual([(e['src'], e['tab'], e['what']) for e in events if e['kind'] == 'open'], [('page', 't1', 'map')])
        self.assertEqual([e['on'] for e in events if e['kind'] == 'detail'], [True])
        # a refused post is written; the page's own posts are not
        self.assertIn(('POST', '/log', 400), [(e['method'], e['route'], e['status']) for e in events if e['kind'] == 'request'])
        self.assertNotIn(('POST', '/log', 200), [(e['method'], e['route'], e['status']) for e in events if e['kind'] == 'request'])

    def test_a_failing_route_writes_its_traceback(self):
        self.assertEqual(self.call('GET', '/projects.json')[0], 500)
        # the server's thread writes the request's line after the answer has gone: wait for it (up to 5 s), never
        # read the log before it is there
        deadline = time.monotonic() + 5
        while True:
            self.log.flush()
            events = lines(self.log.path)
            if any(e['kind'] == 'request' for e in events) or time.monotonic() > deadline: break
            time.sleep(0.02)
        failed = next(e for e in events if e['kind'] == 'error')
        self.assertEqual((failed['where'], failed['route'], failed['words']), ('server', 'GET /projects.json', 'the disk is on fire'))
        self.assertIn('RuntimeError', failed['stack'])
        refused = next(e for e in events if e['kind'] == 'request')
        self.assertEqual((refused['route'], refused['status']), ('/projects.json', 500))
        self.assertIn('the disk is on fire', refused['error'])
        self.assertFalse(any(e['kind'] == 'console' and 'Traceback' in e['words'] for e in events))   # written once


class Reading(unittest.TestCase):
    def test_the_reader_names_the_system_the_errors_with_what_led_to_them_and_the_slowest_steps(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        log = Log(Path(temp.name))
        log.write('session', version='0.8.2', os='Windows-11')
        log.write('page', 'page', gpu='A graphics card')
        log.write('edit', 'page', step='Paste 40 pieces', size=40)
        log.write('slow', 'page', step='Pasting', took=4200)
        log.write('freeze', 'page', took=900, during='Pasting')
        log.write('error', 'page', words='x is undefined', stack='at paste (clipboard.js:12)')
        log.write('job', job='build', state='built', seconds=12.5)
        log.close()
        said = '\n'.join(editor_log.summary(editor_log.read_source(log.path)))
        for text in ('A graphics card', 'x is undefined', 'clipboard.js:12', 'before: ', 'Paste 40 pieces', 'Slowest:', '12.5 s', '4.2 s'):
            self.assertIn(text, said)
        report = Path(temp.name) / 'bug-report.zip'
        with zipfile.ZipFile(report, 'w') as z:
            z.write(log.path, f'logs/{log.path.name}')
            z.writestr('what-happened.txt', 'It froze when I pasted.')
            z.writestr('report.json', json.dumps(dict(madeAt='2026-11-29T12:00:00', editorVersion='0.8.2', leftOut=['build/x.log'])))
        when = lines(log.path)[5]['t'][11:19]
        said = '\n'.join(editor_log.summary(editor_log.read_source(report), around=when))
        for text in ('It froze when I pasted.', 'left out: build/x.log', 'x is undefined', f'Around {when}:'):
            self.assertIn(text, said)


if __name__ == '__main__':
    unittest.main()
