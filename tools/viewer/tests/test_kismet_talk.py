"""The talk rule (kismet_talk.py; the fixes batch plan, Part C): what of a map's script only speaks. The first tests run
on made-up levels; the rest on the configured install's EXALT HQ, Temple Ship and Industrial Office, skipping without
them, and, with XCOM_INSTALL_TESTS (python tools/run_tests.py viewer --install), on every base map of the install: of
the missions' 48 levels exactly two hold nothing but talk."""
import collections
import os
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kismet_talk as kt  # noqa: E402
from package import Package, Reader  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lab'))
import labpaths  # noqa: E402

LEVEL = 'TheWorld.PersistentLevel'


def obj(i):
    return dict(kind='ObjectProperty', value=i)


def name(text):
    return dict(kind='NameProperty', value=text)


class Made:
    """A made-up level, built row by row: `op(cls, outs=[op or (op, way in)], links=[variable], **props)` adds a
    sequence object of Main_Sequence, `actor(cls, listed=True, **props)` an actor of the level, each giving its
    export index. Read through the reader's few calls (cls, name, properties, structs, refs, own, native, children)."""

    def __init__(self, stem):
        self.path = Path(stem + '.upk')
        self.rows = {1: ('Level', 0, LEVEL, {}), 2: ('Sequence', 1, LEVEL + '.Main_Sequence', {})}
        self.listed = []
        self.counts = collections.Counter()

    def _add(self, cls, outer, props):
        i = len(self.rows) + 1
        self.counts[cls] += 1
        parent = self.rows[outer][2]
        self.rows[i] = (cls, outer, '%s.%s_%d' % (parent, cls, self.counts[cls] - 1), props)
        return i

    def op(self, cls, outs=(), links=(), **props):
        rows = [{('LinkedOp', 0): obj(o if isinstance(o, int) else o[0]),
                 ('InputLinkIdx', 0): dict(kind='IntProperty', value=0 if isinstance(o, int) else o[1])} for o in outs]
        props = {(k, 0): v for k, v in props.items()}
        if rows:
            props[('OutputLinks', 0)] = dict(kind='ArrayProperty', value=[{('Links', 0): dict(kind='ArrayProperty', value=rows)}])
        if links:
            props[('VariableLinks', 0)] = dict(kind='ArrayProperty', value=[{('LinkedVariables', 0): dict(kind='ArrayProperty', value=list(links))}])
        return self._add(cls, 2, props)

    def link(self, i, *targets):
        """More outputs for op `i` (one made before the ops it leads to)."""
        cls, outer, path, props = self.rows[i]
        rows = props.setdefault(('OutputLinks', 0), dict(kind='ArrayProperty', value=[{('Links', 0): dict(kind='ArrayProperty', value=[])}]))
        rows['value'][0][('Links', 0)]['value'] += [{('LinkedOp', 0): obj(t), ('InputLinkIdx', 0): dict(kind='IntProperty', value=0)}
                                                    for t in targets]

    def actor(self, cls, listed=True, **props):
        i = self._add(cls, 1, {(k, 0): v for k, v in props.items()})
        if listed:
            self.listed.append(i)
        return i

    # the reader's calls
    @property
    def exports(self):
        return [dict(outer=self.rows[i][1]) for i in sorted(self.rows)]

    @property
    def by_name(self):
        return {r[2]: i for i, r in self.rows.items()}

    @property
    def children(self):
        out = {}
        for i, r in sorted(self.rows.items()):
            out.setdefault(r[1], []).append(i)
        return out

    def name(self, i): return self.rows[i][2]
    def cls(self, i): return self.rows[i][0] if i in self.rows else 'None'
    def properties(self, i): return self.rows[i][3], 0
    def structs(self, raw): return raw or []
    def refs(self, raw): return list(raw or [])

    def own(self, i, key, default=None):
        item = self.rows[i][3].get((key, 0))
        return item['value'] if item else default

    def native(self, i):
        data = struct.pack('<ii', 1, len(self.listed)) + struct.pack('<%di' % len(self.listed), *self.listed)
        return Reader(data)


def short(level, i):
    return level.short[i]


