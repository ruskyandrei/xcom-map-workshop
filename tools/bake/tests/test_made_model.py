"""A placed model's meshes (made_model.py; the asset library plan, 6.2 to 6.5, 7.2): the placement's signed scale baked
into positions, normals and winding, a chart an island of its unwrap, a hull round each part, cuts by the real limits,
and one variant a distinct geometry. Moved from the proof's test_model_import.py (the 'mesh' part's tests) onto the
model kind; the reader's own (a box's triangles, a node's move, the game's frame, a file that is no .glb) are
test_model_file.py's."""
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import asset_model  # noqa: E402
import made_model  # noqa: E402
import shared_fixtures as sf  # noqa: E402

RECORD = dict(size=1.0, pivot=[0, 0, 0])
DIGEST = 'a' * 64


def geo(**kw):
    return asset_model.geometry(RECORD, sf.box_model(**kw))


def key(scale, mode='hulls', density=0.2, digest=DIGEST):
    return made_model.variant_key(digest, scale, mode, density)


class Placed(unittest.TestCase):
    def test_a_mirror_keeps_every_triangle_facing_its_normals(self):
        g = geo()
        for scale in ([1, 1, 1], [-1, 1, 1], [1, -2, 1], [-1, -1, -1], [0.5, 3, -0.25]):
            p = made_model.placed(g, scale)
            n = np.cross(p['positions'][:, 1] - p['positions'][:, 0], p['positions'][:, 2] - p['positions'][:, 0])
            self.assertTrue((np.einsum('ij,ij->i', n, p['normals'].sum(1)) > 0).all(), scale)
            self.assertTrue(np.allclose(np.linalg.norm(p['normals'], axis=2), 1.0))

    def test_its_scale_sizes_it_and_the_engine_is_left_none(self):
        g = geo()
        lo, hi = made_model.layout(g, [2, -1, 0.5], 0.2, key([2, -1, 0.5]))['box']
        self.assertAlmostEqual(hi[0] - lo[0], 256.0, places=3)
        self.assertAlmostEqual(hi[1] - lo[1], 256.0, places=3)
        self.assertAlmostEqual(hi[2] - lo[2], 32.0, places=3)
        self.assertLess(lo[1], 0)       # (mirrored across y: it stands on the other side of its pivot)

    def test_a_chart_an_island_and_one_mesh_while_it_fits(self):
        g = geo()
        lay = made_model.layout(g, [1, 1, 1], 0.2, key([1, 1, 1]))
        self.assertEqual(lay['cuts'], [(0, 12)])
        self.assertEqual(lay['counts']['charts'], 6)
        out = made_model.build(g, [1, 1, 1], 0.2, 'hulls', None, None, key([1, 1, 1]))
        self.assertEqual(out['counts']['triangles'], 12)
        self.assertEqual(out['slots'], 1)
        self.assertLessEqual(max(out['lightmapRect']), made_model.MAX_TEXELS)

    def test_its_collision_is_its_modes_a_hull_round_each_part_filled_boxes_or_none(self):
        g = geo()
        solids, notes = made_model.solids(g, [1, 1, 1], 'hulls')
        self.assertEqual(len(solids), 1)
        (lo, hi, _) = solids[0]['ElemBox']
        self.assertEqual([round(v) for v in lo + hi], [0, 0, 0, 128, 256, 64])
        self.assertEqual(made_model.solids(g, [1, 1, 1], 'none'), ([], []))
        solids, notes = made_model.solids(g, [1, 1, 1], 'boxes')
        self.assertEqual([[round(v) for v in s[0] + s[1]] for s in solids], [[0, 0, 0, 128, 256, 64]])
        self.assertEqual(notes, [])

    def test_cuts_follow_the_real_limits_not_a_target(self):
        g = geo()
        # (a lightmap density that needs more than 1,022 texels a side for the whole: cut, each part under the limit)
        lay = made_model.layout(g, [15, 15, 15], 0.2, key([15, 15, 15]))
        self.assertGreater(len(lay['cuts']), 1)
        self.assertTrue(all(max(r) <= made_model.MAX_TEXELS for r in lay['rects']))
        self.assertEqual(lay['cuts'][0][0], 0)
        self.assertEqual(lay['cuts'][-1][1], 12)
        with self.assertRaises(made_model.ModelBuildError) as refused:
            made_model.layout(g, [100, 100, 100], 4.0, key([100, 100, 100], density=4.0))
        self.assertEqual(refused.exception.code, 'model-lightmap')

    def test_each_mesh_names_the_light_layout_it_was_built_with(self):
        """Stage L3a: a mesh's `light` (its light key, layout digest, rectangle and triangles) is the identity its baked
        light is bound by on the page. Two placements of one variant share it; a size, a mirror, another density or
        another content is another key; a model cut into meshes has a layout of its own for each; cut_light gives the
        coordinates build writes, which the digest reads as the mesh stores them."""
        g = geo()
        one = made_model.build(g, [1, 1, 1], 0.2, 'hulls', None, None, key([1, 1, 1]))['light']
        again = made_model.build(g, [1.0, 1.0, 1.0], 0.2, 'hulls', None, None, key([1.0, 1.0, 1.0]))['light']
        self.assertEqual(one, again)
        self.assertEqual((one['rect'], one['triangles']), ([36, 180], 12))
        self.assertEqual(one['key'], made_model.light_key(key([1, 1, 1])))
        others = [made_model.build(g, s, d, 'hulls', None, None, key(s, density=d, digest=dg))['light']
                  for s, d, dg in (([-1, 1, 1], 0.2, DIGEST), ([1.5, 1.5, 1.5], 0.2, DIGEST), ([1, 1, 1], 0.4, DIGEST),
                                   ([1, 1, 1], 0.2, 'b' * 64))]
        self.assertEqual(len({o['key'] for o in [one] + others}), 5)
        # (a mirror lays the same charts out again with its corners turned round: another layout too)
        self.assertNotEqual(others[0]['layout'], one['layout'])
        self.assertNotEqual(made_model.light_key(key([1, 1, 1]), 'split'), one['key'])
        # cut: a layout and a rectangle for each mesh, the triangles shared out between them
        big = key([15, 15, 15])
        lay = made_model.layout(g, [15, 15, 15], 0.2, big)
        n = len(lay['cuts'])
        parts = [made_model.build(g, [15, 15, 15], 0.2, 'hulls', None, (k, n), big)['light'] for k in range(n)]
        self.assertGreater(n, 1)
        self.assertEqual(len({p['layout'] for p in parts}), n)
        self.assertEqual({p['key'] for p in parts}, {made_model.light_key(big)})
        self.assertEqual(sum(p['triangles'] for p in parts), 12)
        for k, p in enumerate(parts):
            c = made_model.cut_light(lay, k, 0.2)
            self.assertEqual(list(c['rect']), p['rect'])
            self.assertEqual(made_model.light_digest(c['tris'], c['lm']), p['layout'])
            self.assertTrue(((c['lm'] >= 0) & (c['lm'] <= 1)).all())
        # (the digest reads what the mesh stores: half floats)
        c = made_model.cut_light(lay, 0, 0.2)
        self.assertEqual(made_model.light_digest(c['tris'], c['lm'].astype(np.float16)), parts[0]['layout'])
        self.assertNotEqual(made_model.light_digest(c['tris'], c['lm'] + 1e-2), parts[0]['layout'])

    def test_a_cut_models_solids_are_each_in_one_cut_and_inside_its_bounds(self):
        """F-580, F-694: a model made as several meshes gives every collision solid to exactly one of them (together
        the whole model's), and each mesh's bounds hold its own solids, since the game finds a piece's collision by its
        mesh's bounds: a solid given by its middle to one cut may reach past that cut's triangles."""
        import gen_mesh
        # (a box large enough to be cut: its one hull given to the cut that holds its middle, reaching past it)
        g = geo()
        scale, mode = [15, 15, 15], 'hulls'
        k = key(scale, mode, 0.2)
        lay = made_model.layout(g, scale, 0.2, k)
        n = len(lay['cuts'])
        self.assertGreater(n, 1)
        whole, _ = made_model.solids(g, scale, mode)
        parts = [made_model.build(g, scale, 0.2, mode, None, (c, n), k) for c in range(n)]
        # (a cut whose triangles end short of a solid it was given: its bounds grow to hold the solid)
        short = dict(mesh=dict(bounds=gen_mesh.bounds_of([(0, 0, 0), (10, 10, 10)]),
                               lods=[dict(positions=[(0, 0, 0), (10, 10, 10)])]),
                     solids=[([0.0, 0.0, 0.0], [10.0, 23.0, 12.0])])
        grown = made_model.holding(short)['mesh']['bounds']
        self.assertEqual([round(v, 3) for v in grown[:6]], [5.0, 11.5, 6.0, 5.0, 11.5, 6.0])
        given = [s for p in parts for s in p['solids']]
        self.assertEqual(len(given), len(whole))
        self.assertEqual(sorted(map(repr, given)), sorted(map(repr, whole)))
        for p in parts:
            c, h = p['mesh']['bounds'][:3], p['mesh']['bounds'][3:6]
            for pt in made_model.solid_points(p['solids']):
                self.assertTrue(all(c[a] - h[a] - 1e-3 <= pt[a] <= c[a] + h[a] + 1e-3 for a in range(3)), pt)
            # (and still every vertex of its own triangles)
            for pt in p['mesh']['lods'][0]['positions']:
                self.assertTrue(all(c[a] - h[a] - 1e-3 <= pt[a] <= c[a] + h[a] + 1e-3 for a in range(3)))
        # (a mesh whose solids lie inside its triangles keeps the bounds of its triangles)
        one = made_model.build(g, [1, 1, 1], 0.2, 'hulls', None, None, key([1, 1, 1]))
        self.assertEqual(one['mesh']['bounds'], gen_mesh.bounds_of([tuple(v) for v in one['mesh']['lods'][0]['positions']]))

    def test_one_variant_a_distinct_geometry(self):
        self.assertEqual(key([1, 1, 1]), key([1.0, 1.0, 1.0]))
        self.assertNotEqual(key([1, 1, 1]), key([-1, 1, 1]))
        self.assertNotEqual(key([1, 1, 1]), key([1, 1, 1], mode='none'))
        self.assertNotEqual(key([1, 1, 1]), key([1, 1, 1], digest='b' * 64))
        a, b = made_model.mesh_name('crate', key([1, 1, 1])), made_model.mesh_name('crate', key([1, 1, 1], digest='b' * 64))
        self.assertNotEqual(a.lower(), b.lower())
        self.assertTrue(made_model.mesh_name('x' * 80, key([1, 1, 1]), (2, 3)).endswith('_3of3'))
        self.assertLessEqual(len(made_model.mesh_name('x' * 80, key([1, 1, 1]), (2, 3))), 64)


if __name__ == '__main__':
    unittest.main()
