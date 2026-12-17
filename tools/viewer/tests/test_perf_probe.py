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
            page.evaluate.return_value = dict(expected, reads=1, drafts=0)
            self.assertEqual(probe.project_sample(page, fixture)['revision'], 17)
            for changed in [dict(reads=2), dict(drafts=1), dict(source='different'), dict(revision=18)]:
                page.evaluate.return_value = dict(expected, reads=1, drafts=0) | changed
                with self.assertRaises(AssertionError):
                    probe.project_sample(page, fixture)
            page.evaluate.return_value = dict(expected, reads=1, drafts=0)
            path.write_bytes(old.rstrip())
            with self.assertRaisesRegex(AssertionError, 'file'):
                probe.project_sample(page, fixture)
            self.assertEqual(src.read_bytes(), old)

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
