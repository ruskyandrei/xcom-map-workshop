"""Ground shell charts retain their procedural baseline, position and split ownership."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fixtures  # noqa: E402,F401
import made_shell  # noqa: E402
import shell_paint  # noqa: E402
import surface_paint  # noqa: E402
from test_made_shell_ground import mound  # noqa: E402

SKIN = dict(look=dict(mesh=surface_paint.MESH, material=surface_paint.MATERIAL, map='CLrgScout_Stonewall'),
            map=dict(mode='flat', repeat=192), paint=dict(level='0d00ef77', steep='0d008877',
                                                        edge=dict(colour='0d003377', z=30, blend=12)))
PLATE = dict(kind='plate', outline=[[0, 0], [384, 0], [384, 384], [0, 384]], z0=-8, z1=32)
STROKE = dict(op='paint', layer='earth', shape='ellipse', size=[192, 192], strength=1, hardness=.5,
              turn=0, seed=2, paths=[[[192, 192]]], clip=dict(bounds=[-10, -10, 768, 768]))


def record(*strokes, part=0):
    data = surface_paint.record(list(strokes))
    data['surfaces'][0]['chart'] = 'part:%d:skin:0:top' % part
    return data


def shape(*parts):
    return dict(role='ground', skins=[copy.deepcopy(SKIN)], parts=list(parts))


def request(shell):
    return dict(kind='shell', version=1, shell=shell)


def top(faces, part=0):
    return {point: colour for p in faces.polys if p['chart'][1:] == (part, 'top')
            for point, colour in zip(p['points'], p['colours'])}


class ShellPaint(unittest.TestCase):
    def test_plate_dab_samples_refined_middle_and_leaves_lower_chart_and_collision_alone(self):
        shell = shape(PLATE, dict(PLATE, at=[0, 0, 128]))
        before = made_shell.faces_of(shell)
        paint = record(STROKE, part=1)
        data = dict(shell, surfacePaint=paint)
        after = made_shell.faces_of(data)
        self.assertEqual(top(before), top(after))
        self.assertEqual(top(after, 1)[(192, 192, 160)][2], 0)
        self.assertTrue(all(c[0] == 13 and c[3] == 119 for c in top(after, 1).values()))
        self.assertEqual(made_shell.solids(data), made_shell.solids(shell))
        output = made_shell.build(data)
        forecast = shell_paint.forecast(paint, request(shell))
        self.assertEqual(forecast['vertices'], output['counts']['vertices'])
        self.assertEqual(forecast['triangles'], output['counts']['triangles'])
        self.assertEqual([c['chart'] for c in shell_paint.charts(request(shell), triangles=True)],
                         ['part:0:skin:0:top', 'part:1:skin:0:top'])

    def test_rough_mound_erase_reveals_each_procedural_vertex(self):
        shell = shape(dict(mound(), rough=dict(layers=[dict(grain=128, depth=1.5)])))
        old = top(made_shell.faces_of(shell))
        self.assertGreater(len(set(old.values())), 3)
        fill = dict(op='fill', layer='leaves', clip=STROKE['clip'])
        erase = {k: v for k, v in dict(STROKE, op='erase', size=[2048, 2048]).items() if k != 'layer'}
        recovered = top(made_shell.faces_of(dict(shell, surfacePaint=record(fill, erase))))
        self.assertEqual(old, {k: recovered[k] for k in old})

    def test_splits_read_same_final_bytes(self):
        shell = dict(shape(mound()), surfacePaint=record(dict(STROKE, layer='leaves')))
        with patch.object(made_shell, 'CUT_VERTICES', 800):
            pieces = made_shell.build_all(shell)
        self.assertGreater(len(pieces), 1)
        seen = {}
        shared = set()
        for i, out in enumerate(pieces):
            lod = out['mesh']['lods'][0]
            for point, colour in zip(lod['positions'], lod['colours']):
                if point in seen and seen[point][0] != i and point[2] > 20:
                    self.assertEqual(colour, seen[point][1])
                    shared.add(point)
                seen[point] = i, colour
        self.assertTrue(shared)

    def test_wrong_chart_or_skin_and_duplicate_rejected(self):
        shell = shape(PLATE)
        paint = record(STROKE)
        repeated = dict(paint, surfaces=paint['surfaces'] * 2)
        for data, target in [(repeated, shell), (paint, dict(shell, role='structure')), (record(STROKE, part=1), shell),
                             (paint, dict(shell, skins=[dict(SKIN, look=dict(SKIN['look'], mesh='Other'))]))]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                surface_paint.validate(data, request(target))
