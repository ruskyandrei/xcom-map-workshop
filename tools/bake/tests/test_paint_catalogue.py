"""The paint catalogue (tools/bake/looks/paint.json; made shells plan, section 5, audit A8, written by
research/evidence/made-shells-paint.py): the checked-in file is well formed (LF, one record per instance, sorted, no
folder of one computer), and every instance names as its layers only textures its shader samples: each layer a
parameter of its `sampled`, a vertex colour channel only on a layer mixed by the colour, no layer of `namedNotDrawn`
among the sampled; and the instances read before keep what was read: RocksRiver_VertPaint (F-167) draws Dirt, then
Grass by red, then Leaves by green, and never Rock; RockPlateaus_Ground, the high ground's, the same order with a rock
texture as its Dirt."""
import json
from pathlib import Path
import re
import unittest

CATALOGUE = Path(__file__).resolve().parents[1] / 'looks' / 'paint.json'
FIELDS = {'material', 'master', 'switches', 'mix', 'shaderMap', 'program', 'vertexColour', 'sampled', 'layers',
          'namedNotDrawn', 'uvChannels', 'numUserTexCoords', 'readFrom'}
MIXES = {'vertex colour', 'vertex colour and texture', 'texture mask', 'none'}


def load():
    raw = CATALOGUE.read_bytes()
    return raw, json.loads(raw.decode('utf-8'))


def by_material(data):
    return {r['material']: r for r in data['instances']}


class PaintCatalogue(unittest.TestCase):
    def test_the_file_is_well_formed(self):
        raw, data = load()
        self.assertNotIn(b'\r', raw)
        self.assertTrue(raw.endswith(b'\n'))
        self.assertTrue(data['built'].startswith('<game>'))
        self.assertIn('namedNotDrawn', data['about'])
        # no folder of one computer
        self.assertIsNone(re.search(r'[A-Za-z]:[\\/]|/Users/|/home/', raw.decode('utf-8')))
        names = [r['material'] for r in data['instances']]
        self.assertEqual(names, sorted(names))
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 5)
        for r in data['instances']:
            self.assertLessEqual(FIELDS, set(r), r['material'])
            self.assertIn(r['mix'], MIXES, r['material'])
            self.assertTrue(r['readFrom']['maps'], r['material'])

    def test_every_layer_is_one_its_shader_samples(self):
        _, data = load()
        for r in data['instances']:
            sampled = set(r['sampled'])
            layers = r['layers']
            self.assertTrue(layers, r['material'])
            self.assertEqual(layers[0]['role'], 'base', r['material'])
            for layer in layers:
                where = '%s %s' % (r['material'], layer.get('layer'))
                self.assertIn(layer['layer'], sampled, where)
                self.assertIn(layer['role'], ('base', 'over', 'whole'), where)
                channels = layer.get('channels') or []
                self.assertLessEqual(set(channels), set('RGBA'), where)
                # a channel brings a layer only where the layer mixes by the vertex colour, and says which way
                self.assertEqual(bool(channels), 'vertex colour' in (layer.get('mix') or ''), where)
                if channels:
                    self.assertEqual(set(layer['direction']), set(channels), where)
                    self.assertTrue(r['vertexColour'], where)
                self.assertLessEqual(set(layer.get('weightTextures') or []), sampled, where)
                if layer['role'] == 'over':
                    self.assertTrue(layer.get('weight'), where)
                slopes = layer.get('slopes')
                if slopes and slopes.get('range'):
                    lo, hi = slopes['range']
                    self.assertTrue(0 <= lo <= hi <= 180, where)
            for named in r['namedNotDrawn']:
                self.assertNotIn(named['layer'], sampled, r['material'])
            self.assertGreaterEqual(r['uvChannels'], 1, r['material'])

    def test_what_was_read_before(self):
        _, data = load()
        found = by_material(data)
        for name, dirt in (('RocksVertPaint.Materials.RocksRiver_VertPaint', 'chasm1_Dif'),
                           ('RockPlateaus.Materials.RockPlateaus_Ground', 'RockA_DIFF')):
            r = found[name]
            self.assertTrue(r['master'].endswith('ENV_ForestGround'), name)
            self.assertEqual([(l['layer'], l['role'], tuple(l.get('channels') or ())) for l in r['layers']],
                             [('Dirt', 'base', ()), ('Grass', 'over', ('R',)), ('Leaves', 'over', ('G',))], name)
            self.assertTrue(r['layers'][0]['texture'].endswith(dirt), name)
            self.assertIn('Rock', [n['layer'] for n in r['namedNotDrawn']], name)
            self.assertNotIn('Rock', r['sampled'], name)
            self.assertEqual(r['layers'][1]['direction'], {'R': 'more R, more of it'}, name)


if __name__ == '__main__':
    unittest.main()
