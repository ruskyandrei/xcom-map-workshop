"""A model's collision (model_collision.py; the asset library plan, 6.5) and the tiles it forecasts (model_tiles.py):
the file's helpers (a hull, a box, a turned or skewed box, a degenerate or unmatched one, the limit of 64), filled boxes
(a box made exact, a doorway kept or closed by the cell, a leak, a thin sheet, the grid's and the boxes' bounds at the
limit and one over), a true hull round each part (exact, built up with its miss, a flat part with none), the scale
baked in (a mirror, an uneven scale), and the Build's tile emulation on the solids: a flat-topped block with Floor off
and on, a doorway, a thin sheet, an arch and an overhang, at two grid offsets, a fractional turn, a mirror and an uneven
scale. Every model is made in code."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fixtures import parts_model  # noqa: E402
import asset_model  # noqa: E402
import made_model  # noqa: E402
import model_collision as mc  # noqa: E402
import model_file  # noqa: E402
import model_tiles  # noqa: E402


def box_tris(lo, hi):
    """The twelve triangles of the box lo..hi (game units), wound to face out."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    c = np.array([[(lo, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)])
    out = []
    for a, b, cc, d in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        out += [[c[a], c[b], c[cc]], [c[a], c[cc], c[d]]]
    return np.array(out)


def sheet_tris(x, y0, y1, z0, z1):
    """A sheet of no thickness across x (two triangles)."""
    a, b, c, d = (x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)
    return np.array([[a, b, c], [a, c, d]], float)


def doorway(width=64, height=128):
    """A wall 192 long, 16 thick and 192 high along x, with a door `width` wide and `height` high from x = 64."""
    return np.concatenate([box_tris((0, 0, 0), (64, 16, 192)), box_tris((64 + width, 0, 0), (192 + width - 64, 16, 192)),
                           box_tris((64, 0, height), (64 + width, 16, 192))])


def arch(span=96, rise=144, steps=12):
    """A wall 16 thick with a round-headed opening `span` wide from x = 48: its head a half circle in `steps` pieces."""
    parts = [box_tris((0, 0, 0), (48, 16, 192)), box_tris((48 + span, 0, 0), (96 + span, 16, 192))]
    r = span / 2.0
    spring = rise - r
    for k in range(steps):
        a0, a1 = math.pi * k / steps, math.pi * (k + 1) / steps
        x0, x1 = sorted((48 + r - r * math.cos(a0), 48 + r - r * math.cos(a1)))
        z = spring + r * min(math.sin(a0), math.sin(a1))
        parts.append(box_tris((x0, 0, z), (x1, 16, 192)))
    return np.concatenate(parts)


def geo_of(tris, parts=None):
    """A geometry asset_model would give for triangles in the asset's frame (one part, unless `parts`)."""
    n = len(tris)
    return dict(positions=np.asarray(tris, float), part=np.zeros(n, np.int64) if parts is None else np.asarray(parts),
                parts=['Body'] if parts is None else ['P%d' % k for k in range(int(max(parts)) + 1)], helpers=[])


def placed_boxes(tris, cell=24, scale=(1, 1, 1)):
    return mc.placed(mc.make(geo_of(tris), dict(mode='boxes', cell=cell)), scale)


