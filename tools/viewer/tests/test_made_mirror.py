"""A made piece mirrored in its numbers (tools/viewer/web/made_mirror.js; the size tool plan, stage M), against the
generators: for each case of made_mirror_cases.json, the old and the new numbers' meshes built as the editor's server
builds them (generated.py: a wall or slab cut into the pieces the Build makes), and the new mesh, moved by the case's
shift (turned a half turn about its own Z first where `halfTurn`), checked to be the old one mirrored on the case's
axis, slot by slot: each slot's box, its triangles' area and their outward area (the area-weighted normals summed).

Left out: a wall's faces inside its fragments (its look's interior slot), the break pattern its seed makes not being
mirrored; a ground box's outward area on Z (the generators draw no bottom, so the new box's top is drawn where the
mirror image's bottom is undrawn). A case marked `shapeOnly` compares its slots as one (a wall whose faces change places
draws its ends and its gaps' sides in the materials of the side its face A shows). made_mirror_test.mjs checks that the
page gives these numbers."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import generated  # noqa: E402

CASES = json.loads((HERE / 'made_mirror_cases.json').read_text(encoding='utf-8'))['cases']
KEY = {'fracWall': 'wall', 'fracSlab': 'slab', 'ground': 'ground'}


def built(kind, numbers):
    """A mesh request's numbers as the server reads them, its donor look's recipe put in."""
    text, key = json.dumps(numbers), KEY[kind]
    if generated.free_text(text):
        n = generated.free_numbers(key, text)
    else:
        n = {'wall': generated.wall_numbers, 'slab': generated.slab_numbers, 'ground': generated.ground_numbers}[key](text)
    return generated.with_recipe(key, n)[0]


def mesh_of(kind, numbers):
    """(the mesh the server draws for the numbers, in the page's axes, its slot of faces inside fragments or None)."""
    n = built(kind, numbers)
    if kind == 'fracWall':
        cut = generated.made_split.wall_pieces(n, generated.wall_look_storeys, generated.wall_heights, ends=True)
        cut = [(0.0, 0.0, 0.0, n)] if len(cut) == 1 else [(n['x0'] + dx, 0.0, dz, p) for dx, dz, p in cut]
        parts = [(generated.viewer_mesh(generated.frac_wall.build(p)), (dx, dy, dz)) for dx, dy, dz, p in cut]
        return generated.joined(parts), generated.frac_wall.look_of(n)['slots']['interior']
    if kind == 'fracSlab':
        cut = generated.made_split.slab_pieces(n)
        cut = [(0.0, 0.0, 0.0, n)] if len(cut) == 1 else [(n['x0'] + dx, n['y0'] + dy, 0.0, p) for dx, dy, p in cut]
        return generated.joined([(generated.viewer_mesh(generated.frac_slab.build(p)), (dx, dy, dz)) for dx, dy, dz, p in cut]), None
    return generated.viewer_mesh(generated.ground_shapes.build(n)), None


def slots_of(mesh, place, mirrored, skip, one):
    """{slot: [box (x0, x1, y0, y1, z0, z1), area, outward area (x, y, z)]} of the mesh's points placed by `place`
    (game axes); `mirrored`: `place` is a mirror, which turns each triangle's winding over; `skip` a slot left out;
    `one`: every slot as one."""
    p = mesh['positions']
    pts = [place((p[i], p[i + 2], p[i + 1])) for i in range(0, len(p), 3)]
    out = {}
    for s in mesh['sections']:
        if s['slot'] == skip:
            continue
        idx = mesh['indices'][s['first']:s['first'] + s['count']]
        rec = out.setdefault('all' if one else s['slot'], [None, 0.0, [0.0, 0.0, 0.0]])
        for t in range(0, len(idx), 3):
            a, b, c = (pts[i] for i in idx[t:t + 3])
            u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            if mirrored:
                n = [-x for x in n]
            area = sum(x * x for x in n) ** 0.5 / 2
            if area <= 0.0:
                continue        # (an empty slot's triangle of no area, viewer_mesh's)
            rec[1] += area
            rec[2] = [rec[2][k] + n[k] / 2 for k in range(3)]
            for q in (a, b, c):
                rec[0] = list(q) * 2 if rec[0] is None else [min(rec[0][k], q[k]) if k < 3 else max(rec[0][k], q[k - 3]) for k in range(6)]
    # (as x0, x1, y0, y1, z0, z1)
    return {k: [None if r[0] is None else [r[0][0], r[0][3], r[0][1], r[0][4], r[0][2], r[0][5]], r[1], r[2]] for k, r in out.items()}


class MirroredNumbers(unittest.TestCase):
    def test_cases(self):
        self.assertGreaterEqual(len(CASES), 20)
        for case in CASES:
            with self.subTest(case['name']):
                axis, m = case['axis'], case['mirrored']
                shift, half = m['shift'], m.get('halfTurn', False)
                old_mesh, inside = mesh_of(case['generated']['kind'], case['requests']['before'])
                new_mesh, _ = mesh_of(case['generated']['kind'], case['requests']['after'])
                one = case.get('shapeOnly', False)
                old = slots_of(old_mesh, lambda q: tuple(-v if k == axis else v for k, v in enumerate(q)), True, inside, one)
                new = slots_of(new_mesh, lambda q: tuple((-q[k] if half and k < 2 else q[k]) + shift[k] for k in range(3)),
                               False, inside, one)
                self.assertEqual(sorted(new, key=str), sorted(old, key=str), 'its slots')
                for slot in old:
                    (bo, ao, no), (bn, an, nn) = old[slot], new[slot]
                    if bo is None:
                        self.assertIsNone(bn, 'slot %s: drawn in the new mesh alone' % slot)
                        continue
                    tol = 1e-3 + 1e-7 * ao
                    for k in range(6):
                        self.assertAlmostEqual(bn[k], bo[k], delta=1e-3, msg='slot %s: its box %s, mirrored %s' % (slot, bn, bo))
                    self.assertAlmostEqual(an, ao, delta=tol, msg='slot %s: its area' % slot)
                    if not (case['generated']['kind'] == 'ground' and axis == 2):
                        for k in range(3):
                            self.assertAlmostEqual(nn[k], no[k], delta=tol, msg='slot %s: its outward area %s, mirrored %s' % (slot, nn, no))


MODELS = json.loads((HERE / 'made_mirror_cases.json').read_text(encoding='utf-8'))['models']


class MirroredModels(unittest.TestCase):
    """A placed model mirrored in its numbers (one factor of its signed scale turned, made_models.js mirroredModel):
    the Build's triangles at the new scale (asset_page.page_arrays, made_model.placed's twin) are those at the old one
    mirrored on the case's axis, each triangle's second and third corners changing places as a mirror turns its winding,
    so its front stays outward."""

    def test_cases(self):
        import asset_page
        from test_asset_page import case_geometry
        self.assertGreaterEqual(len(MODELS), 4)
        geo = case_geometry()
        for case in MODELS:
            with self.subTest(case['name']):
                axis = case['axis']
                scale = lambda g: g.get('scale', [1, 1, 1])
                old = asset_page.page_arrays(geo, scale(case['generated']))
                new = asset_page.page_arrays(geo, scale(case['mirrored']['generated']))
                self.assertEqual(case['mirrored']['shift'], [0, 0, 0])
                view = [0, 2, 1][axis]      # (the page's axes: the game's x, z, y)
                for key, width in (('positions', 3), ('normals', 3)):
                    a, b = old[key], new[key]
                    self.assertEqual(len(a), len(b))
                    for t in range(len(a) // (3 * width)):
                        corners = [a[(3 * t + k) * width:(3 * t + k + 1) * width] for k in (0, 2, 1)]
                        want = [[-v if j == view else v for j, v in enumerate(c)] for c in corners]
                        got = [b[(3 * t + k) * width:(3 * t + k + 1) * width] for k in range(3)]
                        for w, g in zip(want, got):
                            for j in range(3):
                                self.assertAlmostEqual(g[j], w[j], delta=1e-6, msg='%s %d' % (key, t))


if __name__ == '__main__':
    unittest.main()
