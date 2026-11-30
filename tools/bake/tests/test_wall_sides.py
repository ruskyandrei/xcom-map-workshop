"""Which of a look's two sides each face of a made wall shows (the wall sides plan, stage A: a free wall's `sides`):
every catalogued look built with each side on both faces (at an odd size, with a gap and a leaning end), the faces of
a split wall going on across its cuts, the copied half's paint read from the side it shows, and the numbers' check."""
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import frac_wall  # noqa: E402
import frac_walls  # noqa: E402
import looks  # noqa: E402
import made_split  # noqa: E402
import wall_profile  # noqa: E402
from test_frac_wall import sound  # noqa: E402

BOTH = {'A': dict(B='A'), 'B': dict(A='B')}


def slot_triangles(built):
    """{slot: [(a, b, c) positions]} of a built wall's LOD 0."""
    lod = built['mesh']['lods'][0]
    pos, idx = lod['positions'], lod['indices'][1]
    out = {}
    for s in lod['sections']:
        out.setdefault(s['slot'], []).extend(
            [pos[i] for i in idx[3 * t:3 * t + 3]] for t in range(s['first'] // 3, s['first'] // 3 + s['triangles']))
    return out


def free_wall(look, **more):
    """A free wall in `look` (a catalogue entry's recipe given) at an odd size, with a gap and one leaning end."""
    R = look['recipe']
    return dict(dict(free=1, x0=-13.5, x1=301.25, seed=5, look=dict(mesh=look['mesh'], measure=1, recipe=R),
                     openings=[dict(x0=60.0, x1=150.0, z0=float(R['bottom']), z1=float(R['bottom']) + 150.0)],
                     ends=['free', dict(inset=0.0, lean=0.5)]), **more)


class EveryLook(unittest.TestCase):
    """Every catalogued look with one side on both faces: it builds, the faces it no longer shows are empty, the
    sections are its own, and a face's slots are the side it shows'."""

    def test_every_look_builds_with_either_side_on_both_faces(self):
        entries = looks.catalogue('wall')[0]['looks']
        counted = 0
        for e in entries:
            R = e['recipe']
            facts = looks.side_facts(R)
            for side, sides in BOTH.items():
                other = 'B' if side == 'A' else 'A'
                apart = max(2 * float(R['half']), facts['least'][side])
                wall = free_wall(e, sides=sides, y0=-apart / 2, y1=apart / 2)
                try:
                    built = frac_wall.build(wall)
                except ValueError as error:
                    # (a look that doesn't build at this size or lean whatever its sides: the plain wall fails too)
                    with self.assertRaises(ValueError, msg=(e['mesh'], side, error)):
                        frac_wall.build({k: v for k, v in wall.items() if k != 'sides'})
                    continue
                counted += 1
                self.assertEqual(built['sides'], sides)
                self.assertEqual(len(built['mesh']['lods'][0]['sections']), frac_wall.sections_of(R))
                tris = slot_triangles(built)
                shared = set(R['slots'].get('side' + side) or []) | {R['slots']['interior']}
                shared |= {s['slot'] for X in 'AB' for s in R['strips'][X] if s.get('slot') is not None}
                shared |= {c['slot'] for c in (R.get('caps') or {}).values() if c}
                gone = set(R['slots'].get('side' + other) or []) - shared
                for slot in gone:
                    self.assertEqual(tris.get(slot, []), [], (e['mesh'], side, slot))
                # (the shown side's face slots on both faces, where it has a face)
                if R['slots'].get('side' + side) and any(s.get('face') for s in R['strips'][side]):
                    ys = [p[1] for slot in R['slots']['side' + side] for t in tris.get(slot, []) for p in t]
                    self.assertTrue(ys and min(ys) < 0 < max(ys), (e['mesh'], side))
        self.assertGreater(counted, 600)

    def test_the_twin_of_a_wall_showing_one_side_draws_its_recipe(self):
        # (wall_measure.twin: the wall made at its donor's length and measured again shows what its sided recipe says,
        # slot and texture at every height on both sides; a sample of the looks whose own twin passes)
        import wall_measure
        entries = [e for e in looks.catalogue('wall')[0]['looks'] if e.get('twin') == 'ok'][::16]
        entries += [looks.entry('wall', 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED'),
                    looks.entry('wall', 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED')]
        for e in entries:
            R = e['recipe']
            least = looks.side_facts(R)['least']
            for side, sides in BOTH.items():
                if least[side] > 2 * float(R['half']):
                    continue
                result = wall_measure.twin(wall_profile.sided(R, sides))
                # (a look whose outline closes to an edge at its top has no cap there; showing its other side on both
                # faces opens it, and the wall's top is then drawn as the general path draws a top with none measured)
                bad = [r for r in result['rows'] if not r['ok'] and not (r['key'] == 'caps' and 'its donor none' in r['note'])]
                self.assertEqual(bad, [], (e['mesh'], side))

    def test_a_wall_showing_one_side_is_sound(self):
        for mesh in ('BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED', 'AbductorExtWall.Meshes.AbductorExtWallA_FRACTURED',
                     'URB_TireMerchant_FRAC.Meshes.TireMerchantWallB_FRACTURED'):
            e = looks.entry('wall', mesh)
            for side, sides in BOTH.items():
                apart = max(2 * float(e['recipe']['half']), looks.side_facts(e['recipe'])['least'][side])
                sound(self, frac_wall.build(free_wall(e, sides=sides, y0=-apart / 2, y1=apart / 2)))

    def test_a_side_reaching_past_the_middle_on_both_faces_is_refused_at_the_looks_own_faces(self):
        e = looks.entry('wall', 'URB_TireMerchant_FRAC.Meshes.TireMerchantWallB_FRACTURED')
        least = looks.side_facts(e['recipe'])['least']
        side = 'A' if least['A'] > least['B'] else 'B'
        with self.assertRaises(wall_profile.NumbersError) as caught:
            frac_wall.check_free(free_wall(e, sides=BOTH[side]))
        self.assertEqual(caught.exception.code, 'thickness')
        frac_wall.check_free(free_wall(e, sides=BOTH[side], y0=-least[side] / 2, y1=least[side] / 2))

    def test_each_face_its_own_is_the_wall_without_sides(self):
        # (the same mesh but for its guid, which every field of the numbers makes; the editor leaves the field out)
        e = looks.entry('wall', 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED')
        plain = free_wall(e)

        def unnamed(m):
            return dict(m, tail=dict(m['tail'], guid=None))
        a = frac_wall.build(plain)
        for same in (dict(plain, sides={}), dict(plain, sides=dict(A='A', B='B'))):
            b = frac_wall.build(same)
            self.assertEqual(unnamed(a['mesh']), unnamed(b['mesh']))
            self.assertNotIn('sides', b)


class Numbers(unittest.TestCase):
    def test_sides_of_another_shape_are_refused(self):
        base = dict(free=1, x0=0.0, x1=300.0, seed=2)
        frac_wall.check_free(dict(base, sides=dict(B='A')))
        for bad in ('A', [1], dict(B='C'), dict(D='A'), dict(A=1)):
            with self.assertRaises(wall_profile.NumbersError) as caught:
                frac_wall.check_free(dict(base, sides=bad))
            self.assertEqual(caught.exception.code, 'sides')

    def test_the_build_check_takes_them(self):
        frac_walls.check(dict(kind='fracWall', version=4, wall=dict(free=1, x0=0.0, x1=300.0, seed=2, sides=dict(A='B'))))
        with self.assertRaises(ValueError):
            frac_walls.check(dict(kind='fracWall', version=4, wall=dict(free=1, x0=0.0, x1=300.0, seed=2, sides='B')))

    def test_a_wall_showing_another_side_is_another_mesh(self):
        base = dict(free=1, x0=0.0, x1=300.0, seed=2)
        names = {frac_wall.mesh_name(dict(base, **more)) for more in ({}, dict(sides=dict(B='A')), dict(sides=dict(A='B')))}
        self.assertEqual(len(names), 3)


class Split(unittest.TestCase):
    """A long, tall wall the Build cuts into pieces: each piece shows what the whole does, its pattern going on across
    the cuts on the copied face as on the face it copies."""

    def test_every_piece_carries_the_sides_and_its_texture_goes_on(self):
        e = looks.entry('wall', 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED')
        R = e['recipe']
        whole = dict(free=1, x0=0.0, x1=2400.0, seed=4, look=dict(mesh=e['mesh'], measure=1, recipe=R), sides=dict(B='A'),
                     z0=float(R['bottom']), z1=float(R['bottom']) + 900.0, tall='stretch')
        def look_storeys(numbers):
            own = frac_wall.storeys_of(frac_wall.look_of(numbers))
            return max(own), max(own) > 1 and 1 in own

        def heights(numbers):
            S = frac_wall.shaped(numbers)
            return float(S['bottom']), float(S['top'])
        pieces = [n for _, _, n in made_split.wall_pieces(whole, look_storeys, heights)]
        self.assertGreater(len(pieces), 2)
        self.assertTrue(all(p['sides'] == dict(B='A') for p in pieces))
        # a cut along the wall: the copied face's texture at a place is the same read from either piece's recipe
        P = [frac_wall.Profile(frac_wall.shaped(p)) for p in pieces]
        starts = [frac_wall.whole_origin(p)[0] for p in pieces]
        cuts = sorted({s for s in starts if s > 0})
        self.assertTrue(cuts)
        cut = cuts[0]
        left = next(k for k, p in enumerate(pieces) if starts[k] < cut and abs(starts[k] + p['x1'] - cut) < 1e-6
                    and pieces[k].get('band') == pieces[starts.index(cut)].get('band'))
        right = starts.index(cut)
        z = (max(P[left].R['bottom'], P[right].R['bottom']) + min(P[left].R['top'], P[right].R['top'])) / 2
        k = P[left].segment('B', z)
        _, a = P[left].surface('B', k, z)
        _, b = P[right].surface('B', P[right].segment('B', z), z)
        ua, ub = a(cut - starts[left], z, 0.5), b(0.0, z, 0.5)
        self.assertAlmostEqual(ua[0], ub[0])
        self.assertAlmostEqual(ua[1], ub[1])


class Paint(unittest.TestCase):
    """frac_walls.painted on a wall whose face B shows side A: that face's vertices take their paint from the donor's
    side A, at the place mirrored end for end."""

    def test_the_copied_half_reads_the_side_it_shows(self):
        wall = dict(free=1, x0=0.0, x1=500.0, seed=3, sides=dict(B='A'))
        built = frac_wall.build(wall)
        lod = built['mesh']['lods'][0]
        pos = np.array(lod['positions'], float)
        trim = frac_wall.RECIPE['slots']['trim']
        xs = np.arange(-50.0, 551.0, 10.0)
        zs = np.arange(-16.0, 385.0, 4.0)
        dpos, colours = [], []
        for side, code in ((1, 10), (-1, 20)):
            for i, x in enumerate(xs):
                for z in zs:
                    dpos.append([x, side * 11.0, z])
                    colours.append(bytes([code, i, 0, 255]))
        donor = dict(positions=np.array(dpos), colours=colours, slots=np.full(len(dpos), trim))
        got = frac_walls.painted(donor, built)
        slot_of = np.zeros(len(pos), int)
        for s in lod['sections']:
            for v in set(lod['indices'][1][s['first']:s['first'] + 3 * s['triangles']]):
                slot_of[v] = s['slot']
        lo, hi = pos[:, 0].min(), pos[:, 0].max()
        checked = 0
        for k in np.flatnonzero((slot_of == trim) & (np.abs(pos[:, 1]) > 9.0)):
            code, i = got[k][0], got[k][1]
            self.assertEqual(code, 10, (pos[k], got[k]))            # (side A's paint on both faces)
            x = pos[k, 0] if pos[k, 1] > 0 else lo + hi - pos[k, 0]
            self.assertLessEqual(abs(xs[i] - x), 5.0 + 1e-6, (pos[k], xs[i]))
            checked += 1
        self.assertGreater(checked, 50)
        # the plain wall's face B reads side B
        plain = frac_walls.painted(donor, frac_wall.build({k: v for k, v in wall.items() if k != 'sides'}))
        self.assertIn(20, {c[0] for c in plain})

    def test_copied_halves_turns_only_the_copied_face(self):
        pos = np.array([[10.0, 5.0, 0.0], [10.0, -5.0, 0.0], [90.0, 0.0, 0.0], [0.0, 1.0, 0.0], [100.0, -1.0, 0.0]])
        got = frac_walls.copied_halves(pos, dict(B='A'))
        self.assertEqual(got.tolist(), [[10.0, 5.0, 0.0], [90.0, 5.0, 0.0], [90.0, 0.0, 0.0], [0.0, 1.0, 0.0],
                                        [0.0, 1.0, 0.0]])
        both = frac_walls.copied_halves(pos, dict(A='B', B='A'))
        self.assertEqual(both[0].tolist(), [90.0, -5.0, 0.0])
        # a piece of a longer wall: mirrored about the whole's middle
        piece = frac_walls.copied_halves(pos, dict(B='A'), whole=[100.0, 400.0])
        self.assertEqual(piece[1].tolist(), [-100.0 + 300.0 - 10.0, 5.0, 0.0])


if __name__ == '__main__':
    unittest.main()
