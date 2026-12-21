"""Sparse texture paint, unchanged terrain and normal-only sharing."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fixtures  # noqa: E402,F401
import baked_mips  # noqa: E402
import baked_paint  # noqa: E402
import baked_writer  # noqa: E402
import dxt1  # noqa: E402
import gen_mesh  # noqa: E402
import ground  # noqa: E402
import paint_layout  # noqa: E402
import paint_reuse  # noqa: E402
import test_texture_ground as samples  # noqa: E402


def scene():
    mapping = dict(surfaces=dict(top=dict(mode='size', u=288, v=168, turn=25, flipU=True)))
    g, paint = samples.example(1536, 768, mapping=mapping, materials=dict(top=dict(material=samples.SAND)))
    surface = paint['surfaces'][0]
    brush = dict(surface['strokes'][0], paths=[[[82, 90]]], size=[58, 61])
    surface['strokes'] = [brush]
    return dict(g['ground'], surfacePaint=paint)


class Reuse(unittest.TestCase):
    def test_optional_paint_limit_keeps_exact_linked_mips_and_distinct_keys(self):
        from custom_materials import CustomMaterials
        levels = [(n, n, bytes([i, 3, 4, 5, 1, 2, 3, 4]) * max(1, n*n//16))
                  for i, n in enumerate((512, 256, 128, 64, 32, 16, 8, 4, 2, 1))]

        def packed(custom):
            rows = [dict(Diffuse=levels, Normal=levels[2:]), None]
            first, second = baked_writer._maps(custom, None, None, rows)
            self.assertIsNone(second)
            return first
        default = packed(CustomMaterials(None))
        limit = packed(CustomMaterials(None, paint256=True))
        self.assertEqual(default['Diffuse']['mips'], levels)
        self.assertEqual(limit['Diffuse']['mips'], levels[1:])
        self.assertNotEqual(limit['Diffuse']['key'], default['Diffuse']['key'])
        self.assertEqual(limit['Normal'], default['Normal'])
        self.assertEqual(packed(CustomMaterials(None)), default)

    def test_only_a_solid_across_all_mips_reuses_the_minimum_size(self):
        block = bytes.fromhex('1234567855555555')
        mips = [(n, n, block * (n*n//16)) for n in (128, 64, 32, 16, 8, 4)]
        self.assertEqual(baked_writer._compact(mips), mips[1:])
        mips[-1] = (4, 4, b'x' * 8)
        self.assertEqual(baked_writer._compact(mips), mips)
        patterned = [(w, h, data.replace(block, b'x' * 8)) for w, h, data in mips]
        self.assertEqual(baked_writer._compact(patterned), patterned)

    def test_binding_uses_resolved_recipe_and_reuses_the_real_base_export(self):
        from custom_materials import CustomMaterials
        shape = scene()
        authored = dict(shape, look={k: v for k, v in shape['look'].items() if k != 'recipe'})
        custom = CustomMaterials(None)
        original = dict(samples.SAND, export=17)
        item = dict(materialSlots=[dict(slot=0, material=original)], resolved=dict(ground=shape))
        custom.paint_pages[paint_layout.shape_key(shape)] = [], [None]
        with patch('material_source.find', return_value=1), patch('material_recipe.master_facts'), \
                patch('baked_writer._maps', side_effect=AssertionError('unexpected rerender')):
            self.assertEqual(baked_writer.bind(custom, None, None, None, 0, item, authored), 0)
        self.assertEqual(item['materialSlots'][-1], dict(slot=baked_paint.first_slot(shape), material=original))

    def test_large_patch_streams_and_keeps_only_the_painted_page(self):
        shape = scene()
        shape['x1'] = 5 * 768.
        sections, maps = paint_reuse.plan(shape, samples.pictures, None)
        self.assertEqual(len(maps), 2)
        self.assertEqual(maps[0]['Diffuse'][0][0], 512)
        self.assertIsNone(maps[1])
        self.assertEqual(len(sections[1]), 4)

    def test_single_dab_keeps_original_tiling_and_collision(self):
        shape = scene()
        sections, maps = paint_reuse.plan(shape, samples.pictures, None)
        self.assertEqual(len(maps), 2)
        self.assertEqual(maps[0]['Diffuse'][0][:2], (128, 128))
        self.assertIsNone(maps[-1])
        self.assertEqual(sections[0], [(0., 0., 192., 192.)])
        self.assertEqual(sum((u-x)*(v-y) for rs in sections for x,y,u,v in rs), 1536*768)
        layout = [(rs, pixels is None) for rs,pixels in zip(sections, maps)]
        fresh = ground.build(shape, paint_sections=layout)
        plain = ground.build({k:v for k,v in shape.items() if k != 'surfacePaint'})
        self.assertEqual(fresh['solids'], plain['solids'])
        self.assertEqual(fresh['lightmapRect'], plain['lightmapRect'])
        self.assertEqual(fresh['mesh']['kdop'], plain['mesh']['kdop'])
        data = gen_mesh.write(fresh['mesh'], 0)
        lod = gen_mesh.read_native(data, 0, len(data))['lods'][0]
        self.assertEqual(lod['sections'][-1]['triangles'], 62)
        direct = plain['mesh']['lods'][0]['vertices']
        for i in range(1,4):
            self.assertEqual(lod['positions'][i], plain['mesh']['lods'][0]['positions'][i])
            np.testing.assert_allclose(lod['vertices'][i][2], direct[i][2], atol=.01)
            self.assertEqual(lod['vertices'][i][:2], direct[i][:2])

    def test_erase_all_does_not_fail_on_broad_clip_or_empty_grid(self):
        shape = scene()
        s = shape['surfacePaint']['surfaces'][0]
        erase = dict(s['strokes'][0], op='erase', size=[256,256])
        del erase['layer']
        s['strokes'].append(erase)
        sections, maps = paint_reuse.plan(shape, samples.pictures, None)
        self.assertEqual(maps, [None])
        self.assertEqual(len(sections[0]), 2)

    def test_keep_gutters_edges_and_full_budget(self):
        coverage = np.zeros((512,512), bool)
        coverage[130,130] = True
        n, used = paint_reuse._cuts(coverage, 48)
        self.assertEqual((n, sum(used)), (4, 4))
        coverage[125:387,125:387] = True
        self.assertEqual(paint_reuse._cuts(coverage, 0), (1,[True]))
        top = np.arange(512*512).reshape(512,512)
        a,b,c,d = list(paint_reuse._children([[{'pixels':top}]],2))
        np.testing.assert_array_equal(a['pixels'][:,-8:], b['pixels'][:,:8])
        np.testing.assert_array_equal(a['pixels'][-8:,:], c['pixels'][:8,:])
        np.testing.assert_array_equal(d['pixels'][4:-4,4:-4], top[256:504,256:504])

    def test_stroke_crossing_parent_boundary_has_matching_compressed_taps(self):
        shape = scene()
        stroke = shape['surfacePaint']['surfaces'][0]['strokes'][0]
        stroke.update(paths=[[[768,90]]], size=[60,98], hardness=.56)

        def source(layer):
            rng = np.random.default_rng(821 if layer['id'] == 'base' else 575)
            return dict(samples.pictures(layer), Diffuse=rng.random((192,192,3), dtype=np.float32))

        _, pages = paint_reuse.plan(shape, source, None)
        left, right, clean = pages
        self.assertIsNone(clean)
        for i, (a, b) in enumerate(zip(left['Diffuse'], right['Diffuse'])):
            n = 128 >> i

            def decode(mip):
                w, h, data = mip
                return dxt1.blocks_image(dxt1.decode_blocks(data).reshape(h//4, w//4, 16, 3))[:n, :n]

            width = max(1, n//32)
            np.testing.assert_array_equal(decode(a)[:, -width:], decode(b)[:, :width])
            if n < 32:
                np.testing.assert_array_equal(decode(a)[:, 0], decode(b)[:, -1])

    def test_non_picture_bases_and_glow_keep_the_previous_bake(self):
        g, paint = samples.example()
        self.assertIsNone(baked_writer.prepare(None, None, {}, dict(g['ground'],surfacePaint=paint)))
        with patch('custom_materials.CustomMaterials._material', return_value=dict(
                record={'pictures':{'glow':'glow.png'}},files={})):
            from custom_materials import CustomMaterials
            self.assertIsNone(baked_writer.prepare(CustomMaterials(None),None,
                              dict(materialSlots=[dict(material=samples.SAND)]),scene()))

    def test_repeated_normals_share_fitted_mips_across_different_colours(self):
        rng = np.random.default_rng(927)
        flat = np.tile(np.array([.5,.5,1.],np.float32),(128,128,1))
        first = flat.copy()
        first[5:-5,5:-5,0] += .08
        fields = []
        for i in range(4):
            normal = first.copy() if i in (0,2) else flat.copy()
            if i == 1:
                normal[6:-5,5:-5,1] -= .3
            fields.append(dict(Diffuse=rng.random(flat.shape,dtype=np.float32), Normal=normal))
        # At low resolution, fitting each border independently used to prevent sharing.
        old = baked_mips.encode('Normal',[f['Normal'] for f in fields],4,1)
        self.assertTrue(old[0] != old[2])
        pages = baked_mips.stream(iter(fields), ('Diffuse','Normal'),4,1)
        self.assertTrue(pages[0]['Normal'] == pages[2]['Normal'])
        self.assertTrue(pages[0]['Normal'] != pages[1]['Normal'])
        self.assertTrue(pages[0]['Diffuse'] != pages[2]['Diffuse'])
        for i in range(3):
            for a,b in zip(pages[i]['Normal'],pages[i+1]['Normal']):
                def decoded(mip):
                    w,h,data = mip
                    return dxt1.blocks_image(dxt1.decode_blocks(data).reshape(h//4,w//4,16,3))
                n = max(1,a[0]//32)
                np.testing.assert_array_equal(decoded(a)[:,-n:],decoded(b)[:,:n])
