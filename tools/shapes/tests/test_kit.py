"""kit.py's sections and outlines on made-up meshes: a box, an open tube (a cylinder with no ends), a box whose top
draws another slot and carries a texture laid by hand; a mirrored piece cut in the world; a mesh read back from a
viewer cache mesh file (tools/viewer/mesh.py write_glb) and from gen_mesh.read's form; the plane's spellings; the
picture. No game install is read."""
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kit  # noqa: E402

# a box's six faces as quads of corner numbers (corner k: x from bit 0, y from bit 1, z from bit 2), each listed so
# that the triangles (a, b, c), (a, c, d) face out under UE3's rule (cross(c - a, b - a) points out)
BOX_FACES = {'-x': (0, 2, 6, 4), '+x': (1, 5, 7, 3), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 1, 3, 2),
             '+z': (4, 6, 7, 5)}


def box(size=(100.0, 60.0, 40.0), top_slot=0, top_uv=False):
    """A closed box from the origin to `size`: its own corners for each face (so a face's UVs are its own), the top
    in `top_slot`; with `top_uv` the top's UV0 is (x / 100, y / 60), every other UV 0."""
    sx, sy, sz = size
    corners = [(sx * (k & 1), sy * (k >> 1 & 1), sz * (k >> 2 & 1)) for k in range(8)]
    pos, uv, tris, slots = [], [], [], []
    for name, quad in BOX_FACES.items():
        base = len(pos)
        for k in quad:
            pos.append(corners[k])
            uv.append((corners[k][0] / sx, corners[k][1] / sy) if top_uv and name == '+z' else (0.0, 0.0))
        tris += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
        slots += [top_slot if name == '+z' else 0] * 2
    return kit.Piece(pos, tris, slots, {0: 'Walls.Material', 1: 'Roof.Material'}, uv)


def tube(radius=50.0, height=100.0, sides=32):
    """An open cylinder about the z axis from 0 to `height`, its faces looking out."""
    pos, tris = [], []
    for k in range(sides):
        a = 2 * math.pi * k / sides
        pos += [(radius * math.cos(a), radius * math.sin(a), 0.0), (radius * math.cos(a), radius * math.sin(a), height)]
    for k in range(sides):
        b0, t0, b1, t1 = 2 * k, 2 * k + 1, 2 * ((k + 1) % sides), 2 * ((k + 1) % sides) + 1
        tris += [(b0, t0, t1), (b0, t1, b1)]
    return kit.Piece(pos, tris)


def signed_area(flat):
    pts = np.array(flat)
    return 0.5 * float(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]))


class FacesOut(unittest.TestCase):
    def test_the_made_up_meshes_face_out(self):
        for piece in (box(), tube()):
            pos, t = piece.positions, piece.triangles
            centre = pos.mean(axis=0)
            centre[2] = pos[:, 2].mean()
            face = np.cross(pos[t[:, 2]] - pos[t[:, 0]], pos[t[:, 1]] - pos[t[:, 0]])
            out = pos[t].mean(axis=1) - centre
            if len(t) > 12:
                out[:, 2] = 0       # (a tube's faces look out from its axis)
            self.assertTrue((np.einsum('ij,ij->i', face, out) > 0).all())


class BoxSections(unittest.TestCase):
    def test_a_box_cut_across_is_one_closed_rectangle(self):
        r = kit.section(box(), 'x=50')
        self.assertEqual(r['counts']['chains'], 1)
        c = r['chains'][0]
        self.assertTrue(c['closed'])
        self.assertTrue(c['consistent'])
        self.assertEqual(len(c['points']), 4)          # the faces' two triangles' cuts made one segment each
        self.assertAlmostEqual(c['length'], 200.0, places=6)
        self.assertEqual(sorted(map(tuple, c['flat'])), [(0, 0), (0, 40), (60, 0), (60, 40)])
        for p in c['points']:
            self.assertAlmostEqual(p[0], 50.0)
        # the inside on the left: counter-clockwise about the normal (+x), whose flat axes are (y, z)
        self.assertGreater(signed_area(c['flat']), 0)

    def test_a_box_outline_and_mid(self):
        r = kit.outline(box(), 20, frame='piece')
        c = r['chains'][0]
        self.assertEqual(r['plane']['label'], 'z=20')
        self.assertEqual(sorted(map(tuple, c['flat'])), [(0, 0), (0, 60), (100, 0), (100, 60)])
        self.assertAlmostEqual(c['length'], 320.0)
        self.assertGreater(signed_area(c['flat']), 0)
        self.assertEqual(kit.section(box(), 'y=mid')['plane']['label'], 'y=30')

    def test_a_plane_missing_the_piece_cuts_nothing(self):
        r = kit.section(box(), 'z=500')
        self.assertEqual(r['chains'], [])
        self.assertEqual(r['counts']['segments'], 0)

    def test_a_corner_barely_past_the_plane_leaves_no_speck(self):
        # a square pyramid whose apex stands a thousandth past the plane: its four cuts weld into one point
        pos = [(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0), (5, 5, 10)]
        tris = [(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)]
        r = kit.section(kit.Piece(pos, tris), 'z=9.999')
        self.assertEqual(r['chains'], [])
        self.assertEqual(r['counts']['segments'], 4)
        self.assertEqual(len(kit.section(kit.Piece(pos, tris), 'z=5')['chains']), 1)

    def test_triangles_in_the_plane_are_counted(self):
        r = kit.section(box(), 'z=40')
        self.assertEqual(r['counts']['inPlane'], 2)     # the top's two triangles

    def test_a_free_plane_through_a_corner_edge(self):
        # the plane x + y = 60 through the box's middle cuts a rectangle 60 * sqrt(2) by 40 at an eighth turn
        r = kit.section(box(), '30,30,0:1,1,0')
        c = r['chains'][0]
        self.assertTrue(c['closed'])
        self.assertAlmostEqual(c['length'], 2 * (60 * math.sqrt(2) + 40), places=2)
        self.assertGreater(signed_area(c['flat']), 0)


