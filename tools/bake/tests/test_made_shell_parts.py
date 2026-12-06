"""Made shapes, the rest of the parts (the made shells plan, stage S5): a profile's thickness and its lining
(made_shell_profile.lined), openings in a sweep, a turn and a loft with their reveals and their holes in the
collision (made_shell_opening.py), the loft (made_shell_loft.py): through its sections, smooth along and across,
facing, texture, charts, cuts at its rows seamless, collision; and a shape of them built into URB_Bar by the copy tool
and read back."""
import math
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fixtures  # noqa: E402,F401
import made_mesh  # noqa: E402
import made_shell  # noqa: E402
import made_shell_loft  # noqa: E402
import made_shell_profile as prof  # noqa: E402
import made_shell_sweep  # noqa: E402
import outline  # noqa: E402

SKIN = dict(look=dict(mesh='Pkg.Meshes.Donor', material='Pkg.Materials.Hull'), map=dict(mode='run', repeat=[256, 128]))
LINE = dict(look=dict(mesh='Pkg.Meshes.Donor', material='Pkg.Materials.Lining'), map=dict(mode='run', repeat=128))
B45 = math.tan(math.radians(22.5))          # a quarter circle's bulge


def arch(legs, radius=104.0):
    """A vault's profile from its right foot over to its left (faces up and out)."""
    return [[radius, 0], [radius, legs, dict(arc=1.0)], [-radius, legs], [-radius, 0]]


def circle(r):
    return [[r, 0, dict(arc=B45)], [0, r, dict(arc=B45)], [-r, 0, dict(arc=B45)], [0, -r, dict(arc=B45)]]


# a wall 480 long and 200 high, its face on y = 0 facing +y, 16 thick behind it, a door from the floor and a window
WALL = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [480, 0, 0]]),
            profile=dict(closed=False, points=[[0, 0], [0, 200]], thickness=16, liningSkin=1),
            ends=['flat', 'flat'], openings=[dict(s0=48, s1=144, t0=0, t1=160), dict(s0=240, s1=384, t0=80, t1=150)])
FAIRING = dict(kind='loft', sections=[dict(at=[0, 0, 0], points=arch(120)), dict(at=[200, 0, 0], points=arch(80)),
                                      dict(at=[400, 0, 0], points=[[150, 0], [150, 20, dict(arc=0.6)], [-150, 20],
                                                                   [-150, 0]])], ends=['flat', 'flat'])
NOSE = dict(kind='loft', closed=True, sections=[dict(at=[0, 0, 200], points=circle(100)),
                                                dict(at=[150, 0, 200], points=circle(80)),
                                                dict(at=[250, 0, 200], points=circle(40)),
                                                dict(at=[290, 0, 200], points=circle(40), scale=0)],
            ends=['flat', 'open'])


def shape(*parts, **kw):
    return dict(dict(skins=[SKIN, LINE], parts=list(parts)), **kw)


def edge_counts(faces):
    """Each polygon edge (rounded corners) and how many faces hold it."""
    count = {}
    for poly in faces.polys:
        pts = [tuple(round(v, 3) for v in p) for p in poly['points']]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            key = tuple(sorted((a, b)))
            count[key] = count.get(key, 0) + 1
    return count


def open_edges(faces):
    return [k for k, n in edge_counts(faces).items() if n != 2]


def signs(faces):
    """{chart kind: the tangent frames' signs}: 1 alone where no texture is mirrored."""
    out = {}
    for poly in faces.polys:
        out.setdefault(poly['chart'][0], set()).add(made_mesh.tangent_frame(poly['points'], poly['uv0'], poly['normal'])[1])
    return out


def middle(poly):
    return [sum(p[k] for p in poly['points']) / len(poly['points']) for k in range(3)]


def inside(solid, p, slack=1e-3):
    return all(a * p[0] + b * p[1] + c * p[2] - w <= slack for w, a, b, c in solid['FacePlaneData'])


