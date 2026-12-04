"""fit.py on made-up pieces (kit_fixtures): a vault carried on past its end meets it exactly, its texture running on
and its faces looking out, the same whichever way the path is given; a sloped sheet carried along its own open edge
(a dome's rim standing in, as S0's made roof is) takes its section where the path passes and its slab builds; a
bridge's sections leave and reach the two edges; a plate and a cap fill a ring; a trim turned to face a wall; a sweep's
end met to a slanting wall lies on its plane; the turn of a frame given by its axes."""
import math
import unittest

import numpy as np

import kit_fixtures as fx
import fit  # noqa: E402  (kit_fixtures puts tools/shapes on the path)
import kit  # noqa: E402
import make  # noqa: E402
import made_shell  # noqa: E402


def mesh_of(result_or_parts, skins=None):
    if isinstance(result_or_parts, dict):
        numbers = make.shell(result_or_parts['skins'], [result_or_parts['part']])
    else:
        numbers = make.shell(skins, result_or_parts)
    return kit.piece_from_decoded(made_shell.build(numbers)['mesh'])


def end_run(piece, y=199.0):
    return next(r for L in kit.edges(piece) for r in L['runs'] if r['box'][0][1] > y)


def faces_out(P, outward, skip=None):
    """The share of the mesh's faces (UE3's front) looking the way outward(middle) does; `skip` (a direction):
    faces looking along it or against it are not counted (a flat end)."""
    pos, tris = P.positions, P.triangles
    n = np.cross(pos[tris[:, 2]] - pos[tris[:, 0]], pos[tris[:, 1]] - pos[tris[:, 0]])
    mid = pos[tris].mean(axis=1)
    keep = np.ones(len(n), bool)
    if skip is not None:
        unit = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        keep = np.abs(unit @ np.asarray(skip, float)) < 0.99
    return float((np.einsum('ij,ij->i', n[keep], outward(mid[keep])) > 0).mean())


