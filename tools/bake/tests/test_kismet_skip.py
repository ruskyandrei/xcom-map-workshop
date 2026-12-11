"""A Long War patch level's script switched off, or some of its changes cut out of it, in a copy of the level
(tools/bake/kismet_skip.py; the patch levels plan, Part E3): on levels made up here (a change in the middle of a branch,
at a branch's end, the first after the event, two in a row, a fork after a change, a whole script with two events off)
and on copies of the install's patch_bar (the fences' change off: the ladders' and the dumpster blocks' ops still run,
the fences' don't; the dumpster blocks' change off: the link into it re-pointed at the fences') and patch_trainyard (a
change with three next: its way in re-pointed at the first, two links added for the others). Each copy is written,
read back by kismet_skip.verify and by the export's reader (tools/viewer/patch_script.py), which reads the copy's
script with the change gone. The edits are those the compiler writes (tools/editor/patch_edits.py fold: two changes in
a row as one edit), made here from the reader's records."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
sys.path.insert(0, str(TOOLS / 'tests'))
import kismet_skip  # noqa: E402
import labpaths  # noqa: E402
import lighting_records as lighting  # noqa: E402
import package_grow  # noqa: E402
import patch_script  # noqa: E402
from shared_fixtures import made_up_package  # noqa: E402

BAR, NO_BAR = labpaths.install_map('patch_bar')
YARD, NO_YARD = labpaths.install_map('patch_trainyard')
ACTIONS = patch_script.load_actions()
EVENT = 'SeqEvent_LevelLoaded_0'
PROPS = ['InputLinks', 'OutputLinks', 'Links', 'LinkedOp', 'InputLinkIdx', 'ArrayProperty', 'ObjectProperty', 'IntProperty',
         'World', 'Level', 'Sequence', 'TheWorld', 'PersistentLevel', 'Main_Sequence']


def made_up_level(folder, ops, name='patch_madeup'):
    """A patch level made up from `ops` ({short name: (class, [[target or (target, input)] per output], inputs)}):
    TheWorld.PersistentLevel.Main_Sequence holding them, each saving its input links (that many, empty), its output
    links (each link a LinkedOp and an InputLinkIdx) and no variable, and an empty actor list. Written to
    <folder>/<name>.upk; returns the path."""
    names = list(ops)
    world, level, main = 1, 2, 3
    index = {n: 4 + k for k, n in enumerate(names)}
    table = ['None', 'Core', 'Engine', 'Package', 'Class', 'World', 'Level', 'Sequence'] \
        + list(dict.fromkeys(c for c, _, _ in ops.values())) + ['TheWorld', 'PersistentLevel', 'Main_Sequence'] + names
    table += [p for p in PROPS if p not in table]
    at = {n: i for i, n in enumerate(table)}
    fname = lambda n: struct.pack('<ii', at[n], 0)  # noqa: E731

    def tag(prop, kind, value):
        return fname(prop) + fname(kind) + struct.pack('<ii', len(value), 0) + value

    def array(prop, elements):
        return tag(prop, 'ArrayProperty', struct.pack('<i', len(elements)) + b''.join(elements))

    def body(cls, outputs, inputs):
        out = struct.pack('<i', 0)
        if inputs is not None:
            out += array('InputLinks', [fname('None')] * inputs)
        rows = []
        for links in outputs:
            each = []
            for t in links:
                target, way = (t, 0) if isinstance(t, str) else t
                each.append(tag('LinkedOp', 'ObjectProperty', struct.pack('<i', index[target]))
                            + tag('InputLinkIdx', 'IntProperty', struct.pack('<i', way)) + fname('None'))
            rows.append(array('Links', each) + fname('None'))
        return out + array('OutputLinks', rows) + fname('None')
    objects = [('World', 'TheWorld', 0, struct.pack('<i', 0) + fname('None')),
               ('Level', 'PersistentLevel', world, struct.pack('<i', 0) + fname('None') + struct.pack('<ii', level, 0)),
               ('Sequence', 'Main_Sequence', level, struct.pack('<i', 0) + fname('None'))]
    objects += [(cls, n, main, body(cls, outputs, inputs)) for n, (cls, outputs, inputs) in ops.items()]
    data, _ = made_up_package(objects, extra_names=[n for n in table if n not in ('None', 'Core', 'Engine', 'Package', 'Class')])
    path = Path(folder) / ('%s.upk' % name)
    path.write_bytes(data)
    return path


def event(*targets, outputs=3):
    """A Level Loaded event whose `outputs` outputs each lead to `targets`."""
    return ('SeqEvent_LevelLoaded', [list(targets)] * outputs, None)


def op(cls, *targets, inputs=1):
    return (cls, [list(targets)], inputs)


def edit(changes, *ids):
    """The edit that cuts the changes `ids` (records of the reader) in a row, as the compiler folds them: the first's
    entry, the last's next, every op of them."""
    first, last = changes[ids[0]], changes[ids[-1]]
    return dict(id=ids[0], folds=list(ids[1:]), entry=first['entry'], next=last['next'],
                ops=[o for i in ids for o in changes[i]['ops']])