class Linings(unittest.TestCase):
    """A profile's thickness: its lining behind it facing away, an open line's ends across the thickness."""

    def test_the_lining_lies_behind_facing_away_and_closes_the_ring(self):
        edges, runs = prof.expand(arch(120), False, 1.5, {0: 128.0, 1: 128.0})
        lined, runs2, twins, rings = prof.lined(edges, runs, False, 12, 1, None, {0: 128.0, 1: 128.0})
        outer = [e for e in lined if e['role'] == 'outer']
        lining = [e for e in lined if e['role'] == 'lining']
        ends = [e for e in lined if e['role'] == 'edge']
        self.assertEqual((len(outer), len(lining), len(ends)), (len(edges), len(edges), 2))
        # each outer point's twin is 12 behind it (to its left), its normals the outer's turned round
        for e in outer:
            q = twins[e['a']]
            self.assertAlmostEqual(math.dist(e['a'], q), 12.0, delta=0.6)
            self.assertLess((q[0] - e['a'][0]) * e['na'][0] + (q[1] - e['a'][1]) * e['na'][1], 0)
        for e in lining:
            o = outer[e['of']]
            self.assertEqual(e['na'], (-o['nb'][0], -o['nb'][1]))
            self.assertEqual(e['skin'], 1)
        # one closed ring, wound counter-clockwise (so it faces out as a closed profile does), the ends facing down
        self.assertEqual(len(rings), 1)
        self.assertGreater(outline.area(rings[0]), 0)
        self.assertTrue(all(abs(e['na'][1] + 1) < 1e-9 for e in ends))
        for a, b in zip(lined, lined[1:] + lined[:1]):
            self.assertEqual(a['b'], b['a'])

    def test_a_closed_line_has_its_lining_as_a_hole(self):
        edges, runs = prof.expand(circle(50), True, 1.5)
        lined, _, twins, rings = prof.lined(edges, runs, True, 6)
        self.assertEqual(len(rings), 2)
        self.assertGreater(abs(outline.area(rings[0])), abs(outline.area(rings[1])))
        self.assertFalse([e for e in lined if e['role'] == 'edge'])

    def test_a_thick_wall_is_closed_faces_out_and_its_texture_is_not_mirrored(self):
        wall = dict(WALL, openings=[])
        faces = made_shell.faces_of(shape(wall))
        self.assertEqual(open_edges(faces), [])
        for poly in faces.polys:
            c, n = middle(poly), poly['normal']
            if poly['chart'][0] == 'sweep' and abs(n[1]) > 0.9:
                # its face (y = 0) faces +y, its lining (y = -16) faces -y, in its own skin
                self.assertEqual(n[1] > 0, c[1] > -8, (c, n))
                self.assertEqual(poly['slot'], 0 if c[1] > -8 else 1)
        top = [p for p in faces.polys if p['chart'][0] == 'sweep' and abs(middle(p)[2] - 200) < 1e-6]
        self.assertTrue(top and all(p['normal'][2] > 0.99 for p in top))
        self.assertEqual({k: v for k, v in signs(faces).items()}, {'sweep': {1}, 'end': {1}})

    def test_its_collision_is_the_band_of_its_thickness(self):
        solids = made_shell.solids(shape(dict(WALL, openings=[])))
        self.assertEqual(len(solids), 1)
        lo, hi = solids[0]['ElemBox'][0], solids[0]['ElemBox'][1]
        self.assertAlmostEqual(hi[1] - lo[1], 16.0, delta=0.01)
        self.assertAlmostEqual(lo[1], -16.0, delta=0.01)

    def test_a_lined_vault_with_turned_ends_and_a_lined_dome_are_closed(self):
        vault = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                     profile=dict(closed=False, points=arch(120), thickness=12), ends=[dict(turn=180), dict(turn=180)])
        faces = made_shell.faces_of(shape(vault))
        self.assertEqual(open_edges(faces), [])
        dome = dict(kind='turn', profile=dict(closed=False, points=[[300, 0, dict(arc=B45)], [0, 300]], thickness=12))
        faces = made_shell.faces_of(shape(dome))
        self.assertEqual(open_edges(faces), [])
        # its lining meets the axis where the dome does, inside it
        lining = [p for p in faces.polys if p['slot'] == 0 and all(math.dist(q, (0, 0, 0)) < 295 for q in p['points'])]
        self.assertTrue(lining)
        self.assertTrue(all(sum(n * c for n, c in zip(p['normal'], middle(p))) < 0 for p in lining))

    def test_too_thick_for_its_bends_and_thickness_with_two_sides_are_refused(self):
        tight = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [100, 0, 0]]),
                     profile=dict(closed=False, points=[[30, 0], [30, 10, dict(arc=1.0)], [-30, 10], [-30, 0]],
                                  thickness=40))
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.faces_of(shape(tight))
        self.assertEqual(cm.exception.code, 'thickness')
        for bad in (dict(WALL['profile'], sides=2), dict(closed=False, points=[[0, 0], [0, 9]], liningSkin=1),
                    dict(WALL['profile'], liningSkin=5), dict(WALL['profile'], thickness=0)):
            with self.assertRaises(made_shell.ShellError, msg=bad):
                made_shell.check(shape(dict(WALL, profile=bad, openings=[])))

    def test_two_sided_backs_and_flat_ends_are_not_mirrored(self):
        vault = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                     profile=dict(closed=False, points=arch(120), sides=2), ends=[dict(turn=180), 'open'])
        box = dict(kind='sweep', path=dict(closed=False, points=[[0, 600, 0], [300, 600, 0]]),
                   profile=dict(closed=True, points=[[-50, 0], [50, 0], [50, 100], [-50, 100]]), ends=['flat', 'flat'])
        half = dict(kind='turn', profile=dict(closed=True, points=[[0, 0], [100, 0], [100, 80], [0, 80]], sides=1),
                    to=180, ends=['flat', 'flat'], at=[0, -600, 0])
        dome = dict(kind='turn', profile=dict(closed=False, points=[[300, 0, dict(arc=B45)], [0, 300]], sides=2),
                    at=[900, 0, 0])
        found = signs(made_shell.faces_of(shape(vault, box, half, dome)))
        self.assertEqual(set().union(*found.values()), {1}, found)
        self.assertIn('sweep-back', found)
        self.assertIn('turn-back', found)

    def test_a_back_is_its_front_turned_round_about_its_first_corner(self):
        # (so it is split into the front's own triangles: a ray meets the two as one face drawn on both sides)
        vault = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                     profile=dict(closed=False, points=arch(120), sides=2), ends=['open', 'open'])
        polys = made_shell.faces_of(shape(vault)).polys
        fronts = {frozenset(p['points']): p['points'] for p in polys if p['chart'][0] == 'sweep'}
        backs = [p['points'] for p in polys if p['chart'][0] == 'sweep-back']
        self.assertTrue(backs)
        for back in backs:
            front = fronts[frozenset(back)]
            self.assertEqual(back, prof.back_order(front))


class UprightPaths(unittest.TestCase):
    def test_a_run_straight_up_after_a_level_one_keeps_its_profile(self):
        # (it kept the level run's up, which lies along it: no frame at all; now its across goes on from the level run)
        pipe = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [200, 0, 0], [200, 0, 300]]),
                    profile=dict(closed=True, points=[[-8, -12], [8, -12], [8, 12], [-8, 12]]), ends=['flat', 'flat'])
        path = made_shell_sweep.Path(pipe['path'])
        for r in path.runs:
            self.assertAlmostEqual(sum(v * v for v in r['up']), 1.0)
            self.assertAlmostEqual(sum(a * b for a, b in zip(r['up'], r['t'])), 0.0)
        self.assertEqual(path.runs[0]['across'], path.runs[1]['across'])
        faces = made_shell.faces_of(shape(pipe))
        self.assertEqual(open_edges(faces), [])
        # every face is 8 or 12 off the path's middle line, facing away from it
        for poly in faces.polys:
            c, n = middle(poly), poly['normal']
            if poly['chart'][0] == 'end':
                continue
            # (the level run's faces lie before the mitre's plane, x + z = 200, the upright run's after it)
            mid = (min(max(c[0], 0), 200), 0.0, 0.0) if c[0] + c[2] < 200 else (200.0, 0.0, min(max(c[2], 0), 300))
            away = [a - b for a, b in zip(c, mid)]
            self.assertGreater(sum(a * b for a, b in zip(n, away)), 0, (c, n))


