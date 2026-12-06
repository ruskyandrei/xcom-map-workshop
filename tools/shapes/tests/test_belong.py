"""Does it belong (belong.py, F1, F3, F4, F5) on small scenes made here: a tunnel too low and one tall enough, a wall
standing on the ground, a slab floating over it, a made piece set beside a family's numbers, a second pair of eyes'
brief and the objections list."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shapes_fixtures  # noqa: E402,F401  (puts the shapes tools on the path)
import geometry  # noqa: E402
import check  # noqa: E402
import belong  # noqa: E402


def tunnel(top):
    """A made tunnel two tiles wide along x, 4 tiles long: two walls 16 thick and a roof slab from `top` to top + 8,
    each a closed box."""
    return np.concatenate([geometry.box_triangles((0, -112, 0), (384, -96, top)),
                           geometry.box_triangles((0, 96, 0), (384, 112, top)),
                           geometry.box_triangles((0, -112, top), (384, 112, top + 8))])


def target_of(parts, made=None, ground=0.0):
    scene = geometry.Scene.made_up(parts)
    names = list(dict(parts).keys()) if isinstance(parts, dict) else [n for n, _ in parts]
    for k, name in enumerate(names):
        scene.pieces[k].made = made is None or name in made
    return geometry.Target(None, scene, range(len(scene.pieces)), [], ground=ground)


class Stands(unittest.TestCase):
    """F5: headroom over the tiles under a made piece, and a gap under its lowest edges."""

    def test_a_tunnel_too_low_inside_is_found_and_a_tall_one_is_not(self):
        got, numbers = belong.f5_stands(target_of({'low': tunnel(116)}), [0])
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].extra['tiles'], 8)
        self.assertAlmostEqual(got[0].size, 116.0, places=3)
        self.assertEqual(belong.f5_stands(target_of({'tall': tunnel(200)}), [0])[0], [])

    def test_a_wall_standing_on_the_ground_is_not_a_low_ceiling(self):
        wall = geometry.box_triangles((0, 0, 0), (384, 96, 120))
        got, numbers = belong.f5_stands(target_of({'wall': wall}), [0])
        self.assertEqual(got, [])

    def test_a_slab_floating_over_the_ground_has_a_gap_under_it(self):
        sheet = np.array([[(0, 0, 10), (192, 0, 10), (192, 192, 10)], [(0, 0, 10), (192, 192, 10), (0, 192, 10)]],
                         float)
        got, _ = belong.f5_stands(target_of({'sheet': sheet}), [0])
        self.assertTrue(any('gap under the hull' in f.what for f in got))
        flat = sheet.copy()
        flat[..., 2] = 0.5
        got, _ = belong.f5_stands(target_of({'sheet': flat}), [0])
        self.assertFalse(any('gap under the hull' in f.what for f in got))


class LostFloors(unittest.TestCase):
    """F5 by the game's standing-room rule (F-313): a floor the map leaves out where a made piece fills the tile over
    it at its middle."""

    class Grid:
        """A built map's tiles as lost_floors reads them: corner (0, 0, -1), 64 high levels."""

        def __init__(self, flags):
            self.flags, self.corner, self.dims = flags, (0.0, 0.0, -1.0), (4, 4, 4)

        def flag(self, t):
            return self.flags.get(tuple(t), 0)

        def inside(self, t):
            return all(0 <= t[k] < self.dims[k] for k in range(3))

        def position(self, t):
            return np.array([self.corner[k] + (96.0, 96.0, 64.0)[k] * (t[k] + 0.5) for k in range(3)])

    def world(self, low):
        import tile_world
        w = tile_world.World.empty()
        w.add(tile_world.solid_piece('ground', 'XComLevelActor', [(geometry.box_triangles((0, 0, -16), (384, 384, 0))
                                                                   .reshape(-1, 3), None, None)]))
        w.add(tile_world.solid_piece('made', 'XComLevelActor',
                                     [(geometry.box_triangles((0, 0, low), (384, 384, low + 8)).reshape(-1, 3), None,
                                       None)]))
        return w

    def test_a_slab_in_the_standing_box_over_a_tile_takes_its_floor_and_one_above_it_does_not(self):
        import tile_build
        grid = self.Grid({(1, 1, 0): tile_build.NEAR, (1, 1, 1): tile_build.OCCUPIED | tile_build.NEAR})
        got = belong.lost_floors(grid, self.world(140.0), [(1, 1, 0)], ['made'])
        self.assertEqual([t for t, _ in got['made']], [(1, 1, 0)])
        self.assertAlmostEqual(float(got['made'][0][1][2]), 0.0, places=3)
        self.assertEqual(belong.lost_floors(grid, self.world(160.0), [(1, 1, 0)], ['made']), {})
        kept = self.Grid({(1, 1, 0): tile_build.NEAR | tile_build.FLOOR,
                          (1, 1, 1): tile_build.OCCUPIED | tile_build.NEAR})
        self.assertEqual(belong.lost_floors(kept, self.world(140.0), [(1, 1, 0)], ['made']), {})

    def test_a_tile_inside_a_wall_is_no_lost_floor(self):
        # (a thick wall's own tile: filled whole itself, its floor goes by the standing-room step's first rule; a
        # tile under a slab in its standing box, itself clear, is still one)
        import tile_build
        full = tile_build.OCCUPIED | tile_build.NEAR
        inside = self.Grid({(1, 1, 0): full, (1, 1, 1): full})
        self.assertEqual(belong.lost_floors(inside, self.world(140.0), [(1, 1, 0)], ['made']), {})
        partly = self.Grid({(1, 1, 0): full | tile_build.PARTLY, (1, 1, 1): full})
        self.assertEqual([t for t, _ in belong.lost_floors(partly, self.world(140.0), [(1, 1, 0)], ['made'])['made']],
                         [(1, 1, 0)])