class Stretches(unittest.TestCase):
    def test_slots_and_the_texture_at_the_cut(self):
        r = kit.section(box(top_slot=1, top_uv=True), 'x=50')
        c = r['chains'][0]
        self.assertEqual(len(c['stretches']), 2)
        top = next(s for s in c['stretches'] if s['slot'] == 1)
        rest = next(s for s in c['stretches'] if s['slot'] == 0)
        self.assertEqual(top['material'], 'Roof.Material')
        self.assertAlmostEqual(top['length'], 60.0)
        self.assertAlmostEqual(rest['length'], 140.0)
        self.assertEqual(top['u'], [0.5, 0.5])
        self.assertEqual(top['v'], [0.0, 1.0])
        # the top runs from +y to -y (its face up, on its right, seen from +x): v from 1 to 0 over 60
        self.assertEqual(top['uvStart'], [0.5, 1.0])
        self.assertAlmostEqual(top['vPerUnit'], -1 / 60, places=6)
        # a closed chain starts where a stretch does, and the stretches cover it end to end
        self.assertEqual(c['stretches'][0]['segments'][0], 0)
        self.assertEqual(c['stretches'][-1]['segments'][1], len(c['segments']))

    def test_a_texture_jump_starts_a_stretch(self):
        piece = box(top_uv=True)            # the top in slot 0 like the rest, but its UVs jump at its edges
        c = kit.section(piece, 'x=50')['chains'][0]
        self.assertEqual(len(c['stretches']), 2)
        self.assertEqual({s['slot'] for s in c['stretches']}, {0})


class Tubes(unittest.TestCase):
    def test_a_tube_outline_is_one_round_loop(self):
        r = kit.outline(tube(), 50, frame='piece')
        c = r['chains'][0]
        self.assertTrue(c['closed'])
        self.assertEqual(len(c['points']), 32)
        radii = [math.hypot(x, y) for x, y in c['flat']]
        self.assertTrue(all(abs(v - 50) < 1e-3 for v in radii))      # (points are given to a thousandth)
        self.assertAlmostEqual(c['length'], 32 * 2 * 50 * math.sin(math.pi / 32), places=2)
        self.assertGreater(signed_area(c['flat']), 0)

    def test_a_tube_cut_along_its_axis_is_two_open_lines(self):
        r = kit.section(tube(), 'y=0.5')
        self.assertEqual(r['counts']['open'], 2)
        for c in r['chains']:
            self.assertFalse(c['closed'])
            self.assertEqual(len(c['points']), 2)
            self.assertAlmostEqual(c['length'], 100.0, places=6)

    def test_open_chains_are_joined_where_faces_disagree(self):
        piece = tube()
        t = piece.triangles.copy()
        t[:16] = t[:16][:, [0, 2, 1]]       # eight of the faces turned inside out
        flipped = kit.Piece(piece.positions, t)
        r = kit.outline(flipped, 50, frame='piece')
        self.assertEqual(r['counts']['chains'], 1)
        self.assertTrue(r['chains'][0]['closed'])
        self.assertFalse(r['chains'][0]['consistent'])
        self.assertEqual(r['counts']['inconsistent'], 1)


class Frames(unittest.TestCase):
    def test_a_mirrored_piece_cut_in_the_world(self):
        piece = box()
        piece.matrix = np.array([[-1, 0, 0, 500], [0, 1, 0, 20], [0, 0, 1, 64], [0, 0, 0, 1]], float)
        r = kit.section(piece, 'x=450', frame='world')
        c = r['chains'][0]
        self.assertTrue(c['closed'] and c['consistent'])
        self.assertEqual(sorted(map(tuple, c['flat'])), [(20, 64), (20, 104), (80, 64), (80, 104)])
        self.assertGreater(signed_area(c['flat']), 0)       # still counter-clockwise, the faces turned over
        for p in c['other']:
            self.assertAlmostEqual(p[0], 50.0)              # the same points in the piece's frame
        world = kit.outline(piece, 84)['chains'][0]
        self.assertEqual(sorted(map(tuple, world['flat'])), [(400, 20), (400, 80), (500, 20), (500, 80)])

    def test_a_turned_piece_in_the_world(self):
        piece = box()
        piece.matrix = np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)   # a quarter turn
        c = kit.section(piece, 'y=50', frame='world')['chains'][0]
        self.assertAlmostEqual(c['length'], 200.0)
        self.assertEqual(sorted({round(p[0]) for p in c['other']}), [50])


