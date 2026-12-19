"""A made wall's faces inside it mapped by a named material's own repeat (stage M3b, KB-153: a free wall's
`insideMapping`, frac_wall.mapped_inside): every inside face laid by its own plane in game units, an upright one's
picture standing up, a split wall's pieces going on as one; every other face as before; a wall with none as before;
the refusals."""
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import frac_wall  # noqa: E402
from free_form import NumbersError  # noqa: E402
from made_mesh import Faces  # noqa: E402
from test_frac_wall import sound  # noqa: E402
from test_wall_trims import CROWN, look  # noqa: E402

REPEAT = dict(mode='size', u=96.0, v=48.0)


def plain_wall(**more):
    """A CROWN wall with a doorway and a window, square ends (its inside faces planar as made)."""
    return dict(dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=390.0, tall='repeat', seed=7, look=look(CROWN),
                     openings=[dict(x0=40.0, x1=130.0, z0=-16.0, z1=200.0), dict(x0=220.0, x1=300.0, z0=80.0, z1=170.0)]),
                **more)


def by_slot(built):
    """{slot: [[(position, uv0)] * 3]} of a built wall's LOD 0's triangles."""
    lod = built['mesh']['lods'][0]
    pos, idx, verts = lod['positions'], lod['indices'][1], lod['vertices']
    out = {}
    for s in lod['sections']:
        for t in range(s['first'] // 3, s['first'] // 3 + s['triangles']):
            out.setdefault(s['slot'], []).append([(pos[i], verts[i][2][0]) for i in idx[3 * t:3 * t + 3]])
    return out


class Inside(unittest.TestCase):
    def test_every_inside_face_is_laid_at_the_repeat_by_its_own_plane(self):
        built = frac_wall.build(plain_wall(insideMapping=REPEAT))
        sound(self, built)
        inner = frac_wall.shaped(plain_wall())['slots']['interior']
        tris = by_slot(built)[inner]
        self.assertGreater(len(tris), 50)
        for tri in tris:
            for (p, a), (q, b) in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                # (each repeat its own size: a run across the wall's 16 at v's 48 is a third, along a sill at u's 96 ...)
                along = [b[0] - a[0], b[1] - a[1]]
                d = [q[k] - p[k] for k in range(3)]
                n = math.dist(p, q)
                if n < 1e-3:
                    continue
                # the face's two axes in game units: the run of the texture times its repeat gives back the distance
                self.assertAlmostEqual(math.hypot(along[0] * REPEAT['u'], along[1] * REPEAT['v']), n, delta=1e-3 * max(1.0, n),
                                       msg=(p, q, a, b, d))

    def test_an_upright_inside_face_stands_its_picture_up(self):
        # (a jamb: normal along the wall; a reads across it, b up its run, written -V as a wall's face is)
        faces = Faces()
        faces.add([(40.0, -8.0, 0.0), (40.0, 8.0, 0.0), (40.0, 8.0, 96.0), (40.0, -8.0, 96.0)], (1.0, 0.0, 0.0), 5, 0,
                  [(0, 0)] * 4, None, [(0, 0)] * 4, interior=True)
        faces.add([(40.0, -8.0, 200.0), (130.0, -8.0, 200.0), (130.0, 8.0, 200.0), (40.0, 8.0, 200.0)], (0.0, 0.0, -1.0), 5, 0,
                  [(0, 0)] * 4, None, [(0, 0)] * 4, interior=True)
        faces.add([(0.0, 8.0, 0.0), (96.0, 8.0, 0.0), (96.0, 8.0, 96.0)], (0.0, 1.0, 0.0), 0, 0, [(7, 7)] * 3, None, [(0, 0)] * 3)
        frac_wall.mapped_inside(faces, dict(x0=0.0, x1=384.0, insideMapping=dict(mode='size', u=16.0, v=96.0)))
        jamb, lintel, face = (p['uv0'] for p in faces.polys)
        self.assertEqual(jamb, [(-0.5, -0.0), (0.5, -0.0), (0.5, -1.0), (-0.5, -1.0)])
        # (a lintel facing down: along its run, across the wall, mirrored as an underside is)
        self.assertEqual(lintel, [(-2.5, -0.08333333333333333), (-8.125, -0.08333333333333333), (-8.125, 0.08333333333333333),
                                  (-2.5, 0.08333333333333333)])
        self.assertEqual(face, [(7, 7)] * 3)

    def test_every_other_face_is_as_before_and_none_keeps_the_looks(self):
        before, after = by_slot(frac_wall.build(plain_wall())), by_slot(frac_wall.build(plain_wall(insideMapping=REPEAT)))
        inner = frac_wall.shaped(plain_wall())['slots']['interior']
        self.assertEqual(sorted(before), sorted(after))
        for slot in before:
            same = [[p for p, _ in t] for t in before[slot]] == [[p for p, _ in t] for t in after[slot]]
            self.assertTrue(same, slot)
            if slot != inner:
                self.assertEqual(before[slot], after[slot], slot)
        self.assertNotEqual(before[inner], after[inner])

    def test_a_split_walls_pieces_go_on_as_one(self):
        # (the run is the whole wall's: a piece cut 384 along has its inside's u from 384 on)
        faces = Faces()
        faces.add([(0.0, -8.0, 0.0), (10.0, -8.0, 0.0), (10.0, 8.0, 0.0), (0.0, 8.0, 0.0)], (0.0, 0.0, 1.0), 5, 0,
                  [(0, 0)] * 4, None, [(0, 0)] * 4, interior=True)
        frac_wall.mapped_inside(faces, dict(x0=0.0, x1=100.0, whole=[384.0, 800.0], insideMapping=dict(mode='size', u=96.0, v=16.0)))
        self.assertEqual(faces.polys[0]['uv0'][0], (4.0, -0.5))

    def test_refusals(self):
        for bad in (dict(mode='size', u=0, v=96), dict(mode='stretch', u=96, v=96), 'size', dict(mode='size', u=96, v=96, slant=1)):
            with self.assertRaises(NumbersError) as caught:
                frac_wall.check_free(plain_wall(insideMapping=bad))
            self.assertEqual(caught.exception.code, 'mapping', bad)


if __name__ == '__main__':
    unittest.main()
