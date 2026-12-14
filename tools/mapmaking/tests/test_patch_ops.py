"""A project document compared and changed as data (patch_ops.py): the whole-document diff, and each patch operation's
change, what it says and what it refuses. No server, no file."""
import copy
import unittest

import patch_fixtures as pf
import patch_ops as ops
from patch_ops import PatchError

ID = '5005037f-f7ac-4287-97f6-d1cab95360f9'
PL = pf.PL


def doc(**changes):
    return pf.project(ID, **changes)


def actor(d, short):
    return next(r for r in d['added'] if r['actor'].endswith(short))


class Diff(unittest.TestCase):
    def test_every_key_is_compared_and_the_servers_keys_are_said_apart(self):
        old = dict(doc(), revision=3, savedAt='2026-12-01T10:00:00Z', created='2026-11-30T09:00:00Z')
        new = copy.deepcopy(old)
        new.update(revision=5, savedAt='2026-12-02T10:00:00Z')
        actor(new, 'XComDestructibleActor_20_copy1')['location'] = [109.37, 189.5, 0]
        new['added'].append(pf.piece(7, 'XComDestructibleActor_40', [0, 0, 0]))
        new['added'] = [r for r in new['added'] if not r['actor'].endswith('_copy6')]
        new['overrides'].append(dict(target=dict(package='URB_Bar', level='base', actor=PL + 'Emitter_77'), deleted=True))
        new['groups'][0]['breakTogether'] = True
        new['buildings'][0]['name'] = 'Big workshop'
        new['landingZones'][0]['direction'] = 'east'
        new['missions'] = [dict(record=0), dict(kind='TerrorSite')]
        new['sun']['light']['brightness'] = 3.5
        new['picture'] = dict(sha256='b' * 64)
        new['someNewKey'] = [1, 2]                  # a key nothing knows is still listed
        found = ops.diff(old, new)
        self.assertEqual(set(found['metadata']), {'revision', 'savedAt'})
        parts = {(c['part'], c['change']) for c in found['changes']}
        for expected in (('added', 'moved'), ('added', 'added'), ('added', 'removed'), ('overrides', 'deleted'),
                         ('groups', 'changed'), ('buildings', 'changed'), ('landingZones', 'changed'), ('missions', 'added'),
                         ('sun', 'changed'), ('picture', 'added'), ('someNewKey', 'added')):
            self.assertIn(expected, parts)
        moved = next(c for c in found['changes'] if c['change'] == 'moved')
        self.assertEqual(moved['delta'], [13.37, -2.5, 0])         # an off-grid move is said exactly
        self.assertEqual(next(c for c in found['changes'] if c['part'] == 'sun')['id'], 'sun.light.brightness')
        effect = next(c for c in found['changes'] if c['part'] == 'overrides')
        self.assertEqual(effect['kind'], 'effect')
        self.assertIn('no difference of content', ops.summary(ops.diff(old, dict(old, revision=9))))
        self.assertTrue(ops.same_content(old, dict(old, revision=9, savedAt='x')))
        self.assertFalse(ops.same_content(old, new))

    def test_each_line_of_the_projects_own_things_says_once_what_happened(self):
        old = doc()
        new = copy.deepcopy(old)
        actor(new, 'XComDestructibleActor_20_copy1')['location'] = [109.37, 189.5, 0]
        new['added'].append(pf.piece(7, 'XComDestructibleActor_40', [0, 0, 0]))
        gone = actor(old, '_copy6')
        new['added'] = [r for r in new['added'] if r is not actor(new, '_copy6')]
        said = {c['change']: c['text'] for c in ops.diff(old, new)['changes'] if c['part'] == 'added'}
        self.assertEqual(said['removed'], 'the project\'s piece %s removed (was at %s)' % (gone['actor'].rsplit('.', 1)[-1], ops._place(gone)))
        self.assertTrue(said['added'].startswith('a new piece XComDestructibleActor_40_copy7 at (0, 0, 0)'), said['added'])
        self.assertTrue(said['moved'].startswith('the project\'s piece XComDestructibleActor_20_copy1 moved by ('), said['moved'])
        # (before, the project's `added` list's name was said as a verb: "added piece X removed")
        self.assertFalse([t for t in said.values() if t.startswith('added ')])

    def test_a_record_of_another_shape_is_still_compared(self):
        old, new = doc(), doc(added='not a list')
        found = ops.diff(old, new)
        self.assertEqual([c['part'] for c in found['changes']], ['added'])


