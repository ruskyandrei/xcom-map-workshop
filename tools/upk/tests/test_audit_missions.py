"""The missions census (audit_missions.py; the EXALT missions plan's Part A): its rules on made-up values (records
written with and without quotes, commented ones, a box holding a point, the nearest of some points, the landings left
to the game's pick once a level's script has removed what it removes, the comparison of graphs, a saved string's
text), and what it reads of the install's URB_LiquorStore_CovExt (skipped without the install)."""
import collections
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('upk', 'viewer', 'lab')
import audit_missions as audit  # noqa: E402
import labpaths  # noqa: E402

LIQUOR, NO_LIQUOR = labpaths.install_map('URB_LiquorStore_CovExt')

RECORDS = '\n'.join((
    'Maps=( MapFamily="URB_A", Name="URB_A", DisplayName="URB_A (Covert Extraction) |0", '
    'MissionType=eMission_CovertOpsExtraction, StreamingMaps[0]=(MapName="CIN_DropshipIntros"), '
    'StreamingMaps[1]=(MapName="URB_A_CovExt"), StreamingMaps[2]=(MapName="patch_a"))',
    'Maps=( MapFamily="URB_B", Name="URB_B", MissionType=eMission_CovertOpsExtraction, '
    'StreamingMaps[0]=(MapName="CIN_FastropeIntros"), StreamingMaps[1]=(MapName=URB_B_CovExt))',
    ';Maps=( MapFamily=URB_C, Name=URB_C, DisplayName="URB_C (Test Map)", MissionType=eMission_CaptureAndHold, '
    'StreamingMaps[0]=(MapName=URB_C_CaptureTest))',
    'Maps=( MapFamily="URB_D", Name="URB_D", MissionType=eMission_Abduction, StreamingMaps[0]=(MapName="URB_D_x"))',
    '; a comment that names eMission_CaptureAndHold but is no record',
))


class Records(unittest.TestCase):
    def test_a_stream_is_read_with_or_without_quotes(self):
        self.assertEqual(audit.streams_of(RECORDS.splitlines()[1]), ['CIN_FastropeIntros', 'URB_B_CovExt'])

    def test_the_two_kinds_live_and_commented(self):
        found = audit.exalt_records(RECORDS)
        self.assertEqual([(r['map'], r['kind'], r['live'], r['level'], r['intro'], r['test']) for r in found], [
            ('URB_A', 'CovertOpsExtraction', True, 'URB_A_CovExt', 'CIN_DropshipIntros', False),
            ('URB_B', 'CovertOpsExtraction', True, 'URB_B_CovExt', 'CIN_FastropeIntros', False),
            ('URB_C', 'CaptureAndHold', False, 'URB_C_CaptureTest', None, True)])


class Places(unittest.TestCase):
    BOX = dict(min=[0.0, 0.0, 0.0], max=[288.0, 480.0, 192.0])

    def test_a_box_holds_a_point_on_its_first_axes(self):
        self.assertTrue(audit.inside(self.BOX, [100.0, 100.0, 500.0], axes=2))
        self.assertFalse(audit.inside(self.BOX, [100.0, 100.0, 500.0], axes=3))
        self.assertTrue(audit.inside(self.BOX, [289.0, 0.0, 0.0], margin=1.0))
        self.assertEqual(audit.size_of(self.BOX), [288.0, 480.0, 192.0])
        self.assertEqual(audit.centre_of(self.BOX), [144.0, 240.0, 96.0])

    def test_the_nearest_and_farthest_of_some_points(self):
        near2d, near3d, far2d = audit.distances([0.0, 0.0, 0.0], [[300.0, 400.0, 0.0], [0.0, 96.0, 72.0]])
        self.assertEqual((near2d, near3d, far2d), (96.0, 120.0, 500.0))
        self.assertIsNone(audit.distances([0.0, 0.0, 0.0], []))


class GroupsLeft(unittest.TestCase):
    def test_a_map_landing_tagged_deleteme_leaves_the_level_s_own(self):
        got = audit.groups_left([dict(group='deleteme')], [dict(group='XComSpawnPoint'), dict(group=None)],
                                ['deleteme', 'FogPod'])
        self.assertEqual((got['groups'], got['atPlayCount0'], got['removedFromMap'], got['shared']),
                         (['XComSpawnPoint'], 'XComSpawnPoint', ['deleteme'], []))

    def test_tags_sort_as_text_with_their_case_and_a_shared_tag_is_one_group(self):
        got = audit.groups_left([dict(group='Group0'), dict(group='deleteme')], [dict(group='XComSpawnPoint')], [])
        self.assertEqual(got['groups'], ['Group0', 'XComSpawnPoint', 'deleteme'])
        got = audit.groups_left([dict(group='XComSpawnPoint')], [dict(group='XComSpawnPoint')], ['deleteme'])
        self.assertEqual((got['count'], got['shared']), (1, ['XComSpawnPoint']))


