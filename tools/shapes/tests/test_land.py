"""The making tools for made ground (land.py) and the kit's ground reading (kit_land.py), on made-up numbers: faces'
profiles from A7, plateaus kept on whole levels and lined up with the tiles, terraces, ramps and what they say,
surfaces, rough, paint by slope and its fallback, the foot laid to the map's ground, dressing; and the measures that
read a made ground as the game's is read."""
import math
from pathlib import Path
import sys
import types
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import land  # noqa: E402
import kit_land  # noqa: E402
import made_shell  # noqa: E402

ROCK = land.skin('RockPlateaus.Materials.RockPlateaus_Ground', 'RockPlateaus.Meshes.RockPlateau_Piece10')
RIVER = land.skin('RocksVertPaint.Materials.RocksRiver_VertPaint', 'RocksVertPaint.MeshesRiver.RocksVertPaint96x192')
SQUARE = [[0, 0], [384, 0], [384, 384], [0, 384]]
# a curved outline of about nine by seven tiles, its points arcs (the one the rough was set by)
BLOB = [[600 + 420 * math.cos(a) + 60 * math.cos(3 * a), 600 + 360 * math.sin(a), dict(arc=0.08)]
        for a in [2 * math.pi * k / 18 for k in range(18)]]
# a curved outline of about eleven by nine tiles whose radius wanders (S8's high top)
CURVED = [[540 * (1 + 0.05 * math.cos(2 * a + 0.9) + 0.07 * math.cos(3 * a + 2.3) + 0.035 * math.cos(5 * a + 0.4))
           * math.cos(a), 440 * (1 + 0.05 * math.cos(2 * a + 0.9) + 0.07 * math.cos(3 * a + 2.3)
                                 + 0.035 * math.cos(5 * a + 0.4)) * math.sin(a), dict(arc=0.05)]
          for a in [2 * math.pi * k / 28 for k in range(28)]]


def triangles(shell):
    faces = made_shell.faces_of(shell)
    out = []
    for p in faces.polys:
        pts = p['points']
        for k in range(1, len(pts) - 1):
            out.append([pts[0], pts[k], pts[k + 1]])
    return np.array(out)


class Profiles(unittest.TestCase):
    def test_a_cliff_drops_as_the_game_s_one_level_faces_do(self):
        prof = land.cliff(64)
        self.assertEqual(prof[0], [0.0, 64.0])
        self.assertAlmostEqual(prof[-1][1], 0.0, places=6)
        # never climbs back as it goes out
        self.assertTrue(all(b[1] <= a[1] + 1e-9 and b[0] < a[0] for a, b in zip(prof, prof[1:])))

        def out_at(drop):
            return next(-u for u, v in prof if 64 - v >= drop - 1e-6)
        self.assertAlmostEqual(64 - np.interp(land.LIP_RUN, [-u for u, _ in prof], [v for _, v in prof]),
                               land.LIP_DROP, delta=0.3)
        run = out_at(0.9 * 64) - out_at(0.1 * 64)
        self.assertAlmostEqual(run, land.FACE_RUN[1], delta=3.5)
        half = (out_at(0.5 * 64) - out_at(0.1 * 64)) / run
        self.assertAlmostEqual(half, land.HALFWAY, delta=0.12)

    def test_a_bank_is_under_45_degrees(self):
        prof = land.bank(64)
        reach = -prof[-1][0]
        self.assertLess(math.degrees(math.atan2(64, reach)), 45)


