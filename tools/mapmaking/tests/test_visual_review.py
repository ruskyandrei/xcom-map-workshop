import unittest

import mapmaking_fixtures
import visual_review
import edit_fixtures as ef
import copy


class Pairs(unittest.TestCase):
    def test_movement_and_cover(self):
        first = dict(tiles=[[1, 1, 0, 1, True, 0, []], [2, 2, 0, 0, True, 0, []]])
        other = copy.deepcopy(first)
        other['tiles'][0][3] = 2
        other['tiles'][1][-1] = [[2, 3, 0, "step"]]
        self.assertEqual([(t['cover'], t['movement']) for t in visual_review.tile_changes(first, other)],
                         [(True, False), (False, True)])
        self.assertEqual(visual_review.tile_changes(first, first), [])

    def test_changed_positions(self):
        before = dict(added=[dict(actor='Crate_copy1', id='one', location=[3, 4, 5])])
        after = copy.deepcopy(before)
        after['added'][0]['location'][0] = 4.25
        self.assertEqual(visual_review.positions(None, before, after),
                         [dict(target='added:one', before=[3, 4, 5], after=[4.25, 4, 5])])
