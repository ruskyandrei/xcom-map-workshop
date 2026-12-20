"""Page corners, independent transforms and decoded DXT1 seams in both directions."""
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fixtures  # noqa: E402,F401
import baked_mips  # noqa: E402
import baked_pages  # noqa: E402
import baked_paint  # noqa: E402
import custom_materials  # noqa: E402
import dxt1  # noqa: E402
import gen_mesh  # noqa: E402
import ground  # noqa: E402
import looks  # noqa: E402
import material_bases  # noqa: E402
import surface_paint  # noqa: E402


def patch():
    shape = dict(shape='patch', free=1, x0=11.125, y0=-13.75, x1=1547.125, y1=1522.25, z0=-2, z1=4, seed=1,
                 look=looks.resolve('ground', dict(mesh=surface_paint.MESH, material=surface_paint.MATERIAL, measure=1)))
    s = dict(op='paint', layer='earth', shape='ellipse', size=[288, 200], strength=1, hardness=.5, turn=0,
             paths=[[[775, 750]]], seed=12, clip=dict(bounds=[11.125, -13.75, 1547.125, 1522.25]))
    shape['surfacePaint'] = surface_paint.record([s])
    spec = baked_paint.palette([dict(id='grass'), dict(id='earth', source=dict(asset='sand', revision=1),
                                mapping=dict(mode='size', u=-256, v=128, turn=90))])
    shape['surfacePaint']['surfaces'][0]['palette'] = spec
    return shape


class BakedPages(unittest.TestCase):
    def test_four_pages_and_original_corners(self):
        shape = patch()
        g = dict(kind='ground', version=5, ground=shape)
        forecast = baked_paint.forecast(shape['surfacePaint'], g)
        self.assertEqual(forecast, dict(vertices=32, triangles=16, pages=4, bytes=12*174776))
        self.assertTrue(custom_materials.wanted([dict(generated=g)]))
        self.assertEqual(len(custom_materials.donors([dict(generated=g)], 'Example')), 1)
        self.assertEqual(custom_materials.phys_donors([dict(generated=g)], 'Example'),
                         [dict(path=baked_paint.PHYS, map=material_bases.MAP)])
        built = ground.build(shape)
        plain = ground.build({k: v for k, v in shape.items() if k != 'surfacePaint'})
        self.assertEqual(built['solids'], plain['solids'])
        self.assertEqual(built['mesh']['kdop'], plain['mesh']['kdop'])
        self.assertEqual(built['lightmapRect'], plain['lightmapRect'])
        raw = gen_mesh.write(built['mesh'], 0)
        lod = gen_mesh.read_native(raw, 0, len(raw))['lods'][0]
        simple = plain['mesh']['lods'][0]
        self.assertEqual(lod['positions'][:20], simple['positions'])
        self.assertEqual(lod['indices'][1][:24], simple['indices'][1][6:])
        self.assertEqual([s['slot'] for s in lod['sections']], [0, 1, 2, 3, 4])
        for section in lod['sections'][1:]:
            at = section['first']
            uv = {lod['vertices'][i][2][0] for i in lod['indices'][1][at:at+6]}
            self.assertEqual(uv, {(u/512, v/512) for u in (8, 504) for v in (8, 504)})

    def test_wrong_target_missing_ref_and_cost_limit(self):
        shape = patch()
        for changes in (dict(shape='block'), dict(x1=16000)):
            with self.assertRaises(ValueError):
                ground.build(dict(shape, **changes))
        palette = shape['surfacePaint']['surfaces'][0]['palette']
        del palette['layers'][1]['source']['revision']
        with self.assertRaises(ValueError):
            ground.build(shape)

    def test_budget_counts_local_overlaps_not_distant_strokes(self):
        shape = patch()
        stroke = shape['surfacePaint']['surfaces'][0]['strokes'][0]
        shape['surfacePaint']['surfaces'][0]['strokes'] = [stroke] * 180
        with self.assertRaisesRegex(ValueError, 'overlap'):
            ground.build(shape)
        stroke['paths'] = [[[180, 180]]]
        self.assertEqual(ground.build(shape)['counts']['vertices'], 32)

    def test_wrap_signed_turn_and_four_way_overlap(self):
        shape = patch()
        def source(layer):
            earth = layer['id'] == 'earth'
            return dict(Diffuse=np.full((2, 2, 3), float(earth)),
                        Normal=np.array([[[1., .5, .5]]]) if earth else np.array([[[.5, .5, 1.]]]),
                        Spc_Ems_Mpc_Opc=np.full((1, 1, 3), .2))

        fields = baked_pages.render(shape, source)
        for role in baked_pages.ROLES:
            a, b, c, d = [f[role] for f in fields]
            np.testing.assert_array_equal(a[:, -16:], b[:, :16])
            np.testing.assert_array_equal(c[:, -16:], d[:, :16])
            np.testing.assert_array_equal(a[-16:], c[:16])
            np.testing.assert_array_equal(b[-16:], d[:16])
        np.testing.assert_allclose(fields[0]['Normal'][503, 503], [.5, 0., .5], atol=1.e-6)
        np.testing.assert_allclose(fields[0]['Normal'][8, 8], [.5, .5, 1.])

    def test_streamed_mips_match_whole_grid_at_every_level(self):
        rng = np.random.default_rng(718)
        fields = [dict(Diffuse=rng.random((128, 128, 3), dtype=np.float32)) for _ in range(6)]
        expected = baked_mips.encode('Diffuse', [f['Diffuse'] for f in fields], 3, 2)
        streamed = baked_mips.stream(iter(fields), ('Diffuse',), 3, 2)
        self.assertEqual([f['Diffuse'] for f in streamed], expected)

    def test_compressed_edges_and_four_way_wrap(self):
        rng = np.random.default_rng(443)
        levels = baked_mips.encode('Diffuse', [rng.random((512, 512, 3)) for _ in range(4)], 2, 2)
        self.assertEqual(len(levels), 4)
        self.assertEqual(len(levels[0]), 10)
        for k in range(10):
            n = 512 >> k
            def decode(chain):
                w, h, data = chain[k]
                return dxt1.blocks_image(dxt1.decode_blocks(data).reshape(h//4, w//4, 16, 3))[:n, :n]
            images = list(map(decode, levels))
            for i, j in [(0, 1), (2, 3), (0, 2), (1, 3)]:
                a, b = images[i], images[j]
                if j-i == 2:
                    a, b = a.transpose(1, 0, 2), b.transpose(1, 0, 2)
                border = max(1, n//32)
                np.testing.assert_array_equal(a[:, -border:], b[:, :border])
                if n < 32:
                    np.testing.assert_array_equal(a[:, 0], b[:, -1])
