"""A made wall's brick chunks and debris piles follow its own fracture pattern."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wall_debris as debris  # noqa: E402


class BrokenRim(unittest.TestCase):
    def test_a_map_with_no_brick_resources_finishes_without_writing(self):
        from types import SimpleNamespace
        decorations = debris.Decorations(None, SimpleNamespace(by_name={}), None)
        self.assertEqual(decorations.wall(None, None, None, None, None, None, None, 0), {})
        decorations.finish()

    def test_rotated_shards_cannot_pierce_the_top_cap_or_intact_ends(self):
        from itertools import product
        extent = np.array([35, 41, 8])
        tips = np.array([[*(extent * signs), 1] for signs in product((-1, 1), repeat=3)])
        fragments = [dict(box=[96*i, 96*(i+1), -28, 28, -16, 84]) for i in range(12)]
        body = dict(x0=6, x1=1145, y0=-10, y1=10, lean=[1, -0.5], cap=dict(height=12, start=6, end=7))
        chunks, _ = debris.layout(fragments, [[]]*12, np.eye(4), np.eye(4), body=body, chunk_extent=extent)
        self.assertEqual(len(chunks), 12)
        for _, matrix in chunks:
            x, y, z = (tips @ matrix)[:, :3].T
            self.assertGreaterEqual((x - y).min(), 6.49)
            self.assertLessEqual((x + 0.5 * y).max(), 1144.51)
            self.assertLessEqual(abs(y).max(), 10)
            self.assertGreaterEqual(z.min(), -15.500001)
            self.assertLessEqual(z.max(), 71.500001)
        self.assertGreater((tips @ chunks[0][1])[:, 0].max(), 96)  # still reaches into a break

    def test_hidden_fragments_light_only_the_surviving_edge_and_piles_start_off(self):
        fragments = [dict(box=[0, 48, -8, 8, 0, 48]), dict(box=[48, 96, -8, 8, 0, 48]),
                     dict(box=[96, 144, -8, 8, 48, 96]), dict(box=[144, 192, -8, 8, 0, 96], post=True)]
        transform = np.array([[0, -1, 0, 32], [1, 0, 0, 40], [0, 0, 1, 56], [0, 0, 0, 1]])
        volume = np.diag([0.72, 0.94, 0.67, 1.0])
        volume[:3, 3] = [11, 20, 40]
        columns = [dict(box=[24, 40, 40, 88, -192, 0], frags=[(0, 56)]),
                   dict(box=[24, 40, 40, 88, 0, 192], frags=[(0, 56)]),
                   dict(box=[24, 40, 88, 136, 0, 192], frags=[(2, 104)])]
        chunks, piles = debris.layout(fragments, [[1], [0], [], []], transform, np.linalg.inv(volume), gone=[1], columns=columns)
        self.assertEqual([b for b, _ in chunks], [debris.DRAWN, 1, 2])
        self.assertEqual([b for b, _ in piles], [1])
        np.testing.assert_allclose(volume @ piles[0][1][3], [32, 64, 59.8, 1])
        np.testing.assert_allclose(volume @ chunks[0][1][3], [32, 64, 80, 1])
        self.assertGreater(np.linalg.det(chunks[0][1]), 0)

    def test_caps_and_unrecognised_native_tables_are_skipped(self):
        self.assertEqual(debris.layout([dict(box=[0, 96, -8, 8, 0, 12])], [[]], np.eye(4), np.eye(4)), ([], []))
        self.assertIsNone(debris.tables(bytes(11), 0))
        self.assertIsNone(debris.tables(bytes(13), 0))
        self.assertIsNone(debris.tables(b'\xff'*12, 0))
