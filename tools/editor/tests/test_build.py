"""The editor's Build (tools/editor/build.py): a saved project to a variant package, with the tools it runs stubbed."""
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402
import compiler  # noqa: E402
import editor_fixtures  # noqa: E402
import mapsini  # noqa: E402  (the one writer of a DefaultMaps.ini record, on the path through build)

COMPRESS = build.compress_package       # the real pass (the Builds tests give a stand-in)
TEXELS = build.unread_texels           # the real planner of the texels no record reads (likewise)
BASE = b'pristine bar'
VARIANT, PATCH = 'URB_Bar_Test_1234', 'patch_urb_bar_test_1234'
PICTURE_PROJECT = '0f8b2c4e-1d2a-4b6c-8e9f-123456789abc'       # a project with a map picture has a real id (pictures.py)
INTRO = 'CIN_DropshipIntros_%s' % VARIANT      # the variant's own landing intro (intro_copy.py, F-45)
# a compiled spec's objects (test_compiler covers the compiler): a copy the Build makes in the map, and a hide
COPY = dict(type='copy', location=[1, 2, 0], poses=[dict(location=[1, 2, 0], rotation=[0, 16384, 0])],
            labels=['XComLevelActor_1_copy1'], boxes=[[0, 1, 0, 1, 0, 1]], classes=['XComLevelActor'],
            extra=['bLogTiles=False'], **{'from': ['XComLevelActor_1']})
HIDE = dict(type='hide', exact=True, location=[0, 0, 0], alsoHide=['XComLevelActor_2'], labels=['delete:XComLevelActor_2'],
            boxes=[[90, 100, -5, 5, 0, 50]])
# a copy of a class the Build can't make in the map (a door; none in M1 yet): it stays the patch's
DOOR = dict(COPY, labels=['XComInteractiveLevelActor_3_copy2'], classes=['XComInteractiveLevelActor'],
            **{'from': ['XComInteractiveLevelActor_3']})
NATIVE_HIDE = dict(name='XComLevelActor_2', label='delete:XComLevelActor_2', box=[90, 100, -5, 5, 0, 50])
# the compiler's lights object (editor lights plan, 4.2 and 9.5): a moved spot, a recoloured point light, an added
# disabled copy, a recipe spot, a deletion, and a glowing piece's generated light following it
SPOT_BEFORE = dict(color=[255, 255, 255], brightness=1.0, radius=1024.0, falloffExponent=2.0, innerConeAngle=0.0,
                   outerConeAngle=44.0, enabled=True, location=[0.0, 0.0, 300.0], rotation=[-16384, 0, 0])
LIGHTS = dict(type='lights',
              deletes=[dict(name='SpotLight_3', label='delete:SpotLight_3', kind='spot', role='static', reach=[0] * 6)],
              changes=[dict(name='SpotLight_53', label='SpotLight_53', kind='spot', role='static',
                            location=[96.0, 0.0, 300.0], rotation=[-16384, 0, 0], set={},
                            light=dict(SPOT_BEFORE, location=[96.0, 0.0, 300.0]), before=SPOT_BEFORE),
                       dict(name='PointLight_0', label='PointLight_0', kind='point', role='static',
                            location=[1.0, 2.0, 3.0], rotation=[0, 0, 0], set=dict(color=[255, 0, 0]),
                            before=dict(color=[255, 255, 255], location=[1.0, 2.0, 3.0], rotation=[0, 0, 0]))],
              adds=[dict(name='SpotLight_53_copy7', label='SpotLight_53_copy7', kind='spot', role='static',
                         location=[0, 0, 0], rotation=[0, 0, 0], light=dict(enabled=False), guidSeed='p|x',
                         **{'from': 'SpotLight_53'}),
                    dict(name='SpotLight_copy8', label='SpotLight_copy8', kind='spot', role='static',
                         template=dict(kind='spot', version=1), location=[0, 0, 0], rotation=[0, 0, 0],
                         light=SPOT_BEFORE, guidSeed='p|y')],
              area=[dict(op='move', name='GeneratedMeshAreaLight_370', light='GeneratedMeshAreaLight_370',
                         owner='XComLevelActor_9', ownerEntity='XComLevelActor_9', location=[0, 0, 0],
                         rotation=[0, 0, 0])])


def record(name):
    """The game's DefaultMaps.ini record of the map `name` (editor_fixtures.record), as text."""
    return editor_fixtures.record(name).decode('latin-1')


def _stream(k, name):
    return 'StreamingMaps[%d]=( MapName="%s", Loc=( X=0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) )' % (k, name)


# EXALT HQ's one record under LWR 3, the EXALT raid's (its level of voice lines in slot 0), shortened
EXALT_RAID = ('Maps=( MapFamily="EWI_ExaltHQAssault", Name="EWI_ExaltHQAssault", DisplayName="EWI_ExaltHQAssault (Exalt '
              'Headquarters Assault)", MissionType=eMission_ExaltRaid, bInRotation=True, TimeOfDay=eMissionTime_Night, '
              'ShipType=eShip_None, eRegion=eMissionRegion_None, CouncilType=eFCMType_None, NewMap=True, '
              'DynamicAliens[0]=eChar_None, DynamicAliens[1]=eChar_None, '
              + ', '.join(_stream(k, n) for k, n in ((0, 'EWI_ExaltHQAssault_Stream'), (1, 'CIN_FastropeIntros'),
                                                     (2, 'patch_exalthq'), (5, 'patch_hide_randomized_objects'))) + ' )')


def shell_floor_off(raw):
    """The --floor-off pieces shell.py's own parser reads from its command line `raw` (its @FILE read), its work not
    done."""
    import shell
    got = {}
    k = next(i for i, a in enumerate(raw) if a.endswith('shell.py'))
    with mock.patch.object(shell, 'equip', lambda *a, **kw: (got.update(kw), dict(shelled=None))[1]), \
            mock.patch.object(sys, 'argv', ['shell.py'] + raw[k + 1:]), mock.patch('builtins.print'):
        shell.main()
    return got['floor_off']


class ConfigLines(unittest.TestCase):
    def test_paired_council_keeps_identity_levels_and_separate_flights(self):
        import council_pairs
        import installs
        import map_identity
        base, source = 'URB_ResearchOutpost_EWI', 'URB_ResearchOutpost'
        ordinary = record('researchoutpost_ewi')
        assault = (f'Maps=(Name="{source}",MapFamily="{source}",DisplayName="Research Assault",'
                   'MissionType=eMission_Special,CouncilType=eFCMType_Assault,bInRotation=False,'
                   'ShipType=eShip_None,StreamingMaps[0]=(MapName=URB_ResearchOutpost_Stream),'
                   'StreamingMaps[1]=(MapName=CIN_DropshipIntros),StreamingMaps[2]=(MapName=patch_researchoutpost))')
        rescue = (f'Maps=(Name="{source}",MapFamily="{source}",DisplayName="Research Rescue",'
                  'MissionType=eMission_Special,CouncilType=eFCMType_Rescue,bInRotation=False,'
                  'ShipType=eShip_None,DynamicAliens[0]=eChar_Thinman,StreamingMaps[0]=(MapName=URB_ResearchOutpost_Rescue))')
        lines = [ordinary, assault, rescue]
        current = [r.encode('latin-1') for r in lines]
        selection = [dict(record=0), dict(kind='Special/Assault'), dict(kind='Special/Rescue')]
        own = build.config_lines(lines, None, None, base, VARIANT, None, None)
        self.assertEqual(own['recordMissions'], [[0]])
        intro = {'CIN_DropshipIntros': 'OtherFlight', 'CIN_FastropeIntros': 'OwnRope'}
        both = build.config_lines(lines, None, None, base, VARIANT, None, None, intros=intro,
                                  missions_list=selection, lwr=True, loadout_area=2)
        self.assertEqual(both['recordMissions'], [[0], ['Special/Assault'], ['Special/Rescue']])
        self.assertEqual(mapsini.slot_streams(both['maps'][0])[0], 'OwnRope')
        self.assertEqual(mapsini.slot_streams(both['maps'][1]),
                         ['URB_ResearchOutpost_Stream', council_pairs.intro_name(VARIANT), 'patch_researchoutpost'])
        self.assertEqual(mapsini.slot_streams(both['maps'][2]), ['URB_ResearchOutpost_Rescue'])
        self.assertIn('eChar_Thinman', both['maps'][2])
        m = dict(source=dict(map=base), variant=VARIANT, config=both, loadoutArea=2)
        self.assertEqual(installs.build_record(m, current, 'Special/Rescue')[0], both['maps'][2].encode('latin-1'))
        for pack in (True, False):
            plan = installs.rotation_plan(current, m, mode='replace', pack=pack, lwr=True)
            self.assertEqual(plan['standsFor'], lines)
            for old, new in zip(lines[1:], plan['block'][2:]):
                self.assertEqual(mapsini.field(new, 'Name'), VARIANT)
                self.assertEqual(mapsini.field(new, 'MapFamily'), source)
                self.assertEqual(mapsini.field(new, 'DisplayName'), mapsini.field(old, 'DisplayName'))
                self.assertEqual(mapsini.unquoted(new, 'bInRotation'), 'False')
        with self.assertRaisesRegex(installs.InstallError, 'Replace'):
            installs.rotation_plan(current, m, mode='additional', lwr=True)
        with self.assertRaises(installs.InstallError):
            installs.rotation_plan(current[:-1], m, mode='replace', lwr=True)
        with self.assertRaisesRegex(installs.InstallError, 'differs'):
            changed = current[:-1] + [current[-1].replace(b'Research Rescue', b'Alternate Rescue')]
            installs.rotation_plan(changed, m, mode='replace', lwr=True)
        single = build.config_lines(lines, None, None, base, VARIANT, None, None, missions_list=selection[-1:])
        plan = installs.rotation_plan(current, dict(source=m['source'], variant=VARIANT, config=single),
                                      mode='replace', pack=True, lwr=True)
        self.assertEqual(plan['standsFor'], [rescue])
        self.assertEqual(len(plan['kept']), 1)
        available = council_pairs.records(base, lines)
        preview = map_identity.preview([ordinary], VARIANT, selected=selection, council=available)
        self.assertTrue(preview['ok'], preview)
        self.assertEqual(preview['rows'][1]['sourceMap'], source)
        for bad in (lines[:-1], lines + [rescue], [ordinary, assault, ';' + rescue],
                    [ordinary, assault, rescue.replace('ResearchOutpost_Rescue', 'Other_Rescue')]):
            with self.assertRaises(build.BuildError):
                build.config_lines(bad, None, None, base, VARIANT, None, None, missions_list=selection)
        self.assertFalse(council_pairs.records('URB_Other_EWI', lines))

    def test_bare_streams_select_the_intro_and_write_both_copies(self):
        source = record('researchoutpost_ewi')
        base = 'URB_ResearchOutpost_EWI'
        intro, level = 'CIN_FastropeIntros', 'URB_ResearchOutpost_CovExt'
        for line in (source, source.replace('"' + base + '"', base)):
            self.assertEqual(build.intro_streams([line]), [intro])
            copies = {intro: intro + '_Test', level: level + '_Test'}
            config = build.config_lines([line], None, None, base, VARIANT, None, None, intros=copies)
            self.assertEqual(mapsini.slot_streams(config['maps'][0]), [*copies.values(), 'patch_researchoutpost'])
            self.assertEqual(mapsini.stream_slots(config['maps'][0]), [0, 1, 2])
            self.assertEqual(mapsini.field(config['maps'][0], 'Name'), VARIANT)

    def test_the_base_record_renamed_out_of_rotation_with_the_patch_in_a_free_slot(self):
        bar = record('bar')
        c = build.config_lines(['[XComGame.XComMapManager]', bar, record('templeship')],
                               ['LZArray=(MapName="URB_Bar",StartLoc=(X=1,Y=2,Z=3))', ';LZArray=(MapName="URB_Bar")',
                                'LZArray=(MapName="Other",StartLoc=(X=0,Y=0,Z=0))'],
                               ['AbductionMapRules=(iMaxDifficulty=eMissionDiff_Moderate, Map="URB_Bar")'],
                               'URB_Bar', VARIANT, PATCH, '%s (Test) |0' % VARIANT)
        line, = c['maps']
        self.assertEqual(c['missions'], ['Abduction'])
        self.assertIn('Name="%s"' % VARIANT, line)
        self.assertIn('DisplayName="%s (Test) |0"' % VARIANT, line)
        self.assertIn('MapFamily="URB_Bar"', line)
        self.assertRegex(line, r'bInRotation=False')
        # Bar's record streams slots 0, 1 and 5 already: the patch goes in 2
        self.assertEqual(c['streamSlots'], [2])
        self.assertIn('StreamingMaps[2]=( MapName="%s"' % PATCH, line)
        self.assertEqual(line.count('StreamingMaps['), bar.count('StreamingMaps[') + 1)
        self.assertEqual(c['landingZones'], ['LZArray=(MapName="%s",StartLoc=(X=1,Y=2,Z=3))' % VARIANT])
        self.assertEqual(c['miniMods'], ['AbductionMapRules=(iMaxDifficulty=eMissionDiff_Moderate, Map="%s")' % VARIANT])

    def test_a_cleared_maps_records_stream_none_of_its_patch_levels(self):
        # KB-23: patch_bar and patch_hide_randomized_objects out, before the intro copy and the patch go in
        bar = record('bar')
        c = build.config_lines(['[XComGame.XComMapManager]', bar], None, None, 'URB_Bar', VARIANT, PATCH,
                               '%s (Test) |0' % VARIANT, intros={'CIN_DropshipIntros': INTRO}, drop_patches=True)
        line, = c['maps']
        self.assertEqual(c['droppedStreams'], ['patch_bar', 'patch_hide_randomized_objects'])
        self.assertEqual(mapsini.slot_streams(line), [INTRO, PATCH])
        self.assertEqual((mapsini.stream_slots(line), c['streamSlots']), ([0, 1], [1]))
        # without it, as before, and the result has no droppedStreams
        c = build.config_lines(['[XComGame.XComMapManager]', bar], None, None, 'URB_Bar', VARIANT, PATCH, '%s (Test) |0' % VARIANT)
        self.assertNotIn('droppedStreams', c)
        self.assertIn('MapName="patch_bar"', c['maps'][0])

    def test_the_projects_time_of_day_is_each_records_time_of_day(self):
        # the time of day (game-likeness plan, T-S2): every record the variant gets, an added kind's too, says the time
        # the project sets, written by mapsini's one writer; nothing else of the record changes
        bar = record('bar')
        self.assertEqual(mapsini.unquoted(bar, 'TimeOfDay'), 'eMissionTime_Night')
        terror = mapsini.set_field(bar, 'MissionType', 'eMission_TerrorSite', quoted=False)
        c = build.config_lines([bar, terror], None, None, 'URB_Bar', VARIANT, PATCH, None,
                               missions_list=[dict(record=0), dict(record=1), dict(kind='Special/Bomb')],
                               time_of_day='eMissionTime_Day')
        self.assertEqual(len(c['maps']), 3)
        self.assertEqual([mapsini.unquoted(line, 'TimeOfDay') for line in c['maps']], ['eMissionTime_Day'] * 3)
        self.assertEqual(c['timeOfDay'], 'eMissionTime_Day')
        plain = build.config_lines([bar, terror], None, None, 'URB_Bar', VARIANT, PATCH, None,
                                   missions_list=[dict(record=0), dict(record=1), dict(kind='Special/Bomb')])
        self.assertNotIn('timeOfDay', plain)
        self.assertEqual([line.replace('eMissionTime_Day', 'eMissionTime_Night') for line in c['maps']], plain['maps'])

    def test_the_base_map_is_found_whatever_the_case_of_its_name(self):
        # the farm's file is CsmallScout_Farm.upk and its records, landing zones and rules name CSmallScout_Farm: the
        # game matches names whatever their case, and so does the Build
        bar = record('bar')
        c = build.config_lines(['[XComGame.XComMapManager]', bar],
                               ['LZArray=(MapName="urb_bar",StartLoc=(X=1,Y=2,Z=3))'],
                               ['AbductionMapRules=(iMaxDifficulty=eMissionDiff_Moderate, Map="URB_BAR")'],
                               'Urb_Bar', VARIANT, PATCH, '%s (Test) |0' % VARIANT)
        line, = c['maps']
        self.assertIn('Name="%s"' % VARIANT, line)
        self.assertEqual(c['landingZones'], ['LZArray=(MapName="%s",StartLoc=(X=1,Y=2,Z=3))' % VARIANT])
        self.assertEqual(c['miniMods'], ['AbductionMapRules=(iMaxDifficulty=eMissionDiff_Moderate, Map="%s")' % VARIANT])

    def test_the_variant_streams_its_own_intro_copy_in_place_of_the_original(self):
        bar = record('bar')
        self.assertEqual(build.intro_stream(bar), 'CIN_DropshipIntros')
        self.assertIsNone(build.intro_stream(record('templeship')))      # Temple's arrival names no map
        # the alien bases' entrance picks its scene by map name too (F-76)
        self.assertEqual(build.intro_stream(record('alienbase01')), 'CIN_TP05A_EnteringAlienBase')
        c = build.config_lines([bar], [], [], 'URB_Bar', VARIANT, None, 'x', intros={'CIN_DropshipIntros': INTRO})
        line, = c['maps']
        self.assertIn('StreamingMaps[0]=( MapName="%s"' % INTRO, line)
        self.assertNotIn('MapName="CIN_DropshipIntros"', line)
        self.assertEqual(line.count('StreamingMaps['), bar.count('StreamingMaps['))

    def test_a_map_with_several_records_gets_one_for_each_mission(self):
        bar = record('bar')
        terror = mapsini.set_field(bar.replace('CIN_DropshipIntros', 'CIN_FastropeIntros'), 'MissionType',
                                   'eMission_TerrorSite', quoted=False)
        bomb = mapsini.set_field(mapsini.set_field(bar, 'MissionType', 'eMission_Special', quoted=False), 'CouncilType',
                                 'eFCMType_Bomb', quoted=False)
        self.assertEqual(build.intro_streams([bar, terror, bomb, record('templeship')]),
                         ['CIN_DropshipIntros', 'CIN_FastropeIntros'])
        copies = {'CIN_DropshipIntros': INTRO, 'CIN_FastropeIntros': 'CIN_FastropeIntros_%s' % VARIANT}
        c = build.config_lines(['[XComGame.XComMapManager]', bar, record('bar_terror'), terror, bomb, bomb], [], [],
                               'URB_Bar', VARIANT, PATCH, lambda mission: '%s (Test, %s) |0' % (VARIANT, mission),
                               intros=copies)
        # Bar_Terror is another map; the second bomb record, the same once renamed, is written once
        self.assertEqual(c['missions'], ['Abduction', 'Terror', 'Council bomb'])
        self.assertEqual(len(c['maps']), 3)
        self.assertIn('DisplayName="%s (Test, Terror) |0"' % VARIANT, c['maps'][1])
        self.assertIn('MapName="CIN_FastropeIntros_%s"' % VARIANT, c['maps'][1])
        self.assertIn('MapName="%s"' % INTRO, c['maps'][2])
        self.assertTrue(all('MapName="%s"' % PATCH in line and 'Name="%s"' % VARIANT in line for line in c['maps']))
        self.assertEqual(c['streamSlots'], [2, 2, 2])
        # which of the base map's records each stands for (Play in game picks a mission by them): both bombs are one
        self.assertEqual(c['recordMissions'], [[0], [1], [2, 3]])
        self.assertEqual(c['matchedNames'], [])     # these bombs' display names are Bar's own: no _Bomb in them

    def test_the_projects_missions_alone_and_the_kinds_it_adds(self):
        # mission types plan, D4: records for the listed missions only; an added kind made from the base map's abduction
        bar = record('bar')
        terror = mapsini.set_field(bar, 'MissionType', 'eMission_TerrorSite', quoted=False)
        bomb = mapsini.set_field(mapsini.set_field(bar, 'MissionType', 'eMission_Special', quoted=False), 'CouncilType', 'eFCMType_Bomb', quoted=False)
        maps = ['[XComGame.XComMapManager]', bomb, bar, terror]
        named = lambda mission: '%s (Test, %s) |0' % (VARIANT, mission)  # noqa: E731
        c = build.config_lines(maps, [], [], 'URB_Bar', VARIANT, PATCH, named,
                               missions_list=[dict(kind='Special/Bomb'), dict(record=2), dict(kind='Crash', ship='eShip_UFOSmallScout'),
                                              dict(record=1), dict(kind='Nonsense')])
        self.assertEqual(c['missions'], ['Abduction', 'Terror', 'Council bomb', 'Crashed UFO'])     # added kinds in missions.ADDED_KINDS' order
        self.assertEqual(c['recordMissions'], [[1], [2], ['Special/Bomb'], ['Crash']])
        self.assertTrue(c['missionsFromProject'])
        added_bomb, crash = c['maps'][2], c['maps'][3]
        self.assertIn('MissionType=eMission_Crash', crash)
        self.assertIn('ShipType=eShip_UFOSmallScout', crash)
        self.assertIn('DisplayName="%s (Test, Crashed UFO) |0"' % VARIANT, crash)
        # the bomb: Slaughterhouse's stream (LWR's mutator places its bomb), Long War's _Bomb in the display name
        self.assertIn('CouncilType=eFCMType_Bomb', added_bomb)
        self.assertIn('MapName="URB_Slaughterhouse_Stream"', added_bomb)
        self.assertIn('DisplayName="%s_Bomb (Test, Council bomb) |0"' % VARIANT, added_bomb)
        self.assertTrue(all('bInRotation=False' in l and 'MapName="%s"' % PATCH in l for l in c['maps']))
        # no list: every record of the base map, as before; the template is the abduction, not the first record
        self.assertEqual(build.config_lines(maps, [], [], 'URB_Bar', VARIANT, PATCH, named)['missions'], ['Council bomb', 'Abduction', 'Terror'])
        self.assertEqual(build.template_record([bomb, terror, bar]), bar)
        # two records of one mission that differ: display names of their own
        other = mapsini.set_field(bar, 'TimeOfDay', 'eMissionTime_Day', quoted=False)
        c = build.config_lines([bar, other], [], [], 'URB_Bar', VARIANT, None, named)
        self.assertEqual(c['missions'], ['Abduction', 'Abduction 2'])
        self.assertIn('DisplayName="%s (Test, Abduction 2) |0"' % VARIANT, c['maps'][1])

    def test_starter_only_bomb_loads_its_level_and_every_record_keeps_the_area(self):
        source = ('Maps=(MapFamily="Flat", Name="Flat", DisplayName="Flat (Abduction) |1", '
                  'MissionType=eMission_Abduction, bInRotation=True, TimeOfDay=eMissionTime_Day, '
                  'ShipType=eShip_None, CouncilType=eFCMType_None, StreamingMaps[0]=(MapName="CIN_DropshipIntros"))')
        selected = [dict(record=0), dict(kind='Special/Bomb'), dict(kind='Crash', ship='eShip_UFOSmallScout'),
                    dict(kind='LandedUFO', ship='eShip_UFOAbductor')]
        donor = 'URB_Slaughterhouse_Stream'
        def write(**more):
            return build.config_lines([source], [], [], 'Flat', VARIANT, PATCH, None,
                                      intros={donor: 'BombCopy', 'CIN_DropshipIntros': INTRO}, missions_list=selected,
                                      identity=dict(mode='independent'), blank=True, lwr=True, loadout_area=7, **more)
        c = write()
        self.assertEqual(len(c['maps']), 4)
        for line, row in zip(c['maps'], c['identity']['rows']):
            self.assertEqual(mapsini.field(line, 'DisplayName'), row['display'])
            self.assertTrue(row['display'].endswith(' |7'))
            self.assertEqual(mapsini.unquoted(line, 'ShipType'), row['ship'])
            self.assertEqual(row['streams'], [INTRO] + (['BombCopy'] if row['kind'] == 'Special/Bomb' else []) + [PATCH])
        with self.assertRaisesRegex(build.BuildError, 'Council bomb'):
            write(drop_streams=[donor])

    def test_variant_loadout_area_cannot_merge_records_or_target_plain_ew(self):
        bar = record('bar')
        other = mapsini.set_field(bar, 'DisplayName', mapsini.field(bar, 'DisplayName').replace(' |0', ' |4'))
        self.assertNotEqual(other, bar)
        with self.assertRaisesRegex(build.BuildError, 'same display'):
            build.config_lines([bar, other], [], [], 'URB_Bar', VARIANT, None, None, lwr=True, loadout_area=1)
        with self.assertRaisesRegex(build.BuildError, 'Long War Rebalance'):
            build.config_lines([bar], [], [], 'URB_Bar', VARIANT, None, None, loadout_area=0)
        # Turning both records off for Play must not fold two distinct preview rows into one.
        other = mapsini.set_field(bar, 'bInRotation', 'False', quoted=False)
        config = build.config_lines([bar, other], [], [], 'URB_Bar', VARIANT, None, None, lwr=True, loadout_area=3)
        self.assertEqual(config['recordMissions'], [[0], [1]])
        self.assertEqual(len({mapsini.field(line, 'DisplayName') for line in config['maps']}), 2)

    def test_an_added_bomb_streams_the_variants_copy_of_its_donor(self):
        # spawns plan SP4: the added bomb's objects moved make a copy of Slaughterhouse's stream; the added record
        # streams that copy (a copy replaces its source in every record that streams it), a control record of another
        # kind streams neither
        bar = record('bar')
        copy = 'URB_Slaughterhouse_Stream_%s' % VARIANT
        c = build.config_lines(['[XComGame.XComMapManager]', bar], [], [], 'URB_Bar', VARIANT, PATCH,
                               lambda mission: '%s (Test, %s) |0' % (VARIANT, mission),
                               intros={'URB_Slaughterhouse_Stream': copy},
                               missions_list=[dict(record=0), dict(kind='Special/Bomb')])
        abduction, bomb = c['maps']
        self.assertIn('MapName="%s"' % copy, bomb)
        self.assertNotIn('MapName="URB_Slaughterhouse_Stream"', bomb)
        self.assertNotIn('URB_Slaughterhouse_Stream', abduction)

    def test_a_bomb_records_display_name_keeps_what_long_war_matches(self):
        # Long War throttles a bomb mission's reinforcements by "_Bomb" in the record's display name (plan 2.5)
        bar = record('bar')
        bomb = mapsini.set_field(mapsini.set_field(mapsini.set_field(bar, 'MissionType', 'eMission_Special', quoted=False),
                                                   'CouncilType', 'eFCMType_Bomb', quoted=False),
                                 'DisplayName', 'URB_Bar_Bomb (Mission Variant Bomb Defusal Bar) |0')
        c = build.config_lines(['[XComGame.XComMapManager]', bar, bomb], [], [], 'URB_Bar', VARIANT, PATCH,
                               lambda mission: '%s (Test, %s) |0' % (VARIANT, mission))
        self.assertIn('DisplayName="%s (Test, Abduction) |0"' % VARIANT, c['maps'][0])
        self.assertIn('DisplayName="%s_Bomb (Test, Council bomb) |0"' % VARIANT, c['maps'][1])
        self.assertEqual([(m['record'], m['marker']) for m in c['matchedNames']], [(1, '_Bomb')])
        # one record: the project's name alone, the marker kept all the same; a variant named with it gets no second
        c = build.config_lines([bomb], [], [], 'URB_Bar', VARIANT, None, '%s (Test) |0' % VARIANT)
        self.assertIn('DisplayName="%s_Bomb (Test) |0"' % VARIANT, c['maps'][0])
        c = build.config_lines([bomb], [], [], 'URB_Bar', 'URB_Bar_Bomb_x', None, 'URB_Bar_Bomb_x (Test) |0')
        self.assertIn('DisplayName="URB_Bar_Bomb_x (Test) |0"', c['maps'][0])

    def test_a_record_keeps_its_base_records_own_words(self):
        # LWR map packs plan, section 3: LWR reads a UFO's size from words in the display name, and missions on the
        # globe find a map by it, so it holds the base record's words and nothing of the project's name
        farm = mapsini.set_field(mapsini.set_field(record('bar'), 'Name', 'CSmallScout_Farm'), 'DisplayName',
                                 'CSmallScout_Farm (Crashed Small Scout - Franklin\'s Fancy Farm) |6')
        c = build.config_lines([farm], [], [], 'CSmallScout_Farm', VARIANT, PATCH, None)
        self.assertIn('DisplayName="%s (Crashed Small Scout - Franklin\'s Fancy Farm) |6"' % VARIANT, c['maps'][0])
        # a record without an ending takes the install's; a bomb's keeps what Long War matches
        plain = mapsini.set_field(record('bar'), 'DisplayName', 'URB_Bar (Urban Bar)')
        c = build.config_lines([plain], [], [], 'URB_Bar', VARIANT, PATCH, dict(tail=' |0'))
        self.assertIn('DisplayName="%s (Urban Bar) |0"' % VARIANT, c['maps'][0])
        bomb = mapsini.set_field(record('bar'), 'DisplayName', 'URB_Bar_Bomb (Bomb Defusal Bar) |0')
        c = build.config_lines([bomb], [], [], 'URB_Bar', VARIANT, PATCH, None)
        self.assertIn('DisplayName="%s_Bomb (Bomb Defusal Bar) |0"' % VARIANT, c['maps'][0])

    def test_two_records_with_the_same_words_say_their_missions(self):
        bar = record('bar')
        terror = mapsini.set_field(mapsini.set_field(bar, 'MissionType', 'eMission_TerrorSite', quoted=False),
                                   'DisplayName', 'URB_Bar_T (Beta/Functionality Complete Urban Bar) |0')
        c = build.config_lines([bar, terror], [], [], 'URB_Bar', VARIANT, PATCH, None)
        names = ['DisplayName="%s"' % mapsini.field(line, 'DisplayName') for line in c['maps']]
        self.assertEqual(names, ['DisplayName="%s (Beta/Functionality Complete Urban Bar) |0"' % VARIANT,
                                 'DisplayName="%s (Beta/Functionality Complete Urban Bar, Terror) |0"' % VARIANT])

    def test_an_added_ufo_missions_name_says_its_ship_as_lwr_reads_it(self):
        bar = record('bar')
        listed = [dict(record=0), dict(kind='Crash', ship='eShip_UFOAbductor'), dict(kind='LandedUFO', ship='eShip_UFOSupply')]
        c = build.config_lines([bar], [], [], 'URB_Bar', VARIANT, PATCH, None, missions_list=listed)
        names = [mapsini.field(line, 'DisplayName') for line in c['maps']]
        self.assertEqual(names[0], '%s (Beta/Functionality Complete Urban Bar) |0' % VARIANT)
        self.assertIn(' Abductor ', names[1])
        self.assertTrue(names[1].endswith('Urban Bar, Crashed Abductor UFO) |0'), names[1])
        self.assertIn(' Supply Ship ', names[2])
        self.assertEqual(len(set(names)), 3)
        import missions
        self.assertIn(' Crashed Overseer ', ', ' + missions.added_words(dict(kind='Crash', ship='eShip_UFOEthereal')))
        self.assertIn(' Crashed Destroyer ', ', ' + missions.added_words(dict(kind='Crash', ship='eShip_UFOLargeScout')))
        self.assertEqual(missions.added_words(dict(kind='TerrorSite')), 'Terror')

    def test_the_projects_landing_zones_are_the_variants_lines(self):
        """Clear map plan, step C7: zones without lwr: false, in order, in place of the base map's lines; a zone
        that lands by its line with an evac half a unit higher (spawns.line_zone: the intro tells its volume from plain
        EW's, F-356), a default one as it is."""
        zones = [dict(id='a', location=[719, -1681, 64], direction='north', kind='normal'),
                 dict(id='b', location=[1, 2, 64], direction='east', kind='inside', lwr=False),
                 dict(id='c', location=[5, 6.5, 80], direction='west', kind='normal', missionType='eMission_Abduction'),
                 dict(id='d', location=[7, 8, 64], direction='south', kind='default')]
        lz = ['LZArray=(MapName="URB_Bar",StartLoc=(X=1,Y=2,Z=3))']
        c = build.config_lines([record('bar')], lz, [], 'URB_Bar', VARIANT, PATCH, 'x', zones=zones)
        self.assertEqual(c['landingZones'], [
            'LZArray=(MapName="%s",ESpawnLoc=ESL_Normal,StartLoc=(X=719,Y=-1681,Z=64.5),StartDir=ELZD_North)' % VARIANT,
            'LZArray=(MapName="%s",MissionType=eMission_Abduction,ESpawnLoc=ESL_Normal,StartLoc=(X=5,Y=6.5,Z=80.5),'
            'StartDir=ELZD_West)' % VARIANT,
            'LZArray=(MapName="%s",ESpawnLoc=ESL_Default,StartLoc=(X=7,Y=8,Z=64),StartDir=ELZD_South)' % VARIANT])
        self.assertTrue(c['landingZonesFromProject'])
        self.assertEqual(c['landingZoneIds'], ['a', 'c', 'd'])       # Land here finds a zone's line by them
        self.assertEqual(build.config_lines([record('bar')], lz, [], 'URB_Bar', VARIANT, PATCH, 'x', zones=[])['landingZones'], [])
        # without zones, as before: a copy of the base map's, and no mark
        c = build.config_lines([record('bar')], lz, [], 'URB_Bar', VARIANT, PATCH, 'x')
        self.assertNotIn('landingZonesFromProject', c)
        # a plain install has no landing-zone file: none, whatever the project says
        c = build.config_lines([record('bar')], None, None, 'URB_Bar', VARIANT, PATCH, 'x', zones=zones)
        self.assertEqual((c['landingZones'], c.get('landingZonesFromProject')), (None, None))

    def test_a_map_without_a_record_is_refused_and_one_without_landing_zones_gets_none(self):
        with self.assertRaises(build.BuildError):
            build.config_lines([], ['LZArray=(MapName="URB_Bar")'], [], 'URB_Bar', VARIANT, PATCH, 'x')
        # TempleShip, the final mission, lands no Skyranger and has no landing zones
        c = build.config_lines([record('bar')], ['LZArray=(MapName="Other")'], [], 'URB_Bar', VARIANT, PATCH, 'x')
        self.assertEqual((c['landingZones'], c['miniMods']), ([], []))
        m = dict(variant=VARIANT, patch=PATCH, cache=None, files={'CookedPCConsole/a.upk': 'x'}, builtAt='now',
                 project=dict(id='p', name='n', revision=1), source=dict(map='URB_Bar', sha256='s'), config=c)
        self.assertIn('nothing to add; URB_Bar has no landing zones there', build.readme(m))

    def test_the_intro_map_builds_from_its_commented_out_abduction_record(self):
        # LWR comments out both of Act1_IntroLevel's records; a variant takes the abduction's (maplist.SWITCHED_OFF)
        abduction, tutorial = record('intro_abduction'), record('intro_tutorial')
        c = build.config_lines(['[XComGame.XComMapManager]', abduction, tutorial, record('bar')], [],
                               ['AbductionMapRules=(iMaxDifficulty=eMissionDiff_VeryHard, Map="Act1_IntroLevel")'],
                               'Act1_IntroLevel', 'Act1_IntroLevel_Test_1', PATCH, 'Act1_IntroLevel_Test_1 (Test) |0')
        line, = c['maps']
        self.assertEqual(c['missions'], ['Abduction'])
        self.assertTrue(line.startswith('Maps=( MapFamily="Act1_IntroLevel"'))     # live, without the ';'
        self.assertIn('Name="Act1_IntroLevel_Test_1"', line)
        self.assertRegex(line, r'bInRotation=False')
        self.assertNotIn('Act1_IntroLevel_Script', line)
        self.assertIn('StreamingMaps[1]=( MapName="%s"' % PATCH, line)
        self.assertEqual(c['miniMods'], ['AbductionMapRules=(iMaxDifficulty=eMissionDiff_VeryHard, Map="Act1_IntroLevel_Test_1")'])
        # a commented-out record of another map is no record of it
        with self.assertRaises(build.BuildError):
            build.config_lines([';' + record('bar')], [], [], 'URB_Bar', VARIANT, PATCH, 'x')

    def test_a_record_written_by_hand_with_spaces_around_its_equals_signs_is_one_of_the_maps(self):
        # KB-11: the game reads a record written Name = "URB_Bar", and so do the map list and the install
        # (installs.base_records): the Build finds the same records in the same order, so its records stand for the
        # install's (config.recordMissions), and writes its own copy of that one
        bar = record('bar')
        terror = mapsini.set_field(bar, 'MissionType', 'eMission_TerrorSite', quoted=False)
        spaced = re.sub(r'(?<![A-Za-z])Name="URB_Bar"', 'Name = "URB_Bar"', terror, count=1)
        spaced = spaced.replace('DisplayName="', 'DisplayName  =  "').replace('bInRotation=True', 'bInRotation= True')
        maps = ['[XComGame.XComMapManager]', bar, record('templeship'), spaced]
        self.assertEqual(build.base_records(maps, 'URB_Bar'), [bar, spaced])
        self.assertEqual([l.decode('latin-1') for _, l in build.installs.base_records([m.encode('latin-1') for m in maps], 'URB_Bar')],
                         [bar, spaced])
        c = build.config_lines(maps, [], [], 'URB_Bar', VARIANT, PATCH, None)
        self.assertEqual((c['missions'], c['recordMissions']), (['Abduction', 'Terror'], [[0], [1]]))
        mine = c['maps'][1]
        self.assertEqual((mapsini.field(mine, 'Name'), mapsini.unquoted(mine, 'bInRotation'), mapsini.unquoted(mine, 'MissionType')),
                         (VARIANT, 'False', 'eMission_TerrorSite'))
        self.assertEqual(mapsini.field(mine, 'DisplayName'), '%s (Beta/Functionality Complete Urban Bar, Terror) |0' % VARIANT)
        self.assertIn('StreamingMaps[2]=( MapName="%s"' % PATCH, mine)

    def test_an_added_kind_leaves_out_its_templates_level_that_only_speaks(self):
        # the fixes batch plan, C1: EXALT HQ has one record, the raid's, so an added abduction is made from it; its
        # record streams none of the raid's talk level (Build.talk_left_out names it), keeps the landing intro and
        # the patch levels, and a kept raid record still streams it; an added bomb's own stream stays
        maps = ['[XComGame.XComMapManager]', EXALT_RAID]
        c = build.config_lines(maps, [], [], 'EWI_ExaltHQAssault', VARIANT, PATCH, None,
                               missions_list=[dict(record=0), dict(kind='Abduction'), dict(kind='Special/Bomb')],
                               leave_out=['EWI_ExaltHQAssault_Stream'])
        raid, abduction, bomb = c['maps']
        self.assertEqual(c['leftOutStreams'], ['EWI_ExaltHQAssault_Stream'])
        self.assertEqual(mapsini.slot_streams(raid)[0], 'EWI_ExaltHQAssault_Stream')
        self.assertEqual(mapsini.slot_streams(abduction),
                         ['CIN_FastropeIntros', 'patch_exalthq', 'patch_hide_randomized_objects', PATCH])
        self.assertEqual(mapsini.stream_slots(abduction), [0, 1, 2, 3])
        self.assertIn('MissionType=eMission_Abduction', abduction)
        self.assertEqual(mapsini.slot_streams(bomb)[-2:], ['URB_Slaughterhouse_Stream', PATCH])
        self.assertNotIn('EWI_ExaltHQAssault_Stream', bomb)
        # C4: an added kind made from another mission's record takes none of its words (LWR reads "Exalt Headquarters
        # Assault" in a display name); the kept raid keeps them
        self.assertEqual([mapsini.field(line, 'DisplayName') for line in c['maps']],
                         ['%s (Exalt Headquarters Assault)' % VARIANT, '%s (Abduction)' % VARIANT, '%s_Bomb (Council bomb)' % VARIANT])
        c = build.config_lines(maps, [], [], 'EWI_ExaltHQAssault', VARIANT, PATCH, dict(tail=' |0'),
                               missions_list=[dict(kind='Abduction'), dict(kind='Crash', ship='eShip_UFOAbductor')])
        self.assertEqual([mapsini.field(line, 'DisplayName') for line in c['maps']],
                         ['%s (Abduction) |0' % VARIANT, '%s (Crashed Abductor UFO) |0' % VARIANT])
        # without an added kind, or without a level to leave out, the records are as before
        c = build.config_lines(maps, [], [], 'EWI_ExaltHQAssault', VARIANT, PATCH, None, leave_out=['EWI_ExaltHQAssault_Stream'])
        self.assertNotIn('leftOutStreams', c)
        self.assertIn('MapName="EWI_ExaltHQAssault_Stream"', c['maps'][0])
        c = build.config_lines(maps, [], [], 'EWI_ExaltHQAssault', VARIANT, PATCH, None, missions_list=[dict(kind='Abduction')])
        self.assertNotIn('leftOutStreams', c)
        self.assertIn('MapName="EWI_ExaltHQAssault_Stream"', c['maps'][0])
        self.assertTrue(build.mission_level('EWI_ExaltHQAssault_Stream') and build.mission_level('URB_Bar_CNH'))
        self.assertFalse(build.mission_level('CIN_FastropeIntros') or build.mission_level('Patch_ExaltHQ'))

    def test_cache_names_are_the_variants_own(self):
        # output names plan 4: <Variant>_Lighting, a plain name (lighting_fixture.cache_fname gives number 0)
        self.assertEqual(build.cache_name(VARIANT), VARIANT + '_Lighting')
        self.assertEqual(build.cache_name('BarFix_2'), 'BarFix_2_Lighting')
        sys.path.insert(0, str(HERE.parents[1] / 'bake'))
        import lighting_fixture
        self.assertEqual(lighting_fixture.cache_fname(build.cache_name(VARIANT)), (VARIANT + '_Lighting', 0))