class FilledBoxes(unittest.TestCase):
    def test_a_box_is_one_box_drawn_in_to_its_faces(self):
        for cell in mc.CELLS:
            made = mc.make(geo_of(box_tris((0, 0, 0), (128, 256, 64))), dict(mode='boxes', cell=cell))
            self.assertEqual(len(made['pieces']), 1, cell)
            p = made['pieces'][0]
            self.assertTrue(np.allclose(p['lo'], [0, 0, 0], atol=1e-6) and np.allclose(p['hi'], [128, 256, 64], atol=1e-6))
            self.assertEqual((made['leaks'], made['closed']), ([], []))

    def test_a_doorway_stays_open_at_a_fine_cell_and_a_coarse_one_closes_it_saying_so(self):
        for cell in (12, 24):
            made = mc.make(geo_of(doorway()), dict(mode='boxes', cell=cell))
            inside = [p for p in made['pieces'] if p['lo'][0] < 96 < p['hi'][0] and p['lo'][2] < 64]
            self.assertEqual(inside, [], cell)
            lintel = [p for p in made['pieces'] if p['lo'][0] <= 96 <= p['hi'][0]]
            self.assertEqual(min(p['lo'][2] for p in lintel), 128.0, cell)          # (its underside drawn in)
            self.assertEqual(made['closed'], [], cell)
        made = mc.make(geo_of(doorway()), dict(mode='boxes', cell=48))
        self.assertTrue(any(p['lo'][0] < 96 < p['hi'][0] and p['lo'][2] < 64 for p in made['pieces']))
        self.assertTrue(made['closed'])
        self.assertIn('collision-closed', [n['code'] for n in made['notes']])
        lo, hi = made['closed'][0]['box']
        self.assertTrue(lo[0] >= 64 and hi[0] <= 128 and lo[2] < 64)

    def test_a_hollow_open_through_a_narrow_gap_is_named_a_leak(self):
        # a closed crate of walls 8 thick, a hole 40 by 40 in its top: the flood comes in, the crate is a shell
        walls = [box_tris((0, 0, 0), (200, 200, 8)), box_tris((0, 0, 0), (8, 200, 200)),
                 box_tris((192, 0, 0), (200, 200, 200)), box_tris((0, 0, 0), (200, 8, 200)),
                 box_tris((0, 192, 0), (200, 200, 200)), box_tris((0, 0, 192), (80, 200, 200)),
                 box_tris((120, 0, 192), (200, 200, 200)), box_tris((80, 0, 192), (120, 80, 200)),
                 box_tris((80, 120, 192), (120, 200, 200))]
        made = mc.make(geo_of(np.concatenate(walls)), dict(mode='boxes', cell=12))
        self.assertTrue(made['leaks'])
        self.assertIn('collision-leak', [n['code'] for n in made['notes']])
        lo, hi = made['leaks'][0]['box']
        self.assertTrue(lo[0] > 0 and hi[0] < 200 and lo[2] > 0 and hi[2] < 200)
        # with the hole closed, the crate is filled solid
        whole = [w for w in walls[:5]] + [box_tris((0, 0, 192), (200, 200, 200))]
        made = mc.make(geo_of(np.concatenate(whole)), dict(mode='boxes', cell=12))
        self.assertEqual((len(made['pieces']), made['leaks']), (1, []))

    def test_a_thin_sheet_gets_a_thin_box_about_it(self):
        made = mc.make(geo_of(sheet_tris(50, 0, 192, 0, 128)), dict(mode='boxes', cell=24))
        self.assertEqual(len(made['pieces']), 1)
        p = made['pieces'][0]
        self.assertAlmostEqual(p['hi'][0] - p['lo'][0], mc.THIN)
        self.assertAlmostEqual((p['hi'][0] + p['lo'][0]) / 2, 50.0)

    def test_the_grid_is_bounded_before_it_is_made_at_the_limit_and_one_over(self):
        # 0 to 240 is cells 0 to 10 (a face on a cell's side touches both), an empty cell more each way: 13 a side
        tris = box_tris((0, 0, 0), (240, 240, 240))
        n = 13 ** 3
        self.assertIsNone(mc.grid_problem(tris, 24, dict(cells=n)))
        self.assertEqual(len(mc.make(geo_of(tris), dict(mode='boxes', cell=24), dict(cells=n))['pieces']), 1)
        problem = mc.grid_problem(tris, 24, dict(cells=n - 1))
        self.assertEqual(problem[0], 'limit-collision-grid')
        self.assertEqual(problem[2:], (n - 1, n))
        with self.assertRaises(mc.CollisionError) as refused:
            mc.make(geo_of(tris), dict(mode='boxes', cell=24), dict(cells=n - 1))
        self.assertEqual((refused.exception.numbers['limit'], refused.exception.numbers['found']), (n - 1, n))
        self.assertIn('48', str(refused.exception))         # (the remedy: a larger cell)

    def test_the_boxes_are_bounded_at_the_limit_and_one_over(self):
        tris = np.concatenate([box_tris((k * 96 + 4, 4, 4), (k * 96 + 20, 20, 20)) for k in range(5)])    # five apart
        self.assertEqual(len(mc.make(geo_of(tris), dict(mode='boxes', cell=24), dict(boxes=5))['pieces']), 5)
        with self.assertRaises(mc.CollisionError) as refused:
            mc.make(geo_of(tris), dict(mode='boxes', cell=24), dict(boxes=4))
        self.assertEqual(refused.exception.code, 'limit-collision-boxes')
        self.assertEqual((refused.exception.numbers['limit'], refused.exception.numbers['found']), (4, 5))

    def test_a_cell_the_asset_cant_set_is_refused(self):
        with self.assertRaises(ValueError):
            mc.make(geo_of(box_tris((0, 0, 0), (24, 24, 24))), dict(mode='boxes', cell=30))

    def test_a_placements_scale_is_baked_in_and_a_mirror_swaps_a_boxs_ends(self):
        made = mc.make(geo_of(box_tris((10, 20, 0), (110, 60, 64))), dict(mode='boxes', cell=24))
        (lo, hi), = mc.placed(made, [-1, 2, 0.5])
        self.assertEqual([round(v, 6) for v in lo + hi], [-110, 40, 0, -10, 120, 32])