class Reading(unittest.TestCase):
    def test_a_cache_mesh_file_reads_back(self):
        import mesh as viewer_mesh          # (tools/viewer, which kit puts on the path)
        piece = box(top_slot=1, top_uv=True)
        order = np.argsort(piece.slots, kind='stable')
        tris = piece.triangles[order]
        sections, first = [], 0
        for slot in (0, 1):
            n = int((piece.slots == slot).sum())
            sections.append(dict(first=first, count=3 * n, slot=slot, fragments=[]))
            first += 3 * n
        pos = piece.positions[:, [0, 2, 1]]
        m = dict(positions=pos.ravel().tolist(), normals=[0.0, 1.0, 0.0] * len(pos), tangents=[1.0, 0, 0, 1] * len(pos),
                 uvs=[piece.uv0.ravel().tolist()], colors=[], indices=tris.ravel().tolist(), sections=sections)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'mesh-1.glb'
            viewer_mesh.write_glb(m, path)
            back = kit.piece_from_glb(path.read_bytes(), piece.materials)
        np.testing.assert_allclose(back.positions, piece.positions, atol=1e-5)
        self.assertEqual(sorted(back.slots.tolist()), sorted(piece.slots.tolist()))
        a = kit.section(back, 'x=50')['chains'][0]
        b = kit.section(piece, 'x=50')['chains'][0]
        self.assertEqual(a['length'], b['length'])
        self.assertEqual([s['slot'] for s in a['stretches']], [s['slot'] for s in b['stretches']])

    def test_gen_mesh_form_reads(self):
        piece = box(top_slot=1)
        order = np.argsort(piece.slots, kind='stable')
        tris = piece.triangles[order]
        lod = dict(positions=[tuple(p) for p in piece.positions], texcoords=2,
                   vertices=[(b'\0' * 4, b'\0' * 4, [tuple(uv), (0.0, 0.0)]) for uv in piece.uv0],
                   indices=(2, tris.ravel().tolist()),
                   sections=[dict(first=0, triangles=10, slot=0), dict(first=30, triangles=2, slot=1)])
        back = kit.piece_from_decoded(dict(lods=[lod]), {1: 'Roof'})
        self.assertEqual(back.slots.tolist(), [0] * 10 + [1] * 2)
        self.assertEqual(kit.section(back, 'x=50')['chains'][0]['length'], 200.0)
        self.assertEqual(back.material(1), 'Roof')


class Planes(unittest.TestCase):
    def test_spellings(self):
        point, normal, axes, label = kit.parse_plane('y=-12.5')
        self.assertEqual(label, 'y=-12.5')
        self.assertEqual(point.tolist(), [0, -12.5, 0])
        self.assertEqual(normal.tolist(), [0, 1, 0])
        self.assertEqual(axes.tolist(), [[1, 0, 0], [0, 0, 1]])
        point, normal, axes, _ = kit.parse_plane('1,2,3:0,0,2')
        self.assertEqual(normal.tolist(), [0, 0, 1])
        self.assertEqual(np.cross(axes[0], axes[1]).tolist(), [0, 0, 1])
        for bad in ('w=3', '1,2:0,0,1', '0,0,0:0,0,0', 'x=mid'):
            with self.assertRaises(ValueError):
                kit.parse_plane(bad)

    def test_free_axes_are_level_and_right_handed(self):
        n = np.array([1.0, 1.0, 0.5]) / np.linalg.norm([1.0, 1.0, 0.5])
        a, b = kit.flat_axes(n)
        self.assertAlmostEqual(a[2], 0.0)
        np.testing.assert_allclose(np.cross(a, b), n, atol=1e-12)


class Picture(unittest.TestCase):
    def test_a_picture_is_drawn(self):
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest('Pillow is not installed (tools/viewer/requirements.txt)')
        r = kit.section(box(top_slot=1, top_uv=True), 'x=50')
        with tempfile.TemporaryDirectory() as folder:
            path = kit.draw(r, Path(folder) / 'deeper' / 'cut.png', 'a box')
            self.assertGreater(Path(path).stat().st_size, 1000)
            empty = kit.draw(kit.section(box(), 'z=900'), Path(folder) / 'none.png')
            self.assertTrue(Path(empty).exists())

    def test_the_result_is_json(self):
        r = kit.section(tube(), 'x=0')
        self.assertEqual(json.loads(json.dumps(r))['counts'], r['counts'])


if __name__ == '__main__':
    unittest.main()