class Cut:
    """Make the level, read its changes, cut, write, read back (kismet_skip.verify) and read the copy's script."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def read(self, path):
        p = lighting.Package(path)
        return p, patch_script.read(p, ACTIONS)

    def cut(self, src, edits):
        p = lighting.Package(src)
        g = package_grow.Grower(str(src))
        record = kismet_skip.skip(g, p, edits)
        dst = Path(self.tmp.name) / ('%s_cut.upk' % Path(src).stem)
        g.write(str(dst))
        q = lighting.Package(dst)
        return q, kismet_skip.verify(q, p, record)


class MadeUp(Cut, unittest.TestCase):
    # event -> hide (A) -> scale (B) -> remove (C) -> sight (D): one branch of four changes, each of its own class
    LINE = {EVENT: event('A'), 'A': op('SeqAct_ToggleHide', 'B'), 'B': op('SeqAct_SetScale3D', 'C'),
            'C': op('SeqAct_RemoveActor', 'D'), 'D': op('SeqAct_SetLOSBlocking')}

    def changes(self, ops):
        path = made_up_level(self.tmp.name, ops)
        _, record = self.read(path)
        self.assertFalse(record['whole'], record['why'])
        return path, {c['id']: c for c in record['changes']}

    def flow(self, q):
        edges, events = kismet_skip.flow(q)
        return {a: sorted(t for t, _ in ts) for a, ts in edges.items() if ts}, kismet_skip.reached(edges, events)

    def test_a_change_in_the_middle_of_a_branch_is_passed_by(self):
        path, changes = self.changes(self.LINE)
        self.assertEqual([(c['id'], [n['op'] for n in c['next']]) for c in changes.values()],
                         [('A', ['B']), ('B', ['C']), ('C', ['D']), ('D', [])])
        q, record = self.cut(path, dict(skip=[edit(changes, 'B')]))
        edges, reached = self.flow(q)
        self.assertEqual((edges['A'], reached), (['C'], {'A', 'C', 'D'}))
        self.assertEqual(record['unreached'], ['B'])
        row, = record['links']
        self.assertEqual((row['from'], row['link'], row['was'], row['now'], row['input']), ('A', 0, 'B', 'C', 0))
        _, again = self.read(q.path)
        self.assertEqual([c['id'] for c in again['changes']], ['A', 'C', 'D'])

    def test_a_change_at_a_branchs_end_is_cut_with_its_link_none(self):
        path, changes = self.changes(self.LINE)
        q, record = self.cut(path, dict(skip=[edit(changes, 'D')]))
        edges, reached = self.flow(q)
        self.assertNotIn('C', edges)
        self.assertEqual(reached, {'A', 'B', 'C'})
        # the link stays, its LinkedOp None and its input kept: the copy saves as many links as before
        walked = {o.short: o for o in patch_script.walk(q).ops.values()}
        self.assertEqual(walked['C'].outputs, [[]])
        self.assertEqual(record['links'][0]['now'], None)

    def test_the_first_change_after_the_event_is_cut_on_each_of_its_outputs(self):
        path, changes = self.changes(self.LINE)
        self.assertEqual(len(changes['A']['entry']), 3)
        q, record = self.cut(path, dict(skip=[edit(changes, 'A')]))
        edges, reached = self.flow(q)
        self.assertEqual((edges[EVENT], reached), (['B', 'B', 'B'], {'B', 'C', 'D'}))
        self.assertEqual(len(record['links']), 3)

    def test_two_changes_in_a_row_are_cut_as_one_edit_and_not_by_two(self):
        path, changes = self.changes(self.LINE)
        q, record = self.cut(path, dict(skip=[edit(changes, 'B', 'C')]))
        edges, reached = self.flow(q)
        self.assertEqual((edges['A'], reached), (['D'], {'A', 'D'}))
        self.assertEqual(sorted(record['unreached']), ['B', 'C'])
        # each cut alone (the second's link lies in an op the first cut leaves unreached): the read-back refuses it
        with self.assertRaisesRegex(ValueError, 'still reaches C, of a change it cuts'):
            self.cut(path, dict(skip=[edit(changes, 'B'), edit(changes, 'C')]))

    def test_a_fork_after_a_change_is_kept_by_links_added_to_its_way_in(self):
        # event -> A -> B, which forks to C and D (and to E at its input 1); B off: A's link to B leads to C and one
        # link to D and one to E's input 1 are added after it
        ops = {EVENT: event('A', outputs=1), 'A': op('SeqAct_ToggleHide', 'B'),
               'B': op('SeqAct_SetScale3D', 'C', 'D', ('E', 1)), 'C': op('SeqAct_RemoveActor'),
               'D': op('SeqAct_SetLOSBlocking'), 'E': op('SeqAct_SetCover', inputs=2)}
        path, changes = self.changes(ops)
        self.assertEqual(changes['B']['next'], [dict(op='C', input=0), dict(op='D', input=0), dict(op='E', input=1)])
        q, record = self.cut(path, dict(skip=[edit(changes, 'B')]))
        walked = {o.short: o for o in patch_script.walk(q).ops.values()}
        self.assertEqual([(k, q.name(t).rsplit('.', 1)[-1], way) for k, t, way in walked['A'].outputs[0]],
                         [(0, 'C', 0), (1, 'D', 0), (2, 'E', 1)])
        self.assertEqual(self.flow(q)[1], {'A', 'C', 'D', 'E'})
        self.assertEqual(record['links'][0]['added'], [dict(op='D', input=0), dict(op='E', input=1)])
        _, again = self.read(q.path)
        self.assertEqual(sorted(c['id'] for c in again['changes']), ['A', 'C', 'D', 'E'])
        # a next whose input the op lacks, or that is no op: refused before anything is written
        bad = edit(changes, 'B')
        for wrong, words in ((dict(op='E', input=2), 'has 2 inputs'), (dict(op='Z', input=0), 'no op'),
                             (dict(op=EVENT, input=0), 'has 0 inputs')):
            with self.assertRaisesRegex(ValueError, words):
                self.cut(path, dict(skip=[dict(bad, next=[wrong])]))
        # an entry that leads elsewhere than the export read: the level is not the export's
        with self.assertRaisesRegex(ValueError, 'not the one the export read'):
            self.cut(path, dict(skip=[dict(bad, entry=[dict(bad['entry'][0], to='C')])]))

    def test_a_whole_script_off_switches_off_both_its_events(self):
        ops = {EVENT: event('A', outputs=1), 'SeqEvent_RemoteEvent_0': ('SeqEvent_RemoteEvent', [['B']], None),
               'A': op('SeqAct_ToggleHide'), 'B': op('SeqAct_SetScale3D')}
        path = made_up_level(self.tmp.name, ops)
        _, record = self.read(path)
        self.assertEqual((record['whole'], record['why'], len(record['events'])), (True, 'events', 2))
        q, rec = self.cut(path, dict(off=True, events=record['events']))
        self.assertEqual(rec['reached'], dict(source=2, copy=0))
        for e in record['events']:
            self.assertFalse(q.effective(q.by_name['TheWorld.PersistentLevel.' + e], 'bEnabled', True))
        # one of them left on: the read-back refuses the copy
        with self.assertRaisesRegex(ValueError, 'still runs'):
            self.cut(path, dict(off=True, events=record['events'][:1]))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Bar(Cut, unittest.TestCase):
    DUMPSTERS, LADDERS, FENCES = 'SeqAct_AddDestructibleActorEvent_2', 'SeqAct_SetScale3D_1', 'SeqAct_SetLOSBlocking_0'

    def setUp(self):
        super().setUp()
        _, record = self.read(BAR)
        self.changes = {c['id']: c for c in record['changes']}

    def test_the_fences_off_leave_the_ladders_and_the_blocks_running(self):
        q, record = self.cut(BAR, dict(skip=[edit(self.changes, self.FENCES)]))
        edges, events = kismet_skip.flow(q)
        reached = kismet_skip.reached(edges, events)
        self.assertFalse(reached & set(self.changes[self.FENCES]['ops']))
        self.assertTrue(set(self.changes[self.LADDERS]['ops']) | set(self.changes[self.DUMPSTERS]['ops']) <= reached)
        self.assertEqual(sorted(record['unreached']), sorted(self.changes[self.FENCES]['ops']))
        _, again = self.read(q.path)
        self.assertEqual(sorted(c['id'] for c in again['changes']), [self.DUMPSTERS, self.LADDERS])
        # four bytes written, nothing resized: the copy's op is as long as the source's
        p = lighting.Package(BAR)
        i = p.by_name['TheWorld.PersistentLevel.Main_Sequence.SeqAct_AddDestructibleActorEvent_1']
        self.assertEqual(q.exports[i - 1]['size'], p.exports[i - 1]['size'])
        # the upk tools' reader of links takes the None link as none (tools/upk/kismet_links.py)
        import kismet_links
        import upkinfo
        from props import props_start
        for path, want in ((BAR, ['SeqAct_GetAllActors_1']), (q.path, [])):
            b, h = upkinfo.load(str(path))
            names, imps, exps = upkinfo.tables(b, h)
            kp, e = kismet_links.P(b, names, imps, exps), exps[i - 1]
            d, _ = kp.props(props_start(b, e, names), e['off'] + e['size'])
            self.assertEqual(kp.linked(kp.array_of_structs(d['OutputLinks'])[0]), want)

    def test_the_dumpster_blocks_off_lead_on_to_the_fences(self):
        q, record = self.cut(BAR, dict(skip=[edit(self.changes, self.DUMPSTERS)]))
        row, = record['links']
        self.assertEqual((row['from'], row['link'], row['now']), ('SeqAct_GetAllActors_2', 1, 'SeqAct_GetAllActors_1'))
        reached = kismet_skip.reached(*kismet_skip.flow(q))
        self.assertTrue(set(self.changes[self.FENCES]['ops']) <= reached)
        self.assertFalse(reached & set(self.changes[self.DUMPSTERS]['ops']))
        # with the fences: one edit, the way in written None
        q, record = self.cut(BAR, dict(skip=[edit(self.changes, self.DUMPSTERS, self.FENCES)]))
        self.assertEqual([r['now'] for r in record['links']], [None])
        self.assertEqual(set(kismet_skip.reached(*kismet_skip.flow(q))), set(self.changes[self.LADDERS]['ops']) | {'SeqAct_GetAllActors_2'})


@unittest.skipUnless(YARD and YARD.exists(), NO_YARD)
class Trainyard(Cut, unittest.TestCase):
    FORK = 'SeqAct_ClearDestructibleActorEvents_2'

    def test_a_change_with_three_next_is_cut_with_two_links_added(self):
        _, record = self.read(YARD)
        changes = {c['id']: c for c in record['changes']}
        self.assertEqual(len(changes[self.FORK]['next']), 3)
        q, cut = self.cut(YARD, dict(skip=[edit(changes, self.FORK)]))
        row, = cut['links']
        self.assertEqual((row['now'], [a['op'] for a in row['added']]),
                         ('SeqAct_GetActorsTouchingVolume_1', ['SeqAct_GetActorsTouchingVolume_2', 'SeqAct_GetAllActors_1']))
        reached = kismet_skip.reached(*kismet_skip.flow(q))
        self.assertFalse(reached & set(changes[self.FORK]['ops']))
        kept = [c for c in changes if c != self.FORK]
        self.assertTrue(all(set(changes[c]['ops']) <= reached for c in kept))
        # the copy read again: the other three changes, the siblings' links where they were (the added ones after them)
        _, again = self.read(q.path)
        self.assertFalse(again['whole'])
        self.assertEqual(sorted(c['id'] for c in again['changes']), sorted(kept))
        siblings = next(c for c in again['changes'] if c['id'] == 'SeqAct_ClearDestructibleActorEvents_5')
        self.assertEqual([e['link'] for e in siblings['entry']], list(range(1, 8)))


if __name__ == '__main__':
    unittest.main()
