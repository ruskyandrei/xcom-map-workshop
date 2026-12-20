"""Check the posted selection geometry against the same detached records used by mapmaker."""
import copy
import unittest

import paint_selection


def patch(x, y=0):
    n = dict(shape='patch', x0=0, x1=384, y0=0, y1=384, z0=-8, z1=3, free=1,
             mapping=dict(surfaces=dict(top=dict(mode='size', u=192, v=192, world=True))),
             look=dict(mesh='grassPlanes.grassPlaneFlat', material='GroundForest.Materials.GroundForest_Dirt', measure=1))
    return dict(actor='piece_%d' % x, generated=dict(kind='ground', version=5, ground=n),
                location=[x, y, 0], rotation=[0, 0, 0])


class Selection(unittest.TestCase):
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
