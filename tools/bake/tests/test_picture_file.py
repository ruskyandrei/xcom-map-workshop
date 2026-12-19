"""The one reader of a material's pictures (picture_file.py; the asset library plan, 8.2; stage L4a): PNG, JPEG, TGA and
2D DDS told by their bytes, sizes held to the limits before a pixel is decoded, each refusal with its code and remedy;
a normal map's green guessed from its name; the default sizes; and the textures a material makes of them
(material_pictures.py) on its base: each role's size kept rectangular, a DirectX normal map's green kept and an OpenGL
one's turned once, each mip renormalised, the mask stored as the game stores its own (sRGB codes of the values), every
mip checked by an independent decode."""
import io
import struct
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import dxt1  # noqa: E402
import material_make  # noqa: E402
import material_pictures  # noqa: E402
import picture_file  # noqa: E402
from model_slots import to_srgb  # noqa: E402


def picture(width, height, fill=(128, 64, 32, 255), kind='PNG', mode='RGBA'):
    """A picture made here: `fill` a colour, or a function (x, y arrays) -> (h, w, 4) uint8."""
    from PIL import Image
    if callable(fill):
        y, x = np.mgrid[0:height, 0:width]
        a = np.asarray(fill(x, y), np.uint8)
    else:
        a = np.zeros((height, width, 4), np.uint8)
        a[:, :] = fill
    im = Image.fromarray(a, 'RGBA').convert(mode)
    out = io.BytesIO()
    im.save(out, kind)
    return out.getvalue()


