"""The patch levels' script reader (patch_script.py; the patch levels plan, Part B): a level's script taken apart into
changes. The first tests run on made-up levels, read through the reader's few calls; the last on five of the
configured install's patch levels (the census's sanity levels, Part A), skipping without them."""
import collections
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import patch_script as ps  # noqa: E402
from package import FormatError, Package, Reader  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lab'))
import labpaths  # noqa: E402

LEVEL = 'TheWorld.PersistentLevel'
ACTIONS = ps.load_actions()


def obj(i):
    return dict(kind='ObjectProperty', value=i)


def name(text):
    return dict(kind='NameProperty', value=text)


def flag(value):
    return dict(kind='BoolProperty', value=value)


def vector(*v):
    return dict(kind='StructProperty', subtype='Vector', value=list(v))


class Made:
    """A made-up patch level, built row by row: `op(cls, links=[(desc, [variable])], **props)` adds an op of
    Main_Sequence with its class's outputs, `to(op, *targets, output=0)` links one of its outputs (a target is an op,
    (op, input), or None for a link with no LinkedOp), `var(cls)` a variable, `actor(cls)` an actor of the level, each
    giving its export index. Read through the reader's calls (paths, exports, by_name, children, cls, name,
    properties, structs, refs, native)."""

    def __init__(self):
        self.rows = {}
        self.counts = collections.Counter()
        self.listed = []
        self._row('Level', 0, LEVEL)
        self._row('Sequence', 1, LEVEL + '.Main_Sequence')

    def _row(self, cls, outer, path, props=None):
        i = len(self.rows) + 1
        self.rows[i] = dict(cls=cls, outer=outer, path=path, props=dict(props or {}), outputs=None, links=[],
                            inputs=None, broken=False)
        return i

    def _named(self, cls, outer, props):
        n = self.counts[cls]
        self.counts[cls] += 1
        return self._row(cls, outer, '%s.%s_%d' % (self.rows[outer]['path'], cls, n),
                         {(k, 0): v for k, v in props.items()})

    def op(self, cls, links=(), **props):
        i = self._named(cls, 2, props)
        entry = ACTIONS.get(cls, {})
        self.rows[i].update(outputs=[[] for _ in entry.get('outputs', ['Out'])], links=list(links),
                            inputs=len(entry.get('inputs', ['In'])))
        return i

    def to(self, i, *targets, output=0):
        self.rows[i]['outputs'][output] += list(targets)
        return i

    def var(self, cls='SeqVar_ObjectList', **props):
        return self._named(cls, 2, props)

    def actor(self, cls, listed=True, **props):
        i = self._named(cls, 1, props)
        if listed:
            self.listed.append(i)
        return i

    def short(self, i):
        return self.rows[i]['path'].rsplit('.', 1)[-1]

    # the reader's calls
    @property
    def paths(self):
        return [self.rows[i]['path'] for i in sorted(self.rows)]

    @property
    def exports(self):
        return [dict(outer=self.rows[i]['outer'], arch=0) for i in sorted(self.rows)]

    @property
    def by_name(self):
        return {r['path']: i for i, r in self.rows.items()}

    @property
    def children(self):
        out = {}
        for i, r in sorted(self.rows.items()):
            out.setdefault(r['outer'], []).append(i)
        return out

    def name(self, i):
        return self.rows[i]['path']

    def cls(self, i):
        return self.rows[i]['cls'] if i in self.rows else 'None'

    def properties(self, i):
        r = self.rows[i]
        if r['broken']:
            raise FormatError('Read of 8 bytes outside payload')
        props = dict(r['props'])
        if r['outputs'] is not None:
            props[('OutputLinks', 0)] = dict(kind='ArrayProperty', value=[
                {('Links', 0): dict(kind='ArrayProperty', value=[
                    {('LinkedOp', 0): obj(0 if t is None else t if isinstance(t, int) else t[0]),
                     ('InputLinkIdx', 0): dict(kind='IntProperty', value=t[1] if isinstance(t, tuple) else 0)}
                    for t in links])} for links in r['outputs']])
            props[('InputLinks', 0)] = dict(kind='ArrayProperty', value=[{}] * r['inputs'])
        if r['links']:
            props[('VariableLinks', 0)] = dict(kind='ArrayProperty', value=[
                {('LinkDesc', 0): dict(kind='StrProperty', value=desc),
                 ('LinkedVariables', 0): dict(kind='ArrayProperty', value=list(variables))}
                for desc, variables in r['links']])
        return props, 0

    def structs(self, raw):
        return raw or []

    def refs(self, raw):
        return list(raw or [])

    def native(self, i):
        return Reader(struct.pack('<ii', 1, len(self.listed)) + struct.pack('<%di' % len(self.listed), *self.listed))


