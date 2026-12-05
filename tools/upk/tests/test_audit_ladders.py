"""The ladder census (audit_ladders.py; the invisible ladder plan's stage L0): its rules on made-up values (the type a
ladder saving none has, the loop rule, where a point stands in its foot tile, a yaw's distance from a quarter turn,
a climb's linked tiles, its get-off lines and loops on a made-up map), its summary and its JSON, and what it reads of
the install's URB_Bar, its climbs included (skipped without the install)."""
import json
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('upk', 'viewer', 'lab')
import audit_ladders as audit  # noqa: E402
import labpaths  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')


class Types(unittest.TestCase):
    def test_a_ladder_saving_no_type_is_a_ladder(self):
        self.assertEqual(audit.ladder_type(None), 'Ladder')
        self.assertEqual(audit.ladder_type('eLadderType_Ladder'), 'Ladder')
        self.assertEqual(audit.ladder_type('eLadderType_Pipe'), 'Pipe')
        self.assertEqual(audit.ladder_type('eLadderType_AirLift'), 'AirLift')

    def test_a_value_of_no_known_name_is_given_as_saved(self):
        self.assertEqual(audit.ladder_type('eLadderType_MAX'), 'eLadderType_MAX')


class LoopRule(unittest.TestCase):
    def test_the_nominal_height_is_the_number_the_mesh_name_carries(self):
        for mesh, height in (('LadderMetal.Meshes.LadderMetalA_448', 448), ('LadderMetal.Meshes.LadderMetalB_320Long', 320),
                             ('LadderMetal.Meshes.LadderMetalBLong_448', 448), ('DrainPipe.Meshes.DrainPipeA_128', 128),
                             ('BulletTrain.Meshes.BulletTrainLadder192', 192)):
            self.assertEqual(audit.named_height(mesh), height, mesh)

    def test_a_name_with_no_storeys_in_it_gives_none(self):
        for mesh in ('APC.Meshes.APCLadder', 'fishMarket.Mesh.fishMarketLaddder', 'Kit.Meshes.Rail_100',
                     'Kit.Meshes.Pipe_1024', None):
            self.assertIsNone(audit.named_height(mesh), mesh)

    def test_loops_are_the_nominal_storeys_less_three_never_under_none(self):
        self.assertEqual([audit.rule_loops(h) for h in (128, 192, 256, 320, 384, 448, 512, 576)], [0, 0, 1, 2, 3, 4, 5, 6])

    def test_a_ladder_that_follows_the_rule(self):
        got = audit.loop_rule(4, 'LadderMetal.Meshes.LadderMetalA_448', 476.86)
        self.assertEqual(got, dict(nominal=448, by='name', expected=4, holds=True, over=28.86))

    def test_the_name_goes_before_the_height(self):
        # 265 tall, which is 256 and a little by its height alone: its name says 192, and it has no loops
        got = audit.loop_rule(0, 'BulletTrain.Meshes.BulletTrainLadder192', 265.18)
        self.assertEqual((got['nominal'], got['by'], got['holds'], got['over']), (192, 'name', True, 73.18))

    def test_with_no_number_in_the_name_the_height_counts_whole_storeys(self):
        got = audit.loop_rule(0, 'APC.Meshes.APCLadder', 139.95)
        self.assertEqual((got['nominal'], got['by'], got['expected'], got['holds']), (128, 'height', 0, True))
        got = audit.loop_rule(1, 'fishMarket.Mesh.fishMarketLaddder', 289.6)
        self.assertEqual((got['nominal'], got['expected'], got['holds']), (256, 1, True))

    def test_a_ladder_that_breaks_it(self):
        got = audit.loop_rule(1, 'LadderMetal.Meshes.LadderMetalA_448', 476.86)
        self.assertEqual((got['expected'], got['holds']), (4, False))

    def test_no_mesh_and_no_height(self):
        self.assertEqual(audit.loop_rule(2, None, None),
                         dict(nominal=None, by=None, expected=None, holds=None, over=None))


