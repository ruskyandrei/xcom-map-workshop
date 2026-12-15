"""Regression cases for the static preview. The game alone can confirm unit outcomes."""
import unittest

from tactical_fixtures import crossing, grid, tile_links, tile_rule
import tile_sight


class TacticalReference(unittest.TestCase):
    def test_corner_and_crossing(self):
        m = crossing()
        t = (3, 4, 0)
        self.assertEqual(['N', 'E'], [e['name'] for e in tile_rule.TABLE if m.cover[t] & e['cover']])
        self.assertTrue(m.static[6, 4, 0] & tile_links.RAMP)
        self.assertTrue(m.cover[5, 4, 0] & tile_rule.DIAGONAL)
        self.assertEqual([9, 2, 4, 5], [l['types'][0] for row in m.floor.values()
                                       for l in row['links'] if l['types']])
        self.assertFalse(m.floor[9, 4, 0]['links'])

    def test_window_then_wall(self):
        m = grid()
        m.static[3, 4, 0] |= 0x100
        a, b = (3, 4, 1), (4, 4, 1)
        self.assertTrue(tile_sight.sees(m.static, m.dims, a, b))
        m.static[a] = 0x100
        self.assertFalse(tile_sight.sees(m.static, m.dims, a, b))
