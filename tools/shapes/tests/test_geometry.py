"""The shape checks' reading of a drawn shape (geometry.py) on made-up data: the drawn rule (what is shown, whatever
it does with shadows), rays that say what they met, open edges, even directions, envelopes."""
from pathlib import Path
import math
import sys
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shapes_fixtures as fx  # noqa: E402
import geometry  # noqa: E402


class DrawnRule(unittest.TestCase):
    """What is drawn is every shown mesh component, whatever it does with shadows."""

    def setUp(self):
        self.p = fx.StandIn({
            'panel': ('XComLevelActor', {}, [('mesh', 'StaticMeshComponent', 7, {'CastShadow': False})]),
            'ghost': ('XComLevelActor', {}, [('mesh', 'StaticMeshComponent', 7,
                                              {'HiddenGame': True, 'bCastHiddenShadow': True})]),
            'hidden actor': ('XComLevelActor', {'bHidden': True}, [('mesh', 'StaticMeshComponent', 7, {})]),
            'door': ('XComInteractiveLevelActor', {}, [('leaf', 'SkeletalMeshComponent', 9, {}),
                                                       ('empty', 'StaticMeshComponent', 0, {})]),
            'debris': ('XComDestructibleActor', {}, [('bits', 'XComDebrisStaticMeshComponent', 7, {}),
                                                     ('body', 'StaticMeshComponent', 7, {})]),
            'volume': ('XComFloorVolume', {}, [('brush', 'StaticMeshComponent', 7, {})]),
        })

    def drawn(self):
        import native_copy
        with mock.patch.object(native_copy, 'level_actors', lambda p: p.level):
            return [(self.p.name(a), self.p.name(c), k) for a, c, k in geometry.drawn_components(self.p, self.p)]

    def test_a_panel_with_shadows_off_is_drawn_and_a_hidden_shadow_caster_is_not(self):
        got = self.drawn()
        names = [a for a, _, _ in got]
        self.assertIn('panel', names)
        self.assertNotIn('ghost', names)
        self.assertNotIn('hidden actor', names)
        self.assertNotIn('volume', names)

    def test_a_door_is_drawn_by_its_skeletal_mesh_and_debris_is_not(self):
        got = self.drawn()
        self.assertIn(('door', 'door.leaf', 'skeletal'), got)
        self.assertNotIn(('door', 'door.empty', 'static'), got)
        self.assertIn(('debris', 'debris.body', 'static'), got)
        self.assertNotIn(('debris', 'debris.bits', 'static'), got)


class Doubled(unittest.TestCase):
    """A face drawn on both sides as two triangles back to back counts as two-sided."""

    def test_a_reversed_twin_is_found_and_a_copy_or_a_face_apart_is_not(self):
        a = np.array([[[0, 0, 0], [10, 0, 0], [0, 10, 0]]], float)
        apart = a + [0, 0, 5]
        self.assertEqual(geometry.doubled(np.concatenate([a, a[:, ::-1], apart])).tolist(), [True, True, False])
        self.assertEqual(geometry.doubled(np.concatenate([a, a])).tolist(), [False, False])
        self.assertEqual(geometry.doubled(np.zeros((0, 3, 3))).tolist(), [])


class Rays(unittest.TestCase):
    def test_a_ray_says_the_piece_and_the_side_it_met(self):
        scene = geometry.Scene.made_up(fx.room())
        got = scene.rays().hit([[240, 240, 100], [240, 240, 300]], [[1, 0, 0], [0, 0, -1]])
        self.assertEqual([scene.pieces[k].name for k in got['piece']], ['wall +x', 'roof'])
        # from inside the room meets the walls' fronts; from over it, the roof's back
        self.assertEqual(got['front'].tolist(), [True, False])
        np.testing.assert_allclose(got['distance'], [240, 60], atol=1e-3)

    def test_seen_says_whether_a_point_is_in_sight(self):
        scene = geometry.Scene.made_up(fx.room())
        ok = scene.rays().seen([[240, 240, 100], [240, 240, 100]], [[400, 400, 100], [600, 240, 100]])
        self.assertEqual(ok.tolist(), [True, False])

    def test_subset_and_extra_keep_pieces_apart(self):
        scene = geometry.Scene.made_up(fx.room())
        sub = scene.subset(lambda pc: pc.name.startswith('wall'))
        self.assertEqual(len(sub.pieces), 4)
        more = sub.with_extra('ground', fx.rect(2, 0.0, -100, 600, -100, 600, 1))
        self.assertEqual(more.pieces[-1].kind, 'extra')
        self.assertEqual(int((more.owner == 4).sum()), 2)