class Hulls(unittest.TestCase):
    def test_a_box_parts_hull_is_its_eight_corners_exactly(self):
        tris = np.concatenate([box_tris((0, 0, 0), (64, 64, 64)), box_tris((100, 0, 0), (164, 32, 200))])
        made = mc.make(geo_of(tris, [0] * 12 + [1] * 12), dict(mode='hulls'))
        self.assertEqual([len(p['points']) for p in made['pieces']], [8, 8])
        self.assertEqual([p['miss'] for p in made['pieces']], [0.0, 0.0])
        e = mc.placed(made, [1, 1, 1])[1]
        lo, hi, _ = e['ElemBox']
        self.assertEqual([round(v) for v in lo + hi], [100, 0, 0, 164, 32, 200])

    def test_a_round_part_is_built_up_to_its_most_corners_and_says_how_near(self):
        rng = np.random.default_rng(7)
        pts = rng.normal(size=(2400, 3))
        pts = pts / np.linalg.norm(pts, axis=1)[:, None] * 100
        tris = pts.reshape(-1, 3, 3)
        made = mc.make(geo_of(tris), dict(mode='hulls'))
        p, = made['pieces']
        self.assertEqual(len(p['points']), mc.HULL_POINTS)
        self.assertGreater(p['miss'], 0)
        self.assertIn('collision-hull-built', [n['code'] for n in made['notes']])
        # (no corner of the part lies farther outside the hull than it says)
        from scipy.spatial import ConvexHull
        h = ConvexHull(np.array(p['points']))
        worst = (pts @ h.equations[:, :3].T + h.equations[:, 3]).max()
        self.assertLessEqual(worst, p['miss'] + 0.01)

    def test_a_flat_part_has_none_and_says_why(self):
        made = mc.make(geo_of(sheet_tris(0, 0, 96, 0, 96)), dict(mode='hulls'))
        self.assertEqual(made['pieces'], [])
        self.assertIn('collision-part-flat', [n['code'] for n in made['notes']])
        self.assertIn('collision-none', [n['code'] for n in made['notes']])

    def test_a_hull_faces_out_under_a_mirror_and_an_uneven_scale(self):
        made = mc.make(geo_of(box_tris((0, 0, 0), (64, 32, 16))), dict(mode='hulls'))
        for scale in ([1, 1, 1], [-1, 1, 1], [2, -0.5, 3], [-1, -1, -1]):
            e, = mc.placed(made, scale)
            verts = np.array(e['VertexData'])
            for w, *n in e['FacePlaneData']:
                self.assertTrue((verts @ np.array(n) - w <= 0.01).all(), scale)
            centre = verts.mean(0)
            self.assertTrue(all(float(np.array(n) @ centre) - w < 0 for w, *n in e['FacePlaneData']), scale)