def event(m, first):
    """A Level Loaded event whose three outputs link `first`, as every patch level's does."""
    e = m.op('SeqEvent_LevelLoaded')
    for out in range(3):
        m.to(e, first, output=out)
    return e


def chooser(m, value, into=None, count=None, by='FilterByArchetype'):
    """A Get All Actors writing what it finds into the list `into`, and their count into `count`."""
    links = [('Out Objects', [into])] if into else []
    links += [('Object Count', [count])] if count else []
    return m.op('SeqAct_GetAllActors', links, ActorFilterType=name(by), ActorFilter=name(value))


def looped(m, into, count, cls, **props):
    """A For Loop over the list `into` (`count` long) running action `cls` on each: (loop, access, action), the
    action leading back to the loop."""
    index, picked = m.var('SeqVar_Int'), m.var('SeqVar_Object')
    loop = m.op('SeqAct_ForLoop', [('End', [count]), ('Index', [index])])
    access = m.op('SeqAct_AccessObjectList', [('Object List', [into]), ('Index', [index]),
                                               ('Output Object', [picked])])
    action = m.op(cls, [(ACTIONS[cls]['acts']['link'], [picked])], **props)
    m.to(loop, (access, 3))
    m.to(access, action)
    m.to(action, loop)
    return loop, access, action


def read(m, warn=None):
    return ps.read(m, ACTIONS, warn)


def links(change):
    return [(e['from'], e['output'], e['link'], e['to']) for e in change['entry']]


def nexts(change):
    return [(n['op'], n['input']) for n in change['next']]