class LightCounts(unittest.TestCase):
    def test_light_edits_are_counted_by_kind(self):
        native = dict(lights={k: v for k, v in LIGHTS.items() if k != 'type'})
        self.assertTrue(build.has_light_edits(native))
        self.assertEqual(build.light_counts(native), dict(
            moved=1, changed=1, added=2, recipeSpots=1, deleted=1,
            area=dict(moved=1, copied=0, deleted=0, pieces=['XComLevelActor_9'])))
        self.assertEqual(build.light_summary(build.light_counts(native)),
                         'lights 1 moved, 1 changed, 2 added, 1 deleted; glow lights following their pieces 1 moved '
                         '(XComLevelActor_9)')
        for empty in (dict(), dict(lights=None), dict(lights=dict(deletes=[], changes=[], adds=[], area=[]))):
            self.assertFalse(build.has_light_edits(empty))
            self.assertIsNone(build.light_counts(empty))
            self.assertEqual(build.light_summary(None), '')
        # a change that moves nothing and sets nothing counts as neither
        still = dict(lights=dict(changes=[dict(name='X', location=[1, 2, 3], rotation=[0, 0, 0], set={},
                                               before=dict(location=[1.0, 2.0, 3.0], rotation=[0, 0, 0]))]))
        self.assertEqual((build.light_counts(still)['moved'], build.light_counts(still)['changed']), (0, 0))

    def test_the_quick_build_light_text_says_what_is_not_baked(self):
        # plan 4.3, said plainly (review finding 44: the editor never says a thing waits for a game test)
        for limitation in ('a deleted light\'s pool stays on the baked surfaces', 'an added light has no baked light',
                           'the old glow stays baked where it was'):
            self.assertIn(limitation, build.QUICK_LIGHTS)
        for doubt in ('to be confirmed', 'not yet known', 'EXP-26'):
            self.assertNotIn(doubt, build.QUICK_LIGHTS)


class FixtureReads(unittest.TestCase):
    def test_quick_lighting_reports_the_no_sample_fallback_only_for_made_pieces(self):
        with tempfile.TemporaryDirectory() as home:
            lit = Path(home)
            b = build.Build(build.BuildInputs(lit / 'test.json', lit, lit, lit, None, quick=True))
            b.lit, b.variant = lit, 'V'
            self.assertEqual(b.quick_light_record(), {})
            rows = [dict(kind='ground', label='Patch', light=None), dict(kind='relit', label='Other'),
                    dict(kind='fracWall', label='Wall', light=dict(kind='even'))]
            (lit / 'V.fixture.json').write_bytes(json.dumps(dict(nativeCopies=dict(generatedWalls=rows))).encode())
            self.assertEqual(b.quick_light_record()['quickLighting'], dict(sampled=1, inherited=1, examples=['Patch']))
            b.quick = False
            self.assertEqual(b.quick_light_record(), {})

    def test_only_the_actual_live_lamps_are_reported_for_the_build_preview(self):
        with tempfile.TemporaryDirectory() as home:
            lit = Path(home)
            b = build.Build(build.BuildInputs(lit / 'test.json', lit, lit, lit, None))
            b.lit, b.variant = lit, 'V'
            edits = [dict(op='add', name='SpotLight_copy3', breakable=True), dict(op='add', name='SpotLight_copy1'),
                     dict(op='delete', name='PointLight_5'), dict(op='add', name='PointLight_5', breakable=True)]
            edits[0]['shadows'] = dict(receivers=14, withoutUVs=['DoorVolume'])
            (lit / 'V.fixture.json').write_bytes(json.dumps(dict(lights=dict(edits=edits))).encode())
            self.assertEqual(b.light_record()['live'], ['PointLight_5', 'SpotLight_copy3'])
            self.assertEqual(b.light_record()['liveShadows'], {'SpotLight_copy3': edits[0]['shadows']})

    def test_optional_and_required_reads_recover_after_missing_or_bad_json(self):
        with tempfile.TemporaryDirectory() as home:
            lit = Path(home)
            b = build.Build(build.BuildInputs(lit / 'test.json', lit, lit, lit, None))
            b.lit, b.variant, b.doc = lit, 'V', {}
            b.any_buildings = b.flags_edit = True
            b.compile_report = dict(models=[dict(placement='test', actor='test')])
            path = lit / 'V.fixture.json'
            for missing in (True, False):
                if not missing:
                    path.write_bytes(b'{')
                for project in (b.flag_record, b.building_record, b.size_record, b.diagonal_record,
                                b.light_record, b.built_actors):
                    self.assertEqual(project(), {})
                self.assertIsNone(b.model_light({}))
                self.assertIsNone(b.weigh_assets(None))
                if missing:
                    self.assertEqual(b.wall_debris_record(), {})
                else:
                    with self.assertRaises(json.JSONDecodeError):
                        b.wall_debris_record()
            path.write_bytes(b'{"nativeCopies":{"generatedWalls":[{"copy":"C","brickChunks":2}]}}')
            self.assertEqual(b.wall_debris_record()['wallDebris'][0]['brickChunks'], 2)


class SizeRecord(unittest.TestCase):
    def test_a_copy_sized_unevenly_whose_collision_is_lost_is_said_as_a_warning(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            lit = Path(folder)
            copies = [dict(actor='XComLevelActor_350', label='XComLevelActor_350_copy5', sizeBy=[2.0, 1.0, 0.5],
                           collisionLost=['FogPod.Meshes.FogPod']),
                      dict(actor='XComDestructibleActor_61', label='XComDestructibleActor_61_copy6', sizeBy=[1.0, -1.0, 1.0]),
                      dict(actor='XComLevelActor_2', label='move:XComLevelActor_2')]
            (lit / 'V.fixture.json').write_text(json.dumps(dict(nativeCopies=dict(copies=copies))), encoding='utf-8')
            said = []
            b = build.Build(build.BuildInputs(lit / 'test.json', lit, lit, lit, None, echo=said.append))
            b.lit, b.variant = lit, 'V'
            record = b.size_record()
            self.assertEqual(record['sizes']['copies'], 2)
            self.assertEqual([r['copy'] for r in record['sizes']['collisionLost']], ['XComLevelActor_350_copy5'])
            (line,) = said
            self.assertTrue(line.startswith('warning: XComLevelActor_350_copy5 is sized unevenly (2 x 1 x 0.5)'), line)
            self.assertIn('FogPod', line)
            self.assertIn('collides with nothing in the battle', line)
            # no sized copies: nothing
            (lit / 'V.fixture.json').write_text(json.dumps(dict(nativeCopies=dict(copies=copies[2:]))), encoding='utf-8')
            self.assertEqual(b.size_record(), {})


class DeletedArrays(unittest.TestCase):
    def test_the_arrays_a_project_deletes_from_a_mission_level_are_its_hides_that_the_export_reads_as_arrays(self):
        # the EXALT missions plan, Part F: their tiles are rebuilt where they stood (stream_copy.tile_boxes' hides); a
        # ladder's helper hidden in a patch level, or a donor's rebuild volume, is none of them
        from types import SimpleNamespace
        pl = 'TheWorld.PersistentLevel.'
        scene = dict(streams={'URB_LiquorStore_CovExt': dict(missionObjects=[
                         dict(actor=pl + 'XComRadarArrayActor_0', kind='radar'), dict(actor=pl + 'XComSpawnPoint_0', kind='operative')]),
                         'patch_bar': dict(missionObjects=[])},
                     donors={'CovertOpsExtraction': dict(stream='URB_ResearchOutpost_CovExt', missionObjects=[
                         dict(actor=pl + 'XComRadarArrayActor_3', kind='radar'), dict(actor=pl + 'XComRebuildWorldDataVolume_1', kind='rebuild')])})
        hides = {'URB_LiquorStore_CovExt': ['XComRadarArrayActor_0', 'XComSpawnPoint_0'], 'patch_bar': ['XComLadder_11'],
                 'URB_ResearchOutpost_CovExt': ['XComRadarArrayActor_3', 'XComRebuildWorldDataVolume_1']}
        b = SimpleNamespace(scene=scene, native=dict(streamHides=hides))
        self.assertEqual(build.Build.deleted_arrays(b), {'URB_LiquorStore_CovExt': ['XComRadarArrayActor_0'],
                                                         'URB_ResearchOutpost_CovExt': ['XComRadarArrayActor_3']})
        self.assertEqual(build.Build.deleted_arrays(SimpleNamespace(scene=scene, native={})), {})


class MissionOf(unittest.TestCase):
    def test_a_warnings_mission_for_the_build_window(self):
        self.assertEqual(build.mission_of(dict(mission='Data recovery', message='Data recovery: x')), 'Data recovery')
        self.assertEqual(build.mission_of(dict(missionKind='CaptureAndHold', message="Data recovery (added): the squad's landing")),
                         'Data recovery (added)')
        self.assertEqual(build.mission_of(dict(missionIndex=2, message='Covert extraction: its level brings no landing')),
                         'Covert extraction')
        self.assertIsNone(build.mission_of(dict(message="XComLevelActor_2 is moved, and the map's Kismet acts on it")))


class DonorHints(unittest.TestCase):
    def test_hints_only_read_installed_maps_matching_the_scan(self):
        job = build.Build.__new__(build.Build)
        job.map = 'Base'
        sources = ['base', 'used', 'USED', 'other', 'changed', 'unknown', 'absent']
        job.doc = dict(added=[{'from': dict(package=s)} for s in sources] + [None, {}, {'from': None}])
        library = mock.Mock()
        with tempfile.TemporaryDirectory() as folder:
            job.install_cooked = root = Path(folder)
            for name in ('Base', 'Used', 'Other', 'Changed', 'Unknown', 'Unrelated'):
                (root / (name + '.upk')).write_bytes(name.encode())
            scanned = {name: dict(sha256=build.sha256(root / (name.title() + '.upk')))
                       for name in ('base', 'used', 'other', 'changed', 'unrelated')}
            (root / 'Changed.upk').write_bytes(b'different')
            library.load.return_value = None, None, scanned
            self.assertEqual(job.donor_hints(library), [root / 'Other.upk', root / 'Used.upk'])
            library.load.side_effect = ValueError('no index')
            self.assertEqual(job.donor_hints(library), [])


class DonorTileBoxes(unittest.TestCase):
    def test_a_donor_levels_objects_rebuild_nothing_where_they_stood_on_their_own_map(self):
        # the EXALT missions plan, Part E: an added kind's donor level (one no base record streams) has its objects' old
        # places on the donor's own map: only their new places are seeded and rebuilt, and a deleted donor array none
        from types import SimpleNamespace
        from unittest import mock
        import paths
        paths.use('bake')
        import stream_copy
        b = SimpleNamespace(native=dict(streamAdds={}), lwr='lwr', map='URB_Bar',
                            stream_moves={'URB_PoliceStation_CNH': [dict(actor='XComSpawnPoint_7')], 'URB_Bar_CNH': [dict(actor='X')]},
                            deleted_arrays=lambda: {'URB_PoliceStation_CNH': ['XComRadarArrayActor_0']},
                            deleted_patch_parts=lambda: {},
                            maps_lines=lambda: [''], stream_file=lambda stream: Path(stream + '.upk'))
        boxes = lambda src, moves, adds, hides: ([dict(actor=m['actor'], old=[0] * 6, new=[1] * 6) for m in moves]  # noqa: E731
                                                 + [dict(actor=h, old=[0] * 6, new=None) for h in hides])
        with mock.patch.object(build, 'lwr_file', lambda *a: mock.Mock(is_file=lambda: True)),                 mock.patch.object(build.installs, 'maps_text', lambda lwr: ''),                 mock.patch.object(build, 'base_records', lambda maps, m: ['r']),                 mock.patch.object(build.mapsini, 'slot_streams', lambda r: ['URB_Bar_CNH']),                 mock.patch.object(stream_copy, 'tile_boxes', boxes):
            out = build.Build.stream_tile_boxes(b)
        self.assertEqual(out, [dict(stream='URB_Bar_CNH', actor='X', old=[0] * 6, new=[1] * 6),
                               dict(stream='URB_PoliceStation_CNH', actor='XComSpawnPoint_7', old=None, new=[1] * 6)])


class ToolRunner(unittest.TestCase):
    def test_a_tool_in_a_folder_the_code_page_lacks_runs_and_is_logged(self):
        """Build._run starts each tool with UTF-8 for its output (procs.utf8_env): a builds folder under a Cyrillic user
        name is printed, where a tool writing in the system's code page stopped at its first path. The test's own
        environment is stripped of the variables first (the test runner sets one)."""
        import os
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / 'Иван' / 'builds'
            folder.mkdir(parents=True)
            tool = folder / 'tool.py'
            tool.write_text('import sys\nprint("work folder: " + sys.argv[1])\n', encoding='utf-8')
            said = []
            b = build.Build(build.BuildInputs(folder / 'project.json', temp, folder, temp, None, echo=said.append))
            bare = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}
            with mock.patch.dict(os.environ, bare, clear=True):
                b._run([sys.executable, '-B', tool, folder / '.work'], folder / 'tool.log')
            self.assertIn('    work folder: %s' % (folder / '.work'), said)
            self.assertIn('work folder: %s' % (folder / '.work'), (folder / 'tool.log').read_text(encoding='utf-8'))


class Generators(unittest.TestCase):
    def test_the_exp26_generator_compiles_as_it_was_made_and_saves_at_the_stores_schema(self):
        """tools/editor/examples/exp26_projects.py (build_outputs.py's bar-pieces input takes its compile) made its
        document at project schema 1, which the store refuses to write: it compiles it so and saves it at the
        store's schema (follow-ups 3.6). The map's export is a stand-in here."""
        import runpy
        import projects
        script = HERE.parent / 'examples' / 'exp26_projects.py'
        pl = 'TheWorld.PersistentLevel.'
        lights = [dict(actor=pl + n, layer='base', location=[0.0, 0.0, 300.0], rotation=[-16384, 0, 0],
                       component=pl + n + '.SpotLightComponent_0')
                  for n in ('SpotLight_3', 'PointLight_4', 'SpotLight_53', 'SpotLight_32', 'PointLight_15')]
        objects = [dict(actor=pl + n, layer='base', location=[96.0, 0.0, 0.0], rotation=[0, 0, 0],
                        component=pl + n + '.StaticMeshComponent_0')
                   for n in ('XComLevelActor_37', 'XComDestructibleActor_2')]
        compiled = []
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch.object(compiler, 'find_export', return_value=('scene.json', dict(lights=lights, objects=objects))), \
                mock.patch.object(compiler, 'light_rule', return_value=None), \
                mock.patch.object(compiler, 'compile_project', side_effect=lambda doc, scene, enable=(): (
                    compiled.append(dict(doc)), ({}, dict(ok=True, counts={}, warnings=[])))[1]), \
                mock.patch('sys.argv', [str(script), '--cache', temp]), \
                mock.patch('settings.load_settings', return_value=dict(projects=Path(temp) / 'projects', cache=Path(temp))):
            runpy.run_path(str(script), run_name='__main__')
            saved = projects.ProjectStore(Path(temp) / 'projects').load('26a0a0b1-2626-4d0a-8e26-3c4d5e6f7a26')
        self.assertEqual([d['schemaVersion'] for d in compiled], [1])
        self.assertEqual((saved['schemaVersion'], saved['revision'], saved['name']),
                         (projects.SCHEMA_VERSION, 1, 'EXP-26 lights'))


