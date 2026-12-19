"""The reading of pictures given together to make a material (material_reading.py; the asset library plan, 10.6; mock
5B with 5A's reading; stage L4b): each picture's role by its name, else by its content, the green of a normal map as
its name says or DirectX, a picture the reader refuses with its code and remedy, one left out with why, a second for a
role taken left out, and a name proposed from the files' common stem. Pictures made in code, no real picture."""
import io
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import material_reading as mr  # noqa: E402
import shared_fixtures as sf  # noqa: E402


def noisy(size=(64, 64), grey=False, normal=False):
    """A picture with some texture: colour noise, grey noise, or a normal map's leaning vectors."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(7)
    h, w = size[1], size[0]
    if normal:
        v = np.dstack([rng.normal(0, 0.15, (h, w)), rng.normal(0, 0.15, (h, w)), np.ones((h, w))])
        v /= np.linalg.norm(v, axis=2, keepdims=True)
        a = ((v * 0.5 + 0.5) * 255).round().astype('uint8')
    elif grey:
        g = rng.integers(40, 200, (h, w), dtype='uint8')
        a = np.dstack([g, g, g])
    else:
        a = np.dstack([rng.integers(120, 220, (h, w)), rng.integers(60, 120, (h, w)), rng.integers(20, 60, (h, w))]).astype('uint8')
    out = io.BytesIO()
    Image.fromarray(a, 'RGB').save(out, 'PNG')
    return out.getvalue()


class ByName(unittest.TestCase):
    def test_the_names_kits_give(self):
        cases = {
            'DuneSand_BaseColor.png': 'colour', 'DuneSand_NormalDX.png': 'normal', 'brick_worn_basecolor.png': 'colour',
            'brick_worn_normal.png': 'normal', 'brick_worn_roughness.jpg': 'roughness', 'brick_worn_ao.png': 'left',
            'Rock_Normal_GL.png': 'normal', 'metal_plate_Metallic.png': 'metal', 'lamp_Emissive.png': 'glow',
            'tiles_diffuse.tga': 'colour', 'tiles_height.png': 'left', 'tiles_ORM.png': 'left', 'tiles_Gloss.png': 'shine',
            'crate_Spc_Ems.png': 'mask', 'Sand_Diffuse_2k.png': 'colour', 'concrete_n.png': 'normal',
            'IMG_2041.jpg': None, 'wall.png': None,
        }
        for name, role in cases.items():
            with self.subTest(name=name):
                self.assertEqual(mr.by_name(name)[0], role)
        self.assertEqual(mr.by_name('DuneSand_BaseColor.png')[1], 'its name ends BaseColor: a colour picture')

    def test_a_name_proposed(self):
        self.assertEqual(mr.proposed_name(['DuneSand_BaseColor.png', 'DuneSand_NormalDX.png']), 'Dune sand')
        self.assertEqual(mr.proposed_name(['brick_worn_basecolor.png', 'brick_worn_normal.png']), 'Brick worn')
        self.assertEqual(mr.proposed_name(['Limewash_BaseColor.png']), 'Limewash')
        self.assertEqual(mr.proposed_name([]), 'New material')


class Read(unittest.TestCase):
    def test_a_pair_by_their_names(self):
        r = mr.read([('a', 'Limewash_BaseColor.png', noisy()), ('b', 'Limewash_NormalDX.png', noisy(normal=True))])
        self.assertEqual(r['roles'], dict(colour='a', normal='b'))
        self.assertEqual([x['by'] for x in r['rows']], ['name', 'name'])
        self.assertEqual((r['normal']['green'], r['normal']['by']), ('directx', 'name'))
        self.assertEqual(r['name'], 'Limewash')
        self.assertEqual((r['rows'][0]['width'], r['rows'][0]['kind']), (64, 'png'))

    def test_names_that_say_nothing_are_read_by_content(self):
        r = mr.read([('a', 'IMG_1.png', noisy(normal=True)), ('b', 'IMG_2.png', noisy()), ('c', 'IMG_3.png', noisy(grey=True))])
        self.assertEqual(r['roles'], dict(normal='a', colour='b', shine='c'))
        self.assertEqual({x['by'] for x in r['rows']}, {'content'})
        # (a normal map nothing names: DirectX, the game's own, by default)
        self.assertEqual((r['normal']['green'], r['normal']['by']), ('directx', 'default'))

    def test_a_refusal_a_picture_left_out_and_a_second_colour(self):
        r = mr.read([('a', 'wall_BaseColor.png', noisy()), ('b', 'wall_normal.exr', b'v/1\x01 not a picture'),
                     ('c', 'wall_ao.png', noisy(grey=True)), ('d', 'wall_Albedo.png', noisy())])
        rows = {x['key']: x for x in r['rows']}
        self.assertEqual(rows['b']['refused']['code'], 'picture-kind')
        self.assertIn('PNG', rows['b']['refused']['remedy'])
        self.assertIn('bake gives the shading', rows['c']['left'])
        self.assertIn('another picture was taken as the colour (wall_BaseColor.png)', rows['d']['left'])
        self.assertEqual(r['roles'], dict(colour='a'))
        self.assertIsNone(r['normal'])

    def test_a_roughness_picture_is_shine_turned_over_and_a_mask_beside_greys_is_left(self):
        r = mr.read([('a', 'm_BaseColor.png', noisy()), ('b', 'm_Roughness.png', noisy(grey=True)),
                     ('c', 'm_mask.png', noisy())])
        self.assertEqual(r['roles'], dict(colour='a', shine='b'))
        self.assertTrue(r['roughness'])
        self.assertTrue(next(x for x in r['rows'] if x['key'] == 'b')['roughness'])
        self.assertIn('not both', next(x for x in r['rows'] if x['key'] == 'c')['left'])

    def test_no_colour_is_said(self):
        r = mr.read([('a', 'x_NormalGL.png', sf.png_bytes((128, 128, 255), (16, 16)))])
        self.assertEqual(r['normal']['green'], 'opengl')
        self.assertEqual([n['code'] for n in r['notes']], ['material-colour'])


if __name__ == '__main__':
    unittest.main()