class GivenHelpers(unittest.TestCase):
    def geo(self, helpers, parts=(('Body', (2, 1, 2), (0, 0, 0)),)):
        return asset_model.geometry(dict(size=1, pivot=[0, 0, 0], collision=dict(mode='given')),
                                    parts_model(list(parts), helpers))

    def test_a_ucx_is_a_hull_and_a_ubx_on_the_axes_a_box_and_neither_is_drawn(self):
        g = self.geo([('UCX_Body_01', (1, 1, 1), (0, 0, 0)), ('UBX_Body_02', (1, 0.5, 1), (1, 0, 1))])
        self.assertEqual(g['parts'], ['Body'])
        self.assertEqual(g['triangles'], 12)
        kinds = [p['kind'] for p in g['collision']['pieces']]
        self.assertEqual(kinds, ['hull', 'box'])
        box = g['collision']['pieces'][1]
        self.assertEqual([round(v) for v in box['lo'] + box['hi']], [64, 64, 0, 128, 128, 32])

    def test_a_turned_box_is_a_hull_of_its_corners_and_a_skewed_one_a_hull_with_a_note(self):
        turn = dict(rotation=[0, math.sin(math.pi / 8), 0, math.cos(math.pi / 8)])
        g = self.geo([('UBX_Body_01', (1, 1, 1), (0, 0, 0), turn)])
        p, = g['collision']['pieces']
        self.assertEqual((p['kind'], len(p['points'])), ('hull', 8))
        self.assertIn('collision-helper-turned', [n['code'] for n in g['collision']['notes']])
        # a box turned under a parent scaled unevenly: skewed
        made = asset_model.geometry(dict(size=1, pivot=[0, 0, 0], collision=dict(mode='given')), _skewed_helper())
        self.assertEqual([p['kind'] for p in made['collision']['pieces']], ['hull'])
        self.assertIn('collision-helper-skewed', [n['code'] for n in made['collision']['notes']])

    def test_a_degenerate_or_unmatched_helper_is_left_out_and_named(self):
        g = self.geo([('UCX_Body_01', (1, 0, 1), (0, 0, 0)), ('UCX_Other_01', (1, 1, 1), (0, 0, 0)),
                      ('UBX_Body_02', (1, 1, 1), (0, 0, 0))])
        self.assertEqual([p['kind'] for p in g['collision']['pieces']], ['box'])
        codes = [n['code'] for n in g['notes']]
        self.assertIn('helper-degenerate', codes)
        self.assertIn('helper-unmatched', codes)

    def test_sixty_four_helpers_are_taken_and_sixty_five_refused_with_both_numbers(self):
        helpers = [('UBX_Body_%02d' % k, (0.1, 0.1, 0.1), (k * 0.2, 0, 0)) for k in range(64)]
        g = self.geo(helpers)
        self.assertEqual(len(g['collision']['pieces']), 64)
        with self.assertRaises(model_file.ModelError) as refused:
            self.geo(helpers + [('UBX_Body_64', (0.1, 0.1, 0.1), (20, 0, 0))])
        e = refused.exception
        self.assertEqual((e.code, e.numbers['limit'], e.numbers['found']), ('limit-helpers', 64, 65))

    def test_a_file_of_helpers_alone_is_refused(self):
        with self.assertRaises(model_file.ModelError) as refused:
            model_file.read(parts_model([], [('UCX_Body_01', (1, 1, 1), (0, 0, 0))]))
        self.assertEqual(refused.exception.code, 'no-triangles')