class Operations(unittest.TestCase):
    def test_pair_cover_makes_a_group_of_its_own(self):
        d = doc()
        out = ops.pair_cover(d, 'CoverBlock_copy4', ['XComDestructibleActor_20_copy1'])
        self.assertIsNot(out.doc, d)
        self.assertEqual(len(d['groups']), 1)                        # the document given is not changed
        groups = out.doc['groups']
        # the crate left its old group, which ended with one member left
        self.assertEqual(len(groups), 1)
        self.assertTrue(groups[0]['breakTogether'])
        self.assertEqual({m['added'] for m in groups[0]['members']}, {PL + 'CoverBlock_copy4', PL + 'XComDestructibleActor_20_copy1'})
        # the same request again changes nothing
        self.assertEqual(ops.pair_cover(out.doc, 'CoverBlock_copy4', ['XComDestructibleActor_20_copy1']).doc, out.doc)
        # a base map's own piece is a member by its target
        base = ops.pair_cover(d, 'CoverBlock_copy4', ['base:XComDestructibleActor_9']).doc
        self.assertIn(dict(package='URB_Bar', level='base', actor=PL + 'XComDestructibleActor_9'), base['groups'][-1]['members'] +
                      base['groups'][0]['members'])

    def test_pair_cover_refuses_what_cannot_break_together(self):
        d = doc()
        for block, pieces, code in (('XComDestructibleActor_20_copy1', ['XComDestructibleActor_22_copy6'], 'not-cover'),
                                    ('CoverBlock_copy4', ['XComLevelActor_44_copy3'], 'not-breakable'),
                                    ('CoverBlock_copy4', ['XComFracLevelActor_7_copy5'], 'fractured'),
                                    ('CoverBlock_copy4', ['base:StaticMeshActor_105'], 'deleted'),
                                    ('CoverBlock_copy4', ['Nothing_copy9'], 'no-piece')):
            with self.subTest(pieces=pieces):
                with self.assertRaises(PatchError) as refused:
                    ops.pair_cover(d, block, pieces)
                self.assertEqual(refused.exception.code, code)
        floor = doc()
        actor(floor, 'CoverBlock_copy4')['cover']['type'] = 'floor'
        with self.assertRaises(PatchError):
            ops.pair_cover(floor, 'CoverBlock_copy4', ['XComDestructibleActor_20_copy1'])

    def test_faces_on_free_walls_only(self):
        out = ops.faces(doc(), walls=['XComFracLevelActor_7_copy5'], a='B')
        self.assertEqual(actor(out.doc, '_copy5')['generated']['wall']['sides'], dict(A='B'))
        back = ops.faces(out.doc, look='Brick', a='A', b='B')
        self.assertNotIn('sides', actor(back.doc, '_copy5')['generated']['wall'])   # its own sides: written as nothing
        old = doc(added=[pf.made_wall(5, [0, 0, 0], free=False)])
        with self.assertRaises(PatchError) as refused:
            ops.faces(old, walls=['XComFracLevelActor_7_copy5'], a='B')
        self.assertEqual(refused.exception.code, 'not-free')
        with self.assertRaises(PatchError):
            ops.faces(doc(), walls=['XComFracLevelActor_7_copy5'])

    def test_move_keeps_continuous_values_and_assemblies(self):
        out = ops.move(doc(), {'XComDestructibleActor_20_copy1': [13.37, -2.5, 0.0], 'XComDestructibleActor_31_copy2': [0.1, 0.2, 0]})
        self.assertEqual(actor(out.doc, '_20_copy1')['location'], [109.37, 189.5, 0])
        # the car's other part moves with it, by the same amount, and nothing is put on a tile
        self.assertEqual(actor(out.doc, '_31_copy2')['location'], [480.1, 96.2, 0])
        self.assertEqual(actor(out.doc, '_44_copy3')['location'], [480.1, 96.2, 0])
        self.assertTrue(any('group' in w for w in out.warnings))     # the crate's group keeps its other member
        with self.assertRaises(PatchError):
            ops.move(doc(), {'XComDestructibleActor_31_copy2': [1, 0, 0], 'XComLevelActor_44_copy3': [2, 0, 0]})
        with self.assertRaises(PatchError):
            ops.parse_delta('1,2')

    def test_delete_base(self):
        d = doc(groups=[dict(id='g1', locked=True, breakTogether=False,
                             members=[dict(package='URB_Bar', level='base', actor=PL + 'Emitter_77'),
                                      dict(added=PL + 'XComDestructibleActor_20_copy1')])])
        out = ops.delete_base(d, ['Emitter_77', 'StaticMeshActor_105'])
        deleted = [o for o in out.doc['overrides'] if o['target']['actor'] == PL + 'Emitter_77']
        self.assertEqual(deleted, [dict(target=dict(package='URB_Bar', level='base', actor=PL + 'Emitter_77'), deleted=True)])
        self.assertEqual(out.doc['groups'], [])                          # the group ended with one member left
        self.assertTrue(any('already' in line for line in out.done))
        with self.assertRaises(PatchError):
            ops.delete_base(d, ['XComDestructibleActor_20_copy1'])       # an added piece is not the map's own

    def test_merge_buildings(self):
        d = doc(groups=[dict(id='g1', locked=True, breakTogether=False, members=[dict(building='b1'), dict(building='b2')])])
        out = ops.merge_buildings(d, 'Workshop', 'Shed', name='Works')
        (merged,) = out.doc['buildings']
        self.assertEqual(merged['name'], 'Works')
        self.assertEqual([len(f['boxes']) for f in merged['floors']], [2, 1])
        self.assertEqual(out.doc['groups'], [])                          # its group named one building twice: it ended
        with self.assertRaises(PatchError):
            ops.merge_buildings(d, 'Workshop', 'Workshop')

    def test_to_grid_says_each_move(self):
        d = doc()
        actor(d, '_20_copy1')['location'] = [109.37, 189.5, 3]
        actor(d, '_20_copy1')['rotation'] = [0, 16000, 0]
        out = ops.to_grid(d, ['XComDestructibleActor_20_copy1'], origin=[0, 0, 0], yaw_step=90)
        self.assertEqual(actor(out.doc, '_20_copy1')['location'], [96, 192, 3])
        self.assertEqual(actor(out.doc, '_20_copy1')['rotation'], [0, 16384, 0])
        self.assertIn('109.37', out.done[0])
        middle = ops.to_grid(d, ['XComDestructibleActor_20_copy1'], origin=[0, 0], offset=48, z_step=64)
        self.assertEqual(actor(middle.doc, '_20_copy1')['location'], [144, 144, 0])
        car = ops.to_grid(doc(), ['XComDestructibleActor_31_copy2'], origin=[10, 0])
        self.assertEqual(actor(car.doc, '_44_copy3')['location'], [490, 96, 0])  # its other part moves with it


