"""Made shapes in the ground role (the made shells plan, stage S6): the surface part (made_shell_surface.py), rough on
any part (made_shell_rough.py), the box mapping and the paint by slope with the paint catalogue (made_shell_skin.py),
collision mode 'land' (made_shell_land.py), and a ground shape built into URB_Bar by the copy tool and read back."""
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fixtures  # noqa: E402,F401
import made_shell  # noqa: E402
import made_shell_rough  # noqa: E402
import made_shell_skin  # noqa: E402
import made_shell_surface  # noqa: E402
import made_shell_land  # noqa: E402

ROCK = 'RockPlateaus.Materials.RockPlateaus_Ground'
SKIN = dict(look=dict(mesh='Pkg.Meshes.Donor', material=ROCK), map=dict(mode='flat', repeat=256))
BOXED = dict(SKIN, map=dict(mode='box', repeat=[256, 128]))
LEVEL, STEEP = 'ff59ffff', 'ff1a40ff'


def mound(rows=20, columns=20, cell=32.0, height=96.0, sides=24, edge=None):
    """A round mound on its grid, its outline a ring of `sides` points inside its fall."""
    cx, cy = (columns - 1) * cell / 2, (rows - 1) * cell / 2
    r = min(cx, cy) * 0.9
    heights = []
    for j in range(rows):
        for i in range(columns):
            d = math.hypot(i * cell - cx, j * cell - cy) / r
            heights.append(round(height * (1 - d * d), 3) if d < 1 else 0.0)
    ring = [[cx + 0.95 * r * math.cos(2 * math.pi * k / sides), cy + 0.95 * r * math.sin(2 * math.pi * k / sides)]
            for k in range(sides)]
    part = dict(kind='surface', outline=ring, cell=cell, rows=rows, columns=columns, heights=heights, z0=-8.0)
    if edge is not None:
        part['edge'] = edge
    return part


def ground(*parts, skins=None, **kw):
    return dict(dict(role='ground', skins=skins or [SKIN], parts=list(parts)), **kw)


def edges(faces, digits=3):
    """Each polygon edge (rounded corners) and how many faces hold it."""
    count = {}
    for poly in faces.polys:
        pts = [tuple(round(v, digits) for v in p) for p in poly['points']]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if a != b:
                key = (min(a, b), max(a, b))
                count[key] = count.get(key, 0) + 1
    return count


def drawn_height(faces, x, y):
    """The highest drawn point over (x, y) (None where nothing is drawn)."""
    best = None
    for poly in faces.polys:
        pts = poly['points']
        for k in range(1, len(pts) - 1):
            a, b, c = pts[0], pts[k], pts[k + 1]
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12:
                continue
            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
            v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
            w = 1 - u - v
            if min(u, v, w) >= -1e-9:
                z = u * a[2] + v * b[2] + w * c[2]
                best = z if best is None else max(best, z)
    return best


def collision_top(solids, x, y):
    """The highest collision over (x, y), from the elements' corners (None where none stands)."""
    from scipy.spatial import ConvexHull
    best = None
    for e in solids:
        if isinstance(e, dict):
            pts = np.array(e['VertexData'], float)
            eq = ConvexHull(pts).equations
        else:
            lo, hi = np.array(e[0]), np.array(e[1])
            if lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1]:
                best = hi[2] if best is None else max(best, hi[2])
            continue
        up = eq[eq[:, 2] > 1e-9]
        side = eq[np.abs(eq[:, 2]) <= 1e-9]
        if len(side) and (side[:, 0] * x + side[:, 1] * y + side[:, 3] > 1e-6).any():
            continue
        top = np.min(-(up[:, 0] * x + up[:, 1] * y + up[:, 3]) / up[:, 2]) if len(up) else None
        down = eq[eq[:, 2] < -1e-9]
        bottom = np.max(-(down[:, 0] * x + down[:, 1] * y + down[:, 3]) / down[:, 2]) if len(down) else -1e9
        if top is not None and top >= bottom - 1e-6:
            best = top if best is None else max(best, top)
    return best