class Openings(unittest.TestCase):
    """Openings: their hole in the faces and the collision, their reveals, refused where they can't be."""

    @classmethod
    def setUpClass(cls):
        cls.faces = made_shell.faces_of(shape(WALL))
        cls.solids = made_shell.solids(shape(WALL))

    def test_the_wall_with_a_door_and_a_window_is_closed(self):
        self.assertEqual(open_edges(self.faces), [])
        self.assertEqual(set().union(*signs(self.faces).values()), {1})

    def test_no_face_covers_an_opening(self):
        for poly in self.faces.polys:
            if poly['chart'][0] != 'sweep' or abs(poly['normal'][1]) < 0.9:
                continue
            c = middle(poly)
            self.assertFalse(48 < c[0] < 144 and c[2] < 160, c)
            self.assertFalse(240 < c[0] < 384 and 80 < c[2] < 150, c)

    def test_its_reveals_face_into_each_opening_across_the_thickness(self):
        reveals = [p for p in self.faces.polys if p['chart'][0] == 'reveal']
        door = [p for p in reveals if p['chart'][2] == 0]
        window = [p for p in reveals if p['chart'][2] == 1]
        # the door: its two jambs and its head (no sill: it reaches the floor); the window: four sides
        self.assertEqual({p['chart'][3] for p in door}, {0, 1, 3})
        self.assertEqual({p['chart'][3] for p in window}, {0, 1, 2, 3})
        for poly in reveals:
            c, n = middle(poly), poly['normal']
            self.assertTrue(-16 - 1e-6 <= c[1] <= 1e-6)
            o = dict(zip(('s0', 's1', 't0', 't1'), (48, 144, 0, 160) if poly['chart'][2] == 0 else (240, 384, 80, 150)))
            hole = ((o['s0'] + o['s1']) / 2, -8.0, (o['t0'] + o['t1']) / 2)
            self.assertGreater(sum(a * (b - d) for a, b, d in zip(n, hole, c)), 0, (poly['chart'], c, n))
            self.assertEqual(poly['slot'], 1)       # (the edge skin: the lining's, left out)
        # the floor under the door has no face across the thickness
        self.assertFalse([p for p in self.faces.polys if p['chart'][0] == 'sweep' and middle(p)[2] < 1e-6
                          and 48 < middle(p)[0] < 144])

    def test_the_collision_leaves_the_openings(self):
        for p in ((96, -8, 80), (300, -8, 115)):
            self.assertFalse(any(inside(s, p) for s in self.solids), p)
        for p in ((20, -8, 80), (300, -8, 40), (300, -8, 180), (96, -8, 180)):
            self.assertTrue(any(inside(s, p) for s in self.solids), p)

    def test_a_one_sided_surface_has_the_hole_alone(self):
        thin = dict(WALL, profile=dict(closed=False, points=[[0, 0], [0, 200]]), ends=['open', 'open'])
        faces = made_shell.faces_of(shape(thin))
        self.assertFalse([p for p in faces.polys if p['chart'][0] == 'reveal'])
        self.assertFalse([p for p in faces.polys if 48 < middle(p)[0] < 144 and middle(p)[2] < 160])
        # its open edges: the wall's own outline and each opening's
        self.assertTrue(all(n == 1 for n in edge_counts(faces).values() if n != 2))

    def test_openings_in_a_turn_and_round_a_mitred_corner(self):
        dome = dict(kind='turn', profile=dict(closed=False, points=[[300, 0, dict(arc=B45)], [0, 300]], thickness=12),
                    openings=[dict(s0=100, s1=300, t0=10, t1=150)])
        faces = made_shell.faces_of(shape(dome))
        self.assertEqual(open_edges(faces), [])
        self.assertEqual(len({p['chart'][3] for p in faces.polys if p['chart'][0] == 'reveal'}), 4)
        corner = dict(WALL, path=dict(closed=False, points=[[0, 0, 0], [300, 0, 0], [300, 300, 0]]),
                      openings=[dict(s0=250, s1=360, t0=40, t1=150)])
        faces = made_shell.faces_of(shape(corner))
        self.assertEqual(open_edges(faces), [])
        self.assertEqual(set().union(*signs(faces).values()), {1})

    def test_a_turns_collision_hole_meets_its_drawn_jambs_at_any_tolerance(self):
        # (a barrel whose widest place is its arc's: how far round an opening's s lies is measured there as drawn)
        barrel = dict(kind='turn', profile=dict(closed=False, points=[[100, 0, dict(arc=0.3)], [100, 200]],
                                                thickness=8, liningSkin=1),
                      openings=[dict(s0=100, s1=180, t0=40, t1=140)])
        for tolerance in (1.5, 6.0, 12.0):
            sh = shape(barrel, tolerance=tolerance)
            jambs = {}
            for poly in made_shell.faces_of(sh).polys:
                if poly['chart'][0] == 'reveal' and poly['chart'][3] in (0, 1):
                    jambs.setdefault(poly['chart'][3], []).append(poly)
            solids = made_shell.solids(sh)
            for side, into in ((0, 1.0), (1, -1.0)):
                c = middle(jambs[side][len(jambs[side]) // 2])
                a, r = math.atan2(c[1], c[0]), math.hypot(c[0], c[1])
                for d, held in ((0.05 * into, False), (-0.05 * into, True)):
                    p = (r * math.cos(a + d / r), r * math.sin(a + d / r), c[2])
                    self.assertEqual(any(inside(s, p) for s in solids), held, (tolerance, side, d))

    def test_an_opening_beside_a_turned_end_meets_it_without_a_t_junction(self):
        vault = dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [384, 0, 0]]),
                     profile=dict(closed=False, points=arch(120), thickness=12), ends=[dict(turn=180), 'flat'],
                     openings=[dict(s0=100, s1=250, t0=0, t1=100)])
        self.assertEqual(open_edges(made_shell.faces_of(shape(vault))), [])

    def test_an_opening_ending_where_a_closed_path_closes_has_its_reveals(self):
        # (a lined square loop 96 a side: the distances along it hold its closing station, 384, which is its first
        # point again; the reveals at an opening ending there read that point, not one past the path's last)
        loop = dict(kind='sweep', path=dict(closed=True, points=[[0, 0, 0], [96, 0, 0], [96, 96, 0], [0, 96, 0]]),
                    profile=dict(closed=False, points=[[0, 0], [0, 100]], thickness=8, liningSkin=1))
        for s0, s1 in ((360, 380), (360, 384)):
            faces = made_shell.faces_of(shape(dict(loop, openings=[dict(s0=s0, s1=s1, t0=20, t1=60)])))
            self.assertEqual(open_edges(faces), [], (s0, s1))
            jambs = [p for p in faces.polys if p['chart'][0] == 'reveal' and p['chart'][3] == 1]
            # the far jamb stands across the last run (going -y along x = 0) 4 short of its end, or at its end, the
            # loop's first point, on that corner's mitre (x = y)
            self.assertTrue(jambs)
            for q in (q for p in jambs for q in p['points']):
                self.assertAlmostEqual(q[1], 4.0 if s1 == 380 else q[0], places=6, msg=(s1, q))

    def test_openings_that_cant_be_are_refused(self):
        for openings in ([dict(s0=0, s1=100, t0=0, t1=50)],                          # (reaches a flat end)
                         [dict(s0=100, s1=600, t0=0, t1=50)],                        # (past the path's end)
                         [dict(s0=100, s1=200, t0=0, t1=250)],                       # (past the profile's end)
                         [dict(s0=100, s1=200, t0=0, t1=50), dict(s0=150, s1=220, t0=40, t1=90)],   # (overlapping)
                         [dict(s0=100, s1=99, t0=0, t1=50)], [dict(s0=1, s1=2, t0=3)]):
            with self.assertRaises(made_shell.ShellError, msg=openings) as cm:
                made_shell.faces_of(shape(dict(WALL, openings=openings)))
            self.assertEqual(cm.exception.code, 'opening', openings)
        # an open end may be reached
        made_shell.faces_of(shape(dict(WALL, ends=['open', 'flat'], openings=[dict(s0=0, s1=100, t0=0, t1=50)])))