class CarryOn(unittest.TestCase):
    def test_a_vault_carried_on_past_its_end(self):
        v = fx.vault()
        r = fit.carry_on(v, end_run(v), [[0, 200, 100], [0, 500, 100]])
        self.assertEqual(r['notes'], [])
        self.assertFalse(r['reversed'])
        self.assertEqual(r['skins'][0]['look']['material'], fx.HULL)
        self.assertAlmostEqual(r['skins'][0]['map']['repeat'][0], 300.0, places=2)
        P = mesh_of(r)
        at = np.abs(P.positions[:, 1] - 200) < 1e-3
        self.assertGreater(at.sum(), 20)
        # the made part's start lies on the vault's end (its half circle), its texture running on from the vault's
        self.assertLess(float(np.abs(np.hypot(P.positions[at, 0], P.positions[at, 2]) - 100).max()), 1e-2)
        self.assertAlmostEqual(float(P.uv0[at, 0].mean()), 200 / 300.0, places=3)
        self.assertAlmostEqual(float(P.uv0[:, 1].min()), 0.1, places=4)
        self.assertAlmostEqual(float(P.uv0[:, 1].max()), 0.1 + 100 * math.pi / 600, places=3)
        self.assertEqual(faces_out(P, lambda m: m * [1, 0, 1]), 1.0)
        self.assertEqual(r['uSpread'], {0: 0.0})

    def test_the_path_given_backwards_is_turned_round(self):
        v = fx.vault()
        r = fit.carry_on(v, end_run(v), [[0, 500, 100], [0, 200, 100]], ends=['flat', 'open'])
        self.assertTrue(r['reversed'])
        self.assertEqual(r['part']['ends'], ['open', 'flat'])
        P = mesh_of(r)
        self.assertEqual(faces_out(P, lambda m: m * [1, 0, 1], skip=[0, 1, 0]), 1.0)
        ends = P.positions[P.positions[:, 1] > 499]
        self.assertGreater(len(ends), 0)
        at = np.abs(P.positions[:, 1] - 200) < 1e-3
        self.assertAlmostEqual(float(P.uv0[at, 0].mean()), 200 / 300.0, places=3)

    def test_a_sheet_carried_along_its_own_open_edge(self):
        s = fx.sheet()
        L = kit.edges(s)[0]
        foot = next(r for r in L['runs'] if abs(r['box'][0][2]) < 1e-6 and abs(r['box'][1][2]) < 1e-6)
        r = fit.carry_on(s, foot, None, reach=400.0, thickness=12.0, ends=['flat', 'flat'])
        prof = r['profile']
        self.assertIn([0.0, 0.0], [p[:2] for p in prof])         # the profile's origin on the edge
        self.assertTrue(r['part']['profile']['closed'])
        # two materials: the sheet's lower band, then its upper; the under side and edges in the first
        self.assertEqual(len(r['skins']), 2)
        P = mesh_of(r)
        # the made part's upper face lies on the sheet within its reach (the sheet is the same all along x)
        import geometry
        pos, tris, _ = kit.framed(s, 'world')
        top = P.positions[P.positions[:, 1] - 0.0 < 75]
        near = geometry.nearest_on_triangles(top[top[:, 2] >= -0.5], pos[tris])[0]
        self.assertLess(float(np.median(near)), 0.5)
        report = make.check_record(make.record(None, r['skins'], [r['part']], check=False))
        self.assertTrue(report['ok'], report)

    def test_a_stretch_under_a_unit_is_merged_into_its_neighbour(self):
        # a sheet whose section steps 0.25 aside at 60 up (a dome's lip has such a stretch, 0.27 long): swept along
        # 400 units that stretch is all slivers, so the profile leaves out its point
        prof = [(0.0, 0.0), (0.0, 60.0), (0.2, 60.15), (0.2, 120.0), (40.0, 140.0)]
        lengths = np.r_[0.0, np.cumsum([math.dist(a, b) for a, b in zip(prof, prof[1:])])]
        pos, uv, tris = [], [], []
        for k, (y, z) in enumerate(prof):
            for i in range(5):
                pos.append((100.0 * i, y, z))
                uv.append((i / 4.0, 0.9 - lengths[k] / 1000.0))
        for k in range(len(prof) - 1):
            for i in range(4):
                a, b, c, d = k * 5 + i, k * 5 + i + 1, (k + 1) * 5 + i + 1, (k + 1) * 5 + i
                tris += [(a, b, c), (a, c, d)]
        pos = np.array(pos)
        tris = fx._faces_out(pos, tris, lambda m: np.array([0.0, -1.0, 0.0]))
        lipped = kit.Piece(pos, tris, None, {0: fx.HULL}, uv, name='Lipped', mesh='Kit.Meshes.Lipped',
                           source=dict(map='TestMap', read='made'))
        L = kit.edges(lipped)[0]
        foot = next(r for r in L['runs'] if abs(r['box'][0][2]) < 1e-6 and abs(r['box'][1][2]) < 1e-6)

        def least_angle(P):
            t = P.positions[P.triangles]
            e = [t[:, 1] - t[:, 0], t[:, 2] - t[:, 1], t[:, 0] - t[:, 2]]
            out = []
            for i in range(3):
                a, b = -e[(i + 2) % 3], e[i]
                c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12)
                out.append(np.degrees(np.arccos(np.clip(c, -1, 1))))
            return float(np.min(out))
        kept = fit.carry_on(lipped, foot, None, ends=['flat', 'flat'], least=0.0)
        self.assertEqual(len(kept['profile']), 5)
        self.assertLess(least_angle(mesh_of(kept)), 0.5)
        r = fit.carry_on(lipped, foot, None, ends=['flat', 'flat'])
        self.assertEqual(len(r['profile']), 4)
        self.assertTrue(any('1 stretch under 1 units long merged' in n for n in r['notes']), r['notes'])
        self.assertGreater(min(math.dist(a[:2], b[:2]) for a, b in zip(r['profile'], r['profile'][1:])), 1.0)
        self.assertGreater(least_angle(mesh_of(r)), 0.5)
        # its band runs on across the stretch left out: v at the profile's two ends is still the piece's (its foot's
        # and its top's, whichever way the profile runs)
        bands = [make._opts(p).get('band') for p in r['profile'][:-1]]
        ends = sorted([bands[0][0], bands[-1][1]])
        self.assertAlmostEqual(ends[0], 0.9 - lengths[-1] / 1000.0, places=2)
        self.assertAlmostEqual(ends[1], 0.9, places=2)
        self.assertEqual(len(bands), 3)
        self.assertTrue(all(b is not None for b in bands))

    def test_an_edge_point_off_the_section_keeps_the_made_part_on_the_piece(self):
        # a point 3 over the vault's crown (as a ridge point given beside a roof edge's rounded top, where the edge's
        # own section has no point): the profile stands about that point, not about the section's point nearest it,
        # so a path through it lays the made part on the vault's own circle, not 3 over it (the first made bow's vault
        # stood 2.8 over the game's eaves, a bright line between it and the walls)
        v = fx.vault()
        r = fit.carry_on(v, [0, 150, 103], [[0, 150, 103], [0, 500, 103]])
        P = mesh_of(r)
        self.assertLess(float(np.abs(np.hypot(P.positions[:, 0], P.positions[:, 2]) - 100).max()), 1e-2)
        sec = make.from_piece(v, ([0, 150, 103], [0, 1, 0]), anchor=[0, 150, 103])
        self.assertIn([0.0, -3.0], [[round(c, 6) for c in p[:2]] for p in sec['points']])
        self.assertEqual(sec['anchor'], [0.0, 150.0, 100.0])     # (the section's point nearest it, as before)

    def test_a_station_given_as_a_point(self):
        v = fx.vault()
        path = [[0, 200, 100], [0, 350, 100], [0, 500, 100]]
        r = fit.carry_on(v, end_run(v), path, station=[0, 200, 100])
        self.assertEqual(r['station'], [0.0, 200.0, 100.0])
        self.assertEqual(r['stationDistance'], 0.0)
        self.assertAlmostEqual(r['offsets'][0], (200 / 300.0) % 1.0, places=3)


