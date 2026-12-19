"""The game's sight rule over static flags (tile_sight.py; research/native/line-of-sight.md, sections 2.3 and 3.1), on
made-up tile flags: the ray walk and its edge bits from either side, its ties, the hand-down onto a floor tile, the
reach, a soldier's sources from its cover word, and a lane up to its first closed edge. No package is read."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tile_rule  # noqa: E402
import tile_sight as ts  # noqa: E402

DIMS = (12, 12, 3)
N_BIT, S_BIT, E_BIT, W_BIT = 0x1, 0x2, 0x4, 0x8


def open_floor(dims=DIMS):
    """Every tile of level 0 a floor (which blocks sight down, and is blocked from above as the floor tile's own bits
    say), the levels over it open."""
    flags = {}
    for i in range(dims[0]):
        for j in range(dims[1]):
            flags[(i, j, 0)] = ts.FLOOR | ts.DOWN
    return flags


class Walk(unittest.TestCase):
    def test_an_open_ray_and_one_closed_by_either_tile(self):
        flags = open_floor()
        self.assertTrue(ts.walk(flags, (2, 2, 1), (8, 5, 1)))
        # a wall between x 4 and 5 along row 2: the bit on the tile left, or on the tile entered, closes it
        for t, bit in (((4, 2, 1), ts.SIGHT[(1, 0, 0)]), ((5, 2, 1), ts.SIGHT[(-1, 0, 0)])):
            with self.subTest(tile=t):
                f = dict(flags)
                f[t] = f.get(t, 0) | bit
                self.assertFalse(ts.walk(f, (2, 2, 1), (8, 2, 1)))
                self.assertTrue(ts.walk(f, (2, 3, 1), (8, 3, 1)))        # (the next row passes)

    def test_a_tie_steps_along_y_first(self):
        # a diagonal step from (5, 5) to (6, 6) goes through (5, 6) before (6, 6): closed when that edge is
        flags = open_floor()
        flags[(5, 5, 1)] = ts.SIGHT[(0, 1, 0)]
        self.assertFalse(ts.walk(flags, (5, 5, 1), (6, 6, 1)))
        flags = open_floor()
        flags[(5, 5, 1)] = ts.SIGHT[(1, 0, 0)]
        self.assertTrue(ts.walk(flags, (5, 5, 1), (6, 6, 1)))

    def test_a_floor_seen_from_above_by_the_hand_down(self):
        # a low wall on the floor tile's west edge closes the ray to it, which runs down into level 0 before it; the
        # ray to the tile over it is open, and the floor tile is marked when nothing closes the way down between them
        flags = open_floor()
        target = (6, 2, 0)
        flags[target] |= ts.SIGHT[(-1, 0, 0)]
        self.assertFalse(ts.walk(flags, (2, 2, 1), target))
        self.assertTrue(ts.walk(flags, (2, 2, 1), (6, 2, 1)))
        self.assertTrue(ts.sees(flags, DIMS, (2, 2, 1), target))
        flags[(6, 2, 1)] = ts.DOWN                                 # a slab between them
        self.assertFalse(ts.sees(flags, DIMS, (2, 2, 1), target))
        flags[(6, 2, 1)] = 0
        flags[target] &= ~ts.FLOOR                                 # (only a floor tile is handed down to)
        self.assertFalse(ts.sees(flags, DIMS, (2, 2, 1), target))

    def test_the_reach(self):
        self.assertTrue(ts.in_reach((0, 0, 0), (17, 0, 0)))
        self.assertFalse(ts.in_reach((0, 0, 0), (18, 0, 0)))
        self.assertFalse(ts.in_reach((0, 0, 0), (13, 13, 0)))     # (13 by 13 tiles across is beyond 27 metres)


class Sources(unittest.TestCase):
    def test_diagonal_steps_rotate_but_masks_stay_with_the_face_and_side(self):
        flags = open_floor()
        for e, left, right in zip(tile_rule.TABLE,
                                  [(5,6,16), (5,4,8), (4,5,2), (6,5,4)],
                                  [(4,5,8), (6,5,16), (5,4,4), (5,6,2)]):
            word = tile_rule.DIAGONAL | e['cover'] | e['left'] | e['right']
            sources = ts.viewer_sources(flags, DIMS, (5,5,0), word, tile_rule.TABLE)
            self.assertEqual({(5,5,1):1, **{(x,y,1):mask for x,y,mask in (left,right)}}, sources)

    def test_the_eye_and_the_step_outs_a_cover_word_allows(self):
        flags = open_floor()
        n = tile_rule.TABLE[0]
        # full cover toward +Y with its left step-out (+X), and toward -X (E) with its right one (-Y)
        word = N_BIT | n['left'] | E_BIT | tile_rule.TABLE[2]['right']
        self.assertEqual(ts.viewer_sources(flags, DIMS, (5, 5, 0), word, tile_rule.TABLE),
                         {(5, 5, 1): ts.EYE_MASK, (6, 5, 1): ts.PEEK_MASK[(1, 0)], (5, 4, 1): ts.PEEK_MASK[(0, -1)]})
        # a step-out over no floor is dropped, as the game drops it
        del flags[(6, 5, 0)]
        self.assertNotIn((6, 5, 1), ts.viewer_sources(flags, DIMS, (5, 5, 0), word, tile_rule.TABLE))
        self.assertIsNone(ts.step_out_tile(flags, DIMS, (5, 5, 0), (1, 0)))
        # the top level is its own eye
        self.assertEqual(ts.eye(DIMS, (5, 5, 2)), (5, 5, 2))

    def test_a_lane_up_to_its_first_closed_edge(self):
        flags = open_floor()
        self.assertEqual(ts.lane(flags, DIMS, (6, 5, 1), (0, 1)), [(6, j, 1) for j in range(6, 12)])
        self.assertEqual(ts.lane(flags, DIMS, (6, 8, 1), (0, 1)), [(6, 9, 1), (6, 10, 1), (6, 11, 1)])     # (the grid's edge)
        flags[(6, 8, 1)] = ts.SIGHT[(0, -1, 0)]          # the far tile's bit closes the edge as well as the near one's
        self.assertEqual(ts.lane(flags, DIMS, (6, 5, 1), (0, 1)), [(6, 6, 1), (6, 7, 1)])
        self.assertEqual(ts.lane(flags, DIMS, (6, 7, 1), (0, 1)), [])


if __name__ == '__main__':
    unittest.main()
