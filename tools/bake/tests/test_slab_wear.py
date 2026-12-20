"""Read back protected channels, cut edges and fracture records with painted floor tops."""
import copy
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fixtures  # noqa: E402,F401
import frac_slab  # noqa: E402
import gen_mesh  # noqa: E402
import looks  # noqa: E402
import made_split  # noqa: E402
import slab_cells  # noqa: E402
import slab_paint  # noqa: E402
import slab_wear  # noqa: E402
import surface_paint  # noqa: E402


def piece(mesh=slab_paint.WOOD, width=768):
    floor = slab_paint.FLOORS[mesh]
    actor = 'TheWorld.PersistentLevel.' + floor['actor']
    slab = dict(free=1, x0=36.25, x1=36.25+width, y0=-59.75, y1=708.25, z0=-8., z1=0.,
                seed=1, holes=[], look=dict(mesh=mesh, measure=1))
    g = dict(kind='fracSlab', version=4, slab=slab)
    stroke = dict(op='paint', layer=floor['layer'], shape='ellipse', size=[192, 192], turn=0, seed=1,
                  paths=[[[1536 if width > 1536 else 192, 96]]], strength=1, hardness=.5,
                  clip=dict(bounds=[36.25, -59.75, 36.25+width, 708.25]))
    return {'generated': g, 'surfacePaint': slab_paint.record([stroke], g),
            'from': dict(level='base', package=floor['package'], actor=actor),
            'components': [actor + '.' + floor['component']]}


def build(record):
    slab = record['generated']['slab']
    mesh = slab['look']['mesh']
    resolved = dict(slab, look=looks.resolve('slab', slab['look']), surfacePaint=record['surfacePaint'])
    for _, _, part in made_split.slab_pieces(resolved):
        built = frac_slab.build(part)
        lod = built['mesh']['lods'][0]
        before = bytes([17, 23, 255 if mesh == slab_paint.WOOD else 125, 31])
        lod['colours'] = [before] * lod['vertexCount']
        baseline = copy.deepcopy(built['mesh'])
        donor = dict(positions=np.array([[0., 0., 0.]]), slots=np.array([0]), colours=[before])
        slab_wear.apply(built, part, donor)
        data = gen_mesh.write(built['mesh'], 0)
        result = gen_mesh.read_native(data, 0, len(data), fractured=True)
        original = gen_mesh.write(baseline, 0)
        expected = gen_mesh.read_native(original, 0, len(original), fractured=True)
        yield result, expected, built['wearColours'], slab_cells.origin(part)


class SlabWear(unittest.TestCase):
    def test_owner_and_recipe(self):
        for name in slab_paint.FLOORS:
            r = piece(name)
            surface_paint.validate_document(dict(added=[r]))
            with self.assertRaisesRegex(ValueError, 'owner'):
                surface_paint.validate_document(dict(pieces=[dict(r, components=['other'])]))
            g = r['generated']
            s = r['surfacePaint']['surfaces'][0]
            s['palette']['recipe']['version'] = 2
            with self.assertRaises(ValueError):
                surface_paint.validate(r['surfacePaint'], g)
            s['palette']['recipe']['version'] = 1
            g['slab']['materials'] = {'top': {}}
            with self.assertRaises(ValueError):
                surface_paint.validate(r['surfacePaint'], g)
        surface_paint.validate_document(dict(added=[piece(slab_paint.TILE, 1536)]))
        with self.assertRaisesRegex(ValueError, '1536'):
            surface_paint.validate_document(dict(added=[piece(slab_paint.TILE, 1536.1)]))

    def test_both_arrays_preserve_under_edges_and_damage(self):
        for name in slab_paint.FLOORS:
            r = piece(name)
            r['generated']['slab']['holes'] = [dict(x0=288, x1=480, y0=384, y1=576)]
            (result, expected, colours, _), = build(r)
            for key in ['fractured', 'bounds', 'kdop']:
                self.assertEqual(result[key], expected[key])
            lod, base = result['lods'][0], expected['lods'][0]
            self.assertEqual(lod['colours'], colours)
            self.assertNotEqual(lod['colours'], base['colours'])
            for v, a, b in zip(lod['vertices'], colours, base['colours']):
                if v[1][2] != 255:
                    self.assertEqual(a, b)
                self.assertEqual(a[:2]+a[3:], b[:2]+b[3:])
            strokes = r['surfacePaint']['surfaces'][0]['strokes']
            strokes.append(dict(op='erase', **{k: v for k, v in strokes[0].items() if k not in ('op', 'layer', 'size')},
                                size=[4096, 4096]))
            (result, expected, colours, _), = build(r)
            self.assertEqual(colours, expected['lods'][0]['colours'])
            self.assertEqual(result, expected)

    def test_cut_has_matching_knots_and_same_fragments(self):
        r = piece(width=1920)
        forecast = slab_paint.forecast(r['surfacePaint'], r['generated'])
        edges = []
        vertices = 0
        for actual, expected, colours, (ox, oy) in build(r):
            for key in ['fractured', 'bounds', 'kdop']:
                self.assertEqual(actual[key], expected[key])
            lod = actual['lods'][0]
            vertices += lod['vertexCount']
            self.assertEqual(lod['colours'], colours)
            edges.append({y+oy: colours[i][2] for i, (x, y, _) in enumerate(lod['positions'])
                          if x+ox == 1536 and lod['vertices'][i][1][2] == 255})
            self.assertEqual(sum(n for _, n in lod['sections'][0]['fragments']), len(lod['indices'][1]) // 3)
        self.assertEqual(vertices, forecast['vertices'])
        self.assertEqual(len(edges), 2)
        self.assertEqual(edges[0], edges[1])
        self.assertEqual(edges[0][96], 0)

    def test_narrow_band_over_long_fragments(self):
        # A two-tile fragment can cover a whole stroke with all its corners outside the brush.
        r = piece(width=1920)
        slab = r['generated']['slab']
        slab.update(x0=0, x1=1920, y0=0, y1=768)
        stroke = r['surfacePaint']['surfaces'][0]['strokes'][0]
        stroke.update(paths=[[[0, 96], [1920, 96]]], clip=dict(bounds=[0, 0, 1920, 768]))
        samples = set()
        for actual, _, colours, (ox, oy) in build(r):
            lod = actual['lods'][0]
            for i, (x, y, _) in enumerate(lod['positions']):
                if lod['vertices'][i][1][2] == 255 and y+oy == 96:
                    self.assertEqual(colours[i][2], 0)
                    samples.add(x+ox)
        self.assertTrue(set(range(0, 1921, 96)).issubset(samples))