class Plateaus(unittest.TestCase):
    def test_its_top_is_on_a_whole_level_over_its_base_and_kept_level(self):
        m = land.plateau(SQUARE, 2, base=17.0, grid=(0, 0))
        top, face = m.parts
        self.assertEqual((top['kind'], top['z1'], top['z0']), ('plate', 17.0 + 128, 17.0 - land.SINK))
        self.assertEqual(face['kind'], 'sweep')
        self.assertEqual(m.level, [dict(outline=[[float(x), float(y)] for x, y in SQUARE], z0=145.0, z1=145.0)])
        made_shell.check(land.record([ROCK, ROCK], m.parts))

    def test_tiles_on_its_face_are_listed_and_align_moves_it_off_them(self):
        plain = land.plateau(SQUARE, 2, grid=(0, 0))
        self.assertTrue(plain.tiles)
        self.assertTrue(any('tile middles lie on its face' in s for s in plain.said))
        lined = land.plateau(SQUARE, 2, grid=(0, 0), align='tiles')
        self.assertEqual(lined.tiles, [])
        self.assertTrue(lined.moved and max(abs(v) for v in lined.moved) <= land.TILE / 2)
        self.assertTrue(any('outline moved' in s for s in lined.said))
        # a one-level face fits between tile middles on tile lines as drawn
        self.assertEqual(land.plateau(SQUARE, 1, grid=(0, 0)).tiles, [])

    def test_a_curved_outline_lined_up_keeps_a_face_that_does_not_fold(self):
        m = land.plateau(BLOB, 1, grid=(0, 0), align='tiles', rough_faces='plateau')
        self.assertEqual(land.folds(m.crest, -min(p[0] for p in m.profile)), [])
        made_shell.faces_of(land.record([ROCK, ROCK], m.parts))

    def test_a_curved_two_level_outline_lined_up_clears_every_middle_off_its_crest(self):
        # (S8's high ground: a two-level face along a curve meets the tile lattice at every angle; the evening of
        # each point's least move left 16 middles on its face, the way round the ring by dynamic programming none)
        face = land.cliff(128, run=16, lip_run=4, lip_drop=0.5)
        m = land.plateau(CURVED, 2, edge=face, grid=(0, 0), align='tiles', rough_faces='plateau')
        reach = -min(p[0] for p in m.profile)
        self.assertEqual(m.tiles, [])
        self.assertEqual(land.faces_tiles(m.crest, reach, (0, 0), inner=0.0), [])
        self.assertEqual(land.folds(m.crest, reach), [])
        self.assertTrue(max(abs(v) for v in m.moved) <= land.ALIGN_MOST)
        made_shell.faces_of(land.record([ROCK, ROCK], m.parts, collision=dict(mode="land", tolerance=land.ALIGN_COLLISION)))

    def test_align_takes_a_reach_a_point_and_leaves_fixed_points_where_they_are(self):
        # (S8's second high ground: a face whose profile changes round its outline, a gentle block reaching twice as far
        # as a steep one, and a straight crest where a ramp meets it laid between the middles, which must not move)
        ring = land._ring(CURVED, 1.5, longest=land.TILE / 4)
        n = len(ring)
        reach = [22.0 + 12.0 * (1 + math.cos(2 * math.pi * k / n * 3)) / 2 for k in range(n)]
        fixed = [4 <= k < 8 for k in range(n)]       # (points whose bands are clear as drawn)
        moved, moves = land.align(ring, reach, (0, 0), fixed=fixed)
        self.assertEqual(land.faces_tiles(moved, reach, (0, 0), inner=0.0), [])
        self.assertEqual(land.folds(moved, reach), [])
        self.assertTrue(all(moves[k] == 0.0 and moved[k] == ring[k] for k in range(4, 8)))
        self.assertTrue(any(abs(m) > 0 for m in moves))
        # a wider face round the curve, 30 to 48, still clears every middle
        wide = [30.0 + 18.0 * (1 + math.cos(2 * math.pi * k / n * 3)) / 2 for k in range(n)]
        self.assertEqual(land.faces_tiles(land.align(ring, wide, (0, 0))[0], wide, (0, 0), inner=0.0), [])
        # one number a point is read point by point: the far side's wider band takes a middle a narrow one leaves
        wider = [(0, 0), (444, 0), (444, 384), (0, 384)]
        self.assertEqual(sorted({round(p[0]) for p in land.faces_tiles(wider, [4.0, 40.0, 40.0, 4.0], (-54, 0),
                                                                        margin=0.0, inner=0.0)}), [474])
        with self.assertRaises(ValueError):
            land.faces_tiles(wider, [10.0, 40.0], (0, 0))

    def test_a_middle_on_the_lip_is_on_the_face_and_one_inside_the_crest_on_the_top(self):
        # (S8: a middle on a two-level face's lip read a floor a level under the top, sloped: a ramp tile, joined
        # plainly to the ground beside it, so soldiers walked up a face the ramp was meant to be the only way up)
        wider = [(0, 0), (444, 0), (444, 384), (0, 384)]
        # middles 6 out of its west side lie on the lip, 30 out of its east side on the steep face
        on_face = land.faces_tiles(wider, 40.0, (-54, 0), margin=0.0, inner=0.0)
        self.assertEqual(sorted({round(p[0]) for p in on_face}), [-6, 474])
        # a middle 6 inside the crest stands on the top (the old band took a margin inside the crest as well)
        inside = land.faces_tiles(wider, 30.0, (6, 0), margin=8.0, inner=0.0)
        self.assertEqual(sorted({round(p[0]) for p in inside}), [])
        self.assertEqual(sorted({round(p[0]) for p in land.faces_tiles(wider, 30.0, (6, 0), margin=8.0)}), [438])

    def test_a_corner_too_tight_for_its_face_is_said(self):
        notch = [[0, 0], [400, 0], [400, 400], [210, 400], [200, 380], [190, 400], [0, 400]]
        m = land.plateau(notch, 2)
        self.assertTrue(any('passes through itself' in s for s in m.said))

    def test_one_level_tops_are_said_to_be_climbed(self):
        self.assertTrue(any('F-301' in s for s in land.plateau(SQUARE, 1).said))
        self.assertFalse(any('F-301' in s for s in land.plateau(SQUARE, 2).said))

    def test_terraces_stand_each_on_the_top_under_it(self):
        inner = [[96, 96], [288, 96], [288, 288], [96, 288]]
        t = land.terraces([dict(outline=SQUARE, levels=1), dict(outline=inner, levels=1)])
        self.assertEqual(t.top, 128.0)
        self.assertEqual([p['z1'] for p in t.parts if p['kind'] == 'plate'], [64.0, 128.0])
        wide = [[-200, -200], [600, -200], [600, 600], [-200, 600]]
        t = land.terraces([dict(outline=SQUARE, levels=1), dict(outline=wide, levels=1)])
        self.assertTrue(any('leaves the top under it' in s for s in t.said))


