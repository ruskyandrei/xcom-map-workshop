"""A made wall whose faces show sides of other looks (the wall faces from any look plan, 3.1: a free wall's `sides`
naming {look, side}; wall_profile.faced): pairs of catalogued looks built at an odd size with a gap and a leaning end,
each face's slots, outline and texture its look's side's as on a wall of that look alone, the sections the sum, the
thickness refusal and the numbers' spelling and check."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import frac_wall  # noqa: E402
import frac_walls  # noqa: E402
import looks  # noqa: E402
import made_split  # noqa: E402
import wall_profile  # noqa: E402
from test_frac_wall import sound  # noqa: E402
from test_wall_sides import free_wall, slot_triangles  # noqa: E402

ICE = 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED'
BAR = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
TIRE = 'URB_TireMerchant_FRAC.Meshes.TireMerchantWallB_FRACTURED'


def face(entry, side, resolved=True):
    """A face's value showing `side` of the look of catalogue entry `entry`."""
    look = dict(mesh=entry['mesh'], measure=1, **({'recipe': entry['recipe']} if resolved else {}))
    return dict(look=look, side=side)


def apart_for(body, other, side, X='B'):
    """A distance between the faces that takes face X showing `side` of `other` on a wall of `body` (each side's
    reach in from its face, from the looks' side facts: wall_profile.least_faces)."""
    least = (looks.side_facts(body['recipe'])['least'], looks.side_facts(other['recipe'])['least'])
    own = 'A' if X == 'B' else 'B'
    return max(2 * float(body['recipe']['half']), (least[0][own] + least[1][side]) / 2 + 0.01)