class MadeUpLevels(unittest.TestCase):
    """One streamed level with each kind of chain, and the map's own level beside it."""

    @classmethod
    def setUpClass(cls):
        s = cls.s = Made('Map_Stream')
        cls.n = {}
        n = cls.n
        # a remote event at the battle's start, through a delay, to a line: talk-only, off
        n['line1'] = s.op('SeqAct_ActivateNarrative')
        delay = s.op('SeqAct_Delay', outs=[n['line1']])
        n['start'] = s.op('SeqEvent_RemoteEvent', outs=[delay], EventName=name('XGBattle_Running_BeginBlockFinished'))
        # the turn's end counts on a flag (a variable written) and speaks: talk-only, off
        turns = s.op('SeqVar_Int', VarName=name('TurnCount'))
        n['line2'] = s.op('SeqAct_ActivateNarrative')
        compare = s.op('SeqCond_CompareInt', outs=[n['line2']], links=[s.op('SeqVar_Named', FindVarName=name('TurnCount'))])
        add = s.op('SeqAct_AddInt', outs=[compare], links=[turns])
        n['turn'] = s.op('SeqEvent_OnPlayerEndingTurn', outs=[add])
        # a mission chain that speaks on its way: left whole, its line left
        n['line3'] = s.op('SeqAct_ActivateNarrative')
        spawn = s.op('SeqAct_SpawnAlien', outs=[n['line3']])
        n['mission'] = s.op('SeqEvent_OnAlienBeginTurn', outs=[spawn])
        # a touch that sets a flag the mission's chain reads: not clean (what reads a written variable is followed)
        flag = s.op('SeqVar_Bool', VarName=name('Warned'))
        reads = s.op('SeqCond_CompareBool', outs=[spawn], links=[s.op('SeqVar_Named', FindVarName=name('Warned'))])
        s.link(n['mission'], reads)
        setter = s.op('SeqAct_SetBool', links=[flag, s.op('SeqVar_Bool')])
        n['flagVolume'] = s.actor('TriggerVolume')
        n['flagTouch'] = s.op('SeqEvent_Touch', outs=[setter], Originator=obj(n['flagVolume']))
        # a touch that speaks: its volume goes, its event off
        n['talkVolume'] = s.actor('TriggerVolume')
        n['line4'] = s.op('SeqAct_ActivateNarrative')
        n['talkTouch'] = s.op('SeqEvent_Touch', outs=[n['line4']], Originator=obj(n['talkVolume']))
        # water, with a speaking touch: stays (units wade in it), its touch's line off
        n['water'] = s.actor('TriggerVolume', bWaterVolume=dict(kind='BoolProperty', value=True))
        n['waterTouch'] = s.op('SeqEvent_Touch', outs=[s.op('SeqAct_ActivateNarrative')], Originator=obj(n['water']))
        # a sight point whose event only speaks goes; one whose event starts the mission stays
        n['seen'] = s.actor('XComSquadVisiblePoint', nmRemoteEventToTrigger=name('LoungeSeen'))
        look = s.op('SeqAct_XComCameraLookAt', outs=[s.op('SeqAct_ActivateNarrative')])
        n['seenEvent'] = s.op('SeqEvent_RemoteEvent', outs=[look], EventName=name('LoungeSeen'))
        n['found'] = s.actor('XComSquadVisiblePoint', nmRemoteEventToTrigger=name('FoundBomb'),
                             Narrative=obj(-1))
        s.op('SeqEvent_RemoteEvent', outs=[s.op('SeqAct_SpecialMissionHandler_GotoState')], EventName=name('FoundBomb'))
        # a gate closed by a talk chain changes every chain through it
        gate = s.op('SeqAct_Gate')
        n['closer'] = s.op('SeqEvent_RemoteEvent', outs=[(gate, 2), s.op('SeqAct_ActivateNarrative')], EventName=name('Shut'))
        # a sub-sequence a talk chain enters, holding a mission action: not clean
        inner = s._add('Sequence', 2, {})
        entry = s._add('SeqEvent_SequenceActivated', inner, {})
        s.rows[entry][3][('OutputLinks', 0)] = dict(kind='ArrayProperty', value=[{('Links', 0): dict(kind='ArrayProperty', value=[
            {('LinkedOp', 0): obj(s._add('SeqAct_ToggleHidden', inner, {})), ('InputLinkIdx', 0): dict(kind='IntProperty', value=0)}])}])
        n['into'] = s.op('SeqEvent_RemoteEvent', outs=[inner, s.op('SeqAct_ActivateNarrative')], EventName=name('Enter'))
        # a remote event fired across: heard by the map's own level
        n['cross'] = s.op('SeqEvent_RemoteEvent', outs=[s.op('SeqAct_ActivateRemoteEvent', EventName=name('ToMap')),
                                                         s.op('SeqAct_ActivateNarrative')], EventName=name('Cross'))
        # switched off already: never fires
        s.op('SeqEvent_OnMissionVictory', outs=[s.op('SeqAct_ActivateNarrative')], bEnabled=dict(kind='BoolProperty', value=False))
        s.actor('PointInSpace')
        s.actor('XComSpawnPoint_Alien')

        m = cls.m = Made('Map')
        cls.listener = {}
        cls.reply = m.op('SeqEvent_RemoteEvent', outs=[m.op('SeqAct_SpawnAlien')], EventName=name('ToMap'))
        cls.victory = m.op('SeqEvent_OnMissionVictory', outs=[m.op('SeqAct_ActivateNarrative')])
        cls.ufo = m.actor('TriggerVolume')
        m.op('SeqEvent_Touch', outs=[m.op('SeqAct_ActivateNarrative')], Originator=obj(cls.ufo))
        cls.quiet_point = m.actor('XComSquadVisiblePoint', Narrative=obj(-1))
        cls.levels = {'Map': kt.read_level(m), 'Map_Stream': kt.read_level(s)}
        cls.plan = kt.plan(cls.levels, own='Map')

    def names(self, *keys):
        return sorted(short(self.levels['Map_Stream'], self.n[k]) for k in keys)

    def paths(self, *keys):
        return sorted(self.levels['Map_Stream'].path[self.n[k]] for k in keys)

    def test_the_events_that_only_speak_are_switched_off(self):
        p = self.plan['Map_Stream']
        self.assertEqual(p['events'], self.paths('start', 'turn', 'talkTouch', 'waterTouch', 'seenEvent'))
        self.assertEqual(p['events'][0].split('.')[0], 'Main_Sequence')
        # (a line each; the mission's line stays, and so do those of chains that do more: the gate closed, the
        # sub-sequence entered, the event heard across)
        self.assertEqual((p['voiceLines'], p['left']), (5, 4))

    def test_a_sight_point_goes_only_when_what_it_starts_only_speaks(self):
        p = self.plan['Map_Stream']
        self.assertEqual((p['sight'], p['keepSight']), (self.names('seen'), self.names('found')))

    def test_a_trigger_volume_goes_only_when_its_touch_only_speaks(self):
        self.assertEqual(self.plan['Map_Stream']['volumes'], self.names('talkVolume'))

    def test_the_maps_own_level(self):
        # its touch's event is the clear's by its class; its closing line goes; its sight point that only speaks goes
        own, level = self.plan['Map'], self.levels['Map']
        self.assertEqual(own['events'], [level.path[self.victory]])
        self.assertEqual((own['volumes'], own['sight'], own['keepSight']), ([], [short(level, self.quiet_point)], []))
        self.assertEqual(own['voiceLines'], 1)

    def test_an_event_heard_across_counts_as_its_listener(self):
        # the map's listener of ToMap spawns an alien: the stream's Cross event is not clean; with a listener that only
        # speaks it is talk-only
        self.assertNotIn(self.paths('cross')[0], self.plan['Map_Stream']['events'])
        m = Made('Map')
        m.op('SeqEvent_RemoteEvent', outs=[m.op('SeqAct_ActivateNarrative')], EventName=name('ToMap'))
        plan = kt.plan({'Map': kt.read_level(m), 'Map_Stream': self.levels['Map_Stream']}, own='Map')
        self.assertIn(self.paths('cross')[0], plan['Map_Stream']['events'])

    def test_a_level_of_talk_alone(self):
        self.assertFalse(kt.talk_only_level(self.plan['Map_Stream']))
        t = Made('Talk_Stream')
        t.actor('WorldInfo')
        t.actor('PointInSpace')
        point = t.actor('XComSquadVisiblePoint', nmRemoteEventToTrigger=name('GlobeSeen'))
        t.op('SeqEvent_RemoteEvent', outs=[t.op('SeqAct_ActivateNarrative')], EventName=name('GlobeSeen'))
        t.op('SeqEvent_RemoteEvent', EventName=name('PieceBroken'))          # leads nowhere
        t.actor('TriggerVolume')                                            # no event names it
        plan = kt.plan({'Map': self.levels['Map'], 'Talk_Stream': kt.read_level(t)}, own='Map')
        self.assertTrue(kt.talk_only_level(plan['Talk_Stream']))
        self.assertEqual(plan['Talk_Stream']['sight'], [kt._short(t.name(point))])
        empty = Made('Empty_Stream')
        empty.actor('WorldInfo')
        self.assertTrue(kt.talk_only_level(kt.plan({'Empty_Stream': kt.read_level(empty)})['Empty_Stream']))
        # a spawn point, or a water volume, is more than talk
        t.actor('XComSpawnPoint')
        self.assertFalse(kt.talk_only_level(kt.plan({'Talk_Stream': kt.read_level(t)})['Talk_Stream']))

    def test_a_level_that_cant_be_read_whole_leaves_every_level_whole(self):
        bad = Made('Bad_Stream')
        bad.op('SeqEvent_RemoteEvent', outs=[bad.op('SeqAct_ActivateNarrative')], EventName=name('X'))
        bad.properties = lambda i: (_ for _ in ()).throw(ValueError('cut short')) if bad.cls(i) == 'SeqAct_ActivateNarrative' else (bad.rows[i][3], 0)
        plan = kt.plan(dict(self.levels, Bad_Stream=kt.read_level(bad)), own='Map')
        for level in plan.values():
            self.assertEqual((level['events'], level['sight'], level['volumes'], level['talkOnly']), ([], [], [], False))
            self.assertTrue(level['unread'])
        # the map's own sight points that fire nothing still go (the clear took them all by their class)
        self.assertEqual(plan['Map']['keepSight'], [])
        self.assertEqual(plan['Map_Stream']['keepSight'], self.names('seen', 'found'))


