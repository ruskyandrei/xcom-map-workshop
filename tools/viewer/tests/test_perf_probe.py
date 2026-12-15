"""Timing accounting uses intervals, even when an observer delivers a task late."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import perf_probe as probe


class ProbeTest(unittest.TestCase):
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
