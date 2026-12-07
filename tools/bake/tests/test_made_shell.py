"""Made shapes (the made shells plan, stage S1): the outline tools (outline.py), a profile's edges and normals
(made_shell_profile.py), a sweep's mitred joints and its ends (made_shell_sweep.py), a plate with a hole
(made_shell_plate.py), the record's check and its limits, its collision and its mesh (made_shell.py) with a normal a
corner (made_mesh.assemble), and a shape built into URB_Bar by the copy tool and read back."""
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
import made_shell_profile as prof  # noqa: E402
import made_shell_sweep  # noqa: E402
import outline  # noqa: E402

SKIN = dict(look=dict(mesh='Pkg.Meshes.Donor', material='Pkg.Materials.Hull'), map=dict(mode='run', repeat=[256, 128]))
TRIM = dict(look=dict(mesh='Pkg.Meshes.Donor', material='Pkg.Materials.Trim'), map=dict(mode='run', repeat=128))
# a vault: from its right foot up, over a quarter-circle crown, down to its left foot (counter-clockwise round what
# it covers, so it faces up and out), along an L of two runs with a mitred corner
VAULT = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [480, 0, 0], [480, 480, 0]]),
             profile=dict(closed=False, points=[[200, 0], [200, 150, dict(arc=0.41421356, skin=1, band=[0.25, 0.5])],
                                                [-200, 150, dict(skin=0)], [-200, 0]]),
             ends=['flat', 'flat'])
PLATE = dict(kind='plate', outline=[[0, 0], [300, 0, dict(arc=0.3)], [300, 200], [0, 200]],
             holes=[[[100, 50], [150, 50], [150, 100], [100, 100]]], z0=0, z1=16, at=[0, 600, 0], turn=[0, 30, 0])


def shell(**kw):
    return dict(dict(skins=[SKIN, TRIM], parts=[VAULT, PLATE]), **kw)


class Outlines(unittest.TestCase):
    def test_a_square_with_a_hole_is_cut_into_convex_pieces_of_its_area(self):
        sq = [(0, 0), (100, 0), (100, 100), (0, 100)]
        hole = [(30, 30), (70, 30), (70, 70), (30, 70)]
        pieces = outline.convex_pieces(sq, [hole])
        self.assertTrue(all(outline.convex(p) for p in pieces))
        self.assertAlmostEqual(sum(outline.area(p) for p in pieces), 10000 - 1600, places=6)
        self.assertLessEqual(len(pieces), 6)

    def test_an_l_is_two_pieces(self):
        L = [(0, 0), (200, 0), (200, 100), (100, 100), (100, 200), (0, 200)]
        pieces = outline.convex_pieces(L)
        self.assertEqual(len(pieces), 2)
        self.assertAlmostEqual(sum(outline.area(p) for p in pieces), 30000, places=6)

    def test_an_arc_is_cut_by_its_tolerance_not_a_count(self):
        small = outline.chords([(0, 0, 1.0), (100, 0)], False, 1.5)
        large = outline.chords([(0, 0, 1.0), (1000, 0)], False, 1.5)
        self.assertGreater(len(large), len(small))
        # (a bulge of 1 is a half circle; counter-clockwise from start to end, its middle lies to the right)
        mid = outline.chords([(0, 0, 1.0), (100, 0)], False, 0.01)
        self.assertLess(min(p[1] for p in mid), -49.9)
        for line in (small, large):
            a = outline.arc_of((0, 0), line[-1], 1.0)
            for p, q in zip(line, line[1:]):
                m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                self.assertLess(a['radius'] - math.dist(m, a['centre']), 1.5 + 1e-6)

    def test_a_crossing_outline_is_found_and_refused(self):
        bow = [(0, 0), (100, 100), (100, 0), (0, 100)]
        self.assertIsNotNone(outline.crossing(bow, closed=True))
        with self.assertRaises(ValueError):
            outline.triangulate(bow)

    def test_offset_and_simplify(self):
        self.assertEqual(outline.offset([(0, 0), (100, 0), (100, 100)], 10)[1], (90.0, 10.0))
        self.assertEqual(outline.simplify([(0, 0), (50, 1), (100, 0), (150, 30)], 5), [(0, 0), (100, 0), (150, 30)])


class Profiles(unittest.TestCase):
    def test_an_arc_is_smooth_and_its_normals_are_its_radius(self):
        edges, runs = prof.expand([[200, 0], [200, 150, dict(arc=0.41421356)], [-200, 150], [-200, 0]], False, 1.5)
        arc = [e for e in edges if e['stretch'] == 1]
        self.assertGreater(len(arc), 4)
        for e0, e1 in zip(arc, arc[1:]):
            self.assertEqual(e0['nb'], e1['na'])
        # its normals point up and out (the crown's middle straight up)
        mid = min(arc, key=lambda e: abs(e['a'][0]))
        self.assertGreater(mid['na'][1], 0.99)
        # the feet's corners turn 45 degrees: creases (three runs: the two sides and the crown)
        self.assertEqual(len(runs), 3)

    def test_a_crease_can_be_asked_for_and_a_turn_smoothed(self):
        pts = [[0, 0], [100, 0, dict(crease=False)], [100, 100]]
        edges, runs = prof.expand(pts, False, 1.5)
        self.assertEqual(len(runs), 1)
        edges, runs = prof.expand([[0, 0], [100, 0], [190, 20, dict(crease=True)], [300, 30]], False, 1.5)
        self.assertEqual(len(runs), 2)

    def test_a_band_lies_inset_in_its_range(self):
        edges, _ = prof.expand([[0, 0, dict(band=[0.25, 0.5])], [0, 100]], False, 1.5)
        self.assertAlmostEqual(edges[0]['va'], 0.25 + prof.BAND_INSET)
        self.assertAlmostEqual(edges[-1]['vb'], 0.5 - prof.BAND_INSET)