class Lines(unittest.TestCase):
    def test_a_level_with_no_op_has_no_script(self):
        m = Made()
        m.actor('XComLevelActor')
        self.assertIsNone(read(m))

    def test_a_line_of_two_changes(self):
        m = Made()
        hidden, scaled = m.var(), m.var()
        a = chooser(m, 'ARC_Crate', hidden)
        hide = m.op('SeqAct_ToggleHide', [('Actor', [hidden])], Hidden=flag(True))
        b = chooser(m, 'ARC_Ladder', scaled)
        scale = m.op('SeqAct_SetScale3D', [('Actor', [scaled])], DrawScale3D=vector(1, 1, 1.001))
        m.to(a, hide)
        m.to(hide, b)
        m.to(b, scale)
        e = event(m, a)
        r = read(m)
        self.assertEqual((r['event'], r['enabled'], r['events'], r['whole'], r['why']),
                         ('Main_Sequence.' + m.short(e), True, ['Main_Sequence.' + m.short(e)], False, None))
        first, second = r['changes']
        self.assertEqual((first['id'], first['action'], first['words'], first['values']),
                         (m.short(hide), 'ToggleHide', 'hide', {'Hidden': True}))
        self.assertEqual(first['selects'], [dict(op=m.short(a), by='archetype', value='ARC_Crate', pick='all')])
        # entered by the event's three outputs, leading to the next change's first op
        self.assertEqual(links(first), [(m.short(e), out, 0, m.short(a)) for out in range(3)])
        self.assertEqual(nexts(first), [(m.short(b), 0)])
        self.assertEqual((second['action'], second['values'], second['ops']),
                         ('SetScale3D', {'DrawScale3D': [1.0, 1.0, 1.001]}, [m.short(b), m.short(scale)]))
        self.assertEqual(links(second), [(m.short(hide), 0, 0, m.short(b))])
        self.assertEqual(nexts(second), [])
        self.assertEqual(r['left'], [])
        self.assertEqual([c['merged'] for c in r['changes']], [1, 1])
        self.assertEqual(ps.chooser_classes(r), [])

    def test_a_change_entered_by_the_events_three_outputs(self):
        # patch_truckstop_door: an explosion at a place, which can't be told without playing (knownEnd false)
        m = Made()
        blast = m.op('SeqAct_ExplodeIt', Location=vector(-2640, 480, 48), Radius=dict(kind='IntProperty', value=48))
        e = event(m, blast)
        (change,) = read(m)['changes']
        self.assertEqual(links(change), [(m.short(e), 0, 0, m.short(blast)), (m.short(e), 1, 0, m.short(blast)),
                                         (m.short(e), 2, 0, m.short(blast))])
        self.assertEqual((change['action'], change['selects'], change['next'], change['knownEnd'], change['words']),
                         ('ExplodeIt', [], [], False, 'explode'))
        self.assertEqual(change['values'], {'Location': [-2640.0, 480.0, 48.0], 'Radius': 48})

    def test_a_loop_at_a_branchs_end_and_two_choosers_into_one_list(self):
        m = Made()
        ladders, count_a, count_b, total = m.var(), m.var('SeqVar_Int'), m.var('SeqVar_Int'), m.var('SeqVar_Int')
        a = chooser(m, 'ARC_LadderA', ladders, count_a)
        b = chooser(m, 'ARC_LadderB', ladders, count_b)
        add = m.op('SeqAct_AddInt', [('A', [count_a]), ('B', [count_b]), ('IntResult', [total])])
        loop, access, scale = looped(m, ladders, total, 'SeqAct_SetScale3D', DrawScale3D=vector(1, 1, 1))
        m.to(a, b)
        m.to(b, add)
        m.to(add, loop)
        event(m, a)
        r = read(m)
        (change,) = r['changes']
        self.assertFalse(r['whole'])
        self.assertEqual(sorted((s['value'], s['pick']) for s in change['selects']),
                         [('ARC_LadderA', 'all'), ('ARC_LadderB', 'all')])
        self.assertEqual(change['ops'], [m.short(i) for i in (a, b, add, loop, access, scale)])
        # the loop's way back is inside the change: it ends its branch (its Done output links nothing)
        self.assertEqual(nexts(change), [])
        self.assertEqual(change['outside'], [])


