"""The editor's phase clock, progress stream and retained reports, without a game install."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_timing as bt  # noqa: E402
import profile_build  # noqa: E402


class BuildTiming(unittest.TestCase):
    def test_report_reader_supports_embedded_edits_and_shared_edits(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            (work / 'lit').mkdir()
            file = work / 'lit' / 'map.relight.json'
            old = dict(edit={'top': 1}, components=[dict(delta=dict(edit={'local': 1}))])
            file.write_text(json.dumps(old))
            self.assertEqual(profile_build.load(work)[1], old)
            data = dict(reportVersion=2, edit={'shared': [2]}, components=[dict(delta={'texelsChanged': 3}),
                        dict(delta=None), dict(delta={'texelsChanged': 0})])
            file.write_text(json.dumps(data))
            record = profile_build.load(work)[1]
            self.assertIs(record['components'][0]['delta']['edit'], record['edit'])
            self.assertIs(record['components'][2]['delta']['edit'], record['edit'])
            self.assertIsNone(record['components'][1]['delta'])
            self.assertEqual(json.loads(file.read_bytes()), data)

    def test_non_overlapping_sections_and_bounded_progress(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), patch.object(bt.time, 'perf_counter', return_value=0.) as now:
            with bt.recording('native'):
                bt.phase('floor')
                bt.progress('Checking floors', 0, 42)
                now.return_value = .1
                bt.progress('Checking floors', 1, 42)
                with bt.measure('world'):
                    now.return_value = .6
                    bt.progress('Checking floors', 40, 42)
                bt.progress('Checking floors', 42, 42)
                bt.count('floors', 42)
                now.return_value = 1.
            bt.progress('outside the CLI')
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[:-1], ['progress: Checking floors %s/42' % n for n in (0, 40, 42)])
        rec = json.loads(lines[-1].removeprefix('build-timing: '))
        self.assertTrue(rec['complete'])
        self.assertEqual(rec['counts'], {'floors': 42})
        self.assertEqual(rec['wall'], 1.)
        self.assertEqual({k: t['wall'] for k, t in rec['phases'].items()}, dict(other=0, floor=.5, world=.5))

    def test_interrupted_retry_visible_without_large_files(self):
        out = io.StringIO()
        with self.assertRaises(ValueError), contextlib.redirect_stdout(out), bt.recording('native'):
            bt.phase('floor')
            raise ValueError('interrupted')
        rec = json.loads(out.getvalue().removeprefix('build-timing: '))
        self.assertFalse(rec['complete'])
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            work = root / '.work' / 'demo'
            (work / 'logs').mkdir(parents=True)
            (work / 'lit').mkdir()
            (work / 'lit' / 'demo.relight.json').write_bytes(b'{')
            details = dict(version=1, attempts=[dict(tools=[rec], exitCode=1), dict(tools=[], exitCode=0)],
                           quick=True, seconds=5, stages=dict(light=4), buildId='demo')
            (work / 'logs' / 'build-timing.json').write_bytes(json.dumps(details).encode())
            package = root / 'demo'
            package.mkdir()
            (package / 'manifest.json').write_bytes(json.dumps(dict(buildId='demo', quick=True, seconds=5,
                                                                      work='<builds>/.work/demo')).encode())
            for path in (work, package, package / 'manifest.json'):
                report = '\n'.join(profile_build.lines(*profile_build.load(path)))
                self.assertIn('quick build, 5 s', report)
                self.assertIn('native interrupted', report)
                self.assertIn('attempt 2, exit 0', report)
                self.assertIn('floor', report)