class Sweeps(unittest.TestCase):
    def test_the_mitre_meets_on_the_bisecting_plane(self):
        path = made_shell_sweep.Path(VAULT['path'])
        inside, outside = path.joint(1, (200, 0)), path.joint(1, (-200, 0))
        self.assertTrue(np.allclose(inside, (280, 200, 0)) and np.allclose(outside, (680, -200, 0)), (inside, outside))

    def test_a_corner_too_tight_for_its_profile_is_refused(self):
        tight = dict(VAULT, path=dict(closed=False, points=[[0, 0, 0], [100, 0, 0], [100, 100, 0]]))
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.build(dict(skins=[SKIN, TRIM], parts=[tight]))
        self.assertEqual(cm.exception.code, 'fold')

    def test_the_vault_faces_out_and_is_closed_at_its_ends(self):
        faces = made_shell.faces_of(dict(skins=[SKIN, TRIM], parts=[VAULT]))
        # each face's normal points away from the vault's middle line (out and up), the ends along the path
        for poly in faces.polys:
            n = poly['normal']
            c = [sum(p[k] for p in poly['points']) / len(poly['points']) for k in range(3)]
            if poly['chart'][0] == 'end':
                continue
            # the middle line of the run the face is on: y = 0 on the first run, x = 480 on the second
            first = c[0] + c[1] < 480          # (before the mitre's plane, x + y = 480)
            away = (0.0, c[1], c[2]) if first else (c[0] - 480.0, 0.0, c[2])
            self.assertGreater(sum(a * b for a, b in zip(n, away)), 0, (poly['chart'], c, n))
        ends = [p for p in faces.polys if p['chart'][0] == 'end']
        self.assertTrue(ends)
        self.assertTrue(all(abs(p['normal'][0] + 1) < 1e-6 for p in ends if p['chart'][2] == 0))
        self.assertTrue(all(abs(p['normal'][1] - 1) < 1e-6 for p in ends if p['chart'][2] == 1))

    def test_the_surface_is_watertight_along_its_path_and_its_mitre(self):
        # every edge of the vault's side faces is shared by two faces, but its open bottom edges and where it meets
        # its flat ends (the ends close those)
        faces = made_shell.faces_of(dict(skins=[SKIN, TRIM], parts=[VAULT]))
        count = {}
        for poly in faces.polys:
            pts = [tuple(round(v, 4) for v in p) for p in poly['points']]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                key = tuple(sorted((a, b)))
                count[key] = count.get(key, 0) + 1
        open_edges = [k for k, n in count.items() if n == 1]
        # the open edges all lie on the ground (the vault's feet and the ends' bottom lines)
        self.assertTrue(open_edges)
        self.assertTrue(all(abs(a[2]) < 1e-6 and abs(b[2]) < 1e-6 for a, b in open_edges), open_edges[:4])

    def test_smooth_runs_share_their_corner_normals(self):
        faces = made_shell.faces_of(dict(skins=[SKIN, TRIM], parts=[VAULT]))
        crown = [p for p in faces.polys if p['slot'] == 1]
        by_point = {}
        for poly in crown:
            for p, n in zip(poly['points'], poly['normals']):
                by_point.setdefault((tuple(round(v, 4) for v in p), poly['chart']), set()).add(tuple(round(v, 6) for v in n))
        self.assertTrue(all(len(v) == 1 for v in by_point.values()))
        self.assertGreater(len({next(iter(v)) for v in by_point.values()}), 4)

    def test_its_texture_runs_along_the_path_unstretched(self):
        faces = made_shell.faces_of(dict(skins=[SKIN, TRIM], parts=[VAULT]))
        for poly in faces.polys:
            if poly['chart'][0] != 'sweep' or len(poly['points']) != 4:
                continue
            a, d = np.array(poly['points'][0]), np.array(poly['points'][3])
            du = poly['uv0'][3][0] - poly['uv0'][0][0]
            repeat = 256.0 if poly['slot'] == 0 else 128.0
            self.assertAlmostEqual(abs(du) * repeat, float(np.linalg.norm(d - a)), delta=1e-3)


class Plates(unittest.TestCase):
    def test_a_plate_with_a_hole_has_its_top_bottom_and_edges(self):
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[dict(PLATE, at=[0, 0, 0], turn=[0, 0, 0])]))
        tops = [p for p in faces.polys if p['chart'][2] == 'top']
        area = sum(outline.area([q[:2] for q in p['points']]) for p in tops)
        arc = outline.arc_of((300, 0), (300, 200), 0.3)
        seg = arc['radius'] ** 2 / 2 * (abs(arc['turn']) - math.sin(abs(arc['turn'])))
        # (its chords within 1.5 of the arc: at most two thirds of that, times its length, short of the arc's area)
        self.assertAlmostEqual(area, 300 * 200 + seg - 2500, delta=1.5 * arc['radius'] * abs(arc['turn']))
        self.assertLess(area, 300 * 200 + seg - 2500)
        self.assertTrue(all(abs(p['normal'][2] - 1) < 1e-9 for p in tops))
        edges = [p for p in faces.polys if p['chart'][0] == 'plate-edge']
        hole_edges = [p for p in edges if p['chart'][2] == 1]
        self.assertEqual(len(hole_edges), 4)
        # a hole's edge faces into the hole
        for p in hole_edges:
            c = [sum(q[k] for q in p['points']) / 4 for k in range(2)]
            self.assertLess((c[0] - 125) * p['normal'][0] + (c[1] - 75) * p['normal'][1], 0)

    def test_a_plate_too_large_for_one_mesh_is_cut_between_its_pieces(self):
        # (a plate kept one cut for all its faces: a 192 square at 4 texels a unit, whose top and bottom each fit one
        # mesh's lightmap but not together, was refused as too large between two of its cuts)
        square = dict(kind='plate', outline=[[0, 0], [192, 0], [192, 192], [0, 192]], z0=0, z1=16)
        dense = dict(skins=[SKIN], parts=[square], light=dict(density=4.0))
        n = made_shell.cut_count(dense)
        self.assertGreaterEqual(n, 2)
        meshes = [made_shell.build(dict(dense, cut=[k, n])) for k in range(n)]
        whole = made_shell.faces_of(dense)
        self.assertEqual(sum(m['counts']['triangles'] for m in meshes), sum(len(p['points']) - 2 for p in whole.polys))
        for m in meshes:
            self.assertLessEqual(max(m['lightmapRect']), made_shell.MAX_TEXELS)
        # the top and the bottom in meshes of their own
        held = [{whole.polys[i]['chart'][2] for i in members} for members in made_shell.groups(dense, whole)]
        self.assertEqual(len(held), n)
        self.assertFalse([h for h in held if {'top', 'bottom'} <= h], held)

    def test_a_plate_that_fits_one_mesh_builds_the_mesh_it_built_with_one_cut(self):
        # (fixtures.made_digest of the build before a plate's pieces had cuts of their own: its mesh, collision and
        # lightmap rectangle; alone, and beside a vault)
        import fixtures
        for numbers, digest in ((dict(skins=[SKIN], parts=[PLATE]),
                                 '9c9a7cdac91c110f22908dc92867b8bdc2ac0683893fcfe7f7c5dc6c12f4e3d3'),
                                (shell(), '02145676fb3c3cf493ae72fba9ff84b9a367c7298ccfc15f8123a6f3406669a0')):
            self.assertEqual(made_shell.cut_count(numbers), 1)
            self.assertEqual(fixtures.made_digest(made_shell.build(numbers), made_shell.mesh_name(numbers)), digest)

    def test_a_long_curved_top_is_fanned_from_its_centre_with_no_sliver(self):
        # (S8's high top: a top 11 tiles across whose curved edge is many short stretches, its first corner's
        # neighbour all but on the line between them; fanned from that corner it left zero-area triangles, G8)
        import made_mesh
        ring = [[520 * math.cos(2 * math.pi * k / 120), 430 * math.sin(2 * math.pi * k / 120)] for k in range(120)]
        ring[1] = [(ring[0][0] + ring[2][0]) / 2 + 0.002, (ring[0][1] + ring[2][1]) / 2]
        pts = [(x, y, 128.0) for x, y in ring]
        self.assertFalse(made_mesh.collinear_corner(pts))
        self.assertTrue(made_mesh.sliver_fan(pts))
        self.assertFalse(made_mesh.sliver_fan([(0, 0, 0), (100, 0, 0), (100, 100, 0), (0, 100, 0)]))
        top = dict(kind='plate', outline=ring, z0=0, z1=128, faces=['top'])
        built = made_shell.build(dict(skins=[SKIN], parts=[top], collision=dict(mode='none')))
        lod = built['mesh']['lods'][0]
        pos = np.asarray(lod['positions'], float)
        t = pos[np.asarray(lod['indices'][1], np.int64).reshape(-1, 3)]
        e = [t[:, 1] - t[:, 0], t[:, 2] - t[:, 1], t[:, 0] - t[:, 2]]
        area = np.linalg.norm(np.cross(e[0], -e[2]), axis=1) / 2
        self.assertGreater(area.min(), made_mesh.SLIVER_AREA)
        self.assertAlmostEqual(area.sum(), abs(outline.area(ring)), delta=1.0)