class OwnBoxes(unittest.TestCase):
    """The user's own boxes (mode own, stage C1): kept in the model's own frame, a box on the axes or a quarter turn a
    box, any other turn the hull of its corners, under a placement's mirror and uneven scale, and what they close."""

    def geo(self, boxes, size=1.0, pivot=(0, 0, 0), parts=(('Body', (2, 1, 2), (0, 0, 0)),)):
        return asset_model.geometry(dict(size=size, pivot=list(pivot), collision=dict(mode='own', boxes=boxes)),
                                    parts_model(list(parts)))

    def test_a_box_on_the_axes_is_a_box_and_the_model_s_size_and_pivot_keep_it_on_the_mesh(self):
        boxes = [dict(centre=[0, 0, 32], size=[40, 30, 64])]
        g = self.geo(boxes)
        p, = g['collision']['pieces']
        self.assertEqual((p['kind'], p['lo'], p['hi']), ('box', [-20, -15, 0], [20, 15, 64]))
        self.assertEqual(g['collision']['counts']['given'], 1)
        # (twice the size, the pivot moved 10 up at size one: the box is where the mesh is, twice as large)
        g2 = self.geo(boxes, size=2.0, pivot=(0, 0, 10))
        p2, = g2['collision']['pieces']
        self.assertEqual((p2['lo'], p2['hi']), ([-40, -30, -20], [40, 30, 108]))
        self.assertAlmostEqual(g2['box'][2], -20.0)

    def test_a_quarter_turn_is_a_box_with_its_sides_swapped_and_any_other_turn_a_hull_said(self):
        g = self.geo([dict(centre=[10, 0, 32], size=[40, 20, 64], turn=90), dict(centre=[0, 0, 32], size=[40, 20, 64], turn=-270),
                      dict(centre=[0, 0, 32], size=[40, 20, 64], turn=30)])
        a, b, c = g['collision']['pieces']
        self.assertEqual((a['kind'], a['lo'], a['hi']), ('box', [0, -20, 0], [20, 20, 64]))
        self.assertEqual((b['kind'], b['lo'], b['hi']), ('box', [-10, -20, 0], [10, 20, 64]))
        self.assertEqual((c['kind'], len(c['points'])), ('hull', 8))
        want = np.array(mc.box_corners([0, 0, 32], [40, 20, 64], 30))
        got = np.array(c['points'])
        self.assertTrue(np.allclose(np.sort(got, 0), np.sort(want, 0), atol=1e-3))
        self.assertEqual([n['code'] for n in g['collision']['notes'] if n['code'] == 'collision-own-turned'],
                         ['collision-own-turned'])
        # (a turn of 30 degrees turns +X toward +Y, as a placement's yaw: its +X end's middle is at (17.3, 10))
        end = (want[1] + want[3] + want[5] + want[7]) / 4
        self.assertTrue(np.allclose(end[:2], [20 * math.cos(math.pi / 6), 20 * math.sin(math.pi / 6)], atol=1e-6))

    def test_a_placements_mirror_and_uneven_scale_keep_each_solid_whole_and_facing_out(self):
        g = self.geo([dict(centre=[30, 0, 32], size=[20, 20, 64]), dict(centre=[-30, 0, 32], size=[20, 20, 64], turn=15)])
        for scale in ([1, 1, 1], [-1, 1, 1], [2, -0.5, 3]):
            box, hull = mc.placed(g['collision'], scale)
            lo, hi = box
            self.assertTrue(all(a < b for a, b in zip(lo, hi)), scale)
            verts = np.array(hull['VertexData'])
            centre = verts.mean(0)
            for w, *n in hull['FacePlaneData']:
                self.assertTrue((verts @ np.array(n) - w <= 0.01).all(), scale)
                self.assertLess(float(np.array(n) @ centre) - w, 0, scale)
        (lo, hi), _ = mc.placed(g['collision'], [-1, 1, 1])
        self.assertEqual([round(v, 6) for v in lo + hi], [-40, -10, 0, -20, 10, 64])

    def test_no_boxes_is_no_solid_said_and_a_box_that_fills_a_doorway_is_said(self):
        empty = self.geo([])
        self.assertEqual(empty['collision']['pieces'], [])
        self.assertIn('collision-none', [n['code'] for n in empty['collision']['notes']])
        made = mc.make(geo_of(doorway()), dict(mode='own', boxes=[dict(centre=[96, 8, 96], size=[192, 16, 192])]))
        self.assertTrue(made['closed'])
        self.assertIn('collision-own-closed', [n['code'] for n in made['notes']])
        lo, hi = made['closed'][0]['box']
        self.assertTrue(lo[0] >= 64 and hi[0] <= 128 and lo[2] < 64, made['closed'])
        # (boxes that keep to the wall's two sides and its lintel close nothing)
        kept = mc.make(geo_of(doorway()), dict(mode='own', boxes=[
            dict(centre=[32, 8, 96], size=[64, 16, 192]), dict(centre=[160, 8, 96], size=[64, 16, 192]),
            dict(centre=[96, 8, 160], size=[64, 16, 64])]))
        self.assertEqual((kept['closed'], [n['code'] for n in kept['notes']]), ([], []))

    def test_a_trunk_box_a_little_larger_than_its_trunk_closes_nothing_worth_saying(self):
        trunk = box_tris((-14, -14, 0), (14, 14, 288))
        made = mc.make(geo_of(trunk), dict(mode='own', boxes=[dict(centre=[0, 0, 144], size=[36, 36, 288])]))
        self.assertEqual(made['closed'], [])

    def test_start_from_gives_the_solids_back_as_boxes_of_the_models_own_frame(self):
        g = self.geo([dict(centre=[10, 0, 32], size=[40, 20, 64]), dict(centre=[-30, 5, 32], size=[20, 10, 64], turn=30)],
                     size=2.0, pivot=(0, 0, 4))
        boxes, said = mc.as_own(g['collision'], 2.0, (0, 0, 4))
        self.assertEqual(said, [])
        self.assertEqual(boxes[0], dict(centre=[10, 0, 32], size=[40, 20, 64]))
        b = boxes[1]
        self.assertTrue(np.allclose(b['centre'], [-30, 5, 32], atol=1e-3))
        corners = np.array(mc.box_corners(b['centre'], b['size'], b.get('turn', 0)))
        want = np.array(mc.box_corners([-30, 5, 32], [20, 10, 64], 30))
        self.assertTrue(np.allclose(np.sort(corners, 0), np.sort(want, 0), atol=1e-2), (b, corners, want))
        # (a hull that is no box, a wedge: the box round it, said)
        a, b, c, d, e, f = (0, 0, 0), (96, 0, 0), (0, 0, 64), (0, 48, 0), (96, 48, 0), (0, 48, 64)
        wedge = np.array([[a, b, c], [d, f, e], [a, d, e], [a, e, b], [a, c, f], [a, f, d], [b, e, f], [b, f, c]], float)
        hull = mc.make(geo_of(wedge), dict(mode='hulls'))
        boxes, said = mc.as_own(hull, 1.0, (0, 0, 0))
        self.assertEqual(boxes, [dict(centre=[48, 24, 32], size=[96, 48, 64])])
        self.assertTrue(said)

    def test_a_wreck_offset_takes_its_boxes_along(self):
        moved = mc.moved_boxes([dict(centre=[10, 0, 0], size=[4, 2, 6], turn=0)], dict(move=[0, 0, 5], turn=90, size=2))
        b, = moved
        self.assertTrue(np.allclose(b['centre'], [0, 20, 5]))
        self.assertEqual((b['size'], b['turn']), ([8, 4, 12], 90))


