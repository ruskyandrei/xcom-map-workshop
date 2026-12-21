"""Timing accounting uses intervals, even when an observer delivers a task late."""
import sys
from pathlib import Path
import tempfile
from unittest.mock import Mock
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import perf_probe as probe


class ProbeTest(unittest.TestCase):
    def test_old_saved_file_is_measured_without_resaving(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'Existing.json'
            old = (b'{"id":"saved", "revision":17, "schemaVersion":8, "cleared":true,\r\n'
                   b'"source":{"map":"Map", "sha256":"original"}}\r\n')
            src.write_bytes(old)
            with self.assertRaises(ValueError):
                probe.project_fixture(src, Path(tmp), 'Other')
            path, expected = fixture = probe.project_fixture(src, Path(tmp), 'Map')
            self.assertEqual(path.read_bytes(), old)
            self.assertEqual(expected['schema'], 8)
            page = Mock()
            page.evaluate.return_value = dict(expected, reads=1, drafts=0, identities=['a'])
            rows = []
            result = probe.project_sample(page, fixture, rows)
            self.assertEqual(result['revision'], 17)
            self.assertEqual(rows, ['a'])
            self.assertNotIn('identities', result)
            for changed in [dict(reads=2), dict(drafts=1), dict(source='different'), dict(revision=18)]:
                page.evaluate.return_value = dict(expected, reads=1, drafts=0, identities=[]) | changed
                with self.assertRaises(AssertionError):
                    probe.project_sample(page, fixture)
            page.evaluate.return_value = dict(expected, reads=1, drafts=0, identities=[])
            path.write_bytes(old.rstrip())
            with self.assertRaisesRegex(AssertionError, 'file'):
                probe.project_sample(page, fixture)
            self.assertEqual(src.read_bytes(), old)

    def test_only_live_camera_roundoff_is_allowed(self):
        a = dict(roots=3, shown=2, deleted=0, state='key', visible='digest', carried={}, dirty=False,
                 view=[[20000, 0, 2], [0, 1, 0]])
        b = dict(a, view=[[20000, 2.3e-13, 2], [0, 1, -1e-9]])
        probe.compare_project_samples(a, b, [], [])
        self.assertEqual(b['view delta'], [[0, 2.3e-13, 0], [0, 0, -1e-9]])
        for key, value in dict(roots=4, deleted=1, state='different', carried={'added': 1}, dirty=True,
                               view=[[20000.00000001, 0, 2], [0, 1, 0]]).items():
            with self.assertRaisesRegex(AssertionError, 'Project ' + key):
                probe.compare_project_samples(a, dict(b, **{key: value}), [], [])
        for bad in [None, [], [[1, 2], [1, 2, 3]], [[1, 2, 3], [1, float('nan'), 3]]]:
            with self.assertRaisesRegex(AssertionError, 'finite'):
                probe.compare_project_samples(a, dict(a, view=bad), [], [])
        for rows, expected in [(['b', 'a'], 'Sorted equal'), (['a', 'c'], 'Sorted 1 changed'),
                               (['a'], 'Sorted 1 changed')]:
            with self.assertRaisesRegex(AssertionError, 'Project visible.*Ordered .*' + expected):
                probe.compare_project_samples(a, dict(b, visible='changed'), ['a', 'b'], rows)

    def test_delayed(self):
        task = dict(start=8, end=32)
        report = probe.attribute([task], [dict(start=3, end=12, label='open'),
                                         dict(start=12, end=30, label='pick'),
                                         dict(start=32, end=65, label='save')], [dict(start=20, end=25)])
        self.assertEqual(report, [dict(ms=24, during=['open', 'pick'], overlay=True)])

    def test_timeout(self):
        self.assertFalse(probe.summary(dict(wanted=2, visibility='visible',
                                            frames=[dict(start=2, end=6, before=1, worlds=1, shadow=False, calls=9)]))['complete'])

    def test_missing(self):
        stats = probe.summary(dict(wanted=5, visibility='hidden', frames=[]))
        self.assertIsNone(stats['gap'])
        self.assertIsNone(stats['callback'])
        self.assertEqual(stats['samples'], 0)