class Ramps(unittest.TestCase):
    def test_its_grade_floor_and_landings(self):
        r = land.ramp_along([[0, 0], [600, 0]], width=192, start=0, end=96, landings=[(200, 400)])
        self.assertAlmostEqual(r.grade, math.degrees(math.atan2(96, 400)), places=1)
        sweep = r.parts[0]
        zs = [p[2] for p in sweep['path']['points']]
        self.assertEqual(zs, sorted(zs))
        self.assertAlmostEqual(zs[1], zs[2])             # level along its landing
        self.assertEqual(len(r.level), 1)
        self.assertAlmostEqual(r.level[0]['z0'], 48.0)
        self.assertTrue(any('sloped' in s and 'F-81' in s for s in r.said))
        made_shell.check(land.record([ROCK, ROCK], r.parts))

    def test_its_sides_take_any_profile_as_a_plateau_s_edge_does(self):
        path = [[0, 0], [600, 0]]
        plain = land.ramp_along(path, end=128, sides='cliff')
        steep = land.ramp_along(path, end=128, sides=lambda h: land.cliff(h, run=10, step=8.0))
        given = land.ramp_along(path, end=128, sides=[[0, 136], [-20, 0]])

        def reach(r):
            return max(p[0] for p in r.parts[0]['profile']['points']) - 96

        self.assertLess(reach(steep), reach(plain))
        self.assertLess(len(steep.parts[0]['profile']['points']), len(plain.parts[0]['profile']['points']))
        self.assertAlmostEqual(reach(given), 20.0)
        for r in (plain, steep, given):
            made_shell.check(land.record([ROCK, ROCK], r.parts))

    def test_what_departs_from_the_game_s_ramps_is_said(self):
        steep = land.ramp_along([[0, 0], [150, 0]], width=150, end=64)
        said = ' '.join(steep.said)
        self.assertIn('outside the game\'s ramps', said)
        self.assertIn('not a whole number of tiles', said)
        long_ = land.ramp_along([[0, 0], [1500, 0]], end=192)
        self.assertTrue(any('longer than a move' in s for s in long_.said))

    def test_a_landing_to_its_end_and_a_rounded_turn_on_a_landing_build(self):
        path = [[-600, -768], [-192, -768], [-192, -240]]
        total = 408 + 528
        r = land.ramp_along(path, start=0, end=64.5, sides='cliff', radius=150, skins=(0, 0),
                            landings=[(108, 708), (total - 72 + 1e-7, total)])
        pts = r.parts[0]['path']['points']
        self.assertTrue(all(math.dist(a[:2], b[:2]) > 0.01 for a, b in zip(pts, pts[1:])))
        self.assertTrue(any(isinstance(p[-1], dict) and p[-1].get('corner') == 'round' for p in pts))
        made_shell.faces_of(land.record([ROCK], r.parts))


