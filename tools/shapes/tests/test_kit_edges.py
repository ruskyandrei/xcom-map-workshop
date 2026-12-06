"""kit.py's open edges, their runs, sockets and density on made-up pieces (kit_fixtures): a vault's rim is one loop
cut into its two ends and two feet; an open tube's two rims are planar loops facing away from it; a box has none;
an edge closed by a neighbour or by the piece's own other faces says so; two tubes stood end to end fit (and are
joined), a narrower one fits neither; a piece's texels a unit by its texture's size and its lightmap's."""
import math
import unittest

import numpy as np

import kit_fixtures as fx
import kit  # noqa: E402  (kit_fixtures puts tools/shapes on the path)


class OpenEdges(unittest.TestCase):
    def test_a_closed_box_has_none(self):
        self.assertEqual(kit.edges(fx.box()), [])

    def test_a_tube_has_two_planar_rims_facing_away(self):
        loops = kit.edges(fx.tube(), 'piece')
        self.assertEqual(len(loops), 2)
        for L in loops:
            self.assertTrue(L['closed'])
            self.assertTrue(L['plane']['planar'])
            self.assertAlmostEqual(L['length'], 2 * 32 * 50 * math.sin(math.pi / 32), places=2)
            z = L['plane']['point'][2]
            # the normal goes the way the surface would go on past the rim: up at the top, down at the bottom
            self.assertAlmostEqual(L['plane']['normal'][2], 1.0 if z > 50 else -1.0, places=6)
            self.assertAlmostEqual(L['outward'][2], 1.0 if z > 50 else -1.0, places=6)
            self.assertEqual(L['size']['width'], 100.0)
            self.assertEqual(len(L['runs']), 1)
            self.assertTrue(L['runs'][0]['closed'])
            self.assertEqual(L['closedBy'], [])
            self.assertEqual(len(L['uv']), len(L['points']))

    def test_a_vault_rim_cut_into_ends_and_feet(self):
        loops = kit.edges(fx.vault())
        self.assertEqual(len(loops), 1)
        L = loops[0]
        self.assertTrue(L['closed'])
        self.assertFalse(L['plane']['planar'])
        self.assertAlmostEqual(L['length'], 400 + 2 * 24 * 100 * 2 * math.sin(math.pi / 48), places=2)
        runs = L['runs']
        self.assertEqual(len(runs), 4)
        lengths = sorted(r['length'] for r in runs)
        self.assertAlmostEqual(lengths[0], 200.0, places=3)
        self.assertAlmostEqual(lengths[1], 200.0, places=3)
        ends = [r for r in runs if r['length'] > 250]
        for r in ends:
            self.assertTrue(r['plane']['planar'])
            y = r['plane']['point'][1]
            # an end's way on is along the run, away from the vault
            self.assertAlmostEqual(r['plane']['normal'][1], 1.0 if y > 100 else -1.0, places=5)
            self.assertEqual(len(r['uv']), len(r['points']))
            self.assertEqual(len(r['slots']), len(r['points']) - 1)
        feet = [r for r in runs if r['length'] < 250]
        for r in feet:
            # a foot's surface would go on downward
            self.assertLess(r['outward'][2], -0.99)
        # the cut across its middle, square to the edge: the vault's half section, ending at the edge
        self.assertIn('across', L)

    def test_an_edge_closed_by_a_neighbour_or_its_own_faces(self):
        floor = fx.box((300.0, 400.0, 10.0), name='Floor')
        floor.matrix = np.eye(4)
        floor.matrix[:3, 3] = (-150.0, -100.0, -10.0)
        L = kit.edges(fx.vault(), neighbours=[floor])[0]
        names = [c['piece'] for c in L['closedBy']]
        self.assertIn('Floor', names)
        share = next(c['share'] for c in L['closedBy'] if c['piece'] == 'Floor')
        self.assertGreater(share, 0.2)          # the feet lie on the floor; the ends stand clear of it

    def test_corners_ignore_a_chamfer(self):
        # a square with one corner cut by a chamfer of a unit: four corners, the chamfer counted as one
        pts = [(0, 0, 0), (100, 0, 0), (100, 99, 0), (99, 100, 0), (0, 100, 0)]
        self.assertEqual(len(kit.corners(pts, True)), 4)

    def test_a_mirrored_piece_edges_in_the_world(self):
        piece = fx.tube()
        piece.matrix = np.diag([-1.0, 1.0, 1.0, 1.0])
        loops = kit.edges(piece)
        self.assertEqual(len(loops), 2)
        top = next(L for L in loops if L['plane']['point'][2] > 50)
        self.assertAlmostEqual(top['plane']['normal'][2], 1.0, places=6)


