"""Independent brush materials on ground, including the large asphalt and sloping cases."""
import copy
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fixtures  # noqa: E402
import baked_pages  # noqa: E402
import baked_paint  # noqa: E402
import gen_mesh  # noqa: E402
import ground  # noqa: E402
import looks  # noqa: E402
import paint_field  # noqa: E402
import surface_paint  # noqa: E402


ASPHALT = dict(mesh='Commercial_SnapOn.Meshes.CSO_RoofPlane_16x16',
               material='Asphault.Materials.AsphaltA', measure=1)
SAND = dict(asset='sand', revision=4)
WOOD = dict(game='TexLibrary_Floor.Materials.FloorWoodDComRest')


def example(width=4350.67, depth=5102.26, **settings):
    shape = dict(free=1, shape='patch', x0=0., y0=0., x1=width, y1=depth, z0=-8., z1=0.,
                 look=looks.resolve('ground', ASPHALT))
    shape.update(settings)
    g = dict(kind='ground', version=5, ground=shape)
    base = baked_paint.base_source(g)
    layers = [dict(id='base', source=base), dict(id='paint1', source=SAND),
              dict(id='paint2', source=WOOD, mapping=dict(mode='size', u=-260, v=96, turn=30))]
    s = dict(op='paint', layer='paint1', shape='ellipse', size=[288, 288], strength=1, hardness=1, turn=0,
             paths=[[[200, 210], [405, 210]]], seed=12, clip=dict(bounds=baked_paint.texture_bounds(g)))
    t = dict(s, layer='paint2', shape='rectangle', size=[120, 120], paths=[[[400, 210]]], strength=.5)
    paint = surface_paint.record([s, t])
    paint['surfaces'][0]['palette'] = baked_paint.texture_palette(base, layers)
    return g, paint


def pictures(layer):
    channel = {'base': 0, 'paint1': 1, 'paint2': 2}[layer['id']]
    return dict(Diffuse=np.eye(3)[channel].reshape(1, 1, 3), Normal=np.array([[[.5, .5, 1.]]]),
                Spc_Ems_Mpc_Opc=np.array([[[.3, 0., 0.]]]))