class NaturalGround(unittest.TestCase):
    """F6: a made ground's numbers against a game piece's."""

    LIKE = dict(piece='Piece10', straight=dict(crest=96.0, foot=168.0),
                faces=dict(slope=dict(p10=33.0, median=43.0, p90=52.0)),
                roughness=dict(faces={'8': 0.8, '32': 5.5, '96': 19.0}))

    def test_straight_runs_even_slopes_smooth_faces_and_unpainted_steeps_are_found(self):
        m = dict(straight=dict(crest=400.0, foot=200.0), faces=dict(slope=dict(p10=60.0, median=62.0, p90=63.0)),
                 roughness=dict(faces={'8': 0.3, '32': 5.0, '96': 60.0}))
        got = belong.ground_findings('rise', m, dict(steep=0.2, level=0.9, faces=10), self.LIKE)
        what = ' '.join(f.what for f in got)
        self.assertIn('crest runs straight for 400', what)
        self.assertNotIn('foot runs straight', what)            # (under three tiles and 1.5 times the game's)
        self.assertIn('slopes are even', what)
        self.assertEqual(sorted(f.extra['grain'] for f in got if 'grain' in f.extra), ['8', '96'])
        self.assertIn('20% of its steep faces', what)
        self.assertTrue(all(f.list == check.JUDGE for f in got))

    def test_a_ground_like_the_game_s_passes_and_without_a_game_piece_only_straight_runs_count(self):
        m = dict(straight=dict(crest=100.0, foot=150.0), faces=dict(slope=dict(p10=30.0, median=44.0, p90=55.0)),
                 roughness=dict(faces={'8': 0.7, '32': 6.0, '96': 17.0}))
        self.assertEqual(belong.ground_findings('rise', m, dict(steep=0.8, level=0.9, faces=10), self.LIKE), [])
        m['straight']['foot'] = 300.0
        self.assertEqual([f.extra['edge'] for f in belong.ground_findings('rise', m, None)], ['foot'])


class AgainstKit(unittest.TestCase):
    """F1: a made piece set beside a family's numbers."""

    def test_a_strange_material_sides_off_the_module_a_top_over_the_crest_and_a_plain_face(self):
        t = target_of({'made': geometry.box_triangles((0, 0, 0), (200, 200, 400))})
        t.scene.material[:] = 7
        family = dict(materials=[dict(material='Pkg.Materials.5')], module=dict(module=96, share=0.8),
                      heights=dict(crest=300), detailEvery=1000.0)
        got, numbers = belong.f1_kit(t, [0], family)
        what = ' '.join(f.what for f in got)
        self.assertIn('which the family\'s pieces do not', what)
        self.assertIn('whole 96s', what)
        self.assertIn('over the family\'s crest', what)
        self.assertIn('plain', what)
        self.assertEqual(numbers['strange'], ['7'])

    def test_a_piece_like_its_family_passes(self):
        parts = {'made': geometry.box_triangles((0, 0, 0), (192, 192, 200))}
        for i in range(4):
            parts['bolt%d' % i] = geometry.box_triangles((40 * i, -20, 50), (40 * i + 10, -2, 60))
        t = target_of(parts, made={'made'})
        t.scene.material[:] = 5
        family = dict(materials=[dict(material='Pkg.Materials.5')], module=dict(module=96, share=0.8),
                      heights=dict(crest=300), detailEvery=100000.0)
        got, numbers = belong.f1_kit(t, [0], family)
        self.assertEqual(got, [])
        self.assertEqual(numbers['details'], 4)


class Eyes(unittest.TestCase):
    """F3 and F4."""

    def test_a_brief_hides_which_picture_is_made(self):
        with tempfile.TemporaryDirectory() as d:
            pics = []
            for i in range(3):
                p = Path(d) / ('src%d.png' % i)
                p.write_bytes(b'png%d' % i)
                pics.append((p, i == 1))
            brief, key = belong.brief(pics, Path(d) / 'eyes', seed=4)
            text = brief.read_text(encoding='utf-8')
            keyed = json.loads(key.read_text(encoding='utf-8'))
            self.assertEqual(sorted(keyed), ['A', 'B', 'C'])
            self.assertEqual(sum(v['made'] for v in keyed.values()), 1)
            self.assertNotIn('src', text)
            listed = text.split('## The pictures')[1].split('## Questions')[0]
            self.assertNotIn('made', listed.lower())
            self.assertEqual(listed.count('.png'), 3)
            for q in belong.QUESTIONS:
                self.assertIn(q, text)

    def test_each_objection_lists_the_findings_of_its_checks(self):
        findings = [check.Finding('G4', check.JUDGE, 'a seam'), check.Finding('G5', check.MUST, 'through a wall')]
        rows = {o['what']: o for o in belong.objections(findings)}
        self.assertEqual(rows['a piece through a wall into a room']['mustBeNone'], 1)
        self.assertEqual(rows['a gap between a rim and a roof']['toJudge'], 1)
        self.assertEqual(rows['bare ground where a floor belongs']['toJudge'], 0)
        self.assertTrue(all(o['checks'] for o in belong.OBJECTIONS))


if __name__ == '__main__':
    unittest.main()
