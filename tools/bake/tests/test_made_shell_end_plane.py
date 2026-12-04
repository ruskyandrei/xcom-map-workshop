"""A sweep's end cut on a plane (made_shell_sweep.py's path point option `plane`, made shells plan 7.3: shapes/fit.py
meet): the end's corners lie on the plane, a flat end lies in it and faces out along it, its collision is cut with
it; refused where a point not at an open path's end carries one, where the end is turned, where the plane lies
along the run or folds the profile through itself. And a rounded corner whose arc takes a whole run up to a plain
point (an arc drawn by tangent runs, shapes/make.py arc_path) makes one point there, not a run of no length."""
import math
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fixtures  # noqa: E402,F401
import made_shell  # noqa: E402
import made_shell_sweep  # noqa: E402
import made_shell_profile as prof  # noqa: E402

SKIN = dict(look=dict(mesh='Pkg.Meshes.Donor', material='Pkg.Materials.Hull'), map=dict(mode='run', repeat=[256, 128]))
BOX = dict(closed=True, points=[[20, 0], [20, 40], [-20, 40], [-20, 0]])


def shell(path, ends=('flat', 'flat'), profile=BOX):
    return dict(skins=[SKIN], parts=[dict(kind='sweep', path=dict(closed=False, points=path), profile=profile,
                                          ends=list(ends))])


def corners(numbers):
    faces = made_shell.faces_of(numbers)
    return np.array([p for poly in faces.polys for p in poly['points']]), faces


class EndPlane(unittest.TestCase):
    def test_the_end_lies_on_its_plane(self):
        numbers = shell([[0, 0, 0], [300, 0, 0, {'plane': [1, 1, 0]}]])
        made_shell.check(numbers)
        pts, faces = corners(numbers)
        far = pts[pts[:, 0] > 250]
        # the profile reaches 20 either side: its end runs from x 320 (at y -20) to 280 (at y 20), on x + y = 300
        self.assertTrue(np.allclose(far[:, 0] + far[:, 1], 300.0, atol=1e-6))
        self.assertAlmostEqual(float(pts[:, 0].max()), 320.0, places=6)
        # the flat end faces out along the plane's normal
        normals = [poly['normal'] for poly in faces.polys if all(p[0] > 250 for p in poly['points'])]
        self.assertTrue(normals)
        for n in normals:
            self.assertTrue(np.allclose(n, [math.sqrt(0.5), math.sqrt(0.5), 0.0], atol=1e-6))
        out = made_shell.build(numbers)
        self.assertGreater(out['counts']['triangles'], 0)

    def test_the_first_end_and_its_collision(self):
        numbers = shell([[0, 0, 0, {'plane': [-1, 0, 1]}], [300, 0, 0]])
        pts, _ = corners(numbers)
        near = pts[pts[:, 0] < 50]
        self.assertTrue(np.allclose(near[:, 2] - near[:, 0], 0.0, atol=1e-6))    # on z = x
        for e in made_shell.solids(numbers):
            if isinstance(e, dict):
                vs = np.array(e['VertexData'])
                start = vs[vs[:, 0] < 50]
                if len(start):
                    self.assertTrue(np.all(start[:, 2] - start[:, 0] <= 1e-3 + 16.0))

    def test_refusals(self):
        with self.assertRaises(made_shell.ShellError) as e:
            made_shell.check(shell([[0, 0, 0], [100, 0, 0, {'plane': [1, 0, 0]}], [200, 0, 0]]))
        self.assertEqual(e.exception.code, 'plane')
        with self.assertRaises(made_shell.ShellError) as e:
            made_shell.check(shell([[0, 0, 0], [100, 0, 0, {'plane': [0, 1, 0]}]]))
        self.assertEqual(e.exception.code, 'plane')                   # along the run
        with self.assertRaises(made_shell.ShellError) as e:
            made_shell.check(shell([[0, 0, 0], [100, 0, 0, {'plane': [0, 0, 0]}]]))
        self.assertEqual(e.exception.code, 'plane')
        mirrored = dict(closed=False, points=[[20, 0], [20, 40], [-20, 40], [-20, 0]])
        with self.assertRaises(made_shell.ShellError) as e:
            made_shell.check(shell([[0, 0, 0], [100, 0, 0, {'plane': [1, 0, 0]}]], ends=('open', {'turn': 180}),
                                   profile=mirrored))
        self.assertEqual(e.exception.code, 'plane')
        # a plane so slanted that the profile reaches back past the run's start
        with self.assertRaises(made_shell.ShellError) as e:
            made_shell.build(shell([[0, 0, 0], [10, 0, 0, {'plane': [1, 0.9, 0]}]]))
        self.assertEqual(e.exception.code, 'fold')

    def test_no_plane_no_change(self):
        a = made_shell.build(shell([[0, 0, 0], [300, 0, 0]]))
        b = made_shell.build(shell([[0, 0, 0], [300, 0, 0, {'plane': [1, 0, 0]}]]))
        self.assertEqual(a['counts'], b['counts'])
        pa = np.array(a['mesh']['lods'][0]['positions'])
        pb = np.array(b['mesh']['lods'][0]['positions'])
        self.assertTrue(np.allclose(pa, pb, atol=1e-6))


class ArcTakingAWholeRun(unittest.TestCase):
    def test_one_point_where_the_arc_ends_on_a_plain_point(self):
        r = 300.0
        # a half circle drawn by two tangent corners: each corner's arc takes its runs whole
        path = dict(closed=False, points=[[r, 0, 0], [r, r, 0, {'corner': 'round', 'radius': r}],
                                          [-r, r, 0, {'corner': 'round', 'radius': r}], [-r, 0, 0]])
        p = made_shell_sweep.Path(path, 1.5)
        lengths = [run['length'] for run in p.runs]
        self.assertGreater(min(lengths), 1.0)
        self.assertEqual(p.points[0], (r, 0.0, 0.0))
        self.assertTrue(np.allclose(p.points[-1], (-r, 0.0, 0.0)))
        for q in p.points:
            self.assertAlmostEqual(math.hypot(q[0], q[1]), r, places=6)
        made_shell.build(shell(path['points']))


if __name__ == '__main__':
    unittest.main()