class Directions(unittest.TestCase):
    def test_even_directions_are_unit_and_spread(self):
        d = geometry.even_directions(2000)
        np.testing.assert_allclose(np.linalg.norm(d, axis=1), 1.0, atol=1e-9)
        self.assertLess(abs(d.mean(0)).max(), 0.01)
        self.assertAlmostEqual(math.degrees(geometry.spacing(2000)), 4.54, places=1)


class Envelopes(unittest.TestCase):
    def test_a_ray_leaves_a_union_of_boxes_where_the_last_one_it_runs_through_ends(self):
        env = geometry.Envelope([(np.zeros(3), np.array([100.0, 100, 100])),
                                 (np.array([90.0, 0, 0]), np.array([300.0, 100, 100]))], grow=(0, 0, 0))
        got = env.exit([[50, 50, 50], [50, 50, 50], [500, 50, 50]], [[1, 0, 0], [0, 1, 0], [1, 0, 0]])
        np.testing.assert_allclose(got, [250, 50, 0])

    def test_a_ray_does_not_jump_a_gap_between_boxes(self):
        env = geometry.Envelope([(np.zeros(3), np.array([100.0, 100, 100])),
                                 (np.array([200.0, 0, 0]), np.array([300.0, 100, 100]))], grow=(0, 0, 0))
        np.testing.assert_allclose(env.exit([[50, 50, 50]], [[1, 0, 0]]), [50])
        self.assertTrue(env.contains([[250, 50, 50]])[0])
        self.assertFalse(env.contains([[150, 50, 50]])[0])


class OpenEdges(unittest.TestCase):
    def test_a_closed_box_has_none_and_one_without_its_lid_has_one_loop(self):
        box = np.concatenate(list(fx.room().values()))
        segs, _, nonmanifold = geometry.open_edges(box)
        self.assertEqual(len(segs), 0)
        self.assertEqual(nonmanifold, 0)
        lidless = np.concatenate(list(fx.room(roof=False).values()))
        segs, owner, _ = geometry.open_edges(lidless)
        self.assertEqual(len(segs), 4)
        self.assertTrue(np.allclose(segs[:, :, 2], 240))
        self.assertEqual(len(geometry.runs(segs)), 1)
        self.assertAlmostEqual(float(np.linalg.norm(segs[:, 1] - segs[:, 0], axis=1).sum()), 4 * 480)

    def test_corners_a_hair_apart_are_welded(self):
        a = fx.rect(2, 0.0, 0, 10, 0, 10, 1)
        b = fx.rect(2, 0.0, 10.01, 20, 0, 10, 1)
        segs, _, _ = geometry.open_edges(np.concatenate([a, b]), tolerance=0.05)
        self.assertEqual(len(segs), 6)        # the shared side is closed: two squares' outline only

    def test_the_nearest_point_on_a_triangle(self):
        tri = np.array([[[0, 0, 0], [10, 0, 0], [0, 10, 0]]], float)
        d, q, k = geometry.nearest_on_triangles([[2, 2, 5], [20, 0, 0], [-3, -4, 0]], tri)
        np.testing.assert_allclose(d, [5, 10, 5])
        np.testing.assert_allclose(q[1], [10, 0, 0])


if __name__ == '__main__':
    unittest.main()
