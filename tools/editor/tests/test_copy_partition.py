"""Copy objects keep parallel arrays aligned across the native and patch writers."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compiler import native_split  # noqa: E402


def copies(classes, **more):
    indices = range(len(classes))
    return {'type': 'copy', 'from': ['Actor_%d' % k for k in indices], 'classes': classes,
            'poses': [dict(location=[k + 0.5, -k, 0], rotation=[0, k, 0]) for k in indices],
            'boxes': [[k, k + 1, 1, 2, 3, 4] for k in indices], 'labels': ['p%d' % k for k in indices], **more}


class CopyPartition(unittest.TestCase):
    def split(self, obj):
        spec = dict(objects=[obj])
        original = deepcopy(spec)
        patch, native = native_split(spec)
        self.assertEqual(spec, original)
        return patch['objects'], native

    def test_all_native_and_no_optional_arrays(self):
        patch, native = self.split(copies(['XComLevelActor'] * 40))
        self.assertEqual(patch, [])
        self.assertEqual([c['label'] for c in native['copies']], ['p%d' % k for k in range(40)])
        self.assertTrue(all('ladder' not in c for c in native['copies']))

    def test_all_retained_without_groups(self):
        obj = copies(['XComInteractiveLevelActor'] * 3)
        patch, native = self.split(obj)
        self.assertEqual(native['copies'], [])
        self.assertEqual(patch, [dict(obj, location=obj['poses'][0]['location'])])

    def test_a_late_non_native_member_keeps_its_group_and_the_other_rows_stay_in_order(self):
        regular, other = 'XComLevelActor', 'XComInteractiveLevelActor'
        ladder = dict(foot=[1, 2, 0], top=[1, 2, 2])
        slots = [dict(slot=0, material=dict(path='Kit.Wood'))]
        obj = copies([regular, regular, other, regular, other, other],
                     breakGroups=[3, 8, 7, 0, 3, 0], wallGroups=[0, 0, 7, 0, 0, 0],
                     breakOriginals=[dict(name='A', group=3), dict(name='B', group=8)],
                     families=['', 'ladder', '', '', '', ''], assemblies=['', 'move', '', '', '', ''],
                     assemblyMoves=[dict(id='move'), dict(id='absent')], ladders=[None, ladder, None, None, None, None],
                     durability=[None, None, None, 0, None, None], flags=[None, None, None, {'cover': False}, None, None],
                     materialSlots=[None, None, None, slots, None, None],
                     generated=[None, None, None, {'kind': 'ground', 'paint': [1]}, None, None])
        patch, native = self.split(obj)
        retained, = patch
        self.assertEqual(retained['breakOriginals'], [dict(name='A', group=3)])
        self.assertNotIn('assemblyMoves', retained)
        for key, values in obj.items():
            if isinstance(values, list) and len(values) == 6:
                self.assertEqual(retained[key], [values[i] for i in (0, 4, 5)], key)
        self.assertEqual(native['assemblies'], [dict(id='move')])
        self.assertEqual(native['breakOriginals'], [dict(name='B', group=8)])
        self.assertEqual([c['label'] for c in native['copies']], ['p1', 'p2', 'p3'])
        a, b, c = native['copies']
        self.assertEqual((a['ladder'], a['family'], a['assembly']), (ladder, 'ladder', 'move'))
        self.assertEqual((b['wallGroup'], b['breakGroup']), (7, 7))
        self.assertNotIn('ladder', b)
        self.assertEqual((c['durability'], c['materialSlots'], c['flags'], c['generated']),
                         (0, slots, obj['flags'][3], obj['generated'][3]))