class Pairs(unittest.TestCase):
    """A sample of every kind of look as the body with a sample as the other face: it builds, its sections are the
    sum, the face's triangles are in the other look's slots and none of the body's own face slots on that face."""

    def test_pairs_of_looks_build(self):
        entries = looks.catalogue('wall')[0]['looks']
        bodies = entries[::43] + [looks.entry('wall', BAR)]
        others = entries[::37] + [looks.entry('wall', ICE), looks.entry('wall', TIRE)]
        counted = 0
        for body in bodies:
            for other in others:
                if other['mesh'] == body['mesh']:
                    continue
                for side in 'AB':
                    apart = apart_for(body, other, side)
                    wall = free_wall(body, sides=dict(B=face(other, side)), y0=-apart / 2, y1=apart / 2)
                    try:
                        built = frac_wall.build(wall)
                    except ValueError as error:
                        # (a body that doesn't build at this size or lean whatever its faces: the plain wall fails too)
                        with self.assertRaises(ValueError, msg=(body['mesh'], other['mesh'], side, error)):
                            frac_wall.build({k: v for k, v in wall.items() if k != 'sides'})
                        continue
                    counted += 1
                    n1, n2 = frac_wall.sections_of(body['recipe']), frac_wall.sections_of(other['recipe'])
                    self.assertEqual(len(built['mesh']['lods'][0]['sections']), n1 + n2)
                    self.assertEqual(built['faces']['B']['offset'], n1)
                    self.assertNotIn('sides', built)
                    tris = slot_triangles(built)
                    # (the other look's slots hold no triangle wholly on face A's side (the faces across the wall at an
                    # end or a gap take each side's from the middle out); its face, where it has one, is there)
                    ys = [p[1] for slot, ts in tris.items() if slot >= n1 for t in ts for p in t]
                    # (or past the middle as far as that side reaches in past it, on the looks whose sides do)
                    past = max(0.0, -min(y for y, _ in frac_wall.shaped(wall)['profile']['B']))
                    wholly = [t for slot, ts in tris.items() if slot >= n1 for t in ts if min(p[1] for p in t) > past + 1e-6]
                    self.assertEqual(wholly, [], (body['mesh'], other['mesh'], side))
                    L = other['recipe']
                    if L['slots'].get('side' + side) and any(s.get('face') for s in L['strips'][side]):
                        self.assertTrue(ys, (body['mesh'], other['mesh'], side))
        self.assertGreater(counted, 150)

    def test_a_face_draws_as_on_a_wall_of_its_look_alone(self):
        # (slot and texture at every height of face B: the other look's, shaped alone at the same size with face B
        # showing that side, its slots moved after the body's)
        body, other = looks.entry('wall', BAR), looks.entry('wall', ICE)
        for side in 'AB':
            for band in (None, [10.0, 300.0]):
                wall = dict(free_wall(body, sides=dict(B=face(other, side))), z0=-16.0, z1=420.0, **({'band': band} if band else {}))
                R = frac_wall.shaped(wall)
                alone = frac_wall.shaped(dict(free_wall(other, sides=dict(B=side)), y0=wall.get('y0', -float(body['recipe']['half'])),
                                              y1=wall.get('y1', float(body['recipe']['half'])), z0=-16.0, z1=420.0,
                                              **({'band': band} if band else {})))
                off = R['faces']['B']['offset']
                P, Q = frac_wall.Profile(R), frac_wall.Profile(alone)
                self.assertEqual(R['profile']['B'], alone['profile']['B'])
                for z in range(int(R['bottom']) + 3, int(R['top']) - 3, 17):
                    (sa, ta), (sb, tb) = P.surface('B', P.segment('B', z), z), Q.surface('B', Q.segment('B', z), z)
                    self.assertEqual(sa, None if sb is None else sb + off, (side, z))
                    for x in (-40.0, 0.0, 123.0):
                        self.assertEqual([round(v, 9) for v in ta(x, z, 0.3)], [round(v, 9) for v in tb(x, z, 0.3)])
                # face A stays the body's own
                own = frac_wall.shaped({k: v for k, v in wall.items() if k != 'sides'})
                self.assertEqual(R['profile']['A'], own['profile']['A'])
                self.assertEqual(R['caps'], own['caps'])

    def test_a_wall_of_two_looks_is_sound(self):
        body, other = looks.entry('wall', BAR), looks.entry('wall', ICE)
        for side in 'AB':
            sound(self, frac_wall.build(free_wall(body, sides=dict(B=face(other, side)))))
        # (face A of another look, face B its body's other side)
        sound(self, frac_wall.build(free_wall(body, sides=dict(A=face(other, 'B'), B='A'))))

    def test_one_other_look_on_both_faces_takes_its_slots_once(self):
        body, other = looks.entry('wall', BAR), looks.entry('wall', ICE)
        built = frac_wall.build(free_wall(body, sides=dict(A=face(other, 'A'), B=face(other, 'B'))))
        n1, n2 = frac_wall.sections_of(body['recipe']), frac_wall.sections_of(other['recipe'])
        self.assertEqual(len(built['mesh']['lods'][0]['sections']), n1 + n2)
        self.assertEqual({X: f['offset'] for X, f in built['faces'].items()}, dict(A=n1, B=n1))

    def test_a_side_reaching_past_the_middle_is_refused_until_the_faces_stand_apart(self):
        body, other = looks.entry('wall', TIRE), looks.entry('wall', BAR)
        least = looks.side_facts(body['recipe'])['least']
        side = 'A' if least['A'] > least['B'] else 'B'
        # (face A shows the body's deep side, face B the other look: thinner than the deep side takes)
        wall = free_wall(body, sides=dict(A=side, B=face(other, 'A')), y0=-1.0, y1=1.0)
        with self.assertRaises(wall_profile.NumbersError) as caught:
            frac_wall.check_free(wall)
        self.assertEqual(caught.exception.code, 'thickness')
        need = float(caught.exception.args[0].split('its faces ')[-1].split(' apart')[0])
        frac_wall.check_free(dict(wall, y0=-need / 2, y1=need / 2))

    def test_both_faces_of_the_wall_own_look_build_as_before(self):
        body = looks.entry('wall', ICE)
        for sides in (None, dict(B='A'), dict(A='B')):
            wall = free_wall(body, **({'sides': sides} if sides else {}))
            built = frac_wall.build(wall)
            self.assertNotIn('faces', built)
            self.assertNotIn('uvShiftZSides', frac_wall.shaped(wall))

    def test_every_piece_of_a_split_wall_carries_the_face(self):
        body, other = looks.entry('wall', BAR), looks.entry('wall', ICE)
        R = body['recipe']
        whole = dict(free=1, x0=0.0, x1=2400.0, seed=4, look=dict(mesh=body['mesh'], measure=1, recipe=R),
                     sides=dict(B=face(other, 'A')), z0=float(R['bottom']), z1=float(R['bottom']) + 900.0, tall='stretch')

        def look_storeys(numbers):
            own = frac_wall.storeys_of(frac_wall.look_of(numbers))
            return max(own), max(own) > 1 and 1 in own

        def heights(numbers):
            S = frac_wall.shaped(numbers)
            return float(S['bottom']), float(S['top'])
        pieces = [n for _, _, n in made_split.wall_pieces(whole, look_storeys, heights)]
        self.assertGreater(len(pieces), 2)
        for p in pieces:
            self.assertEqual(p['sides'], whole['sides'])
            self.assertEqual(frac_wall.build(p)['faces']['B']['offset'], frac_wall.sections_of(R))