def _skewed_helper():
    """A .glb whose box helper sits under a parent turned 30 degrees about y and scaled 1 by 3 by 1: the box skews."""
    from fixtures import Glb, box_arrays
    g = Glb()
    pos, nrm, uv, idx = box_arrays((2, 1, 2))
    body = g.node(g.mesh(pos, idx, nrm, uv), name='Body')
    hp, _, _, hidx = box_arrays((1, 1, 1))
    helper = g.node(g.mesh(hp, hidx), name='UBX_Body_01', rotation=[0, 0, math.sin(math.pi / 12), math.cos(math.pi / 12)])
    parent = g.node(children=[helper], name='Rig', scale=[1, 3, 1])
    g.scene([body, parent])
    return g.data()


class Forecast(unittest.TestCase):
    ROLES = dict(walking=True, cover=True, sight=True, floor=False)

    def block(self, origin=(0, 0), floor=False, rotation=(0, 0, 0), scale=(1, 1, 1), tris=None, cell=24):
        solids = placed_boxes(box_tris((0, 0, 0), (192, 192, 64)) if tris is None else tris, cell, scale)
        return model_tiles.forecast(solids, (0, 0, 0), rotation, origin, 0.0, dict(self.ROLES, floor=floor))

    def test_a_flat_topped_block_fills_its_tiles_gives_low_cover_and_a_floor_only_with_floor_on(self):
        off = self.block()
        self.assertEqual(off['counts']['filled'], 4)
        self.assertEqual(off['counts']['gaps'], 0)
        self.assertEqual(off['counts']['high'], 0)
        self.assertGreaterEqual(off['counts']['low'], 8)
        self.assertEqual(off['floors'], [])
        on = self.block(floor=True)
        self.assertEqual(len(on['floors']), 4)
        top = next(r for r in on['tiles'] if r.get('onModel'))
        self.assertAlmostEqual(top['at'][2], 64.0)

    def test_another_grid_offset_moves_what_it_fills_and_leaves_a_gap(self):
        moved = self.block(origin=(48, 48))
        self.assertEqual(moved['counts']['filled'], 9)
        third = self.block(origin=(-40, 0))      # (its +X side 40 into a tile: filled, the next gets no cover)
        self.assertTrue(third['gaps'])
        self.assertEqual({w for g in third['gaps'] for w in g['ways']}, {'-X'})

    def test_a_fractional_turn_and_a_turn_of_an_eighth(self):
        turned = self.block(rotation=(0, 65536 / 12.0 + 0.37, 0))       # 30 degrees and a fraction
        self.assertGreater(turned['counts']['filled'], 0)
        self.assertGreater(turned['counts']['covered'], 0)
        eighth = self.block(rotation=(0, 8192, 0))         # a face at 45 degrees is turned down (F-149: 0.7071 < 0.71)
        self.assertEqual(eighth['counts']['covered'], 0)

    def test_a_mirror_and_an_uneven_scale(self):
        ell = np.concatenate([box_tris((0, 0, 0), (192, 96, 64)), box_tris((0, 96, 0), (96, 288, 64))])
        plain = self.block(tris=ell)
        mirrored = self.block(tris=ell, scale=(-1, 1, 1))

        def middles(f):     # (the grid's lines are at whole tiles from 0, so a mirror across x = 0 maps tiles onto tiles)
            return sorted((round(f['corner'][0] + 96 * t[0] + 48), round(f['corner'][1] + 96 * t[1] + 48)) for t in f['filled'])
        self.assertEqual(middles(mirrored), sorted((-x, y) for x, y in middles(plain)))
        self.assertEqual(len(plain['filled']), 4)
        uneven = self.block(scale=(1.5, 1, 2))
        self.assertEqual(uneven['counts']['low'], 0)        # 128 high: high cover now
        self.assertGreater(uneven['counts']['high'], 0)

    def test_a_doorway_lets_its_tile_be_walked_until_a_coarse_cell_closes_it(self):
        wall = doorway(96, 160)     # a door one tile wide from x = 64: the wall moved so the door is a tile, 96..192
        open_ = model_tiles.forecast(placed_boxes(wall, 12), (32, 0, 0), (0, 0, 0), (0, -48), 0.0, self.ROLES)
        door = [r for r in open_['tiles'] if r['tile'][2] == 0 and abs(r['at'][0] - 144) < 1 and abs(r['at'][1]) < 1]
        self.assertTrue(door == [] or not door[0]['filled'])
        sealed = model_tiles.forecast(placed_boxes(wall, 48), (32, 0, 0), (0, 0, 0), (0, -48), 0.0, self.ROLES)
        self.assertGreater(sealed['counts']['filled'], open_['counts']['filled'])

    def test_a_sheet_in_a_tiles_middle_fills_it_and_one_on_a_tile_line_gives_cover_both_ways(self):
        middle = model_tiles.forecast(placed_boxes(sheet_tris(48, 0, 192, 0, 128)), (0, 0, 0), (0, 0, 0), (0, 0), 0.0, self.ROLES)
        self.assertEqual(len([t for t in middle['filled'] if t[2] == 0]), 2)
        self.assertEqual({w for g in middle['gaps'] for w in g['ways']}, {'-X', '+X'})
        line = model_tiles.forecast(placed_boxes(sheet_tris(96, 0, 192, 0, 128)), (0, 0, 0), (0, 0, 0), (0, 0), 0.0, self.ROLES)
        self.assertEqual(line['counts']['filled'], 0)
        ways = {w for r in line['tiles'] for w, v in (r.get('cover') or {}).items() if v == 'high'}
        self.assertEqual(ways, {'-X', '+X'})

    def test_an_arch_keeps_its_opening_and_an_overhang_shelters_the_tiles_under_it(self):
        f = model_tiles.forecast(placed_boxes(arch(), 12), (0, 0, 0), (0, 0, 0), (0, -48), 0.0, self.ROLES)
        under = [r for r in f['tiles'] if r['tile'][2] == 0 and abs(r['at'][0] - 96) < 1 and abs(r['at'][1]) < 1]
        self.assertTrue(under == [] or not under[0]['filled'])
        ledge = np.concatenate([box_tris((0, 0, 0), (32, 32, 192)), box_tris((0, 0, 160), (288, 96, 192))])
        f = model_tiles.forecast(placed_boxes(ledge), (0, 0, 0), (0, 0, 0), (0, 0), 0.0, self.ROLES)
        below = [r for r in f['tiles'] if r['tile'][2] == 0 and r['at'][0] > 96 and 0 < r['at'][1] < 96]
        self.assertTrue(all(not r['filled'] and not r.get('cover') for r in below))
        self.assertEqual(f['counts']['gaps'], 0)

    def test_a_low_overhang_closes_the_tile_under_it_as_the_game_did(self):
        """KB-115 was a misreading (F-696): a box hanging over a tile, held up off it, at several heights and covering
        all of the tile, 40 of its 96 units or 20. The tile under it loses its floor where the box fills it (the
        standing-room step: a full tile, or a full one over it, keeps no floor), as EXP-192's barrel at 46 to 106 over 40
        units did in the build and in the game (no path, no teleport); the 20 units of its other build's barrel at 73 to
        113 leave a standing tile with no cover, which the game walked across."""
        def under(z0, z1, x1):
            box = ([-4.0, 8.0, float(z0)], [float(x1), 88.0, float(z1)])
            f = model_tiles.forecast([box], (0, 0, 0), (0, 0, 0), (0, 0), 0.0, self.ROLES)
            rows = [r for r in f['tiles'] if abs(r['at'][0] - 48) < 1 and abs(r['at'][1] - 48) < 1 and r['tile'][2] == 0]
            return 'untouched' if not rows else 'closed' if not rows[0]['floor'] else 'open'
        seen = {(z0, z1, x1): under(z0, z1, x1) for z0, z1 in ((0, 40), (20, 60), (46, 106), (73, 113), (90, 150),
                                                                (150, 210)) for x1 in (100, 40, 20)}
        self.assertEqual(seen[(46, 106, 40)], 'closed')
        self.assertEqual(seen[(73, 113, 20)], 'open')
        for z0, z1 in ((20, 60), (46, 106), (73, 113), (90, 150)):
            self.assertEqual((seen[(z0, z1, 100)], seen[(z0, z1, 40)], seen[(z0, z1, 20)]), ('closed', 'closed', 'open'),
                             (z0, z1))
        self.assertEqual(seen[(150, 210, 100)], 'untouched')
        self.assertEqual(seen[(0, 40, 100)], 'open')

    def test_scenery_gives_no_cover_and_none_is_forecast_for_no_solids(self):
        f = model_tiles.forecast(placed_boxes(box_tris((0, 0, 0), (192, 192, 64))), (0, 0, 0), (0, 0, 0), (0, 0), 0.0,
                                 dict(self.ROLES, cover=False))
        self.assertEqual(f['counts']['covered'], 0)
        empty = model_tiles.forecast([], (0, 0, 0), (0, 0, 0), (0, 0), 0.0, self.ROLES)
        self.assertEqual((empty['counts']['filled'], empty['counts']['covered']), (0, 0))


