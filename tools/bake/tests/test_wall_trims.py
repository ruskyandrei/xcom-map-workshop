"""A made wall's faces' trims apart from what they show (the asset library plan, 12.2; stage M3b: a free wall's `trims`,
wall_profile.faced): None as one flat surface on the face's plane, a side of the wall's own look or of another look,
each face keeping its surface (its slots, textures and storeys' splits), the outline checked whole, the collision,
fragments and seed the same, openings, a leaning end, a mirrored face, a stretched wall's bands and a split wall's
pieces, and walls naming no trims built as before."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import frac_wall  # noqa: E402
import looks  # noqa: E402
import made_split  # noqa: E402
import made_zones  # noqa: E402
import wall_faces  # noqa: E402
import wall_profile  # noqa: E402
from free_form import NumbersError  # noqa: E402
from test_frac_wall import sound  # noqa: E402
from test_wall_sides import slot_triangles  # noqa: E402

CROWN = 'ComKit_Meshes.Walls_ExtCROWN.Wall_ExtCROWN_384A_FRACTURED'
BAR = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'


def look(mesh):
    return dict(mesh=mesh, measure=1, recipe=looks.entry('wall', mesh)['recipe'])


def wall(**more):
    """A CROWN wall two storeys tall at an odd length, with a doorway, a window and one leaning end."""
    return dict(dict(free=1, x0=-13.5, x1=413.25, y0=-8.0, y1=8.0, z0=-16.0, z1=390.0, tall='repeat', seed=7, look=look(CROWN),
                     openings=[dict(x0=40.0, x1=130.0, z0=-16.0, z1=200.0), dict(x0=220.0, x1=300.0, z0=80.0, z1=170.0)],
                     ends=['free', dict(inset=0.0, lean=0.5)]), **more)


def face_polys(built, X):
    """The triangles of face X's side (those wholly on its half of the wall) by slot."""
    sign = 1 if X == 'A' else -1
    return {slot: [t for t in ts if all(sign * p[1] > 0.5 for p in t)] for slot, ts in slot_triangles(built).items()}


class TrimsNone(unittest.TestCase):
    def test_a_joined_cap_goes_on_its_supporting_fragments_and_collision(self):
        w = wall(trims=dict(A='none', B='none'), ends=['line', 'line'], openings=[], z1=72)
        base = frac_wall.build(w)
        with_cap = dict(w, cap=dict(height=12.5, overhang=5, end=6))
        built = frac_wall.build(with_cap)
        sound(self, built)
        self.assertEqual(len(built['fragments']), len(base['fragments']))
        self.assertEqual(frac_wall.solid_box(with_cap), [-13.5, 419.25, -13, 13, -16, 84.5])
        self.assertIn(((-13.5, -13, 72), (419.25, 13, 84.5)), built['solids'])
        for before, after in zip(base['fragments'], built['fragments']):
            self.assertEqual(after['box'][5], 84.5 if before['box'][5] == 72 else before['box'][5])
        for value in ({}, {'height': True}, {'height': -1}, {'height': 1, 'end': 25}, {'height': 10, 'length': 1}):
            with self.assertRaises(NumbersError):
                frac_wall.build(dict(w, cap=value))

    def test_a_face_with_no_trims_is_one_flat_surface(self):
        plain, flat = frac_wall.shaped(wall()), frac_wall.shaped(wall(trims=dict(A='none')))
        self.assertEqual(flat['profile']['A'], [[8.0, -16.0], [8.0, 390.0]])
        self.assertEqual(flat['strips']['A'], [dict(slot=None, face=True, uv=None)])
        # (face B, the slots, splits, textures, collision and cells are the look's)
        for key in ('slots', 'splits', 'faceUV', 'caps', 'collisionY', 'cell', 'jitter', 'bottom', 'top'):
            self.assertEqual(flat[key], plain[key], key)
        self.assertEqual(flat['profile']['B'], plain['profile']['B'])
        self.assertEqual(frac_wall.extent(flat), (-12.0, 8.0))
        self.assertEqual(frac_wall.extent(plain), (-12.0, 12.0))
        built, before = frac_wall.build(wall(trims=dict(A='none'))), frac_wall.build(wall())
        sound(self, built)
        self.assertEqual(built['solids'], before['solids'])
        # (the same cells from the same seed: a leaning end's corners reach as far along as face B's trims reach across)
        self.assertEqual([f['centre'] for f in built['mesh']['fractured']['fragments']],
                         [f['centre'] for f in before['mesh']['fractured']['fragments']])
        self.assertEqual(built['counts']['fragments'], before['counts']['fragments'])
        # (face A's side holds no trim triangle: its look's trim slot is face B's and the caps' alone)
        trim_slot = plain['caps']['top']['slot']
        self.assertEqual(face_polys(built, 'A').get(trim_slot), [])
        self.assertTrue(face_polys(before, 'A').get(trim_slot))
        # (its band: the first face slot from its foot up to the storey's split, the second above)
        tris = face_polys(built, 'A')
        low, high = plain['slots']['sideA']
        self.assertAlmostEqual(min(p[2] for t in tris[low] for p in t), -16.0)
        self.assertAlmostEqual(max(p[2] for t in tris[low] for p in t), 192.0)
        self.assertAlmostEqual(max(p[2] for t in tris[high] for p in t), 390.0)

    def test_the_face_keeps_its_texture(self):
        # (a face strip's texture is the face's planar fit: the same at the same place with or without its trims)
        def uv_at(built):
            lod = built['mesh']['lods'][0]
            out = {}
            for p, v in zip(lod['positions'], lod['vertices']):
                if p[1] > 7.99 and abs(p[2] - 100.0) < 60:
                    out[tuple(round(c, 3) for c in p)] = v[2][0]
            return out
        plain, flat = uv_at(frac_wall.build(wall())), uv_at(frac_wall.build(wall(trims=dict(A='none'))))
        common = set(plain) & set(flat)
        self.assertGreater(len(common), 10)
        for k in common:
            d = [a - b for a, b in zip(plain[k], flat[k])]
            # (whole repeats apart at most: free_form.held keeps a face's coordinates near 0)
            self.assertTrue(all(abs(x - round(x)) < 2e-3 for x in d), (k, plain[k], flat[k]))

    def test_both_faces_none_still_checked_whole(self):
        built = frac_wall.build(wall(trims=dict(A='none', B='none')))
        sound(self, built)
        R = frac_wall.shaped(wall(trims=dict(A='none', B='none')))
        self.assertEqual(frac_wall.extent(R), (-8.0, 8.0))
        self.assertEqual(wall_profile.thinnest(R)[0], 16.0)