C = labpaths.lwr_cooked()
EXALT, NO_EXALT = labpaths.install_map('EWI_ExaltHQAssault')


def world(name, streams):
    folders = [C, C.parents[2] / 'XComGame' / 'CookedPCConsole'] if C else []
    find = lambda n: next((f / (n + '.upk') for f in folders if (f / (n + '.upk')).is_file()), None)  # noqa: E731
    return kt.read_world(find(name), {s: find(s) for s in streams})


@unittest.skipUnless(EXALT and EXALT.exists(), NO_EXALT)
class InstalledMaps(unittest.TestCase):
    def test_exalt_hqs_raid_level_holds_nothing_but_talk(self):
        plan, read, missing = world('EWI_ExaltHQAssault', ['EWI_ExaltHQAssault_Stream', 'CIN_FastropeIntros', 'patch_exalthq',
                                                           'patch_hide_randomized_objects'])
        self.assertEqual(missing, [])
        stream = plan['EWI_ExaltHQAssault_Stream']
        self.assertTrue(kt.talk_only_level(stream))
        # its nine lines (the battle's start, the turns' robot voice, the lounge, the hologlobe, the tech, the victory)
        # off by six events, and its four sight points out
        self.assertEqual((len(stream['events']), stream['voiceLines'], stream['left'], len(stream['sight'])), (6, 9, 0, 4))
        self.assertFalse(plan['EWI_ExaltHQAssault']['events'])

    def test_the_exports_counts(self):
        # export 51 (export.talk_counts): the map's own voice lines a clear switches off, each stream's counts and
        # whether it holds nothing but talk, the bomb donor's counts
        import export
        result = dict(triggerCounts=dict(volumes=1, water=0, sight=0),
                      streams={'EWI_ExaltHQAssault_Stream': {}, 'patch_exalthq': {}},
                      donors={'Special/Bomb': dict(stream='URB_Slaughterhouse_Stream')})
        export.talk_counts(Package(EXALT), result, lambda what, error: self.fail('%s: %s' % (what, error)))
        self.assertEqual(result['triggerCounts']['talk'], 0)
        self.assertEqual(result['streams']['EWI_ExaltHQAssault_Stream'],
                         dict(talk=dict(events=6, voiceLines=9, sight=4, volumes=0, left=0), talkOnly=True))
        self.assertEqual(result['streams']['patch_exalthq']['talkOnly'], False)
        self.assertEqual(result['donors']['Special/Bomb']['talk']['volumes'], 15)

    def test_the_temple_ships_empty_level_and_industrial_offices_pods(self):
        plan, _, _ = world('TempleShip', ['TempleShip_Stream', 'CIN_TP12A_ArriveTempleShip'])
        self.assertTrue(kt.talk_only_level(plan['TempleShip_Stream']))
        # its own level: the turn's line and ten named events speak; the one sight point that starts the mission stays
        self.assertEqual((len(plan['TempleShip']['events']), plan['TempleShip']['voiceLines'], len(plan['TempleShip']['keepSight'])),
                         (11, 16, 1))
        plan, _, _ = world('URB_IndustrialOffice', ['URB_IndustrialOffice_Stream', 'URB_IndustrialOffice_CNH', 'CIN_DropshipIntros'])
        assault = plan['URB_IndustrialOffice_Stream']
        self.assertFalse(kt.talk_only_level(assault))      # its four pods
        self.assertEqual((len(assault['events']), assault['voiceLines'], len(assault['sight'])), (3, 3, 1))

    def test_a_covert_extractions_arrays_keep_calling_their_reinforcements(self):
        # F-330: the four Array<N>Proximity listeners fire SpawnArray<N>Reinforcements, which no listener hears but the
        # wave system's sets start by: they stay on; the reminder volume and the two talk-only events go
        plan, _, missing = world('URB_LiquorStore', ['URB_LiquorStore_CovExt', 'CIN_DropshipIntros', 'patch_liquorestore'])
        level = plan['URB_LiquorStore_CovExt']
        self.assertEqual([e.rsplit('.', 1)[-1] for e in level['events']],
                         ['SeqEvent_RemoteEvent_0', 'SeqEvent_RemoteEvent_14', 'SeqEvent_Touch_2'])
        self.assertEqual(level['volumes'], ['TriggerVolume_2'])