class Lofts(unittest.TestCase):
    """The loft: through its sections, smooth, facing, textured, charted, cut and collided as its notes say."""

    def test_it_passes_through_its_sections_and_is_straight_between_two(self):
        lf = made_shell_loft.Loft(FAIRING, [SKIN], 1.5)
        at_sections = [r for r in lf.rows if r['f'] == 0.0] + [lf.rows[-1]]
        self.assertEqual(len(at_sections), 3)
        for row, x in zip(at_sections, (0, 200, 400)):
            self.assertTrue(all(abs(p[0] - x) < 1e-9 for p in row['pts']))
        # rows between: more where the curve bends; two sections alone give a straight run of one row
        self.assertGreater(len(lf.rows), 3)
        two = dict(FAIRING, sections=FAIRING['sections'][:2])
        lf2 = made_shell_loft.Loft(two, [SKIN], 1.5)
        self.assertEqual(len(lf2.rows), 2)

    def test_it_faces_out_whichever_way_its_sections_follow_and_is_not_mirrored(self):
        for part in (FAIRING, dict(FAIRING, sections=list(reversed(FAIRING['sections'])))):
            faces = made_shell.faces_of(shape(part))
            for poly in faces.polys:
                if poly['chart'][0] != 'loft':
                    continue
                c, n = middle(poly), poly['normal']
                # away from the vault's middle line (y = 0, up from its foot)
                self.assertGreater(n[1] * c[1] + n[2] * max(c[2] - 40.0, 0.0) + (abs(n[1]) < 0.2) * n[2], 0, (c, n))
                self.assertGreater(sum(a * b for a, b in zip(n, [sum(v[k] for v in poly['normals']) for k in range(3)])), 0)
            self.assertEqual(set().union(*signs(faces).values()), {1})
            # its only open edges are its feet on the ground
            self.assertTrue(all(abs(a[2]) < 1e-6 and abs(b[2]) < 1e-6 for a, b in open_edges(faces)))

    def test_smooth_through_a_section_and_creased_at_a_creased_one(self):
        def section_normals(part):
            faces = made_shell.faces_of(shape(part))
            seen = {}
            for poly in faces.polys:
                if poly['chart'][0] != 'loft':
                    continue
                for p, n in zip(poly['points'], poly['normals']):
                    if abs(p[0] - 200) < 1e-6 and p[2] > 130:        # (the crown at the middle section)
                        seen.setdefault(tuple(round(v, 4) for v in p), set()).add(tuple(round(v, 5) for v in n))
            return seen
        smooth = section_normals(FAIRING)
        self.assertTrue(smooth and all(len(v) == 1 for v in smooth.values()), smooth)
        creased = dict(FAIRING, sections=[FAIRING['sections'][0], dict(FAIRING['sections'][1], crease=True),
                                          FAIRING['sections'][2]])
        self.assertTrue(any(len(v) == 2 for v in section_normals(creased).values()))

    def test_its_texture_runs_along_it_and_across_by_its_repeat(self):
        faces = made_shell.faces_of(shape(dict(FAIRING, ends=['open', 'open'])))
        lf = made_shell_loft.Loft(FAIRING, [SKIN], 1.5)
        us = sorted({round(uv[0] * 256.0, 4) for p in faces.polys for uv in p['uv0']})
        self.assertAlmostEqual(max(us) - min(us), lf.s[-1], places=3)
        self.assertGreater(lf.s[-1], 400.0)

    def test_a_nose_closes_at_its_tip_and_a_tube_at_its_flat_end(self):
        faces = made_shell.faces_of(shape(NOSE))
        self.assertEqual(open_edges(faces), [])
        tips = [p for p in faces.polys if any(abs(q[0] - 290) < 1e-6 for q in p['points'])]
        self.assertTrue(tips and all(len(p['points']) == 3 for p in tips))

    def test_with_a_thickness_and_an_opening_it_is_closed(self):
        thick = dict(FAIRING, thickness=12, liningSkin=1, openings=[dict(s0=120, s1=260, t0=0, t1=60)])
        faces = made_shell.faces_of(shape(thick))
        self.assertEqual(open_edges(faces), [])
        self.assertEqual(set().union(*signs(faces).values()), {1})
        self.assertEqual({p['chart'][3] for p in faces.polys if p['chart'][0] == 'reveal'}, {0, 1, 3})
        # its collision leaves the opening: a point in the right leg's opening is in no piece, one beside it is
        solids = made_shell.solids(shape(thick))
        lf = made_shell_loft.Loft(thick, [SKIN, LINE], 1.5)
        j = min(range(len(lf.s)), key=lambda j: abs(lf.s[j] - 190))
        foot = lf.P[j][0]
        self.assertFalse(any(inside(s, (foot[0], foot[1] - 6, 30)) for s in solids))
        j = min(range(len(lf.s)), key=lambda j: abs(lf.s[j] - 60))
        self.assertTrue(any(inside(s, (lf.P[j][0][0], lf.P[j][0][1] - 6, 30)) for s in solids))

    def test_its_collisions_hole_meets_the_drawn_jambs_at_any_tolerance(self):
        thick = dict(FAIRING, thickness=12, liningSkin=1, openings=[dict(s0=120, s1=260, t0=0, t1=60)])
        for tolerance in (1.5, 12.0):
            sh = shape(thick, tolerance=tolerance)
            jambs = {}
            for poly in made_shell.faces_of(sh).polys:
                if poly['chart'][0] == 'reveal' and poly['chart'][3] in (0, 1):
                    jambs.setdefault(poly['chart'][3], []).extend(p for p in poly['points'] if abs(p[2]) < 1e-6)
            solids = made_shell.solids(sh)
            for side, into in ((0, 1.0), (1, -1.0)):
                pts = jambs[side]
                x = pts[0][0]
                self.assertTrue(all(abs(p[0] - x) < 1e-6 for p in pts))
                y = sum(p[1] for p in pts) / len(pts)
                # a hair into the opening holds no piece, a hair out of it does
                self.assertFalse(any(inside(s, (x + 0.05 * into, y, 5.0)) for s in solids), (tolerance, side))
                self.assertTrue(any(inside(s, (x - 0.05 * into, y, 5.0)) for s in solids), (tolerance, side))

    def test_charts_follow_it_and_a_long_one_is_shared_between_charts(self):
        faces = made_shell.faces_of(shape(FAIRING))
        loft = {k for k in faces.charts if k[0] == 'loft'}
        self.assertEqual(len(loft), 3)          # (its three runs across: two legs and the crown, one stretch along)
        long = dict(kind='loft', sections=[dict(at=[0, 0, 0], points=[[-20, 0], [20, 0]]),
                                           dict(at=[30000, 0, 0], points=[[-20, 0], [20, 0]])])
        out = made_shell.build(shape(long))
        self.assertLessEqual(max(out['lightmapRect']), made_shell.MAX_TEXELS)
        self.assertGreater(len({k[2] for k in made_shell.faces_of(shape(long)).charts if k[0] == 'loft'}), 1)

    def test_under_its_shell_collision_a_unit_walks_and_its_solid_is_filled(self):
        solids = made_shell.solids(shape(FAIRING))
        self.assertTrue(solids)
        self.assertFalse(any(inside(s, (100, 0, 60)) for s in solids))
        self.assertTrue(any(inside(s, (100, 100, 60)) for s in solids))
        filled = made_shell.solids(shape(FAIRING, collision=dict(mode='solid')))
        self.assertTrue(any(inside(s, (100, 0, 60)) for s in filled))

    def test_sections_that_cant_be_lofted_are_refused(self):
        s0, s1 = FAIRING['sections'][:2]
        for bad, code in (([s0], 'sections'), ([s0, dict(s1, points=s1['points'][:3])], 'sections'),
                          ([s0, dict(s1, points=[[104, 0, dict(skin=1)]] + s1['points'][1:])], 'option'),
                          ([s0, dict(s1, scale=0), dict(s1, at=[300, 0, 0])], 'scale'),
                          ([s0, dict(s0)], 'sections')):
            with self.assertRaises(made_shell.ShellError, msg=bad) as cm:
                made_shell.faces_of(shape(dict(FAIRING, sections=bad)))
            self.assertEqual(cm.exception.code, code, bad)
        # a later section may give its own arcs, straight in one and round in the next
        made_shell.faces_of(shape(dict(FAIRING, sections=[s0, dict(s1, points=[[104, 0], [104, 80], [-104, 80], [-104, 0]])])))