class TrimsOfALook(unittest.TestCase):
    def test_a_look_used_only_for_trim_keeps_its_material_periods(self):
        trim = look(BAR)
        trim['recipe'] = dict(trim['recipe'], uvPeriods={'0': 4, '2': 5})
        recipe = frac_wall.shaped(wall(trims=dict(B=dict(look=trim, side='A'))))
        offset = recipe['faces']['B.trims']['offset']
        self.assertEqual(recipe['uvPeriods'][str(offset)], 4)
        self.assertEqual(recipe['uvPeriods'][str(offset + 2)], 5)

    def test_another_looks_trims_on_a_face(self):
        w = wall(trims=dict(B=dict(look=look(BAR), side='A')))
        R, plain, L = frac_wall.shaped(w), frac_wall.shaped(wall()), looks.entry('wall', BAR)['recipe']
        n = frac_wall.sections_of(plain)
        self.assertEqual(R['sections'], n + frac_wall.sections_of(L))
        self.assertEqual(R['faces'], {'B.trims': dict(R['faces']['B.trims'], mesh=BAR, side='A', offset=n, face='B')})
        # (face B's trims in the Bar's slots after the wall's, its face in its own look's face slots)
        self.assertTrue(all(s['slot'] is None or s['slot'] >= n for s in R['strips']['B'] if not s['face']))
        self.assertEqual(R['slots']['sideB'], plain['slots']['sideB'])
        self.assertEqual(R['splits']['B'], plain['splits']['B'])
        built = frac_wall.build(w)
        sound(self, built)
        self.assertEqual(built['faces'], R['faces'])
        tris = face_polys(built, 'B')
        self.assertTrue(any(tris.get(s) for s in range(n, R['sections'])))
        self.assertTrue(all(tris.get(s) for s in plain['slots']['sideB']))
        self.assertEqual(built['solids'], frac_wall.build(wall())['solids'])
        # (its donor is brought and its paint read: the Build's face donors name it once)
        self.assertEqual([d['face'] for d in wall_faces.face_donors(dict(kind='fracWall', wall=w))], ['B.trims'])

    def test_one_look_once_and_its_own_looks_other_side(self):
        bar = look(BAR)
        w = wall(sides=dict(B=dict(look=bar, side='B')), trims=dict(A=dict(look=bar, side='A')))
        R = frac_wall.shaped(w)
        n = frac_wall.sections_of(frac_wall.shaped(wall()))
        self.assertEqual(R['sections'], n + frac_wall.sections_of(bar['recipe']))
        self.assertEqual(sorted(R['faces']), ['B'])
        sound(self, frac_wall.build(w))
        own = frac_wall.shaped(wall(trims=dict(A='B')))
        self.assertEqual(own['sections'], n)
        self.assertEqual(own['profile']['A'], frac_wall.shaped(wall(sides=dict(A='B')))['profile']['A'])
        self.assertEqual(own['slots']['sideA'], frac_wall.shaped(wall())['slots']['sideA'])

    def test_a_trims_strip_with_no_texture_keeps_its_looks_projection(self):
        strip = dict(slot=3, face=False, uv=None)
        fit = [[0.01, -0.02, 0.5], [0.0, -0.005, 4.0]]
        out = wall_profile._explicit(strip, [fit], 10.0, 30.0, 2.0)
        for t in (0.0, 0.5, 1.0):
            z = 10.0 + t * 20.0
            for row, f in zip(out['uv'], fit):
                self.assertAlmostEqual(row[0] * 7.0 + row[1] * t + row[2], f[0] * 7.0 + f[1] * (z + 2.0) + f[2])

    def test_a_face_of_trims_alone_keeps_them(self):
        e = next(e for e in looks.catalogue('wall')[0]['looks']
                 if not e['recipe']['slots'].get('sideA') and e['recipe']['slots'].get('sideB'))
        R = e['recipe']
        base = dict(free=1, x0=0.0, x1=384.0, seed=3, look=dict(mesh=e['mesh'], measure=1, recipe=R), openings=[])
        self.assertEqual(wall_profile.faceless_trims(R, None, dict(A='none', B='none')), ['A'])
        plain = frac_wall.shaped(base)
        flat = frac_wall.shaped(dict(base, trims=dict(A='none')))
        self.assertEqual(flat['profile']['A'], plain['profile']['A'])


