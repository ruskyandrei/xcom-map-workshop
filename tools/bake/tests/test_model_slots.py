"""A model's material slots in the game (model_slots.py, material_make.py; the asset library plan, 8.4): the glow's hue
carried by the Diffuse where the mask is lit (F-483) with the emissive factor and strength applied, vertex colours
multiplied into the base colour once in linear light (one colour into the factor, varying ones painted through the
texture coordinates, faces that share texels named), the shine from roughness and metal with the metal's note, and
what a slot is drawn without said: occlusion, a cut-out, glass, double-sided faces, a library material. Every model is
made in code."""
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fixtures import Glb, png_bytes  # noqa: E402
import material_make  # noqa: E402
import model_file  # noqa: E402
import model_slots as ms  # noqa: E402

FLOAT, UBYTE = 5126, 5121


def srgb(c):
    return ms.to_linear(np.array(c, np.float64) / 255.0)


def half_picture(top, bottom, side=16):
    """A PNG whose top half (v < 0.5) is `top` and bottom half `bottom`."""
    import io
    from PIL import Image
    a = np.zeros((side, side, 3), np.uint8)
    a[:side // 2], a[side // 2:] = top, bottom
    out = io.BytesIO()
    Image.fromarray(a, 'RGB').save(out, 'PNG')
    return out.getvalue()


def quad_model(material=None, colours=None, uvs=None, colour_kind=('VEC4', FLOAT, False), g=None, **mat):
    """A .glb of one square of two triangles (1 m a side), its uvs `uvs` (four corners) and its vertex colours."""
    g = g or Glb()
    pos = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    nrm = [(0, 0, 1)] * 4
    uv = uvs or [(0, 0), (1, 0), (1, 1), (0, 1)]
    more = {}
    if colours is not None:
        kind, component, normalized = colour_kind
        more['COLOR_0'] = g.accessor(colours, kind, component, normalized)
    m = material if material is not None else (g.material('M', **mat) if mat else None)
    g.scene([g.node(g.mesh(pos, [0, 1, 2, 0, 2, 3], nrm, uv, m, more=more), name='Quad')])
    return g.data()


def codes(model, source=0, slot=None):
    return [n['code'] for n in ms.notes(model, source, slot, ms.glow_facts(model, source))]


class Glow(unittest.TestCase):
    def test_where_the_mask_is_lit_the_diffuse_is_the_emissions_hue_so_the_glow_is_the_emission(self):
        lit, shine = srgb((144, 212, 225)), srgb((64, 199, 243))
        d, mask = ms.glow_colour(lit, shine)
        self.assertAlmostEqual(float(mask), float(shine.max()), places=9)
        self.assertTrue(np.allclose(d * mask, shine, atol=1e-9))           # (the game's glow: Diffuse times mask)
        self.assertAlmostEqual(float(d.max()), 1.0)
        # (the old rule, the brighter of the two, kept the pale colour: its glow was paler than the emission)
        old = np.maximum(lit, shine) * mask
        self.assertGreater(float(old[0] / old[2]), float(shine[0] / shine[2]) * 2)
        # (a dim glow blends: below GLOW_FULL the base colour shows through)
        d, mask = ms.glow_colour(lit, shine * 0.1)
        w = float(mask) / ms.GLOW_FULL
        self.assertTrue(np.allclose(d, lit * (1 - w) + shine / shine.max() * w))
        d, mask = ms.glow_colour(lit, np.zeros(3))
        self.assertTrue(np.allclose(d, lit) and float(mask) == 0.0)

    def test_the_slots_textures_carry_the_hue_only_where_it_glows_with_its_factor_applied(self):
        g = Glb()
        base = g.picture(png_bytes((144, 212, 225)), 'base')
        glow = g.picture(half_picture((255, 255, 255), (0, 0, 0)), 'glow')
        m = g.material('Tube', base=base, glow=glow)
        g.doc['materials'][m]['emissiveFactor'] = [0.2, 0.5, 1.0]
        model = model_file.read(quad_model(m, g=g))
        t = material_make.slot_textures(model, 0)
        d, mask = t['Diffuse']['make'](), t['Spc_Ems_Mpc_Opc']['make']()
        s = d.shape[0]
        self.assertTrue(np.allclose(d[1, 1], [0.2, 0.5, 1.0], atol=1e-6))       # (the factor's hue, at full value)
        self.assertTrue(np.allclose(d[s - 2, s - 2], srgb((144, 212, 225)), atol=0.02))
        self.assertAlmostEqual(float(mask[1, 1, 1]), 1.0)
        self.assertAlmostEqual(float(mask[s - 2, s - 2, 1]), 0.0)
        self.assertEqual(material_make.WRITER_VERSION, 3)

    def test_its_notes_say_what_the_glow_does_to_the_colour_and_a_strength_past_one(self):
        g = Glb()
        base = g.picture(png_bytes((144, 212, 225)), 'base')
        glow = g.picture(png_bytes((64, 199, 243)), 'glow')
        model = model_file.read(quad_model(g.material('Tube', base=base, glow=glow), g=g))
        f = ms.glow_facts(model, 0)
        self.assertEqual(f['share'], 1.0)
        self.assertEqual(f['base'], [144, 212, 225])
        self.assertEqual(f['hue'], [round(v) for v in ms.to_srgb(srgb((64, 199, 243)) / srgb((64, 199, 243)).max()) * 255])
        notes = ms.notes(model, 0, dict(name='Tube', source=0, glow=0.5), f)
        glow_note = next(n['words'] for n in notes if n['code'] == 'slot-glow')
        self.assertIn('144, 212, 225', glow_note)
        self.assertIn('glow strength is 0.5', glow_note)
        g = Glb()
        m = g.material('Bright', extra=dict(emissiveFactor=[0.5, 0.25, 0.0],
                                            extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=4.0))))
        model = model_file.read(quad_model(m, g=g))
        self.assertIn('slot-glow-bright', codes(model))
        words = next(n['words'] for n in ms.notes(model, 0, None, ms.glow_facts(model, 0)) if n['code'] == 'slot-glow-bright')
        self.assertIn('2.00 times', words)


