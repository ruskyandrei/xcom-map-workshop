"""kit_family.py on a made-up family (kit_fixtures): wall boxes whose sides are whole tiles give the module 96, their
tops the wall top, a tube's plan and a vault's section their radii, small boxes stood a tile apart the details and
how plain the surfaces are, the materials' shares; the module rule alone; a plan picture."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

import kit_fixtures as fx
import kit_family  # noqa: E402  (kit_fixtures puts tools/shapes on the path)


def family_pieces():
    walls = [fx.moved(fx.box((192.0, 16.0, 256.0), name='WallA%d' % k), (192.0 * k, 0.0, 0.0), name='WallA%d' % k)
             for k in range(3)]
    walls.append(fx.moved(fx.box((288.0, 16.0, 256.0), name='WallB'), (0.0, 400.0, 0.0), name='WallB'))
    tube = fx.moved(fx.tube(radius=150.0, height=300.0, sides=48, name='Tank'), (800.0, 200.0, 0.0), name='Tank')
    vault = fx.moved(fx.vault(radius=200.0, length=576.0, name='Roof'), (300.0, 0.0, 256.0), name='Roof')
    vents = [fx.moved(fx.box((32.0, 8.0, 32.0), name='Vent'), (40.0 + 96.0 * k, -8.0, 100.0), name='Vent%d' % k)
             for k in range(5)]
    for v in vents:
        v.materials = {0: fx.TRIM}
    return walls + [tube, vault] + vents


class Family(unittest.TestCase):
    def test_a_family_s_numbers(self):
        out = kit_family.family(family_pieces())
        self.assertEqual(out['pieces'], 11)
        self.assertEqual(out['large'], 6)
        self.assertEqual(out['small'], 5)
        self.assertEqual(out['module']['module'], 96)
        self.assertEqual(out['heights']['wallTop'], 256)
        self.assertAlmostEqual(out['heights']['crest'], 456.0, places=1)
        radii = [c['radius'] for c in out['radii']['curves']]
        self.assertTrue(any(abs(r - 150) < 8 for r in radii), radii)        # the tank's plan
        self.assertTrue(any(abs(r - 200) < 10 for r in radii), radii)       # the roof's section
        vents = out['details'][0]
        self.assertEqual(vents['count'], 5)
        self.assertAlmostEqual(vents['apart'], 96.0, places=3)
        self.assertAlmostEqual(vents['height'], 116.0, places=3)
        self.assertGreater(out['detailEvery'], 0)
        shares = {m['material']: m['share'] for m in out['materials']}
        self.assertGreater(shares[fx.HULL], 0.9)
        self.assertIn(fx.TRIM, shares)

    def test_the_module_rule(self):
        module, share, shares = kit_family.module_of([192, 288, 96, 384, 100])
        self.assertEqual(module, 96)
        self.assertEqual(share, 1.0)                     # 100 is within 4 units of 96
        self.assertEqual(shares[32], 1.0)
        self.assertLess(shares[128], 0.6)
        self.assertEqual(kit_family.module_of([10, 20]), (None, 0.0, {}))

    def test_curve_radii_of_a_circle_and_a_square(self):
        t = np.linspace(0, 2 * np.pi, 97)[:-1]
        circle = np.column_stack([300 * np.cos(t), 300 * np.sin(t), np.zeros_like(t)])
        found = kit_family.curve_radii(circle, True)
        self.assertTrue(found)
        self.assertAlmostEqual(found[0]['radius'], 300.0, delta=6.0)
        square = [(0, 0, 0), (200, 0, 0), (200, 200, 0), (0, 200, 0)]
        self.assertEqual(kit_family.curve_radii(square, True), [])

    def test_the_plan_picture(self):
        pieces = family_pieces()
        out = kit_family.family(pieces)
        with tempfile.TemporaryDirectory() as d:
            path = kit_family.draw(out, pieces, Path(d) / 'kit.png')
            self.assertTrue(Path(path).exists())


if __name__ == '__main__':
    unittest.main()