class TheBarsTree(unittest.TestCase):
    """patch_bar's script, made up: the first chooser forks to two branches; the ladders' change at the end of one,
    the two dumpster blocks' (one change, two areas, two of the level's own blocks) then the fences' on the other."""

    @classmethod
    def setUpClass(cls):
        m = cls.m = Made()
        n = cls.n = {}
        n['block1'], n['block3'] = m.actor('XComLevelActor'), m.actor('XComLevelActor')
        n['area0'], n['area11'] = m.actor('XComRebuildWorldDataVolume'), m.actor('XComRebuildWorldDataVolume')
        ladders, c1, c2, total = m.var(), m.var('SeqVar_Int'), m.var('SeqVar_Int'), m.var('SeqVar_Int')
        n['ladderA'] = chooser(m, 'ARC_LadderMetalA_448', ladders, c1)
        n['ladderB'] = chooser(m, 'ARC_LadderVehicleA_256', ladders, c2)
        add = m.op('SeqAct_AddInt', [('A', [c1]), ('B', [c2]), ('IntResult', [total])])
        n['loop0'], _, n['scale'] = looped(m, ladders, total, 'SeqAct_SetScale3D', DrawScale3D=vector(1, 1, 1.001))
        m.to(n['ladderB'], add)
        m.to(add, n['loop0'])
        steps = []
        for area, block in (('area0', 'block3'), ('area11', 'block1')):
            found, picked = m.var(), m.var('SeqVar_Object')
            touch = m.op('SeqAct_GetActorsTouchingVolume', [('Out Objects', [found])], VolumeName=obj(n[area]),
                         VolumeCollisionType=name('Overlaps'), ActorFilterType=name('FilterByArchetype'),
                         ActorFilter=name('ARC_Dumpster_A'))
            access = m.op('SeqAct_AccessObjectList', [('Object List', [found]), ('Output Object', [picked])])
            event_op = m.op('SeqAct_AddDestructibleActorEvent', [('Actor', [picked])], TargetActor=obj(n[block]),
                            EventType=name('DestroyActor'), EventTrigger=name('Destroyed'))
            m.to(touch, (access, 1))        # read at First: one dumpster an area
            m.to(access, event_op)
            steps.append((touch, event_op))
        n['touch0'], n['blocks0'] = steps[0]
        n['touch1'], n['blocks1'] = steps[1]
        m.to(n['blocks0'], n['touch1'])
        fences, f1, f2, fsum = m.var(), m.var('SeqVar_Int'), m.var('SeqVar_Int'), m.var('SeqVar_Int')
        n['fenceA'] = chooser(m, 'ARC_MetalFence', fences, f1)
        n['fenceB'] = chooser(m, 'ARC_MetalFence192_DESTRO', fences, f2)
        add = m.op('SeqAct_AddInt', [('A', [f1]), ('B', [f2]), ('IntResult', [fsum])])
        n['loop1'], _, n['sight'] = looped(m, fences, fsum, 'SeqAct_SetLOSBlocking')
        m.to(n['blocks1'], n['fenceA'])
        m.to(n['fenceA'], n['fenceB'])
        m.to(n['fenceB'], add)
        m.to(add, n['loop1'])
        m.to(n['ladderA'], n['ladderB'], n['touch0'])       # the fork
        n['event'] = event(m, n['ladderA'])
        cls.r = read(m)
        cls.by = {c['action']: c for c in cls.r['changes']}

    def s(self, key):
        return self.m.short(self.n[key])

    def test_three_changes_in_a_script_that_comes_apart(self):
        self.assertEqual((self.r['whole'], len(self.r['changes'])), (False, 3))
        self.assertEqual(sorted(self.by), ['AddDestructibleActorEvent', 'SetLOSBlocking', 'SetScale3D'])
        self.assertEqual(self.r['left'], [])

    def test_the_ladders_change_ends_its_branch_its_first_chooser_left_before_the_fork(self):
        c = self.by['SetScale3D']
        self.assertEqual([s['value'] for s in c['selects']], ['ARC_LadderMetalA_448', 'ARC_LadderVehicleA_256'])
        self.assertEqual(c['outside'], [self.s('ladderA')])
        self.assertEqual(links(c), [(self.s('ladderA'), 0, 0, self.s('ladderB'))])
        self.assertEqual(nexts(c), [])

    def test_the_dumpster_blocks_are_one_change_with_their_blocks_and_areas(self):
        c = self.by['AddDestructibleActorEvent']
        self.assertEqual((c['merged'], c['id'], c['words']), (2, self.s('blocks0'), 'destroy-with'))
        self.assertEqual(c['values'], {'EventType': 'DestroyActor', 'EventTrigger': 'Destroyed'})
        self.assertEqual(c['names'], sorted([self.s('block1'), self.s('block3')]))
        self.assertEqual(c['areas'], sorted([self.s('area0'), self.s('area11')]))
        self.assertEqual([(s['area'], s['touch'], s['pick']) for s in c['selects']],
                         [(self.s('area0'), 'overlaps', 'first'), (self.s('area11'), 'overlaps', 'first')])
        self.assertEqual(links(c), [(self.s('ladderA'), 0, 1, self.s('touch0'))])
        self.assertEqual(nexts(c), [(self.s('fenceA'), 0)])

    def test_the_fences_change_follows_the_blocks_at_the_other_branchs_end(self):
        c = self.by['SetLOSBlocking']
        self.assertEqual((c['values'], c['words']), ({'bBlockUnitVisibility': False}, 'sight-off'))
        # entered from the blocks' change's last op: cut after it, its entry is worked out again (Part E)
        self.assertEqual(links(c), [(self.s('blocks1'), 0, 0, self.s('fenceA'))])
        self.assertEqual(nexts(c), [])

    def test_the_changes_come_in_the_order_the_script_reaches_them(self):
        # by their first op's links from the event, then by the package's order (the ladders' chooser was saved
        # before the dumpsters' here; patch_bar itself has them the other way)
        self.assertEqual([c['action'] for c in self.r['changes']],
                         ['SetScale3D', 'AddDestructibleActorEvent', 'SetLOSBlocking'])