class VertexColours(unittest.TestCase):
    def test_one_colour_goes_into_the_factor_once_in_linear_light(self):
        g = Glb()
        base = g.picture(png_bytes((200, 100, 50)), 'base')
        model = model_file.read(quad_model(g.material('M', base=base), [(0.5, 0.25, 1.0, 1.0)] * 4, g=g))
        self.assertEqual(model['colors'].shape, (2, 3, 4))
        self.assertEqual(ms.vertex_colours(model, 0)[0], 'one')
        d = material_make.slot_textures(model, 0)['Diffuse']['make']()
        self.assertTrue(np.allclose(d[0, 0], srgb((200, 100, 50)) * [0.5, 0.25, 1.0], atol=1e-6))
        self.assertIn('slot-vertex-colour', codes(model))
        # (white vertex colours change nothing and are not said)
        plain = model_file.read(quad_model(None, [(255, 255, 255)] * 4, colour_kind=('VEC3', UBYTE, True)))
        self.assertIsNone(ms.vertex_colours(plain, None))

    def test_varying_colours_are_painted_through_the_texture_coordinates(self):
        # (the left half of the square red, the right half blue: corners 0 and 3 red, 1 and 2 blue; a byte stream)
        model = model_file.read(quad_model(None, [(255, 0, 0, 255), (0, 0, 255, 255), (0, 0, 255, 255), (255, 0, 0, 255)],
                                           colour_kind=('VEC4', UBYTE, True)))
        kind, uvs, colours = ms.vertex_colours(model, None)
        self.assertEqual(kind, 'many')
        t = material_make.slot_textures(model, None)['Diffuse']
        self.assertGreater(t['side'], material_make.MIN_SIDE - 1)
        d = t['make']()
        s = d.shape[0]
        left, right = d[s // 2, 1], d[s // 2, s - 2]
        self.assertGreater(left[0], 0.9)
        self.assertLess(left[2], 0.1)
        self.assertGreater(right[2], 0.9)
        self.assertNotIn('slot-vertex-colour-shared', codes(model, None))

    def test_faces_stacked_on_one_texture_with_other_colours_are_said_and_averaged(self):
        g = Glb()
        pos = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1)]
        uv = [(0, 0), (1, 0), (1, 1)] * 2
        col = g.accessor([(1, 0, 0)] * 3 + [(0, 0, 1)] * 3, 'VEC3')
        g.scene([g.node(g.mesh(pos, [0, 1, 2, 3, 4, 5], [(0, 0, 1)] * 6, uv, more=dict(COLOR_0=col)), name='Two')])
        model = model_file.read(g.data())
        self.assertIn('slot-vertex-colour-shared', codes(model, None))
        image, disagree = ms.paint_colours(*ms.vertex_colours(model, None)[1:], 32)
        self.assertGreater(disagree, 0.9)
        self.assertTrue(np.allclose(image[20, 28], [0.5, 0, 0.5], atol=0.05))     # (inside both: their average)

    def test_painting_is_bounded_and_wraps_a_tiled_texture(self):
        # (a square whose coordinates run 0 to 3: the texture repeats, so each texel takes the colour of its place)
        model = model_file.read(quad_model(None, [(1, 0, 0, 1), (0, 0, 1, 1), (0, 0, 1, 1), (1, 0, 0, 1)],
                                           uvs=[(0, 0), (3, 0), (3, 1), (0, 1)]))
        image, _ = ms.paint_colours(*ms.vertex_colours(model, None)[1:], 64)
        self.assertTrue(np.isfinite(image).all())
        tri, a, b = ms._samples(np.zeros((10, 3, 2)) + [[[0, 0], [1, 0], [0, 1]]], 4096)
        self.assertLessEqual(len(tri), ms.SAMPLES + 10)