# ---------------------------------------------------------------------------------------------------- the surface
class Surfaces(unittest.TestCase):
    def test_a_mound_is_closed_but_for_its_bottom_and_faces_up(self):
        for part in (mound(), mound(edge=[[2, 0.2], [6, 0.7], [8, 1.0]])):
            faces = made_shell.faces_of(ground(part))
            open_ = [k for k, n in edges(faces).items() if n == 1]
            self.assertTrue(open_)
            self.assertTrue(all(max(a[2], b[2]) <= -8.0 + 1e-6 for a, b in open_), 'only the bottom ring is open')
            self.assertFalse([k for k, n in edges(faces).items() if n > 2])
            tops = [p for p in faces.polys if p['chart'][2] == 'top']
            self.assertTrue(all(p['normal'][2] > 0 for p in tops))

    def test_outlines_concave_curved_or_along_grid_lines_leave_no_gap(self):
        m = mound(rows=24, columns=24, cell=24.0)
        c = 23 * 24 / 2
        star = [[c + (220 if k % 2 == 0 else 110) * math.cos(2 * math.pi * k / 14 + 0.1),
                 c + (220 if k % 2 == 0 else 110) * math.sin(2 * math.pi * k / 14 + 0.1)] for k in range(14)]
        arcs = [[c + 200 * math.cos(math.pi * k / 3), c + 200 * math.sin(math.pi * k / 3), dict(arc=0.3)] for k in range(6)]
        on_lines = [[48, 48], [480, 48], [480, 480], [264, 480], [264, 264], [48, 264]]
        for line in (star, arcs, on_lines):
            faces = made_shell.faces_of(ground(dict(m, outline=line, edge=[[4, 1.0]])))
            open_ = [k for k, n in edges(faces).items() if n == 1]
            self.assertTrue(all(max(a[2], b[2]) <= -8.0 + 1e-6 for a, b in open_), line[:2])

    def test_the_top_holds_the_grid_heights_and_covers_the_outline(self):
        part = mound()
        faces = made_shell.faces_of(ground(part))
        g = made_shell_surface.Grid(part)
        tops = [p for p in faces.polys if p['chart'][2] == 'top']
        area = sum(abs(_plan_area(p['points'])) for p in tops)
        ring = made_shell_surface._dense(part['outline'], 1.5)
        import outline
        self.assertAlmostEqual(area, outline.area(ring), delta=1e-6 * area)
        on_grid = [p for poly in tops for p in poly['points'] if p[0] % 32 == 0 and p[1] % 32 == 0]
        self.assertTrue(on_grid)
        for x, y, z in on_grid:
            self.assertEqual(z, g.at(int(x // 32), int(y // 32)))
        # the cuts: a row of the grid each
        self.assertTrue(all(p['cut'][1] == int(min(q[1] for q in p['points']) // 32) for p in tops
                            if all(q[1] % 32 != 0 or True for q in p['points'])))

    def test_its_texture_lies_flat_and_its_edge_runs_along(self):
        part = mound(edge=[[0, 1]])
        faces = made_shell.faces_of(ground(part, skins=[dict(SKIN, map=dict(mode='flat', repeat=[256, 128]))]))
        for poly in faces.polys:
            if poly['chart'][2] == 'top':
                for (x, y, _), (u, v) in zip(poly['points'], poly['uv0']):
                    self.assertAlmostEqual(u, x / 256, places=9)
                    self.assertAlmostEqual(v, y / 128, places=9)
            else:
                for (_, _, z), (_, v) in zip(poly['points'], poly['uv0']):
                    self.assertAlmostEqual(v, -z / 128, places=9)

    def test_its_numbers_are_checked(self):
        part = mound()
        bad = [dict(part, heights=part['heights'][:-1]), dict(part, cell=12), dict(part, rows=1),
               dict(part, heights=[-9.0] + part['heights'][1:]), dict(part, edge=[[4, 0.5]]),
               dict(part, edge=[[4, 0.5], [2, 1.0]]), dict(part, outline=[[0, 0], [9000, 0], [0, 50]])]
        codes = []
        for b in bad:
            with self.assertRaises(made_shell.ShellError) as cm:
                made_shell.check(ground(b))
            codes.append(cm.exception.code)
        self.assertEqual(codes, ['heights', 'cell', 'grid', 'heights', 'edge', 'edge', 'outline'])
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.check(ground(dict(part, extra=1)))
        self.assertEqual(cm.exception.code, 'field')

    def test_a_surface_at_its_limit_of_heights_is_made_as_meshes_cut_along_grid_rows(self):
        # (a mound over an outline a cell in from the grid's border: about 83,000 vertices)
        part = mound(rows=128, columns=128, cell=24.0, height=180.0, sides=64)
        part['outline'] = [[24, 24], [3024, 24], [3024, 3024], [24, 3024]]
        self.assertEqual(len(part['heights']), made_shell.LIMITS['heights'])
        shell = ground(part)
        made_shell.check(shell)
        n = made_shell.cut_count(shell)
        self.assertGreaterEqual(n, 2)
        meshes = made_shell.build_all(shell)
        self.assertEqual(len(meshes), n)
        for m in meshes:
            self.assertLessEqual(m['counts']['vertices'], made_shell.MAX_VERTICES)
            self.assertLessEqual(max(m['lightmapRect']), made_shell.MAX_TEXELS)
        whole = made_shell.faces_of(shell)
        self.assertEqual(sum(m['counts']['triangles'] for m in meshes), sum(len(p['points']) - 2 for p in whole.polys))
        over = dict(part, rows=129, heights=part['heights'] + [0.0] * 128)
        self.assertEqual(made_shell.limits_problem(ground(over))[0], 'heights')


def _plan_area(pts):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


# ---------------------------------------------------------------------------------------------------- rough
CLIFF = [[0, 64], [-4, 63.2], [-9, 61], [-14, 57], [-17, 50], [-22, 30], [-26, 10], [-30, 2], [-36, 0]]


def plateau(rough=None, level=True, profile=CLIFF):
    """A one-level plateau: a plate top on a rounded square and a cliff's profile swept round it."""
    square = [[0, 0], [384, 0], [384, 384], [0, 384]]
    top = dict(kind='plate', outline=square, z0=-8, z1=64, faces=['top'])
    face = dict(kind='sweep', path=dict(closed=True, points=[[x, y, 0] for x, y in square]),
                profile=dict(closed=False, points=[list(p) for p in profile]))
    if rough:
        r = dict(rough)
        if level:
            r['level'] = [dict(outline=square, z0=64, z1=64)]
        face['rough'] = r
        top['rough'] = dict(r)
    return ground(top, face)


FACE_ROUGH = dict(seed=11, layers=[dict(grain=96, depth=12), dict(grain=32, depth=4)])


class Rough(unittest.TestCase):
    def test_the_same_seed_gives_the_same_points_and_another_seed_others(self):
        a = made_shell.faces_of(plateau(FACE_ROUGH))
        b = made_shell.faces_of(plateau(FACE_ROUGH))
        c = made_shell.faces_of(plateau(dict(FACE_ROUGH, seed=12)))
        self.assertEqual([p['points'] for p in a.polys], [p['points'] for p in b.polys])
        self.assertNotEqual([p['points'] for p in a.polys], [p['points'] for p in c.polys])
        pts = np.array([[1.0, 2.0, 3.0], [400.0, -7.0, 22.0]])
        self.assertEqual(list(made_shell_rough.pattern(pts, FACE_ROUGH)), list(made_shell_rough.pattern(pts, FACE_ROUGH)))

    def test_a_move_that_would_turn_a_face_over_at_a_crease_is_halved_until_it_does_not(self):
        # a floor and a wall meeting at an inside corner; the crease's points move along their shared normal (toward
        # the corner's inside) far enough to turn the floor's faces over
        points = np.array([[0, 0, 0], [0, 10, 0], [10, 0, 0], [10, 10, 0], [0, 0, 10], [0, 10, 10]], float)
        rows = [[0, 2, 3], [0, 3, 1], [0, 1, 5], [0, 5, 4]]
        first = np.array([made_shell_rough._tri_normal(points[r]) for r in rows])
        normals = np.zeros((6, 3))
        normals[:, 2] = 1.0
        normals[[0, 1]] = [2 ** -0.5, 0, 2 ** -0.5]
        normals[[4, 5]] = [1.0, 0, 0]
        move = np.array([20.0, 20.0, 0, 0, 0, 0])
        got = made_shell_rough.unfolded(points, normals, move, rows, first)
        self.assertTrue((got[:2] < 20.0).all() and (got[:2] > 0).all())
        p = points + normals * got[:, None]
        for r, f0 in zip(rows, first):
            now = made_shell_rough._tri_normal(p[r])
            self.assertGreaterEqual(float(now @ f0) / float(np.linalg.norm(f0)),
                                    made_shell_rough.KEEP_AREA * float(np.linalg.norm(f0)) - 1e-9)
        self.assertEqual(list(made_shell_rough.unfolded(points, normals, np.array([1.0, 1.0, 0, 0, 0, 0]), rows,
                                                         first)), [1.0, 1.0, 0, 0, 0, 0])

    def test_a_face_under_a_top_never_rises_through_it(self):
        # S8's high ground: a cliff whose lip drops half a unit in its first 4, rough 22 deep; its lip points, moved up
        # their nearly upright normals, stood up to 15 over the top as grey blades and a sawtooth crest
        lip = [[0, 64], [-1.5, 63.85], [-3, 63.6], [-4, 63.5], [-8, 60], [-14, 40], [-18, 10], [-22, 0]]
        deep = dict(seed=813, layers=[dict(grain=96, depth=10), dict(grain=32, depth=12)])
        faces = made_shell.faces_of(plateau(deep, profile=lip))
        face = [p for poly in faces.polys if poly['chart'][0] == 'sweep' for p in poly['points']]
        self.assertLessEqual(max(p[2] for p in face), 64 + 1e-6)
        # and the pattern moved the face all the same, down its lip and out and in on its steep part
        plain = {tuple(round(v, 3) for v in p) for poly in made_shell.faces_of(plateau(profile=lip)).polys
                 for p in poly['points']}
        self.assertTrue(sum(tuple(round(v, 3) for v in p) not in plain for p in face) > len(face) / 2)
        # a point is held at the top's height at most, its move cut along its normal
        points = np.array([[-3.0, 10.0, 63.6], [-3.0, 10.0, 30.0], [-3.0, 10.0, 70.0]])
        normals = np.array([[-0.1, 0.0, 0.995], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        area = [dict(outline=[[0, 0], [384, 0], [384, 384], [0, 384]], z0=64, z1=64)]
        got = made_shell_rough.held_under(points, normals, np.array([5.0, 5.0, 5.0]), area, 22.0)
        self.assertAlmostEqual(points[0, 2] + normals[0, 2] * got[0], 64.0, places=9)
        self.assertEqual(list(got[1:]), [5.0, 5.0], 'a sideways move, and a point already over the top, are left')
        far = made_shell_rough.held_under(points + [-100.0, 0, 0], normals, np.array([5.0, 5.0, 5.0]), area, 22.0)
        self.assertEqual(list(far), [5.0, 5.0, 5.0], 'a point further out than the reach is left')

    def test_the_pattern_comes_in_by_distance_from_a_still_edge(self):
        # points along a line from a still one: a point 3 units out moves no further than 3 (it moved half the depth
        # when the pattern came in by edges, whatever their length)
        xs = [0.0, 3.0, 6.0, 16.0, 30.0, 40.0]
        points = np.array([[x, 0.0, 0.0] for x in xs])
        edges = {(k, k + 1): 2 for k in range(len(xs) - 1)}
        still = np.array([True] + [False] * (len(xs) - 1))
        rough = dict(seed=1, layers=[dict(grain=96, depth=10), dict(grain=32, depth=12)])
        run = made_shell_rough.fade_run(rough)
        self.assertEqual(run, 33.0)
        w = made_shell_rough._fade_weights(points, edges, still, run)
        self.assertEqual(w[0], 0.0)
        self.assertEqual(w[-1], 1.0)
        self.assertTrue(all(a < b for a, b in zip(w, w[1:-1])))
        for x, weight in zip(xs, w):
            self.assertLessEqual(weight * made_shell_rough.depth(rough), x + 1e-9)
        self.assertEqual(made_shell_rough.fade_run(dict(layers=[dict(grain=96, depth=2)])), made_shell_rough.FADE_LEAST)

    def test_its_faces_are_cut_to_half_the_finest_grain(self):
        faces = made_shell.faces_of(plateau(FACE_ROUGH))
        longest = max(math.dist(a, b) for a, b in edges(faces, 6))
        # (moved after cutting: an edge grows by its two ends' moves at most)
        self.assertLessEqual(longest, made_shell_rough.target(FACE_ROUGH) + 2 * 16 + 1e-6)
        self.assertEqual(made_shell_rough.target(FACE_ROUGH), 16.0)

    def test_level_areas_and_open_edges_are_not_moved(self):
        plain = made_shell.faces_of(plateau())
        rough = made_shell.faces_of(plateau(FACE_ROUGH))
        tops = [p for poly in rough.polys for p in poly['points'] if abs(p[2] - 64) < 1e-6]
        self.assertTrue(tops)
        top_z = [p[2] for poly in rough.polys if poly['chart'][0] == 'plate' for p in poly['points']]
        self.assertTrue(all(z == 64.0 for z in top_z), 'the level top is not moved')
        foot = [p for poly in rough.polys for p in poly['points'] if abs(p[2]) < 1e-9]
        self.assertTrue(foot, 'the foot stays on the ground')
        moved = [p for poly in rough.polys if poly['chart'][0] == 'sweep' for p in poly['points'] if 1 < p[2] < 60]
        plain_face = {tuple(round(v, 3) for v in p) for poly in plain.polys for p in poly['points']}
        self.assertTrue(any(tuple(round(v, 3) for v in p) not in plain_face for p in moved))
        # the rough face still meets the top and the ground: open only along its lip, which the top closes, and foot
        count = edges(rough)
        open_ = [k for k, n in count.items() if n == 1]
        self.assertTrue(all(max(a[2], b[2]) <= 1e-6 for a, b in open_), [k for k in open_ if max(k[0][2], k[1][2]) > 1e-6][:3])

    def test_a_top_cut_coarser_than_its_face_meets_it_point_for_point(self):
        # S8's high ground: the top rough at a grain of 96 alone (cut to 48) and its face at 32 (cut to 16) left the
        # face's cut points standing on the top's crest edges, open edges on both sides of the crest (T-junctions,
        # drawn in the game as a broken line of sky); conform splits the top's triangles there
        shell = plateau(FACE_ROUGH)
        top, face = shell['parts']
        top['rough'] = dict(seed=5, layers=[dict(grain=96, depth=2)], level=[dict(outline=top['outline'], z0=64, z1=64)])
        self.assertEqual((made_shell_rough.target(top['rough']), made_shell_rough.target(face['rough'])), (48.0, 16.0))
        faces = made_shell.faces_of(shell)
        open_ = [k for k, n in edges(faces).items() if n == 1]
        self.assertTrue(open_)
        self.assertEqual([k for k in open_ if max(k[0][2], k[1][2]) > 1e-6][:3], [], 'open only along the foot')
        # the top's own faces still lie level and cover its square
        tops = [poly for poly in faces.polys if poly['chart'][0] == 'plate']
        self.assertTrue(all(p[2] == 64.0 for poly in tops for p in poly['points']))
        area = sum(abs(np.cross(np.subtract(poly['points'][1], poly['points'][0]),
                                np.subtract(poly['points'][2], poly['points'][0]))[2]) / 2 for poly in tops)
        self.assertAlmostEqual(area, 384 * 384, delta=1e-3)
        # nothing to split: the faces as roughen left them
        self.assertEqual(made_shell_rough.conform(faces.polys, range(len(faces.polys))), faces.polys)

    def test_a_large_face_is_cut_across_its_longest_edges_into_few_triangles(self):
        # (a square fanned from its middle into long thin triangles first: cut across their longest edges, they come
        # to no more than three times as many triangles as an even cut to that edge length)
        top = dict(kind='plate', outline=[[0, 0], [384, 0], [384, 384], [0, 384]], z0=-8, z1=64, faces=['top'],
                   rough=dict(seed=3, layers=[dict(grain=32, depth=1)]))
        faces = made_shell.faces_of(ground(top))
        target = made_shell_rough.target(top['rough'])
        self.assertLessEqual(len(faces.polys), 3 * 384 * 384 / (target * target / 4))
        self.assertLessEqual(max(math.dist(a, b) for a, b in edges(faces, 6)), target + 2 * 1 + 1e-6)

    def test_flat_shading_drops_corner_normals_and_smooth_keeps_creases(self):
        flat = made_shell.faces_of(plateau(dict(FACE_ROUGH, shading='flat')))
        self.assertFalse(any('normals' in p for p in flat.polys if p['chart'][0] == 'sweep'))
        smooth = made_shell.faces_of(plateau(dict(FACE_ROUGH, shading='smooth'), level=False))
        face = [p for p in smooth.polys if p['chart'][0] == 'sweep']
        self.assertTrue(all('normals' in p for p in face))
        # smooth is the default, as the game's rock is lit (S8's high ground, lit in flat triangles, was flat)
        plain = made_shell.faces_of(plateau(FACE_ROUGH, level=False))
        self.assertEqual([p.get('normals') for p in plain.polys], [p.get('normals') for p in smooth.polys])
        # the corners of a smooth face share their normals: one normal a point
        shared = {}
        for p in face:
            for q, n in zip(p['points'], p['normals']):
                shared.setdefault(tuple(round(v, 4) for v in q), set()).add(tuple(round(v, 6) for v in n))
        self.assertGreater(sum(len(v) == 1 for v in shared.values()), 0.9 * len(shared))

    def test_what_a_pattern_does_to_a_top_is_said(self):
        gentle = dict(seed=1, layers=[dict(grain=96, depth=2)])
        sharp = dict(seed=1, layers=[dict(grain=96, depth=9), dict(grain=32, depth=2)])
        self.assertLess(made_shell_rough.steepest(gentle), 10)
        self.assertIsNone(made_shell_rough.top_words(dict(rough=gentle), 0))
        words = made_shell_rough.top_words(dict(rough=sharp), 3)
        self.assertIn('float or sink', words)
        self.assertIn('tiles read level', words)
        self.assertIsNone(made_shell_rough.top_words(dict(rough=dict(sharp, level=[dict(outline=[[0, 0], [1, 0], [0, 1]])])), 3))
        # measured on a level field: the gentle pattern tilts it under the limit, the sharp one past it
        xs = np.arange(0.0, 2000.0, 4.0)
        grid = np.array([[x, y, 0.0] for x in xs for y in xs])
        for rough, under in ((gentle, True), (sharp, False)):
            z = made_shell_rough.pattern(grid, rough).reshape(len(xs), len(xs))
            gy, gx = np.gradient(z, 4.0)
            worst = math.degrees(math.atan(float(np.hypot(gx, gy).max())))
            self.assertEqual(worst < made_shell_rough.SLOPED, under, worst)
            self.assertLessEqual(worst, made_shell_rough.steepest(rough) + 1.0)
        # the collision is made before the part is rough: a rough top's collision is its level top
        flat = made_shell.solids(plateau())
        self.assertEqual(len(made_shell.solids(plateau(sharp, level=False))), len(flat))

    def test_its_size_is_worked_out_from_its_surface_and_grain(self):
        # (made_shell.size: a surface's triangles at most; a rough part's about, from its faces' and its area over its
        # target's square, the long thin faces round a cliff cut into about twice as many; its refine counts a round's
        # triangles before it makes them, the hard limit)
        for numbers, rough in ((ground(mound()), False), (ground(mound(edge=[[2, 0.2], [6, 0.7], [8, 1.0]])), False),
                               (plateau(FACE_ROUGH), True), (ground(dict(mound(), rough=FACE_ROUGH)), True)):
            got = made_shell.size(numbers)
            made = sum(len(p['points']) - 2 for p in made_shell.faces_of(numbers).polys)
            self.assertGreaterEqual(got['triangles'], made / 2.5 if rough else made)
            self.assertLess(got['triangles'], (8 if rough else 5) * made)
            self.assertGreaterEqual(got['pieces'], len(made_shell.solids(numbers)))
        square = dict(kind='plate', outline=[[0, 0], [3000, 0], [3000, 3000], [0, 3000]], z0=0, z1=0)
        tris = made_shell_rough._triangulated(made_shell.faces_of(ground(square)).polys)
        before = made_shell_rough.MAX_TRIANGLES
        self.addCleanup(setattr, made_shell_rough, 'MAX_TRIANGLES', before)
        made_shell_rough.MAX_TRIANGLES = 1000
        with self.assertRaises(made_shell.prof.ProfileError) as cm:
            made_shell_rough.refine(tris, 4.0)
        self.assertEqual(cm.exception.code, 'rough')
        self.assertEqual(before, made_shell.LIMITS['triangles'])

    def test_its_numbers_are_checked(self):
        for bad in (dict(seed=-1, layers=[dict(grain=32, depth=1)]), dict(layers=[]),
                    dict(layers=[dict(grain=2, depth=1)]), dict(layers=[dict(grain=32, depth=1)], shading='soft'),
                    dict(layers=[dict(grain=32, depth=1)], level=[dict(outline=[[0, 0]])])):
            with self.assertRaises(made_shell.ShellError) as cm:
                made_shell.check(ground(dict(mound(), rough=bad)))
            self.assertEqual(cm.exception.code, 'rough')


# ---------------------------------------------------------------------------------------------------- skins
class Skins(unittest.TestCase):
    def test_level_faces_take_the_level_colour_and_steep_ones_the_steep(self):
        skin = dict(SKIN, paint=dict(level=LEVEL, steep=STEEP, wobble=0))
        faces = made_shell.faces_of(dict(plateau(), skins=[skin]))
        top = [c for p in faces.polys if p['chart'][0] == 'plate' for c in p['colours']]
        self.assertEqual({c.hex() for c in top}, {LEVEL})
        mid = [c for p in faces.polys if p['chart'][0] == 'sweep' for c, q in zip(p['colours'], p['points'])
               if 20 < q[2] < 45]
        self.assertTrue(mid)
        self.assertEqual({c.hex() for c in mid}, {STEEP})

    def test_slope_paint_goes_by_the_way_a_face_faces_not_its_winding(self):
        # (a level ring turned from the profile [[200, 100], [40, 100]]: its faces face up, its corners wound the other
        # way round; the paint took its normal from the winding and painted every corner of it steep)
        ring = dict(kind='turn', profile=dict(closed=False, points=[[200, 100], [40, 100]]))
        skin = dict(SKIN, paint=dict(level=LEVEL, steep=STEEP, wobble=0))
        faces = made_shell.faces_of(ground(ring, skins=[skin]))
        self.assertTrue(all(p['normal'][2] > 0.99 for p in faces.polys))
        self.assertEqual({c.hex() for p in faces.polys for c in p['colours']}, {LEVEL})
        # and its underside (the same ring drawn the other way) is steep, past 'to'
        under = dict(ring, profile=dict(closed=False, points=[[40, 100], [200, 100]]))
        faces = made_shell.faces_of(ground(under, skins=[skin]))
        self.assertTrue(all(p['normal'][2] < -0.99 for p in faces.polys))
        self.assertEqual({c.hex() for p in faces.polys for c in p['colours']}, {STEEP})

    def test_the_border_is_uneven_by_its_seed_and_the_last_ring_takes_the_edge_colour(self):
        skin = dict(SKIN, paint=dict(level=LEVEL, steep=STEEP, wobble=20, seed=4, grain=48))
        a = made_shell.faces_of(ground(mound(), skins=[skin]))
        b = made_shell.faces_of(ground(mound(), skins=[dict(skin, paint=dict(skin['paint'], seed=5))]))
        self.assertNotEqual([p['colours'] for p in a.polys], [p['colours'] for p in b.polys])
        ring = 'ff00ffff'
        c = made_shell.faces_of(ground(mound(), skins=[dict(skin, paint=dict(skin['paint'], edge=dict(colour=ring, z=-2, blend=4)))]))
        low = {col.hex() for p in c.polys for col, q in zip(p['colours'], p['points']) if q[2] <= -2}
        self.assertEqual(low, {ring})

    def test_box_mapping_lays_each_face_from_its_side(self):
        faces = made_shell.faces_of(dict(plateau(), skins=[BOXED]))
        for poly in faces.polys:
            n = poly['normal']
            for (x, y, z), (u, v) in zip(poly['points'], poly['uv0']):
                if abs(n[2]) >= max(abs(n[0]), abs(n[1])):
                    self.assertAlmostEqual(u, (-x if n[2] < 0 else x) / 256, places=9)
                else:
                    self.assertAlmostEqual(v, -z / 128, places=9)

    def test_a_rough_face_is_box_mapped_from_the_side_its_face_had_before_the_rough(self):
        # S8's high ground: each rough triangle took its own side, so a steep rock face read as a checker of square
        # blocks (the triangles the rough tilted past 45 degrees mapped from above, their neighbours from the side)
        faces = made_shell.faces_of(dict(plateau(dict(FACE_ROUGH, seed=5)), skins=[BOXED]))
        steep = [p for p in faces.polys if p['chart'][0] == 'sweep' and abs(p['mapNormal'][2]) < 0.5]
        self.assertTrue(steep)
        tilted = [p for p in steep if abs(p['normal'][2]) >= max(abs(p['normal'][0]), abs(p['normal'][1]))]
        self.assertTrue(tilted, 'the rough tilts some of the steep face\'s triangles past 45 degrees')
        for poly in steep:
            for (x, y, z), (u, v) in zip(poly['points'], poly['uv0']):
                self.assertAlmostEqual(v, -z / 128, places=9)

    def test_the_catalogue_says_which_colour_brings_each_layer(self):
        r = made_shell_skin.recipe(ROCK.upper())
        self.assertEqual(r['mix'], 'vertex colour')
        # B G R A: the base (rock) with red and green empty; grass by red; leaves by green
        self.assertEqual(made_shell_skin.layer_colour(r, 'Dirt'), 'ff0000ff')
        self.assertEqual(made_shell_skin.layer_colour(r, 'Grass'), 'ff00ffff')
        self.assertEqual(made_shell_skin.layer_colour(r, 'Leaves'), 'ffffffff')
        with self.assertRaises(ValueError):
            made_shell_skin.layer_colour(r, 'Rock')
        self.assertTrue(made_shell_skin.painted(ROCK))
        self.assertFalse(made_shell_skin.painted('rockBlockingPlateform.Materials.rockBlockingPlateform1'))
        self.assertEqual(made_shell_skin.to_colour(made_shell_skin.from_channels(r=1.0, g=0.0)), (1.0, 0.0, 1.0, 1.0))

    def test_paint_that_shows_nothing_and_a_painted_material_left_unpainted_are_said(self):
        cliff_kit = dict(look=dict(mesh='m', material='rockBlockingPlateform.Materials.rockBlockingPlateform1'),
                         paint=dict(level=LEVEL, steep=STEEP))
        notes = made_shell_skin.paint_notes(ground(mound(), skins=[SKIN, cliff_kit]))
        self.assertEqual(len(notes), 2)
        self.assertIn('one colour', notes[0][1])
        self.assertIn('shows nothing', notes[1][1])
        self.assertEqual(made_shell_skin.paint_notes(dict(ground(mound()), role='structure')), [])

    def test_an_unpainted_structure_shape_s_notes_need_no_catalogue(self):
        # (the paint catalogue read for every skin: a plain structure shape needed looks/paint.json to compile)
        saved = made_shell_skin.CATALOGUE, made_shell_skin._CATALOGUE

        def restore():
            made_shell_skin.CATALOGUE, made_shell_skin._CATALOGUE = saved
        self.addCleanup(restore)
        made_shell_skin.CATALOGUE, made_shell_skin._CATALOGUE = HERE / 'no-such-paint.json', None
        plain = dict(skins=[SKIN, dict(SKIN, look=dict(mesh='m', material='Pkg.Materials.Hull'))],
                     parts=[dict(kind='plate', outline=[[0, 0], [96, 0], [96, 96]], z0=0, z1=16)])
        self.assertEqual(made_shell_skin.paint_notes(plain), [])
        # (a painted skin, or the ground role, still reads it)
        for numbers in (dict(plain, skins=[dict(SKIN, paint=dict(level=LEVEL, steep=STEEP))]), ground(mound())):
            with self.assertRaises(FileNotFoundError):
                made_shell_skin.paint_notes(numbers)

    def test_paint_numbers_are_checked(self):
        for bad in (dict(level=LEVEL), dict(level=LEVEL, steep='red'), dict(level=LEVEL, steep=STEEP, **{'from': 50, 'to': 40}),
                    dict(level=LEVEL, steep=STEEP, edge=dict(colour=LEVEL)), dict(level=LEVEL, steep=STEEP, hue=1)):
            with self.assertRaises(made_shell.ShellError) as cm:
                made_shell.check(ground(mound(), skins=[dict(SKIN, paint=bad)]))
            self.assertEqual(cm.exception.code, 'paint')
        with self.assertRaises(made_shell.ShellError):
            made_shell.check(ground(mound(), skins=[dict(SKIN, map=dict(mode='wrap'))]))


# ---------------------------------------------------------------------------------------------------- land collision
class LandCollision(unittest.TestCase):
    def test_the_ground_role_takes_land_by_default(self):
        shell = plateau()
        self.assertEqual(made_shell.collision_mode(shell), 'land')
        self.assertEqual(made_shell.collision_mode(dict(shell, role='structure')), 'shell')
        self.assertEqual(len(made_shell.solids(shell)), len(made_shell.solids(dict(shell, collision=dict(mode='land')))))

    def test_a_plateau_s_collision_is_its_top_and_follows_its_face(self):
        shell = plateau(FACE_ROUGH)
        solids = made_shell.solids(shell)
        faces = made_shell.faces_of(plateau())
        for x, y in ((192, 192), (48, 48), (5, 300), (380, 100)):
            self.assertAlmostEqual(collision_top(solids, x, y), 64.0, places=3)
        # on the face (outside the top's edge), within the land profile's 2 of the drawn face before it is rough: 2 up
        # and down on the lip, where units could stand, 2 square to the face on the cliff (so more up and down)
        for out, most in ((2, 2.0), (6, 2.0), (12, 9.0), (20, 9.0), (28, 9.0)):
            for x, y in ((192, -out), (384 + out, 192), (-out, 200)):
                drawn = drawn_height(faces, x, y)
                self.assertIsNotNone(drawn)
                self.assertLessEqual(abs(collision_top(solids, x, y) - drawn), most + 1e-6, (x, y))
        self.assertIsNone(collision_top(solids, 192, -60))

    def test_a_loft_face_collides_as_land_and_follows_its_face(self):
        # (S8's second high ground: a face lofted round its top through a profile a corner, each corner's its own; a
        # loft had no land collision of its own, so such a face was drawn with nothing behind it but the top's block)
        square = [[0, 0], [384, 0], [384, 384], [0, 384]]
        top = dict(kind='plate', outline=square, z0=-8, z1=64, faces=['top'])
        hang = [[u, v - 64] for u, v in CLIFF]
        steep = [[u * 0.6, v - 64] for u, v in CLIFF]
        secs = []
        for k, (x, y) in enumerate(square + square[:1]):
            yaw = (k % 4) * 90 - 45                     # (each corner's bisector, its section stretched as a mitre)
            secs.append(dict(at=[x, y, 64.0], turn=[0, yaw, 0], scale=[2 ** 0.5, 1],
                             points=[list(p) for p in (steep if k % 2 else hang)], crease=True))
        face = dict(kind='loft', sections=secs)
        shell = ground(top, face)
        solids = made_shell.solids(shell)
        made = [s for s in solids if any(c[1] < -1 for c in s['VertexData'])]
        self.assertTrue(made, 'the loft collides')
        faces = made_shell.faces_of(shell)
        for x, y, out in ((192, -6, 6), (192, -14, 14), (390, 192, 6), (398, 192, 14), (-10, 192, 10)):
            drawn = drawn_height(faces, x, y)
            self.assertIsNotNone(drawn, (x, y))
            self.assertLessEqual(abs(collision_top(solids, x, y) - drawn), 9.0 + 1e-6, (x, y, out))
        self.assertIsNone(collision_top(solids, 192, -60))
        # sections the straight lines between their neighbours stand in for make no pieces of their own: a straight face
        # with a section every 16 is one piece, turned at its middle two
        straight = [dict(at=[16.0 * k, 0, 64.0], points=[list(p) for p in hang], crease=True) for k in range(25)]
        self.assertEqual(len(made_shell_land.pieces(dict(kind='loft', sections=straight), 4.0, 16.0, 0)), 1)
        bent = [dict(s, at=[s['at'][0], -8.0 * max(0, k - 12), 64.0]) for k, s in enumerate(straight)]
        self.assertEqual(len(made_shell_land.pieces(dict(kind='loft', sections=bent), 4.0, 16.0, 0)), 2)

    def test_a_loft_of_free_sections_collides_as_land_where_it_is_drawn(self):
        # (free sections stand in the part's frame as they are: read as planar (u, v) sections they were laid in the
        # part's y-z plane, a piece of no volume, and the face drew with no collision; in structure mode it had two)
        face = dict(kind='loft', sections=[dict(free=True, points=[[300, 0, 0], [300, 64, 96]]),
                                           dict(free=True, points=[[400, 0, 0], [400, 64, 96]])])
        shell = ground(face)
        solids = made_shell.solids(shell)
        self.assertEqual(len(solids), 1)
        corners = np.array(solids[0]['VertexData'], float)
        self.assertTrue(np.allclose(corners.min(0), [300, 0, 0]) and np.allclose(corners.max(0), [400, 64, 96]),
                        (corners.min(0), corners.max(0)))
        faces = made_shell.faces_of(shell)
        for x, y in ((320, 32), (350, 16), (390, 48)):
            self.assertAlmostEqual(collision_top(solids, x, y), drawn_height(faces, x, y), places=3)
        # the same loft's sections placed by hand make the same piece
        placed = [dict(at=[x, 0, 0], turn=[0, 0, 0], points=[[0, 0], [64, 96]]) for x in (300, 400)]
        self.assertEqual(sorted(map(tuple, made_shell_land.pieces(face, 4.0, 16.0, 0)[0])),
                         sorted(map(tuple, made_shell_land.pieces(dict(face, sections=placed), 4.0, 16.0, 0)[0])))

    def test_a_surface_s_collision_stays_within_its_limit_where_units_stand(self):
        part = mound()
        shell = ground(part)
        solids = made_shell.solids(shell)
        faces = made_shell.faces_of(shell)
        worst = 0.0
        for x in range(80, 540, 37):
            for y in range(80, 540, 41):
                drawn = drawn_height(faces, x, y)
                if drawn is None or drawn < 0:
                    continue
                top = collision_top(solids, x, y)
                self.assertIsNotNone(top, (x, y))
                worst = max(worst, abs(top - drawn))
        self.assertLessEqual(worst, made_shell_surface.LAND_STAND + 1.0)

    def test_its_collision_follows_every_slope_a_unit_can_stand_on(self):
        # a rise 128 high on a round outline, its sides near 50 degrees at the foot and gentler above (the S6 E12
        # mound): blocks with any cell under 45 degrees are held to the standing limit, measured against the pieces'
        # own tops, and a single cell too twisted for one piece is made as two along its drawn diagonal
        cell, n, c = 32.0, 25, 384.0
        heights = []
        for j in range(n):
            for i in range(n):
                d = 330 - math.hypot(i * cell - c, j * cell - c)
                s = min(max(d / 165, 0.0), 1.0)
                heights.append(round(128 * s * s * (3 - 2 * s), 3))
        ring = [[c + 330 * math.cos(2 * math.pi * k / 16), c + 330 * math.sin(2 * math.pi * k / 16)] for k in range(16)]
        part = dict(kind='surface', outline=ring, cell=cell, rows=n, columns=n, heights=heights, z0=-8.0)
        shell = ground(part)
        solids, faces = made_shell.solids(shell), made_shell.faces_of(shell)
        worst = 0.0
        for x in range(80, 700, 23):
            for y in range(80, 700, 29):
                h = [drawn_height(faces, x + dx, y + dy) for dx, dy in ((0, 0), (4, 0), (0, 4))]
                if None in h or h[0] < 1.0:
                    continue
                if math.degrees(math.atan(math.hypot(h[1] - h[0], h[2] - h[0]) / 4)) >= 45:
                    continue
                worst = max(worst, abs(collision_top(solids, x, y) - h[0]))
        self.assertLessEqual(worst, 4.0)

    def test_its_feet_hold_as_the_game_s_line_check_meets_its_pieces(self):
        # (the cooker keeps one of two face normals within 1.4 degrees of each other, and the game's line check takes
        # the saved normals as its only axes, tile_world's emulation of it: a gently tilted block's top is met on the
        # plane of a kept normal through its farthest corner, so blocks are fitted to that and stay within the limit)
        import tile_world
        cell, n = 24.0, 17
        heights = [round(10 + 0.3 * i + 0.2 * j + 0.004 * i * j + 0.02 * (i - 8) ** 2, 3) for j in range(n) for i in range(n)]
        part = dict(kind='surface', outline=[[0, 0], [384, 0], [384, 384], [0, 384]], cell=cell, rows=n, columns=n,
                    heights=heights, z0=-8.0)
        shell = ground(part)
        faces = made_shell.faces_of(shell)
        els = [tile_world.Element(np.array(s['VertexData'], float), np.array(s['FaceNormalDirections'], float),
                                  np.array(s['EdgeDirections'], float), None) for s in made_shell.solids(shell)]
        worst = 0.0
        for x in range(8, 384, 29):
            for y in range(8, 384, 31):
                start, move = np.array([x, y, 500.0]), np.array([0.0, 0.0, -1000.0])
                hits = [h for h in (tile_world._line(el, start, move) for el in els) if h is not None]
                z = 500.0 - 1000.0 * min(h[0] for h in hits)
                worst = max(worst, abs(z - drawn_height(faces, x, y)))
        # (fitted to the corners' upper hull alone it was one block, 9 off)
        self.assertLessEqual(worst, made_shell_surface.LAND_STAND + 0.5)
        self.assertGreater(len(els), 1)

    def test_a_twisted_cell_is_made_as_two_pieces_along_its_drawn_diagonal(self):
        part = dict(kind='surface', outline=[[0, 0], [32, 0], [32, 32], [0, 32]], cell=32.0, rows=2, columns=2,
                    heights=[30.0, 6.0, 4.0, 2.0], z0=-8.0)
        solids = made_shell.solids(ground(part))
        faces = made_shell.faces_of(ground(part))
        self.assertGreaterEqual(len(solids), 2)
        for x, y in ((16, 16), (8, 24), (24, 8), (4, 4), (28, 28)):
            self.assertAlmostEqual(collision_top(solids, x, y), drawn_height(faces, x, y), places=3)

    def test_heights_too_uneven_for_its_blocks_are_followed_more_loosely(self):
        part = mound(rows=64, columns=64, cell=24.0)
        part['heights'] = [h + 0.5 * ((k * 7919) % 13) for k, h in enumerate(part['heights'])]
        part['outline'] = [[24, 24], [1488, 24], [1488, 1488], [24, 1488]]
        self.assertGreater(len(made_shell_surface._blocks_within(made_shell_surface.Grid(part), 3.0, 12.0)), 2000)
        self.assertLessEqual(len(made_shell.solids(ground(part))), made_shell_surface.MAX_BLOCKS)

    def test_heights_wilder_than_any_standing_limit_still_make_no_more_blocks_than_the_most(self):
        # (heights hundreds apart cell to cell: the blocks were loosened only to a limit of 256 and then left as a
        # piece a cell, 32,000 pieces on a grid of 128 by 128; each block's measures are now worked out once)
        import random
        import time
        rng = random.Random(7)
        part = dict(kind='surface', outline=[[0, 0], [744, 0], [744, 744], [0, 744]], cell=24.0, rows=32, columns=32,
                    heights=[round(rng.random() * 5000, 3) for _ in range(32 * 32)], z0=-8.0)
        start = time.perf_counter()
        blocks = made_shell_surface._blocks(made_shell_surface.Grid(part), 12.0)
        self.assertLessEqual(len(blocks) + sum(1 for b in blocks if made_shell_surface._twisted(
            made_shell_surface.Grid(part), *b)), made_shell_surface.MAX_BLOCKS)
        self.assertLess(time.perf_counter() - start, 10.0)
        # (every cell in one block or another, none twice)
        self.assertEqual(sum((i1 - i0) * (j1 - j0) for i0, j0, i1, j1 in blocks), 31 * 31)

    def test_a_ground_shape_s_mesh_bounds_take_its_collision_in(self):
        # (the game's occupancy step passes over a piece whose mesh bounds are flat and narrow: a top drawn alone over
        # its solid would leave the tiles under it floors of their own)
        top = dict(kind='plate', outline=[[0, 0], [300, 0], [300, 300], [0, 300]], z0=-8, z1=128, faces=['top'])
        built = made_shell.build(ground(top))
        cz, hz = built['mesh']['bounds'][2], built['mesh']['bounds'][5]
        self.assertAlmostEqual(cz - hz, -8.0, places=3)
        self.assertAlmostEqual(cz + hz, 128.0, places=3)
        flat = made_shell.build(dict(ground(top), role='structure'))
        self.assertAlmostEqual(flat['mesh']['bounds'][5], 0.0, places=3)

    def test_a_ramp_is_filled_under_its_floor(self):
        # (from its right side over to its left, so its floor faces up)
        profile = dict(closed=False, points=[[120, -160], [96, 0], [-96, 0], [-120, -160]])
        ramp = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [300, 0, 80], [500, 0, 80]]),
                    profile=profile, ends=['flat', 'flat'])
        solids = made_shell.solids(ground(ramp))
        self.assertAlmostEqual(collision_top(solids, 400, 0), 80.0, places=2)
        self.assertAlmostEqual(collision_top(solids, 150, 50), 40.0, delta=1.0)
        self.assertIsNone(collision_top(solids, 400, 200))


# ---------------------------------------------------------------------------------------------------- the Build
try:
    import labpaths  # noqa: E402
    BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
except Exception as error:      # pragma: no cover
    BAR, NO_BAR = None, str(error)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class GroundBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        p = Package(BAR)
        comp = p.own(p.by_name['TheWorld.PersistentLevel.XComLevelActor_131'], 'StaticMeshComponent')
        asphalt = p.name(p.refs(p.effective(comp, 'Materials'))[0])
        skin = dict(look=dict(mesh='x', material=asphalt), map=dict(mode='box', repeat=256),
                    paint=dict(level=LEVEL, steep=STEEP, seed=2))
        part = dict(mound(), rough=dict(seed=3, layers=[dict(grain=64, depth=3)]))
        cls.numbers = dict(role='ground', skins=[skin], parts=[part])
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        copies = [dict(actor='XComLevelActor_131', label='Mound', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='shell', version=1, shell=cls.numbers))]
        cls.m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Grounds', copies))
        cls.q = Package(out / 'Grounds.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_mound_is_painted_and_collides_as_land(self):
        import gen_mesh
        q = self.q
        comp = q.own(self.sec['Mound'], 'StaticMeshComponent')
        lod = gen_mesh.read(q, q.own(comp, 'StaticMesh'))['lods'][0]
        colours = {bytes(c) for c in lod['colours']}
        self.assertGreater(len(colours), 3)
        rec = next(r for r in self.m['nativeCopies']['generatedWalls'] if r['label'] == 'Mound')
        self.assertEqual((rec['kind'], rec['role']), ('shell', 'ground'))
        self.assertEqual(rec['solids'], len(made_shell.solids(self.numbers)))
        self.assertTrue(rec['simpleCollision'])
        # a made ground collides and is walked on, a floor
        self.assertIs(q.effective(self.sec['Mound'], 'bCollideActors', False), True)
        flags = {f['label']: f for f in self.m['nativeCopies'].get('pieceFlags', {}).get('onCopies', [])}
        after = flags['Mound']['after']
        self.assertEqual({k: after[k] for k in ('walking', 'floor')}, dict(walking='on', floor='on'))


if __name__ == '__main__':
    unittest.main()
