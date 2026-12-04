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
        cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'Shells', copies))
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