class TextureGround(unittest.TestCase):
    def test_large_asphalt_slots_uv1_collision_and_one_actor(self):
        g, paint = example()
        counts = baked_paint.forecast(paint, g)
        self.assertEqual(counts, dict(vertices=184, triangles=92, pages=42, bytes=126*baked_paint.BYTES))
        shape = g['ground']
        painted = dict(shape, surfacePaint=paint)
        active = baked_paint.active_pages(shape, paint)
        self.assertEqual([page['slot'] for page, local in active if local], [1])
        self.assertEqual(baked_paint._grid(dict(g, ground=painted)), (6, 7))
        built = ground.build(painted)
        plain = ground.build(shape)
        self.assertEqual(built['solids'], plain['solids'])
        self.assertEqual(built['mesh']['kdop'], plain['mesh']['kdop'])
        self.assertEqual(built['lightmapRect'], plain['lightmapRect'])
        raw = gen_mesh.write(built['mesh'], 0)
        lod = gen_mesh.read_native(raw, 0, len(raw))['lods'][0]
        self.assertEqual([s['slot'] for s in lod['sections']], list(range(43)))
        self.assertEqual(lod['indices'][1][:24], plain['mesh']['lods'][0]['indices'][1][6:])
        np.testing.assert_allclose(lod['positions'][:20], plain['mesh']['lods'][0]['positions'])

    def test_every_ground_look_keeps_its_sides_and_slot_numbers(self):
        g, paint = example(750, 600)
        for row in looks.catalogue('ground')[0]['looks']:
            with self.subTest(mesh=row['mesh'], material=row['material']):
                look = looks.resolve('ground', dict(mesh=row['mesh'], material=row['material'], measure=1))
                shape = dict(g['ground'], look=look, shape='block')
                palette = paint['surfaces'][0]['palette']
                palette['material'] = palette['layers'][0]['source'] = dict(game=row['material'])
                surface_paint.validate(paint, dict(g, ground=shape))
                built = ground.build(dict(shape, surfacePaint=paint))
                lod = built['mesh']['lods'][0]
                drawn = [(s['slot'], s['triangles']) for s in lod['sections'] if s['triangles']]
                self.assertEqual(drawn, [(row['recipe']['slot'], 8), (row['recipe']['sections'], 2)])

    def test_ramp_mapping_and_tangent_frame(self):
        surface = dict(mode='size', u=230, v=112, turn=23, offsetV=.25, flipU=True, world=True)
        g, paint = example(1536, 680, shape='ramp', z0=0, z1=384, mapping=dict(surfaces=dict(top=surface)),
                           mappingOrigin=dict(top=[200, -414]))
        shape = g['ground']
        bounds = baked_paint.texture_bounds(g)
        matrix = np.array(baked_pages._top_uv(shape, bounds))
        corners = np.array([[0, 0, 1], [bounds[2], 0, 1], [bounds[2], 680, 1], [0, 680, 1]])
        np.testing.assert_allclose(corners @ matrix.T, ground.faces_of(shape).polys[0]['uv0'])
        self.assertEqual(baked_paint.forecast(paint, g)['pages'], 3)
        out = ground.build(dict(shape, surfacePaint=paint))
        lod = out['mesh']['lods'][0]
        self.assertEqual((lod['vertexCount'], len(lod['indices'][1])), (22, 30))
        for i in (0, 1, 2, 3, *range(14, 22)):
            x, _, z = lod['positions'][i]
            self.assertAlmostEqual(z, x*.25)
            tangent, normal, _ = lod['vertices'][i]
            self.assertGreater(tangent[2], 128)
            self.assertLess(normal[0], 128)
            self.assertEqual(normal[3], 255)

    def test_adjust_density_without_limiting_area(self):
        for width, height in [(24576, 24576), (240000, 4), (5, 600000)]:
            g, paint = example(width, height)
            self.assertEqual(baked_paint.forecast(paint, g)['pages'], 256)
            pages = baked_paint.pages(g['ground'], paint)
            self.assertEqual(pages[0]['bounds'][:2], [0, 0])
            self.assertEqual(pages[-1]['bounds'][2:], [width, height])

    def test_material_assignment_and_plain_or_named_look(self):
        for ref in (SAND, WOOD):
            g, paint = example(materials=dict(top=dict(material=ref)))
            self.assertEqual(baked_paint.base_source(g), ref)
            surface_paint.validate(paint, g)
            del g['ground']['materials']
            with self.assertRaisesRegex(ValueError, 'must match'):
                surface_paint.validate(paint, g)
            # Lowered numbers carry the effective assignment in a separate slot.
            surface_paint.validate(paint, dict(g, version=3))
        self.assertEqual(baked_paint.base_source(example(plain=True)[0]),
                         dict(game=ground.LOOKS['asphalt']['material']))
        self.assertEqual(baked_paint.base_source(example(look='grass')[0]),
                         dict(game=ground.LOOKS['grass']['material']))

    def test_square_over_round_blends_and_erase_reveals_base(self):
        g, paint = example(600, 600)
        s = paint['surfaces'][0]
        surface_paint.validate(paint, g)
        weights = surface_paint.weights(paint, 454, 264)
        self.assertEqual(weights, dict(base=0., paint1=.5, paint2=.5))
        self.assertEqual(surface_paint.weights(paint, 75, 85)['base'], 1.)
        brush = dict(s['strokes'][0], op='erase', paths=[[[210, 210]]], size=[64, 64])
        del brush['layer']
        s['strokes'].append(brush)
        surface_paint.validate(paint, g)
        field, = baked_pages.render(dict(g['ground'], surfacePaint=paint), pictures)
        for x, y in [(454, 264), (75, 85), (210, 210), (320, 210)]:
            row, col = [int(8 + value*496/600) for value in (y, x)]
            expected = list(surface_paint.weights(paint, x, y).values())
            np.testing.assert_allclose(field['Diffuse'][row, col], expected)
        self.assertEqual(surface_paint.weights(paint, 210, 210)['base'], 1.)

    def test_dynamic_layers_smooth_and_identical_gutters(self):
        g, paint = example(1024, 600)
        s = paint['surfaces'][0]
        for i in range(3, 10):
            key = 'paint%d' % i
            s['palette']['layers'].append(dict(id=key, source=dict(asset='sample-%d' % i, revision=1)))
            s['strokes'].append(dict(s['strokes'][0], layer=key, strength=.2, paths=[[[512, 210]]]))
        smooth = dict(s['strokes'][1], op='smooth', spacing=64, paths=[[[512, 210]]])
        del smooth['layer']
        s['strokes'].append(smooth)
        surface_paint.validate(paint, g)
        w = surface_paint.weights(paint, 512, 210)
        self.assertAlmostEqual(sum(w.values()), 1.)
        self.assertGreater(w['paint9'], w['paint8'])

        def source(layer):
            return pictures(layer if layer['id'] in ('base', 'paint1') else dict(id='paint2'))

        a, b = baked_pages.render(dict(g['ground'], surfacePaint=paint), source)
        for role in baked_pages.ROLES:
            np.testing.assert_array_equal(a[role][:, -16:], b[role][:, :16])

    def test_page_raster_matches_point_queries_for_variable_spacing_and_angle(self):
        _, paint = example(600, 600)
        x, y = np.linspace(-6, 612, 96), np.linspace(-5, 392, 64)
        xy = np.stack(np.meshgrid(x, y), axis=2).reshape(-1, 2)
        rng = np.random.default_rng(421)
        paths = [(rng.random((14, 2))*[600, 420]).tolist(), [[75, 315]]]
        for brush in paint['surfaces'][0]['strokes']:
            for spacing in (None, 88):
                s = dict(brush, paths=paths, turn=52.4, size=[87.5, 123], hardness=.2,
                         variation=dict(amount=.5, size=12))
                if spacing:
                    s['scatter'] = dict(spacing=spacing, jitter=.6, offset=1.75)
                sweep = paint_field.Sweep(s)
                expected = paint_field._Samples(xy, None).coverage(sweep)
                actual = paint_field._Raster(xy, len(x), paint_field._Work()).coverage(sweep)
                np.testing.assert_array_equal(actual, expected)

    def test_long_drag_samples_the_local_grid_without_group_padding(self):
        g, paint = example()
        line = np.linspace(400, 3900, 75).tolist()
        path = [[x, 200 + 310*k] for k in range(16) for x in (line if k % 2 == 0 else line[::-1])]
        path.append([435, 4920])
        top = paint['surfaces'][0]
        top['strokes'] = [dict(top['strokes'][0], paths=[path], size=[451.996]*2, hardness=.724, strength=.612)]
        self.assertEqual(baked_paint.forecast(paint, g)['pages'], 42)
        pages = baked_pages.iter_render(dict(g['ground'], surfacePaint=paint), pictures)
        image = next(pages)['Diffuse']
        self.assertAlmostEqual(float(image[145, 375, 1]), .612, places=6)
        self.assertEqual(image[0, 0, 0], 1.)

    def test_invalid_bindings_and_unknown_layer(self):
        g, paint = example()
        for change in (dict(id='invalid'), dict(source=dict(asset='sand')), dict(source=dict(game='bad')),
                       dict(mapping=dict(mode='size', u=0, v=96)), dict(mapping={'mode': 'fit'})):
            other = copy.deepcopy(paint)
            other['surfaces'][0]['palette']['layers'][1].update(change)
            with self.assertRaises(ValueError):
                surface_paint.validate(other, g)
        for layer in ('base', 'grass', 'paint3', ['paint1']):
            paint['surfaces'][0]['strokes'][0]['layer'] = layer
            with self.assertRaisesRegex(ValueError, 'layer'):
                surface_paint.validate(paint, g)
        g, paint = example()
        g['ground']['look']['recipe']['sections'] += 1
        with self.assertRaisesRegex(ValueError, 'recipe'):
            surface_paint.validate(paint, g)

    def test_flatten_glowing_picture_only_for_new_material_brush(self):
        material = dict(record=dict(pictures=dict(colour='rgb.png', mask='mask.png')),
                        files={'rgb.png': fixtures.png_bytes(), 'mask.png': fixtures.png_bytes((64, 255, 0))})
        with self.assertRaisesRegex(ValueError, 'glow'):
            baked_pages.asset_layer(material)
        fields = baked_pages.asset_layer(material, flatten=True)
        self.assertTrue(fields['Diffuse'].any())
        self.assertFalse(fields['Spc_Ems_Mpc_Opc'][:, :, 1].any())