class Forks(unittest.TestCase):
    def test_a_fork_after_an_action_gives_it_several_nexts(self):
        m = Made()
        clear = m.op('SeqAct_RemoveCollectables', CollectibleType=name('eItem_PsiLink'))
        hide_list, scale_list = m.var(), m.var()
        a = chooser(m, 'ARC_Sign', hide_list)
        hide = m.op('SeqAct_ToggleHide', [('Actor', [hide_list])], Hidden=flag(True))
        b = chooser(m, 'ARC_Ladder', scale_list)
        scale = m.op('SeqAct_SetScale3D', [('Actor', [scale_list])], DrawScale3D=vector(1, 1, 1))
        m.to(clear, a, b)
        m.to(a, hide)
        m.to(b, scale)
        event(m, clear)
        r = read(m)
        self.assertFalse(r['whole'])
        first = r['changes'][0]
        self.assertEqual(first['action'], 'RemoveCollectables')
        self.assertEqual(first['selects'], [dict(op=m.short(clear), by='collectible', value='eItem_PsiLink', self=True,
                                                 pick='all')])
        self.assertEqual(nexts(first), sorted([(m.short(a), 0), (m.short(b), 0)]))
        self.assertEqual(sorted(links(c)[0][2] for c in r['changes'][1:]), [0, 1])

    def test_like_branches_of_a_fork_are_one_change_entered_by_all_their_links(self):
        # patch_clean_overseer_barrens: a Get Actor By Name and a Remove Actor on each branch of one output
        m = Made()
        clear = m.op('SeqAct_RemoveCollectables', CollectibleType=name('eItem_PsiLink'))
        heads = []
        for k in range(3):
            found = m.var('SeqVar_Object')
            get = m.op('SeqAct_GetActorByName', [('Actor', [found])], ActorName=name('XComDestructibleActor_%d' % k))
            remove = m.op('SeqAct_RemoveActor', [('Target Actor', [found])])
            m.to(get, remove)
            heads.append(get)
        m.to(clear, *heads)
        event(m, clear)
        r = read(m)
        self.assertFalse(r['whole'])
        removes = next(c for c in r['changes'] if c['action'] == 'RemoveActor')
        self.assertEqual(len(r['changes']), 2)
        self.assertEqual(removes['merged'], 3)
        self.assertEqual(links(removes), [(m.short(clear), 0, k, m.short(heads[k])) for k in range(3)])
        self.assertEqual([(s['by'], s['value'], s['pick']) for s in removes['selects']],
                         [('name', 'XComDestructibleActor_%d' % k, 'one') for k in range(3)])
        self.assertEqual(nexts(removes), [])

    def test_a_loop_whose_body_runs_another_action_before_it_leads_back(self):
        # patch_researchoutpost: Set Cover on each actor, then a fixed actor's Set Cover, then back to the loop
        m = Made()
        found, count, fixed = m.var(), m.var('SeqVar_Int'), m.var('SeqVar_Object')
        a = chooser(m, 'XComFracLevelActor', found, count, by='FilterByClass')
        loop, access, cover = looped(m, found, count, 'SeqAct_SetCover', bCanClimbOver=name('SET_FALSE'))
        get = m.op('SeqAct_GetActorByName', [('Actor', [fixed])], ActorName=name('XComLevelActor_9'))
        other = m.op('SeqAct_SetCover', [('Target', [fixed])], bCanClimbOver=name('SET_TRUE'))
        m.rows[cover]['outputs'][0] = [get]
        m.to(get, other)
        m.to(other, loop)
        m.to(a, loop)
        event(m, a)
        r = read(m)
        self.assertFalse(r['whole'], r)
        (change,) = r['changes']
        self.assertEqual(change['id'], m.short(cover))
        self.assertEqual(change['values']['also'], [dict(action='SetCover', values={'bCanClimbOver': 'SET_TRUE'})])
        self.assertEqual(ps.chooser_classes(r), ['XComFracLevelActor'])