class Numbers(unittest.TestCase):
    def test_a_face_of_another_shape_is_refused(self):
        base = dict(free=1, x0=0.0, x1=300.0, seed=2)
        ice = looks.entry('wall', ICE)
        frac_wall.check_free(dict(base, sides=dict(B=face(ice, 'A'))))
        for bad in (dict(look=dict(mesh=ICE, measure=1)), dict(look=dict(mesh=ICE, measure=1), side='C'),
                    dict(look='bar-inside', side='A'), dict(look=dict(mesh='x', measure=1), side='A'),
                    dict(look=dict(mesh=ICE, measure=0), side='A'), dict(look=dict(mesh=ICE, measure=1), side='A', more=1)):
            with self.assertRaises(wall_profile.NumbersError, msg=bad) as caught:
                frac_wall.check_free(dict(base, sides=dict(B=bad)))
            self.assertEqual(caught.exception.code, 'sides')
        # (a face's look not resolved: the Build resolves it first)
        with self.assertRaises(wall_profile.NumbersError) as caught:
            frac_wall.check_free(dict(base, sides=dict(B=face(ice, 'A', resolved=False))))
        self.assertEqual(caught.exception.code, 'sides')

    def test_the_tidy_spelling(self):
        ice = looks.entry('wall', ICE)
        sides = dict(A='A', B=face(ice, 'B'))
        self.assertEqual(wall_profile.tidy_sides(sides), dict(B=dict(look=dict(mesh=ICE, measure=1), side='B')))
        # (a face of the wall's own look is written as its letter)
        self.assertEqual(wall_profile.tidy_sides(sides, own=ICE), None)
        self.assertEqual(wall_profile.tidy_sides(dict(A=face(ice, 'B')), own=ICE), dict(A='B'))
        self.assertEqual(wall_profile.other_faces(sides)['B'][1], 'B')
        self.assertEqual(wall_profile.own_sides(dict(A='B', B=face(ice, 'A'))), dict(A='B', B='B'))

    def test_looks_resolved_puts_in_the_faces_recipes(self):
        g = dict(kind='fracWall', version=4, wall=dict(free=1, x0=0.0, x1=300.0, seed=2, sides=dict(A='B', B=face(looks.entry('wall', ICE), 'A', resolved=False))))
        out = looks.resolved(g)
        self.assertEqual(out['wall']['sides']['A'], 'B')
        self.assertEqual(out['wall']['sides']['B']['look']['recipe'], looks.entry('wall', ICE)['recipe'])
        self.assertEqual(set(out['wall']['sides']['B']['look']), {'mesh', 'measure', 'recipe'})
        self.assertIs(looks.resolved(out), out)
        frac_walls.check(out)

    def test_a_face_of_another_look_is_another_mesh(self):
        base = dict(free=1, x0=0.0, x1=300.0, seed=2)
        ice, tire = looks.entry('wall', ICE), looks.entry('wall', TIRE)
        names = {frac_wall.mesh_name(dict(base, **more)) for more in (
            {}, dict(sides=dict(B=face(ice, 'A'))), dict(sides=dict(B=face(ice, 'B'))), dict(sides=dict(B=face(tire, 'A'))))}
        self.assertEqual(len(names), 4)


if __name__ == '__main__':
    unittest.main()