def bent(y, lift):
    """A free section: an open line across x from -150 to 150 at about y (from its right foot to its left, seen
    looking back along a loft that runs along +y), bowed toward -y in its middle and lifted at its ends, so no plane
    holds it."""
    return [[x, y - 40 * math.cos(math.pi * x / 300), 60 + lift * (x / 150.0) ** 2] for x in (-150, -90, -30, 30, 90, 150)]


# (each stretch on the band from 0.3 to 0.2 going up the line: v falling as a profile's repeat lays it, so not mirrored)
FREE = dict(kind='loft', sections=[dict(free=True, points=[p + ([dict(skin=0, band=[0.3, 0.2])] if k < 5 else [])
                                                           for k, p in enumerate(bent(0, 30))]),
                                   dict(free=True, points=bent(150, 60)), dict(free=True, points=bent(300, 10))])
# a span from one hull to another: free sections at both ends, a planar one between (turned to face +y, its u along
# -x, so its points from u 150 to -150 run -x to +x as the free ones do), lined 12 thick, its ends filled
SPAN = dict(kind='loft', thickness=12, liningSkin=1, ends=['flat', 'flat'],
            sections=[FREE['sections'][0],
                      dict(at=[0, 130, 60], turn=[0, 90, 0], points=[[u, 60 * (u / 150.0) ** 2]
                                                                     for u in (150, 90, 30, -30, -90, -150)]),
                      FREE['sections'][2]])


def _crosses(p0, p1, tri):
    """Whether the segment p0 -> p1 crosses the triangle inside both (Moller-Trumbore, ends and edges excluded)."""
    d = [b - a for a, b in zip(p0, p1)]
    e1 = [b - a for a, b in zip(tri[0], tri[1])]
    e2 = [b - a for a, b in zip(tri[0], tri[2])]
    h = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]]
    a = sum(x * y for x, y in zip(e1, h))
    if abs(a) < 1e-9:
        return False
    s = [b - c for b, c in zip(p0, tri[0])]
    u = sum(x * y for x, y in zip(s, h)) / a
    q = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]]
    v = sum(x * y for x, y in zip(d, q)) / a
    t = sum(x * y for x, y in zip(e2, q)) / a
    return u > 1e-6 and v > 1e-6 and u + v < 1 - 1e-6 and 1e-6 < t < 1 - 1e-6


