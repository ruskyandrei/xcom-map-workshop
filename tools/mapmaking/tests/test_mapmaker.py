"""The command itself (mapmaker.py, command_results.py): its parser, its answer in words and as JSON, and the
number it ends with for each outcome. On a scratch computer; no game install is read."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import mapmaking_fixtures as fx
from command_results import CONFLICT, EXIT, FAILED, UNAVAILABLE, Result, Stop
import mapmaker
import workspace


class Answers(unittest.TestCase):
    def test_statuses_and_their_numbers(self):
        self.assertEqual(EXIT, {'ok': 0, 'failed': 1, 'usage': 2, 'conflict': 3, 'unavailable': 4})
        r = Result('check project', 'yard')
        self.assertEqual((r.outcome(), r.exit_code()), ('ok', 0))
        r.warn('tight', 'a gap of 40 units'); r.judge('view', 'the landing\'s view'); r.skip('light', 'no baked build')
        self.assertEqual(r.exit_code(), 0)      # warnings, things to judge and skips do not fail a command
        r.error('overlap', 'two crates share a tile', where=[3, 4, 0])
        self.assertEqual((r.outcome(), r.exit_code()), ('failed', 1))
        self.assertEqual(Result('put').stop(CONFLICT, 'the project changed').exit_code(), 3)
        self.assertEqual(Result('new').stop(UNAVAILABLE, 'no browser').exit_code(), 4)
        with self.assertRaises(ValueError):
            Stop('ok', 'a stop is never ok')

    def test_json_is_one_versioned_object(self):
        r = Result('compile', 'yard')
        r.revision, r.run = 7, '20261214-1'
        r.error('missing-piece', 'a piece has no source', where='CrateA_copy3')
        r.keep(Path('runs/1/report.json'), 'compile report')
        r.next = 'mapmaker sources resolve yard'
        out = json.loads(r.as_json())
        self.assertEqual(out['mapmaker'], 1)
        self.assertEqual((out['command'], out['status'], out['target'], out['revision'], out['run']), ('compile', 'failed', 'yard', 7, '20261214-1'))
        self.assertEqual(out['counts'], {'error': 1})
        self.assertEqual(out['findings'][0], dict(level='error', code='missing-piece', message='a piece has no source', where='CrateA_copy3'))
        self.assertEqual(out['evidence'][0]['what'], 'compile report')
        self.assertEqual(out['next'], 'mapmaker sources resolve yard')
        self.assertEqual(len(r.as_json().splitlines()), 1)

    def test_words_keep_the_levels_apart(self):
        r = Result('check cover', 'yard')
        for n in range(15): r.warn('side', 'crate %d gives no cover to the east' % n)
        r.skip('breakables', 'no group to check')
        text = '\n'.join(r.lines())
        self.assertIn('check cover: ok (yard)', text)
        self.assertIn('Warnings (15):', text)
        self.assertIn('... and 3 more', text)
        self.assertIn('Skipped (1):', text)
        self.assertLess(text.index('Warnings'), text.index('Skipped'))

    def test_merging_keeps_a_stop(self):
        whole, part = Result('check'), Result('check cover').stop(UNAVAILABLE, 'no build', next='mapmaker build yard --quick')
        whole.merge(part)
        self.assertEqual((whole.outcome(), whole.next), (UNAVAILABLE, 'mapmaker build yard --quick'))


class CommandLine(fx.Computer):
    def run_main(self, *argv):
        out, real = io.StringIO(), sys.stdout
        sys.stdout = out
        try: code = mapmaker.main([str(a) for a in argv])
        finally: sys.stdout = real
        return code, out.getvalue()

    def test_init_then_doctor(self):
        folder = self.home / 'ws'
        code, text = self.run_main('init', folder, '--json')
        answer = json.loads(text)
        self.assertEqual((code, answer['status'], answer['command']), (0, 'ok', 'init'))
        self.assertTrue(workspace.Workspace(folder).exists())
        code, text = self.run_main('doctor', '--no-browser', '--workspace', folder)
        self.assertEqual(code, 0, text)
        self.assertIn('doctor: ok', text)
        # --json and --workspace are taken wherever on the line they come
        code, text = self.run_main('server', 'status', '--workspace', folder, '--json')
        self.assertEqual((code, json.loads(text)['data']['state']), (0, 'stopped'))

    def test_outside_a_workspace(self):
        code, text = self.run_main('doctor', '--no-browser', '--workspace', self.home / 'nowhere', '--json')
        answer = json.loads(text)
        self.assertEqual((code, answer['status'], answer['data']['code']), (4, 'unavailable', 'no-workspace'))
        self.assertIn('mapmaker init', answer['next'])

    def test_a_refused_init_is_a_conflict(self):
        (self.home / 'full').mkdir()
        (self.home / 'full' / 'x.txt').write_text('x', encoding='utf-8')
        code, text = self.run_main('init', self.home / 'full')
        self.assertEqual(code, 3)
        self.assertIn('CONFLICT', text)

    def test_a_fault_of_the_tool_is_never_a_clean_answer(self):
        def broken(args): raise RuntimeError('boom')
        real, mapmaker.run_doctor = mapmaker.run_doctor, broken
        err, real_err = io.StringIO(), sys.stderr
        sys.stderr = err
        try: code, text = self.run_main('doctor', '--json')
        finally: mapmaker.run_doctor, sys.stderr = real, real_err
        answer = json.loads(text)
        self.assertEqual((code, answer['status'], answer['data']['code']), (1, 'failed', 'internal'))
        self.assertIn('boom', err.getvalue())

    def test_wrong_usage_ends_with_2(self):
        err, real_err = io.StringIO(), sys.stderr
        sys.stderr = err
        try:
            with self.assertRaises(SystemExit) as raised:
                mapmaker.main(['no-such-command'])
        finally: sys.stderr = real_err
        self.assertEqual(raised.exception.code, 2)

    def test_every_command_has_help(self):
        ap = mapmaker.parser()

        def leaves(parser, prefix=()):
            for action in parser._actions:
                if hasattr(action, 'choices') and isinstance(action.choices, dict):
                    for name, sub in action.choices.items():
                        yield from leaves(sub, prefix + (name,))
                    return
            yield prefix, parser
        found = dict(leaves(ap))
        for name in (('init',), ('doctor',), ('skill', 'update'), ('server', 'start'), ('server', 'status'), ('server', 'stop')):
            self.assertIn(name, found)
        for name, sub in found.items():
            self.assertTrue(sub.description, name)
            self.assertIn('--json', sub.format_help(), name)

    @unittest.skipUnless(sys.platform == 'win32', 'the launcher is a Windows command file')
    def test_the_launcher_runs_from_another_folder_with_its_status(self):
        ws = self.workspace('yard work été')
        elsewhere = self.home / 'elsewhere'
        elsewhere.mkdir()
        run = lambda *args: subprocess.run(['cmd', '/c', str(ws.root / 'mapmaker.cmd'), *args], cwd=elsewhere, capture_output=True,  # noqa: E731
                                           env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        done = run('server', 'status', '--json')
        self.assertEqual(done.returncode, 0, done.stderr)
        answer = json.loads(done.stdout.decode('utf-8'))
        self.assertEqual(Path(answer['target']), ws.root)       # the workspace is the launcher's folder, not the caller's
        self.assertEqual(answer['data']['state'], 'stopped')
        self.assertEqual(run('no-such-command').returncode, 2)
        self.assertEqual(run('init', str(self.user / 'projects' / 'inside')).returncode, 2)


if __name__ == '__main__':
    unittest.main()