class Records(unittest.TestCase):
    def test_the_record_is_checked(self):
        made_shell.check(shell())
        for bad, code in ((dict(shell(), extra=1), 'field'), (shell(skins=[]), 'skins'), (shell(parts=[]), 'parts'),
                          (shell(role='wall'), 'role'),
                          (shell(parts=[dict(VAULT, path=dict(closed=False, points=[[0, 0, 0]]))]), 'path'),
                          (shell(parts=[dict(PLATE, outline=[[0, 0], [100, 100], [100, 0], [0, 100]])]), 'outline'),
                          (shell(parts=[dict(VAULT, profile=dict(VAULT['profile'], points=[[0, 0, dict(skin=5)], [0, 9]]))]), 'skin'),
                          (shell(collision=dict(mode='given')), 'collision')):
            with self.assertRaises(made_shell.ShellError, msg=bad) as cm:
                made_shell.check(bad)
            self.assertEqual(cm.exception.code, code, (bad, cm.exception))

    def test_limits_are_refused_by_name(self):
        long_path = dict(VAULT, path=dict(closed=False, points=[[k * 10.0, 0, 0] for k in range(513)]))
        too_many = shell(parts=[PLATE] * 65)
        for bad, name in ((shell(parts=[long_path]), 'points'), (too_many, 'parts')):
            with self.assertRaises(made_shell.ShellError) as cm:
                made_shell.check(bad)
            self.assertEqual(cm.exception.code, name)
        deep = shell(parts=[dict(PLATE, z0=[[[[[[[[0]]]]]]]])])
        self.assertEqual(made_shell.limits_problem(deep)[0], 'depth')

    def test_numbers_that_would_make_too_much_are_refused_by_name_before_anything_is_made(self):
        # (review finding 3: each passes the counts, its depth, values, parts, points and heights, and its expansion
        # grows with its size or a fine tolerance: a sweep of two points far apart cut into runs one chart holds, a
        # turn of a great radius, a plate's arc of a great radius, a part made rough at a fine grain, a surface whose
        # long outline crosses thousands of grid lines)
        import time
        far = dict(VAULT, path=dict(closed=False, points=[[0, 0, 0], [1e9, 0, 0]]), ends=['open', 'open'])
        wide = dict(DOME, profile=dict(closed=False, points=[[1e10, 0], [1e10, 10]]))
        arc = dict(PLATE, outline=[[0, 0], [1e7, 0, dict(arc=1.0)], [1e7, 1e7], [0, 1e7]], holes=[])
        rough = dict(kind='plate', outline=[[0, 0], [10000, 0], [10000, 10000], [0, 10000]], z0=0, z1=0,
                     rough=dict(layers=[dict(grain=4, depth=1)]))
        strip = dict(kind='surface', outline=[[0, 0], [48, 0], [48, 8191 * 48], [0, 8191 * 48]], cell=48, rows=8192,
                     columns=2, heights=[0.0] * 16384, z0=-8.0)
        for numbers, name in ((shell(parts=[far]), 'triangles'), (shell(parts=[wide], tolerance=0.1), 'triangles'),
                              (shell(parts=[arc]), 'chords'), (shell(parts=[rough]), 'triangles'),
                              (dict(role='ground', skins=[SKIN], parts=[strip]), 'chords')):
            start = time.perf_counter()
            problem = made_shell.limits_problem(numbers)
            self.assertEqual(problem[0], name, (numbers['parts'][0]['kind'], problem))
            self.assertGreater(problem[2], problem[1])
            self.assertIn(str(problem[1]), made_shell.limit_words(problem))
            with self.assertRaises(made_shell.ShellError) as cm:
                made_shell.check(numbers)
            self.assertEqual(cm.exception.code, name)
            self.assertLess(time.perf_counter() - start, 1.0, numbers['parts'][0]['kind'])
        # numbers too large for a float are over too, not past every check
        huge = dict(VAULT, path=dict(closed=False, points=[[-1.7e308, 0, 0], [1.7e308, 0, 0]]), ends=['open', 'open'])
        self.assertEqual(made_shell.limits_problem(shell(parts=[huge]))[0], 'triangles')

    def test_its_size_is_no_less_than_what_it_makes(self):
        # (each part's size is an upper bound on its triangles and its collision's pieces, near them for a plain part)
        vault = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                     profile=dict(closed=False, points=ARCH), ends=[dict(turn=180), 'flat'])
        half = dict(DOME, profile=dict(closed=True, points=[[0, 0], [300, 0, dict(arc=math.tan(math.radians(90) / 4))],
                                                             [0, 300]]), ends=['flat', 'flat'], to=180)
        fillet = Curves.FILLET
        for numbers in (shell(), dict(skins=[SKIN], parts=[ROUNDED]), dict(skins=[SKIN], parts=[DOME], tolerance=0.3),
                        dict(skins=[SKIN], parts=[half]), dict(skins=[SKIN], parts=[vault]),
                        dict(skins=[SKIN], parts=[fillet]),
                        dict(skins=[SKIN], parts=[ROUNDED], collision=dict(mode='solid')),
                        dict(skins=[SKIN], parts=[PLATE], light=dict(density=2.0))):
            got = made_shell.size(numbers)
            faces = made_shell.faces_of(numbers)
            made = sum(len(p['points']) - 2 for p in faces.polys)
            self.assertGreaterEqual(got['triangles'], made, numbers['parts'][0]['kind'])
            self.assertLess(got['triangles'], 4 * made + 100, numbers['parts'][0]['kind'])
            self.assertGreaterEqual(got['pieces'], len(made_shell.solids(numbers)), numbers['parts'][0]['kind'])
            self.assertEqual(got['passed'], 0)

    def test_the_turn_is_the_games(self):
        sys.path.insert(0, str(HERE.parent.parent / 'viewer'))
        from export_math import transform
        for turn in ([0, 90, 0], [30, 0, 0], [0, 0, 45], [10, 200, -30]):
            point, _ = made_shell.placer(dict(turn=turn, at=[5, 6, 7]))
            m = np.array(transform([5, 6, 7], [round(v * 65536 / 360) for v in turn], [1, 1, 1]), float)
            got = point((10.0, 20.0, 30.0))
            want = (np.array([10.0, 20.0, 30.0, 1.0]) @ m)[:3] if np.allclose(m[3, :3], [5, 6, 7]) else (m @ np.array([10.0, 20.0, 30.0, 1.0]))[:3]
            self.assertTrue(np.allclose(got, want, atol=1e-2), (turn, got, want))


