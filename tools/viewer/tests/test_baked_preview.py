"""A four-way mixed page preview and the GLB agree on sections and touch only changed images."""
from pathlib import Path
import json
import struct
import sys
import unittest
from unittest import mock

import numpy as np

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
            self.assertTrue(all(p[k].startswith('data:image/png;base64,')
                                for p in first for k in ('diffuse', 'normal', 'packed')))
            self.assertEqual(draw(), first)
            strokes = shape['surfacePaint']['surfaces'][0]['strokes']
            strokes.append(dict(strokes[0], paths=[[[100, 100]]]))
            changed = draw()
            self.assertNotEqual(first[0]['diffuse'], changed[0]['diffuse'])
            for i in range(1, 4):
                self.assertIs(first[i], changed[i])
            tokens['earth'] = 'revision2'
            self.assertTrue(all(a is not b for a, b in zip(draw(), changed)))