def dds(width, height, fourcc=b'DXT1', blocks=None, caps2=0, mips=1):
    block = 8 if fourcc == b'DXT1' else 16
    n = block * max(1, (width + 3) // 4) * max(1, (height + 3) // 4)
    head = bytearray(128)
    head[0:4] = b'DDS '
    struct.pack_into('<7I', head, 4, 124, 0x1007, height, width, 0, 0, mips)
    struct.pack_into('<2I4s5I', head, 76, 32, 0x4, fourcc, 0, 0, 0, 0, 0)
    struct.pack_into('<I', head, 112, caps2)
    return bytes(head) + (blocks if blocks is not None else bytes(n))


class Reading(unittest.TestCase):
    def test_each_kind_is_told_by_its_bytes_and_read(self):
        for kind, data in (('png', picture(8, 4)), ('jpg', picture(8, 4, kind='JPEG', mode='RGB')),
                           ('tga', picture(8, 4, kind='TGA')), ('dds', dds(8, 4))):
            with self.subTest(kind):
                self.assertEqual(picture_file.kind_of(data), kind)
                got = picture_file.read(data)
                self.assertEqual((got['kind'], got['width'], got['height']), (kind, 8, 4))
                self.assertEqual(got['pixels'].shape, (4, 8, 4))
        png = picture_file.read(picture(8, 4))
        self.assertAlmostEqual(float(png['pixels'][0, 0, 0]), 128 / 255.0)
        self.assertTrue(png['alpha'])

    def test_a_dds_of_dxt1_reads_its_first_mip_as_an_independent_decode_says(self):
        rgb = np.zeros((8, 8, 3))
        rgb[:, :4] = (1.0, 0.0, 0.0)
        rgb[:, 4:] = (0.0, 0.0, 1.0)
        blocks = dxt1.encode_mips([rgb])[0]
        got = picture_file.read(dds(8, 8, blocks=blocks))
        self.assertTrue(np.allclose(got['pixels'][:, :, :3], dxt1.decode_image(blocks, 8, 8), atol=1e-6))
        self.assertTrue(np.allclose(got['pixels'][:, :, 3], 1.0))

    def test_refusals_say_what_to_do(self):
        cases = [(b'GIF89a' + bytes(40), 'picture-kind'),
                 (dds(8, 8, b'ATI2'), 'dds-format'),
                 (dds(8, 8, caps2=0x200), 'dds-2d'),
                 (dds(8, 8)[:140], 'dds-short'),
                 (dds(8192, 8, blocks=b''), 'picture-side'),
                 (picture(8, 4)[:30], 'picture-damaged')]
        for data, code in cases:
            with self.subTest(code):
                with self.assertRaises(picture_file.PictureError) as caught:
                    picture_file.read(data)
                self.assertEqual(caught.exception.code, code)
                self.assertTrue(caught.exception.remedy)
        # (the sides from the header alone, before a pixel is decoded)
        big = picture_file.header(dds(4096, 4096, blocks=bytes(8 * 1024 * 1024)))
        self.assertEqual((big['width'], big['height']), (4096, 4096))

    def test_a_normal_maps_name_may_say_its_green(self):
        self.assertEqual(picture_file.green_guess('Limewash_NormalDX.png')[0], 'directx')
        self.assertEqual(picture_file.green_guess('rock_nor_gl_1k.jpg')[0], 'opengl')
        self.assertEqual(picture_file.green_guess('Rock_NormalGL.png')[0], 'opengl')
        self.assertEqual(picture_file.green_guess('brick_nrm.tga')[0], 'directx')
        self.assertIsNone(picture_file.green_guess('brick_normal.png')[0])

    def test_sizes_are_powers_of_two_their_shape_kept(self):
        self.assertEqual(picture_file.fit_size(1024, 1024, 1024), [1024, 1024])
        self.assertEqual(picture_file.fit_size(2048, 1024, 1024), [1024, 512])
        self.assertEqual(picture_file.fit_size(1000, 600, 1024), [512, 512])
        self.assertEqual(picture_file.fit_size(40, 30, 1024), [64, 64])
        self.assertEqual(picture_file.fit_size(1024, 1024, 512), [512, 512])
        self.assertEqual(picture_file.sizes_under([1024, 512], 1024), [[1024, 512], [512, 256], [256, 128], [128, 64],
                                                                       [64, 64]])


def record(**fields):
    out = dict(id='m', pictures={'colour': 'colour.png'}, repeat=[192.0, 192.0], mapping='tile', surface='stone')
    out.update(fields)
    return out


class Textures(unittest.TestCase):
    def test_a_rectangular_colour_keeps_its_shape_and_every_mip_decodes(self):
        # (a ramp along one axis, which DXT1's line of colours holds in every block)
        files = {'colour.png': picture(256, 128, lambda x, y: np.stack([x % 256, 64 + 0 * x, 0 * x, 255 + 0 * x], -1))}
        rec = record(sizes={'colour': [128, 64]})
        t = material_pictures.textures(rec, files)['Diffuse']
        self.assertEqual((t['width'], t['height']), (128, 64))
        mips = material_make.encode('Diffuse', t['make']())
        self.assertEqual([(w, h) for w, h, _ in mips][:3], [(128, 64), (64, 32), (32, 16)])
        self.assertEqual(mips[-1][:2], (4, 4))
        self.assertEqual(len(mips), 8)
        levels = material_make.levels('Diffuse', t['make']())
        for (w, h, b), want in zip(mips, levels):
            hh, ww = want.shape[:2]
            got = dxt1.decode_image(b, max(ww, 4), max(hh, 4))[:hh, :ww]
            self.assertLess(float(np.abs(got - want).max()), 0.12, (w, h))
        # (the export's sides are its own, X and Y)
        data = material_make.texture_data(_Names(), mips, 'Diffuse', 0, 0)
        self.assertIn(struct.pack('<i', 128), data[:120])
        self.assertIn(struct.pack('<i', 64), data[:120])

    def test_a_directx_normal_keeps_its_green_and_an_opengl_one_is_turned_once(self):
        up = picture(16, 16, (128, 200, 220, 255))
        rec = record(pictures={'colour': 'colour.png', 'normal': 'normal.png'})
        files = {'colour.png': picture(16, 16), 'normal.png': up}
        dx = material_pictures.textures(dict(rec, normal=dict(green='directx', by='given')), files)['Normal']['make']()
        gl = material_pictures.textures(dict(rec, normal=dict(green='opengl', by='given')), files)['Normal']['make']()
        self.assertGreater(float(dx[0, 0, 1]), 0.5)
        self.assertLess(float(gl[0, 0, 1]), 0.5)
        for top in (dx, gl):
            v = top * 2 - 1
            self.assertTrue(np.allclose(np.linalg.norm(v, axis=2), 1.0, atol=1e-6))
        k = material_pictures.textures(dict(rec, normal=dict(green='directx', by='given')), files)['Normal']['key']
        self.assertNotEqual(k, material_pictures.textures(dict(rec, normal=dict(green='opengl', by='given')), files)['Normal']['key'])

    def test_the_mask_is_stored_as_the_game_stores_its_own(self):
        files = {'colour.png': picture(16, 16)}
        top = material_pictures.textures(record(values=dict(shine=0.25)), files)['Spc_Ems_Mpc_Opc']['make']()
        self.assertTrue(np.allclose(top[:, :, 0], 0.25))
        self.assertTrue(np.allclose(top[:, :, 1], 0.0))
        codes = material_make.levels('Spc_Ems_Mpc_Opc', top)[0]
        self.assertAlmostEqual(float(codes[0, 0, 0]), float(to_srgb(0.25)), places=6)
        # (a grey shine picture and a metal one: the metal raises the shine)
        files.update({'shine.png': picture(16, 16, (64, 64, 64, 255)), 'metal.png': picture(16, 16, (255, 255, 255, 255))})
        rec = record(pictures={'colour': 'colour.png', 'shine': 'shine.png', 'metal': 'metal.png'})
        top = material_pictures.textures(rec, files)['Spc_Ems_Mpc_Opc']['make']()
        s = 64 / 255.0
        self.assertAlmostEqual(float(top[0, 0, 0]), s + (1 - s) * 0.65, places=3)

    def test_a_roughness_picture_is_read_turned_over_and_keys_change_only_where_it_is(self):
        files = {'colour.png': picture(16, 16), 'shine.png': picture(16, 16, (64, 64, 64, 255))}
        rec = record(pictures={'colour': 'colour.png', 'shine': 'shine.png'})
        shine = material_pictures.textures(rec, files)['Spc_Ems_Mpc_Opc']
        rough = material_pictures.textures(dict(rec, roughness=True), files)['Spc_Ems_Mpc_Opc']
        self.assertAlmostEqual(float(rough['make']()[0, 0, 0]), 1 - 64 / 255.0, places=3)
        self.assertNotEqual(shine['key'], rough['key'])
        # (a record without the field keeps the key it had before there was one: the Build's names unchanged)
        import hashlib
        import json
        want = hashlib.sha256(json.dumps([material_make.WRITER_VERSION, 'material', 'Spc_Ems_Mpc_Opc', [64, 64], dict(
            pictures=[None, hashlib.sha256(files['shine.png']).hexdigest(), None, None], shine=None)],
            sort_keys=True).encode()).hexdigest()
        self.assertEqual(shine['key'], want)

    def test_the_top_of_a_textures_sizes_is_its_pictures(self):
        files = {'colour.png': picture(512, 256), 'normal.png': picture(2048, 2048)}
        rec = record(pictures={'colour': 'colour.png', 'normal': 'normal.png'}, sizes={'colour': [128, 64]})
        self.assertEqual(material_pictures.tops(rec, files), {'Diffuse': [512, 256], 'Normal': [1024, 1024]})
        self.assertEqual(material_pictures.sizes(rec, files)['Diffuse'], [128, 64])

    def test_values_and_uses(self):
        rec = record()
        self.assertEqual(material_pictures.values(rec)['scalars'], dict(EmsValue=0.0))
        glowing = record(pictures={'colour': 'colour.png', 'glow': 'glow.png'}, values=dict(glow=2.0))
        self.assertEqual(material_pictures.values(glowing)['scalars'], dict(EmsValue=2.0))
        uses = {u['use']: u for u in material_pictures.uses(rec)}
        self.assertEqual(sorted(uses), ['floor', 'ground', 'slot', 'wall'])
        self.assertTrue(all(u['works'] and u['base'] == 'PROP_Objects' and u['route'] == 'recipe' for u in uses.values()))
        self.assertEqual(material_pictures.phys(record(surface='sand')), 'PhysicalMaterials.PM_Dirt')
        self.assertEqual(material_pictures.phys(rec), 'PhysicalMaterials.PM_Masonry')


class _Names:
    def name(self, text):
        return 1


if __name__ == '__main__':
    unittest.main()