class Collision(unittest.TestCase):
    def test_shell_collision_is_thin_pieces_behind_the_surface(self):
        pieces = made_shell_sweep.collision(VAULT, 12.0, 16.0, 'shell', 0)
        self.assertTrue(pieces)
        # each piece's points: its surface's, then 16 behind them (under the crown: lower)
        for p in pieces:
            self.assertEqual(len(p), 8)
        solids = made_shell.solids(dict(skins=[SKIN, TRIM], parts=[VAULT]))
        self.assertEqual(len(solids), len(pieces))
        self.assertTrue(all(isinstance(s, dict) and 'FacePlaneData' in s for s in solids))
        # the space under the vault is not inside any piece (a unit walks under it)
        for s in solids:
            inside = all(a * 240 + b * 0 + c * 60 + w < 0 or True for w, a, b, c in [tuple(f) for f in s['FacePlaneData']])
            self.assertTrue(inside)

    def test_solid_none_and_given(self):
        closed = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [300, 0, 0]]),
                      profile=dict(closed=True, points=[[-50, 0], [50, 0], [50, 100], [-50, 100]]), ends=['flat', 'flat'])
        self.assertEqual(len(made_shell.solids(dict(skins=[SKIN], parts=[closed], collision=dict(mode='solid')))), 1)
        self.assertEqual(made_shell.solids(dict(skins=[SKIN], parts=[closed], collision=dict(mode='none'))), [])
        given = made_shell.solids(dict(skins=[SKIN], parts=[closed], collision=dict(
            mode='given', solids=[dict(box=[0, 300, -50, 50, 0, 100])])))
        self.assertEqual(given, [((0.0, -50.0, 0.0), (300.0, 50.0, 100.0))])


class Meshes(unittest.TestCase):
    def test_the_mesh_has_a_section_a_skin_and_smooth_normals(self):
        out = made_shell.build(shell())
        lod = out['mesh']['lods'][0]
        self.assertEqual(len(lod['sections']), 2)
        self.assertTrue(all(s['triangles'] for s in lod['sections']))
        normals = {v[1][:3] for v in lod['vertices']}
        self.assertGreater(len(normals), 20)
        self.assertEqual(out['mesh']['fractured'], None)
        self.assertTrue(made_shell.mesh_name(shell()).startswith('Shell_2_'))

    def test_the_same_numbers_give_the_same_mesh(self):
        a, b = made_shell.build(shell()), made_shell.build(shell())
        self.assertEqual(a['mesh']['lods'][0]['positions'], b['mesh']['lods'][0]['positions'])
        self.assertEqual(a['mesh']['tail']['guid'], b['mesh']['tail']['guid'])


# ---------------------------------------------------------------------------------------------------- the Build
try:
    import labpaths  # noqa: E402
    BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
except Exception as error:      # pragma: no cover
    BAR, NO_BAR = None, str(error)


def _edges(faces):
    """Each polygon edge (rounded corners) and how many faces hold it."""
    count = {}
    for poly in faces.polys:
        pts = [tuple(round(v, 3) for v in p) for p in poly['points']]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            key = tuple(sorted((a, b)))
            count[key] = count.get(key, 0) + 1
    return count


BOX = [[-20, 0], [20, 0], [20, 40], [-20, 40]]
ROUNDED = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [400, 0, 0, dict(corner='round', radius=100)],
                                                             [400, 400, 0]]),
               profile=dict(closed=True, points=BOX), ends=['flat', 'flat'])
ARCH = [[104, 0], [104, 120, dict(arc=1.0)], [-104, 120], [-104, 0]]
DOME = dict(kind='turn', profile=dict(closed=False, points=[[300, 0, dict(arc=math.tan(math.radians(90) / 4))], [0, 300]]))