class Place(unittest.TestCase):
    CORNER = [0.0, 0.0, 0.0]

    def middle(self, x, y):
        return [96.0 * x + 48, 96.0 * y + 48, 16.0]

    def test_a_point_at_its_foot_tiles_middle(self):
        for yaw in (0, 16384, 32768, -16384):
            got = audit.tile_place(self.middle(3, 2), [0, yaw, 0], self.CORNER)
            self.assertEqual(got, dict(footTile=[3, 2, 0], along=0.0, across=0.0), yaw)

    def test_the_foot_tile_is_the_foot_points_and_along_is_measured_on_the_facing(self):
        # facing +X 40 ahead of the middle: the foot point (16 behind it) is still in that tile
        at = self.middle(3, 2)
        got = audit.tile_place([at[0] + 40, at[1], 16.0], [0, 0, 0], self.CORNER)
        self.assertEqual(got, dict(footTile=[3, 2, 0], along=40.0, across=0.0))
        # 70 ahead: the foot point is 6 into the next tile, whose middle the point is 26 short of
        got = audit.tile_place([at[0] + 70, at[1], 16.0], [0, 0, 0], self.CORNER)
        self.assertEqual(got, dict(footTile=[4, 2, 0], along=-26.0, across=0.0))
        # facing -Y, 5 units toward -Y of the middle: 5 along
        got = audit.tile_place([at[0], at[1] - 5, 16.0], [0, -16384, 0], self.CORNER)
        self.assertEqual((got['footTile'], got['along'], got['across']), ([3, 2, 0], 5.0, 0.0))

    def test_across_is_to_the_facings_left(self):
        at = self.middle(3, 2)
        self.assertEqual(audit.tile_place([at[0], at[1] + 5, 16.0], [0, 0, 0], self.CORNER)['across'], 5.0)
        self.assertEqual(audit.tile_place([at[0] + 5, at[1], 16.0], [0, 16384, 0], self.CORNER)['across'], -5.0)

    def test_the_grid_corner_counts(self):
        # the game's corner a unit under the editor's grid: the maps' points then stand a unit off its middles
        got = audit.tile_place([48.0, 48.0, 16.0], [0, 0, 0], [-1.0, -1.0, -1.0])
        self.assertEqual(got, dict(footTile=[0, 0, 0], along=1.0, across=1.0))

    def test_no_corner_no_place(self):
        self.assertIsNone(audit.tile_place([0.0, 0.0, 0.0], [0, 0, 0], None))


class Yaw(unittest.TestCase):
    def test_distance_from_the_nearest_quarter_turn(self):
        for yaw, off in ((0, 0), (16384, 0), (-16384, 0), (65536, 0), (16376, -8), (49184, 32), (66188, 652),
                         (-8, -8), (8191, 8191), (8193, -8191)):
            self.assertEqual(audit.yaw_off([0, yaw, 0]), off, yaw)


class FakeMap:
    """A map's tile data as linked_tiles and top_floor_z read it: tiles with floor ({tile: floor z, or None for a
    floor flag with no record}), the corner at the origin, 8 by 8 by 8 tiles; a store read wraps to itself."""
    def __init__(self, floors):
        self.floors, self.corner, self.dims = floors, (0.0, 0.0, 0.0), (8, 8, 8)

    def at(self, point):
        return tuple(int(math.floor((point[k] - self.corner[k]) / (96.0, 96.0, 64.0)[k])) for k in range(3))

    def raw_flag(self, t):
        return audit.FLOOR | 0x1 if tuple(t) in self.floors else 0x1

    def wrapped(self, t):
        return tuple(t)

    def floor_z(self, t):
        return self.floors.get(tuple(t))


# a ladder at the middle of tile (3, 2, 0) facing +X, GetHeight 208 (three storeys and 16): its top point stands 76
# ahead and 216 up, in tile (4, 2, 3); its foot point 16 behind and 8 up, in tile (3, 2, 0)
PLACE, TURNED, HEIGHT = [336.0, 240.0, 0.0], [0, 0, 0], 208.0


