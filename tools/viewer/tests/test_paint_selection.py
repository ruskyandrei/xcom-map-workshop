"""Check the posted selection geometry against the same detached records used by mapmaker."""
import copy
import unittest

import paint_selection
import shell_paint_preview


def patch(x, y=0):
    n = dict(shape='patch', x0=0, x1=384, y0=0, y1=384, z0=-8, z1=3, free=1,
             mapping=dict(surfaces=dict(top=dict(mode='size', u=192, v=192, world=True))),
             look=dict(mesh='grassPlanes.grassPlaneFlat', material='GroundForest.Materials.GroundForest_Dirt', measure=1))
    return dict(actor='piece_%d' % x, generated=dict(kind='ground', version=5, ground=n),
                location=[x, y, 0], rotation=[0, 0, 0])


class Selection(unittest.TestCase):
    def test_shell_chart_enumeration_separates_stacked_skins(self):
        part = dict(kind='plate', outline=[[0, 0], [96, 0], [96, 96], [0, 96]], z0=0, z1=4)
        skin = dict(look=patch(0)['generated']['ground']['look'])
        shell = dict(role='ground', skins=[skin], parts=[part, dict(part, at=[10, 20, 64])])
        request = dict(generated=dict(kind='shell', version=1, shell=shell))
        low, high = shell_paint_preview.preview(request)['charts']
        self.assertNotEqual(low['chart'], high['chart'])
        self.assertEqual(high['bounds'], [10, 20, 106, 116])
        self.assertEqual(len(high['triangles']), 2)
        self.assertEqual({v for abc in high['triangles'] for v in abc[2::3]}, {68})
        with self.assertRaises(ValueError):
            shell_paint_preview.preview(dict(request, user='bad'))

    def test_offsets_only_or_local_history(self):
        body = dict(pieces=[patch(0), patch(384)])
        self.assertEqual(paint_selection.preview(body), dict(offsets=[[0, 0], [384, 0]]))
        body['stroke'] = dict(op='paint', layer='earth', shape='ellipse', size=[192, 192], strength=1,
                              hardness=.5, turn=0, seed=2, paths=[[[350, 150]]])
        original = copy.deepcopy(body)
        got = paint_selection.preview(body)
        self.assertEqual(body, original)
        right = got['pieces'][1]
        self.assertNotIn('components', right)
        self.assertEqual(right['surfacePaint']['surfaces'][0]['strokes'][0]['paths'], [[[-34, 150]]])
        self.assertEqual(paint_selection.preview(dict(pieces=got['pieces'], stroke=dict(op='reset')))['pieces'], body['pieces'])

    def test_reject_invalid_selection(self):
        for body in [None, {}, dict(pieces=[]), dict(pieces=[patch(0), patch(384, 1)]),
                     dict(pieces=[patch(0), patch(384)], stroke={}), dict(pieces=[patch(0), dict(patch(384), rotation='x')])]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                paint_selection.preview(body)
