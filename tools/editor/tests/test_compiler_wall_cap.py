"""An integrated coping travels with its supporting wall, extending the solid's box but not its body."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import compiler
from editor_fixtures import codes, compiled, made, refused, warned


CAP = dict(height=12.25, overhang=5, start=2.5, end=6)


def request(cap, **changes):
    wall = dict(free=1, x0=0, x1=328, y0=-28, y1=28, z0=-16, z1=72, openings=[], seed=4, cap=cap)
    wall.update(changes)
    return dict(kind='fracWall', version=5, wall=wall)


class WallCap(unittest.TestCase):
    def copies(self, wall, yaw=0):
        record = dict(made(wall), rotation=[0, yaw, 0])
        before = deepcopy(record)
        spec, report = compiled([record])
        self.assertTrue(report['ok'], refused(report))
        self.assertNotIn('wall-coping', warned(report))
        self.assertEqual(record, before)
        return [c for c in compiler.native_split(spec)[1]['copies'] if c.get('generated')]

    def test_solid_ends_with_overhang_and_height(self):
        [copy] = self.copies(request(CAP))
        self.assertEqual(copy['generated'], dict(request(CAP), version=4))
        self.assertEqual(copy['box'], [5.5, 326, 567, 633, -16, 84.25])
        [turned] = self.copies(request(CAP), yaw=16384)
        self.assertEqual(turned['box'], [-33, 33, 605.5, 926, -16, 84.25])
        [level] = self.copies(request(dict(height=24)))
        self.assertEqual(level['box'], [8, 320, 572, 628, -16, 96])

    def test_split_wall_only_extends_at_the_outer_ends(self):
        copies = self.copies(request(CAP, x1=3500))
        self.assertGreater(len(copies), 1)
        boxes = sorted(c['box'] for c in copies)
        self.assertEqual((boxes[0][0], boxes[-1][1]), (5.5, 3498))
        for left, right in zip(boxes, boxes[1:]):
            self.assertEqual(left[1], right[0])
        for box in boxes:
            self.assertEqual(box[2:], [567, 633, -16, 84.25])

    def test_invalid_caps_are_refused_at_compile_time(self):
        for cap in (None, {}, dict(height=False), dict(height=0), dict(height=24.1), dict(CAP, overhang=-1),
                    dict(CAP, end=25), dict(CAP, start=float('nan')), dict(CAP, side=4)):
            _, report = compiled([made(request(cap))])
            self.assertIn('malformed', codes(report), cap)
        for invalid in (dict(kind='fracWall', version=1, wall=dict(x0=0, x1=192, seed=1, cap=CAP)),
                        dict(kind='fracSlab', version=4, slab=dict(free=1, x0=0, x1=96, y0=0, y1=96, z0=-6, z1=2, cap=CAP))):
            _, report = compiled([made(invalid)])
            self.assertIn('malformed', codes(report), invalid)