class Climb(unittest.TestCase):
    def test_the_linked_top_tile_is_the_top_points_or_the_one_under_it(self):
        top, foot = audit.ladders.points(PLACE, TURNED, HEIGHT)
        self.assertEqual(audit.linked_tiles(FakeMap({(3, 2, 0): 8.0, (4, 2, 3): 200.0}), top, foot),
                         ((3, 2, 0), (4, 2, 3)))
        self.assertEqual(audit.linked_tiles(FakeMap({(3, 2, 0): 8.0, (4, 2, 2): 150.0}), top, foot),
                         ((3, 2, 0), (4, 2, 2)))
        self.assertEqual(audit.linked_tiles(FakeMap({(3, 2, 0): 8.0}), top, foot), ((3, 2, 0), None))
        self.assertEqual(audit.linked_tiles(FakeMap({(4, 2, 3): 200.0}), top, foot), (None, (4, 2, 3)))

    def test_the_top_floor_is_its_record_else_the_tiles_bottom_and_16(self):
        self.assertEqual(audit.top_floor_z(FakeMap({(4, 2, 3): 200.0}), (4, 2, 3)), (200.0, True))
        self.assertEqual(audit.top_floor_z(FakeMap({(4, 2, 3): None}), (4, 2, 3)), (64.0 * 3 + 16, False))

    def test_the_two_lines_stand_32_over_the_top_floor_and_reach_64(self):
        up, down = audit.check_lines(PLACE, TURNED, HEIGHT, 192.0)
        for got, want in zip(up + down, ((320, 240, 224), (384, 240, 224), (412, 240, 224), (348, 240, 224))):
            for g, w in zip(got, want):
                self.assertAlmostEqual(g, w, places=6)
        # turned to face -Y: up from 16 behind the place toward -Y, down from 76 ahead back toward +Y
        up, down = audit.check_lines(PLACE, [0, -16384, 0], HEIGHT, 192.0)
        for got, want in zip(up + down, ((336, 256, 224), (336, 192, 224), (336, 164, 224), (336, 228, 224))):
            for g, w in zip(got, want):
                self.assertAlmostEqual(g, w, places=6)

    def test_loops_are_the_storeys_less_three_and_one_more_for_stopb(self):
        self.assertEqual([audit.predicted_loops(n, hit) for n, hit in ((6, 'Roof'), (6, None), (3, None), (2, None),
                                                                       (2, 'Roof'), (9, None))], [4, 3, 0, 0, 0, 6])

    def test_a_climb_whose_lines_disagree(self):
        # a wall at the roof's edge that only the up line (going +X) meets
        trace = lambda start, end: 'Parapet' if end[0] > start[0] else None   # noqa: E731
        m = FakeMap({(3, 2, 0): 8.0, (4, 2, 3): 200.0})
        got = audit.climb_record(m, trace, PLACE, TURNED, HEIGHT, 1)
        self.assertEqual(got, dict(climbs=True, footTile=[3, 2, 0], topTile=[4, 2, 3], n=3, topFloorZ=200.0,
                                   topFloorSaved=True, up='Parapet', down=None, getOff='StopB', predicted=1,
                                   matches=True, fits=dict(up=True, down=False, either=True)))

    def test_a_lift_has_no_parapet_choice(self):
        got = audit.climb_record(FakeMap({(3, 2, 0): 8.0, (4, 2, 3): 200.0}), lambda s, e: 'Wall', PLACE, TURNED,
                                 HEIGHT, 0, lift=True)
        self.assertEqual((got['getOff'], got['up'], got['predicted'], got['matches'], got['fits']['up']),
                         ('lift', 'Wall', 0, True, False))

    def test_no_climb_without_both_floors(self):
        got = audit.climb_record(FakeMap({(3, 2, 0): 8.0}), lambda s, e: None, PLACE, TURNED, HEIGHT, 0)
        self.assertEqual(got, dict(climbs=False, footTile=[3, 2, 0], topTile=None))

    def test_the_summary(self):
        def ladder(actor, kind, loops, climb):
            return dict(actor=actor, type=kind, loops=loops, climb=climb)
        on = dict(climbs=True, n=6, topFloorZ=402.0, up='Roof', down='Roof', predicted=4, matches=True,
                  fits=dict(up=True, down=True, either=True))
        split = dict(on, n=5, up=None, predicted=2, matches=False, fits=dict(up=False, down=True, either=True))
        lift = dict(on, n=3, up='Wall', down=None, predicted=0, fits=dict(up=False, down=True, either=False))
        got = audit.climb_summary([('A', ladder('XComLadder_0', 'Ladder', 4, on)),
                                   ('A', ladder('XComLadder_1', 'Ladder', 3, split)),
                                   ('B', ladder('XComLadder_0', 'AirLift', 0, lift)),
                                   ('B', ladder('XComLadder_1', 'Ladder', 0, dict(climbs=False))),
                                   ('B', ladder('XComLadder_2', 'Ladder', 0, None))])
        self.assertEqual((got['checked'], got['climbs'], got['noClimb'], got['notChecked']), (4, 3, 1, 1))
        self.assertEqual(got['matches'], 2)
        self.assertEqual(got['mismatches'], [['A', 'XComLadder_1', 'Ladder', 5, 3, None, 'Roof', 402.0]])
        self.assertEqual(got['lifts'], dict(climbs=1, matches=1))
        # the lines are counted over the ladders and pipes alone: the lift's disagreeing lines count for nothing
        self.assertEqual((got['ladders'], got['disagree'], got['fits'], got['stopB'], got['stopBMatch']),
                         (2, 1, dict(up=1, down=2, either=2), 1, 1))

    def test_only_pieces_near_a_top_are_read(self):
        self.assertTrue(audit.box_near([0, 0, 0], [10, 10, 10], [5, 5, 5], 0.0))
        self.assertTrue(audit.box_near([0, 0, 0], [10, 10, 10], [13, 14, 10], 5.0))
        self.assertFalse(audit.box_near([0, 0, 0], [10, 10, 10], [13, 14, 10], 4.9))
        self.assertFalse(audit.box_near([0, 0, 0], [10, 10, 10], [5, 5, 700], 600.0))