class ShineAndLeftOut(unittest.TestCase):
    def test_shine_is_one_less_roughness_raised_by_metal_and_a_metal_is_said(self):
        self.assertAlmostEqual(float(ms.shine(0.25, 0.0)), 0.75 * 0.35)
        self.assertAlmostEqual(float(ms.shine(0.25, 1.0)), 0.75)
        metal = model_file.read(quad_model(None, g=None, pbr=dict(metallicFactor=1.0, roughnessFactor=0.2)))
        self.assertIn('slot-metal', codes(metal))
        g = Glb()
        mr = g.picture(png_bytes((0, 128, 0)), 'mr')          # (metal 0 in its blue: no metal, whatever its factor)
        plastic = model_file.read(quad_model(g.material('P', mr=mr), g=g))
        self.assertNotIn('slot-metal', codes(plastic))

    def test_glass_uses_the_same_mean_tint_in_the_notes_and_the_texture(self):
        import material_bases
        g = Glb()
        base = g.picture(png_bytes((255, 255, 255)), 'colour')
        material = g.material('Pane', base=base, glow=base, normal=base,
                              pbr=dict(baseColorFactor=[0.6, 0.9, 0.3, 0.25]), extra=dict(alphaMode='BLEND'))
        corners = [(0, 1, 1, .5), (1, 0, 1, .25), (1, 1, 1, 1), (0, 0, 1, 0)]
        model = model_file.read(quad_model(material, colours=corners, g=g))
        plan = material_bases.plan(ms.material_of(model, 0))
        notes = {n['code']: n['words'] for n in ms.rows(model)[0]['notes']}
        tint = material_make.slot_textures(model, 0, plan)['Tint']
        # The two triangles share corners 0 and 2. The alpha of each corner is ignored.
        np.testing.assert_allclose(tint['make'](), np.broadcast_to([.3, .6, .3], (4, 4, 3)))
        self.assertIn('sRGB 149, 203, 149', notes['slot-glass'])
        for words in ('opacity at 0.1', '0.25', 'vertex alpha', 'Normal maps', 'glow'):
            self.assertIn(words, notes['slot-glass'])
        self.assertIn('mean', notes['slot-vertex-colour'])
        self.assertNotIn('slot-metal', notes)
        self.assertNotIn('slot-glow', notes)

    def test_occlusion_a_cut_out_glass_and_two_sides_are_said_never_passed_over(self):
        g = Glb()
        occ = g.picture(png_bytes((128, 128, 128)), 'ao')
        model = model_file.read(quad_model(g.material('Leaves', occlusion=occ, extra=dict(alphaMode='MASK', alphaCutoff=0.4,
                                                                                         doubleSided=True)), g=g))
        found = codes(model)
        for code in ('slot-occlusion', 'slot-cutout', 'slot-one-sided'):
            self.assertIn(code, found)
        self.assertIn('cut at 0.4', next(n['words'] for n in ms.notes(model, 0) if n['code'] == 'slot-cutout'))
        glass = model_file.read(quad_model(None, pbr={}, extra=dict(alphaMode='BLEND')))
        self.assertIn('see-through', next(n['words'] for n in ms.notes(glass, 0) if n['code'] == 'slot-glass'))
        rows = ms.rows(model)
        self.assertEqual((rows[0]['alpha'], rows[0]['doubleSided'], rows[0]['glow']), ('MASK', True, 1.0))
        # (as built since EXP-196 passed the cut-outs: cut on PROP_DifOpc_Nrm by the colour's alpha, one-sided unless
        # the record asks for backs. Glass on PROP_Glass since EXP-209.)
        self.assertEqual((rows[0]['built'], rows[0]['base'], rows[0]['backs']), ('MASK', 'PROP_DifOpc_Nrm', False))
        self.assertIn('PROP_Glass', next(n['words'] for n in ms.notes(glass, 0) if n['code'] == 'slot-glass'))
        self.assertEqual(ms.rows(glass)[0]['built'], 'BLEND')

    def test_a_slot_naming_a_library_material_says_it_is_built_from_its_pictures(self):
        model = model_file.read(quad_model(None, pbr={}))
        notes = ms.notes(model, 0, dict(name='M', source=0, material=dict(asset='brick', revision=2)))
        words = next(n['words'] for n in notes if n['code'] == 'slot-library')
        self.assertIn('brick, revision 2', words)
        self.assertIn('built from its pictures on PROP_Objects', words)
        game = ms.notes(model, 0, dict(name='M', source=0, material=dict(game='URB_Bar.A.Materials.B')))
        self.assertIn("file's own", next(n['words'] for n in game if n['code'] == 'slot-library'))
        self.assertEqual(ms.rows(model, [dict(name='M', source=0, material=dict(asset='brick', revision=2))])[0]['material'],
                         dict(asset='brick', revision=2))


class Instance(unittest.TestCase):
    def test_the_instance_takes_the_slots_glow_strength(self):
        import struct
        data = bytearray(64)
        rows = dict(textures={r: 4 * k for k, r in enumerate(material_make.ROLES)}, ems=40, guid=None)
        real = material_make.control_rows
        material_make.control_rows = lambda g, p, base, walker: (bytearray(data), rows)
        try:
            out = material_make.instance_data(None, None, 1, None, dict.fromkeys(material_make.ROLES, 7), 9, 'X', 2.5)
            default = material_make.instance_data(None, None, 1, None, dict.fromkeys(material_make.ROLES, 7), 9, 'X')
        finally:
            material_make.control_rows = real
        self.assertEqual(struct.unpack_from('<f', out, 40)[0], 2.5)
        self.assertEqual(struct.unpack_from('<f', default, 40)[0], 1.0)


if __name__ == '__main__':
    unittest.main()