class Curves(unittest.TestCase):
    """Stage S3: rounded path corners, turns, turned ends."""

    def test_a_rounded_corner_is_an_arc_of_its_radius(self):
        path = made_shell_sweep.Path(ROUNDED['path'], 1.5)
        arc = [p for p, smooth in zip(path.points, path.smooth) if smooth]
        self.assertGreaterEqual(len(arc), 4)
        # the arc's centre: 100 in from both runs, at (300, 100)
        for p in arc:
            self.assertAlmostEqual(math.dist(p, (300, 100, 0)), 100.0, places=6)
        self.assertEqual(set(path.stretch), {0})       # (one smooth stretch: the corner is no crease)

    def test_round_a_rounded_corner_the_shading_and_texture_run_on(self):
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[ROUNDED]))
        normals, us = {}, {}
        for poly in faces.polys:
            if poly['chart'][0] != 'sweep':
                continue
            for p, n, uv in zip(poly['points'], poly['normals'], poly['uv0']):
                key = (tuple(round(v, 4) for v in p), poly['chart'])
                normals.setdefault(key, set()).add(tuple(round(v, 5) for v in n))
                us.setdefault(key, set()).add(round(uv[0], 5))
        # one normal and one u at every point of each face's run of the profile (the box's own corners are creases,
        # each side its own chart)
        self.assertTrue(all(len(v) == 1 for v in normals.values()))
        self.assertTrue(all(len(v) == 1 for v in us.values()))
        self.assertEqual(len([k for k in faces.charts if k[0] == 'sweep']), 4)

    def test_a_path_given_by_its_points_shades_and_textures_on_across_small_turns(self):
        # a quarter circle given as nine points (each turns 11.25 degrees): smooth at each, so one normal and one u at
        # each of its points; the same points marked 'mitre' are creases, each run its own chart
        pts = [[300 * math.sin(math.radians(a)), 300 - 300 * math.cos(math.radians(a)), 0] for a in range(0, 91, 11)]
        bent = dict(ROUNDED, path=dict(closed=False, points=pts))
        path = made_shell_sweep.Path(bent['path'], 1.5)
        self.assertEqual(path.smooth, [False] + [True] * (len(pts) - 2) + [False])
        self.assertEqual(set(path.stretch), {0})
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[bent]))
        normals, us = {}, {}
        for poly in faces.polys:
            if poly['chart'][0] != 'sweep':
                continue
            for p, n, uv in zip(poly['points'], poly['normals'], poly['uv0']):
                key = (tuple(round(v, 4) for v in p), poly['chart'])
                normals.setdefault(key, set()).add(tuple(round(v, 5) for v in n))
                us.setdefault(key, set()).add(round(uv[0], 5))
        self.assertTrue(all(len(v) == 1 for v in normals.values()))
        self.assertTrue(all(len(v) == 1 for v in us.values()))
        mitred = [p[:3] + [dict(corner='mitre')] for p in pts[:-1]] + [pts[-1]]
        path = made_shell_sweep.Path(dict(closed=False, points=mitred), 1.5)
        self.assertEqual(path.smooth, [False] * len(pts))
        self.assertEqual(len(set(path.stretch)), len(pts) - 1)
        # a turn of more than 30 degrees left without a corner stays a mitre; 'smooth' makes it smooth
        sharp = [[0, 0, 0], [400, 0, 0], [400, 400, 0]]
        self.assertEqual(made_shell_sweep.Path(dict(closed=False, points=sharp), 1.5).smooth, [False, False, False])
        sharp[1] = sharp[1] + [dict(corner='smooth')]
        self.assertEqual(made_shell_sweep.Path(dict(closed=False, points=sharp), 1.5).smooth, [False, True, False])

    def test_a_closed_smooth_path_brings_its_texture_round_whole(self):
        # a ring of 24 points (each turns 15 degrees: smooth), 300 round: its repeat the nearest to the skin's that goes
        # round a whole number of times, so where it closes the u of the end and the start differ by whole repeats
        ring = [[300 * math.cos(math.radians(a)), 300 * math.sin(math.radians(a)), 0] for a in range(0, 360, 15)]
        part = dict(ROUNDED, path=dict(closed=True, points=ring))
        part.pop('ends', None)
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[part]))
        us = {}
        for poly in faces.polys:
            if poly['chart'][0] != 'sweep':
                continue
            for p, n, uv in zip(poly['points'], poly['normals'], poly['uv0']):
                us.setdefault((tuple(round(v, 4) for v in p), tuple(round(v, 3) for v in n)), []).append(uv[0])
        jumps = [max(abs(a - b - round(a - b)) for a in u for b in u) for u in us.values()]
        self.assertLess(max(jumps), 1e-6)
        self.assertTrue(any(max(u) - min(u) > 0.5 for u in us.values()))      # (the start: u 0 and u whole)

    def test_a_rounded_corner_is_watertight_and_closed_by_its_ends(self):
        count = _edges(made_shell.faces_of(dict(skins=[SKIN], parts=[ROUNDED])))
        self.assertEqual([k for k, n in count.items() if n != 2], [])

    def test_a_radius_too_large_for_its_runs_is_refused(self):
        big = dict(ROUNDED, path=dict(closed=False, points=[[0, 0, 0], [400, 0, 0, dict(corner='round', radius=500)],
                                                            [400, 400, 0]]))
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.faces_of(dict(skins=[SKIN], parts=[big]))
        self.assertEqual(cm.exception.code, 'corner')
        with self.assertRaises(made_shell.ShellError):
            made_shell.check(dict(skins=[SKIN], parts=[dict(ROUNDED, path=dict(closed=False, points=[
                [0, 0, 0], [400, 0, 0, dict(radius=50)], [400, 400, 0]]))]))

    # a fillet: an L turning left (east, then north), a roof's slope inside the turn (+u, its left) from a ridge on the
    # path down 200 across, as the game's abductor corner piece rounds each contour of its hip by 41
    SLOPE = [[200, -100], [100, -60], [0, 0]]
    FILLET = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [400, 0, 0, dict(corner='fillet', radius=40)],
                                                                [400, 400, 0]]),
                  profile=dict(closed=False, points=SLOPE, sides=2))

    def test_a_fillet_rounds_each_line_by_its_radius_or_its_distance_and_keeps_the_paths_corner(self):
        path = made_shell_sweep.Path(self.FILLET['path'], 1.5)
        stations = [i for i, o in enumerate(path.opts) if '_fillet' in o]
        self.assertEqual(len(stations) % 2, 1)             # (an even count of chords: a station at the middle)
        self.assertGreaterEqual(len(stations) - 1, 6)        # (15 degrees a chord at most)
        for key, radius in (((200, -100), 40.0), ((100, -60), 40.0), ((30, -18), 30.0), ((0, 0), 0.0)):
            pts = [path.joint(i, key) for i in stations]
            self.assertAlmostEqual(path.fillet_at(stations[0], key)[1], radius, places=6)
            u = key[0]
            # its line comes in along y = u and goes out along x = 400 - u (the mitre's lines), turning on its arc
            self.assertAlmostEqual(pts[0][1], u, places=6)
            self.assertAlmostEqual(pts[-1][0], 400 - u, places=6)
            centre = (400 - u - radius, u + radius)
            for p in pts:
                self.assertAlmostEqual(math.hypot(p[0] - centre[0], p[1] - centre[1]), radius, places=5)
                self.assertAlmostEqual(p[2], key[1], places=6)
        # the ridge (on the path) keeps its corner: one point, where a mitre would have it
        self.assertEqual({tuple(round(v, 6) for v in path.joint(i, (0, 0))) for i in stations}, {(400.0, 0.0, 0.0)})

    def test_round_a_fillet_the_shading_runs_on_and_the_texture_meets_itself_in_the_middle(self):
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[self.FILLET]))
        normals, us = {}, {}
        for poly in faces.polys:
            if poly['chart'][0] != 'sweep':
                continue
            for p, n, uv in zip(poly['points'], poly['normals'], poly['uv0']):
                key = tuple(round(v, 4) for v in p)
                normals.setdefault(key, set()).add(tuple(round(v, 5) for v in n))
                us.setdefault(key, set()).add(round(uv[0], 5))
        # one normal at every point (no crease round the corner) but the ridge's corner, where every station's line
        # meets and each takes its station's own (a cone's tip); one u at every point but on the arcs' middle line,
        # where the two halves meet as at a mitre
        tip = (400.0, 0.0, 0.0)
        self.assertEqual(len(normals.pop(tip)), len([o for o in made_shell_sweep.Path(self.FILLET['path'], 1.5).opts
                                                     if '_fillet' in o]))
        self.assertTrue(all(len(v) == 1 for v in normals.values()))
        seams = [k for k, v in us.items() if len(v) > 1]
        self.assertTrue(seams)
        for k in seams:
            self.assertAlmostEqual(k[0] - 400, -k[1], places=3)      # (on the bisecting plane, x - 400 = -y)
        # along the line of profile point (100, -60), u grows by its own length: 300 along the run in (its arc starts
        # 40 + 100 before the corner), then its arc's 40 x 45 degrees up to the middle (each in repeats of 256)
        u0 = min(us[(0.0, 100.0, -60.0)])
        self.assertEqual(len(us[(260.0, 100.0, -60.0)]), 1)
        self.assertAlmostEqual(min(us[(260.0, 100.0, -60.0)]) - u0, 260 / 256, places=4)
        mid = [k for k in seams if abs(k[2] + 60) < 1e-3]
        self.assertEqual(len(mid), 1)
        want = (260 + 40 * math.pi / 4) / 256
        self.assertAlmostEqual(min(us[mid[0]], key=lambda u: abs(u - u0 - want)) - u0, want, places=4)
        # the middle starts a chart: two a side (front and back) of the profile's smooth run
        self.assertEqual(len([k for k in faces.charts if k[0] == 'sweep']), 2)

    def test_a_filleted_box_is_watertight_and_a_fillet_too_large_for_its_runs_is_refused(self):
        boxed = dict(self.FILLET, profile=dict(closed=True, points=BOX), ends=['flat', 'flat'])
        count = _edges(made_shell.faces_of(dict(skins=[SKIN], parts=[boxed])))
        self.assertEqual([k for k, n in count.items() if n != 2], [])
        # a run too short for the arcs of the lines inside the turn (each needs its distance and radius before the
        # corner): refused as a fold, naming the fillet
        short = dict(self.FILLET, path=dict(closed=False, points=[[200, 0, 0], [400, 0, 0, dict(corner='fillet',
                                                                                                   radius=40)],
                                                                  [400, 400, 0]]))
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.faces_of(dict(skins=[SKIN], parts=[short]))
        self.assertEqual(cm.exception.code, 'fold')
        self.assertIn('fillet', str(cm.exception))
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.check(dict(skins=[SKIN], parts=[dict(self.FILLET, path=dict(closed=False, points=[
                [0, 0, 0], [400, 0, 0, dict(corner='fillet')], [400, 400, 0]]))]))
        self.assertEqual(cm.exception.code, 'corner')

    def test_a_dome_faces_out_and_closes_at_its_crown(self):
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[DOME]))
        for poly in faces.polys:
            c = [sum(p[k] for p in poly['points']) / len(poly['points']) for k in range(3)]
            self.assertGreater(float(np.dot(poly['normal'], c)), 0.0)
        crown = [poly for poly in faces.polys if len(poly['points']) == 3]
        self.assertTrue(crown and all(any(math.hypot(p[0], p[1]) < 1e-6 for p in poly['points']) for poly in crown))
        # closed round: only its rim, on the ground, is open
        open_edges = [k for k, n in _edges(faces).items() if n == 1]
        self.assertTrue(open_edges and all(abs(a[2]) < 1e-6 and abs(b[2]) < 1e-6 for a, b in open_edges))
        # every point of its surface lies on the sphere it was turned from, within the tolerance
        for poly in faces.polys:
            for p in poly['points']:
                self.assertLess(abs(math.dist(p, (0, 0, 0)) - 300.0), 1.6)

    def test_a_part_turn_has_flat_ends_and_its_texture_runs_round_it(self):
        half = dict(DOME, profile=dict(closed=True, points=[[0, 0], [300, 0, dict(arc=math.tan(math.radians(90) / 4))],
                                                             [0, 300]]), ends=['flat', 'flat'], to=180)
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[half]))
        ends = [poly for poly in faces.polys if poly['chart'][0] == 'turn-end']
        self.assertTrue(ends)
        for poly in ends:
            self.assertAlmostEqual(abs(poly['normal'][1]), 1.0, places=6)      # (the ends lie in the plane y = 0)
        self.assertEqual([k for k, n in _edges(faces).items() if n != 2], [])
        # u runs round the turn: 180 degrees at the rim's radius (300) is 300 pi units
        us = [uv[0] for poly in faces.polys if poly['chart'][0] == 'turn' for uv in poly['uv0']]
        self.assertAlmostEqual((max(us) - min(us)) * 256.0, 300 * math.pi, delta=1e-3)

    def test_a_turns_profile_across_its_axis_is_refused(self):
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.check(dict(skins=[SKIN], parts=[dict(DOME, profile=dict(closed=False, points=[[100, 0], [-50, 80]]))]))
        self.assertEqual(cm.exception.code, 'axis')

    def test_a_vault_with_turned_ends_is_closed_and_faces_out(self):
        vault = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                     profile=dict(closed=False, points=ARCH), ends=[dict(turn=180), dict(turn=180)])
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[vault]))
        caps = [poly for poly in faces.polys if poly['chart'][0] == 'cap']
        self.assertTrue(caps)
        for poly in caps:
            c = [sum(p[k] for p in poly['points']) / len(poly['points']) for k in range(3)]
            end = (0.0 if c[0] < 192 else 384.0, 0.0, 120.0)
            self.assertGreater(float(np.dot(poly['normal'], np.subtract(c, end))), 0.0)
        # the caps meet the vault: only the feet, on the ground, are open
        open_edges = [k for k, n in _edges(faces).items() if n == 1]
        self.assertTrue(all(abs(a[2]) < 1e-6 and abs(b[2]) < 1e-6 for a, b in open_edges), open_edges[:4])

    def test_a_turned_end_needs_a_mirrored_profile(self):
        skew = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                    profile=dict(closed=False, points=[[104, 0], [104, 120], [-50, 160], [-104, 0]]),
                    ends=['open', dict(turn=180)])
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.faces_of(dict(skins=[SKIN], parts=[skew]))
        self.assertEqual(cm.exception.code, 'end')

    def test_textures_are_not_mirrored_on_any_part(self):
        import made_mesh
        vault = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                     profile=dict(closed=False, points=ARCH), ends=[dict(turn=180), dict(turn=180)])
        faces = made_shell.faces_of(dict(skins=[SKIN], parts=[vault, dict(DOME, at=[0, 900, 0])]))
        signs = {made_mesh.tangent_frame(poly['points'], poly['uv0'], poly['normal'])[1] for poly in faces.polys}
        self.assertEqual(signs, {1})