class Whole(unittest.TestCase):
    def test_a_latent_op_leaves_the_script_whole_its_changes_listed(self):
        m = Made()
        found = m.var()
        a = chooser(m, 'ARC_Pod', found)
        hide = m.op('SeqAct_ToggleHide', [('Actor', [found])], Hidden=flag(True))
        wait = m.op('SeqAct_WaitForBattleRunning')
        m.to(wait, a)
        m.to(a, hide)
        event(m, wait)
        r = read(m)
        self.assertEqual((r['whole'], r['why']), (True, 'latent'))
        self.assertEqual([c['action'] for c in r['changes']], ['ToggleHide'])
        self.assertEqual(r['left'], [{'op': m.short(wait), 'class': 'SeqAct_WaitForBattleRunning', 'reached': True}])

    def test_an_op_the_table_lacks_leaves_it_whole_and_is_named(self):
        m = Made()
        odd = m.op('SeqAct_Mystery')
        event(m, odd)
        r = read(m)
        self.assertEqual((r['whole'], r['why'], r['changes']), (True, 'unknown-op', []))
        self.assertEqual(r['left'], [{'op': m.short(odd), 'class': 'SeqAct_Mystery', 'reached': True}])

    def test_an_op_that_does_not_read_leaves_it_whole_never_guessed(self):
        m = Made()
        found = m.var()
        a = chooser(m, 'ARC_Pod', found)
        hide = m.op('SeqAct_ToggleHide', [('Actor', [found])])
        m.to(a, hide)
        event(m, a)
        m.rows[hide]['broken'] = True
        said = []
        r = read(m, lambda source, message: said.append((source, message)))
        self.assertEqual((r['whole'], r['why']), (True, 'unread'))
        self.assertEqual(said, [(m.short(hide), 'script op not read: Read of 8 bytes outside payload')])

    def test_two_events_leave_it_whole_and_both_are_named(self):
        # patch_abductor_farm: a Level Loaded that links nothing, and a remote event that runs the script
        m = Made()
        loaded = m.op('SeqEvent_LevelLoaded')
        found = m.var()
        a = chooser(m, 'ARC_Door', found)
        hide = m.op('SeqAct_ToggleHide', [('Actor', [found])])
        m.to(a, hide)
        remote = m.to(m.op('SeqEvent_RemoteEvent', EventName=name('DestroyStaticMeshActor_6')), a)
        r = read(m)
        self.assertEqual((r['whole'], r['why'], r['event']), (True, 'events', 'Main_Sequence.' + m.short(loaded)))
        self.assertEqual(r['events'], ['Main_Sequence.' + m.short(loaded), 'Main_Sequence.' + m.short(remote)])

    def test_a_link_to_no_op_or_to_an_input_the_op_lacks_leaves_it_whole(self):
        for target in ('variable', 'input'):
            m = Made()
            found = m.var()
            a = chooser(m, 'ARC_Pod', found)
            hide = m.op('SeqAct_ToggleHide', [('Actor', [found])])
            m.to(a, found if target == 'variable' else (hide, 1))
            event(m, a)
            r = read(m)
            self.assertEqual((r['whole'], r['why']), (True, 'flow'), target)

    def test_a_link_with_no_linked_op_is_no_link_and_keeps_its_place(self):
        m = Made()
        found, other = m.var(), m.var()
        a = chooser(m, 'ARC_Pod', found)
        hide = m.op('SeqAct_ToggleHide', [('Actor', [found])])
        m.to(a, hide)
        e = m.op('SeqEvent_LevelLoaded')
        m.to(e, None, a, output=0)          # (a cut link, as Part E writes one, before the live one)
        m.to(e, a, output=1)
        m.to(e, a, output=2)
        r = read(m)
        self.assertFalse(r['whole'])
        (change,) = r['changes']
        self.assertEqual(links(change), [(m.short(e), 0, 1, m.short(a)), (m.short(e), 1, 0, m.short(a)),
                                         (m.short(e), 2, 0, m.short(a))])
        # a level whose only link is cut runs nothing: no change, nothing reached
        m = Made()
        found = m.var()
        a = chooser(m, 'ARC_Pod', found)
        hide = m.op('SeqAct_ToggleHide', [('Actor', [found])])
        m.to(a, hide)
        m.to(m.op('SeqEvent_LevelLoaded'), None)
        r = read(m)
        self.assertEqual((r['whole'], r['changes']), (False, []))
        self.assertEqual([x['reached'] for x in r['left']], [False, False])


