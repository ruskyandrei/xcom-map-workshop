"""A thin cap resting on a made wall can survive its support (EXP-206)."""
from copy import deepcopy
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prefab_stage
from editor_fixtures import compiled, document, made, refused, scene


def wall(serial, at, yaw, height, length, half, bottom=0):
    w = dict(free=1, x0=0.0, x1=length, y0=-half, y1=half, z0=bottom, z1=height,
             tall='repeat', openings=[], seed=2)
    return dict(made(dict(kind='fracWall', version=5, wall=w), at=at, serial=serial), rotation=[0, yaw, 0])


def pair(yaw=0, length=328.0):
    return [wall(1, (0, 600, 4), yaw, 72.25, length, 28, bottom=-16),
            wall(2, (0, 600, 76.25), yaw, 12.5, length + 6, 33)]


class Coping(unittest.TestCase):
    def warnings(self, pieces):
        before = deepcopy(pieces)
        spec, report = compiled(pieces)
        self.assertTrue(spec and report['ok'] and not report['leftOut'], refused(report))
        self.assertEqual(pieces, before)
        return [w for w in report['warnings'] if w['code'] == 'wall-coping']

    def test_the_cap_is_named_once_also_when_cut_for_build(self):
        for yaw, length in ((16384, 328), (5943, 328.625), (0, 3500)):
            lower, cap = pair(yaw, length)
            [warning] = self.warnings([cap, lower])
            self.assertEqual(warning['entity'], cap['actor'])
            self.assertIn('own trims', warning['message'])
            self.assertIn('hang in the air', warning['message'])

    def test_the_cap_can_run_in_reverse(self):
        yaw = 5943
        lower, cap = pair(yaw)
        cap['rotation'][1] += 32768
        a = yaw * math.tau / 65536
        cap['location'] = [328 * math.cos(a), 600 + 328 * math.sin(a), 76.25]
        self.assertEqual(len(self.warnings([lower, cap])), 1)

    def test_no_warning_for_a_surviving_support_a_gap_or_a_full_wall(self):
        lower, cap = pair()
        self.assertFalse(self.warnings([dict(lower, durability='indestructible'), cap]))
        self.assertFalse(self.warnings([lower, dict(cap, location=[0, 600, 76.375])]))
        self.assertFalse(self.warnings([lower, dict(cap, location=[0, 600, 76.125])]))
        cap['generated']['wall']['z1'] = 128
        self.assertFalse(self.warnings([lower, cap]))

    def test_broad_boxes_cross_but_there_is_no_coping(self):
        lower, cap = pair(8192)
        self.assertFalse(self.warnings([lower, dict(cap, location=[-48, 648, 76.25])]))
        self.assertFalse(self.warnings([lower, dict(cap, rotation=[0, -8192, 0], location=[0, 820, 76.25])]))
        lower, cap = pair()
        self.assertFalse(self.warnings([lower, dict(cap, location=[300, 600, 76.25])]))
        self.assertFalse(self.warnings([lower, dict(cap, location=[0, 660, 76.25])]))

    def test_a_gap_can_take_the_contact_away(self):
        lower, cap = pair()
        lower['generated']['wall']['openings'] = [dict(x0=20, x1=308, z0=32, z1=72.25)]
        self.assertFalse(self.warnings([lower, cap]))
        lower['generated']['wall']['openings'][0]['z1'] = 70
        self.assertEqual(len(self.warnings([lower, cap])), 1)

    def test_prefab_stage_names_the_original_cap(self):
        pieces = pair(5943)
        project = document((), pieces, schemaVersion=2, stage=dict(grid=[36, 36, 18]))
        ids = dict(added={'Wall': pieces[0]['actor'], 'Cap': pieces[1]['actor']}, building={})
        exported = scene()
        exported['tileGrid'].update(size=[96, 96, 64], dimensions=[36, 36, 12])
        _, errors, issues = prefab_stage.compile_stage(project, exported, None, ids, {})
        self.assertFalse(errors, errors)
        [warning] = [i for i in issues if i['code'] == 'wall-coping']
        self.assertEqual(warning['actor'], 'Cap')
        self.assertIn('Cap is a separate cap', warning['message'])