@unittest.skipUnless(os.environ.get('XCOM_INSTALL_TESTS'), 'the checks over every map run with every suite, or with '
                     'python tools/run_tests.py viewer --install')
@unittest.skipUnless(EXALT and EXALT.exists(), NO_EXALT)
class EveryBaseMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import installs
        import maplist
        import mapsini
        records = collections.OrderedDict()
        text = installs.maps_text(C.parents[2]).replace('\r\n', '\n')
        for line in maplist.records(text):
            records.setdefault(mapsini.field(line, 'Name'), set()).update(mapsini.slot_streams(line))
        cls.plans = {name: world(name, sorted(streams | {'URB_Slaughterhouse_Stream'}))[0] for name, streams in records.items()}
        cls.missions = {s for streams in records.values() for s in streams
                        if not (s.upper().startswith('CIN_') or mapsini.is_patch(s))}

    def test_two_missions_levels_hold_nothing_but_talk(self):
        found = {level for plan in self.plans.values() for level, p in plan.items()
                 if level in self.missions and kt.talk_only_level(p)}
        self.assertIn('URB_ResearchOutpost_CovExt', self.plans['URB_ResearchOutpost_EWI'])  # bare MapName (F-415)
        self.assertEqual(len([m for m in self.missions if any(m in plan for plan in self.plans.values())]), 48)
        self.assertEqual(found, {'EWI_ExaltHQAssault_Stream', 'TempleShip_Stream'})
        self.assertFalse([name for name, plan in self.plans.items() if any(p['unread'] for p in plan.values())])

    def test_the_maps_own_sight_points_that_start_more_than_talk_stay(self):
        kept = {name: plan[name]['keepSight'] for name, plan in self.plans.items() if plan[name]['keepSight']}
        self.assertEqual(sorted(kept), ['EWI_ChryssalidHive', 'EWI_MeldTutorial', 'TempleShip'])
        self.assertEqual(sum(len(v) for v in kept.values()), 5)
        gone = sum(len(plan[name]['sight']) for name, plan in self.plans.items())
        print('\nown levels: %d sight points go, 5 stay; events off: %s' % (gone, {
            name: plan[name]['events'] for name, plan in self.plans.items() if plan[name]['events']}))


if __name__ == '__main__':
    unittest.main()