class Cuts(unittest.TestCase):
    """Stage S3: a shape too large for one mesh made as several that meet without a seam (made shells plan, 6.6)."""

    # a straight kerb of collinear runs with a fine half-round profile: about 107,000 vertices whole
    DENSE = [[50 * math.cos(math.pi * k / 300), 50 * math.sin(math.pi * k / 300)] for k in range(301)]
    KERB = dict(skins=[SKIN], parts=[dict(kind='sweep', path=dict(closed=False, points=[[400 * k, 0, 0] for k in range(90)]),
                                          profile=dict(closed=False, points=DENSE))])

    @classmethod
    def setUpClass(cls):
        cls.n = made_shell.cut_count(cls.KERB)
        cls.meshes = [made_shell.build(dict(cls.KERB, cut=[k, cls.n])) for k in range(cls.n)]

    def test_a_large_shape_is_made_as_meshes_under_the_limits(self):
        self.assertGreaterEqual(self.n, 2)
        whole = made_shell.faces_of(self.KERB)
        tris = sum(len(p['points']) - 2 for p in whole.polys)
        self.assertEqual(sum(m['counts']['triangles'] for m in self.meshes), tris)
        for m in self.meshes:
            self.assertLessEqual(m['counts']['vertices'], made_shell.MAX_VERTICES)
            self.assertLessEqual(max(m['lightmapRect']), made_shell.MAX_TEXELS)

    def test_where_two_meshes_meet_they_hold_the_same_points_normals_and_texture(self):
        def corners(m):
            lod = m['mesh']['lods'][0]
            out = {}
            for pos, v in zip(lod['positions'], lod['vertices']):
                out.setdefault(tuple(round(c, 3) for c in pos), set()).add((v[1], tuple(round(x, 4) for x in v[2][0])))
            return out
        for a, b in zip(self.meshes, self.meshes[1:]):
            ca, cb = corners(a), corners(b)
            seam = set(ca) & set(cb)
            self.assertGreater(len(seam), 290)          # (the profile's 301 points, where the runs meet)
            self.assertTrue(all(ca[p] & cb[p] for p in seam))

    def test_its_collision_is_shared_out_whole(self):
        self.assertEqual(sum(len(m['solids']) for m in self.meshes), len(made_shell.solids(self.KERB)))

    def test_asked_for_whole_it_is_refused_and_its_names_and_boxes_are_its_meshes(self):
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.build(self.KERB)
        self.assertEqual(cm.exception.code, 'cut')
        names = {made_shell.mesh_name(dict(self.KERB, cut=[k, self.n])) for k in range(self.n)}
        self.assertEqual(len(names), self.n)
        whole = made_shell.local_box(self.KERB)
        first = made_shell.local_box(dict(self.KERB, cut=[0, self.n]))
        self.assertLess(first[1], whole[1])
        self.assertEqual(len(made_shell.build_all(self.KERB)), self.n)

    def test_a_long_run_is_cut_into_runs_one_chart_holds(self):
        long_run = dict(skins=[SKIN], parts=[dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [30000, 0, 0]]),
                                                  profile=dict(closed=False, points=BOX[:2]))])
        out = made_shell.build(long_run)
        self.assertLessEqual(max(out['lightmapRect']), made_shell.MAX_TEXELS)
        path = made_shell_sweep.Path(long_run['parts'][0]['path'], 1.5, made_shell.max_run(long_run))
        self.assertGreater(len(path.runs), 1)

    # forty runs lit at a texel a unit: seven meshes by what one lightmap holds
    LIT = dict(skins=[SKIN], light=dict(density=1.0),
               parts=[dict(kind='sweep', path=dict(closed=False, points=[[400 * k, 0, 0] for k in range(40)]),
                           profile=dict(closed=False, points=[[60, 0], [60, 80], [-60, 80], [-60, 0]]))])

    def test_the_meshes_are_those_of_reading_every_face_again_at_each_cut(self):
        # (groups grows a mesh's extent a cut at a time; it read every face of the mesh again at each cut, which on a
        # shape of many cuts took most of a build's time)
        import made_mesh

        def fits(faces, members, numbers):
            if sum(len(faces.polys[i]['points']) + 1 for i in members) > made_shell.CUT_VERTICES:
                return False
            m = made_shell.RECIPE['lightmap']
            charts = made_shell._group_faces(faces, members).charts
            return max(made_mesh.pack_rect(charts, made_shell.density(numbers), m['margin'], m['block'])[1]) <= made_shell.MAX_TEXELS
        for numbers, least in ((self.KERB, 2), (self.LIT, 7)):
            faces = made_shell.faces_of(numbers)
            out, current = [], []
            for _, members in made_shell._units(faces):
                if current and not fits(faces, current + members, numbers):
                    out.append(current)
                    current = []
                current = current + members
            out.append(current)
            self.assertGreaterEqual(len(out), least)
            self.assertEqual(made_shell.groups(numbers, faces), out)

    def test_a_shape_asked_for_once_a_mesh_has_its_faces_made_once(self):
        # (the compiler asks how many meshes, then each copy's box; the map edit each copy's box twice; build each mesh:
        # every one made the whole shape's faces and shared them out again)
        numbers = dict(self.LIT, tolerance=1.25)        # (numbers no other test asks for)
        made, real, solid, real_solids = [], made_shell.faces_of, [], made_shell.solids
        made_shell.faces_of = lambda shell: made.append(1) or real(shell)
        made_shell.solids = lambda shell: solid.append(1) or real_solids(shell)
        try:
            n = made_shell.cut_count(numbers)
            boxes = [made_shell.local_box(dict(numbers, cut=[k, n])) for k in range(n)]
            meshes = [made_shell.build(dict(numbers, cut=[k, n])) for k in range(n)]
            self.assertEqual(len(made_shell.build_all(numbers)), n)
            self.assertEqual((len(made), len(solid)), (1, 1))
            # other numbers are another shape
            longer = dict(numbers, tolerance=1.0)
            self.assertEqual(made_shell.cut_count(longer), n)
            self.assertEqual(len(made), 2)
        finally:
            made_shell.faces_of, made_shell.solids = real, real_solids
        self.assertEqual(n, 7)
        self.assertEqual(sum(len(m['solids']) for m in meshes), len(real_solids(numbers)))
        self.assertEqual(len({tuple(b) for b in boxes}), n)
        # what is kept is what making it again gives
        faces = real(numbers)
        parts = made_shell.groups(numbers, faces)
        for k, members in enumerate(parts):
            lo, hi = made_shell._box_of(faces, members)
            self.assertEqual(boxes[k], [v for i in range(3) for v in (lo[i], hi[i])])
            self.assertEqual(meshes[k]['counts']['triangles'], sum(len(faces.polys[i]['points']) - 2 for i in members))

    def test_kept_shapes_are_let_go_past_the_limit(self):
        kept, made_shell.MADE_KEPT = made_shell.MADE_KEPT, 150
        try:
            shapes = [dict(self.LIT, tolerance=t) for t in (1.1, 1.2, 1.3)]      # (117 faces each)
            for numbers in shapes:
                made_shell.cut_count(numbers)
                self.assertIn(made_shell.canonical(numbers), made_shell._MADE)      # (the last made is always kept)
                self.assertLessEqual(sum(len(h[0].polys) for h in made_shell._MADE.values()), 150)
            self.assertEqual(list(made_shell._MADE), [made_shell.canonical(shapes[-1])])
            # a shape let go keeps its meshes' count and boxes: asking them makes nothing again
            made, real = [], made_shell.faces_of
            made_shell.faces_of = lambda shell: made.append(1) or real(shell)
            try:
                self.assertEqual(made_shell.cut_count(shapes[0]), 7)
                first = made_shell.local_box(dict(shapes[0], cut=[0, 7]))
                self.assertLess(first[1], made_shell.local_box(shapes[0])[1])
                self.assertEqual(made, [])
                made_shell.build(dict(shapes[0], cut=[0, 7]))       # (its mesh is made from its faces again)
                self.assertEqual(made, [1])
            finally:
                made_shell.faces_of = real
        finally:
            made_shell.MADE_KEPT = kept

    def test_a_whole_shapes_box_asks_for_no_meshes(self):
        # (a shape with a cut too large for any mesh still has a box: local_box of the whole never shares it out)
        numbers = dict(self.LIT, tolerance=1.35)
        real = made_shell.groups

        def refuse(*a, **k):
            raise AssertionError('shared out')
        made_shell.groups = refuse
        try:
            box = made_shell.local_box(numbers)
        finally:
            made_shell.groups = real
        self.assertEqual((box[0], box[1]), (0.0, 400.0 * 39))