class Sockets(unittest.TestCase):
    def test_tubes_end_to_end_fit_and_are_joined(self):
        a = fx.tube(name='A')
        b = fx.moved(fx.tube(name='B'), (0.0, 0.0, 100.0), yaw=30.0, name='B')
        c = fx.moved(fx.tube(radius=40.0, name='C'), (500.0, 0.0, 0.0), name='C')
        result = kit.sockets([a, b, c])
        fits = result['fits']
        self.assertEqual({(f['a'], f['b']) for f in fits}, {('A', 'B')})
        joined = [f for f in fits if f['joined']]
        self.assertEqual(len(joined), 1)
        self.assertLess(joined[0]['apart'], 1.0)
        self.assertEqual(len(result['edges']['C']), 2)

    def test_edge_match_of_an_open_line_either_way(self):
        line = np.array([[0, 0, 0], [50, 0, 0], [100, 30, 0]], float)
        moved = line[::-1] @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float).T + [5, 5, 5]
        rms, apart, way = kit.edge_match((line, False), (moved, False))
        self.assertLess(rms, 1e-6)
        self.assertEqual(way, 'reversed')
        self.assertGreater(apart, 1.0)


class Density(unittest.TestCase):
    def test_texels_a_unit_by_texture_and_lightmap(self):
        d = kit.density(fx.vault())
        s = d['slots'][0]
        self.assertAlmostEqual(s['area'], 200 * 24 * 100 * 2 * math.sin(math.pi / 48), delta=1.0)
        # u: one repeat a 300 units of a texture 1024 wide; v: one a 600 of one 512 high
        self.assertAlmostEqual(s['texelsPerUnit']['u'][1], 1024 / 300.0, places=2)
        self.assertAlmostEqual(s['texelsPerUnit']['v'][1], 512 / 600.0, delta=0.01)
        self.assertAlmostEqual(s['worldPerRepeat']['u'], 300.0, places=0)
        # the lightmap: 64 texels along 200 units, 32 round about 314: the geometric mean
        self.assertAlmostEqual(d['lightmap']['texelsPerUnit'][1], math.sqrt(64 / 200.0 * 32 / 313.9), delta=0.01)

    def test_no_texture_known_gives_repeats_alone(self):
        d = kit.density(fx.tube())
        self.assertNotIn('texelsPerUnit', d['slots'][0])
        self.assertIsNone(d['lightmap'])
        self.assertAlmostEqual(d['slots'][0]['worldPerRepeat']['v'], 200.0, places=1)


class Gradients(unittest.TestCase):
    def test_a_plane_mapped_flat(self):
        pos = np.array([[0, 0, 0], [100, 0, 0], [0, 50, 0]], float)
        uv = np.array([[0, 0], [1, 0], [0, 2]], float)
        gu, gv, area = kit.gradients(pos, uv, np.array([[0, 1, 2]]))
        self.assertTrue(np.allclose(gu[0], [0.01, 0, 0]))
        self.assertTrue(np.allclose(gv[0], [0, 0.04, 0]))
        self.assertAlmostEqual(area[0], 2500.0)


if __name__ == '__main__':
    unittest.main()