class Surfaces(unittest.TestCase):
    def test_a_mound_rises_to_its_height_inside_its_outline(self):
        m = land.mound(SQUARE, 48.0)
        part = m.parts[0]
        self.assertEqual(part['kind'], 'surface')
        self.assertAlmostEqual(max(part['heights']), 48.0, places=3)
        self.assertAlmostEqual(min(part['heights']), 0.0, places=3)
        made_shell.check(land.record([ROCK], m.parts))
        self.assertTrue(any('steeper than a floor' in s for s in land.mound(SQUARE, 200.0).said))

    def test_uneven_ground_stays_within_its_depth(self):
        m = land.uneven(SQUARE, 12.0, seed=3)
        hs = m.parts[0]['heights']
        self.assertLessEqual(max(hs), 12.0 + 1e-6)
        self.assertGreater(max(hs) - min(hs), 3.0)
        self.assertEqual(hs, land.uneven(SQUARE, 12.0, seed=3).parts[0]['heights'])


class RoughAndPaint(unittest.TestCase):
    def test_rough_takes_the_game_piece_s_layers_scaled(self):
        part = land.rough(dict(kind='plate'), 'plateau', 'faces', seed=4, scale=2.0)
        self.assertEqual(part['rough']['seed'], 4)
        self.assertEqual([l['depth'] for l in part['rough']['layers']],
                         [2 * l['depth'] for l in land.ROUGH['plateau']['faces']])

    def test_a_drawn_layer_pair_is_painted_by_slope(self):
        shell = land.record([ROCK], land.plateau(SQUARE, 1, skins=(0, 0)).parts)
        words = land.paint(shell, 0)
        paint = shell['skins'][0]['paint']
        self.assertIn('painted by slope', words)
        self.assertNotEqual(paint['level'], paint['steep'])
        self.assertEqual(len(shell['skins']), 1)
        made_shell.check(shell)

    def test_a_layer_the_instance_cannot_draw_takes_the_fallback(self):
        shell = land.record([RIVER], land.plateau(SQUARE, 1, skins=(0, 0)).parts)
        words = land.paint(shell, 0)
        self.assertIn('the fallback', words)
        self.assertIn('F-305', words)
        self.assertEqual(len(shell['skins']), 2)
        self.assertNotIn('paint', shell['skins'][0])
        face = shell['parts'][1]['profile']['points']
        self.assertIn(1, {q[2].get('skin') for q in face if len(q) > 2})
        made_shell.check(shell)
        other = land.record([land.skin('Pkg.Materials.Plain', 'Pkg.Meshes.Plain')], land.plateau(SQUARE, 1, skins=(0, 0)).parts)
        self.assertIn('is not in the paint catalogue', land.paint(other, 0))