def record(actor, kind='Ladder', loops=0, holds=True, along=0.0, across=0.0, yaw_off=0, hidden=None):
    return dict(actor=actor, type=kind, loops=loops, mesh='Kit.Meshes.Ladder', rotation=[0, yaw_off, 0],
                rule=dict(nominal=192, by='name', expected=0 if holds else loops + 1, holds=holds, over=20.0),
                place=dict(footTile=[0, 0, 0], along=along, across=across),
                gridPlace=dict(footTile=[0, 0, 0], along=along - 1, across=across - 1), yawOff=yaw_off,
                actorFlags=dict(bHidden=hidden), componentFlags={}, drawScale=None, drawScale3D=[1.0, 1.0, 1.001],
                meshScale=None, meshScale3D=None, loopsSaved='archetype', typeSaved=None, floor='archetype',
                visibility=None)


class Summary(unittest.TestCase):
    MAPS = [dict(map='B', role='base', file='B.upk', ladders=[record('XComLadder_0', 'Pipe', along=16.0, yaw_off=8),
                                                                record('XComLadder_1', 'Pipe', loops=2, holds=False)]),
            dict(map='A', role='base', file='A.upk', ladders=[record('XComLadder_0', across=48.0, yaw_off=32,
                                                                     hidden=True)]),
            dict(map='C', role='stream', file='C.upk', ladders=[], climbBackdrop=['XComLevelActor_9']),
            dict(map='D', role='base', file='D.upk', ladders=[], error='ValueError: bad')]

    def setUp(self):
        self.got = audit.summarise(self.MAPS)

    def test_counts_by_type_and_by_map(self):
        self.assertEqual((self.got['packages'], self.got['packagesWithLadders'], self.got['ladders']), (4, 2, 3))
        self.assertEqual(self.got['byType'], dict(Pipe=dict(ladders=2, maps=1), Ladder=dict(ladders=1, maps=1)))
        self.assertEqual(list(self.got['byMap']), ['A', 'B'])
        self.assertEqual(self.got['byMap']['B'], dict(Pipe=2))

    def test_the_rule_and_who_breaks_it(self):
        self.assertEqual(self.got['rule']['holds'], 2)
        self.assertEqual(self.got['rule']['breaks'], [['B', 'XComLadder_1', 'Kit.Meshes.Ladder', 2, 3]])
        self.assertEqual(self.got['rule']['over'], [20.0, 20.0])

    def test_places_and_yaws(self):
        self.assertEqual(self.got['place'], dict(read=3, nearMiddle=2, nearMiddleAcross=2, along=[16.0, 16.0],
                                                 noGrid=0))
        self.assertEqual(self.got['gridPlace']['nearMiddle'], 2)
        self.assertEqual(self.got['yaw'], dict(atQuarter=1, nearQuarter=2, maxOff=32, tilted=0))

    def test_flags_scales_and_errors(self):
        self.assertEqual(self.got['hidden'], 1)
        self.assertEqual(self.got['scaled'], dict(actor=3, component=0))
        self.assertEqual(self.got['flags']['bHidden'], {'null': 2, 'true': 1})
        self.assertEqual(self.got['errors'], [['D', 'ValueError: bad']])
        self.assertEqual(self.got['backdrops'], dict(C=1))
        self.assertIn('2 of 3 hold', audit.report(self.got))

    def test_a_package_that_cant_be_read_is_named_by_its_file_alone(self):
        # (the census is committed: no folder of one computer in it)
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'Nowhere_Map.upk'
            got = audit.survey(('Nowhere_Map', 'base', str(path)))
        self.assertEqual(got['ladders'], [])
        self.assertIn('Nowhere_Map.upk', got['error'])
        self.assertNotIn(folder, got['error'])
        self.assertNotIn(str(Path(folder)), got['error'])

    def test_the_json_reads_back_as_the_result(self):
        result = dict(tool='t', summary=self.got, maps=self.MAPS)
        text = audit.dump(result)
        self.assertEqual(json.loads(text), json.loads(json.dumps(result)))
        self.assertEqual(sum(1 for line in text.splitlines() if line.startswith('   {"actor"')), 3)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Bar(unittest.TestCase):
    def test_the_bars_two_ladders(self):
        got = audit.survey(('URB_Bar', 'base', str(BAR)))
        self.assertNotIn('error', got)
        self.assertEqual([r['actor'] for r in got['ladders']], ['XComLadder_3', 'XComLadder_4'])
        for r in got['ladders']:
            self.assertEqual((r['type'], r['typeSaved'], r['loops'], r['loopsSaved']), ('Ladder', None, 4, 'archetype'))
            self.assertEqual((r['mesh'], r['archetype']), ('LadderMetal.Meshes.LadderMetalA_448',
                                                           'LadderMetal.Archetypes.ARC_LadderMetalA_448'))
            self.assertTrue(r['rule']['holds'])
            self.assertAlmostEqual(r['height'], 476.86, places=1)
            self.assertEqual((r['floor'], r['children']), ('archetype', ['StaticMeshComponent']))
            self.assertIsNone(r['actorFlags']['bHidden'])
            self.assertEqual(r['visibility'], dict(bBlockUnitVisibility=False))
            self.assertEqual((r['gridPlace']['along'], r['gridPlace']['across'], r['yawOff']), (0.0, 0.0, 0))
            self.assertEqual((r['place']['along'], r['place']['across']), (1.0, 1.0) if r['actor'] == 'XComLadder_3'
                             else (-1.0, 1.0))
        self.assertEqual(got['ladders'][1]['own'][:5], ['StaticMesh', 'bIgnoreFor3DCursorCollision',
                                                        'StaticMeshComponent', 'Location', 'Rotation'])

    def test_the_bars_ladders_climb_six_storeys_over_the_roof_edge(self):
        # research/native/ladder-links.md, "The climb itself": both lines meet the roof's edge, so StopB and 6 - 2 loops
        got = audit.survey(('URB_Bar', 'base', str(BAR)))
        self.assertNotIn('climbError', got)
        for r, edge in zip(got['ladders'], ('XComFracLevelActor_18', 'XComFracLevelActor_19')):
            c = r['climb']
            self.assertEqual((c['climbs'], c['n'], c['up'], c['down'], c['getOff'], c['predicted'], c['matches']),
                             (True, 6, edge, edge, 'StopB', 4, True))
            self.assertAlmostEqual(c['topFloorZ'], 402.0, places=0)
        # its two sky domes are backdrops, left out of the World (their boxes span over 900,000 units)
        self.assertEqual(got['climbBackdrop'], ['XComLevelActor_257', 'XComLevelActor_63'])
        self.assertIsNone(audit.survey(('URB_Bar', 'base', str(BAR), False))['ladders'][0]['climb'])


if __name__ == '__main__':
    unittest.main()