class Graphs(unittest.TestCase):
    def test_each_level_against_the_one_nearest_all_the_others(self):
        same = (collections.Counter({'A': 2, 'B': 1}), collections.Counter({'A -out 0/in 0-> B': 1}))
        more = (collections.Counter({'A': 2, 'B': 1, 'C': 1}), collections.Counter({'A -out 0/in 0-> B': 1}))
        got = audit.graph_differences({'one': same, 'two': same, 'three': more})
        self.assertIn(got['template'], ('one', 'two'))
        self.assertTrue(got['levels']['one']['same'])
        self.assertEqual((got['levels']['three']['opsAdded'], got['levels']['three']['ops']['added']), (1, ['C']))
        self.assertEqual(audit.graph_differences({}), dict(template=None, levels={}))

    def test_a_saved_string_s_text(self):
        self.assertEqual(audit.text_of(b'\x06\x00\x00\x00Hello\x00'), 'Hello')
        self.assertEqual(audit.text_of(b'\xfd\xff\xff\xffH\x00i\x00\x00\x00'), 'Hi')
        self.assertEqual(audit.text_of(b'\x00\x00\x00\x00'), '')
        self.assertEqual(audit.text_of('as it is'), 'as it is')


@unittest.skipUnless(LIQUOR, NO_LIQUOR)
class LiquorStore(unittest.TestCase):
    """URB_LiquorStore_CovExt as the install has it (read 5 December 2026)."""

    @classmethod
    def setUpClass(cls):
        from package import Package
        import scene_metadata
        cls.p = Package(LIQUOR)
        cls.script = audit.Script(cls.p)
        cls.entry = audit.level_census(cls.p, 'CovertOpsExtraction', cls.script, scene_metadata.landing_metadata(cls.p))

    def test_four_arrays_each_with_its_own_events_and_wave_set(self):
        arrays = self.entry['arrays']
        self.assertEqual(len(arrays), 4)
        self.assertEqual(sorted(a['events']['hacked'] for a in arrays), ['Array%dHacked' % n for n in (1, 2, 3, 4)])
        for a in arrays:
            self.assertEqual(a['setEvent'], 'SpawnArray%sReinforcements' % a['events']['hacked'][5], a['actor'])
            self.assertEqual(a['setBy'], 'nearby')

    def test_three_trigger_volumes_hold_the_marker_and_two_start_a_touch_event(self):
        triggers = {t['actor']: t for t in self.entry['triggerVolumes']}
        self.assertEqual(sorted(triggers), ['TriggerVolume_0', 'TriggerVolume_1', 'TriggerVolume_2'])
        self.assertTrue(all(t['holdsMarker'] for t in triggers.values()))
        self.assertEqual([x['comment'] for x in triggers['TriggerVolume_1']['touch']], ['Reinforcements volume'])
        self.assertEqual([x['comment'] for x in triggers['TriggerVolume_2']['touch']], ['Reminder volume'])
        self.assertEqual((triggers['TriggerVolume_0']['size'], triggers['TriggerVolume_0']['touch']), ([288.0, 480.0, 192.0], []))

    def test_the_evac_variables_and_what_its_script_removes_as_it_loads(self):
        evac = {k: [h['actor'] for h in v] for k, v in self.entry['evacVariables'].items()}
        self.assertEqual(evac, dict(pisEvac=['PointInSpace_4'], pisEvacWaypoint=['XComLevelActor_5'],
                                    pisEvacWaypointIcon=['Emitter_0']))
        self.assertEqual(self.entry['marker']['archetype'], 'ARC_largeWaypoint_Floor')
        self.assertEqual(sorted((r['tag'], r['startedBy']) for r in self.entry['removesByTag']),
                         [('FogPod', ['SeqEvent_LevelLoaded']), ('deleteme', ['SeqEvent_LevelLoaded'])])

    def test_no_landing_of_its_own_and_one_operative_point(self):
        self.assertEqual((self.entry['ownLandings'], self.entry['dropshipVolumes']), ([], []))
        self.assertEqual([o['actor'] for o in self.entry['operativePoints']], ['XComSpawnPoint_0'])
        self.assertEqual((len(self.entry['waveSets']), self.entry['dropIns']['placed'], self.entry['pods']), (5, 40, 2))


if __name__ == '__main__':
    unittest.main()
