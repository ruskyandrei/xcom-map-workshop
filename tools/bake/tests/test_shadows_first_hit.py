"""The occluder's first-hit query (shadows.Occluder.first_hit): which triangle a ray meets first, its piece, how far,
and whether it met the triangle's front or its back, on made-up triangles wound as caster_triangles winds them."""
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import shadows  # noqa: E402


def square(z, half=10.0, up=True):
    """Two triangles of a square at height z whose front (cross(v1 - v0, v2 - v0)) faces up, or down."""
    a, b, c, d = (-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)
    tris = np.array([[a, b, c], [a, c, d]], np.float32)
    return tris if up else tris[:, ::-1].copy()


class FirstHit(unittest.TestCase):
    def setUp(self):
        # piece 7 a square facing up at 50, piece 9 one facing down at 100
        self.tris = np.concatenate([square(50.0), square(100.0, up=False)])
        self.occ = shadows.Occluder(self.tris, owners=[7, 7, 9, 9])

    def test_the_nearest_triangle_its_piece_distance_and_side(self):
        got = self.occ.first_hit([[0, 0, 0], [0, 0, 75], [0, 0, 200], [0, 0, 75], [50, 0, 0]],
                                 [[0, 0, 1], [0, 0, -2], [0, 0, -1], [0, 0, 1], [0, 0, 1]])
        self.assertEqual(got['piece'].tolist(), [7, 7, 9, 9, -1])
        self.assertTrue((got['triangle'][:4] >= 0).all())
        self.assertEqual(got['triangle'][4], -1)
        np.testing.assert_allclose(got['distance'][:4], [50, 25, 100, 25], atol=1e-3)
        self.assertTrue(np.isinf(got['distance'][4]))
        # from below the up-facing square meets its back, from above its front; the down-facing one the reverse
        self.assertEqual(got['front'].tolist(), [False, True, False, True, False])
        np.testing.assert_allclose(got['point'][1], [0, 0, 50], atol=1e-3)

    def test_far_bounds_the_search_and_no_owners_gives_no_piece(self):
        occ = shadows.Occluder(self.tris)
        got = occ.first_hit([[0, 0, 0]], [[0, 0, 1]], far=40.0)
        self.assertEqual(got['triangle'].tolist(), [-1])
        self.assertEqual(got['piece'].tolist(), [-1])
        np.testing.assert_allclose(got['point'][0], [0, 0, 40])
        got = occ.first_hit([[0, 0, 0]], [[0, 0, 1]])
        self.assertEqual(got['piece'].tolist(), [-1])
        self.assertGreaterEqual(got['triangle'][0], 0)

    def test_an_empty_scene_meets_nothing_and_blocked_is_unchanged(self):
        occ = shadows.Occluder(np.zeros((0, 3, 3), np.float32), owners=[])
        got = occ.first_hit(np.zeros((3, 3)), [0, 0, 1])
        self.assertEqual(got['triangle'].tolist(), [-1, -1, -1])
        self.assertEqual(self.occ.blocked([[0, 0, 0]], [[0, 0, 60]]).tolist(), [True])

    def test_owners_must_match_the_triangles(self):
        with self.assertRaises(ValueError):
            shadows.Occluder(self.tris, owners=[1, 2])
        with self.assertRaises(ValueError):
            self.occ.first_hit([[0, 0, 0]], [[0, 0, 0]])


if __name__ == '__main__':
    unittest.main()