class InTheBuild(unittest.TestCase):
    def test_made_models_solids_are_the_assets_collision_under_the_placements_scale(self):
        geo = asset_model.geometry(dict(size=1, pivot=[0, 0, 0], collision=dict(mode='boxes', cell=24)),
                                   parts_model([('Body', (2, 1, 2), (0, 0, 0))]))
        elements, notes = made_model.solids(geo, [1, -1, 1], 'boxes')
        (lo, hi), = elements
        self.assertEqual([round(v) for v in lo + hi], [0, -128, 0, 128, 0, 64])
        hull, _ = made_model.solids(geo, [1, 1, 1], 'hulls')
        self.assertIsInstance(hull[0], dict)
        self.assertEqual(made_model.solids(geo, [1, 1, 1], 'none'), ([], []))

    def test_a_collision_past_its_bound_is_refused_by_the_build_with_its_reason(self):
        geo = asset_model.geometry(dict(size=1, pivot=[0, 0, 0], collision=dict(mode='boxes', cell=24)),
                                   parts_model([('Body', (2, 1, 2), (0, 0, 0))]), dict(cells=10))
        self.assertEqual(geo['collision']['error']['code'], 'limit-collision-grid')
        with self.assertRaises(made_model.ModelBuildError) as refused:
            made_model.solids(geo, [1, 1, 1], 'boxes')
        self.assertEqual(refused.exception.code, 'limit-collision-grid')


if __name__ == '__main__':
    unittest.main()