class Builds(unittest.TestCase):
    def test_starter_lighting_only_changes_the_private_copy_for_a_baked_new_map(self):
        import starter_lighting

        def split(src, dst):
            self.assertNotEqual(src, base)
            dst.write_bytes(src.read_bytes() + b' private lightmaps')
            return 2

        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        base = cooked / 'URB_Bar.upk'
        for blank, quick in [(False, False), (True, True), (True, False)]:
            b = build.Build(build.BuildInputs(self.project, self.work, self.output, self.lwr, None, quick=quick,
                                               echo=self.said.append))
            b.install_base, b.install_cooked, b.work = base, cooked, self.work
            b.doc = dict(blankBase=dict(version=2)) if blank else {}
            bake = blank and not quick
            with mock.patch.object(starter_lighting, 'separate', side_effect=split) as separate:
                result = b.library_base()
            self.assertEqual(separate.called, bake)
            self.assertEqual(result.read_bytes(), BASE + (b' private lightmaps' if bake else b''))
            self.assertEqual(base.read_bytes(), BASE)

    def setUp(self):
        # (a Build names its folders to the tools through the environment: its made shapes' store, in this temporary
        # cache, is not left set for the tests after it)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.lwr, self.udk, self.work, self.output = root / 'lwr', root / 'udk', root / 'patchtool', root / 'builds'
        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        cooked.mkdir(parents=True)
        (cooked / 'URB_Bar.upk').write_bytes(BASE)
        (cooked / 'CIN_DropshipIntros.upk').write_bytes(b'the landing intros')
        cfg = self.lwr / 'XEW/XComGame/Config'
        cfg.mkdir(parents=True)
        (cfg / 'DefaultMaps.ini').write_bytes(('[XComGame.XComMapManager]\r\n%s\r\n' % record('bar')).encode('latin-1'))
        (cfg / 'DefaultLZMutator.ini').write_bytes(b'LZArray=(MapName="URB_Bar",StartLoc=(X=1,Y=2,Z=3))\r\n')
        (cfg / 'DefaultMiniMods.ini').write_bytes(b'AbductionMapRules=(iMaxDifficulty=eMissionDiff_Moderate, Map="URB_Bar")\r\n')
        self.doc = dict(schema='xcom-map-workshop/project', schemaVersion=1, id='0000-test', name='Test "build" | one',
                        revision=3, savedAt='2026-11-07T11:00:00Z',
                        source=dict(map='URB_Bar', sha256=hashlib.sha256(BASE).hexdigest(), exporterVersion=12),
                        output=dict(shipAs=VARIANT, patch=PATCH))
        self.project = root / 'project.json'
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        self.ran = []
        self.raw_ran = []
        self.said = []
        self.relit = 1
        self.failing = None
        self.unchanged_lighting = False
        self.landing = True         # the intro has a landing of its own for URB_Bar
        self.no_staged_report = False
        # a baked Build's records of what it made and relit: the writer's copies (none), the relight's reports of the
        # lightmaps (two) and the sun shadow maps (none) it wrote
        self.copies_made, self.relit_reports, self.shadow_reports = None, [1, 2], []
        # the compiler's own work is tested in test_compiler; here it gives a fixed spec
        saved = compiler.find_export, compiler.compile_project
        self.addCleanup(setattr, compiler, 'find_export', saved[0])
        self.addCleanup(setattr, compiler, 'compile_project', saved[1])
        compiler.find_export = lambda cache, doc, minimum=None, **kw: (root / 'scene.json', dict(name='URB_Bar'))
        self.spec = dict(name=PATCH, map=dict(name='URB_Bar', origin=[0, 0, 0], shipAs=VARIANT), editor={},
                         objects=[COPY, DOOR, HIDE])
        self.report = dict(errors=[], warnings=[], counts=dict(moved=0, deleted=0, added=1, errors=0, warnings=0))
        compiler.compile_project = lambda doc, scene, enable=(), library=None, foreign=(): (self.spec, dict(self.report))
        # the lightmaps put inside the map (inline_lighting.py, tested on real maps in the bake suite): here the made-up
        # map is marked, and inside_fails makes it fail as a map that can't take them would
        self.inside_fails = None
        self.addCleanup(setattr, build, 'inline_map', build.inline_map)
        build.inline_map = self.inline_map
        # what the built map holds of lightmaps (lighting_size.py, tested on real maps in the bake suite): made up
        self.held = dict(textures=3, bytes=1000, cached=0, whole=0)
        self.no_cache = False       # the relight writes no cache: every texture it wrote is inside the map already
        self.addCleanup(setattr, build, 'lightmaps_held', build.lightmaps_held)
        build.lightmaps_held = lambda path: dict(self.held)
        # the last stage, the packages compressed (package_edit.compress_package, tested on packages in the upk suite
        # and here in RealPackages): the made-up files are left as they are, each said to shrink by a tenth, unless a
        # test sets `packed` (then each file is marked) or `pack_fails`
        self.packed, self.pack_fails, self.compressed_calls = False, None, []
        self.lit_package = None     # the bytes the edit's tool writes as the variant map, when a test gives a package
        # Fake packages have no world data. Exercise the real packaging stage up to its UPK reader.
        self.border = self.enterContext(mock.patch('playable_border.preserve', return_value={}))
        self.addCleanup(setattr, build, 'compress_package', build.compress_package)
        build.compress_package = self.compress_package
        # the lighting texels no record reads (unread_texels.py, tested in the bake suite): a made-up plan
        self.texel_calls, self.texels_fail, self.texels_given = [], None, {}
        self.addCleanup(setattr, build, 'unread_texels', build.unread_texels)
        build.unread_texels = self.unread_texels

    def unread_texels(self, path):
        self.texel_calls.append(Path(path).name)
        if self.texels_fail: raise ValueError(self.texels_fail)
        return [(100, b'\0' * 8)], dict(textures=2, whole={'no record reads it': 1}, bytes=8)

    def compress_package(self, src, dst, texels=(), *, compact=False):
        self.texels_given[Path(src).name] = list(texels)
        self.compressed_calls.append(Path(src).name)
        if self.pack_fails: raise ValueError(self.pack_fails)
        size = len(Path(src).read_bytes())
        if self.packed:
            Path(dst).write_bytes(b'packed ' + Path(src).read_bytes())
        return dict(blocks=2, compressed=1, before=size, after=size * 9 // 10, written=self.packed, seconds=0.25,
                    **(dict(savedBytes=2, compactBlocks=1) if compact else {}),
                    unread=5, zeroable=5, **({'unreadNote': self.pack_note} if getattr(self, 'pack_note', None) else {}))

    def inline_map(self, src, dst, cache, tfc):
        if self.inside_fails: raise ValueError(self.inside_fails)
        data = b'inside ' + Path(src).read_bytes() + b' with ' + Path(tfc).read_bytes()
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(data)
        return dict(cache=cache, textures=2, mips=8, bytes=len(Path(tfc).read_bytes()), sha256=hashlib.sha256(data).hexdigest())

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, args, log):
        args = [str(a) for a in args]
        # (as the tool reads them: an @FILE argument stands for the file's lines, argparse's fromfile_prefix_chars)
        self.raw_ran.append(args)
        args = [x for a in args for x in (Path(a[1:]).read_text(encoding='utf-8').splitlines() if a.startswith('@') else [a])]
        self.ran.append(args)
        Path(log).write_text('ran\n')
        if self.failing and any(self.failing in a for a in args):
            raise build.BuildError('%s failed' % self.failing)
        if args[0] == 'pwsh':
            step = args[4]
            if step == 'build':
                (self.work / PATCH).mkdir(parents=True, exist_ok=True)
                (self.work / PATCH / 'seed-plan-built.tsv').write_text('box\t1\n')
            else:
                out = self.udk / 'UDKGame/CookedPC/Maps/patches'
                out.mkdir(parents=True, exist_ok=True)
                (out / ('%s.udk' % PATCH)).write_bytes(b'cooked patch')
        elif any(a.endswith('stream_copy.py') for a in args):
            k = next(i for i, a in enumerate(args) if a.endswith('stream_copy.py'))
            if getattr(self, 'real_stream_copy', False):
                # (the copy tool itself, on a real level: tools/bake/stream_copy.py, its read-backs among it)
                sys.path.insert(0, str(build.TOOLS / 'bake'))
                import stream_copy
                stream_copy.main(args[k + 1:])
            else:
                Path(args[k + 2]).write_bytes(b'stream copy of ' + Path(args[k + 1]).read_bytes())
        elif any(a.endswith('shell.py') for a in args):
            # the equipped map (tools/bake/shell.py): a grown grid, with the pieces kept off named
            k = next(i for i, a in enumerate(args) if a.endswith('shell.py'))
            out = Path(args[k + 2])
            out.mkdir(parents=True, exist_ok=True)
            (out / 'URB_Bar.upk').write_bytes(b'grown ' + Path(args[k + 1]).read_bytes())
            kept = [args[i + 1] for i, a in enumerate(args) if a == '--floor-off']
            (out / 'shell.json').write_text(json.dumps(dict(shelled=str(out / 'URB_Bar.upk'), brought={}, resized=dict(
                before=[52, 39, 12], grid=[60, 40, 12], ground='laid', planesLaid=2,
                **({'floorKeptOff': kept} if kept else {})))), encoding='utf-8')
        elif any(a.endswith('intro_copy.py') for a in args):
            k = next(i for i, a in enumerate(args) if a.endswith('intro_copy.py'))
            if self.landing:
                Path(args[k + 2]).write_bytes(b'intro copy of ' + Path(args[k + 1]).read_bytes())
        elif any(a.endswith('transplant.py') for a in args):
            # the edit's pieces of other maps staged in a copy of the map (tools/bake/transplant.py)
            k = next(i for i, a in enumerate(args) if a.endswith('transplant.py'))
            out, edit = Path(args[k + 2]), json.loads(Path(args[args.index('--edit') + 1]).read_text(encoding='utf-8'))
            (out / 'staged').mkdir(parents=True)
            staged = out / 'staged' / Path(args[k + 1]).name
            staged.write_bytes(b'staged ' + Path(args[k + 1]).read_bytes())
            edit['copies'] = [dict(c, actor=c['actor'] + '_900', staged=True) if c.get('donor') else c
                              for c in edit['copies']]
            for lane in ('effects', 'sounds', 'flares'):
                if edit.get(lane):
                    edit[lane]['copies'] = [dict(c, source=c['source'] + '_900', staged=True) if c.get('donor') else c
                                            for c in edit[lane]['copies']]
            (out / 'native-edit.staged.json').write_text(json.dumps(edit), encoding='utf-8')
            if not self.no_staged_report:
                (out / 'transplant.json').write_text(json.dumps(dict(
                    map=args[k + 1], staged=str(staged), foreignPieces=1, writer={},
                    donors=[dict(map='URB_PoliceStation', file='x', sha256='d' * 64, pieces=1, staged={}, objectsBrought=7,
                                 objectsReused=3, cut=[], sizes={}, bytes=1234, brought=[], newNames=2,
                                 addedImports=1)],
                    # (the game materials named on made pieces' zones it brought: material_source.bring's report)
                    **({'namedMaterials': self.named_report} if getattr(self, 'named_report', None) else {}))),
                    encoding='utf-8')
        elif '--bake' not in args and any(a.endswith('native_copy.py') for a in args):
            # a quick build's: the edit made in the map, nothing relit, no texture cache
            k = next(i for i, a in enumerate(args) if a.endswith('native_copy.py'))
            lit, variant = Path(args[k + 2]), args[k + 3]
            lit.mkdir(parents=True, exist_ok=True)
            (lit / ('%s.upk' % variant)).write_bytes(self.lit_package or b'unbaked map of ' + Path(args[k + 1]).read_bytes())
            self.flag_fixture(args, lit, variant)
        elif self.unchanged_lighting:
            # a completed calculation that wrote no texel (relight.py's zero-write success): the edited map, no cache
            k = next(i for i, a in enumerate(args) if a.endswith('.py'))
            lit, variant = Path(args[k + 2]), args[k + 3]
            lit.mkdir(parents=True, exist_ok=True)
            (lit / ('%s.upk' % variant)).write_bytes(b'edited map, lighting unchanged')
            (lit / ('%s.relight.json' % variant)).write_text(json.dumps(dict(
                components=[], unchanged=[], skipped=[], lightingUnchanged=True, cache=None, nativeCopies=[])))
            (lit / ('%s.fixture.json' % variant)).write_text(json.dumps(dict(cache=None, lightingUnchanged=True, lights=dict(
                policy='baked', registered={}, unregistered=[], edits=[dict(op='add', created=[-301, -302])]))))
        else:
            k = next(i for i, a in enumerate(args) if a.endswith('.py'))
            lit, variant, cache = Path(args[k + 2]), args[k + 3], args[args.index('--cache') + 1]
            lit.mkdir(parents=True, exist_ok=True)
            (lit / ('%s.upk' % variant)).write_bytes(self.lit_package or b'relit map %d' % self.relit)
            if not self.no_cache:
                (lit / ('%s.tfc' % cache)).write_bytes(b'lightmaps')
            native = args[k].endswith('native_copy.py')
            if native:
                self.flag_fixture(args, lit, variant)
            (lit / ('%s.relight.json' % variant)).write_text(json.dumps(dict(
                components=self.relit_reports, shadowMaps=self.shadow_reports, unchanged=[3], skipped=[],
                copies=[] if native else [dict(source='X_1', triangles=5)],
                nativeCopies=[dict(copy='XComLevelActor_99', source='XComLevelActor_1')] if native else [],
                # the relight's record of texels its writes changed in pieces it didn't relight (lighting_fixture)
                otherPiecesChanged=getattr(self, 'other_changed', dict(textures=0, pieces=[], texels=0, largest=0.0)))))

    def tool(self, name):
        return [r for r in self.ran if r[0] != 'pwsh' and any(a.endswith(name) for a in r)]

    def flag_fixture(self, args, lit, variant):
        """The native writer's piece flags and copy identities, available in both build modes."""
        edit = json.loads(Path(args[args.index('--copies') + 1]).read_text(encoding='utf-8'))
        pieces, copies = edit.get('pieceFlags') or [], [c for c in edit.get('copies') or [] if c.get('flags')]
        if not (pieces or copies or self.copies_made):
            return
        rec = lambda name, flags: dict(actor=name, applied=flags, written=[['bIgnoreFor3DCursorCollision', True, 'added']])  # noqa: E731
        native = dict(ladders=[], copies=self.copies_made or [])
        if pieces or copies:
            native['pieceFlags'] = dict(
                inPlace=[rec(e['name'], e['flags']) for e in pieces], onCopies=[rec(c['actor'], c['flags']) for c in copies],
                tiles=dict(regions=[dict(tiles=[1, 2, 1, 2, 1, 2], volume=900)], seeded=4) if pieces else None,
                written=len(pieces) + len(copies), refused=[])
        (lit / ('%s.fixture.json' % variant)).write_text(json.dumps(dict(nativeCopies=native)), encoding='utf-8')

    @staticmethod
    def seed(src, dst, plan):
        dst.write_bytes(Path(src).read_bytes() + b' seeded')
        dst.with_name(dst.name + '.seeded.txt').write_text("the seeder's note")     # as seed_map.apply writes
        return 'seeded 3 tiles'

    def make(self, stamp='110000', udk=True, quick=False, compress=True, **options):
        import datetime
        now = datetime.datetime(2026, 11, 7, int(stamp[:2]), int(stamp[2:4]), int(stamp[4:]))
        return build.Build(build.BuildInputs(
            self.project, self.tmp.name, self.output, self.lwr, self.udk if udk else None, patch_work=self.work,
            now=now, run=self.run_tool, seed=self.seed, echo=self.said.append, quick=quick, named=self.name_copy,
            picture=self.picture_copy, compress=compress, **options))

    def picture_copy(self, src, dst, png):
        """The map picture's writer (Build._picture), as a stand-in: the map's bytes and the picture file's hash."""
        self.pictured = getattr(self, 'pictured', []) + [(str(src), str(dst), str(png))]
        Path(dst).write_bytes(Path(src).read_bytes() + b' +picture ' + hashlib.sha256(Path(png).read_bytes()).hexdigest().encode())
        return dict(export=7, how='added')

    def with_picture(self, colour=(30, 60, 90), keep=True):
        """The project given a map picture (pictures.py keeps the file beside it, by the project's id); returns its
        SHA-256. `keep` False: the project names it and the file is not there."""
        import io
        from PIL import Image
        import pictures
        out = io.BytesIO()
        Image.new('RGB', (512, 256), colour).save(out, 'PNG')
        self.doc['id'] = PICTURE_PROJECT
        digest = pictures.save_picture(self.project.parent, PICTURE_PROJECT, out.getvalue())['sha256']
        if not keep:
            pictures.remove_picture(self.project.parent, PICTURE_PROJECT)
            (self.project.parent / '.workshop' / PICTURE_PROJECT / 'picture.prev.png').unlink()
        self.doc['picture'] = dict(sha256=digest)
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        return digest

    def name_copy(self, src, dst, text):
        """The named copy's growing write (Build.named_base), as a stand-in: the map's bytes and the name added."""
        self.named = getattr(self, 'named', []) + [(str(src), str(dst), text)]
        Path(dst).write_bytes(Path(src).read_bytes() + b' +' + text.encode())

    def test_a_moved_landing_alone_is_relit(self):
        """A project whose one change moves the map's own landing: its grounded Skyranger casts a shadow, so a full
        build bakes (native_copy.py with --bake, which hands the relight the move: F-98) instead of keeping the map's
        lighting."""
        self.spec['objects'] = []
        self.spec['landingZones'] = dict(zones=[dict(id='z1', location=[1103, -1681, 64], direction='north', kind='normal',
                                                     ew=True)], own=[0], ownLandings=1)
        b = self.make()
        b._landing_moves = []       # (the intro copy's frames, read from the base map: this one is a stand-in)
        m = b.run()
        light, = self.tool('native_copy.py')
        for flag in ('--bake', '--cache', '--receivers-near'):
            self.assertIn(flag, light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(edit['landingZones']['own'], [0])
        self.assertFalse(m['lightingUnchanged'])

    def test_the_skyranger_alone_is_relit_and_tells_the_intro_copy(self):
        """The Skyranger place plan, S6, S9, S10: a project whose one change is its Skyranger (the lane skyranger_edits.py
        hands the Build): a grounded Skyranger taken out casts no shadow, so the build bakes; the dropship intro's copy
        is told the place set by hand (--place), the flight (--flight) and, kept on the map, to leave its end's unload
        (--keep-ship); stage 2's chain (--chain, a file of the zones) and end (--end). A place west of the origin goes
        as one word (--place=-...), which argparse can't take for an option (F-351)."""
        self.spec['objects'] = []
        chain = [dict(zone='z2', box=[-1487.0, -911.0, 695.0, 1175.0, 96.25, 96.75], location=[-1199.0, -691.0, 0.0], yaw=0, flight='02')]
        self.spec['skyranger'] = dict(shown=True, takenOut=['PrefabInstance_10'], keep='PrefabInstance_11',
                                      place=dict(location=[-1500, 600.5, 0], yaw=-16384), flight='05', chain=chain,
                                      end=dict(location=[-1500, 600.5, 0], yaw=-16384))
        self.doc['skyranger'] = dict(location=[-1500, 600.5, 0], yaw=-16384, flight='05', shown=True)
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        m = self.make().run()
        light, = self.tool('native_copy.py')
        self.assertIn('--bake', light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(edit['skyranger'], self.spec['skyranger'])
        self.assertFalse(m['lightingUnchanged'])
        intro, = self.tool('intro_copy.py')
        self.assertIn('--place=-1500.0,600.5,0.0,-16384.0', intro)
        self.assertEqual(intro[intro.index('--flight') + 1], '05')
        self.assertIn('--keep-ship', intro)
        self.assertEqual(json.loads(Path(intro[intro.index('--chain') + 1]).read_text(encoding='utf-8')), chain)
        self.assertIn('--end=-1500.0,600.5,0.0,-16384.0', intro)
        # hidden, with no place or flight: no word to the intro copy, which names its own end (the default); a project
        # that says no more than that of its Skyranger is work (it hides the Skyranger every project hides)
        self.spec['skyranger'] = dict(shown=False, takenOut=['PrefabInstance_11'])
        self.doc['skyranger'] = dict(shown=False)
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        self.make('111500').run()
        intro = self.tool('intro_copy.py')[-1]
        for flag in ('--flight', '--keep-ship', '--chain'):
            self.assertNotIn(flag, intro)
        self.assertFalse([a for a in map(str, intro) if a.startswith(('--place', '--end'))])
        self.assertIn('--bake', self.tool('native_copy.py')[-1])
        # the lane's `intro` (the Codex review): hidden and not set by hand, the first group's flight alone lands where
        # the editor draws the Skyranger (--first-place=); kept, every group's (--place=)
        self.spec['skyranger'] = dict(shown=False, takenOut=['PrefabInstance_11'],
                                      intro=dict(location=[-720, -2970, 0], yaw=0, every=False))
        self.make('111600').run()
        intro = self.tool('intro_copy.py')[-1]
        self.assertIn('--first-place=-720.0,-2970.0,0.0,0.0', intro)
        self.assertFalse([a for a in map(str, intro) if a.startswith('--place')])
        self.spec['skyranger'] = dict(shown=True, takenOut=[], keep='PrefabInstance_11',
                                      intro=dict(location=[-720, -2970, 0], yaw=0, every=True))
        self.make('111700').run()
        intro = self.tool('intro_copy.py')[-1]
        self.assertIn('--place=-720.0,-2970.0,0.0,0.0', intro)
        self.assertFalse([a for a in map(str, intro) if a.startswith('--first-place')])

    def test_a_spawn_rule_alone_builds_with_its_exclusion_line(self):
        """Editor spawns plan, SP8: a project whose one change is its spawn rule (scripted drop-ins where placed) is
        work: it builds the map with the lighting unchanged, and the manifest and README carry the variant's ExcludeMaps
        line for DefaultRandomSpawns.ini. On an install without that file (plain EW) the line is said with why it has no
        place there."""
        self.spec['objects'] = []
        self.spec['spawnRules'] = dict(dropIns='placed')
        m = self.make().run()
        ex = m['config']['dropInExclusion']
        self.assertEqual((ex['file'], ex['section'], ex['line']),
                         ('DefaultRandomSpawns.ini', 'XComLZMutator.XComSpawnAlienMutator', 'ExcludeMaps = "%s"' % VARIANT))
        self.assertIn('plain Enemy Within', ex['why'])
        self.assertIn('plain Enemy Within lands scripted drop-ins where placed already', (self.output / VARIANT / 'README.txt').read_text('latin-1'))
        cfg = self.lwr / 'XEW/XComGame/Config'
        (cfg / 'DefaultMutatorLoader.ini').write_bytes(b'[XComMutator.XComMutatorLoader]\r\narrTacticalMutators="XComLZMutator.XComSpawnAlienMutator"\r\n')
        (cfg / 'DefaultRandomSpawns.ini').write_bytes(b'[XComLZMutator.XComSpawnAlienMutator]\r\nExcludeMaps = "EWI_ChryssalidHive"\r\n')
        m = self.make('111500').run()
        self.assertNotIn('why', m['config']['dropInExclusion'])
        readme = (self.output / VARIANT / 'README.txt').read_text('latin-1')
        self.assertIn('DefaultRandomSpawns.ini, in its [XComLZMutator.XComSpawnAlienMutator] section', readme)
        self.assertIn('\nExcludeMaps = "%s"\n' % VARIANT, readme)
        self.assertTrue(m['lightingUnchanged'])
        self.assertIn('reads URB_Bar\'s own lightmaps', readme)
        # without the rule the same project changes nothing
        del self.spec['spawnRules']
        with self.assertRaisesRegex(build.BuildError, 'no spawn rule is set'):
            self.make('112000').run()

    def test_what_long_war_rebalance_is_told_of_the_map_builds_as_its_lines(self):
        """Schema 6's lwrMapInfo (LWR 3.00.00 beta 17's map info): the compiler's reading of it (the report's) becomes
        the variant's MapInfo lines in the manifest's config and the README, in LWR's own spelling; a project whose
        one change it is builds the map with the lighting unchanged. Without it the manifest has no such lines."""
        m = self.make().run()
        self.assertNotIn('mapInfo', m['config'])
        self.assertNotIn('MapInfo=', (self.output / VARIANT / 'README.txt').read_text('latin-1'))
        self.spec['objects'] = []
        self.report['lwrMapInfo'] = dict(alienDensity='Moderate', holdTheLine='No')
        m = self.make('111500').run()
        lines = ['MapInfo=(Map="%s", Key="AlienDensity", Value="Moderate")' % VARIANT,
                 'MapInfo=(Map="%s", Key="HoldTheLine", Value="No")' % VARIANT]
        self.assertEqual(m['config']['mapInfo'], lines)
        self.assertTrue(m['lightingUnchanged'])
        readme = (self.output / VARIANT / 'README.txt').read_text('latin-1')
        self.assertIn('Long War Rebalance 3.00.00 beta 17 or later, what it is told of the map', readme)
        for line in lines: self.assertIn('\n%s\n' % line, readme)
        # the lines are ones a map pack's ini holds
        sys.path.insert(0, str(Path(build.__file__).resolve().parents[1] / 'upk'))
        import pack_lines
        self.assertEqual([pack_lines.parse_record(l).kind for l in lines], ['MapInfo', 'MapInfo'])
        self.assertEqual(pack_lines.info_warnings(dict(MapInfo=[pack_lines.parse_record(l).fields for l in lines])), [])

    def test_a_baked_build_that_changes_nothing_in_the_map_records_its_lighting_unchanged(self):
        """A baked Build of landing-zone lines alone, or of a spawn rule alone, relights nothing and keeps the map's
        own lightmaps: its light stage says so as a baked Build of cover blocks alone does (baked, lighting unchanged,
        no cache), not as a quick Build's (baked false), so the Build window says lighting unchanged, not lighting not
        baked. A quick Build of the same is a quick Build's."""
        self.spec['objects'] = []
        zones = dict(zones=[dict(id='z1', location=[719, -1681, 64], direction='north', kind='normal')], own=[], ownLandings=0)
        for stamp, key, value in (('110000', 'landingZones', zones), ('110100', 'spawnRules', dict(dropIns='placed'))):
            with self.subTest(key):
                self.spec.pop('landingZones', None)
                self.spec.pop('spawnRules', None)
                self.spec[key] = value
                self.ran.clear()
                m = self.make(stamp).run()
                self.assertEqual((self.tool('relight.py'), [r for r in self.tool('native_copy.py') if '--bake' in r]), ([], []))
                stage = next(s for s in m['stages'] if s['stage'] == 'light')
                self.assertEqual((stage['baked'], stage['cache'], stage.get('lightingUnchanged'), stage['nativeCopies'], stage['hidden']),
                                 (True, None, True, 0, 0))
                self.assertEqual((m['quick'], m['cache'], m['lightingUnchanged']), (False, None, True))
                # (nothing relit: the map's own lightmaps are the Build's, and it names no light of its own)
                self.assertEqual(m['builtActors'], {})
                self.assertFalse({'relitComponents', 'asBuilt', 'modelLight'} & set(m))
                q = self.make('11%s30' % stamp[2:4], quick=True).run()
                stage = next(s for s in q['stages'] if s['stage'] == 'light')
                self.assertEqual((stage['baked'], stage['cache'], 'lightingUnchanged' in stage), (False, None, False))
                self.assertEqual((q['quick'], q['lightingUnchanged']), (True, False))

    def test_cover_blocks_alone_are_made_in_the_map_with_the_lighting_unchanged(self):
        """A project with nothing but cover blocks: hidden pieces change no baked light, so a full build makes the map
        as a quick build does (native_copy.py without --bake, no relight) and keeps the map's lighting; with another
        edit the blocks go to the baking writer with it."""
        block = dict(name='CoverBlock_copy1', label='CoverBlock_copy1', kind='high', location=[0, 0, 0], rotation=[0, 0, 0],
                     size=[96.0, 96.0], heights=[-12.0, 96.0], box=[0, 96, 0, 96, -12, 96])
        self.spec['objects'] = [dict(type='covers', blocks=[block])]
        m = self.make().run()
        light, = self.tool('native_copy.py')
        for flag in ('--bake', '--cache', '--receivers-near'):
            self.assertNotIn(flag, light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual((edit['copies'], edit['covers']), ([], [block]))
        self.assertEqual(self.tool('relight.py'), [])
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual((stage['baked'], stage['cache'], stage['lightingUnchanged'], stage['coverBlocks']), (True, None, True, 1))
        self.assertEqual((m['cache'], m['lightingUnchanged'], m['coverBlocks'], m['quick']), (None, True, 1, False))
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('its cover blocks and invisible floors made as hidden pieces', readme)
        self.assertIn('lighting unchanged', readme)
        # with a copy as well: one baking writer for both
        self.ran.clear()
        self.spec['objects'] = [COPY, dict(type='covers', blocks=[block])]
        m = self.make(stamp='110100').run()
        light, = self.tool('native_copy.py')
        self.assertIn('--bake', light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(([c['actor'] for c in edit['copies']], edit['covers']), (['XComLevelActor_1'], [block]))

    def test_a_turned_sun_has_its_shadows_traced_again_in_a_baked_build(self):
        """The native edit's sun (the T-S2 lane) with directionChanged: a baked Build hands native_copy.py --sun-turned
        with --bake, which traces the sun's shadows again for the whole map (relight.py, sun_bake.py; T-S4), beside
        cover blocks that alone relight nothing and beside copies. Without the change, or in a quick Build, there is
        no --sun-turned. (The sun alone is test_the_time_of_day_alone_builds_with_the_lighting_kept_and_its_records_time.)"""
        sun = dict(actor='DominantDirectionalLight_1', component='DominantDirectionalLight_1.DominantDirectionalLightComponent_0',
                   rotation=[-2912, 16384, 0], color=[255, 139, 45], brightness=1.0, directionChanged=True, sky=None)
        block = dict(name='CoverBlock_copy1', label='CoverBlock_copy1', kind='high', location=[0, 0, 0], rotation=[0, 0, 0],
                     size=[96.0, 96.0], heights=[-12.0, 96.0], box=[0, 96, 0, 96, -12, 96])
        self.spec['objects'] = [dict(type='covers', blocks=[block])]
        self.spec['sun'] = dict(sun)
        m = self.make().run()
        light, = self.tool('native_copy.py')
        for flag in ('--bake', '--cache', '--receivers-near', '--sun-turned'):
            self.assertIn(flag, light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual((edit['sun'], edit['covers']), (sun, [block]))
        self.assertFalse(m['lightingUnchanged'])
        # with copies too, the same; without the change, the cover blocks and the sun's colour relight nothing
        for stamp, changed, objects, flags in (('110100', True, [COPY, DOOR, HIDE], ('--bake', '--sun-turned')),
                                                ('110200', False, [dict(type='covers', blocks=[block])], ())):
            with self.subTest(changed=changed, objects=len(objects)):
                self.spec['sun'] = dict(sun, directionChanged=changed)
                self.spec['objects'] = objects
                self.ran.clear()
                self.make(stamp).run()
                light, = self.tool('native_copy.py')
                self.assertEqual([f for f in ('--bake', '--sun-turned') if f in light], list(flags))
        # a quick Build bakes nothing
        self.spec['sun'] = dict(sun)
        self.spec['objects'] = [COPY, DOOR, HIDE]
        self.ran.clear()
        self.make('110300', quick=True).run()
        light, = self.tool('native_copy.py')
        self.assertEqual([f for f in ('--bake', '--sun-turned') if f in light], [])

    def test_the_relights_record_of_a_turned_sun_reaches_the_light_stage(self):
        """relight.py's `sun` (sun_bake.summary) is carried into the light stage as sunTurned: the maps of the level
        made again, the lighting samples' marks changed and any note."""
        self.spec['sun'] = dict(actor='DominantDirectionalLight_1',
                                component='DominantDirectionalLight_1.DominantDirectionalLightComponent_0',
                                rotation=[-2912, 16384, 0], color=[66, 69, 136], brightness=1.1, directionChanged=True,
                                sky=None)
        real_run = self.run_tool

        def run(args, log):
            real_run(args, log)
            args = [str(a) for a in args]
            if any(a.endswith('native_copy.py') for a in args) and '--sun-turned' in args:
                k = next(i for i, a in enumerate(args) if a.endswith('native_copy.py'))
                lit, variant = Path(args[k + 2]), args[k + 3]
                rec = json.loads((lit / ('%s.relight.json' % variant)).read_text())
                rec['sun'] = dict(lights=[], maps=[dict(component='DominantDirectionalLight_1.X', size=[132, 97])],
                                  samples=dict(count=1743, markedBefore=222, markedAfter=455, changed=337), notes=[])
                (lit / ('%s.relight.json' % variant)).write_text(json.dumps(rec))
                # the writer's record of the pieces given shadow maps of the turned sun (sun_bake.own_shadow_maps)
                (lit / ('%s.fixture.json' % variant)).write_text(json.dumps(dict(nativeCopies=dict(sunShadowMaps=dict(
                    given=[dict(component='XComLevelActor_91.StaticMeshComponent_1'),
                           dict(component='XComLevelActor_302.StaticMeshComponent_7')], left=254)))))
        self.run_tool = run
        m = self.make().run()
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual(stage['sunTurned'], dict(levelMaps=1, notes=[], samplesChanged=337, piecesGivenShadowMaps=2))

    def test_a_piece_listed_with_its_floor_alone_is_made_with_the_lighting_unchanged(self):
        # F-148: a project whose only change lists one of the map's pieces with its building's floor (the native edit's
        # floorListings) builds: native_copy.py without --bake (a floor's list grows, no light changes), no relight
        listed = dict(target='TheWorld.PersistentLevel.XComLevelActor_9', name='XComLevelActor_9', box=[0, 96, 0, 96, 0, 64])
        self.spec['objects'] = [dict(type='floorListings', pieces=[listed])]
        m = self.make().run()
        light, = self.tool('native_copy.py')
        for flag in ('--bake', '--cache', '--receivers-near'):
            self.assertNotIn(flag, light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual((edit['copies'], edit['floorListings']), ([], [listed]))
        self.assertEqual(self.tool('relight.py'), [])
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual((stage['baked'], stage['cache'], stage['lightingUnchanged']), (True, None, True))

    def test_flags_alone_are_written_in_the_map_with_the_lighting_unchanged(self):
        """A project whose only change is pieces' flags (piece flags plan, 6.3): flags are settings the game reads, not
        light, so a full build makes the map as a quick build does (native_copy.py without --bake) and keeps its
        lighting; the writer's record of them is in the light stage and the manifest. The mouse alone is an edit too."""
        # Keep the project scan for name conflicts out of the writer's work folder.
        project = self.project.parent / 'projects' / self.project.name
        project.parent.mkdir()
        project.write_bytes(self.project.read_bytes())
        self.project = project

        def counted_run(b):
            reads = []
            original = Path.read_text

            def counted(path, *args, **kwargs):
                if path.name.endswith('.fixture.json'):
                    reads.append(path)
                return original(path, *args, **kwargs)

            with mock.patch.object(Path, 'read_text', counted):
                result = b.run()
            self.assertEqual(len(reads), 1, reads)
            return result

        mouse = dict(name='XComLevelActor_9', target='TheWorld.PersistentLevel.XComLevelActor_9', flags=dict(mouse=False),
                     box=[0, 96, 0, 96, 0, 64], tiles=False, actorClass='XComLevelActor')
        self.spec['objects'] = [dict(type='pieceFlags', pieces=[mouse])]
        m = counted_run(self.make())
        light, = self.tool('native_copy.py')
        for flag in ('--bake', '--cache', '--receivers-near'):
            self.assertNotIn(flag, light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual((edit['copies'], edit['hides'], edit['pieceFlags']), ([], [], [mouse]))
        self.assertEqual(self.tool('relight.py'), [])
        compiled = next(s for s in m['stages'] if s['stage'] == 'compile')
        self.assertEqual(compiled['pieceFlags'], 1)
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual((stage['baked'], stage['cache'], stage['lightingUnchanged']), (True, None, True))
        self.assertEqual(stage['pieceFlags'], dict(inPlace=1, onCopies=0, written=1, refused=[], regions=1, seeded=4, ladders=0))
        self.assertEqual((m['cache'], m['lightingUnchanged'], m['pieceFlags']), (None, True, 1))
        # a quick build makes them the same way
        self.ran.clear()
        m = counted_run(self.make(stamp='110100', quick=True))
        light, = self.tool('native_copy.py')
        self.assertNotIn('--bake', light)
        self.assertEqual(next(s for s in m['stages'] if s['stage'] == 'light')['pieceFlags']['inPlace'], 1)
        # with a copy: the baking writer makes both, and the copy carries its own flags
        self.ran.clear()
        self.spec['objects'] = [dict(COPY, flags=[dict(cover=False)]), dict(type='pieceFlags', pieces=[mouse])]
        m = counted_run(self.make(stamp='110200'))
        light, = self.tool('native_copy.py')
        self.assertIn('--bake', light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(([c.get('flags') for c in edit['copies']], edit['pieceFlags']), ([dict(cover=False)], [mouse]))
        compiled = next(s for s in m['stages'] if s['stage'] == 'compile')
        self.assertEqual((compiled['pieceFlags'], compiled['flagCopies']), (1, 1))
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual((stage['pieceFlags']['inPlace'], stage['pieceFlags']['onCopies']), (1, 1))
        # with a grid grown: the lighting unchanged too, as cover blocks on a grown grid have it
        self.ran.clear()
        self.spec['objects'] = [dict(type='pieceFlags', pieces=[mouse])]
        self.report['stageGrid'] = [60, 40, 12]
        m = self.make(stamp='110300').run()
        light, = self.tool('native_copy.py')
        self.assertNotIn('--bake', light)
        self.assertEqual(self.tool('relight.py'), [])
        self.assertTrue(m['lightingUnchanged'])

    def test_durability_alone_runs_the_native_writer_and_keeps_lighting(self):
        piece = dict(name='XComDestructibleActor_103', target='TheWorld.PersistentLevel.XComDestructibleActor_103',
                     durability=84)
        change = dict(type='pieceDurability', pieces=[piece])
        for quick, copies, stamp in ((True, [], '110100'), (False, [], '110200'),
                                      (False, [dict(DOOR, durability=['indestructible'])], '110300')):
            with self.subTest(quick=quick, copies=copies):
                self.ran.clear()
                self.spec['objects'] = [change] + copies
                manifest = self.make(stamp=stamp, quick=quick).run()
                writer, = self.tool('native_copy.py')
                self.assertEqual('--bake' in writer, bool(copies))
                self.assertEqual(self.tool('relight.py'), [])
                edit = json.loads(Path(writer[writer.index('--copies') + 1]).read_text(encoding='utf-8'))
                self.assertEqual(edit['pieceDurability'], [dict(name=piece['name'], durability=84)])
                self.assertEqual([c['durability'] for c in edit['copies']], ['indestructible'] * len(copies))
                compiled = next(s for s in manifest['stages'] if s['stage'] == 'compile')
                self.assertEqual((compiled['pieceDurability'], compiled.get('durabilityCopies', 0)), (1, len(copies)))
                self.assertEqual(manifest['pieceDurability'], 1 + len(copies))
                if not quick and not copies:
                    self.assertTrue(manifest['lightingUnchanged'])

    def test_a_prop_built_broken_where_it_stands_is_an_edit_of_the_light(self):
        """A project whose only change is a prop built broken where it stands (the broken props plan, S21): its mesh
        changes, so a full build bakes (native_copy.py with --bake, which hands the relight the old mesh's shadow to take
        out), and a quick build makes it without; the native edit carries the pieceStates lane."""
        broken = dict(name='XComDestructibleActor_103', target='TheWorld.PersistentLevel.XComDestructibleActor_103',
                      state='damaged')
        self.spec['objects'] = [dict(type='pieceStates', pieces=[broken])]
        m = self.make().run()
        self.assertEqual((next(s for s in m['stages'] if s['stage'] == 'compile')['pieceStates'], m['pieceStates']), (1, 1))
        light, = self.tool('native_copy.py')
        self.assertIn('--bake', light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual((edit['copies'], edit['hides'], edit['pieceStates']),
                         ([], [], [dict(name='XComDestructibleActor_103', state='damaged')]))
        self.ran.clear()
        self.make(stamp='110100', quick=True).run()
        light, = self.tool('native_copy.py')
        self.assertNotIn('--bake', light)

    def test_a_grown_grid_leaves_a_piece_whose_floor_is_turned_off_as_it_is(self):
        """F-100's scenery floor on a grown grid gives way to the user's Floor off (piece flags plan, 6.2): shell.py is
        told which pieces to leave."""
        sys.path.insert(0, str(Path(build.__file__).resolve().parents[1] / 'bake'))
        import package
        import shell
        off = dict(name='XComLevelActor_13', target='TheWorld.PersistentLevel.XComLevelActor_13', flags=dict(floor=False),
                   box=[0, 96, 0, 96, 0, 4], tiles=True, actorClass='XComLevelActor')
        on = dict(off, name='XComLevelActor_14', target='TheWorld.PersistentLevel.XComLevelActor_14', flags=dict(floor=True))
        self.spec['objects'] = [dict(type='pieceFlags', pieces=[off, on])]
        self.report['stageGrid'] = [60, 40, 12]
        self.doc['stage'] = dict(grid=[60, 40])
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        with mock.patch.object(package, 'Package', lambda path: None), \
                mock.patch.object(shell, 'needs', lambda p, building=False: []):
            b = self.make()
            m = b.run()
        run, = self.tool('shell.py')
        self.assertEqual([run[i + 1] for i, a in enumerate(run) if a == '--floor-off'], ['XComLevelActor_13'])
        shelled = next(s for s in m['stages'] if s['stage'] == 'shell')
        self.assertEqual(shelled['grid']['floorKeptOff'], ['XComLevelActor_13'])
        # (in a file of the work folder, which shell.py reads as its arguments: KB-30)
        raw, = [r for r in self.raw_ran if any(a.endswith('shell.py') for a in r)]
        self.assertEqual([a for a in raw if a.startswith('@')], ['@%s' % (b.work / 'shell-floor-off.txt')])
        self.assertNotIn('--floor-off', raw)

    def grown_only(self):
        """The project grows the map's grid and changes nothing else (the shell stage mocked: it is told the map lacks
        nothing, so the grid alone makes it run)."""
        sys.path.insert(0, str(Path(build.__file__).resolve().parents[1] / 'bake'))
        import package
        import shell
        self.spec['objects'] = []
        self.report['stageGrid'] = [60, 40, 12]
        self.doc['stage'] = dict(grid=[60, 40])
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        return mock.patch.object(package, 'Package', lambda path: None), \
            mock.patch.object(shell, 'needs', lambda p, building=False: [])

    def test_a_grown_grid_alone_builds_baked_with_the_maps_own_lighting(self):
        # KB-2 (T-37): the relight was started with no edit and refused; the grown map is the variant, as a quick
        # build makes it, its lighting unchanged
        a, b = self.grown_only()
        with a, b:
            m = self.make().run()
        self.assertEqual(len(self.tool('shell.py')), 1)
        self.assertEqual((self.tool('relight.py'), self.tool('native_copy.py')), ([], []))
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual((stage['baked'], stage['cache'], stage['lightingUnchanged']), (True, None, True))
        self.assertEqual((m['quick'], m['cache'], m['lightingUnchanged']), (False, None, True))
        self.assertTrue((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes().startswith(b'grown '))
        # a quick build of it is a quick build's
        self.ran.clear()
        with a, b:
            m = self.make(stamp='110100', quick=True).run()
        self.assertEqual((self.tool('relight.py'), self.tool('native_copy.py')), ([], []))
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual((stage['baked'], stage['cache'], m['quick']), (False, None, True))
        self.assertNotIn('lightingUnchanged', stage)

    def test_resize_alone_preserves_the_boundary_before_publishing_in_both_modes(self):
        a, b = self.grown_only()
        self.border.return_value = dict(protected=72, stillQueued=0)
        for quick in (False, True):
            with self.subTest(quick=quick), a, b:
                self.border.reset_mock()
                m = self.make(stamp='110100' if quick else '110000', quick=quick).run()
                self.border.assert_called_once()
                self.assertEqual(self.border.call_args.args[0].name, VARIANT + '.upk')
                self.assertEqual(self.border.call_args.kwargs, dict(resized=True))
                self.assertEqual(m['playableBorder'], self.border.return_value)
                stages = [r['stage'] for r in m['stages']]
                self.assertLess(stages.index('playableBorder'), stages.index('compress'))

    def test_a_grown_grid_with_a_missions_object_moved_builds_baked_with_the_maps_own_lighting(self):
        # KB-2's other road: a resize with a mission object moved in its stream reached native_copy.py --bake, whose
        # relight had no edit; the stream's tiles are made in the map without --bake, and nothing is relit
        bar = record('bar')
        cnh = mapsini.set_field(mapsini.add_stream(bar, 'URB_Bar_CNH')[0], 'MissionType', 'eMission_CaptureAndHold', quoted=False)
        (self.lwr / 'XEW/XComGame/Config/DefaultMaps.ini').write_bytes(
            ('[XComGame.XComMapManager]\r\n%s\r\n%s\r\n' % (bar, cnh)).encode('latin-1'))
        (self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar_CNH.upk').write_bytes(b'the data recovery stream')
        move = dict(actor='XComCapturePointVolume_0', location=[96.0, 0.0, 0.0], rotation=[0, 0, 0],
                    old=dict(location=[0.0, 0.0, 0.0], rotation=[0, 0, 0]), kind='capturePoint', group='capture:XComCapturePointVolume_0')
        a, b = self.grown_only()
        self.spec = dict(self.spec, streamMoves={'URB_Bar_CNH': [move]})
        compiler.compile_project = lambda doc, scene, enable=(), library=None, foreign=(): (self.spec, dict(self.report))
        tiles = [dict(actor='XComLevelActor_6', old=[0, 10, 0, 10, 0, 10], new=[96, 106, 0, 10, 0, 10])]
        with a, b, mock.patch.object(build.Build, 'stream_tile_boxes', lambda b: [dict(stream='URB_Bar_CNH', **t) for t in tiles]):
            m = self.make().run()
        light, = self.tool('native_copy.py')
        for flag in ('--bake', '--cache', '--receivers-near'):
            self.assertNotIn(flag, light)
        self.assertEqual(self.tool('relight.py'), [])
        stage = next(s for s in m['stages'] if s['stage'] == 'light')
        self.assertEqual((stage['baked'], stage['cache'], stage['lightingUnchanged']), (True, None, True))
        self.assertEqual((m['quick'], m['cache'], m['lightingUnchanged']), (False, None, True))

    def test_new_map_resize_refits_only_cursors_and_lights_extended_ground(self):
        import package
        import shell
        import starter_lighting
        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        b = self.make()
        b.base, b.install_cooked, b.work = cooked / 'URB_Bar.upk', cooked, self.work
        b.buildings, b.building_edits, b.piece_flags = [], [], []
        b.doc = dict(blankBase=dict(grid=[54, 45, 12]), stage=dict(grid=[21, 52, 6]))
        out = b.work / 'shell'
        out.mkdir(parents=True)
        variant = out / 'resized.upk'
        variant.write_bytes(BASE)
        result = dict(shelled=str(variant), brought={}, resized=dict(before=[54, 45, 12], grid=[21, 52, 6],
                                                                    ground='laid', planesLaid=3))
        (out / 'shell.json').write_bytes(json.dumps(result).encode())
        with mock.patch.object(package, 'Package', return_value=None), mock.patch.object(shell, 'needs', return_value=[]), \
                mock.patch.object(b, 'tool') as run, mock.patch.object(starter_lighting, 'separate', return_value=0) as light:
            b.shell()
        args = run.call_args.args[1]
        self.assertIn('--refit-cursors', args)
        self.assertNotIn('--clear', args)
        self.assertNotIn('--no-ground', args)
        light.assert_called_once_with(variant, out / 'ground-lighting.upk')

    def test_two_thousand_pieces_with_their_floor_off_keep_the_shell_command_short(self):
        # KB-30: Select all of a kind with Floor off names every piece to shell.py; on its command line about 950 of
        # them passed what Windows starts a program with
        sys.path.insert(0, str(Path(build.__file__).resolve().parents[1] / 'bake'))
        import package
        import shell
        names = ['XComLevelActor_%d' % (1000 + k) for k in range(2000)]
        self.spec['objects'] = [dict(type='pieceFlags', pieces=[
            dict(name=n, target='TheWorld.PersistentLevel.' + n, flags=dict(floor=False), box=[0, 96, 0, 96, 0, 4],
                 tiles=True, actorClass='XComLevelActor') for n in names])]
        self.report['stageGrid'] = [60, 40, 12]
        self.doc['stage'] = dict(grid=[60, 40])
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        with mock.patch.object(package, 'Package', lambda path: None), \
                mock.patch.object(shell, 'needs', lambda p, building=False: []):
            self.make().run()
        raw, = [r for r in self.raw_ran if any(a.endswith('shell.py') for a in r)]
        self.assertLess(len(subprocess.list2cmdline(raw)), 2000)
        run, = self.tool('shell.py')
        self.assertEqual([run[i + 1] for i, a in enumerate(run) if a == '--floor-off'], names)
        # shell.py's own parser reads the file
        self.assertEqual(shell_floor_off(raw), names)

    def test_a_command_past_what_windows_starts_stops_with_its_reason(self):
        b = self.make()
        with self.assertRaises(build.BuildError) as stop:
            b._run([sys.executable, 'shell.py', 'x' * 33000], self.work / 'long.log')
        self.assertIn('shell.py can\'t be started', str(stop.exception))
        self.assertIn('past the 32000 Windows starts a program with', str(stop.exception))

    def test_each_tool_the_build_starts_is_named_first(self):
        """build.py says what runs before each tool it starts, in a `running: <label>` line (Build.tool), which the
        server shows on the build's step (tools/viewer/builds.py reads that line, not the tool's command line): each
        tool of a patched baked build, a quick build and a relight alone comes just after its line, labelled; and
        build.py starts a tool nowhere but in Build.tool, so the Build's other tools (the shell, the transplant, the
        stream copies) say theirs too."""
        events = []

        class Said(list):
            def append(self, line):
                super().append(line)
                events.append(line)
        self.said = Said()
        record = self.run_tool

        def run(args, log):
            events.append(('ran', next(Path(str(a)).name for a in args if str(a).endswith(('.py', '.ps1')))))
            record(args, log)
        self.run_tool = run

        def started():
            pairs = [(events[i - 1], e[1]) if i and isinstance(events[i - 1], str) and events[i - 1].startswith('running:')
                     else ('(no running line)', e[1]) for i, e in enumerate(events) if isinstance(e, tuple)]
            events.clear()
            return pairs
        self.make().run()
        self.assertEqual(started(), [('running: patch and cook', 'patchtool.ps1'), ('running: patch and cook', 'patchtool.ps1'),
                                     ('running: copying and relighting', 'native_copy.py'), ('running:', 'intro_copy.py')])
        self.make('110100', quick=True).run()
        self.assertEqual(started(), [('running: patch and cook', 'patchtool.ps1'), ('running: patch and cook', 'patchtool.ps1'),
                                     ('running: making the edit in the map', 'native_copy.py'), ('running:', 'intro_copy.py')])
        self.spec['objects'] = [DOOR]
        self.make('110200').run()
        self.assertEqual(started(), [('running: patch and cook', 'patchtool.ps1'), ('running: patch and cook', 'patchtool.ps1'),
                                     ('running: relighting', 'relight.py'), ('running:', 'intro_copy.py')])
        import ast
        tree = ast.parse(Path(build.__file__).read_text(encoding='utf-8'))
        starts = [(f.name, n.lineno) for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('run_tool', '_run')]
        self.assertEqual([name for name, _ in starts], ['tool'], 'a tool started outside Build.tool: %s' % starts)

    def test_fog_and_landing_warnings_are_visible_without_mission_markers(self):
        self.report['warnings'] = [dict(code='fog-zero-falloff', message='Try a positive falloff.'),
                                   dict(code='landing-blocked', message='Occupied landing point.'),
                                   dict(code='spawn-pod-places', message='Lost pod.', mission='Abduction')]
        stage = next(s for s in self.make(quick=True).run()['stages'] if s['stage'] == 'compile')
        self.assertEqual(stage['mapWarnings'], ['Try a positive falloff.', 'Occupied landing point.'])
        self.assertEqual(stage['missionWarnings'], [dict(message='Lost pod.', mission='Abduction')])

    def test_a_quick_build_makes_the_edit_in_the_map_without_baking_its_lighting(self):
        self.spec['objects'] = [COPY, HIDE]
        m = self.make(quick=True).run()
        light, = self.tool('native_copy.py')
        self.assertNotIn('--new-map', light)
        k = light.index(str(build.NATIVE_COPY))
        self.assertEqual(light[k + 1:k + 4], [str(self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar.upk'),
                                              str(self.output / '.work' / ('%s-20261107-110000' % VARIANT) / 'lit'), VARIANT])
        for flag in ('--bake', '--cache', '--receivers-near', '--edit-spec'):
            self.assertNotIn(flag, light)
        # the same edit a full build makes (the copies and the hides), with nothing relit
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(([c['actor'] for c in edit['copies']], edit['hides']), (['XComLevelActor_1'], [NATIVE_HIDE]))
        self.assertEqual(self.tool('relight.py'), [])
        light_stage = dict(m['stages'][3])
        self.assertGreaterEqual(light_stage.pop('seconds'), 0)       # every stage says how long it took
        self.assertEqual(light_stage, dict(stage='light', cache=None, baked=False, nativeCopies=1, hidden=1))
        # no texture cache; the map as native_copy.py made it (no seed plan without a patch)
        self.assertEqual(sorted(m['files']), sorted('CookedPCConsole/%s.upk' % n for n in (VARIANT, INTRO)))
        pkg = self.output / VARIANT
        self.assertEqual((pkg / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), b'unbaked map of ' + BASE)
        self.assertEqual((m['quick'], m['cache'], m['times']), (True, None, {'quick': m['seconds']}))
        readme = (pkg / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('%s: Test "build" | one, a variant of URB_Bar (QUICK BUILD: its lighting is not baked)' % VARIANT, readme)
        self.assertIn('its lighting NOT baked. This is a quick build', readme)
        self.assertIn('the pieces it deletes or moves taken out', readme)
        self.assertNotIn('.tfc', readme)
        # a full build's manifest says it isn't quick
        self.assertFalse(self.make('111500').run()['quick'])

    def test_a_map_of_the_imported_maps_builds_from_its_folder(self):
        """(the import map plan, M1) A project on a map of the library of imported maps (map_sources.py): its package
        and records are the library's, its streams the install's or its folder's; the stages read a copy of it in the
        work folder whose texture caches' link names its folder, then the install's; nothing is written in the
        library."""
        import map_sources
        library = Path(self.tmp.name) / 'Imported maps'
        own = library / 'EU_Place'
        own.mkdir(parents=True)
        data = b'an imported map'
        (own / 'EU_Place.upk').write_bytes(data)
        (own / 'CIN_DropshipIntros_EU_Place.upk').write_bytes(b'its own landing')
        line = ('Maps=( MapFamily="EU_Place", Name="EU_Place", DisplayName="EU_Place (Place) |0", MissionType=eMission_Abduction, '
                'bInRotation=True, TimeOfDay=eMissionTime_Night, CouncilType=eFCMType_None, '
                'StreamingMaps[0]=(MapName="CIN_DropshipIntros",Loc=(X=0,Y=0,Z=0),Rot=(Pitch=0,Yaw=0,Roll=0)) )')
        zone = 'LZArray=(MapName="EU_Place",ESpawnLoc=ESL_Normal,StartLoc=(X=1,Y=2,Z=3),StartDir=ELZD_North)'
        (own / 'map.json').write_text(json.dumps(dict(schema=map_sources.SCHEMA, schemaVersion=1, name='EU_Place', label='Place',
                                                      records=[line], landingZones=[zone], miniMods=[],
                                                      streams=['CIN_DropshipIntros_EU_Place.upk'])), encoding='utf-8')
        before = sorted((p.name, p.stat().st_size) for p in own.iterdir())
        self.doc['source'] = dict(map='EU_Place', sha256=hashlib.sha256(data).hexdigest(), exporterVersion=12)
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        self.spec['objects'] = [COPY, HIDE]
        b = build.Build(build.BuildInputs(self.project, self.tmp.name, self.output, self.lwr, None, patch_work=self.work,
                                          run=self.run_tool, seed=self.seed, echo=self.said.append, quick=True,
                                          named=self.name_copy, picture=self.picture_copy, imported=library))
        m = b.run()
        light, = self.tool('native_copy.py')
        base = Path(light[light.index(str(build.NATIVE_COPY)) + 1])
        self.assertEqual((base.name, base.parent.name, base.read_bytes()), ('EU_Place.upk', 'base', data))
        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        self.assertEqual((base.parent / 'tfc-folder.txt').read_text(encoding='utf-8').splitlines(),
                         [str(own.resolve()), str(cooked.resolve())])
        self.assertEqual(m['source']['file'], str(own / 'EU_Place.upk'))
        # its record and landing zone, under the variant's name; the install's intro copied under the variant's name
        record_line, = m['config']['maps']
        self.assertIn('Name="%s"' % VARIANT, record_line)
        self.assertIn('MapName="%s"' % INTRO, record_line)
        self.assertEqual(m['config']['landingZones'], [zone.replace('EU_Place', VARIANT)])
        intro, = self.tool('intro_copy.py')
        self.assertEqual(intro[intro.index(str(build.INTRO_COPY)) + 1], str(cooked / 'CIN_DropshipIntros.upk'))
        self.assertEqual(sorted((p.name, p.stat().st_size) for p in own.iterdir()), before)
        # without the library the install has no such map
        self.doc['source']['sha256'] = hashlib.sha256(data).hexdigest()
        with self.assertRaises(build.BuildError) as failed:
            build.Build(build.BuildInputs(self.project, self.tmp.name, self.output, self.lwr, None, run=self.run_tool,
                                          echo=self.said.append, quick=True)).run()
        self.assertIn('the game install has no', str(failed.exception))

    def test_an_imported_maps_own_landing_and_streams_ship_under_the_variants_names(self):
        """(the import map plan, M4) A base of the library whose records stream its own landing copy and a stream copy
        the install lacks: the variant's intro is made from its own copy (named <intro>_<variant>, its case for the
        base named for the variant), the stream ships as <head>_<variant> (copied as it is where no switch names the
        base), the records stream both, and the manifest carries the base's records for the installs."""
        import map_sources
        library = Path(self.tmp.name) / 'Imported maps'
        own = library / 'EU_Place'
        own.mkdir(parents=True)
        data = b'an imported map'
        (own / 'EU_Place.upk').write_bytes(data)
        (own / 'CIN_DropshipIntros_EU_Place.upk').write_bytes(b'its own landing')
        (own / 'URB_Stream_EU_Place.upk').write_bytes(b'its stream copy')
        slot = 'StreamingMaps[%d]=(MapName="%s",Loc=(X=0,Y=0,Z=0),Rot=(Pitch=0,Yaw=0,Roll=0))'
        line = ('Maps=( MapFamily="EU_Place", Name="EU_Place", DisplayName="EU_Place (Place) |0", MissionType=eMission_Abduction, '
                'bInRotation=True, TimeOfDay=eMissionTime_Night, CouncilType=eFCMType_None, '
                + ', '.join(slot % (k, s) for k, s in enumerate(['CIN_DropshipIntros_EU_Place', 'URB_Stream_EU_Place'])) + ' )')
        (own / 'map.json').write_text(json.dumps(dict(schema=map_sources.SCHEMA, schemaVersion=1, name='EU_Place', label='Place',
                                                      records=[line], landingZones=[], miniMods=[],
                                                      streams=['CIN_DropshipIntros_EU_Place.upk', 'URB_Stream_EU_Place.upk'])),
                                      encoding='utf-8')
        self.doc['source'] = dict(map='EU_Place', sha256=hashlib.sha256(data).hexdigest(), exporterVersion=12)
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        self.spec['objects'] = [COPY, HIDE]
        b = build.Build(build.BuildInputs(self.project, self.tmp.name, self.output, self.lwr, None, patch_work=self.work,
                                          run=self.run_tool, seed=self.seed, echo=self.said.append, quick=True,
                                          named=self.name_copy, picture=self.picture_copy, imported=library))
        intro, stream = 'CIN_DropshipIntros_%s' % VARIANT, 'URB_Stream_%s' % VARIANT
        m = b.run()
        self.assertEqual(b.output_names(), [VARIANT, intro, stream])       # (what the build claims and checks)
        landing, copied = self.tool('intro_copy.py')
        k = landing.index(str(build.INTRO_COPY))
        self.assertEqual(landing[k + 1:k + 5], [str(own / 'CIN_DropshipIntros_EU_Place.upk'),
                                                str(b.work / 'package' / 'CookedPCConsole' / ('%s.upk' % intro)),
                                                'EU_Place', VARIANT])
        k = copied.index(str(build.INTRO_COPY))
        self.assertEqual((copied[k + 1], Path(copied[k + 2]).name), (str(own / 'URB_Stream_EU_Place.upk'), '%s.upk' % stream))
        self.assertEqual(m['replaceStreams'], {'CIN_DropshipIntros_EU_Place': intro, 'URB_Stream_EU_Place': stream})
        self.assertEqual(m['intros'], [dict(stream='CIN_DropshipIntros_EU_Place', copy=intro)])
        record_line, = m['config']['maps']
        self.assertEqual(mapsini.slot_streams(record_line), [intro, stream])
        self.assertIn('CookedPCConsole/%s.upk' % stream, m['files'])
        built = self.output / VARIANT / 'CookedPCConsole'
        self.assertEqual((built / ('%s.upk' % stream)).read_bytes(), b'intro copy of its stream copy')
        self.assertEqual((m['source']['imported'], m['source']['records']), (True, [line]))

    def test_pieces_of_other_maps_are_staged_in_the_map_before_the_copies_are_made(self):
        lamp = dict(COPY, labels=['XComLevelActor_15_copy1'], donors=[dict(package='URB_PoliceStation', sha256='d' * 64)],
                    **{'from': ['XComLevelActor_15']})
        self.spec['objects'] = [COPY, lamp]
        m = self.make(quick=True).run()
        work = self.output / '.work' / ('%s-20261107-110000' % VARIANT)
        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        staging, = self.tool('transplant.py')
        k = staging.index(str(build.TRANSPLANT))
        self.assertEqual(staging[k + 1:], [str(cooked / 'URB_Bar.upk'), str(work / 'transplant'), '--edit',
                                           str(work / 'native-edit.json'), '--cooked', str(cooked)])
        # the copier reads the staged map and the edit that names the staged actors
        light, = self.tool('native_copy.py')
        k = light.index(str(build.NATIVE_COPY))
        self.assertEqual(light[k + 1], str(work / 'transplant' / 'staged' / 'URB_Bar.upk'))
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual([(c['actor'], c.get('staged')) for c in edit['copies']],
                         [('XComLevelActor_1', None), ('XComLevelActor_15_900', True)])
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         b'unbaked map of staged ' + BASE)
        self.assertEqual([s['stage'] for s in m['stages']], ['snapshot', 'compile', 'patch', 'transplant', 'light', 'seeds',
                                                            'compress'])
        self.assertEqual(m['stages'][1]['foreignCopies'], 1)       # the page shows the stage's step from the compile on
        self.assertEqual((m['foreignPieces'], m['donors']),
                         (1, [dict(map='URB_PoliceStation', sha256='d' * 64, file='x', pieces=1, effects=0, flares=0, objectsBrought=7,
                                   objectsReused=3, cut=[], sizes={}, bytes=1234)]))
        # a full build: the same staging, and the baking copier reads the staged map (it lights them from nothing)
        self.ran.clear()
        m = self.make('110500').run()
        work = self.output / '.work' / ('%s-20261107-110500' % VARIANT)
        self.assertEqual(len(self.tool('transplant.py')), 1)
        light, = self.tool('native_copy.py')
        k = light.index(str(build.NATIVE_COPY))
        self.assertEqual(light[k + 1], str(work / 'transplant' / 'staged' / 'URB_Bar.upk'))
        self.assertIn('--bake', light)
        self.assertEqual(light[light.index('--copies') + 1], str(work / 'transplant' / 'native-edit.staged.json'))
        self.assertEqual((m['quick'], m['foreignPieces']), (False, 1))
        # a transplanter that staged nothing fails the build
        self.no_staged_report = True
        with self.assertRaises(build.BuildError) as raised:
            self.make('111000', quick=True).run()
        self.assertIn('staged no map', str(raised.exception))

    def test_pieces_of_imported_maps_are_staged_with_the_library_named(self):
        """(the import map lending plan, L1) A piece of a map of the library of imported maps on a game map: the
        compiler's library and the transplanter are both given the library, where they find that map."""
        library = Path(self.tmp.name) / 'Imported maps'
        lamp = dict(COPY, labels=['XComLevelActor_15_copy1'], donors=[dict(package='Imp_Police', sha256='d' * 64)],
                    **{'from': ['XComLevelActor_15']})
        self.spec['objects'] = [COPY, lamp]
        made = []
        real = build.compiler.Library
        with mock.patch.object(build.compiler, 'Library', lambda *given: made.append(given) or real(*given)):
            build.Build(build.BuildInputs(self.project, self.tmp.name, self.output, self.lwr, None, patch_work=self.work,
                                          run=self.run_tool, seed=self.seed, echo=self.said.append, quick=True,
                                          named=self.name_copy, picture=self.picture_copy, imported=library)).run()
        self.assertEqual([given[2] for given in made], [library])
        staging, = self.tool('transplant.py')
        self.assertEqual(staging[-2:], ['--imported', str(library)])
        # without the library, neither is told of one
        self.ran.clear()
        self.make('110500', quick=True).run()
        staging, = self.tool('transplant.py')
        self.assertNotIn('--imported', staging)

    def test_effects_of_other_maps_alone_are_staged_and_keep_the_lighting(self):
        """An effect of another map (the effects and sounds plan, stage FX4), the project's only change: staged in the
        map first, then made by native_copy.py from the staged map in both kinds of build, with the lighting kept."""
        foam = dict(id='a', name='Emitter_10_copy1', source='Emitter_10', actorClass='Emitter', location=[0.0, 0.0, 0.0],
                    rotation=[0, 0, 0], donor=dict(package='URB_PierA', sha256='d' * 64))
        self.spec['objects'] = [dict(type='effects', moves=[], deletes=[], copies=[foam])]
        work = self.output / '.work' / ('%s-20261107-110000' % VARIANT)
        for quick in (False, True):
            self.ran.clear()
            m = self.make(stamp='110000' if not quick else '110100', quick=quick).run()
            work = self.output / '.work' / ('%s-%s' % (VARIANT, m['buildId'].split('-', 1)[1]))
            self.assertEqual(len(self.tool('transplant.py')), 1)
            light, = self.tool('native_copy.py')
            k = light.index(str(build.NATIVE_COPY))
            self.assertEqual(light[k + 1], str(work / 'transplant' / 'staged' / 'URB_Bar.upk'))
            self.assertNotIn('--bake', light)
            edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
            self.assertEqual([(c['source'], c['staged']) for c in edit['effects']['copies']], [('Emitter_10_900', True)])
            self.assertEqual(self.tool('relight.py'), [])
            self.assertEqual((m['quick'], m['cache']), (quick, None))
        # a copy of the map's own effect stages nothing
        self.ran.clear()
        self.spec['objects'] = [dict(type='effects', moves=[], deletes=[], copies=[{k: v for k, v in foam.items() if k != 'donor'}])]
        self.make(stamp='110200', quick=True).run()
        self.assertEqual(self.tool('transplant.py'), [])

    def test_lens_flares_alone_build_as_effects_do(self):
        """The flares' lane (stage FX6b), the project's only change: made by native_copy.py in both kinds of build with
        the lighting kept; one of another map is staged first, one of the map's own stages nothing."""
        glare = dict(id='a', name='LensFlareSource_0_copy1', source='LensFlareSource_0', actorClass='LensFlareSource',
                     location=[0.0, 640.0, 200.0], rotation=[0, 0, 0], donor=dict(package='AlienBase01', sha256='d' * 64))
        move = dict(name='LensFlareSource_7', actorClass='LensFlareSource', location=[900.0, -220.0, 300.0], rotation=[0, 0, 0])
        self.spec['objects'] = [dict(type='flares', moves=[move], deletes=[], copies=[glare], values=[])]
        for quick in (False, True):
            self.ran.clear()
            m = self.make(stamp='110000' if not quick else '110100', quick=quick).run()
            self.assertEqual(len(self.tool('transplant.py')), 1)
            light, = self.tool('native_copy.py')
            self.assertNotIn('--bake', light)
            edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
            self.assertEqual([(c['source'], c['staged']) for c in edit['flares']['copies']], [('LensFlareSource_0_900', True)])
            self.assertEqual([x['name'] for x in edit['flares']['moves']], ['LensFlareSource_7'])
            self.assertNotIn('effects', edit)
            self.assertEqual(self.tool('relight.py'), [])
            self.assertEqual((m['quick'], m['cache']), (quick, None))
        # the map's own flare moved, the project's only change: built, nothing staged
        self.ran.clear()
        self.spec['objects'] = [dict(type='flares', moves=[move], deletes=[], copies=[], values=[])]
        self.make(stamp='110200', quick=True).run()
        self.assertEqual(self.tool('transplant.py'), [])
        self.assertEqual(len(self.tool('native_copy.py')), 1)

    def test_base_spawn_points_alone_build_in_the_map_with_the_lighting_kept(self):
        """The spawns lane (the editor spawns plan, SP6 and SP7), the project's only change: a pod moved, a Meld point
        given values, a pod copied and one deleted are made by native_copy.py in both kinds of build, with nothing staged,
        no relight and the lighting kept; the manifest counts them."""
        move = dict(name='XComAlienPod_Abduction_0', actorClass='XComAlienPod_Abduction', kind='pod',
                    location=[1694.8, 1642.2, 1.5], rotation=[0, 0, 0], before=dict(location=[1598.8, 1642.2, 1.5], rotation=[0, -16384, 0]))
        value = dict(name='XComMeldContainerSpawnPoint_2', actorClass='XComMeldContainerSpawnPoint', kind='meld',
                     spawn=dict(difficulty='Hard', destroyedOnTurn=6))
        copy = dict(id='a', name='XComAlienPod_Abduction_2_copy1', source='XComAlienPod_Abduction_2', kind='pod', podIndex=5,
                    actorClass='XComAlienPod_Abduction', location=[-1145.6, 251.2, 17.0], rotation=[0, -16384, 0])
        gone = dict(name='XComAlienPod_Abduction_4', actorClass='XComAlienPod_Abduction', kind='pod')
        self.spec['objects'] = [dict(type='spawns', moves=[move], values=[value], deletes=[gone], copies=[copy])]
        for quick in (False, True):
            self.ran.clear()
            m = self.make(stamp='110000' if not quick else '110100', quick=quick).run()
            self.assertEqual(self.tool('transplant.py'), [])
            light, = self.tool('native_copy.py')
            self.assertNotIn('--bake', light)
            edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
            self.assertEqual((edit['spawns']['moves'], edit['spawns']['values'], edit['spawns']['copies'], edit['spawns']['deletes']),
                             ([move], [value], [copy], [gone]))
            self.assertEqual(self.tool('relight.py'), [])
            self.assertEqual((m['quick'], m['cache']), (quick, None))
            self.assertEqual(m['spawnEdits'], dict(moved=1, valued=1, added=1, deleted=1))

    def test_the_time_of_day_alone_builds_with_the_lighting_kept_and_its_records_time(self):
        """The sun lane (game-likeness plan, T-S2), the project's only change: written into native-edit.json and made by
        native_copy.py in both kinds of build; every record says the report's time of day; a quick Build that turns the
        sun keeps the lighting and says its shadows stay the old ones (sun-shadows-stale), a full one bakes them again
        (T-S4: --bake --sun-turned) and does not warn. With the direction kept, neither bakes."""
        sun = dict(actor='DominantDirectionalLight_1', component='DominantDirectionalLight_1.DominantDirectionalLightComponent_0',
                   rotation=[-10194, 24213, -27675], color=[255, 245, 215], brightness=1.1, directionChanged=True,
                   sky=dict(actor='SkyLight_0', component='SkyLight_0.SkyLightComponent_263', color=[150, 150, 170],
                            brightness=0.6, lowerColor=[255, 224, 173], lowerBrightness=0.01))
        self.spec = dict(self.spec, objects=[], sun=sun)
        self.report['sun'] = dict(time='13:00', timeOfDay='eMissionTime_Day', directionChanged=True, sky=True)
        for quick in (False, True):
            self.ran.clear()
            m = self.make(stamp='110000' if not quick else '110100', quick=quick).run()
            light, = self.tool('native_copy.py')
            self.assertEqual([f for f in ('--bake', '--sun-turned') if f in light], [] if quick else ['--bake', '--sun-turned'])
            edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
            self.assertEqual(edit['sun'], sun)
            self.assertEqual(self.tool('relight.py'), [])
            self.assertEqual((m['quick'], m['cache']), (quick, None))
            line, = m['config']['maps']
            self.assertEqual(mapsini.unquoted(line, 'TimeOfDay'), 'eMissionTime_Day')
            self.assertEqual(m['config']['timeOfDay'], 'eMissionTime_Day')
            report = json.loads((Path(m['work']) / 'compile-report.json').read_text(encoding='utf-8'))
            self.assertEqual([w['code'] for w in report['warnings']], ['sun-shadows-stale'] if quick else [])
        # the direction kept: no warning on a quick Build either (the stand-in compile's report afresh: the quick Build
        # added its warning to the list it shares)
        self.report = dict(self.report, warnings=[], counts=dict(self.report['counts'], warnings=0),
                           sun=dict(self.report['sun'], directionChanged=False))
        self.spec['sun'] = dict(sun, directionChanged=False)
        m = self.make(stamp='110200', quick=True).run()
        self.assertEqual(json.loads((Path(m['work']) / 'compile-report.json').read_text(encoding='utf-8'))['warnings'], [])
        # and a full Build with the direction kept relights nothing: the colour and brightness are drawn live
        self.ran.clear()
        m = self.make(stamp='110300').run()
        light, = self.tool('native_copy.py')
        self.assertEqual([f for f in ('--bake', '--sun-turned') if f in light], [])
        self.assertTrue(m['lightingUnchanged'])

    def test_game_materials_named_on_made_pieces_are_staged_and_recorded(self):
        """(the asset library plan, 11.2) A made piece's zones naming game materials: their sources chosen into the
        native edit's rows, the staging step run to bring them, and the manifest's namedMaterials recording each once
        with what it brought; a material the map holds itself stages nothing."""
        brick = 'Brick.Materials.Brick_Brown'
        rows = [dict(slot=0, material=dict(path=brick), destroyed=None), dict(slot=1, material=dict(path=brick), destroyed=None)]
        self.spec['objects'] = [dict(COPY, materialSlots=[rows])]
        self.report = dict(self.report, namedMaterials=[dict(piece='w', actor='XComLevelActor_1_copy1', zone='A.surface',
                                                             material=brick, status='named', slots=[0, 1], destroyed=None)])
        table = dict(version=1, indexed=True, stale=False, install='lwr', notes=[], entries={brick: {}}, twins={})
        how = ['holder']

        def choose(natives, table, base, cooked, game, imported=None, *, starter=None):
            self.assertIsNone(starter)
            source = dict(how=how[0], package='CB2_MP_Blank' if how[0] == 'holder' else 'URB_Bar', sha256='e' * 64, file='y',
                          cls='MaterialInstanceConstant', bytes=500 if how[0] == 'holder' else 0, objects=4 if how[0] == 'holder' else 0)
            for c in natives:
                for r in c.get('materialSlots') or []:
                    r['material']['source'] = {k: source[k] for k in ('how', 'package', 'sha256', 'cls')}
            return dict(sources={brick: dict(source, path=brick)}, left=[], bring=how[0] != 'here')
        self.named_report = dict(rows=[dict(package='CB2_MP_Blank', sha256='e' * 64, paths=[brick], objectsBrought=4,
                                            objectsReused=1, bytes=500, brought=[], already=[])], imported=[], here=[])
        given = []
        build.compiler.compile_project = (lambda doc, scene, enable=(), library=None, foreign=(), materials=None:
                                          given.append(materials) or (self.spec, dict(self.report)))
        with mock.patch.object(build.build_materials, 'capture', lambda *a: table), \
                mock.patch.object(build.build_materials, 'choose', choose):
            m = self.make(quick=True).run()
            staging, = self.tool('transplant.py')
            edit = json.loads(Path(staging[staging.index('--edit') + 1]).read_text(encoding='utf-8'))
            self.assertEqual([r['material']['source']['how'] for r in edit['copies'][0]['materialSlots']], ['holder', 'holder'])
            named = m['namedMaterials']
            self.assertEqual([(x['path'], x['how'], x['package'], x['zones']) for x in named['materials']],
                             [(brick, 'holder', 'CB2_MP_Blank', [dict(actor='XComLevelActor_1_copy1', zone='A.surface')])])
            self.assertEqual((named['objects'], named['bytes'], named['indexed']), (4, 500, True))
            self.assertIn('transplant', [s['stage'] for s in m['stages']])
            self.assertIs(given[0], table)        # (the compile judges them from the attempt's capture)
            # (one the map holds itself: no staging step, the table still recorded)
            how[0] = 'here'
            self.named_report = None
            self.ran.clear()
            m = self.make('110500', quick=True).run()
            self.assertEqual(self.tool('transplant.py'), [])
            self.assertEqual([(x['path'], x['how']) for x in m['namedMaterials']['materials']], [(brick, 'here')])
            self.assertEqual(m['namedMaterials']['objects'], 0)

    def test_a_build_without_pieces_of_other_maps_stages_nothing(self):
        self.spec['objects'] = [COPY, HIDE]
        m = self.make(quick=True).run()
        self.assertEqual(self.tool('transplant.py'), [])
        self.assertEqual((m['foreignPieces'], m['donors']), (0, []))
        self.assertNotIn('transplant', [s['stage'] for s in m['stages']])
        self.assertNotIn('foreignCopies', m['stages'][1])

    def test_a_quick_build_of_an_edit_only_a_patch_makes_ships_the_base_map_renamed(self):
        self.spec['objects'] = [DOOR]
        m = self.make(quick=True).run()
        self.assertEqual([r[4] for r in self.ran if r[0] == 'pwsh'], ['build', 'cook'])
        self.assertEqual((self.tool('native_copy.py'), self.tool('relight.py')), ([], []))
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), BASE + b' seeded')
        self.assertEqual(m['streams'], [PATCH])

    def test_disk_history_keeps_matching_measurements_without_accumulating_repeated_builds(self):
        import build_sizes
        first = self.make('110000', compact=False, paint256=False).run()
        self.assertNotIn('previousSizes', first)
        folder = self.output / VARIANT
        expected = sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
        second = self.make('110100').run()
        old, = second['previousSizes']
        self.assertEqual(old['folderBytes'], expected)
        self.assertFalse(old['compact'] or old['paint256'] or old['quick'])
        third = self.make('110200', quick=True).run()
        self.assertEqual(len(third['previousSizes']), 2)
        self.assertTrue(third['previousSizes'][0]['compact'] and third['previousSizes'][0]['paint256'])
        last = self.make('110300').run()
        self.assertEqual(last['previousSizes'][1], old)
        self.assertTrue(last['previousSizes'][0]['quick'])
        self.assertEqual(len(last['previousSizes']), 2)
        invalid = [None, dict(old, revision='bad'), dict(old, quick=1), dict(old, folderBytes=0)]
        self.assertEqual(build_sizes.history(dict(previousSizes=invalid + [old, old])), [old])

    def test_each_kind_of_build_keeps_the_other_kinds_last_time(self):
        full = self.make('110000').run()
        self.assertEqual(full['times'], {'full': full['seconds']})
        quick = self.make('111000', quick=True).run()
        self.assertEqual(quick['times'], {'full': full['seconds'], 'quick': quick['seconds']})
        manifest = self.output / VARIANT / 'manifest.json'
        m = json.loads(manifest.read_text(encoding='utf-8'))
        m['times'] = {'full': 600, 'quick': 7}
        manifest.write_text(json.dumps(m), encoding='utf-8')
        again = self.make('112000').run()
        self.assertEqual(again['times'], {'full': again['seconds'], 'quick': 7})
        # a package from before quick builds was a full one; another project's says nothing
        self.assertEqual(build.last_times(manifest, '0000-test'), {'full': again['seconds'], 'quick': 7})
        manifest.write_text(json.dumps(dict(project=dict(id='0000-test'), seconds=268)), encoding='utf-8')
        self.assertEqual(build.last_times(manifest, '0000-test'), {'full': 268})
        self.assertEqual(build.last_times(manifest, 'another'), {})
        self.assertEqual(build.last_times(manifest.with_name('none.json'), '0000-test'), {})
        # what the user's assets added to the package replaced (the Build window's change since the last build)
        self.assertEqual(build.last_weight(manifest, '0000-test'), dict(disk=0, memory=0))
        manifest.write_text(json.dumps(dict(project=dict(id='0000-test'), assetWeight=dict(disk=10, memory=30))), encoding='utf-8')
        self.assertEqual(build.last_weight(manifest, '0000-test'), dict(disk=10, memory=30))
        self.assertIsNone(build.last_weight(manifest, 'another'))
        self.assertIsNone(build.last_weight(manifest.with_name('none.json'), '0000-test'))

    def test_a_moved_ladders_helper_leaves_the_variants_copy_of_its_patch(self):
        # the compiler's streamHides (a ladder's hidden helper in patch_bar): the Build ships patch_bar_<variant>
        # without it, streamed in patch_bar's place, and passes --family through to the compiler
        (self.lwr / 'XEW/XComGame/CookedPCConsole/patch_bar.upk').write_bytes(b'the bar patch')
        self.spec = dict(self.spec, objects=[COPY], streamHides={'patch_bar': ['XComLadder_11']})
        seen = []
        compiler.compile_project = lambda doc, scene, enable=(), library=None, foreign=(): (seen.append(enable), (self.spec, dict(self.report)))[1]
        b = self.make()
        b.enable = ('frameless-door',)
        m = b.run()
        copy = 'patch_bar_%s' % VARIANT
        self.assertEqual(seen, [('frameless-door',)])
        self.assertEqual(m['families'], ['frameless-door'])
        self.assertEqual(m['streamCopies'], [dict(stream='patch_bar', copy=copy, hidden=['XComLadder_11'])])
        self.assertEqual(m['replaceStreams'], {'CIN_DropshipIntros': INTRO, 'patch_bar': copy})
        self.assertIn('CookedPCConsole/%s.upk' % copy, m['files'])
        run, = self.tool('stream_copy.py')
        self.assertEqual(run[run.index('--hide') + 1], 'XComLadder_11')
        raw, = [r for r in self.raw_ran if any(a.endswith('stream_copy.py') for a in r)]
        self.assertNotIn('--hide', raw)
        self.assertEqual([a for a in raw if a.startswith('@')], ['@%s' % (b.work / 'stream-hide-patch_bar.txt')])
        line, = m['config']['maps']
        self.assertIn('MapName="%s"' % copy, line)
        self.assertNotIn('MapName="patch_bar"', line)
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % copy)).read_bytes(), b'stream copy of the bar patch')

    def test_a_cleared_maps_build_streams_none_of_its_patch_levels(self):
        # KB-23: the compiler's dropPatches; the records leave patch_bar and patch_hide_randomized_objects out, the
        # manifest says so for the installs (installs.plan_record), and the readme names them
        self.spec = dict(self.spec, objects=[COPY], dropPatches=True)
        m = self.make().run()
        self.assertTrue(m['dropPatches'])
        self.assertEqual(m['config']['droppedStreams'], ['patch_bar', 'patch_hide_randomized_objects'])
        line, = m['config']['maps']
        self.assertEqual([s for s in mapsini.slot_streams(line) if s.lower().startswith('patch_bar')], [])
        self.assertNotIn('patch_hide_randomized_objects', line)
        self.assertIn('MapName="%s"' % INTRO, line)
        self.assertEqual(m['streamCopies'], [])
        text = (self.output / VARIANT / 'README.txt').read_text(encoding='utf-8')
        self.assertIn('streams none of patch_bar, patch_hide_randomized_objects', text)

    def test_a_level_switched_off_is_streamed_by_no_record_and_the_others_stay(self):
        # the patch levels plan, Part D: the compiler's dropStreams; the records leave patch_bar out, keep the intro and
        # patch_hide_randomized_objects in their order with no gap before a stream (T-08), and the manifest says so for
        # the installs (mapsini.drop_for); a level off alone is work for the Build
        self.spec = dict(self.spec, objects=[], dropStreams=['patch_bar'])
        m = self.make().run()
        self.assertEqual((m.get('dropPatches'), m['dropStreams']), (None, ['patch_bar']))
        self.assertEqual(m['config']['droppedStreams'], ['patch_bar'])
        line, = m['config']['maps']
        self.assertEqual(mapsini.slot_streams(line), [INTRO, 'patch_hide_randomized_objects'])
        self.assertEqual(mapsini.stream_slots(line), [0, 1])
        self.assertEqual(m['streamCopies'], [])
        self.assertIn('records: stream none of the patch levels the project switches off: patch_bar', self.said)
        text = (self.output / VARIANT / 'README.txt').read_text(encoding='utf-8')
        self.assertIn('streams none of patch_bar, the patch levels Long War made for the map that the project switches off', text)
        # dropPatches wins: the manifest names no level of its own
        self.spec = dict(self.spec, dropPatches=True)
        m = self.make(stamp='110100').run()
        self.assertTrue(m['dropPatches'])
        self.assertNotIn('dropStreams', m)

    def test_a_patch_levels_parts_moved_and_its_area_sized_ship_in_its_copy(self):
        # the patch levels plan, Part D: a block moved (streamMoves, kind patch), a block deleted (streamHides, the
        # project's own record), an area sized (streamAreas, --areas), the change that names the deleted block (the
        # compiler's streamScripts) said to be left in; the copy is streamed in patch_bar's place in every record, the
        # deleted block's old tiles rebuilt (stream_tile_boxes: deleted_patch_parts), the level's file checked against
        # the export's
        (self.lwr / 'XEW/XComGame/CookedPCConsole/patch_bar.upk').write_bytes(b'the bar patch')
        target = lambda n: dict(package='patch_bar', level='stream', actor='TheWorld.PersistentLevel.' + n)  # noqa: E731
        self.doc['overrides'] = [dict(target=target('XComLevelActor_3'), deleted=True),
                                 dict(target=target('XComLevelActor_31'), location=[1824.0, 948.0, 100.0], rotation=[0, 0, 0])]
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        scene = dict(name='URB_Bar', streams=dict(patch_bar=dict(kind='lwr', sha256='0' * 64)))
        compiler.find_export = lambda cache, doc, minimum=None, **kw: (Path(self.tmp.name) / 'scene.json', scene)
        move = dict(actor='XComLevelActor_31', location=[1824.0, 948.0, 100.0], rotation=[0, 0, 0],
                    old=dict(location=[1824.0, 1332.0, 100.0], rotation=[0, 0, 0]), kind='patch', group=None)
        area = dict(actor='XComRebuildWorldDataVolume_7', centre=[-1604.0, 336.0, 244.0], radius=190.0)
        skip = dict(id='SeqAct_AddDestructibleActorEvent_2', folds=[], next=[dict(op='SeqAct_GetAllActors_1', input=0)],
                    entry=[{'from': 'SeqAct_GetAllActors_2', 'output': 0, 'link': 1, 'to': 'SeqAct_GetActorsTouchingVolume_1'}],
                    ops=['SeqAct_AddDestructibleActorEvent_2'])
        self.spec = dict(self.spec, objects=[COPY], streamMoves={'patch_bar': [move]}, streamHides={'patch_bar': ['XComLevelActor_3']},
                         streamAreas={'patch_bar': [area]}, streamScripts={'patch_bar': dict(skip=[skip])})
        seen = []

        def boxes(src, moves, adds=(), hides=()):
            seen.append(dict(moves=[m['actor'] for m in moves], hides=list(hides)))
            return [dict(actor=m['actor'], old=[0, 1, 0, 1, 0, 1], new=[0, 1, -384, -383, 0, 1]) for m in moves] + \
                [dict(actor=h, old=[0, 1, 0, 1, 0, 1], new=None) for h in hides]
        sys.path.insert(0, str(build.TOOLS / 'bake'))
        import stream_copy
        with mock.patch.object(stream_copy, 'tile_boxes', boxes):
            m = self.make().run()
        copy = 'patch_bar_%s' % VARIANT
        self.assertEqual(m['streamCopies'], [dict(stream='patch_bar', copy=copy, hidden=['XComLevelActor_3'],
                                                  moved=['XComLevelActor_31'], areas=['XComRebuildWorldDataVolume_7'],
                                                  skipped=['SeqAct_AddDestructibleActorEvent_2'])])
        self.assertEqual(m['replaceStreams'], {'CIN_DropshipIntros': INTRO, 'patch_bar': copy})
        self.assertIn('CookedPCConsole/%s.upk' % copy, m['files'])
        line, = m['config']['maps']
        self.assertIn('MapName="%s"' % copy, line)
        self.assertNotIn('MapName="patch_bar"', line)
        run, = self.tool('stream_copy.py')
        self.assertEqual(json.loads(Path(run[run.index('--areas') + 1]).read_text(encoding='utf-8')), [area])
        self.assertEqual(json.loads(Path(run[run.index('--moves') + 1]).read_text(encoding='utf-8')),
                         [dict(actor='XComLevelActor_31', location=[1824.0, 948.0, 100.0], rotation=[0, 0, 0])])
        self.assertEqual(run[run.index('--hide') + 1], 'XComLevelActor_3')
        # the change that names the deleted block cut in the same copy (Part E: --script)
        self.assertEqual(json.loads(Path(run[run.index('--script') + 1]).read_text(encoding='utf-8')), dict(skip=[skip]))
        # the moved block's tiles and the deleted one's (the project's own delete), handed to native_copy.py
        self.assertEqual(seen, [dict(moves=['XComLevelActor_31'], hides=['XComLevelActor_3'])])
        native = json.loads(next((self.output / '.work').glob('%s-*/native-edit.json' % VARIANT)).read_text(encoding='utf-8'))
        self.assertEqual([t['actor'] for t in native['streamTiles']], ['XComLevelActor_31', 'XComLevelActor_3'])
        # the install's file not the export's: said; nothing is left in the copy any more
        self.assertFalse(any('left in the copy' in s for s in self.said))
        self.assertTrue(any(s.startswith('warning: patch_bar in the game install is not the file') for s in self.said))

    def test_a_change_off_alone_ships_its_level_cut_with_the_helpers_hidden_beside(self):
        # the patch levels plan, Part E: the compiler's streamScripts alone is work for the Build, and the level's copy
        # takes it with what else the compiler hides there by itself (a moved map ladder's helper, G6); on the install's
        # patch_bar the copy tool itself runs, and the shipped copy reads back with the fences' change cut out and the
        # ladder's helper out of its level; a script off ships its events off
        import shutil
        sys.path.insert(0, str(HERE.parents[1] / 'lab'))
        import labpaths
        patch, why = labpaths.install_map('patch_bar')
        if not (patch and patch.exists()):
            self.skipTest(why)
        sys.path.insert(0, str(build.TOOLS / 'bake'))
        import kismet_skip
        import lighting_records
        import native_copy
        import patch_script
        shutil.copyfile(patch, self.lwr / 'XEW/XComGame/CookedPCConsole/patch_bar.upk')
        scene = dict(name='URB_Bar', streams=dict(patch_bar=dict(kind='lwr', sha256=hashlib.sha256(patch.read_bytes()).hexdigest())))
        compiler.find_export = lambda cache, doc, minimum=None, **kw: (Path(self.tmp.name) / 'scene.json', scene)
        record = patch_script.read(lighting_records.Package(patch), patch_script.load_actions())
        fences = next(c for c in record['changes'] if c['id'] == 'SeqAct_SetLOSBlocking_0')
        skip = dict(id=fences['id'], folds=[], entry=fences['entry'], next=fences['next'], ops=fences['ops'])
        self.spec = dict(self.spec, objects=[], streamScripts={'patch_bar': dict(skip=[skip])},
                         streamHides={'patch_bar': ['XComLadder_11']})
        self.real_stream_copy = True
        m = self.make(quick=True).run()
        copy = 'patch_bar_%s' % VARIANT
        self.assertEqual(m['streamCopies'], [dict(stream='patch_bar', copy=copy, hidden=['XComLadder_11'],
                                                  skipped=['SeqAct_SetLOSBlocking_0'])])
        self.assertEqual(m['replaceStreams']['patch_bar'], copy)
        shipped = self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % copy)
        q = lighting_records.Package(shipped)
        again = patch_script.read(q, patch_script.load_actions())
        self.assertEqual(sorted(c['id'] for c in again['changes']), ['SeqAct_AddDestructibleActorEvent_2', 'SeqAct_SetScale3D_1'])
        edges, events = kismet_skip.flow(q)
        self.assertFalse(kismet_skip.reached(edges, events) & set(fences['ops']))
        self.assertNotIn(q.by_name['TheWorld.PersistentLevel.XComLadder_11'], native_copy.level_actors(q))
        report = json.loads(next((self.output / '.work').glob('%s-*/stream-copy-patch_bar.json' % VARIANT)).read_text(encoding='utf-8'))
        self.assertEqual(sorted(report['script']['unreached']), sorted(fences['ops']))
        # the script off: its one event saved off in the copy
        self.spec = dict(self.spec, streamScripts={'patch_bar': dict(off=True, events=record['events'])}, streamHides={})
        m = self.make(stamp='110100', quick=True).run()
        self.assertEqual(m['streamCopies'], [dict(stream='patch_bar', copy=copy, hidden=[], script='off')])
        q = lighting_records.Package(self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % copy))
        self.assertFalse(q.effective(q.by_name['TheWorld.PersistentLevel.' + record['event']], 'bEnabled', True))

    def test_a_missions_moved_objects_ship_in_a_copy_of_its_stream_for_that_mission_only(self):
        # mission types plan, Part E: the compiler's streamMoves; the Build copies the stream with the moves (and the map
        # switches naming the variant), ships it, streams it in the data recovery's record alone, and hands the base
        # map's tiles under the moved solid piece to native_copy.py (streamTiles)
        bar = record('bar')
        cnh = mapsini.set_field(mapsini.add_stream(bar, 'URB_Bar_CNH')[0], 'MissionType', 'eMission_CaptureAndHold', quoted=False)
        cfg = self.lwr / 'XEW/XComGame/Config'
        (cfg / 'DefaultMaps.ini').write_bytes(('[XComGame.XComMapManager]\r\n%s\r\n%s\r\n' % (bar, cnh)).encode('latin-1'))
        (self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar_CNH.upk').write_bytes(b'the data recovery stream')
        move = dict(actor='XComCapturePointVolume_0', location=[96.0, 0.0, 0.0], rotation=[0, 0, 0],
                    old=dict(location=[0.0, 0.0, 0.0], rotation=[0, 0, 0]), kind='capturePoint', group='capture:XComCapturePointVolume_0')
        self.spec = dict(self.spec, objects=[COPY], streamMoves={'URB_Bar_CNH': [move]})
        compiler.compile_project = lambda doc, scene, enable=(), library=None, foreign=(): (self.spec, dict(self.report))
        tiles = [dict(actor='XComLevelActor_6', old=[0, 10, 0, 10, 0, 10], new=[96, 106, 0, 10, 0, 10])]
        with mock.patch.object(build.Build, 'stream_tile_boxes', lambda b: [dict(stream='URB_Bar_CNH', **t) for t in tiles]):
            m = self.make().run()
        copy = 'URB_Bar_CNH_%s' % VARIANT
        self.assertEqual(m['streamCopies'], [dict(stream='URB_Bar_CNH', copy=copy, hidden=[], moved=['XComCapturePointVolume_0'])])
        self.assertIn('CookedPCConsole/%s.upk' % copy, m['files'])
        run, = self.tool('stream_copy.py')
        self.assertNotIn('--hide', run)
        self.assertEqual(run[run.index('--base') + 1:run.index('--base') + 4], ['URB_Bar', '--variant', VARIANT])
        listed = json.loads(Path(run[run.index('--moves') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(listed, [dict(actor='XComCapturePointVolume_0', location=[96.0, 0.0, 0.0], rotation=[0, 0, 0])])
        abduction, recovery = m['config']['maps']
        self.assertIn('MapName="%s"' % copy, recovery)
        self.assertNotIn('MapName="URB_Bar_CNH"', recovery)
        self.assertNotIn(copy, abduction)
        native = json.loads(next((self.output / '.work').glob('%s-*/native-edit.json' % VARIANT)).read_text(encoding='utf-8'))
        self.assertEqual(native['streamTiles'], [dict(stream='URB_Bar_CNH', **tiles[0])])
        self.assertEqual(native['streamMoves'], {'URB_Bar_CNH': [move]})

    def test_a_wave_sets_points_ship_in_a_copy_of_its_level_for_that_mission_only(self):
        # the EXALT stages plan, Part D: the compiler's streamWaves; the Build copies the level with each set's points
        # (stream-waves-<stream>.json, --waves; the map switches naming the variant as for moves and adds), streams it
        # in the data recovery's record alone, and the manifest's row says which sets got how many points. Nothing of
        # the base map's tiles changes for a set's points alone
        bar = record('bar')
        cnh = mapsini.set_field(mapsini.add_stream(bar, 'URB_Bar_CNH')[0], 'MissionType', 'eMission_CaptureAndHold', quoted=False)
        (self.lwr / 'XEW/XComGame/Config/DefaultMaps.ini').write_bytes(
            ('[XComGame.XComMapManager]\r\n%s\r\n%s\r\n' % (bar, cnh)).encode('latin-1'))
        (self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar_CNH.upk').write_bytes(b'the data recovery stream')
        waves = [dict(system='XComWaveSystem_0', set=1, points=['XComSpawnPoint_Alien_12', 'XComSpawnPoint_Alien_0']),
                 dict(system='XComWaveSystem_0', set=2, points=['XComSpawnPoint_Alien_65'])]
        # (the lists alone, no other edit: the Build still has work to do; the lane goes to the native edit by
        # native_edit.native_split itself, which the test leaves alone)
        self.spec = dict(self.spec, objects=[], streamWaves={'URB_Bar_CNH': waves})
        compiler.compile_project = lambda doc, scene, enable=(), library=None, foreign=(): (self.spec, dict(self.report))
        with mock.patch.object(build.Build, 'stream_tile_boxes', side_effect=AssertionError('no tiles for points')):
            m = self.make().run()
        copy = 'URB_Bar_CNH_%s' % VARIANT
        self.assertEqual(m['streamCopies'], [dict(stream='URB_Bar_CNH', copy=copy, hidden=[],
                                                  waves=[dict(system='XComWaveSystem_0', set=1, points=2),
                                                         dict(system='XComWaveSystem_0', set=2, points=1)])])
        self.assertIn('CookedPCConsole/%s.upk' % copy, m['files'])
        run, = self.tool('stream_copy.py')
        self.assertEqual(Path(run[run.index('--waves') + 1]).name, 'stream-waves-URB_Bar_CNH.json')
        self.assertEqual(json.loads(Path(run[run.index('--waves') + 1]).read_text(encoding='utf-8')), waves)
        self.assertEqual(run[run.index('--base') + 1:run.index('--base') + 4], ['URB_Bar', '--variant', VARIANT])
        for lane in ('--moves', '--adds', '--values', '--hide'):
            self.assertNotIn(lane, run)
        abduction, recovery = m['config']['maps']
        self.assertIn('MapName="%s"' % copy, recovery)
        self.assertNotIn(copy, abduction)
        native = json.loads(next((self.output / '.work').glob('%s-*/native-edit.json' % VARIANT)).read_text(encoding='utf-8'))
        self.assertEqual(native['streamWaves'], {'URB_Bar_CNH': waves})
        self.assertNotIn('streamTiles', native)

    def test_a_clear_of_the_triggers_copies_a_missions_level_without_what_only_speaks(self):
        # the fixes batch plan, C2: the compiler's streamClears; the Build copies each level in which the talk rule
        # (talk_plan, stubbed here) takes something, hands stream_copy.py what to take, streams the copy in the
        # mission's record and says what it took in the manifest; a level the rule takes nothing from is not copied
        bar = record('bar')
        cnh = mapsini.set_field(mapsini.add_stream(bar, 'URB_Bar_CNH')[0], 'MissionType', 'eMission_CaptureAndHold', quoted=False)
        bomb = mapsini.set_field(mapsini.add_stream(bar, 'URB_Bar_Bomb')[0], 'MissionType', 'eMission_Special', quoted=False)
        (self.lwr / 'XEW/XComGame/Config/DefaultMaps.ini').write_bytes(
            ('[XComGame.XComMapManager]\r\n%s\r\n%s\r\n%s\r\n' % (bar, cnh, bomb)).encode('latin-1'))
        (self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar_CNH.upk').write_bytes(b'the data recovery stream')
        self.spec = dict(self.spec, objects=[COPY], streamClears=['URB_Bar_Bomb', 'URB_Bar_CNH'])
        talk = dict(events=['Main_Sequence.SeqEvent_OnUnitKilled_0'], sight=['XComSquadVisiblePoint_0'], volumes=[],
                    voiceLines=2, left=9, keepSight=[], talkOnly=False, unread=[])
        nothing = dict(talk, events=[], sight=[], voiceLines=0)
        with mock.patch.object(build.Build, 'talk_plan', lambda b: dict(URB_Bar_CNH=talk, URB_Bar_Bomb=nothing)):
            m = self.make().run()
        copy = 'URB_Bar_CNH_%s' % VARIANT
        self.assertEqual(m['streamCopies'], [dict(stream='URB_Bar_CNH', copy=copy, hidden=[],
                                                  cleared=dict(events=1, voiceLines=2, sight=1, volumes=0, left=9))])
        run, = self.tool('stream_copy.py')
        self.assertEqual(json.loads(Path(run[run.index('--clear-talk') + 1]).read_text(encoding='utf-8')),
                         dict(events=['Main_Sequence.SeqEvent_OnUnitKilled_0'], sight=['XComSquadVisiblePoint_0'], volumes=[]))
        self.assertNotIn('--moves', run)
        abduction, recovery, council = m['config']['maps']
        self.assertIn('MapName="%s"' % copy, recovery)
        self.assertNotIn(copy, abduction)
        self.assertIn('MapName="URB_Bar_Bomb"', council)
        self.assertEqual(m['stages'][[s['stage'] for s in m['stages']].index('streams')]['cleared'],
                         {'URB_Bar_CNH': dict(events=1, voiceLines=2, sight=1, volumes=0, left=9)})

    def test_a_trigger_volume_the_clear_takes_is_neither_moved_nor_named_moved(self):
        # (EXP-126: an evac's reminder volume the clear takes out goes, rather than following its landing; the manifest
        # named it among the moved all the same)
        bar = record('bar')
        cnh = mapsini.set_field(mapsini.add_stream(bar, 'URB_Bar_CNH')[0], 'MissionType', 'eMission_CaptureAndHold', quoted=False)
        (self.lwr / 'XEW/XComGame/Config/DefaultMaps.ini').write_bytes(
            ('[XComGame.XComMapManager]\r\n%s\r\n%s\r\n' % (bar, cnh)).encode('latin-1'))
        (self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar_CNH.upk').write_bytes(b'the data recovery stream')
        moves = [dict(actor=a, location=[96.0, 0.0, 0.0], rotation=[0, 0, 0], old=dict(location=[0.0, 0.0, 0.0], rotation=[0, 0, 0]),
                      kind='evac', group='evac') for a in ('TriggerVolume_0', 'TriggerVolume_2')]
        self.spec = dict(self.spec, objects=[COPY], streamMoves={'URB_Bar_CNH': moves}, streamClears=['URB_Bar_CNH'])
        compiler.compile_project = lambda doc, scene, enable=(), library=None, foreign=(): (self.spec, dict(self.report))
        talk = dict(events=['Main_Sequence.SeqEvent_Touch_2'], sight=[], volumes=['TriggerVolume_2'], voiceLines=1, left=3,
                    keepSight=[], talkOnly=False, unread=[])
        with mock.patch.object(build.Build, 'talk_plan', lambda b: dict(URB_Bar_CNH=talk)), \
                mock.patch.object(build.Build, 'stream_tile_boxes', lambda b: []):
            m = self.make().run()
        copy, = m['streamCopies']
        self.assertEqual(copy['moved'], ['TriggerVolume_0'])
        run, = self.tool('stream_copy.py')
        self.assertEqual([r['actor'] for r in json.loads(Path(run[run.index('--moves') + 1]).read_text(encoding='utf-8'))],
                         ['TriggerVolume_0'])

    def test_a_clear_of_the_triggers_hands_the_copy_tool_the_maps_own_talk(self):
        # the fixes batch plan, C3 (F-165): with the triggers part cleared, the talk rule's plan of the map's own level
        # (talk_plan, stubbed here) goes to native_copy.py in the clear's mark: its events that only speak, the sight
        # points that stay; without the triggers part, nothing. With the pieces cleared too no sight point stays for
        # what it starts (F-285: the Chryssalid Hive's spoke of a shark that was gone and spawned a Chryssalid)
        own = dict(events=['Main_Sequence.SeqEvent_OnMissionVictory_0'], sight=['XComSquadVisiblePoint_0'],
                   keepSight=['XComSquadVisiblePoint_1'], volumes=[], voiceLines=1, left=0, talkOnly=False, unread=[])
        for n, (parts, wanted) in enumerate((({'triggers': {}}, dict(events=own['events'], keepSight=own['keepSight'])),
                                   ({'triggers': {}, 'effects': {}}, dict(events=own['events'], keepSight=own['keepSight'])),
                                   ({'triggers': {}, 'pieces': {}}, dict(events=own['events'], keepSight=[])),
                                   ({'lights': {}}, None))):
            self.spec = dict(self.spec, objects=[COPY], cleared=dict(parts=parts))
            with mock.patch.object(build.Build, 'talk_plan', lambda b: dict(URB_Bar=own)):
                b = self.make('11%02d001' % n)
                b.run()
            native = json.loads(b.copies.read_text(encoding='utf-8'))
            self.assertEqual(native['cleared'].get('talk'), wanted)

    def test_a_build_makes_the_variant_package(self):
        m = self.make().run()
        pkg = self.output / VARIANT
        cache = build.cache_name(VARIANT)
        self.assertEqual(sorted(m['files']), sorted('CookedPCConsole/%s' % n for n in
                                                    ('%s.upk' % VARIANT, '%s.upk' % PATCH, '%s.upk' % INTRO)))
        # its lightmaps inside the map (inline_lighting.py): no texture cache goes with it
        self.assertEqual((m['cache'], m['lightingInside']), (None, dict(cache=cache, textures=2, mips=8, bytes=9,
                                                                        held=dict(textures=3, bytes=1000, whole=0))))
        self.assertIn('lightmaps inside the map: 0.0 MB in 3 textures', self.said)
        self.assertFalse(any(line.startswith('warning: ') for line in self.said))
        self.assertIn('tools/bake/inline_lighting.py', m['tools'])
        # the variant's own landing intro, streamed in place of CIN_DropshipIntros
        self.assertEqual((pkg / 'CookedPCConsole' / ('%s.upk' % INTRO)).read_bytes(), b'intro copy of the landing intros')
        self.assertEqual((m['intros'], m['replaceStreams']), ([dict(stream='CIN_DropshipIntros', copy=INTRO)],
                                                              {'CIN_DropshipIntros': INTRO}))
        self.assertIn('StreamingMaps[0]=( MapName="%s"' % INTRO, m['config']['maps'][0])
        intro, = self.tool('intro_copy.py')
        k = intro.index(str(build.INTRO_COPY))
        self.assertEqual(intro[k + 1:k + 5], [str(self.lwr / 'XEW/XComGame/CookedPCConsole/CIN_DropshipIntros.upk'),
                                               str(pkg.parent / '.work' / ('%s-20261107-110000' % VARIANT) / 'package' /
                                                   'CookedPCConsole' / ('%s.upk' % INTRO)), 'URB_Bar', VARIANT])
        self.assertIn('tools/bake/intro_copy.py', m['tools'])
        self.assertEqual((pkg / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), b'inside relit map 1 seeded with lightmaps')
        self.assertEqual((pkg / 'CookedPCConsole' / ('%s.upk' % PATCH)).read_bytes(), b'cooked patch')
        for rel, digest in m['files'].items():
            self.assertEqual(build.sha256(pkg / rel), digest)
        # the package's manifest names no folder of this computer (smaller built maps plan, P2): the record with its
        # folders, which the build returns, is the work folder's build-log.json
        on_disk = json.loads((pkg / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads((Path(m['work']) / 'build-log.json').read_text(encoding='utf-8')), json.loads(json.dumps(m)))
        text = json.dumps(on_disk).replace('\\\\', '\\').lower()
        for folder in (self.tmp.name, str(Path.home())):
            self.assertNotIn(folder.lower(), text)
        self.assertEqual(on_disk['work'], str(Path('<builds>') / '.work' / m['buildId']))
        self.assertEqual(on_disk['project']['file'], str(Path('<projects>') / self.project.name))
        for key in ('files', 'config', 'buildId', 'variant', 'lightingInside', 'tools'):
            self.assertEqual(on_disk[key], json.loads(json.dumps(m[key])), key)
        self.assertEqual(m['schema'], build.SCHEMA)
        self.assertEqual(m['buildId'], '%s-20261107-110000' % VARIANT)
        self.assertEqual(m['streams'], [PATCH])
        self.assertEqual((m['project']['id'], m['project']['revision']), ('0000-test', 3))
        self.assertEqual(m['source']['sha256'], hashlib.sha256(BASE).hexdigest())
        self.assertEqual([s['stage'] for s in m['stages']], ['snapshot', 'compile', 'patch', 'light', 'seeds', 'inside',
                                                            'compress'])
        self.assertIn('DisplayName="%s (Beta/Functionality Complete Urban Bar) |0"' % VARIANT, m['config']['maps'][0])
        readme = (pkg / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('its lightmaps inside the map (no texture cache goes with it)', readme)
        self.assertNotIn('.tfc', readme)
        self.assertIn(m['config']['maps'][0], readme)
        self.assertIn('LZArray=(MapName="%s"' % VARIANT, readme)
        self.assertIn('its copies made as pieces of the map', readme)
        self.assertIn('the pieces it deletes or moves taken out', readme)
        self.assertIn('%s.upk is the rest of the edit' % PATCH, readme)
        self.assertIn('%s.upk is the landing intro (CIN_DropshipIntros) with URB_Bar\'s landing' % INTRO, readme)
        self.assertIn('streams %s in place of CIN_DropshipIntros' % INTRO, readme)
        self.assertNotIn('\n', readme.replace('\r\n', ''))
        self.assertEqual(sorted(str(p.relative_to(pkg).as_posix()) for p in pkg.rglob('*') if p.is_file()),
                         sorted(['manifest.json', 'README.txt'] + list(m['files'])))
        self.assertFalse((self.output / ('%s.zip' % VARIANT)).exists())      # no zip beside it
        # the stream-only spec without the copy went to patchtool and relight, patchtool with -Force and its work
        # folder; the copy is made in the map
        spec = json.loads(Path(m['stages'][1]['spec']).read_text(encoding='utf-8'))
        self.assertTrue(spec['map']['seedExternally'])
        self.assertNotIn('shipAs', spec['map'])
        self.assertEqual(spec['objects'], [DOOR])
        self.assertEqual((m['stages'][1]['nativeCopies'], m['stages'][1]['copierCopies'], m['stages'][1]['hides'],
                          m['stages'][1]['patchHides']), (1, 1, 1, 0))
        self.assertEqual((m['nativeCopies'], m['nativeHides']), (1, 1))
        self.assertIn('tools/bake/native_copy.py', m['tools'])
        self.assertEqual(on_disk['stages'][3]['nativeCopies'], [['XComLevelActor_99', 'XComLevelActor_1']])
        pw = [r for r in self.ran if r[0] == 'pwsh']
        self.assertEqual([r[4] for r in pw], ['build', 'cook'])
        self.assertIn('-Force', pw[0])
        self.assertEqual(pw[0][pw[0].index('-Work') + 1], str(self.work))
        self.assertEqual(pw[0][pw[0].index('-Lwr') + 1], str(self.lwr))
        self.assertEqual(self.tool('relight.py'), [])
        light, = self.tool('native_copy.py')
        k = next(i for i, a in enumerate(light) if a.endswith('native_copy.py'))
        self.assertEqual(light[k + 1], str(self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar.upk'))
        self.assertIn('-u', light[:k])         # its output streams, for the editor's build progress
        self.assertIn('--bake', light)
        self.assertEqual(light[light.index('--receivers-near') + 1], '1024')
        self.assertEqual(light[light.index('--edit-spec') + 1], m['stages'][1]['spec'])
        copies = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(copies, dict(copies=[dict(actor='XComLevelActor_1', location=[1, 2, 0], rotation=[0, 16384, 0],
                                                   label='XComLevelActor_1_copy1', box=[0, 1, 0, 1, 0, 1])],
                                      breakOriginals=[], hides=[NATIVE_HIDE]))

    def test_a_baked_build_names_the_actor_each_piece_became_and_keeps_the_project_as_built(self):
        """A baked Build's manifest (the game-likeness plan's B4): which built actor each project piece became, from the
        writer's record of its copies (a moved original by its copy's label, an added piece by its output name, a made
        piece cut into parts by its parts in order; a copy the project names nothing for left out), the components the
        relight wrote a lightmap or a sun shadow map for (a skipped one not), and the project as built. Quick builds
        keep the same copy identities, without the extra preview records."""
        pl = 'TheWorld.PersistentLevel.'
        self.doc['added'] = [dict(id='a', actor=pl + 'XComLevelActor_1_copy1', components=[], location=[1, 2, 0], rotation=[0, 0, 0],
                                  **{'from': dict(package='URB_Bar', level='base', actor=pl + 'XComLevelActor_1')}),
                             dict(id='b', actor=pl + 'XComFracLevelActor_5_copy2', components=[], location=[0, 0, 0], rotation=[0, 0, 0],
                                  **{'from': dict(package='URB_Bar', level='base', actor=pl + 'XComFracLevelActor_5')})]
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        self.copies_made = [dict(label='XComLevelActor_1_copy1', copy=pl + 'XComLevelActor_99'),
                            dict(label='move:XComLevelActor_7', copy=pl + 'XComLevelActor_100'),
                            dict(label='XComFracLevelActor_5_copy2_part2', copy=pl + 'XComFracLevelActor_31'),
                            dict(label='XComFracLevelActor_5_copy2_part1', copy=pl + 'XComFracLevelActor_30'),
                            dict(label='XComLevelActor_3_copy9', copy=pl + 'XComLevelActor_101')]
        lit = lambda actor, component: dict(component='%s%s.%s' % (pl, actor, component), texels=4)  # noqa: E731
        self.relit_reports = [lit('XComLevelActor_8', 'StaticMeshComponent_2'), lit('XComLevelActor_99', 'StaticMeshComponent_0')]
        self.shadow_reports = [lit('XComLevelActor_8', 'StaticMeshComponent_2'), lit('XComLevelActor_9', 'StaticMeshComponent_4'),
                               dict(lit('XComLevelActor_10', 'StaticMeshComponent_1'), skipped='no shadow map of the sun')]
        m = self.make().run()
        self.assertEqual(m['builtActors'], {pl + 'XComFracLevelActor_5_copy2': [pl + 'XComFracLevelActor_30', pl + 'XComFracLevelActor_31'],
                                            pl + 'XComLevelActor_1_copy1': pl + 'XComLevelActor_99',
                                            pl + 'XComLevelActor_7': pl + 'XComLevelActor_100'})
        self.assertEqual(m['relitComponents'], [pl + 'XComLevelActor_8.StaticMeshComponent_2', pl + 'XComLevelActor_9.StaticMeshComponent_4',
                                                pl + 'XComLevelActor_99.StaticMeshComponent_0'])
        self.assertEqual(m['asBuilt'], self.doc)
        on_disk = json.loads((self.output / VARIANT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual((on_disk['builtActors'], on_disk['relitComponents'], on_disk['asBuilt']['added']),
                         (m['builtActors'], m['relitComponents'], self.doc['added']))
        q = self.make('120000', quick=True).run()
        self.assertEqual(q['builtActors'], m['builtActors'])
        self.assertEqual(json.loads((self.output / VARIANT / 'manifest.json').read_bytes())['builtActors'], q['builtActors'])
        self.assertFalse({'relitComponents', 'asBuilt', 'modelLight'} & set(q))
        import build_light
        self.assertFalse(build_light.has_light(q))

    def test_the_manifest_names_every_module_of_the_compile(self):
        """The manifest's tools record names build.py first, then every module of tools/editor it imports, found from
        their imports: the compiler and the modules split off it (its tables, the edit families, the native edit, the
        piece lookup), game_files and the blank-stage check used by Bake preview, each with its SHA-256."""
        m = self.make().run()
        editor = Path(build.__file__).resolve().parent
        named = [k for k in m['tools'] if k.startswith('tools/editor/')]
        self.assertEqual(named[0], 'tools/editor/build.py')
        wanted = {'tools/editor/%s' % n for n in ('compiler.py', 'compiler_tables.py', 'native_edit.py', 'piece_lookup.py',
                                                 'game_files.py')}
        wanted |= {'tools/editor/%s' % p.name for p in editor.glob('*_edits.py')}
        self.assertLessEqual(wanted, set(named))
        self.assertIn('tools/editor/prefab_stage.py', named)  # borrowed skies must be on the blank stage
        self.assertIn('tools/bake/wall_debris.py', m['tools'])
        self.assertIn('tools/bake/wall_cap.py', m['tools'])
        for k in named:
            self.assertEqual(m['tools'][k], build.sha256(editor.parents[1] / k))

    def test_the_manifest_names_the_modules_of_the_tools_the_build_runs(self):
        """The manifest's tools record names the modules of tools/bake and tools/upk found from the imports of the
        tools the Build runs and of build.py itself (follow-ups 3.5: a hand list left out the shell, the copy tool's
        makers and the relight's own modules), each with its SHA-256; not a module none of them imports (the lab's
        deploy fixture)."""
        m = self.make().run()
        root = Path(build.__file__).resolve().parents[2]
        named = set(m['tools'])
        for module in ('shell', 'cover_blocks', 'buildings', 'native_spawns', 'frac_walls', 'shadowmaps', 'shadows',
                       'bounce', 'lightmap_encode', 'relight', 'native_copy', 'native_lights', 'light_factory',
                       'native_effects', 'native_sounds', 'native_flares', 'lightmap_writer', 'intro_copy',
                       'stream_copy', 'transplant', 'map_frame', 'inline_lighting'):
            self.assertIn('tools/bake/%s.py' % module, named)
        for module in ('decomp', 'upkinfo', 'package_grow', 'seed_map', 'seed_tiles'):
            self.assertIn('tools/upk/%s.py' % module, named)
        self.assertNotIn('tools/bake/deploy_fixture.py', named)
        for k in named:
            self.assertEqual(m['tools'][k], build.sha256(root / k))

    def test_an_intro_without_a_landing_for_the_map_is_streamed_as_it_is(self):
        self.landing = False
        m = self.make().run()
        self.assertEqual((m['intros'], m['replaceStreams']), ([], {}))
        self.assertNotIn('CookedPCConsole/%s.upk' % INTRO, m['files'])
        self.assertIn('StreamingMaps[0]=( MapName="CIN_DropshipIntros"', m['config']['maps'][0])

    def test_a_map_with_missions_that_land_differently_gets_an_intro_copy_for_each(self):
        bar = record('bar')
        terror = mapsini.set_field(bar.replace('CIN_DropshipIntros', 'CIN_FastropeIntros'), 'MissionType',
                                   'eMission_TerrorSite', quoted=False)
        cfg = self.lwr / 'XEW/XComGame/Config'
        (cfg / 'DefaultMaps.ini').write_bytes(('[XComGame.XComMapManager]\r\n%s\r\n%s\r\n' % (bar, terror)).encode('latin-1'))
        (self.lwr / 'XEW/XComGame/CookedPCConsole/CIN_FastropeIntros.upk').write_bytes(b'the fast-rope intros')
        m = self.make().run()
        fastrope = 'CIN_FastropeIntros_%s' % VARIANT
        self.assertEqual(m['replaceStreams'], {'CIN_DropshipIntros': INTRO, 'CIN_FastropeIntros': fastrope})
        self.assertEqual(len(self.tool('intro_copy.py')), 2)
        self.assertIn('CookedPCConsole/%s.upk' % fastrope, m['files'])
        self.assertEqual(m['config']['missions'], ['Abduction', 'Terror'])
        self.assertIn('DisplayName="%s (Beta/Functionality Complete Urban Bar, Terror) |0"' % VARIANT, m['config']['maps'][1])
        self.assertIn('MapName="%s"' % fastrope, m['config']['maps'][1])
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('one record for each mission URB_Bar serves (Abduction, Terror)', readme)
        self.assertTrue(all(line in readme for line in m['config']['maps']))

    def test_an_alien_base_gets_its_own_entrance_intro(self):
        # F-76: CIN_TP05A_EnteringAlienBase switches on the map's name, as the landings do; a variant streams its copy
        base = record('alienbase01')
        cfg = self.lwr / 'XEW/XComGame/Config'
        (cfg / 'DefaultMaps.ini').write_bytes(('[XComGame.XComMapManager]\r\n%s\r\n' % base.replace(
            'Name="AlienBase01"', 'Name="URB_Bar"')).encode('latin-1'))
        (self.lwr / 'XEW/XComGame/CookedPCConsole/CIN_TP05A_EnteringAlienBase.upk').write_bytes(b'the entrance')
        m = self.make().run()
        entrance = 'CIN_TP05A_EnteringAlienBase_%s' % VARIANT
        self.assertEqual(m['replaceStreams'], {'CIN_TP05A_EnteringAlienBase': entrance})
        self.assertEqual(m['intros'], [dict(stream='CIN_TP05A_EnteringAlienBase', copy=entrance)])
        intro, = self.tool('intro_copy.py')
        k = intro.index(str(build.INTRO_COPY))
        self.assertEqual((intro[k + 1], intro[k + 3:k + 5]),
                         (str(self.lwr / 'XEW/XComGame/CookedPCConsole/CIN_TP05A_EnteringAlienBase.upk'), ['URB_Bar', VARIANT]))
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % entrance)).read_bytes(),
                         b'intro copy of the entrance')
        line, = m['config']['maps']
        self.assertIn('StreamingMaps[0]=( MapName="%s"' % entrance, line)
        self.assertNotIn('MapName="CIN_TP05A_EnteringAlienBase"', line)
        self.assertIn('MissionType=eMission_AlienBase', line)
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('%s.upk is the intro (CIN_TP05A_EnteringAlienBase) with URB_Bar\'s scene' % entrance, readme)
        self.assertNotIn('Skyranger', readme)

    def test_copies_alone_build_no_patch_and_stream_none(self):
        self.spec['objects'] = [COPY]
        m = self.make().run()
        self.assertEqual([r for r in self.ran if r[0] == 'pwsh'], [])
        self.assertEqual(m['stages'][2]['stage'], 'patch')
        self.assertIn('skipped', m['stages'][2])
        cache = build.cache_name(VARIANT)
        self.assertEqual(sorted(m['files']), sorted('CookedPCConsole/%s' % n for n in ('%s.upk' % VARIANT, '%s.upk' % INTRO)))
        self.assertEqual(m['lightingInside']['cache'], cache)
        self.assertEqual((m['patch'], m['streams'], m['config']['streamSlots']), (None, [], [None]))
        self.assertEqual(m['config']['maps'][0].count('StreamingMaps['), record('bar').count('StreamingMaps['))
        light, = self.tool('native_copy.py')
        self.assertNotIn('--edit-spec', light)
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('(out of rotation; streams %s in place of CIN_DropshipIntros):' % INTRO, readme)
        self.assertNotIn(PATCH, readme)
        # no seed plan without a patch: native_copy.py seeds the copies' tiles itself
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), b'inside relit map 1 with lightmaps')

    def test_hides_alone_are_made_in_the_map_with_no_patch(self):
        self.spec['objects'] = [HIDE]
        m = self.make().run()
        self.assertEqual([r for r in self.ran if r[0] == 'pwsh'], [])
        light, = self.tool('native_copy.py')
        self.assertNotIn('--edit-spec', light)
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual((edit['copies'], edit['hides']), ([], [NATIVE_HIDE]))
        self.assertEqual((m['nativeCopies'], m['nativeHides'], m['streams']), (0, 1, []))
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertNotIn('its copies made as pieces of the map', readme)
        self.assertIn('the pieces it deletes or moves taken out', readme)

    def test_break_effects_on_originals_alone_still_run_the_native_writer(self):
        self.spec['objects'] = []
        self.spec['breakEffects'] = [dict(parent='XComDestructibleActor_4', kind='effect', target='Emitter_10')]
        self.make(udk=False).run()
        command, = self.tool('native_copy.py')
        edit = json.loads(Path(command[command.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual(edit['breakEffects'], self.spec['breakEffects'])
        self.assertFalse(edit['copies'])

    def test_groups_that_break_together_go_native_with_their_pieces_left_in_place(self):
        grouped = dict(COPY, breakGroups=[1], breakOriginals=[dict(name='XComDestructibleActor_61', group=1)],
                       classes=['XComDestructibleActor'])
        self.spec['objects'] = [grouped, HIDE]
        m = self.make().run()
        light, = self.tool('native_copy.py')
        copies = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual([c.get('breakGroup') for c in copies['copies']], [1])
        self.assertEqual(copies['breakOriginals'], [dict(name='XComDestructibleActor_61', group=1)])
        self.assertEqual(m['stages'][1]['nativeBreakGroups'], 1)
        spec = json.loads(Path(m['stages'][1]['spec']).read_text(encoding='utf-8'))
        self.assertEqual(spec['objects'], [])
        self.assertEqual(m['streams'], [])

    def test_a_plain_ew_install_builds_without_long_wars_files(self):
        # plain Enemy Within: no DefaultLZMutator.ini or DefaultMiniMods.ini, display names without LWR's " |0"
        cfg = self.lwr / 'XEW/XComGame/Config'
        (cfg / 'DefaultLZMutator.ini').unlink()
        (cfg / 'DefaultMiniMods.ini').unlink()
        plain = record('bar').replace(' |0"', '"')
        self.assertNotEqual(plain, record('bar'))
        (cfg / 'DefaultMaps.ini').write_bytes(('[XComGame.XComMapManager]\r\n%s\r\n' % plain).encode('latin-1'))
        self.spec['objects'] = [COPY]
        m = self.make(udk=False).run()
        self.assertEqual((m['config']['landingZones'], m['config']['miniMods']), (None, None))
        line, = m['config']['maps']
        self.assertRegex(line, r'DisplayName="%s \([^"|]*\)"' % VARIANT)
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertNotIn('DefaultLZMutator', readme)
        self.assertNotIn('DefaultMiniMods', readme)
        self.assertIn(line, readme)
        # the editor's version, and how to play it by hand: rotation on, the original's off
        self.assertEqual(m['editorVersion'], build.VERSION)
        self.assertIn('Built by the XCOM Map Workshop %s from project' % build.VERSION, readme)
        self.assertIn('set bInRotation=True on the records', readme)
        self.assertIn('the lines with Name="URB_Bar" in DefaultMaps.ini', readme)

    def test_without_udk_an_edit_made_in_the_map_builds(self):
        self.spec['objects'] = [COPY]
        m = self.make(udk=False).run()
        self.assertIn('skipped', m['stages'][2])
        self.assertEqual([r for r in self.ran if r[0] == 'pwsh'], [])

    def test_without_udk_an_edit_that_needs_a_patch_is_refused_saying_so(self):
        self.spec['objects'] = [DOOR]
        with self.assertRaisesRegex(build.BuildError, 'needs a patch cooked in UDK, and the udk setting is not set'):
            self.make(udk=False).run()
        self.assertEqual([r for r in self.ran if r[0] == 'pwsh'], [])

    def test_texels_changed_in_pieces_not_relit_reach_the_light_stage(self):
        """(review finding 15) The relight's record of texels its writes changed in the lightmaps of pieces it was not
        relighting reaches the light stage as a record of its own (count, largest change, the first pieces), by both
        command lines (native_copy.py --bake, and relight.py alone); a clean record adds nothing."""
        pieces = ['TheWorld.PersistentLevel.XComLevelActor_%d.StaticMeshComponent_0' % k for k in range(25)]
        self.other_changed = dict(textures=2, pieces=pieces, texels=37, largest=0.21)
        for stamp, objects, tool in (('110000', [COPY, DOOR, HIDE], 'native_copy.py'), ('111500', [DOOR], 'relight.py')):
            with self.subTest(tool=tool):
                self.ran.clear()
                self.spec['objects'] = objects
                m = self.make(stamp).run()
                self.assertTrue(any('--cache' in r for r in self.tool(tool)))
                other = next(s for s in m['stages'] if s['stage'] == 'light')['otherPiecesChanged']
                self.assertEqual({k: other[k] for k in ('texels', 'largest', 'count', 'textures')},
                                 dict(texels=37, largest=0.21, count=25, textures=2))
                self.assertEqual(other['pieces'], pieces[:build.OTHER_SHOWN])
        self.other_changed = dict(textures=0, pieces=[], texels=0, largest=0.0)
        m = self.make('112000').run()
        self.assertNotIn('otherPiecesChanged', next(s for s in m['stages'] if s['stage'] == 'light'))

    def test_the_copiers_copies_stay_in_the_patch(self):
        self.spec['objects'] = [DOOR]
        m = self.make().run()
        spec = json.loads(Path(m['stages'][1]['spec']).read_text(encoding='utf-8'))
        self.assertEqual(spec['objects'], [DOOR])
        self.assertEqual([r[4] for r in self.ran if r[0] == 'pwsh'], ['build', 'cook'])
        self.assertEqual(len(self.tool('relight.py')), 1)
        self.assertEqual(m['streams'], [PATCH])
        # output names plan 4: the relight alone reads a named copy of the map in the work folder (the cache's name
        # added to its table by a growing write), never the install's file, and the copy reads the install's caches
        light, = self.tool('relight.py')
        work = Path(m['work'])
        k = next(i for i, a in enumerate(light) if a.endswith('relight.py'))
        self.assertEqual(Path(light[k + 1]), work / 'named' / 'URB_Bar.upk')
        self.assertEqual(light[light.index('--cache') + 1], VARIANT + '_Lighting')
        self.assertEqual(self.named, [(str(self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar.upk'),
                                       str(work / 'named' / 'URB_Bar.upk'), VARIANT + '_Lighting')])
        self.assertEqual((work / 'named' / 'tfc-folder.txt').read_text(encoding='utf-8').strip(),
                         str((self.lwr / 'XEW/XComGame/CookedPCConsole').resolve()))
        self.assertEqual((self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar.upk').read_bytes(), BASE)
        self.assertEqual((m['cache'], m['lightingInside']['cache']), (None, VARIANT + '_Lighting'))
        self.assertNotIn('CookedPCConsole/%s_Lighting.tfc' % VARIANT, m['files'])

    def test_a_collectibles_copy_is_made_in_the_map(self):
        collectible = dict(COPY, labels=['XComCollectible_10_copy2'], classes=['XComCollectible'],
                           **{'from': ['XComCollectible_10']})
        self.spec['objects'] = [collectible]
        m = self.make().run()
        self.assertEqual((m['nativeCopies'], m['streams']), (1, []))

    def test_a_project_that_changes_nothing_is_refused(self):
        self.spec['objects'] = []
        with self.assertRaisesRegex(build.BuildError, 'changes nothing'):
            self.make().run()
        self.assertEqual(self.ran, [])

    def test_a_project_whose_only_change_is_its_missions_builds(self):
        """(review finding 39) The missions list and the map picture are changes like any other: a project that only
        narrows its missions, or only gives its map a picture (the LWR 3 map packs' use), builds the map unchanged
        with them, its lighting kept."""
        self.spec['objects'] = []
        self.doc['missions'] = [dict(record=0)]
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        m = self.make().run()
        self.assertTrue(m['lightingUnchanged'])
        self.assertEqual((m['config']['missionsFromProject'], m['config']['missions']), (True, ['Abduction']))
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), BASE)

    def test_loadout_area_alone_builds_a_variant_and_keeps_explicit_zero(self):
        self.spec['objects'] = []
        self.doc.update(schemaVersion=21, loadoutArea=0)
        self.project.write_bytes(json.dumps(self.doc).encode())
        with mock.patch.object(build.settings_module, 'game_kind', return_value='lwr'):
            m = self.make().run()
        self.assertEqual((m['config']['loadoutArea'], m['loadoutArea']), (0, 0))
        self.assertNotIn('identity', m['config'])
        self.assertTrue(mapsini.field(m['config']['maps'][0], 'DisplayName').endswith(' |0'))
        self.assertTrue(m['lightingUnchanged'])

    def test_a_project_whose_only_change_is_its_identity_builds(self):
        self.spec['objects'] = []
        policy = dict(mode='independent', title='North Quay')
        self.doc.update(schemaVersion=21, mapIdentity=policy)
        self.project.write_bytes(json.dumps(self.doc).encode())
        m = self.make().run()
        self.assertTrue(m['lightingUnchanged'])
        self.assertEqual(m['mapIdentity'], policy)
        self.assertEqual(m['source']['map'], 'URB_Bar')
        self.assertEqual(m['config']['identity']['family'], VARIANT)
        self.assertEqual(m['config']['miniMods'], [])
        line, = m['config']['maps']
        self.assertEqual(mapsini.field(line, 'MapFamily'), VARIANT)
        self.assertEqual(mapsini.field(line, 'DisplayName'), f'{VARIANT} (North Quay, Abduction) |0')
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / (VARIANT + '.upk')).read_bytes(), BASE)
        readme = (self.output / VARIANT / 'README.txt').read_text(encoding='latin-1')
        self.assertIn(line, readme)
        self.assertIn('Use Additional', readme)
        starter = build.readme(dict(m, blankBase=dict(version=2)))
        self.assertIn('Use Additional', starter)
        self.assertNotRegex(starter.lower(), 'experimental|unverified')
        self.assertNotIn('DefaultMiniMods', readme)
        self.assertNotIn('To play it instead of', readme)

    def test_new_map_uses_the_verified_generation_even_for_an_older_project(self):
        import new_map
        import starter_lighting
        recipe = dict(version=1, game='lwr', grid=[54, 45, 12], ground='flat', mission='Abduction',
                      inputs=dict(CB2_MP_Blank='a' * 64, URB_Bar='b' * 64))
        name = new_map.source_name(recipe)
        version = new_map.export.EXPORT_VERSION
        source = dict(self.doc['source'], map=name, package=name + '.upk', exporterVersion=version - 1)
        self.doc.update(schemaVersion=21, source=source, blankBase=recipe,
                        mapIdentity=dict(mode='independent'), missions=[dict(record=0)])
        self.project.write_bytes(json.dumps(self.doc).encode())
        root = Path(self.tmp.name) / name
        folder = root / f'{source["sha256"][:16]}-v{version}-map'
        folder.mkdir(parents=True)
        package = root / source['package']
        package.write_bytes(BASE)
        path = folder / 'scene.json'
        scene = dict(schemaVersion=1, name=name, scope='map', exporterVersion=version, source=source,
                     tileGrid=dict(dimensions=recipe['grid']), missions=[dict(kind='Abduction')])
        path.write_bytes(json.dumps(scene).encode())
        entry = dict(package=package, records=[record('bar').replace('URB_Bar', name)], exportPath=folder)
        job = self.make()
        # This fixture's BASE is a byte marker. The real lightmap reader is covered by test_shell.
        with mock.patch.object(new_map, 'ensure', return_value=entry) as ensure, \
                mock.patch.object(starter_lighting, 'separate', return_value=0) as separate, \
                mock.patch.object(compiler, 'find_export', side_effect=AssertionError('old pinned generation')):
            job.snapshot()
            separate.assert_called_once()
            self.assertNotEqual(separate.call_args.args[0], package)
            ensure.assert_called_once_with(job.lwr, job.imported, job.cache, recipe, source=source)
            self.assertIn('--new-map', job.copy_args())
            self.assertEqual((job.library, job.install_base, job.export, job.scene), (entry, package, path, scene))
            # A swap or loss between preparing and reading must stop the build, never fall back to an older scene.
            path.write_bytes(json.dumps(dict(scene, name='URB_Bar')).encode())
            with self.assertRaisesRegex(build.BuildError, 'no longer matches'):
                self.make().snapshot()
            path.unlink()
            with self.assertRaisesRegex(build.BuildError, 'could not be read'):
                self.make().snapshot()

    def test_new_map_source_without_a_recipe_cannot_be_built_as_a_regular_import(self):
        self.doc['source']['map'] = 'NMap_' + 'a' * 20
        self.project.write_bytes(json.dumps(self.doc).encode())
        with mock.patch.object(build.map_sources, 'library_entry', return_value=dict(generated=True)):
            with self.assertRaisesRegex(build.BuildError, 'missing its New map recipe'):
                self.make().snapshot()

    def test_a_project_whose_only_change_is_its_picture_builds(self):
        self.spec['objects'] = []
        digest = self.with_picture()
        m = self.make('111500').run()
        self.assertEqual((m['lightingUnchanged'], m['picture']['sha256']), (True, digest))
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         BASE + b' +picture ' + digest.encode())

    def test_the_missions_the_compiler_keeps_are_the_records_written(self):
        """(review finding 39) An entry of the missions list the compiler leaves out is not written either: the
        records are the report's `missions` (None: every record of the base map)."""
        self.doc['missions'] = [dict(record=5), dict(record=0)]
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        self.report['missions'] = [dict(record=0)]
        self.assertEqual(self.make().run()['config']['missions'], ['Abduction'])
        self.report['missions'] = None          # none of its entries could be written: every record
        m = self.make('111500').run()
        self.assertNotIn('missionsFromProject', m['config'])

    def test_an_added_kind_streams_none_of_a_level_of_its_template_that_only_speaks(self):
        """The fixes batch plan, C1: a map whose one record is a raid's that streams a level of voice lines alone (as
        EXALT HQ's): an added abduction's record leaves the level out, the kept raid's streams it, the manifest and the
        readme say so. Which levels only speak is the talk rule's (kismet_talk; Build.talk_plan, stubbed here)."""
        raid = mapsini.set_field(mapsini.add_stream(record('bar'), 'URB_Bar_Talk')[0], 'MissionType', 'eMission_ExaltRaid', quoted=False)
        (self.lwr / 'XEW/XComGame/Config/DefaultMaps.ini').write_bytes(('[XComGame.XComMapManager]\r\n%s\r\n' % raid).encode('latin-1'))
        self.doc['missions'] = self.report['missions'] = [dict(record=0), dict(kind='Abduction')]
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        plans = dict(URB_Bar_Talk=dict(talkOnly=True), patch_bar=dict(talkOnly=True))     # (a patch level is never left out)
        with mock.patch.object(build.Build, 'talk_plan', lambda b: plans):
            m = self.make().run()
        kept, added = m['config']['maps']
        self.assertEqual(m['config']['leftOutStreams'], ['URB_Bar_Talk'])
        self.assertIn('MapName="URB_Bar_Talk"', kept)
        self.assertNotIn('URB_Bar_Talk', added)
        self.assertIn('MapName="patch_bar"', added)
        self.assertIn('records: the added missions stream none of URB_Bar_Talk, which holds nothing the battle needs', self.said)
        self.assertIn('the added missions stream none of URB_Bar_Talk', (self.output / VARIANT / 'README.txt').read_text(encoding='utf-8'))
        # a level the rule finds more in, or the levels unread (the install's stand-ins here): every record as before
        m = self.make('111500').run()
        self.assertNotIn('leftOutStreams', m['config'])
        self.assertTrue(any(line.startswith('warning: the map\'s script could not be read') for line in self.said), self.said)
        self.assertIn('URB_Bar_Talk', m['config']['maps'][1])

    def test_a_map_size_the_compiler_left_out_is_not_read(self):
        """(review finding 39) The compiler leaves out a size it can't build (record `stage`) and the rest builds: the
        shell stage then reads nothing of `stage`, and the map keeps its own size."""
        sys.path.insert(0, str(Path(build.__file__).resolve().parents[1] / 'bake'))
        import package
        import shell
        self.doc['stage'] = dict(grid=[20, 10], lines=True)
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        with mock.patch.object(package, 'Package', lambda path: None), \
                mock.patch.object(shell, 'needs', lambda p, building=False: []):
            # the same size, kept: the shell stage runs on it
            self.make().run()
            self.assertEqual(len(self.tool('shell.py')), 1)
            self.ran.clear()
            self.report['leftOut'] = [dict(code='stage-grid', message='the size is left out', record='stage')]
            m = self.make('111500').run()
        self.assertEqual(self.tool('shell.py'), [])
        self.assertNotIn('shell', m)
        self.assertEqual(m['leftOut'], [dict(actor='', code='stage-grid', message='the size is left out')])

    def test_a_picture_that_cannot_be_written_is_a_note_and_the_bake_is_kept(self):
        """(review finding 39) A picture the writer fails on no longer fails the build after its whole bake: it is a
        note, and the map is built without a picture of its own."""
        self.with_picture()

        def broken(src, dst, png):
            raise ValueError('not a picture the writer can read')
        b = self.make()
        b.picture_tool = broken
        m = b.run()
        self.assertNotIn('picture', m)
        self.assertIn('could not be written', m['pictureNote'])
        self.assertIn('not a picture the writer can read', m['pictureNote'])
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         b'inside relit map 1 seeded with lightmaps')

    def test_patchtool_works_in_the_builds_folder_by_default(self):
        import datetime
        b = build.Build(build.BuildInputs(self.project, self.tmp.name, self.output, self.lwr, self.udk,
                                          now=datetime.datetime(2026, 11, 7), run=self.run_tool, seed=self.seed,
                                          echo=lambda *_: None))
        self.assertEqual(b.patch_work, self.output / '.work' / 'patchtool')

    def test_a_project_with_a_map_picture_builds_it_into_the_map(self):
        digest = self.with_picture()
        m = self.make().run()
        pkg = self.output / VARIANT
        self.assertEqual(m['picture'], dict(sha256=digest, format='DXT1'))
        self.assertNotIn('pictureNote', m)
        # written after the seeds, into the package's map, from the project's kept file; the lightmaps go in last
        self.assertEqual([s['stage'] for s in m['stages']], ['snapshot', 'compile', 'patch', 'light', 'seeds', 'picture', 'inside',
                                                            'compress'])
        self.assertEqual(m['stages'][-3], dict(m['stages'][-3], written=True, export=7, how='added', sha256=digest, format='DXT1'))
        built = pkg / 'CookedPCConsole' / ('%s.upk' % VARIANT)
        self.assertEqual(built.read_bytes(), b'inside relit map 1 seeded +picture ' + digest.encode() + b' with lightmaps')
        (src, dst, png), = self.pictured
        self.assertEqual(Path(png), self.project.parent / '.workshop' / PICTURE_PROJECT / 'picture.png')
        self.assertTrue(src.endswith('%s.upk' % VARIANT) and 'package' in src and 'pictured' in dst)
        self.assertFalse(Path(dst).exists())            # moved into the package
        # the manifest's hash is the map's with its picture, and the tool is named
        self.assertEqual(m['files']['CookedPCConsole/%s.upk' % VARIANT], build.sha256(built))
        self.assertIn('tools/bake/map_frame.py', m['tools'])
        readme = (pkg / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('%s.upk holds the project\'s map picture (MapPicture, 512 x 256, DXT1)' % VARIANT, readme)
        self.assertEqual(json.loads((pkg / 'manifest.json').read_text(encoding='utf-8'))['picture'], m['picture'])
        # a quick build has it too
        q = self.make('111000', quick=True).run()
        self.assertEqual((q['picture'], q['stages'][-2]['stage']), (dict(sha256=digest, format='DXT1'), 'picture'))
        self.assertTrue(built.read_bytes().endswith(b' +picture ' + digest.encode()))

    def test_a_map_held_a_moment_by_another_program_is_still_put_in_place(self):
        # the map with its picture and the map with its lightmaps inside are put in place through atomic_files.replace,
        # which tries again while Windows refuses (a virus scanner or an indexer holding the map a moment, KB-10)
        digest = self.with_picture()
        real, refused = os.replace, collections.Counter()

        def replace(src, dst, *args, **kwargs):
            stage = Path(src).parent.name
            if stage in ('pictured', 'inside') and refused[stage] < 2:
                refused[stage] += 1
                raise PermissionError(13, 'The process cannot access the file because it is being used by another process', str(dst))
            return real(src, dst, *args, **kwargs)
        with mock.patch('os.replace', replace):
            m = self.make().run()
        self.assertEqual(dict(refused), dict(pictured=2, inside=2))
        built = self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)
        self.assertEqual(built.read_bytes(), b'inside relit map 1 seeded +picture ' + digest.encode() + b' with lightmaps')
        self.assertEqual((m['picture'], m['lightingInside']['cache']), (dict(sha256=digest, format='DXT1'), VARIANT + '_Lighting'))
        self.assertEqual(m['files']['CookedPCConsole/%s.upk' % VARIANT], build.sha256(built))

    def test_compact_and_paint_choices_are_independent_and_recorded(self):
        self.packed = True
        builder = self.make()
        manifest = builder.run()
        self.assertEqual(manifest['packageOptions'], dict(compact=True, paint256=True))
        self.assertIn('--paint-256', builder.copy_args())
        report = manifest['compressed']
        self.assertEqual(report['savedBytes'], 6)
        self.assertEqual(sum(p['bytes'] for p in report['packages']), report['after'])
        self.assertEqual(len(report['packages']), 3)
        detailed = self.make('111500', paint256=False)
        self.assertEqual(detailed.run()['packageOptions'], dict(compact=True))
        self.assertNotIn('--paint-256', detailed.copy_args())
        self.assertEqual(self.make(quick=True).package_options, dict(compact=True))
        self.assertEqual(self.make(quick=True, compact=False).package_options, {})
        self.assertEqual(self.make(quick=True, paint256=True).package_options, dict(compact=True, paint256=True))
        self.assertEqual(self.make(compact=False).package_options, dict(paint256=True))
        self.assertEqual(self.make(compress=False).package_options, dict(paint256=True))
        with self.assertRaises(build.BuildError):
            self.make(compact=True, compress=False)

    def test_the_command_selects_the_same_compression_as_a_direct_build(self):
        args = [str(self.project), '--pinned', '--game', str(self.lwr), '--cache', self.tmp.name,
                '--output', str(self.output)]
        for flags, expected in [([], dict(compact=True, paint256=True)), (['--quick'], dict(compact=True)),
                                (['--no-compress'], dict(paint256=True)),
                                (['--quick', '--compact'], dict(compact=True)),
                                (['--quick', '--paint-256'], dict(compact=True, paint256=True)),
                                (['--quick', '--no-compact'], {}),
                                (['--no-compact'], dict(paint256=True)),
                                (['--no-paint-256'], dict(compact=True)),
                                (['--no-compact', '--no-paint-256'], {})]:
            with self.subTest(flags=flags), mock.patch.object(build.Build, 'run', autospec=True) as run:
                self.assertEqual(build.main(args + flags), 0)
                builder = run.call_args.args[0]
                self.assertEqual(builder.package_options, expected)
                self.assertEqual(builder.compress_packages, '--no-compress' not in flags)
        for pair in [('--compact', '--no-compact'), ('--compact', '--no-compress'), ('--paint-256', '--no-paint-256')]:
            with self.assertRaises(SystemExit), mock.patch.object(sys, 'stderr'):
                build.main([*args, *pair])

    def test_every_package_is_compressed_last_and_hashed_as_compressed(self):
        """The compressed builds plan, S3 (F-266): the last stage compresses every package of the folder (the map, its
        intro copy, the cooked patch), after the lightmaps go inside the map and the copies are made; the manifest's
        hashes are of the compressed files, and it says what the pass did, as the log does."""
        self.packed = True
        m = self.make(compact=False).run()
        cooked = self.output / VARIANT / 'CookedPCConsole'
        names = sorted(p.name for p in cooked.iterdir())
        self.assertEqual(sorted(self.compressed_calls), names)
        self.assertEqual(names, sorted(['%s.upk' % VARIANT, '%s.upk' % PATCH, '%s.upk' % INTRO]))
        for p in cooked.iterdir():
            self.assertTrue(p.read_bytes().startswith(b'packed '), p.name)
            self.assertEqual(m['files']['CookedPCConsole/%s' % p.name], build.sha256(p))
        self.assertEqual((cooked / ('%s.upk' % VARIANT)).read_bytes(), b'packed inside relit map 1 seeded with lightmaps')
        stage = m['stages'][-1]
        self.assertEqual(stage['stage'], 'compress')
        # (the stand-in says each file shrinks by a tenth in a quarter of a second)
        sizes = [len(p.read_bytes()) - len(b'packed ') for p in cooked.iterdir()]
        want = dict(files=3, before=sum(sizes), after=sum(s * 9 // 10 for s in sizes), seconds=0.8, unread=15,
                    texels=dict(textures=2, whole={'no record reads it': 1}, bytes=8))
        self.assertEqual(m['compressed'], want)
        self.assertEqual({k: stage[k] for k in ('files', 'before', 'after', 'unread', 'texels')},
                         {k: want[k] for k in ('files', 'before', 'after', 'unread', 'texels')})
        self.assertIn('compressed: %.1f MB to %.1f MB in 0.8 s (0.0 MB nothing reads set to zero, lighting texels no '
                      'record reads among them in 2 textures)' % (want['before'] / 1e6, want['after'] / 1e6), self.said)
        # (S7) the texels planned on the map, after its lightmaps went inside it, and written by the map's pass alone
        self.assertEqual(self.texel_calls, ['%s.upk' % VARIANT])
        self.assertEqual(self.texels_given, {'%s.upk' % VARIANT: [(100, b'\0' * 8)], '%s.upk' % PATCH: [],
                                             '%s.upk' % INTRO: []})
        self.assertIn('running: compressing the packages', self.said)       # the server's build step says so meanwhile
        self.assertFalse(any(line.startswith('note: the bytes nothing reads') for line in self.said))
        on_disk = json.loads((self.output / VARIANT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(on_disk['compressed'], m['compressed'])
        self.assertIn('tools/upk/package_edit.py', m['tools'])
        # a quick build too; a package whose unread bytes could not be read is said so, and builds
        self.compressed_calls.clear()
        self.pack_note = 'its tables could not be read (an export at 9 lies outside the package\'s data)'
        self.texel_calls.clear()
        q = self.make('111000', quick=True).run()
        self.assertEqual((q['stages'][-1]['stage'], q['compressed']['files']), ('compress', 3))
        self.assertEqual(len(self.compressed_calls), 3)
        self.assertIn('note: the bytes nothing reads in %s.upk were left as they are: %s' % (VARIANT, self.pack_note), self.said)
        # a quick build holds no lightmaps of its own: no texels are planned
        self.assertEqual((self.texel_calls, 'texels' in q['compressed']), ([], False))
        # a map whose texels can't be read is compressed with them as they are, and says why
        self.texels_fail = 'a component cut short'
        f = self.make('112000').run()
        self.assertNotIn('texels', f['compressed'])
        self.assertIn('note: the lighting texels no record reads were left as they are (a component cut short)', self.said)

    def test_no_compress_leaves_the_packages_as_they_are(self):
        """build.py --no-compress (BuildInputs.compress False): no compress stage, no record, the files as written."""
        self.packed = True
        m = self.make(compress=False).run()
        self.assertEqual(self.compressed_calls, [])
        self.assertNotIn('compressed', m)
        self.assertNotIn('compress', [s['stage'] for s in m['stages']])
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         b'inside relit map 1 seeded with lightmaps')
        self.assertFalse(any(line.startswith('compressed:') for line in self.said))
        # the command line's switch
        with mock.patch.object(build, 'Build') as made, mock.patch.object(build.settings_module, 'load_settings',
                                                                         return_value=dict(projects=None, cache='c', output='o', udk=None, game=None)):
            build.main([str(self.project), '--game', str(self.lwr), '--no-compress', '--check-game', str(self.lwr)])
            build.main([str(self.project), '--game', str(self.lwr), '--check-game', str(self.lwr)])
        self.assertEqual([c.args[0].compress for c in made.call_args_list], [False, True])

    def test_a_package_that_cannot_be_compressed_fails_the_build(self):
        """A failure of the pass fails the build with its reason (it would be a round trip that does not match, a
        fault in the compressor): no uncompressed map is shipped quietly, and the last package stays as it was."""
        self.make().run()
        last = (self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes()
        self.pack_fails = 'the block at 4493 does not decode to its bytes after compression'
        with self.assertRaisesRegex(build.BuildError, r'\.upk could not be compressed \(the block at 4493 does not decode'):
            self.make('111500').run()
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), last)

    def test_a_real_package_compressed_decodes_as_the_uncompressed_build(self):
        """With the real pass (package_edit.compress_package): a build of a package as the tools write it (literal LZO
        blocks) is smaller with the pass and decodes to the same bytes as the build without it, file for file; the
        manifest's hash is the compressed file's."""
        import decomp
        import upkinfo
        self.spec['objects'] = [COPY]       # no patch
        self.landing = False                # no intro copy: the package holds the map alone
        self.lit_package = editor_fixtures.literal_package()
        self.seed = lambda src, dst, plan: Path(dst).write_bytes(Path(src).read_bytes()) and 'copied'
        self.inline_map = lambda src, dst, cache, tfc: (Path(dst).parent.mkdir(parents=True, exist_ok=True),
                                                        Path(dst).write_bytes(Path(src).read_bytes()),
                                                        dict(cache=cache, textures=0, mips=0, bytes=0))[2]
        build.inline_map = self.inline_map
        built = self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)
        plain = self.make(compress=False).run()
        uncompressed = built.read_bytes()
        self.assertEqual(uncompressed, self.lit_package)
        with mock.patch.object(build, 'compress_package', COMPRESS), mock.patch.object(build, 'unread_texels', TEXELS):
            m = self.make('111500').run()
        packed = built.read_bytes()
        self.assertLess(len(packed), len(uncompressed) // 4)
        self.assertEqual(m['files']['CookedPCConsole/%s.upk' % VARIANT], build.sha256(built))
        self.assertNotEqual(m['files'], plain['files'])
        self.assertEqual(m['compressed'], dict(m['compressed'], files=1, before=len(uncompressed), after=len(packed)))
        # (from the first chunk on: the bytes before it hold the summary, whose chunk table has the chunks' new places)
        lo = upkinfo.summary(packed)['chunks'][0][0]
        self.assertEqual(decomp._decode(packed, upkinfo.summary(packed))[lo:],
                         decomp._decode(uncompressed, upkinfo.summary(uncompressed))[lo:])
        self.assertEqual(m['compressed']['unread'], 0)      # the made-up package is its tables and exports alone
        # (S5) an old copy nothing reads after its last export, as a stage that writes an object again leaves one:
        # zero after the pass, every export and table as it was
        import package_edit
        self.lit_package = package_edit.compressed_layout(editor_fixtures.compressible_package() + b'old copy' * 5000)
        with mock.patch.object(build, 'compress_package', COMPRESS), mock.patch.object(build, 'unread_texels', TEXELS):
            m = self.make('112000').run()
        image, h = decomp.decompress_pkg(str(built))
        before = decomp._decode(self.lit_package, upkinfo.summary(self.lit_package))
        self.assertEqual(image[-40000:], bytes(40000))
        self.assertEqual(image[lo:-40000], before[lo:-40000])
        self.assertEqual(m['compressed']['unread'], 40000)
        self.assertIn('0.0 MB nothing reads set to zero, lighting texels no record reads among them in 0 textures', ' '.join(self.said))

    def test_a_snapshots_build_takes_the_picture_captured_beside_it(self):
        """(review finding 12) A build of the server's snapshot (--saved-file) takes the picture captured beside it
        (project.picture.png) and nothing else: a picture chosen since, kept with the project, is not this build's. The
        manifest names the bytes it read."""
        import pictures
        digest = self.with_picture()
        attempt = Path(self.tmp.name) / 'attempt'
        attempt.mkdir()
        snapshot = attempt / 'project.json'
        snapshot.write_bytes(self.project.read_bytes())
        kept = self.project.parent / '.workshop' / PICTURE_PROJECT / 'picture.png'
        pictures.beside(snapshot).write_bytes(kept.read_bytes())
        self.with_picture(colour=(200, 10, 10))         # chosen since: the store's now, not the snapshot's

        def make(stamp):
            import datetime
            return build.Build(build.BuildInputs(
                snapshot, self.tmp.name, self.output, self.lwr, self.udk, patch_work=self.work,
                now=datetime.datetime(2026, 11, 7, 11, int(stamp), 0), run=self.run_tool, seed=self.seed,
                echo=self.said.append, named=self.name_copy, picture=self.picture_copy,
                projects=self.project.parent, saved_file=self.project))
        m = make('0').run()
        (_, _, png), = self.pictured
        self.assertEqual(Path(png), pictures.beside(snapshot))
        self.assertEqual(m['picture']['sha256'], digest)
        self.assertEqual((m['project']['sha256'], m['project']['file']),
                         (hashlib.sha256(snapshot.read_bytes()).hexdigest(), str(self.project)))
        # with no copy beside it, the build says the picture is missing (the store's is another)
        pictures.beside(snapshot).unlink()
        m = make('5').run()
        self.assertNotIn('picture', m)
        self.assertIn('not on this computer', m['pictureNote'])

    def test_a_project_without_a_map_picture_builds_none(self):
        m = self.make().run()
        self.assertNotIn('picture', m)
        self.assertNotIn('pictureNote', m)
        self.assertNotIn('picture', [s['stage'] for s in m['stages']])
        self.assertFalse(getattr(self, 'pictured', None))
        self.assertNotIn('map picture', (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1'))
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         b'inside relit map 1 seeded with lightmaps')

    def test_a_picture_whose_file_is_missing_is_a_note_and_the_map_builds_without_it(self):
        digest = self.with_picture(keep=False)
        m = self.make().run()
        self.assertNotIn('picture', m)
        self.assertIn('not on this computer', m['pictureNote'])
        self.assertIn(digest[:12], m['pictureNote'])
        picture, = [s for s in m['stages'] if s['stage'] == 'picture']
        self.assertFalse(picture['written'])
        self.assertFalse(getattr(self, 'pictured', None))
        self.assertTrue(any(line.startswith('note: ') and 'map picture' in line for line in self.said))
        self.assertFalse(any(line.startswith('warning: ') for line in self.said))
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         b'inside relit map 1 seeded with lightmaps')
        self.assertIn('No map picture: the project names a map picture whose file is not on this computer',
                      (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1'))
        # a malformed record is the same: a note, never a refusal
        self.doc['picture'] = dict(sha256='nope')
        self.project.write_text(json.dumps(self.doc), encoding='utf-8')
        m = self.make('111000').run()
        self.assertIn('malformed', m['pictureNote'])

    def test_a_changed_picture_is_an_ordinary_rebuild(self):
        first = self.with_picture()
        self.make().run()
        second = self.with_picture(colour=(200, 10, 10))
        self.assertNotEqual(first, second)
        m = self.make('111500').run()
        self.assertEqual(m['picture']['sha256'], second)
        self.assertEqual(len(self.tool('native_copy.py')), 2)       # the edit made and lit again, no shortcut
        self.assertIn(b'+picture ' + second.encode(), (self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes())

    def test_the_picture_s_own_writer_adds_the_texture_to_a_real_map(self):
        sys.path.insert(0, str(HERE.parents[1] / 'lab'))
        sys.path.insert(0, str(HERE.parents[1] / 'bake'))
        import labpaths
        import map_frame
        stream, why = labpaths.test_file('XCOM_TRUCKSTOP_STREAM_UPK', labpaths.lwr_cooked('URB_TruckStop_Stream.upk'),
                                         'URB_TruckStop_Stream.upk')
        if not (stream and stream.exists()):
            self.skipTest(why)
        self.with_picture()
        png = self.project.parent / '.workshop' / PICTURE_PROJECT / 'picture.png'
        out = Path(self.tmp.name) / 'pictured.upk'
        report = build.Build._picture(stream, out, png)
        self.assertEqual(report['how'], 'added')

        def read_picture(path):     # the map package's own picture's DXT1 pixels, or None
            found = map_frame.locate(Package(path))
            return found['pixels'] if found else None
        from package import Package
        self.assertEqual(read_picture(out), map_frame.encode_file(png))
        self.assertIsNone(read_picture(stream))

    def test_a_rebuild_replaces_the_package(self):
        self.make('110000').run()
        (self.output / ('%s.zip' % VARIANT)).write_bytes(b'an earlier version\'s zip of the folder')
        self.relit = 2
        m = self.make('111500').run()
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         b'inside relit map 2 seeded with lightmaps')
        self.assertEqual(json.loads((self.output / VARIANT / 'manifest.json').read_text())['buildId'], m['buildId'])
        self.assertEqual([p.name for p in self.output.iterdir() if not p.name.startswith('.')], [VARIANT])

    def foreign_build(self, name=VARIANT, project='1111-other', files=()):
        """A folder in the builds folder: another project's build (its manifest names `project`), or with project
        None a folder with no manifest."""
        folder = self.output / name
        (folder / 'CookedPCConsole').mkdir(parents=True)
        (folder / 'CookedPCConsole' / 'kept.upk').write_bytes(b'theirs')
        if project:
            (folder / 'manifest.json').write_text(json.dumps(dict(
                schema=build.SCHEMA, schemaVersion=1, variant=name, project=dict(id=project, name='Someone else'),
                files={'CookedPCConsole/%s' % f: 'x' for f in files})), encoding='utf-8')
        return folder

    def test_a_build_never_replaces_a_folder_that_is_not_its_projects(self):
        """Output names plan 3.4: the builds folder's package of the variant's name is replaced only when its manifest
        names this project; a folder with no manifest, a malformed one, another project's or one named in another
        case is refused before anything is built, and stays as it was."""
        for name, project in ((VARIANT, None), (VARIANT, '1111-other'), (VARIANT.lower(), '1111-other'), (VARIANT, '')):
            with self.subTest(name=name, project=project):
                folder = self.foreign_build(name, project)
                if project == '':
                    (folder / 'manifest.json').write_text('{not json', encoding='utf-8')
                before = {p.relative_to(folder): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
                self.ran = []
                with self.assertRaisesRegex(build.BuildError, 'is (the build of another project|no build of this project)'):
                    self.make().run()
                self.assertEqual(self.ran, [])      # refused before any tool ran
                self.assertEqual({p.relative_to(folder): p.read_bytes() for p in folder.rglob('*') if p.is_file()}, before)
                import shutil
                shutil.rmtree(folder)
        # the command line refuses the same
        self.foreign_build(VARIANT, '1111-other')
        with mock.patch.object(build.settings_module, 'load_settings', return_value=dict(
                game=self.lwr, udk=None, cache=self.tmp.name, output=self.output, projects=self.project.parent, install=None)), \
                mock.patch.object(build.settings_module, 'resolve_game', return_value=(self.lwr, None)), \
                mock.patch('builtins.print') as said:
            self.assertEqual(build.main([str(self.project)]), 1)
        self.assertIn('the build of another project', said.call_args_list[-1].args[0])

    def test_the_names_a_build_writes_must_be_free_for_its_project(self):
        """Output names plan 3.4: every name the build may write (the map, its patch, its intro and stream copies) is
        checked against other projects, other builds and the game install before the costly stages, and again as the
        package goes in."""
        self.spec['objects'] = [COPY, HIDE]
        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        cases = [
            ('another build lists the intro copy', lambda: self.foreign_build('Other_Variant', files=['%s.upk' % INTRO])),
            ('the install has the intro copy', lambda: (cooked / ('%s.upk' % INTRO)).write_bytes(b'by hand')),
            ('another project has the same names', lambda: (self.project.parent / 'copy.json').write_text(
                json.dumps(dict(self.doc, id='2222-copy', name='A copy')), encoding='utf-8')),
        ]
        for what, make in cases:
            with self.subTest(what):
                make()
                self.ran = []
                with self.assertRaisesRegex(build.BuildError, 'the build would write names that are taken'):
                    self.make().run()
                self.assertFalse(self.tool('native_copy.py'))
                self.assertFalse((self.output / VARIANT).exists())
                import shutil
                for p in [self.output / 'Other_Variant', cooked / ('%s.upk' % INTRO), self.project.parent / 'copy.json']:
                    shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
        # a build's texture cache never leaves its work folder (its lightmaps go inside the map): a file of the cache's
        # name doesn't stop it
        (cooked / ('%s_Lighting.tfc' % VARIANT)).write_bytes(b'x')
        self.make().run()
        self.assertTrue((self.output / VARIANT / 'manifest.json').is_file())
        # what the editor installed for this project (its ledger says whose) is its own
        (cooked / ('%s_Lighting.tfc' % VARIANT)).unlink()
        import installs
        (cooked / ('%s.upk' % VARIANT)).write_bytes(b'installed earlier')
        installs.write_ledger(self.lwr, dict(playFiles={'%s.upk' % VARIANT: 'h'}, owners={'%s.upk' % VARIANT: self.doc['id']}))
        self.make('111500').run()
        installs.write_ledger(self.lwr, dict(playFiles={'%s.upk' % VARIANT: 'h'}, owners={'%s.upk' % VARIANT: 'someone'}))
        with self.assertRaisesRegex(build.BuildError, 'installed by the editor'):
            self.make('112000').run()
        # a ledger from before owners were noted: left to the install step
        installs.write_ledger(self.lwr, dict(playFiles={'%s.upk' % VARIANT: 'h'}))
        self.make('112500').run()

    def test_the_patch_name_counts_only_when_the_build_makes_a_patch(self):
        """A file of the patch's name in the install (an earlier test's, put there by the lab's patchtool) stops a
        build whose edit needs a patch, and not one made in the map alone, which never writes it."""
        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        (cooked / ('%s.upk' % PATCH)).write_bytes(b'an earlier patchtool test of the project')
        self.spec['objects'] = [DOOR]
        with self.assertRaisesRegex(build.BuildError, 'the build would write names that are taken: %s ' % PATCH):
            self.make().run()
        self.spec['objects'] = [COPY]
        m = self.make('111500').run()
        self.assertIsNone(m['patch'])
        self.assertNotIn('CookedPCConsole/%s.upk' % PATCH, m['files'])

    def test_a_snapshot_build_checks_names_against_the_projects_folder_and_names_its_attempt(self):
        """Build queue plan, 9.1 and 9.2: a build of a private snapshot (the queue's) is told the projects folder, so
        other projects' names still stop it; its attempt goes into its id, its work folder and its manifest, with the
        project's own file."""
        self.spec['objects'] = [COPY, HIDE]
        private = Path(self.tmp.name) / 'queue-attempts' / 'a1' / 'project.json'
        private.parent.mkdir(parents=True)
        private.write_text(json.dumps(self.doc), encoding='utf-8')
        (self.project.parent / 'copy.json').write_text(json.dumps(dict(self.doc, id='2222-copy', name='A copy')), encoding='utf-8')
        attempt = '0f8b1234-1d2a-4b6c-8e9f-123456789abc'
        import datetime

        def snapshot_build(projects):
            return build.Build(build.BuildInputs(
                private, self.tmp.name, self.output, self.lwr, self.udk, patch_work=self.work,
                now=datetime.datetime(2026, 11, 7, 11, 0, 0), run=self.run_tool, seed=self.seed,
                echo=lambda *_: None, named=self.name_copy, projects=projects, attempt=attempt,
                saved_file=self.project))
        # without the projects folder the snapshot's own folder is all it sees: the other project's names go unseen
        with self.assertRaisesRegex(build.BuildError, 'the build would write names that are taken'):
            snapshot_build(self.project.parent).run()
        (self.project.parent / 'copy.json').unlink()
        m = snapshot_build(self.project.parent).run()
        self.assertEqual((m['attempt'], m['buildId']), (attempt, '%s-20261107-110000-0f8b1234' % VARIANT))
        self.assertEqual(m['project']['file'], str(self.project))
        self.assertTrue((self.output / '.work' / m['buildId'] / 'logs').is_dir())
        self.assertEqual(json.loads((self.output / VARIANT / 'manifest.json').read_text())['attempt'], attempt)

    TEST_ID, TEST_NAME = '01234567-89ab-4cde-8f01-23456789abcd', '0123456789ab'   # a prefab test's id, its folder's name

    def prefab_test(self, depth, quick=True):
        """A prefab test's Build as prefab_tests.py starts it: the test's project in its own folder
        (<builds>/.prefab-tests/<name>/project.json, carrying prefabTest), the package into its artifacts folder; the
        builds folder padded to `depth` characters. (builds, the test's folder, the Build)."""
        import datetime
        root = Path(self.tmp.name)
        builds = Path(str(root / 'b') + 'x' * (depth - len(str(root / 'b'))))
        folder = builds / '.prefab-tests' / self.TEST_NAME
        (folder / 'artifacts').mkdir(parents=True)
        doc = dict(self.doc, id=self.TEST_ID, prefabTest=dict(id=self.TEST_ID, snapshotHash='0' * 64),
                   output=dict(shipAs='pt_' + self.TEST_NAME, patch='pp_' + self.TEST_NAME))
        (folder / 'project.json').write_text(json.dumps(doc), encoding='utf-8')
        self.spec['objects'] = [COPY, HIDE]       # (a test makes no patch)
        return builds, folder, build.Build(build.BuildInputs(
            folder / 'project.json', self.tmp.name, folder / 'artifacts', self.lwr, self.udk, patch_work=self.work,
            now=datetime.datetime(2026, 11, 7, 11, 0, 0), run=self.run_tool, seed=self.seed, echo=self.said.append,
            quick=quick, named=self.name_copy, picture=self.picture_copy))

    def test_a_prefab_tests_build_works_in_the_tests_folder_and_fits_a_deep_builds_folder(self):
        """KB-12: a prefab test's Build worked in <artifacts>/.work/<Variant>-<stamp> under the test's folder, which
        with a long builds folder passed Windows' 260 characters (the package's intro copy in the work folder, here
        140 characters past the builds folder). It works in the test's own folder, `w`: the deepest file it writes
        is 108 characters past the builds folder (the package's intro copy in place), and the Build passes under a
        builds folder of 140 characters, where the old layout's deepest would be 280."""
        builds, folder, b = self.prefab_test(140)
        variant = 'pt_' + self.TEST_NAME
        old = (folder / 'artifacts' / '.work' / ('%s-20261107-110000' % variant) / 'package' / 'CookedPCConsole'
               / ('CIN_DropshipIntros_%s.upk' % variant))
        self.assertGreater(len(str(old)), 259)
        m = b.run()
        self.assertEqual(m['work'], str(folder / 'w'))
        self.assertTrue((folder / 'w' / 'logs').is_dir())
        self.assertEqual([p.name for p in (folder / 'artifacts' / '.work').glob('%s-*' % variant)], [])
        deepest = max(len(str(p)) - len(str(builds)) for p in builds.rglob('*'))
        self.assertEqual(deepest, 108)
        self.assertLessEqual(len(str(builds)) + deepest, 259)
        self.assertEqual(sorted(m['files']), ['CookedPCConsole/CIN_DropshipIntros_%s.upk' % variant,
                                              'CookedPCConsole/%s.upk' % variant])

    def test_a_build_whose_files_would_pass_windows_path_limit_stops_before_its_first_stage(self):
        """KB-12, decision D4: where long paths are off, a build whose deepest file would pass Windows' 259
        characters stops before the snapshot stage with the code path-too-long, saying by how many characters and that
        the builds folder should be on a shorter path; nothing is run or made. Here a prefab test under a builds folder
        of 160 characters (its package's intro copy would be 268). One of 145 builds, its decoded maps not kept (a
        note: decoding them again is slower and stops nothing). With long paths on there is no limit to keep to."""
        with mock.patch.object(build, 'long_paths', return_value=False):
            _, folder, b = self.prefab_test(145)
            m = b.run()
            self.assertIn('CookedPCConsole/CIN_DropshipIntros_pt_%s.upk' % self.TEST_NAME, m['files'])
            self.assertTrue(any(s.startswith('note: the decoded maps can\'t be kept in the work folder') for s in self.said))
            self.ran.clear()
            builds, folder, b = self.prefab_test(160)
            with self.assertRaises(build.BuildError) as refused:
                b.run()
        self.assertEqual(refused.exception.code, 'path-too-long')
        words = str(refused.exception)
        self.assertIn('too long for this build by 9 characters', words)
        self.assertIn('the package\'s CIN_DropshipIntros_pt_%s.upk would be written at %s (268 characters)'
                      % (self.TEST_NAME, folder / 'artifacts' / ('pt_' + self.TEST_NAME) / 'CookedPCConsole'
                         / ('CIN_DropshipIntros_pt_%s.upk' % self.TEST_NAME)), words)
        self.assertIn('Put the builds folder on a path at least 9 characters shorter', words)
        self.assertEqual((b.stages, self.ran), ([], []))
        self.assertFalse((folder / 'w').exists())
        with mock.patch.object(build, 'long_paths', return_value=True):
            b.check_paths([b.variant] + b.intro_names())       # (the same build: nothing to keep to)

    def test_a_projects_build_whose_stream_copy_would_pass_the_limit_stops_after_its_compile(self):
        """The names the compile adds (a copy of a stream the edit changes) are checked in preflight, before the costly
        stages: a project's Build (not a test's) whose stream copy would pass the limit stops there, path-too-long."""
        import datetime
        stream = 'URB_Bar_a_long_mission_stream_name'
        (self.lwr / 'XEW/XComGame/CookedPCConsole' / ('%s.upk' % stream)).write_bytes(b'a stream')
        self.spec = dict(self.spec, objects=[COPY], streamHides={stream: ['XComLadder_11']})
        root = Path(self.tmp.name)
        output = Path(str(root / 'o') + 'x' * (145 - len(str(root / 'o'))))
        b = build.Build(build.BuildInputs(
            self.project, self.tmp.name, output, self.lwr, self.udk, patch_work=self.work,
            now=datetime.datetime(2026, 11, 7, 11, 0, 0), run=self.run_tool, seed=self.seed, echo=self.said.append,
            named=self.name_copy, picture=self.picture_copy))
        with mock.patch.object(build, 'long_paths', return_value=False), self.assertRaises(build.BuildError) as refused:
            b.run()
        self.assertEqual(refused.exception.code, 'path-too-long')
        self.assertIn('too long for this build by 7 characters: the package\'s %s_%s.upk' % (stream, VARIANT),
                      str(refused.exception))
        self.assertEqual([s['stage'] for s in b.stages], ['snapshot', 'compile'])
        self.assertEqual(self.ran, [])

    def test_a_given_work_folder_is_the_builds(self):
        """BuildInputs.work (--work): the build works there, whatever the project."""
        import datetime
        self.spec['objects'] = [COPY, HIDE]
        work = Path(self.tmp.name) / 'elsewhere'
        m = build.Build(build.BuildInputs(
            self.project, self.tmp.name, self.output, self.lwr, self.udk, patch_work=self.work,
            now=datetime.datetime(2026, 11, 7, 11, 0, 0), run=self.run_tool, seed=self.seed, echo=self.said.append,
            quick=True, named=self.name_copy, picture=self.picture_copy, work=work)).run()
        self.assertEqual(m['work'], str(work))
        self.assertTrue((work / 'logs' / 'native-copy.log').is_file())
        self.assertFalse((self.output / '.work' / m['buildId']).exists())

    def test_a_pinned_command_line_reads_nothing_from_the_settings(self):
        """Build queue plan, 9.1: the server's queue passes every folder, and the installs the names are checked
        against, so a setting saved after the capture changes nothing of the build."""
        seen = {}

        class Recorder:
            def __init__(self, inputs):
                seen.update(inputs=inputs)

            def run(self):
                return {}
        attempt = '0f8b1234-1d2a-4b6c-8e9f-123456789abc'
        with mock.patch.object(build.settings_module, 'load_settings', side_effect=AssertionError('settings read')), \
                mock.patch.object(build, 'Build', Recorder):
            code = build.main([str(self.project), '--pinned', '--game', str(self.lwr), '--cache', 'C', '--output', 'O',
                               '--projects', 'P', '--check-game', 'I', '--attempt', attempt, '--saved-file', 'S',
                               '--work', 'W'])
        self.assertEqual(code, 0)
        i = seen['inputs']
        self.assertEqual((i.project, i.cache, i.output, i.lwr, i.udk),
                         (self.project, Path('C'), Path('O'), self.lwr, None))      # no --udk: no UDK
        self.assertEqual((i.games, i.projects, i.attempt, i.saved_file, i.work),
                         ([Path('I')], Path('P'), attempt, Path('S'), Path('W')))
        with self.assertRaises(SystemExit):
            build.main([str(self.project), '--pinned', '--game', str(self.lwr)])         # a folder missing
        with self.assertRaises(SystemExit):
            build.main([str(self.project), '--attempt', 'not-a-uuid'])

    def test_a_package_of_before_rebuilds_with_its_lightmaps_inside_and_quick_builds_have_none(self):
        """Output names plan 4: a project's package built with Lighting_<n> (before 16 November 2026) is replaced by
        one whose relight writes <Variant>_Lighting, whose lightmaps then go inside the map (19 November 2026): no
        .tfc in the package; a quick build in between has none to put in; the next full build has them inside again."""
        self.spec['objects'] = [COPY, HIDE]
        old = self.foreign_build(VARIANT, self.doc['id'], files=['%s.upk' % VARIANT, 'Lighting_4242.tfc'])
        m = json.loads((old / 'manifest.json').read_text(encoding='utf-8'))
        (old / 'manifest.json').write_text(json.dumps(dict(m, cache='Lighting_4242')), encoding='utf-8')
        caches = []
        for stamp, quick in (('110000', False), ('111000', True), ('112000', False)):
            m = self.make(stamp, quick=quick).run()
            caches.append((m['cache'], sorted(Path(f).name for f in m['files'] if f.endswith('.tfc')),
                           (m.get('lightingInside') or {}).get('cache')))
        named = VARIANT + '_Lighting'
        self.assertEqual(caches, [(None, [], named), (None, [], None), (None, [], named)])
        self.assertFalse((self.output / VARIANT / 'CookedPCConsole' / 'Lighting_4242.tfc').exists())
        self.assertFalse(list((self.output / VARIANT).rglob('*.tfc')))
        self.assertIn('its lightmaps inside the map', (self.output / VARIANT / 'README.txt').read_text(encoding='latin-1'))

    def test_a_build_whose_lightmaps_are_all_in_the_map_already_moves_none(self):
        """(smaller built maps plan, S3) A relight that writes only textures held inside the map (the copies' own,
        sized to what they read) writes no cache, or a cache no texture names: the lightmaps are inside all the same,
        none moved, no .tfc in the package, and the README says so."""
        self.no_cache = True
        m = self.make('110000').run()
        named = VARIANT + '_Lighting'
        self.assertEqual((m['cache'], m['lightingInside']),
                         (None, dict(cache=named, textures=0, mips=0, bytes=0, held=dict(textures=3, bytes=1000, whole=0))))
        self.assertFalse(list((self.output / VARIANT).rglob('*.tfc')))
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), b'relit map 1 seeded')
        self.assertIn('its lightmaps inside the map', (self.output / VARIANT / 'README.txt').read_text(encoding='latin-1'))
        # a cache that no texture of the map names: the same
        self.no_cache = False
        saved = build.inline_map
        build.inline_map = lambda src, dst, cache, tfc: (_ for _ in ()).throw(build.NotNamed('no texture names it'))
        try:
            m = self.make('111000').run()
        finally:
            build.inline_map = saved
        self.assertEqual((m['cache'], m['lightingInside']['textures']), (None, 0))
        self.assertFalse(list((self.output / VARIANT).rglob('*.tfc')))

    def test_a_map_holding_many_lightmaps_says_so(self):
        """(decision D4) More than 100 MB of lightmaps inside the map: a warning that says what it costs in the game;
        a map the count can't read builds all the same, with a note."""
        self.held = dict(textures=600, bytes=150 * 1000 * 1000, cached=0, whole=290)
        m = self.make('110000').run()
        warning, = [line for line in self.said if line.startswith('warning: ')]
        self.assertIn('150 MB of lightmaps (290 whole 1,024-texel atlases)', warning)
        self.assertIn('keeps them in memory for the whole battle', warning)
        self.assertEqual(m['lightingInside']['held']['bytes'], 150 * 1000 * 1000)
        self.said.clear()
        saved = build.lightmaps_held
        build.lightmaps_held = lambda path: (_ for _ in ()).throw(ValueError('not a package'))
        try:
            m = self.make('111000').run()
        finally:
            build.lightmaps_held = saved
        self.assertIsNone(m['lightingInside']['held'])
        self.assertIn('note: the lightmaps inside the map could not be counted (not a package)', self.said)

    def test_a_map_that_cannot_take_its_lightmaps_in_fails_the_build(self):
        """No build ships a texture cache: a map whose lightmaps can't be put inside it fails the build, saying why,
        and leaves the last good package as it was."""
        first = self.make('110000').run()
        self.inside_fails = 'not a package'
        with self.assertRaisesRegex(build.BuildError, r'the baked lightmaps could not be put inside the map \(not a package\)'):
            self.make('111000').run()
        m = json.loads((self.output / VARIANT / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(m['buildId'], first['buildId'])
        self.assertFalse(list((self.output / VARIANT).rglob('*.tfc')))

    def test_a_package_that_cannot_be_put_in_place_leaves_the_last_one(self):
        """Output names plan 3.4: the swap is undone when the new folder can't take the old one's place."""
        first = self.make('110000').run()
        real = Path.rename

        def rename(path, target):
            if Path(path).name == 'package':
                raise OSError('held open')
            return real(path, target)
        with mock.patch.object(Path, 'rename', rename):
            with self.assertRaisesRegex(build.BuildError, 'could not be put in place'):
                self.make('111500').run()
        self.assertEqual(json.loads((self.output / VARIANT / 'manifest.json').read_text())['buildId'], first['buildId'])
        # no journal is left, and the variant's guard is free again (the lock file stays: the OS holds the lock)
        import publication
        self.assertEqual(publication.pending(self.output), [])
        lock = publication.FileLock(publication.lock_path(self.output, VARIANT))
        self.assertTrue(lock.acquire())
        lock.release()

    def test_a_baked_build_keeps_its_pieces_for_the_next_and_names_the_base_map(self):
        """Faster-bake plan, 3.7: the relight is told where this variant's relit pieces are kept, and what map they
        were made on."""
        self.spec['objects'] = [COPY, HIDE]
        self.make().run()
        light, = self.tool('native_copy.py')
        self.assertEqual(light[light.index('--piece-cache') + 1], str(self.output / '.work' / 'pieces' / VARIANT))
        self.assertEqual(light[light.index('--base') + 1], hashlib.sha256(BASE).hexdigest())
        self.make('111500', quick=True).run()
        self.assertNotIn('--piece-cache', self.tool('native_copy.py')[1])

    def test_old_work_folders_keep_only_their_logs_and_small_records(self):
        """Faster-bake plan, 6.1: a variant's three newest work folders stay whole; older ones lose their heavy
        files. Another variant's count apart, and folders that are no build's are left."""
        work = self.output / '.work'
        for stamp in ('20261101-100000', '20261102-100000', '20261103-100000'):
            old = work / ('%s-%s' % (VARIANT, stamp))
            (old / 'lit' / 'grown').mkdir(parents=True)
            (old / 'lit' / 'grown' / 'URB_Bar.upk').write_bytes(b'x' * 10)
            (old / 'logs').mkdir()
            (old / 'logs' / 'native-copy.log').write_text('log')
            (old / 'compile-report.json').write_text('{}')
            (old / 'big.bin').write_bytes(bytes(2 << 20))
        other = work / 'Other_Variant_1-20261101-100000' / 'lit'
        other.mkdir(parents=True)
        (work / 'pieces' / VARIANT).mkdir(parents=True)
        (work / 'pieces' / VARIANT / 'kept.npz').write_bytes(b'kept')
        self.make('110000').run()       # the fourth: the oldest is pruned
        oldest = work / ('%s-20261101-100000' % VARIANT)
        self.assertEqual(sorted(f.name for f in oldest.iterdir()), ['compile-report.json', 'logs'])
        self.assertTrue((oldest / 'logs' / 'native-copy.log').is_file())
        self.assertTrue((work / ('%s-20261102-100000' % VARIANT) / 'lit' / 'grown' / 'URB_Bar.upk').is_file())
        self.assertTrue(other.is_dir())
        self.assertTrue((work / 'pieces' / VARIANT / 'kept.npz').is_file())

    def test_a_failed_build_prunes_old_work_too(self):
        """(review findings 49 and 62) The prune runs after a failed build as after a built one: its own work folder
        and kept pieces stay as they are, however old, and kept pieces no build has used for PIECE_DAYS go. A
        variant no project ships as is left whole: the build knows one projects folder (the server prunes those)."""
        import os
        import time
        import builds as build_runs
        work = self.output / '.work'
        for stamp in ('20261101-100000', '20261102-100000', '20261103-100000'):
            old = work / ('%s-%s' % (VARIANT, stamp))
            (old / 'lit').mkdir(parents=True)
            (old / 'lit' / 'URB_Bar.upk').write_bytes(b'x' * 10)
            (old / 'logs').mkdir()
        unowned = work / 'Nobodys_Variant-20261001-100000' / 'lit'
        unowned.mkdir(parents=True)
        long_ago = time.time() - (build_runs.PIECE_DAYS + 1) * 86400
        stale, own = work / 'pieces' / 'Other_Variant', work / 'pieces' / VARIANT
        for kept in (stale, own):
            kept.mkdir(parents=True)
            (kept / 'piece.npz').write_bytes(b'kept')
            os.utime(kept / 'piece.npz', (long_ago, long_ago))
            os.utime(kept, (long_ago, long_ago))
        self.failing = 'native_copy'
        with self.assertRaises(build.BuildError):
            self.make('110000').run()
        self.assertEqual([f.name for f in (work / ('%s-20261101-100000' % VARIANT)).iterdir()], ['logs'])
        self.assertTrue((work / ('%s-20261102-100000' % VARIANT) / 'lit' / 'URB_Bar.upk').is_file())
        failed, = (f for f in work.glob('%s-20261107-110000*' % VARIANT))
        self.assertTrue((failed / 'logs').is_dir())
        self.assertFalse(stale.exists())
        self.assertTrue((own / 'piece.npz').is_file())
        self.assertTrue(unowned.is_dir())
        self.assertTrue(any('old build work pruned' in line for line in self.said))

    def test_a_failed_build_leaves_the_last_good_package(self):
        first = self.make('110000').run()
        self.failing = 'native_copy'
        with self.assertRaises(build.BuildError):
            self.make('112000').run()
        self.assertEqual(json.loads((self.output / VARIANT / 'manifest.json').read_text())['buildId'], first['buildId'])

    def test_a_receiver_error_stops_publication_and_never_drops_a_copy(self):
        self.spec['objects'] = [dict(COPY, untried=[True])]
        folder = self.output / VARIANT
        self.shadow_reports = [dict(component='Other.Mesh', skipped='no shadow map')]
        good = self.make().run()
        light = next(s for s in good['stages'] if s['stage'] == 'light')
        self.assertEqual((light['failed'], light['excluded']), (0, 1))

        def package():
            return {p.relative_to(folder): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
        previous = package()
        for exit_code in (0, 1):
            with self.subTest(exit_code=exit_code):
                b = self.make('11200%d' % exit_code)
                def tool(args, log):
                    self.run_tool(args, log)
                    if '--bake' not in args:
                        return
                    path = b.lit / (VARIANT + '.relight.json')
                    rec = json.loads(path.read_bytes())
                    rec['skipped'] = [dict(component='XComLevelActor_1_copy1.Mesh', reason='bad band', failed=True)]
                    path.write_text(json.dumps(rec), encoding='utf-8')
                    if exit_code:
                        # A failed child hands the same report to the Build through the timing record.
                        timing = json.dumps(dict(tool='relight', complete=False, counts=dict(failedReceivers=1)))
                        b._run([sys.executable, '-B', '-c', f'print("build-timing: " + {timing!r})\nraise SystemExit(1)'], log)
                b.run_tool = tool
                with self.assertRaisesRegex(build.BuildError, 'XComLevelActor_1_copy1.*bad band') as stopped:
                    b.run()
                self.assertEqual(stopped.exception.code, 'relight-failed')
                self.assertEqual((b.stages[-1]['failed'], b.stages[-1]['excluded']), (1, 1))
                self.assertFalse(b.untried_dropped)
                self.assertTrue((b.lit / (VARIANT + '.relight.json')).is_file())
                self.assertEqual(package(), previous)

    def test_source_replacement_during_decode_stops_the_build(self):
        keep = build.decomp.keep

        def change(path, folder, **kw):
            Path(path).write_bytes(b'x' * len(BASE))
            return keep(path, folder, **kw)
        with mock.patch.object(build.decomp, 'keep', side_effect=change):
            with self.assertRaisesRegex(build.BuildError, 'map package changed'):
                self.make().run()
        self.assertFalse(self.ran)

    def failing_once(self, tool, says='', times=1):
        """The first `times` runs of `tool` fail as Build._run says a failure ("<tool> failed (exit 1); see <log>"),
        their log ending with `says` (a str, or one per failure); later ones go through."""
        runs, plain = [], Builds.run_tool.__get__(self)

        def run(args, log):
            mine = any(tool in str(a) for a in args)
            if mine and '--copies' in [str(a) for a in args]:     # the edit as this run was given it
                self.edits_seen = getattr(self, 'edits_seen', []) + [
                    json.loads(Path(args[[str(a) for a in args].index('--copies') + 1]).read_text(encoding='utf-8'))]
            if mine and len(runs) < times:
                runs.append(1)
                self.ran.append([str(a) for a in args])
                text = says if isinstance(says, str) else says[len(runs) - 1]
                Path(log).write_text('ran\nTraceback (most recent call last):\nValueError: %s\n' % text, encoding='utf-8')
                raise build.BuildError('%s failed (exit 1); see %s' % (tool, log))
            if mine:
                runs.append(1)
            return plain(args, log)
        self.run_tool = run

    def test_untried_pieces_the_build_cannot_make_are_left_out_and_the_rest_is_built(self):
        # (14 November 2026: warn and build what our own gates held back. The compiler marks such a copy
        # untried; when the copy stage fails with one in the edit, the Build takes them out and builds the rest)
        tried = dict(COPY, untried=[False])
        untried = dict(COPY, labels=['move:SkeletalMeshActor_30'], classes=['SkeletalMeshActor'], untried=[True],
                       **{'from': ['SkeletalMeshActor_30']})
        moved = dict(HIDE, alsoHide=['SkeletalMeshActor_30'], labels=['move:SkeletalMeshActor_30'])
        self.spec['objects'] = [tried, untried, moved]
        self.failing_once('native_copy', 'bad property name in TheWorld.PersistentLevel.SkeletalMeshActor_30')
        b = self.make()
        m = b.run()
        first, second = self.tool('native_copy.py')
        edit = json.loads(Path(second[second.index('--copies') + 1]).read_text(encoding='utf-8'))
        # the tried copy is still made; the untried move is gone with its hide, so the piece stays where the map has it
        self.assertEqual(([c['label'] for c in edit['copies']], edit['hides']), (['XComLevelActor_1_copy1'], []))
        stage = next(s for s in m['stages'] if s['stage'] == 'leftout')
        self.assertEqual((stage['count'], [p['code'] for p in stage['pieces']], stage['pieces'][0]['actor']),
                         (1, ['untried-failed'], 'SkeletalMeshActor_30'))
        self.assertIn('stays where the map has it', stage['pieces'][0]['message'])
        self.assertEqual([row['code'] for row in m['leftOut']], ['untried-failed'])
        # compile-report.json, which the build window says has them all, has the Build's own too, marked by its stage
        report = json.loads((b.work / 'compile-report.json').read_text(encoding='utf-8'))
        self.assertEqual([(e['entity'], e['code'], e['stage']) for e in report['leftOut']],
                         [('SkeletalMeshActor_30', 'untried-failed', 'leftout')])
        self.assertEqual(report['counts']['leftOut'], 1)
        self.assertNotIn('leftOut', self.report['counts'])
        self.assertTrue((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).exists())

    def test_a_failure_with_no_untried_piece_is_the_builds_and_one_with_nothing_else_says_so(self):
        self.spec['objects'] = [dict(COPY, untried=[False])]
        self.failing_once('native_copy')
        with self.assertRaises(build.BuildError):
            self.make('110000').run()
        self.assertEqual(len(self.tool('native_copy.py')), 1)
        # an edit of untried pieces alone: nothing is left to build
        self.ran.clear()
        self.spec['objects'] = [dict(COPY, untried=[True])]
        self.failing_once('native_copy', 'making XComLevelActor_1_copy1 failed')
        with self.assertRaises(build.BuildError) as caught:
            self.make('112000').run()
        self.assertIn('nothing of the project can be built', str(caught.exception))

    def test_a_failure_that_names_no_untried_piece_is_not_run_again(self):
        """(review finding 40) Untried copies are dropped and the stages run again only when the failing tool names
        one of them (its message or its log's last lines); else the failure is the build's own, said at once."""
        self.spec['objects'] = [dict(COPY, untried=[True])]
        self.failing_once('native_copy', 'the disk is full')
        with self.assertRaisesRegex(build.BuildError, 'native_copy failed'):
            self.make().run()
        self.assertEqual(len(self.tool('native_copy.py')), 1)

    def test_only_the_untried_pieces_a_failure_names_are_dropped_with_what_depends_on_them(self):
        """(review finding 40) Of two untried copies, the one the failure names is dropped, with its glow light and
        its group (left with one piece, which no longer breaks with anything); a second failure that names the other
        drops it too, and the stage lists both. The 'nothing left' test is the compile step's (has_work): a mission
        object's move left keeps the build going."""
        first = dict(COPY, labels=['SkeletalMeshActor_30_copy1'], classes=['SkeletalMeshActor'], untried=[True],
                     breakGroups=[1], **{'from': ['SkeletalMeshActor_30']})
        second = dict(COPY, labels=['SkeletalMeshActor_31_copy2'], classes=['SkeletalMeshActor'], untried=[True],
                      **{'from': ['SkeletalMeshActor_31']})
        prop = dict(COPY, labels=['XComDestructibleActor_4_copy3'], classes=['XComDestructibleActor'], breakGroups=[1],
                    untried=[False], **{'from': ['XComDestructibleActor_4']})
        glow = dict(LIGHTS, deletes=[], changes=[], adds=[], area=[
            dict(op='copy', name='GeneratedMeshAreaLight_1_SkeletalMeshActor_30_copy1', light='GeneratedMeshAreaLight_1',
                 owner='SkeletalMeshActor_30', ownerEntity='SkeletalMeshActor_30_copy1', location=[0, 0, 0], rotation=[0, 0, 0])])
        self.spec['objects'] = [first, second, prop, glow]
        self.failing_once('native_copy', ['bad property in SkeletalMeshActor_30_copy1', 'SkeletalMeshActor_31 has no mesh'], times=2)
        m = self.make().run()
        self.assertEqual(len(self.tool('native_copy.py')), 3)
        before, edit, last = self.edits_seen
        self.assertEqual(before['copies'][2]['breakGroup'], 1)
        # after the first: the named copy gone, its glow light with it, and its group (now one prop) unlinked
        self.assertEqual([c['label'] for c in edit['copies']], ['SkeletalMeshActor_31_copy2', 'XComDestructibleActor_4_copy3'])
        self.assertNotIn('breakGroup', edit['copies'][1])
        self.assertEqual(edit['lights']['area'], [])
        self.assertEqual([c['label'] for c in last['copies']], ['XComDestructibleActor_4_copy3'])
        stage = [s for s in m['stages'] if s['stage'] == 'leftout'][-1]
        self.assertEqual(([p['actor'] for p in stage['pieces']], stage['count']),
                         (['SkeletalMeshActor_30_copy1', 'SkeletalMeshActor_31_copy2'], 2))
        self.assertEqual([s.get('groupsUnlinked') for s in m['stages'] if s['stage'] == 'leftout'], [[1], None])
        self.assertIsNone(m['lights'])
        # the compile step's own test: untried copies alone beside a mission object's move still leave work
        self.ran.clear()
        self.spec['objects'] = [dict(second, breakGroups=[0])]
        self.spec['streamMoves'] = {'URB_Bar_CNH': [dict(actor='XComSpawnPoint_1', location=[0, 0, 0], rotation=[0, 0, 0])]}
        self.failing_once('native_copy', 'SkeletalMeshActor_31 has no mesh')
        b = self.make('113000')
        b.stream_tile_boxes = lambda: []
        b.stream_copies = lambda cooked: {}
        self.assertIn('leftout', [s['stage'] for s in b.run()['stages']])

    def test_a_project_that_does_not_compile_builds_nothing(self):
        self.spec = None
        self.report['errors'] = [dict(message='a piece is gone')]
        with self.assertRaisesRegex(build.BuildError, 'a piece is gone'):
            self.make().run()
        self.assertEqual(self.ran, [])
        self.assertFalse((self.output / VARIANT).exists())

    def test_another_base_map_is_refused(self):
        (self.lwr / 'XEW/XComGame/CookedPCConsole/URB_Bar.upk').write_bytes(b'another bar')
        with self.assertRaisesRegex(build.BuildError, 'not the map the project was made on'):
            self.make().run()

    def test_an_edit_without_seeds_ships_the_relit_map_as_is(self):
        b = self.make()

        def no_plan(args, log):
            self.run_tool(args, log)
            if args[0] == 'pwsh' and str(args[4]) == 'build':
                (self.work / PATCH / 'seed-plan-built.tsv').unlink()
        b.run_tool = no_plan
        m = b.run()
        self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(),
                         b'inside relit map 1 with lightmaps')
        self.assertIsNone(m['stages'][2]['seedPlan'])

    def lights_split(self):
        """The compiler's own native_split (plan 4.2, 9.5): the spec's lights object goes to the native edit's
        `lights`, never to the patch. Its report counts the lights too (`counts.lights`), which the Build's own counts
        replace in the compile stage."""
        patch, native = compiler.native_split(dict(objects=[LIGHTS]))
        self.assertEqual((patch['objects'], native['lights']), ([], {k: v for k, v in LIGHTS.items() if k != 'type'}))
        self.report['counts']['lights'] = dict(deleted=1, added=2, changed=2, area=1)

    def test_a_lights_only_edit_is_made_by_native_copy_in_both_kinds_of_build(self):
        self.lights_split()
        self.spec['objects'] = [LIGHTS]
        counts = dict(moved=1, changed=1, added=2, recipeSpots=1, deleted=1,
                      area=dict(moved=1, copied=0, deleted=0, pieces=['XComLevelActor_9']))
        m = self.make().run()
        light, = self.tool('native_copy.py')
        self.assertIn('--bake', light)
        self.assertEqual(self.tool('relight.py'), [])
        self.assertEqual([r for r in self.ran if r[0] == 'pwsh'], [])
        edit = json.loads(Path(light[light.index('--copies') + 1]).read_text(encoding='utf-8'))
        self.assertEqual((edit['copies'], edit['hides'], edit['lights']['adds']), ([], [], LIGHTS['adds']))
        self.assertEqual(m['stages'][1]['lights'], counts)
        self.assertEqual(m['stages'][3]['lights']['moved'], 1)
        self.assertEqual((m['lights'], m['lightingUnchanged'], m['nativeCopies'], m['nativeHides']), (counts, False, 0, 0))
        self.assertIn('tools/bake/native_lights.py', m['tools'])
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('its light edits made in the map (lights 1 moved, 1 changed, 2 added, 1 deleted; glow lights '
                      'following their pieces 1 moved (XComLevelActor_9))', readme)
        self.assertIn('Each added, moved or changed light is baked into the lightmaps', readme)
        self.assertNotIn(build.QUICK_LIGHTS, readme)
        # a quick build: the same edit, no --bake, and the unbaked-light limitations in its README
        self.ran = []
        q = self.make('111500', quick=True).run()
        light, = self.tool('native_copy.py')
        self.assertNotIn('--bake', light)
        self.assertEqual(q['stages'][3]['lights']['added'], 2)
        readme = (self.output / VARIANT / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn(build.QUICK_LIGHTS, readme)
        self.assertNotIn('EXP-26', readme)
        self.assertNotIn('Each added, moved or changed light is baked', readme)

    def test_a_full_build_that_changes_no_lighting_ships_the_edited_map_without_a_cache(self):
        # plan 4.4 and 4.5: an added disabled light; the relight completes and writes no texel
        self.lights_split()
        self.spec['objects'] = [dict(LIGHTS, deletes=[], changes=[], adds=LIGHTS['adds'][:1], area=[])]
        self.unchanged_lighting = True
        m = self.make().run()
        cache = build.cache_name(VARIANT)
        self.assertIsNone(m['cache'])
        self.assertTrue(m['lightingUnchanged'])
        self.assertEqual(sorted(m['files']), sorted('CookedPCConsole/%s.upk' % n for n in (VARIANT, INTRO)))
        self.assertNotIn('CookedPCConsole/%s.tfc' % cache, m['files'])
        stage = m['stages'][3]
        self.assertEqual((stage['cache'], stage['baked'], stage['lightingUnchanged'], stage['written']),
                         (None, True, True, 0))
        self.assertEqual(stage['lights']['createdImports'], ['-301', '-302'])
        pkg = self.output / VARIANT
        self.assertEqual((pkg / 'CookedPCConsole' / ('%s.upk' % VARIANT)).read_bytes(), b'edited map, lighting unchanged')
        readme = (pkg / 'README.txt').read_bytes().decode('latin-1')
        self.assertIn('the edit changes no baked light (lighting unchanged)', readme)
        self.assertNotIn('.tfc', readme)
        on_disk = json.loads((pkg / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual((on_disk['cache'], on_disk['lightingUnchanged']), (None, True))

    def test_empty_light_lists_still_change_nothing(self):
        self.lights_split()
        self.spec['objects'] = [dict(type='lights', deletes=[], changes=[], adds=[], area=[])]
        with self.assertRaisesRegex(build.BuildError, 'changes nothing'):
            self.make().run()

    def test_bare_streams_require_the_first_export_that_reads_them(self):
        cfg = self.lwr / 'XEW/XComGame/Config/DefaultMaps.ini'
        cfg.write_bytes(cfg.read_bytes().replace(b'MapName="patch_bar"', b'MapName=patch_bar'))
        with mock.patch.object(compiler, 'find_export', side_effect=compiler.ExportMissing('prepare the map')) as find:
            with self.assertRaisesRegex(build.BuildError, 'prepare the map'):
                self.make().run()
            self.assertEqual(find.call_args.kwargs['minimum'], 60)

    def test_the_export_asked_for_is_one_with_light_metadata(self):
        seen = []
        root = Path(self.tmp.name)
        compiler.find_export = lambda cache, doc, minimum=None, **kw: (seen.append(minimum),
                                                                 (root / 'scene.json', dict(name='URB_Bar')))[1]
        self.make().run()
        self.assertEqual(seen, [build.EXPORT_MINIMUM])

    def test_a_project_is_found_by_file_id_or_name(self):
        folder = Path(self.tmp.name) / 'projects'
        folder.mkdir()
        doc = json.loads(self.project.read_text(encoding='utf-8'))
        pid = '0f8b2c4e-1d2a-4b6c-8e9f-123456789abc'
        (folder / 'shared.json').write_text(json.dumps(dict(doc, id=pid, name='Bar remix')), encoding='utf-8')
        self.assertEqual(build.find_project(pid, folder), folder / 'shared.json')
        self.assertEqual(build.find_project('bar REMIX', folder), folder / 'shared.json')
        self.assertEqual(build.find_project(str(self.project), folder), self.project)
        for missing in ('nope', '1a2b3c4d-5e6f-4a1b-8c2d-3e4f5a6b7c8d'):
            with self.assertRaises(build.BuildError):
                build.find_project(missing, folder)
        (folder / 'other.json').write_text(json.dumps(dict(doc, id='1a2b3c4d-5e6f-4a1b-8c2d-3e4f5a6b7c8d', name='Bar Remix')), encoding='utf-8')
        with self.assertRaises(build.BuildError) as error:
            build.find_project('Bar remix', folder)
        self.assertIn('2 projects are called', str(error.exception))


class ModelLight(unittest.TestCase):
    """A baked Build's placed models' light as built (Build.model_light, the manifest's modelLight; stage L3a of the
    asset library plan): each placement's meshes in cut order, each with the actor builtActors names for it and its
    light layout from the copy tool's record; two placements sharing a mesh each their own actor; a placement the
    record or the actors don't name in full left out (the editor lights it live); none without a model."""
    PL = 'TheWorld.PersistentLevel.'

    def layout(self, tag, rect=(36, 180), triangles=12):
        return dict(key='k' * 64 if tag != 'big' else 'b' * 64, layout=tag * (64 // len(tag)), rect=list(rect), triangles=triangles)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        pl = self.PL
        self.doc = dict(added=[dict(id='crate-1', actor=pl + 'XComLevelActor_131_copy1'), dict(id='crate-2', actor=pl + 'XComLevelActor_131_copy2'),
                               dict(id='big', actor=pl + 'XComLevelActor_131_copy3'), dict(id='late', actor=pl + 'XComLevelActor_131_copy4')])
        row = lambda placement, actor, cuts, scale=(1.0, 1.0, 1.0): dict(placement=placement, actor=actor, asset='crate', digest='d' * 64,  # noqa: E731
                                                                         scale=list(scale), key='0' * 16, cuts=cuts)
        report = dict(models=[row('crate-1', 'XComLevelActor_131_copy1', ['XComLevelActor_131_copy1']),
                              row('crate-2', 'XComLevelActor_131_copy2', ['XComLevelActor_131_copy2']),
                              row('big', 'XComLevelActor_131_copy3', ['XComLevelActor_131_copy3_part1', 'XComLevelActor_131_copy3_part2'],
                                  (15.0, 15.0, -15.0)),
                              row('late', 'XComLevelActor_131_copy4', ['XComLevelActor_131_copy4'])])
        wall = lambda placement, copy, cut, layout: dict(kind='model', placement=placement, copy=copy, cut=cut, layout=layout)  # noqa: E731
        walls = [wall('crate-1', 'XComLevelActor_469', [0, 1], self.layout('a')), wall('crate-2', 'XComLevelActor_470', [0, 1], self.layout('a')),
                 wall('big', 'XComLevelActor_472', [1, 2], self.layout('c', (324, 924), 4)),
                 wall('big', 'XComLevelActor_471', [0, 2], self.layout('big', (916, 980), 8)),
                 dict(kind='shell', placement=None, copy='XComLevelActor_480')]
        self.lit = Path(self.tmp.name)
        (self.lit / 'V.fixture.json').write_text(json.dumps(dict(nativeCopies=dict(generatedWalls=walls))), encoding='utf-8')
        self.b = build.Build(build.BuildInputs(self.lit / 'test.json', self.lit, self.lit, self.lit, None))
        self.b.lit, self.b.variant, self.b.doc, self.b.compile_report = self.lit, 'V', self.doc, report
        self.actors = {pl + 'XComLevelActor_131_copy1': pl + 'XComLevelActor_469', pl + 'XComLevelActor_131_copy2': pl + 'XComLevelActor_470',
                       pl + 'XComLevelActor_131_copy3': [pl + 'XComLevelActor_471', pl + 'XComLevelActor_472']}

    def test_each_placements_meshes_and_their_layouts(self):
        pl = self.PL
        m = self.b.model_light(self.actors)
        self.assertEqual(m['version'], build.MODEL_LIGHT_VERSION)
        rows = {r['placement']: r for r in m['placements']}
        # ('late' has no mesh in the record: left out)
        self.assertEqual(sorted(rows), ['big', 'crate-1', 'crate-2'])
        self.assertEqual(rows['crate-1']['parts'], [dict(cut=0, actor=pl + 'XComLevelActor_469', layout='a' * 64, rect=[36, 180], triangles=12)])
        self.assertEqual(rows['crate-2']['parts'][0]['actor'], pl + 'XComLevelActor_470')
        self.assertEqual(rows['crate-2']['parts'][0]['layout'], rows['crate-1']['parts'][0]['layout'])
        big = rows['big']
        self.assertEqual((big['actor'], big['asset'], big['digest'], big['scale'], big['key']),
                         (pl + 'XComLevelActor_131_copy3', 'crate', 'd' * 64, [15.0, 15.0, -15.0], 'b' * 64))
        self.assertEqual([(p['cut'], p['actor'], p['rect']) for p in big['parts']],
                         [(0, pl + 'XComLevelActor_471', [916, 980]), (1, pl + 'XComLevelActor_472', [324, 924])])

    def test_a_placement_named_in_part_is_left_out(self):
        pl = self.PL
        # (one part's actor missing, the actors in another order than the record's copies, or no model at all)
        for actors in (dict(self.actors, **{pl + 'XComLevelActor_131_copy3': [pl + 'XComLevelActor_471']}),
                       dict(self.actors, **{pl + 'XComLevelActor_131_copy3': [pl + 'XComLevelActor_472', pl + 'XComLevelActor_471']})):
            m = self.b.model_light(actors)
            self.assertNotIn('big', [r['placement'] for r in m['placements']])
        self.b.compile_report = dict(models=[])
        self.assertIsNone(self.b.model_light(self.actors))
        (self.lit / 'V.fixture.json').unlink()
        self.b.compile_report = dict(models=[dict(placement='crate-1', actor='XComLevelActor_131_copy1', cuts=['x'])])
        self.assertIsNone(self.b.model_light(self.actors))


if __name__ == '__main__':
    unittest.main()
