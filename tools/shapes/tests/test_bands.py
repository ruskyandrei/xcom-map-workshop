"""The band measurer (bands.py) on made-up pieces: a wall of strips on two bands reads as bands along u with those
two bands, their world heights, repeats and which way up they lie; a band whose density dips is split; a vault laid
across its section tiles nothing and reads as bands along u; intervals across a whole number; band_at; the
catalogue's text and its picture. No game install is read."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

import kit_fixtures as fx
import bands  # noqa: E402  (kit_fixtures puts tools/shapes on the path)


def measured(piece, kit_name='test'):
    return bands.measure([(kit_name, piece)])


class Measure(unittest.TestCase):
    def test_a_wall_of_strips_reads_its_two_bands(self):
        rec = measured(fx.strips())[fx.HULL]
        self.assertEqual(rec['kind'], 'bands along u')
        self.assertEqual(rec['across'], 'v')
        self.assertEqual(len(rec['bands']), 2)
        low, high = rec['bands']
        self.assertAlmostEqual(low['at'][0], 0.10, delta=1 / 256)
        self.assertAlmostEqual(low['at'][1], 0.30, delta=1 / 256)
        self.assertAlmostEqual(high['at'][0], 0.55, delta=1 / 256)
        self.assertAlmostEqual(high['at'][1], 0.78, delta=1 / 256)
        # 100 units tall over 0.2 of the texture, 200 over 0.23
        self.assertAlmostEqual(low['worldHigh'], 100.0, delta=4.0)      # (its ends found to a 256th)
        self.assertAlmostEqual(high['worldHigh'], 200.0, delta=8.0)
        self.assertAlmostEqual(low['repeatAlong'], 300.0, delta=0.5)
        self.assertEqual(low['runs'], 'level')
        # v falls going up the wall (v1 at the bottom, v0 at the top)
        self.assertEqual(low['acrossUp'], -1)
        self.assertEqual(rec['acrossUp'], -1)
        self.assertAlmostEqual(low['share'] + high['share'], 1.0, places=2)
        self.assertGreater(high['share'], low['share'])
        self.assertEqual(rec['maps'], ['TestMap'])
        self.assertEqual(rec['kits'], {'test': rec['area']})

    def test_a_dip_splits_a_band(self):
        d = np.zeros(256)
        d[40:60] = 1.0
        d[60:64] = 0.05            # a dip under a third of the peaks either side
        d[64:90] = 1.0
        d = d / d.sum()
        runs = bands.band_runs(d)
        self.assertEqual(len(runs), 2)
        self.assertLessEqual(runs[0][1], 64)
        self.assertGreaterEqual(runs[1][0], 60)
        # without the dip one band
        d2 = np.zeros(256)
        d2[40:90] = 1.0
        self.assertEqual(bands.band_runs(d2 / d2.sum()), [(40, 90)])

    def test_a_vault_reads_as_strips_along_its_run(self):
        rec = measured(fx.vault())[fx.HULL]
        self.assertEqual(rec['kind'], 'bands along u')
        self.assertAlmostEqual(rec['repeatAlong'], 300.0, delta=1.0)
        self.assertAlmostEqual(rec['worldPerRepeat']['u'], 300.0, delta=1.0)

    def test_intervals_across_a_whole_number(self):
        out = bands.intervals(np.array([0.9, 2.1]), np.array([1.1, 2.2]))
        self.assertEqual([(round(a, 6), round(b, 6), k) for a, b, k in out],
                         [(0.9, 1.0, 0), (0.0, 0.1, 0), (0.1, 0.2, 1)])

    def test_band_at(self):
        rec = measured(fx.strips())[fx.HULL]
        self.assertEqual(bands.band_at(rec, 0.12, 0.28), 0)
        self.assertEqual(bands.band_at(rec, 1.6, 1.75), 1)      # (taken modulo 1)
        self.assertIsNone(bands.band_at(rec, 0.35, 0.5))


class Text(unittest.TestCase):
    def test_dump_is_sorted_lf_and_reads_back(self):
        recs = list(measured(fx.strips()).values())
        data = dict(about='x', measure=bands.MEASURE, built='<game>: test', materials=recs)
        text = bands.dump(data)
        self.assertNotIn('\r', text)
        self.assertTrue(text.endswith('}\n'))
        self.assertEqual(json.loads(text), json.loads(json.dumps(data)))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'bands.json'
            path.write_text(text, encoding='utf-8', newline='\n')
            self.assertEqual(set(bands.load(path)), {fx.HULL})
            self.assertEqual(bands.load(Path(d) / 'none.json'), {})

    def test_the_picture(self):
        rec = measured(fx.strips())[fx.HULL]
        with tempfile.TemporaryDirectory() as d:
            out = bands.draw(rec, Path(d) / 'b.png')
            self.assertTrue(Path(out).exists())
            from PIL import Image
            with Image.open(out) as im:
                self.assertEqual(im.size, (640 + 260, 640 + 40))


if __name__ == '__main__':
    unittest.main()