class TheMap(unittest.TestCase):
    def test_its_foot_goes_under_the_ground_it_meets_and_its_last_ring_takes_its_height(self):
        heights = dict(x0=-200.0, y0=-200.0, step=32.0, columns=30, rows=30,
                       collision=[[0.5 * i for i in range(30)] for _ in range(30)])
        shell = land.record([ROCK], land.plateau(SQUARE, 1, skins=(0, 0)).parts)
        land.paint(shell, 0)
        words = land.meet(shell, heights)
        self.assertIn('the ground under it lies from', words)
        self.assertLessEqual(shell['parts'][0]['z0'], -land.SINK)
        prof = shell['parts'][1]['profile']['points']
        self.assertLess(prof[-1][1], 0.0)
        edge = shell['skins'][0]['paint']['edge']
        self.assertGreater(edge['z'], 0.0)
        made_shell.check(shell)

    def test_dressing_is_placed_at_the_foot_face_and_crest(self):
        m = land.plateau(BLOB, 1)
        items = land.dress(m, seed=2)
        self.assertEqual({i['where'] for i in items}, {'foot', 'crest', 'face'})
        self.assertEqual(items, land.dress(m, seed=2))
        foot = [i for i in items if i['where'] == 'foot']
        self.assertTrue(all(i['at'][2] == 0.0 for i in foot))


class Measures(unittest.TestCase):
    def test_a_straight_run_and_a_round_one(self):
        line = [(x, 3.0 * (x % 2)) for x in range(0, 501, 8)]
        self.assertGreater(kit_land.longest_straight(line), 490)
        ring = [(300 * math.cos(a), 300 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 200)]
        self.assertLess(kit_land.longest_straight(ring), 200)

    def test_a_made_plateau_reads_as_the_game_s_do(self):
        # (A7: tops on whole levels, a one-level face's 10% to 90% run 12 to 18 with half its drop at about 0.7 of it,
        # no straight crest over about 450, faces rough about 3.5 at the 32 grain)
        m = land.plateau(BLOB, 1, grid=(0, 0), skins=(0, 0))
        got = kit_land.measure(triangles(land.record([ROCK], m.parts)), line=0.0)
        self.assertAlmostEqual(got['main']['height'], 64.0, delta=1.0)
        self.assertEqual(got['main']['levels']['levels'], 1)
        self.assertLess(got['straight']['crest'], 450)
        self.assertTrue(10 <= got['faces']['run']['median'] <= 18, got['faces'])
        self.assertAlmostEqual(got['faces']['halfway']['median'], 0.77, delta=0.1)
        rough = land.plateau(BLOB, 1, grid=(0, 0), skins=(0, 0), rough_faces='plateau')
        got = kit_land.measure(triangles(land.record([ROCK], rough.parts)), line=0.0)
        self.assertAlmostEqual(got['roughness']['faces']['32'], 3.5, delta=0.6)
        self.assertAlmostEqual(got['roughness']['faces']['8'], 0.5, delta=0.25)

    def test_the_level_line_is_read_from_the_bottom_floors(self):
        m = types.SimpleNamespace(corner=(0.0, 0.0, -1.0), floor={
            (0, 0, 0): dict(loc=(48, 48, 0.0)), (1, 0, 0): dict(loc=(144, 48, 0.0)), (2, 0, 0): dict(loc=(240, 48, 8.0)),
            (0, 0, 1): dict(loc=(48, 48, 64.0))})
        line = kit_land.level_line(None, tiles=m)
        self.assertEqual((line['ground'], line['line'], line['off']), (0.0, 0.0, 1.0))
        h = dict(x0=0.0, y0=0.0, step=32.0, columns=2, rows=2, collision=[[1.0, 2.0], [3.0, None]])
        self.assertEqual(kit_land.height_at(h, 30, 2), 2.0)
        self.assertIsNone(kit_land.height_at(h, 33, 33))
        self.assertIsNone(kit_land.height_at(h, -100, 0))

    def test_heights_read_a_built_map_s_package_by_its_path(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            built = Path(folder) / 'S8_high_ground.upk'
            built.write_bytes(b'')
            self.assertEqual(kit_land.map_package(str(built)), built)
            self.assertRaises((SystemExit, StopIteration, OSError, TypeError, AttributeError),
                              kit_land.map_package, str(Path(folder) / 'nothing.upk'))


if __name__ == '__main__':
    unittest.main()