class Bridge(unittest.TestCase):
    def test_a_bridge_leaves_and_reaches_its_edges(self):
        v = fx.vault()
        end = end_run(v)
        small = [[60 * math.cos(math.pi * k / 12), 600, 40 + 60 * math.sin(math.pi * k / 12)] for k in range(13)]
        b = fit.bridge(end, small, steps=3, looks={0: make.look('Kit.Meshes.Vault', fx.HULL)})
        secs = [sc['points'] for sc in b['part']['sections']]
        self.assertEqual(b['part']['kind'], 'loft')
        self.assertTrue(all(sc.get('free') for sc in b['part']['sections']))
        self.assertEqual(len(secs), 5)
        self.assertEqual(len({len(sc) for sc in secs}), 1)
        first = np.array([p[:3] for p in secs[0]])
        last = np.array([p[:3] for p in secs[-1]])
        self.assertTrue(np.allclose(first[:, 1], 200.0))
        self.assertTrue(np.allclose(last[:, 1], 600.0))
        # every first point lies on the vault's end, every last on the small arc
        self.assertLess(float(np.abs(np.hypot(first[:, 0], first[:, 2]) - 100).max()), 0.5)
        # (evenly along the arc's chords: within their sagitta, 60 (1 - cos 7.5 degrees))
        self.assertLess(float(np.abs(np.hypot(last[:, 0], last[:, 2] - 40) - 60).max()), 0.52)
        # it leaves the vault the way the vault's surface goes on (along +y): the second section is straight ahead
        second = np.array([p[:3] for p in secs[1]])
        lateral = np.hypot(second[:, 0], second[:, 2]) - np.hypot(first[:, 0], first[:, 2])
        self.assertGreater(float((second[:, 1] - first[:, 1]).min()), 0.0)
        self.assertLess(float(np.abs(lateral).max()), 30.0)
        # each stretch takes the vault's skin and its v as its band, the sections' first points matched end to end
        self.assertEqual(secs[0][0][3]['skin'], 0)
        self.assertIn('band', secs[0][0][3])
        self.assertEqual(len(b['skins']), 1)
        # and the Build makes it: the compiler's rule takes it, its surface passes through every section's points
        # and reaches the vault's end, facing out of the vault as the vault does
        rec = make.record(dict(package='Pkg', actor='XComLevelActor_1'), b['skins'], [b['part']])
        self.assertTrue(make.check_record(rec)['ok'])
        built = mesh_of(b)
        made = built.positions
        for sc in secs:
            for p in sc:
                self.assertLess(float(np.linalg.norm(made - np.array(p[:3]), axis=1).min()), 1e-3, p)
        self.assertGreater(faces_out(built, lambda c: c * [1, 0, 1]), 0.95)

    def test_two_loops_matched_from_the_nearest_start(self):
        ring = [[50 * math.cos(2 * math.pi * k / 16), 50 * math.sin(2 * math.pi * k / 16), 0] for k in range(16)]
        turned = [[50 * math.cos(2 * math.pi * (k + 5) / 16), 50 * math.sin(2 * math.pi * (k + 5) / 16), 100]
                  for k in range(16)]
        a = dict(points=ring, closed=True)
        b = dict(points=turned, closed=True)
        out = fit.bridge(a, b)
        secs = out['part']['sections']
        self.assertTrue(out['part']['closed'])
        first, last = np.array([p[:3] for p in secs[0]['points']]), np.array([p[:3] for p in secs[-1]['points']])
        self.assertLess(float(np.abs(first[:, :2] - last[:, :2]).max()), 1e-6)
        # a tube between the two rings, as the Build makes it, with no open edge but its two ends
        built = mesh_of(dict(part=out['part'], skins=[dict(look=dict(mesh='Pkg.Meshes.Ring', material='Pkg.M'),
                                                          map=dict(mode='run', repeat=[100, 100]))]))
        loops = kit.edges(built, 'piece')
        self.assertEqual(len(loops), 2)
        with self.assertRaises(make.MakeError):
            fit.bridge(a, dict(points=turned, closed=False))