class CarryEdits(unittest.TestCase):
    def setUp(self):
        self.base = dict(doc(), revision=4)
        self.edited = copy.deepcopy(self.base)
        actor(self.edited, '_20_copy1')['location'] = [109.37, 189.5, 0]           # an off-grid move by hand
        self.edited['missions'] = [dict(record=0), dict(kind='TerrorSite')]
        self.edited['added'].append(pf.piece(9, 'XComDestructibleActor_50', [10, 20, 0]))
        self.edited['nextSerial'] = 9

    def test_by_id_and_by_place(self):
        target = copy.deepcopy(self.base)
        target['added'].append(pf.piece(7, 'XComDestructibleActor_60', [0, 0, 0]))    # the candidate's own new piece
        target['nextSerial'] = 7
        out = ops.carry_edits(self.base, self.edited, target)
        self.assertEqual(actor(out.doc, '_20_copy1')['location'], [109.37, 189.5, 0])
        self.assertEqual(out.doc['missions'], self.edited['missions'])
        added = [r for r in out.doc['added'] if r.get('from', {}).get('actor', '').endswith('XComDestructibleActor_50')]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]['actor'], PL + 'XComDestructibleActor_50_copy8')     # the candidate's next serial
        self.assertEqual(out.doc['nextSerial'], 8)
        self.assertEqual(out.left, [])
        # a regenerated candidate: new ids, the same pieces at the same places
        regenerated = copy.deepcopy(self.base)
        for k, r in enumerate(regenerated['added']):
            r['id'] = '11111111-0000-4000-8000-%012d' % k
        out = ops.carry_edits(self.base, self.edited, regenerated)
        self.assertEqual(actor(out.doc, '_20_copy1')['location'], [109.37, 189.5, 0])
        self.assertTrue(any('matched by place' in line for line in out.done))

    def test_an_edit_the_candidate_changed_too_is_left(self):
        target = copy.deepcopy(self.base)
        actor(target, '_20_copy1')['location'] = [0, 0, 0]
        target['missions'] = [dict(record=1)]
        out = ops.carry_edits(self.base, self.edited, target)
        self.assertEqual(actor(out.doc, '_20_copy1')['location'], [0, 0, 0])
        self.assertEqual(out.doc['missions'], [dict(record=1)])
        self.assertEqual(len(out.left), 2)

    def test_the_picture_chosen_by_hand(self):
        self.edited['picture'] = dict(sha256='c' * 64)
        out = ops.carry_edits(self.base, self.edited, copy.deepcopy(self.base))
        self.assertEqual(out.picture, 'c' * 64)
        self.assertEqual(out.doc['picture'], dict(sha256='c' * 64))


class Groups(unittest.TestCase):
    def test_prune_as_the_page_does(self):
        groups = [dict(id='outer', locked=True, breakTogether=False, members=[dict(group='inner'), dict(added='a')]),
                  dict(id='inner', locked=True, breakTogether=False, members=[dict(added='b')])]
        out = ops.prune_groups(groups)
        # the inner group ended; its last member took its place in the outer one
        self.assertEqual([g['id'] for g in out], ['outer'])
        self.assertEqual(sorted(m['added'] for m in out[0]['members']), ['a', 'b'])


if __name__ == '__main__':
    unittest.main()
