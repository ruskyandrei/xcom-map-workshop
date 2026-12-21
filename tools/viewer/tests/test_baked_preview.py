"""A four-way mixed page preview and the GLB agree on sections and touch only changed images."""
from pathlib import Path
import hashlib
import io
import json
import struct
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import generated  # noqa: E402
import baked_paint  # noqa: E402
import baked_preview  # noqa: E402


def fixture():
    piece = json.loads((HERE / 'surface_paint_cases.json').read_bytes())['piece']
    s = piece['surfacePaint']['surfaces'][0]
    s['palette'] = baked_paint.palette([dict(id='grass'), dict(id='earth', source=dict(asset='sand', revision=1))])
    s['strokes'] = [dict(op='paint', layer='earth', shape='ellipse', size=[144, 144], turn=0, seed=18,
                         strength=1, hardness=.5, paths=[[[768, 768]]], clip=dict(bounds=[0, 0, 1536, 1536]))]
    return dict(piece['generated']['ground'], x0=0, x1=1536, y0=0, y1=1536, surfacePaint=piece['surfacePaint'])


class BakedPreview(unittest.TestCase):
    def setUp(self):
        self.addCleanup(baked_preview._cache.clear)
        self.addCleanup(baked_preview._pictures.clear)
        baked_preview._cache.clear()
        baked_preview._pictures.clear()

    def test_glb_uses_four_top_slots_and_sides(self):
        payload = generated.Meshes().painted_ground(fixture())
        size, = struct.unpack_from('<I', payload, 12)
        glb = json.loads(payload[20:20+size])
        parts = glb['meshes'][0]['primitives']
        self.assertEqual([p['extras']['materialSlot'] for p in parts], list(range(5)))
        self.assertEqual([glb['accessors'][p['indices']]['count'] for p in parts], [24, 6, 6, 6, 6])

    def test_game_brush_on_an_assigned_base_sends_only_changed_pages(self):
        import paint_pictures
        shape = fixture()
        surface = shape['surfacePaint']['surfaces'][0]
        base = dict(game='Asphault.Materials.AsphaltA')
        layers = [dict(id='base', source=base), dict(id='paint1', source=dict(game='Test.Materials.Sand'))]
        surface['palette'] = baked_paint.texture_palette(base, layers)
        stroke = dict(surface['strokes'][0], layer='paint1', paths=[[[130, 130]]])
        surface['strokes'] = [stroke]

        def pixels(game, path, **options):
            colour = [1., 0., 0.] if path == base['game'] else [0., 1., 0.]
            return dict(Diffuse=np.array([[colour]]), Normal=np.array([[[.5, .5, 1.]]]),
                        Spc_Ems_Mpc_Opc=np.zeros((1, 1, 3)))

        with mock.patch.object(paint_pictures, 'stamp', return_value='scan'), \
                mock.patch.object(paint_pictures, 'load', side_effect=pixels):
            first = baked_preview.pages(dict(ground=shape), None, None)['pages']
            self.assertNotEqual(first[0]['diffuse'], first[-1]['diffuse'])
            layers.append(dict(id='paint2', source=dict(game='Test.Materials.Wood')))
            surface['palette'] = baked_paint.texture_palette(base, layers)
            surface['strokes'].append(dict(stroke, layer='paint2', shape='rectangle', paths=[[[1220, 1220]]]))
            known = [p['key'] for p in first]
            second = baked_preview.pages(dict(ground=shape, known=known), None, None)['pages']
            self.assertEqual([p['slot'] for p in second if 'diffuse' in p], [4])
            self.assertEqual([p['key'] for p in second[:3]], known[:3])
            # Turning the underlying material invalidates every mixed image.
            shape['mapping'] = dict(surfaces=dict(top=dict(mode='size', u=128, v=128, turn=20)))
            third = baked_preview.pages(dict(ground=shape, known=known), None, None)['pages']
            self.assertTrue(all('diffuse' in p for p in third))

    def test_replay_local_dab_and_changed_asset(self):
        shape = fixture()
        tokens = dict(grass='game', earth='revision1')

        def layer(game, store, spec):
            data = dict(Diffuse=np.full((1, 1, 3), float(spec['id'] == 'grass')),
                        Normal=np.array([[[.5, .5, 1.]]]), Spc_Ems_Mpc_Opc=np.zeros((1, 1, 3)))
            return tokens[spec['id']], lambda: data

        def draw():
            return baked_preview.pages(dict(ground=shape), None, None)['pages']

        with mock.patch.object(baked_preview, '_source', side_effect=layer):
            first = draw()
            self.assertEqual([p['slot'] for p in first], [1, 2, 3, 4])
            for page in first:
                for role in ('diffuse', 'normal', 'packed'):
                    url = page[role]
                    png = baked_preview.image(url)
                    self.assertEqual(url, '/generated/baked-pages/' + hashlib.sha256(png).hexdigest() + '.png')
                    with Image.open(io.BytesIO(png)) as img:
                        self.assertEqual(img.size, (512, 512))
            self.assertEqual(draw(), first)
            strokes = shape['surfacePaint']['surfaces'][0]['strokes']
            strokes.append(dict(strokes[0], paths=[[[100, 100]]]))
            changed = draw()
            self.assertNotEqual(first[0]['diffuse'], changed[0]['diffuse'])
            for i in range(1, 4):
                self.assertIs(first[i], changed[i])
            tokens['earth'] = 'revision2'
            self.assertTrue(all(a is not b for a, b in zip(draw(), changed)))

    def test_eviction_releases_the_images_and_their_manifest_together(self):
        for limits in [dict(count=2), dict(limit=7)]:
            cache = baked_preview._PageCache(**limits)
            self.addCleanup(cache.clear)

            def keep(key):
                row = dict(key=key, diffuse=key.encode(), normal=b'n', packed=b'p')
                return next(iter(cache.keep([row])))

            a, b = keep('a'), keep('b')
            self.assertIs(cache.row('a'), a)   # recent, keep it
            c = keep('c')
            self.assertIsNone(cache.row('b'))
            self.assertIsNone(cache.image(b['diffuse']))
            self.assertEqual(cache.image(a['diffuse']), b'a')
            self.assertEqual(cache.image(c['normal']), b'n')
            self.assertEqual(keep('b'), b)
            self.assertIsNone(cache.row('a'))
            cache.clear()
            self.assertIsNone(cache.image(c['normal']))