class Close(unittest.TestCase):
    RING = [[50 * math.cos(2 * math.pi * k / 24) + 10, 50 * math.sin(2 * math.pi * k / 24), 30] for k in range(24)]

    def test_a_plate_fills_a_ring(self):
        c = fit.close(self.RING, 'plate', facing=[0, 0, 1])
        self.assertEqual(c['flat'], 0.0)
        P = mesh_of([c['part']], [make.skin(make.look('a.b', 'c.d'), mode='flat')])
        self.assertTrue(np.allclose(P.positions[:, 2], 30.0))
        self.assertEqual(faces_out(P, lambda m: np.tile([0, 0, 1.0], (len(m), 1))), 1.0)

    def test_a_cap_rises_over_a_ring(self):
        c = fit.close(self.RING, 'cap', rise=20, facing=[0, 0, 1])
        self.assertAlmostEqual(c['radius'], 50.0, delta=0.5)
        P = mesh_of([c['part']], [make.skin(make.look('a.b', 'c.d'))])
        self.assertAlmostEqual(float(P.positions[:, 2].max()), 50.0, places=3)
        self.assertAlmostEqual(float(P.positions[:, 2].min()), 30.0, places=3)
        r = np.hypot(P.positions[:, 0] - 10, P.positions[:, 1])
        self.assertLessEqual(float(r.max()), 50.0 + 1e-3)
        down = fit.close(self.RING, 'cap', rise=20, facing=[0, 0, -1])
        Q = mesh_of([down['part']], [make.skin(make.look('a.b', 'c.d'))])
        self.assertAlmostEqual(float(Q.positions[:, 2].min()), 10.0, places=3)
        with self.assertRaises(make.MakeError):
            fit.close(dict(points=self.RING, closed=False), 'plate')

    def test_turn_of_gives_back_its_axes(self):
        for turn in ([10, 20, 30], [0, 90, 0], [-45, 10, 170], [80, -30, 5]):
            rows = np.array(made_shell.rotator(turn))
            self.assertTrue(np.allclose(np.array(made_shell.rotator(fit.turn_of(rows[0], rows[1]))), rows, atol=1e-9))


class Cover(unittest.TestCase):
    def test_a_trim_turned_to_face_a_wall(self):
        c = fit.cover([[0, 0, 0], [100, 0, 0]], facing=[0, -1, 0])
        self.assertEqual([p[3]['roll'] for p in c['part']['path']['points']], [90.0, 90.0])
        P = mesh_of([c['part']], [make.skin(make.look('a.b', 'c.d'))])
        # the half round stands out toward -y, not up
        self.assertAlmostEqual(float(P.positions[:, 1].min()), -4.0, places=3)
        self.assertLess(float(np.abs(P.positions[:, 2]).max()), 4.0 + 1e-3)

    def test_the_seam_between_two_pieces(self):
        floor = fx.box((300.0, 400.0, 10.0), name='Floor')
        floor.matrix = np.eye(4)
        floor.matrix[:3, 3] = (-150.0, -100.0, -10.0)
        seam = fit.seam_between(fx.vault(), floor)
        pts = np.array([p[:3] for p in seam['points']])
        self.assertTrue(np.allclose(pts[:, 2], 0.0))
        self.assertAlmostEqual(float(np.abs(pts[:, 0]).min()), 100.0, places=3)


class Meet(unittest.TestCase):
    def test_an_end_met_to_a_slanting_wall(self):
        part = make.sweep(make.rect(-10, 0, 10, 20), [[0, 0, 0], [100, 0, 0]], closed=True, ends=['flat', 'flat'])
        m = fit.meet(part, ([150, 0, 0], [1, 1, 0]))
        self.assertEqual(m['moved'], 50.0)
        end = m['part']['path']['points'][-1]
        self.assertEqual(end[:3], [150.0, 0.0, 0.0])
        self.assertEqual(end[3]['plane'], [0.707107, 0.707107, 0.0])
        P = mesh_of([m['part']], [make.skin(make.look('a.b', 'c.d'), repeat=[100, 1])])
        far = P.positions[P.positions[:, 0] > 120]
        self.assertTrue(np.allclose(far[:, 0] + far[:, 1], 150.0, atol=1e-3))      # on the wall's plane

    def test_meet_in_a_turned_part_and_its_refusals(self):
        part = make.sweep(make.rect(-10, 0, 10, 20), [[0, 0, 0], [100, 0, 0]], closed=True, at=[0, 0, 0], turn=[0, 90, 0])
        m = fit.meet(part, ([0, 130, 0], [0, 1, 0]))          # the record's +y is the part's +x
        self.assertEqual(m['part']['path']['points'][-1][:3], [130.0, 0.0, 0.0])
        with self.assertRaises(make.MakeError):
            fit.meet(part, ([0, 130, 0], [1, 0, 0]))          # a plane along the run
        with self.assertRaises(make.MakeError):
            fit.meet(part, ([0, -50, 0], [0, 1, 0]))          # behind the run's start


if __name__ == '__main__':
    unittest.main()