def folds(faces):
    """Pairs of a shape's triangles (its faces fanned) that share no corner and cross each other: a surface folded
    through itself (the shape checks' G8)."""
    tris = []
    for poly in faces.polys:
        pts = [tuple(round(v, 4) for v in p) for p in poly['points']]
        tris += [(pts[0], pts[k], pts[k + 1]) for k in range(1, len(pts) - 1)]
    boxes = [([min(p[c] for p in t) for c in range(3)], [max(p[c] for p in t) for c in range(3)]) for t in tris]
    out = []
    for i, ti in enumerate(tris):
        for j in range(i + 1, len(tris)):
            tj = tris[j]
            if set(ti) & set(tj) or any(boxes[i][1][c] < boxes[j][0][c] or boxes[j][1][c] < boxes[i][0][c]
                                        for c in range(3)):
                continue
            if any(_crosses(a, b, other) for one, other in ((ti, tj), (tj, ti))
                   for a, b in zip(one, one[1:] + one[:1])):
                out.append((i, j))
    return out


class FreeSections(unittest.TestCase):
    """A loft's free sections: lines in the part's frame itself, in no plane (fit.bridge writes them)."""

    def test_it_passes_through_every_point_and_faces_its_right(self):
        faces = made_shell.faces_of(shape(FREE))
        corners = {tuple(round(v, 6) for v in p) for poly in faces.polys for p in poly['points']}
        for s in FREE['sections']:
            for p in s['points']:
                self.assertIn(tuple(round(float(v), 6) for v in p[:3]), corners, p)
        # drawn from its right foot to its left (as a planar section is), its right is up: every face looks up
        loft = [poly for poly in faces.polys if poly['chart'][0] == 'loft']
        self.assertTrue(loft)
        self.assertTrue(all(poly['normal'][2] > 0 for poly in loft))
        self.assertEqual(set().union(*signs(faces).values()), {1})
        # its texture: the first section's band across (drawn a little inset), the distance along by the repeat
        vs = {round(uv[1], 6) for poly in loft for uv in poly['uv0']}
        self.assertAlmostEqual(min(vs), 0.2, delta=0.005)
        self.assertAlmostEqual(max(vs), 0.3, delta=0.005)

    def test_its_collision_and_an_opening_follow_it(self):
        solids = made_shell.solids(shape(FREE))
        self.assertTrue(solids)
        # a hair under its surface at a section's middle point lies in a piece; a tile over it lies in none
        mid = FREE['sections'][1]['points'][2]
        self.assertTrue(any(inside(s, (mid[0], mid[1], mid[2] - 2)) for s in solids))
        self.assertFalse(any(inside(s, (mid[0], mid[1], mid[2] + 50)) for s in solids))
        holed = dict(FREE, openings=[dict(s0=100, s1=200, t0=100, t1=200)])
        faces = made_shell.faces_of(shape(holed))
        self.assertTrue(any(poly['chart'][0] == 'loft' for poly in faces.polys))
        made_shell.solids(shape(holed))

    def test_lined_with_free_ends_it_keeps_its_thickness_and_does_not_fold(self):
        # (the lining was laid back on the surface at a free section, so it ran out from the planar one's 12 behind
        # to the surface at each end and folded through it)
        faces = made_shell.faces_of(shape(SPAN))
        self.assertEqual(folds(faces), [])
        self.assertEqual(open_edges(faces), [])
        lf = made_shell_loft.Loft(SPAN, [SKIN, LINE], 1.5)
        at_sections = [j for j, r in enumerate(lf.rows) if r['f'] == 0.0] + [len(lf.rows) - 1]
        self.assertEqual(len(at_sections), 3)
        for row in at_sections:
            P = lf.P[row]
            for e, (a, b) in zip(lf.edges, lf.index):
                if e['role'] != 'lining':
                    continue
                oa, ob = lf.index[e['of']]
                for lining, outer in ((a, ob), (b, oa)):
                    # its thickness behind (its mitres a little more), under the surface, which faces up
                    self.assertTrue(11.9 < math.dist(P[lining], P[outer]) < 12.6, (row, P[lining], P[outer]))
                    self.assertLess(P[lining][2], P[outer][2])
        # its collision, the band of its thickness, keeps it at the free ends too: a piece's corner behind a free
        # section's own point stands 12 from it
        own = {tuple(round(float(v), 6) for v in p[:3]) for k in (0, 2) for p in SPAN['sections'][k]['points']}
        seen = 0
        for corners in made_shell_loft.collision(SPAN, 4.0, 4.0, 'shell', 0, skins=[SKIN, LINE]):
            for front, back in ((0, 3), (1, 2), (4, 7), (5, 6)):
                if tuple(round(v, 6) for v in corners[front]) in own:
                    seen += 1
                    self.assertTrue(11.9 < math.dist(corners[front], corners[back]) < 12.6, corners)
        self.assertGreaterEqual(seen, 4)

    def test_a_planar_section_and_free_ones_together(self):
        mixed = dict(FREE, sections=[dict(at=[0, -150, 60], turn=[0, 90, 0], points=[[150, 0, dict(skin=0)], [90, 0],
                                                                                      [30, 0], [-30, 0], [-90, 0],
                                                                                      [-150, 0]])] + FREE['sections'][1:])
        # (a section turned 90 about z faces +y: its u along -x, so its points from u 150 to -150 run -x to +x)
        faces = made_shell.faces_of(shape(mixed))
        self.assertTrue(faces.polys)

    def test_free_sections_it_cant_take_are_refused(self):
        s0, s1, s2 = FREE['sections']
        dup = [list(p) for p in s1['points']]
        dup[1] = list(dup[0])
        for bad, code in (([s0, dict(s1, at=[0, 0, 0]), s2], 'sections'),
                          ([s0, dict(s1, points=[p[:3] + [dict(arc=0.3)] for p in s1['points']]), s2], 'option'),
                          ([s0, dict(s1, points=dup), s2], 'point'),
                          ([s0, dict(s1, points=s1['points'][:4]), s2], 'sections'),
                          ([s0, dict(s1, points=[[1, 2] for _ in s1['points']]), s2], 'point')):
            with self.assertRaises(made_shell.ShellError, msg=bad) as cm:
                made_shell.faces_of(shape(dict(FREE, sections=bad)))
            self.assertEqual(cm.exception.code, code, bad)