def installed(name):
    path, why = labpaths.install_map(name)
    return path if path and path.exists() else None, why


BAR, NO_BAR = installed('patch_bar')


@unittest.skipUnless(BAR, NO_BAR)
class InstalledLevels(unittest.TestCase):
    """The census's sanity levels (Part A's report, A2), read from the install."""

    def level(self, name):
        path, why = installed(name)
        if not path:
            self.skipTest(why)
        return ps.read(Package(path), ACTIONS)

    def test_patch_bar(self):
        r = self.level('patch_bar')
        self.assertEqual((r['whole'], r['event'], r['events']), (False, 'Main_Sequence.SeqEvent_LevelLoaded_0',
                                                                 ['Main_Sequence.SeqEvent_LevelLoaded_0']))
        by = {c['action']: c for c in r['changes']}
        self.assertEqual(sorted(by), ['AddDestructibleActorEvent', 'SetLOSBlocking', 'SetScale3D'])
        ladders, blocks, fences = by['SetScale3D'], by['AddDestructibleActorEvent'], by['SetLOSBlocking']
        self.assertEqual((links(ladders), nexts(ladders), ladders['outside']),
                         ([('SeqAct_GetAllActors_2', 0, 0, 'SeqAct_GetAllActors_3')], [], ['SeqAct_GetAllActors_2']))
        self.assertEqual((links(blocks), nexts(blocks), blocks['merged'], blocks['names']),
                         ([('SeqAct_GetAllActors_2', 0, 1, 'SeqAct_GetActorsTouchingVolume_1')],
                          [('SeqAct_GetAllActors_1', 0)], 2, ['XComLevelActor_1', 'XComLevelActor_3']))
        self.assertEqual(sorted(s['area'] for s in blocks['selects']),
                         ['XComRebuildWorldDataVolume_0', 'XComRebuildWorldDataVolume_11'])
        self.assertEqual({s['pick'] for s in blocks['selects']}, {'first'})
        self.assertEqual((links(fences), nexts(fences)),
                         ([('SeqAct_AddDestructibleActorEvent_1', 0, 0, 'SeqAct_GetAllActors_1')], []))
        self.assertEqual(sorted(s['value'] for s in fences['selects']),
                         ['ARC_MetalFence', 'ARC_MetalFence192Cap_Destro', 'ARC_MetalFence192_DESTRO'])

    def test_patch_farm(self):
        r = self.level('patch_farm')
        self.assertFalse(r['whole'])
        self.assertEqual(sorted(c['action'] for c in r['changes']),
                         ['ClearDestructibleActorEvents', 'RemoveActor', 'SetScale3D'])
        self.assertTrue(all(not c['next'] for c in r['changes']))

    def test_patch_truckstop_door(self):
        (change,) = self.level('patch_truckstop_door')['changes']
        self.assertEqual((change['action'], change['knownEnd'], nexts(change)), ('ExplodeIt', False, []))
        self.assertEqual([(e['from'], e['output']) for e in change['entry']],
                         [('SeqEvent_LevelLoaded_0', out) for out in range(3)])

    def test_patch_clean_overseer_barrens(self):
        r = self.level('patch_clean_overseer_barrens')
        self.assertEqual((r['whole'], len(r['changes'])), (False, 5))
        first = r['changes'][0]
        self.assertEqual((first['action'], len(first['next'])), ('RemoveCollectables', 16))
        pairs = next(c for c in r['changes'] if c['action'] == 'RemoveActor')
        self.assertEqual((pairs['merged'], len(pairs['entry']), len({e['to'] for e in pairs['entry']})), (13, 13, 13))
        self.assertEqual({(e['from'], e['output']) for e in pairs['entry']}, {('SeqAct_RemoveCollectables_0', 0)})
        self.assertEqual(ps.chooser_classes(r), ['Actor'])

    def test_patch_hide_randomized_objects(self):
        r = self.level('patch_hide_randomized_objects')
        self.assertEqual((r['whole'], r['why']), (True, 'latent'))
        self.assertTrue(r['changes'])


if __name__ == '__main__':
    unittest.main()