class Pieces(unittest.TestCase):
    def test_a_tall_stretched_wall_and_a_split_one_keep_the_trims(self):
        w = wall(z1=700.0, tall='stretch', x1=2200.0, openings=[], ends=None, trims=dict(A='none', B=dict(look=look(BAR), side='B')),
                 cap=dict(height=11.25, start=3, end=5, overhang=2.25))
        def look_storeys(numbers):
            own = frac_wall.storeys_of(frac_wall.look_of(numbers))
            return max(own), max(own) > 1 and 1 in own

        def heights(numbers):
            R = frac_wall.shaped(numbers)
            return float(R['bottom']), float(R['top'])
        pieces = list(made_split.wall_pieces(w, look_storeys, heights))
        self.assertGreater(len(pieces), 1)
        for dx, dz, piece in pieces:
            self.assertEqual(piece.get('trims'), w['trims'])
            high = dz == max(p[1] for p in pieces)
            self.assertEqual('cap' in piece, high)
            if high:
                self.assertEqual(piece['cap'].get('start', 0), 3 if dx == 0 else 0)
                self.assertEqual(piece['cap'].get('end', 0), 5 if dx == max(p[0] for p in pieces) else 0)
                self.assertEqual(piece['cap']['height'], 11.25)
            R = frac_wall.shaped(piece)
            self.assertEqual([y for y, _ in R['profile']['A']], [8.0, 8.0])
            sound(self, frac_wall.build(piece))


class Refusals(unittest.TestCase):
    def test_the_trims_value_is_checked(self):
        for bad in (dict(A='flat'), dict(C='none'), ['none'], dict(A=dict(look=dict(mesh='No.Look', measure=1), side='A'))):
            with self.subTest(bad=bad), self.assertRaises(NumbersError):
                frac_wall.check_free(wall(trims=bad))

    def test_the_whole_outline_is_checked(self):
        # (a look whose trims reach in past the middle, on faces too close for them: refused with how far apart)
        e = max(looks.catalogue('wall')[0]['looks'], key=lambda e: looks.side_facts(e['recipe'])['least']['A'])
        least = looks.side_facts(e['recipe'])['least']['A']
        with self.assertRaises(NumbersError) as caught:
            frac_wall.shaped(wall(y0=-least / 4, y1=least / 4, trims=dict(A=dict(look=look(e['mesh']), side='A'),
                                                                         B=dict(look=look(e['mesh']), side='A'))))
        self.assertEqual(caught.exception.code, 'thickness')

    def test_the_spelling(self):
        self.assertEqual(wall_profile.tidy_trims(dict(B=dict(look=look(CROWN), side='A'), A='none'), own=CROWN),
                         dict(A='none', B='A'))
        self.assertEqual(wall_profile.tidy_trims(dict(B=dict(look=look(BAR), side='A'))),
                         dict(B=dict(look=dict(mesh=BAR, measure=1), side='A')))
        self.assertIsNone(wall_profile.tidy_trims({}))


class SlotTable(unittest.TestCase):
    """The zone table (made_zones.wall_slots) counts a face's trims' slots as the shape does."""

    def test_the_table_is_the_meshs(self):
        bar = look(BAR)
        for trims in (dict(A='none'), dict(B=dict(look=bar, side='A')), dict(A=dict(look=bar, side='B'), B='none')):
            with self.subTest(trims=trims):
                w = wall(trims=trims)
                built = frac_wall.build(w)
                own = made_zones.look_zones('fracWall', w['look']['recipe'])
                zones = made_zones.wall_slots(own, None, {BAR: made_zones.look_zones('fracWall', bar['recipe'])}, CROWN, trims)
                tris = slot_triangles(built)
                for X in 'AB':
                    sided = face_polys(built, X)
                    drawn = {s for s, ts in sided.items() if ts}
                    self.assertTrue(set(zones[X + '.trim']) <= drawn | set(zones['caps']), (X, zones[X + '.trim'], drawn))
                    for s in zones[X + '.trim']:
                        self.assertTrue(tris.get(s), s)


if __name__ == '__main__':
    unittest.main()