# a section as a game piece's is (the abductor's roof edge's): two runs a hair off straight, one bending 0.2
# degrees, one 0.8
NEAR = [[120, 0], [100, 20], [60, 44], [44.1, 55.1], [32, 63.6], [0, 75], [-34.3, 80.3], [-85.3, 88.9], [-120, 0]]


def least_angles(m, keep=lambda tri: True):
    """(the least corner, in degrees, the least area) of a built mesh's triangles that `keep` takes."""
    lod = m['mesh']['lods'][0]
    pos, idx = lod['positions'], lod['indices'][1]
    angle, size = 180.0, math.inf
    for k in range(0, len(idx), 3):
        tri = [pos[i] for i in idx[k:k + 3]]
        if not keep(tri):
            continue
        e = [[tri[(j + 1) % 3][c] - tri[j][c] for c in range(3)] for j in range(3)]
        lens = [math.sqrt(sum(v * v for v in x)) for x in e]
        cr = [e[0][1] * e[2][2] - e[0][2] * e[2][1], e[0][2] * e[2][0] - e[0][0] * e[2][2],
              e[0][0] * e[2][1] - e[0][1] * e[2][0]]
        size = min(size, math.sqrt(sum(v * v for v in cr)) / 2)
        for j in range(3):
            a, b = e[j - 1], e[j]
            c = -sum(p * q for p, q in zip(a, b)) / max(lens[j - 1] * lens[j], 1e-12)
            angle = min(angle, math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    return angle, size


class FlatEnds(unittest.TestCase):
    """An end filled across a section whose runs are a hair off straight (a game piece's section, carried on) has no
    sliver: the convex pieces merge across such a corner, and a flat face whose fan from its first corner has a
    sliver is fanned from its best corner or its centre."""

    def test_no_sliver_where_the_section_runs_nearly_straight(self):
        for part in (dict(kind='sweep', path=dict(closed=False, points=[[0, 0, 0], [400, 0, 0]]),
                          profile=dict(closed=False, points=NEAR), ends=['flat', 'flat']),
                     dict(kind='loft', sections=[dict(at=[0, 0, 0], points=NEAR), dict(at=[400, 0, 0], points=NEAR)],
                          ends=['flat', 'flat'])):
            m = made_shell.build(dict(skins=[SKIN], parts=[part]))
            angle, size = least_angles(m, lambda tri: all(abs(p[0]) < 1e-3 for p in tri))
            self.assertGreater(angle, 0.5, part['kind'])
            self.assertGreater(size, 0.01, part['kind'])
            # the end is still whole: its triangles' areas add up to the section's
            lod = m['mesh']['lods'][0]
            pos, idx = lod['positions'], lod['indices'][1]
            total = 0.0
            for k in range(0, len(idx), 3):
                tri = [pos[i] for i in idx[k:k + 3]]
                if all(abs(p[0]) < 1e-3 for p in tri):
                    total += abs((tri[1][1] - tri[0][1]) * (tri[2][2] - tri[0][2])
                                 - (tri[2][1] - tri[0][1]) * (tri[1][2] - tri[0][2])) / 2
            self.assertAlmostEqual(total, abs(outline.area([tuple(p) for p in NEAR])), delta=0.5, msg=part['kind'])

    def test_convex_pieces_merge_across_a_near_straight_corner_only_when_asked(self):
        ring = outline.counter_clockwise([tuple(p) for p in NEAR])
        strict = outline.convex_pieces(ring)
        loose = outline.convex_pieces(ring, straight=outline.NEAR_STRAIGHT)
        self.assertLess(len(loose), len(strict))


DENSE = [[50 * math.cos(math.pi * k / 250), 50 * math.sin(math.pi * k / 250)] for k in range(251)]


class LoftCuts(unittest.TestCase):
    """A loft too large for one mesh made as several, cut at its rows, meeting without a seam (made shells plan, 6.6)."""

    TUBE = dict(skins=[SKIN], parts=[dict(kind='loft', sections=[
        dict(at=[300 * k, 0, 0], scale=1.0 + 0.2 * math.sin(k / 3.0), points=DENSE) for k in range(60)])])

    @classmethod
    def setUpClass(cls):
        cls.n = made_shell.cut_count(cls.TUBE)
        cls.meshes = made_shell.build_all(cls.TUBE)

    def test_it_is_made_as_meshes_under_the_limits(self):
        self.assertGreaterEqual(self.n, 2)
        self.assertEqual(len(self.meshes), self.n)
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
            self.assertGreater(len(seam), 240)          # (the profile's 251 points, at the row they share)
            self.assertTrue(all(ca[p] & cb[p] for p in seam))

    def test_its_collision_is_shared_out_whole(self):
        self.assertEqual(sum(len(m['solids']) for m in self.meshes), len(made_shell.solids(self.TUBE)))


class Records(unittest.TestCase):
    def test_a_skin_is_see_through_as_glass_or_a_field(self):
        made_shell.check(dict(skins=[dict(SKIN, seeThrough='glass'), dict(LINE, seeThrough='field')], parts=[NOSE]))
        self.assertEqual(made_shell.see_through(dict(skins=[SKIN, dict(LINE, seeThrough='field')])), ['field'])
        with self.assertRaises(made_shell.ShellError) as cm:
            made_shell.check(dict(skins=[dict(SKIN, seeThrough='smoke')], parts=[NOSE]))
        self.assertEqual(cm.exception.code, 'skin')

    def test_a_lofts_and_an_openings_size_is_no_less_than_what_they_make(self):
        # (made_shell.size: a loft's rows worked out on its sections as placed, not each pair's most)
        lined = dict(FAIRING, thickness=8, openings=[dict(s0=100, s1=200, t0=20, t1=60)])
        for numbers in (shape(FAIRING), shape(NOSE), shape(WALL), shape(FREE), shape(SPAN), shape(FAIRING, tolerance=0.2),
                        LoftCuts.TUBE, shape(lined)):
            got = made_shell.size(numbers)
            made = sum(len(p['points']) - 2 for p in made_shell.faces_of(numbers).polys)
            self.assertGreaterEqual(got['triangles'], made)
            self.assertLess(got['triangles'], 3 * made + 200, numbers['parts'][0].get('sections', [None])[0])
            self.assertGreaterEqual(got['pieces'], len(made_shell.solids(numbers)))
        # a section left empty and another scaled far past its range (each refused by the loft's check): its lines as
        # drawn counted whole, never made (the empty one cut the count to nothing, and the sections were made with
        # 300,000 points each: 27 GB)
        secs = [dict(s) for s in FAIRING['sections']]
        secs[1], secs[2] = dict(secs[1], points=[]), dict(secs[2], scale=1e9)
        self.assertEqual(made_shell.limits_problem(shape(dict(FAIRING, sections=secs)))[0], 'chords')
        # a loft whose sections are far apart is cut into rows one chart holds, at most MAX_STEPS a pair: no more
        far = shape(dict(FAIRING, sections=[dict(s, at=[s['at'][0] * 1e5, 0, 0]) for s in FAIRING['sections']]))
        self.assertIsNone(made_shell.limits_problem(far))
        self.assertLessEqual(made_shell.size(far)['triangles'], made_shell.LIMITS['triangles'])

    def test_a_loft_counts_its_sections_points_toward_the_limits(self):
        long = [[k * 0.5, 0.0] for k in range(513)]
        bad = shape(dict(FAIRING, sections=[dict(at=[0, 0, 0], points=long), dict(at=[100, 0, 0], points=long)]))
        self.assertEqual(made_shell.limits_problem(bad)[0], 'points')
        # a loft's options nest 9 deep, at the limit
        self.assertIsNone(made_shell.limits_problem(shape(dict(FAIRING, sections=[
            dict(at=[0, 0, 0], points=[[0, 0, dict(band=[0.1, 0.2])], [0, 9]]), dict(at=[9, 0, 0], points=[[0, 0], [0, 9]])]))))


# ---------------------------------------------------------------------------------------------------- the Build
try:
    import labpaths  # noqa: E402
    BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
except Exception as error:      # pragma: no cover
    BAR, NO_BAR = None, str(error)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class PartsBuild(unittest.TestCase):
    """A lined loft with an opening and a lined wall with a door, built into URB_Bar and read back."""

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        p = Package(BAR)
        donor = p.by_name['TheWorld.PersistentLevel.XComLevelActor_131']
        cls.asphalt = p.name(p.refs(p.effective(p.own(donor, 'StaticMeshComponent'), 'Materials'))[0])
        wall = p.by_name['TheWorld.PersistentLevel.XComDecoFracLevelActor_17']
        cls.wall_material = p.name(p.refs(p.effective(p.own(wall, 'FracturedStaticMeshComponent'), 'Materials'))[0])
        skins = [dict(look=dict(mesh='x', material=cls.asphalt), map=dict(repeat=256)),
                 dict(look=dict(mesh='x', material=cls.wall_material), map=dict(repeat=128))]
        thick = dict(FAIRING, thickness=12, liningSkin=1, openings=[dict(s0=120, s1=260, t0=0, t1=60)])
        cls.numbers = dict(skins=skins, parts=[thick, dict(WALL, at=[0, 600, 0])])
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        # a field: a plate in a see-through skin (seen and walked through, as the game's energy fields)
        field = dict(skins=[dict(skins[1], seeThrough='field')],
                     parts=[dict(kind='plate', outline=[[0, -96], [8, -96], [8, 96], [0, 96]], z0=0, z1=192, turn=[0, 0, 0])])
        copies = [dict(actor='XComLevelActor_131', label='Fairing', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='shell', version=1, shell=cls.numbers)),
                  dict(actor='XComLevelActor_131', label='Field', location=[-1728.0, -2100.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='shell', version=1, shell=field))]
        cls.m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Parts', copies))
        cls.q = Package(out / 'Parts.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_it_is_a_plain_mesh_of_its_skins_read_back_as_made(self):
        import gen_mesh
        q = self.q
        comp = q.own(self.sec['Fairing'], 'StaticMeshComponent')
        mesh = q.own(comp, 'StaticMesh')
        lod = gen_mesh.read(q, mesh)['lods'][0]
        want = made_shell.build(self.numbers)
        self.assertEqual(len(lod['sections']), 2)
        self.assertEqual(sum(s['triangles'] for s in lod['sections']), want['counts']['triangles'])
        self.assertEqual(len(lod['positions']), want['counts']['vertices'])
        self.assertEqual([q.name(r) for r in q.refs(q.effective(comp, 'Materials'))], [self.asphalt, self.wall_material])

    def test_its_collision_and_flags_are_a_structures(self):
        rec = next(r for r in self.m['nativeCopies']['generatedWalls'] if r['label'] == 'Fairing')
        self.assertEqual(rec['solids'], len(made_shell.solids(self.numbers)))
        self.assertTrue(rec['simpleCollision'])
        flags = {f['label']: f for f in self.m['nativeCopies'].get('pieceFlags', {}).get('onCopies', [])}
        after = flags['Fairing']['after']
        self.assertEqual({k: after[k] for k in ('walking', 'cover', 'sight', 'floor')},
                         dict(walking='on', cover='on', sight='on', floor='off'))

    def test_a_field_skin_is_seen_and_walked_through(self):
        flags = {f['label']: f for f in self.m['nativeCopies'].get('pieceFlags', {}).get('onCopies', [])}
        after = flags['Field']['after']
        self.assertEqual({k: after[k] for k in ('walking', 'cover', 'sight', 'floor', 'mouse')},
                         dict(walking='off', cover='off', sight='off', floor='off', mouse='off'))
        # (its collision stays as its mode says: on)
        self.assertIs(self.q.effective(self.sec['Field'], 'bCollideActors', True), True)


if __name__ == '__main__':
    unittest.main()