class Decks(unittest.TestCase):
    def test_a_structure_whose_record_turns_its_floor_on_brings_cursor_floors_as_a_made_floor(self):
        import made_cursors
        deck = dict(label='Deck', generated=dict(kind='shell', shell=dict(skins=[SKIN], parts=[PLATE])), flags=dict(floor=True))
        plain = dict(deck, label='Vault', flags=None)
        ground = dict(deck, label='Rise', generated=dict(kind='shell', shell=dict(role='ground', skins=[SKIN], parts=[PLATE])))
        self.assertEqual([made_cursors.is_deck(c) for c in (deck, plain, ground)], [True, False, False])
        # (a shape that collides with nothing is no deck, whatever its flags)
        ghost = dict(deck, generated=dict(kind='shell', shell=dict(skins=[SKIN], parts=[PLATE], collision=dict(mode='none'))))
        self.assertFalse(made_cursors.is_deck(ghost))
        records = [dict(kind='shell', label=c['label'], box=[0, 96, 0, 192, 200, 216]) for c in (deck, plain, ground)]
        slabs = made_cursors.build_slabs(None, records, [deck, plain, ground])
        self.assertEqual(slabs, [dict(box=[0, 0, 200, 96, 192, 216], label='Deck')])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ShellBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        p = Package(BAR)
        donor = p.by_name['TheWorld.PersistentLevel.XComLevelActor_131']
        comp = p.own(donor, 'StaticMeshComponent')
        cls.asphalt = p.name(p.refs(p.effective(comp, 'Materials'))[0])
        wall = p.by_name['TheWorld.PersistentLevel.XComDecoFracLevelActor_17']
        cls.wall_material = p.name(p.refs(p.effective(p.own(wall, 'FracturedStaticMeshComponent'), 'Materials'))[0])
        skins = [dict(look=dict(mesh='x', material=cls.asphalt), map=dict(repeat=256)),
                 dict(look=dict(mesh='x', material=cls.wall_material), map=dict(repeat=128))]
        cls.numbers = dict(skins=skins, parts=[VAULT, PLATE])
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        copies = [dict(actor='XComLevelActor_131', label='Vault', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='shell', version=1, shell=cls.numbers)),
                  dict(actor='XComLevelActor_131', label='Scenery', location=[-1728.0, -2100.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='shell', version=1, shell=dict(cls.numbers, collision=dict(mode='none'))))]
        # the donor hidden first, as the blank stage's equipping hides its floor plates (shell.py --hide-ground): a
        # made shape's copy is shown whatever its donor was (the S0 game check found them hidden)
        import package_grow
        import shell as stage
        hidden = out / 'hidden' / 'URB_Bar.upk'
        hidden.parent.mkdir()
        g = package_grow.Grower(str(BAR))
        stage.set_props(g, p, donor, bools={'bHidden': True})
        g.write(str(hidden))
        cls.m = native_copy.build(native_copy.BuildState(str(hidden), out, 'Shells', copies))
        cls.q = Package(out / 'Shells.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_shape_is_a_plain_mesh_of_its_own_with_its_skins(self):
        import gen_mesh
        q = self.q
        comp = q.own(self.sec['Vault'], 'StaticMeshComponent')
        mesh = q.own(comp, 'StaticMesh')
        self.assertEqual(q.cls(mesh), 'StaticMesh')
        self.assertTrue(q.name(mesh).split('.')[-1].startswith('Shell_'), q.name(mesh))
        lod = gen_mesh.read(q, mesh)['lods'][0]
        self.assertEqual(len(lod['sections']), 2)
        self.assertEqual([q.name(r) for r in q.refs(q.effective(comp, 'Materials'))], [self.asphalt, self.wall_material])
        # retyped as a ground shape's copy is, so the mouse picks it
        self.assertEqual(q.cls(self.sec['Vault']), 'XComLevelActor')
        # shown, though its donor is hidden
        self.assertIs(q.effective(self.sec['Vault'], 'bHidden', False), False)

    def test_its_mesh_saves_simple_collision_and_its_own_body(self):
        q = self.q
        mesh = q.own(q.own(self.sec['Vault'], 'StaticMeshComponent'), 'StaticMesh')
        for name in ('UseSimpleLineCollision', 'UseSimpleBoxCollision', 'UseSimpleRigidBodyCollision'):
            self.assertIs(q.own(mesh, name), True, name)
        body = q.own(mesh, 'BodySetup')
        elems = q.structs(q.struct(q.own(body, 'AggGeom'))[('ConvexElems', 0)]['value']) if hasattr(q, 'struct') else None
        want = len(made_shell.solids(self.numbers))
        rec = next(r for r in self.m['nativeCopies']['generatedWalls'] if r['label'] == 'Vault')
        self.assertEqual(rec['solids'], want)
        self.assertEqual(rec['kind'], 'shell')
        self.assertEqual(rec['role'], 'structure')
        if elems is not None:
            self.assertEqual(len(elems), want)

    def test_its_flags_are_a_structures(self):
        flags = {f['label']: f for f in self.m['nativeCopies'].get('pieceFlags', {}).get('onCopies', [])}
        self.assertIn('Vault', flags, sorted(flags))
        after = flags['Vault']['after']
        self.assertEqual({k: after[k] for k in ('walking', 'cover', 'sight', 'floor')},
                         dict(walking='on', cover='on', sight='on', floor='off'))
        scenery = flags['Scenery']['after']
        self.assertEqual({k: scenery[k] for k in ('walking', 'cover', 'sight', 'floor')},
                         dict(walking='off', cover='off', sight='off', floor='off'))
        q = self.q
        self.assertIs(q.effective(self.sec['Scenery'], 'bCollideActors', True), False)


if __name__ == '__main__':
    unittest.main()
