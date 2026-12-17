"""Baseline mission identities from Build through Play, campaign installation, packs and import.

The NorthQuay displays are checked against both the preview and the actual config writer.
These tests need no game files and never install anything.
"""
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import editor_fixtures
import identity_census as audit
import build
import compiler
import installs
import manager
import map_identity
import map_import
import mapsini
import missions
import outputnames
import pack_lines
import play_names
import settings

BASE = 'URB_OfficePaper_EWI'
OUT = 'NorthQuay'
INTRO = 'CIN_DropshipIntros'
OWN = INTRO + '_' + OUT


def line(base=BASE, text='Auto Repair', mission='Abduction', *, tail=' |0', ship='eShip_None', rotation=True,
         family=None, council='None', streams=(INTRO,)):
    levels = ''.join(f', StreamingMaps[{i}]=(MapName="{stream}")' for i, stream in enumerate(streams))
    return (f'Maps=(MapFamily="{family or base}", Name="{base}", DisplayName="{base} ({text}){tail}", '
            f'MissionType=eMission_{mission}, bInRotation={rotation}, TimeOfDay=eMissionTime_Day, '
            f'ShipType={ship}, CouncilType=eFCMType_{council}, DynamicAliens[0]=eChar_Sectoid{levels})')


def manifest(rows, listed=None, output=OUT, **kw):
    base = mapsini.field(rows[0], 'Name')
    config = build.config_lines(rows, kw.pop('zones_file', None), kw.pop('mods_file', None), base, output,
                                None, None, missions_list=listed, **kw)
    return dict(variant=output, source=dict(map=base), config=config)


def packed(lines):
    data = pack_lines.ini_text([('Example', lines)], 'Fixture')
    result = pack_lines.read_ini(data)
    if result['problems']:
        raise AssertionError(result['problems'])
    return [pack_lines.map_line(row) for row in result['maps']]


class RecordIdentity(unittest.TestCase):
    def test_census_separates_plain_ew_from_the_library_without_changing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            game = Path(folder)
            settings.game_cooked(game).mkdir(parents=True)
            config = settings.game_config(game)
            config.mkdir()
            data = '\r\n'.join([line(tail=''), line('Another', 'Terror', 'TerrorSite', tail=''),
                                'Maps=(DisplayName="Missing name")']).encode('latin-1')
            path = config / 'DefaultMaps.ini'
            path.write_bytes(data)
            # A library entry with a conflicting name cannot replace the game's own records.
            library = {BASE.lower(): dict(records=[line()]), 'Empty': dict(records=[]),
                       'Imported': dict(records=[line('Imported', tail='')])}
            with mock.patch.object(audit.map_sources, 'library', return_value=library):
                report = audit.inventory(game)
            self.assertEqual(report['flavour'], 'ew')
            self.assertEqual(report['missingName'], 1)
            self.assertEqual(report['unresolvedImports'], ['Empty'])
            self.assertEqual(report['counts']['live'], {'candidate': 2})
            self.assertEqual(report['counts']['imported'], {'review': 1})
            self.assertEqual([m['base'] for m in report['maps']], [BASE, 'Another', 'Imported'])
            self.assertTrue(all(not m['records'][0]['suffix'] for m in report['maps']))
            self.assertEqual(path.read_bytes(), data)

    def test_office_paper_variant_and_independent_examples_reach_each_reader(self):
        source = line(streams=(INTRO, 'patch_officepaper_ewi'))
        inputs = [source.encode('latin-1')]
        selected = [dict(record=0), dict(kind='TerrorSite')]
        zone = f'LZArray=(MapName="{BASE}")'
        rule = f'AbductionMapRules=(iMaxDifficulty=eMissionDiff_Moderate, Map="{BASE}")'
        m = manifest([source], selected, intros={INTRO: OWN}, drop_patches=True,
                     zones_file=[zone, ';' + zone], mods_file=[rule, ';' + rule])
        cfg = m['config']
        self.assertEqual(cfg['recordMissions'], [[0], ['TerrorSite']])
        self.assertEqual(cfg['landingZones'], [zone.replace(BASE, OUT)])
        self.assertEqual(cfg['miniMods'], [rule.replace(BASE, OUT)])
        variant = ['NorthQuay (Auto Repair) |0', 'NorthQuay (Auto Repair, Terror) |0']
        example = ['NorthQuay (Pier 7, Abduction) |0', 'NorthQuay (Pier 7, Terror) |0']
        originals = cfg['maps']
        self.assertEqual([mapsini.field(r, 'DisplayName') for r in originals], variant)
        self.assertEqual([mapsini.field(r, 'MapFamily') for r in originals], [BASE, BASE])
        identity = dict(mode='independent', title='Pier 7')
        preview = map_identity.preview([source], OUT, identity, selected, lwr=True)
        self.assertTrue(preview['ok'], preview['errors'])
        self.assertEqual([r['display'] for r in preview['rows']], example)
        independent = manifest([source], selected, intros={INTRO: OWN}, drop_patches=True,
                               zones_file=[zone], mods_file=[rule], identity=identity, lwr=True)
        changed = independent['config']
        self.assertEqual(changed['landingZones'], cfg['landingZones'])
        self.assertEqual(changed['miniMods'], [])
        self.assertFalse(changed['identity']['borrowPicture'])
        self.assertEqual(changed['recordMissions'], cfg['recordMissions'])
        edited = changed['maps']
        self.assertEqual([r['streams'] for r in changed['identity']['rows']], [[OWN], [OWN]])
        self.assertEqual(edited, [mapsini.set_field(mapsini.set_field(r, 'MapFamily', OUT), 'DisplayName', d)
                                  for r, d in zip(originals, example)])
        for records, family, displays in ((originals, BASE, variant), (edited, OUT, example)):
            with self.subTest(family=family):
                package = m if family == BASE else dict(independent, mapIdentity=identity)
                for i, mission in enumerate((0, 'TerrorSite')):
                    played, picked, _, own = installs.build_record(package, inputs, mission)
                    self.assertEqual((picked, own, played.decode('latin-1')), (mission, True, records[i]))
                    self.assertEqual(mapsini.unquoted(played, 'bInRotation'), 'False')
                campaign = installs.rotation_plan(inputs, package)
                block = campaign['block'][1:]
                self.assertEqual(campaign['standsFor'], [source])
                self.assertEqual(installs.rotation_plan(inputs, package, pack=True)['block'][1:], block)
                with (mock.patch.object(installs, 'pristine_lines', return_value=inputs),
                      mock.patch.object(settings, 'game_kind', return_value='lwr')):
                    self.assertEqual(map_import.build_records(package, object()), [r.decode('latin-1') for r in block])
                typed = packed(block)
                self.assertEqual([r['DisplayName'] for r in typed], displays)
                for r, ref in zip(typed, packed(originals)):
                    self.assertEqual(r, dict(ref, MapFamily=family, DisplayName=r['DisplayName'], bInRotation=True))
                    self.assertEqual(r['Name'], OUT)
                    self.assertEqual([s['MapName'] for s in r['StreamingMaps']], [OWN])
                play = play_names.manifest(package, {OUT: OUT + '_Play', OWN: OWN + '_Play'})
                picked = play['config']['maps'][1]
                self.assertEqual(mapsini.field(picked, 'DisplayName'), displays[1].replace(OUT, OUT + '_Play'))
                self.assertEqual(mapsini.slot_streams(picked), [OWN + '_Play'])
                self.assertEqual(mapsini.field(picked, 'MapFamily'), family)
                self.assertEqual(package['config']['maps'], records)

    def test_plain_ew_bare_aliases_and_quoted_records_keep_their_indices(self):
        source = line(tail='')
        bare = line(text='Terror', mission='TerrorSite', tail='').replace(f'"{BASE}"', BASE)
        rows = [bare, source]
        m = manifest(rows)
        self.assertEqual(m['config']['recordMissions'], [[0], [1]])
        self.assertEqual([mapsini.field(r, 'DisplayName') for r in m['config']['maps']],
                         ['NorthQuay (Auto Repair)', 'NorthQuay (Terror)'])
        self.assertIsNone(m['config']['miniMods'])
        self.assertIsNone(m['config']['landingZones'])
        m['source'].update(imported=True, records=rows)
        plan = installs.rotation_plan([], m, mode='replace', pack=True)
        self.assertTrue(plan['imported'])
        self.assertEqual(plan['standsFor'], [source, bare])
        self.assertEqual([r['DisplayName'] for r in packed(plan['block'][1:])],
                         ['NorthQuay (Auto Repair)', 'NorthQuay (Terror)'])

    def test_bare_package_can_ask_for_a_synthetic_record_and_own_its_family(self):
        with mock.patch.object(installs, 'maps_text', return_value=line()):
            record, = map_import.made_records(object(), 'Fresh', ['Abduction'])
        self.assertEqual(mapsini.field(record, 'MapFamily'), 'Fresh')
        renamed = map_import.renamed(record, 'Fresh', 'Fresh_2')
        self.assertEqual(mapsini.field(renamed, 'Name'), 'Fresh_2')
        self.assertEqual(mapsini.field(renamed, 'DisplayName'), 'Fresh_2 (Abduction) |0')
        # A coincidentally self-named family does not establish Independent provenance.
        self.assertEqual(mapsini.field(renamed, 'MapFamily'), 'Fresh')

    def test_first_mission_is_by_name_even_in_rotation_for_both_spellings(self):
        for display in installs.FIRST_MISSIONS:
            source = mapsini.set_field(line('URB_CommercialAlley_EWI'), 'DisplayName', display)
            self.assertEqual(audit.review(source, 'lwr' if '|' in display else 'ew'), ('protected', 'first mission'))
            m = manifest([source])
            inputs = [source.encode('latin-1')]
            beside = installs.rotation_plan(inputs, m)
            self.assertTrue(beside['missions'][0]['byName'])
            self.assertTrue(beside['missions'][0]['inRotation'])
            self.assertNotEqual(mapsini.field(beside['block'][1], 'DisplayName'), display)
            replacing = installs.rotation_plan(inputs, m, mode='replace')
            self.assertEqual(mapsini.field(replacing['block'][1], 'DisplayName'), display)

    def test_pack_replacement_forces_the_source_display_on_a_normal_record(self):
        source = line()
        m = manifest([source])

        def display(pack):
            plan = installs.rotation_plan([source.encode('latin-1')], m, mode='replace', pack=pack)
            return mapsini.field(plan['block'][1], 'DisplayName')

        self.assertEqual(display(False), 'NorthQuay (Auto Repair) |0')
        self.assertEqual(display(True), 'URB_OfficePaper_EWI (Auto Repair) |0')

    def test_two_distinct_records_and_two_aliases_keep_different_mappings(self):
        source = line()
        duplicate = mapsini.set_field(source, 'DisplayName', 'Alias (Auto Repair) |0')
        different = mapsini.set_field(duplicate, 'TimeOfDay', 'eMissionTime_Night', quoted=False)
        cfg = manifest([source, duplicate, different])['config']
        self.assertEqual(cfg['recordMissions'], [[0, 1], [2]])
        self.assertEqual([mapsini.field(r, 'DisplayName') for r in cfg['maps']],
                         ['NorthQuay (Auto Repair) |0', 'NorthQuay (Auto Repair, Abduction 2) |0'])
        summary = audit.inspect_map([source, duplicate, different], 'lwr', 'live', OUT)
        self.assertEqual([r['aliases'] for r in summary['records']], [[0, 1], [0, 1], [2]])
        self.assertEqual({r['category'] for r in summary['records']}, {'review'})

    def test_output_and_title_boundaries_through_existing_ini_readers(self):
        stem = 'A' * outputnames.LIMIT
        output = outputnames.allocate(stem, lambda names: 'taken' if stem in names else None)['shipAs']
        self.assertEqual(output, 'A' * (outputnames.LIMIT - 2) + '_2')
        title = "St. John's Pier-" + '7' * 32
        self.assertEqual(len(title), 48)
        display = f'{output} ({title}, Crashed Destroyer Ship UFO) |12'
        source = line(output, mission='Crash', ship='eShip_UFOLargeScout')
        record = mapsini.set_field(source, 'DisplayName', display)
        self.assertEqual(mapsini.field(record.encode('latin-1'), 'DisplayName'), display)
        self.assertEqual(packed([record])[0]['DisplayName'], display)
        for bad in ('Two\nLines', 'Two\rLines', 'Outside \u2192 Latin1'):
            with self.assertRaises(pack_lines.LineError):
                packed([mapsini.set_field(record, 'DisplayName', bad)])


class IndependentIdentity(unittest.TestCase):
    identity = dict(mode='independent', title='Pier 7')

    def test_loadout_area_preserves_automatic_and_changes_only_the_trailing_digit(self):
        for title in ('Old (Original)', 'Old (Original) |12', 'Old (Original) |0'):
            self.assertEqual(map_identity.with_loadout_area(title, None), title)
            for n in range(10):
                self.assertEqual(map_identity.with_loadout_area(title, n), f'Old (Original) |{n}')
        for invalid in (-1, 10, 1.0, True, False, '0', [], {}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                map_identity.with_loadout_area('Map', invalid)
            self.assertFalse(map_identity.preview([line()], OUT, lwr=True, loadout_area=invalid)['ok'])
        self.assertFalse(map_identity.preview([line()], OUT, loadout_area=0)['ok'])
        self.assertNotIn('loadoutArea', map_identity.preview([line()], OUT))

    def test_loadout_area_reaches_variant_and_independent_builds_with_markers_intact(self):
        selected = [dict(record=0), dict(kind='Special/Bomb'), dict(kind='Crash', ship='eShip_UFOLargeScout')]
        source = line('Fresh', 'Abduction', tail=' |7')
        for policy in (None, self.identity):
            options = dict(blank=bool(policy), lwr=True)
            args = ([source], OUT, policy, selected)
            original = map_identity.preview(*args, **options)
            for area in (0, 9):
                changed = map_identity.preview(*args, **options, loadout_area=area)
                self.assertTrue(changed['ok'], changed['errors'])
                self.assertEqual(changed['loadoutArea'], area)
                package = manifest([source], selected, identity=policy, loadout_area=area, **options)
                play = play_names.manifest(package, {OUT: OUT + '_Play'})
                self.assertEqual(len(changed['rows']), 3)
                for before, row, built, played in zip(original['rows'], changed['rows'], package['config']['maps'],
                                                      play['config']['maps']):
                    self.assertEqual(row['suffix'], f' |{area}')
                    self.assertEqual(row['sourceDisplay'], before['sourceDisplay'])
                    for field in ('display', 'oldDisplay'):
                        self.assertEqual(row[field], before[field].removesuffix(' |7') + f' |{area}')
                    self.assertEqual(row['display'], mapsini.field(built, 'DisplayName'))
                    self.assertEqual(mapsini.field(played, 'DisplayName'), row['display'].replace(OUT, OUT + '_Play'))
                    self.assertEqual(row['markers'], ['_Bomb'] if row['kind'] == 'Special/Bomb' else [])

    def test_loadout_area_does_not_merge_distinct_records_or_split_existing_aliases(self):
        rows = [line(tail=' |3'), line(tail=' |4')]
        self.assertTrue(map_identity.preview(rows, OUT, lwr=True)['ok'])
        self.assertFalse(map_identity.preview(rows, OUT, lwr=True, loadout_area=0)['ok'])
        with self.assertRaisesRegex(build.BuildError, 'same display name'):
            manifest(rows, lwr=True, loadout_area=0)
        # The independent plan already distinguishes them as Abduction and Abduction 2.
        config = manifest(rows, lwr=True, identity=self.identity, loadout_area=0)['config']
        self.assertEqual(config['recordMissions'], [[0], [1]])
        alias = mapsini.set_field(rows[0], 'DisplayName', 'Alias (Auto Repair) |3')
        self.assertEqual(manifest([rows[0], alias], lwr=True, loadout_area=0)['config']['recordMissions'], [[0, 1]])
        forced = map_identity.preview([line(rotation=False)], OUT, lwr=True, mode='replace', loadout_area=6)
        self.assertTrue(forced['ok'])
        self.assertIn('original Area of Operations', ' '.join(forced['warnings']))

    def test_malformed_policy_and_unsafe_labels(self):
        self.assertIsNone(map_identity.problem(None))
        self.assertIsNotNone(map_identity.problem(None, blank=True))
        self.assertIsNone(map_identity.problem(dict(self.identity, includeMiniMods=True, borrowPicture=True)))
        for value in ([], False, 'independent', {}, {'mode': 'variant'}, dict(self.identity, title=None),
                      dict(self.identity, includeMiniMods=1), dict(self.identity, borrowPicture=False),
                      dict(self.identity, mapFamily='Custom')):
            self.assertTrue(map_identity.problem(value), value)
        for title in ('', ' . ', ' A', 'A ', 'A' * 49, 'A|1', '[Server]', 'a=b', 'a"b', '(A)', 'A\nB',
                      'A\x00B', 'A\u2192B', 'TempleShip', 'Exalt Headquarters Assault', 'Small Scout'):
            self.assertTrue(map_identity.problem(dict(self.identity, title=title)), title)
        for output in ('Port_Bomb', 'TempleShip', 'None', 'A' * 31, 'A\nB', 'URB_OfficePaper_EWI'):
            self.assertFalse(map_identity.preview([line()], output, self.identity)['ok'], output)
        self.assertFalse(map_identity.preview([line()], OUT, self.identity, mode='replace')['ok'])

    def test_an_active_game_record_with_the_same_display_would_shadow_the_map(self):
        original = line()
        conflicting = mapsini.set_field(line('Other'), 'DisplayName', 'NORTHQUAY (PIER 7, ABDUCTION) |0')
        with self.assertRaisesRegex(build.BuildError, 'already uses'):
            manifest([original, conflicting], identity=self.identity)
        self.assertEqual(manifest([original, ';' + conflicting], identity=self.identity)['config']['recordMissions'], [[0]])
        for malformed in ('Maps=(Name="Broken")\n', line() + '\r\n' + line(), line().replace('Auto', '\u2192')):
            self.assertFalse(map_identity.preview([malformed], OUT, self.identity)['ok'])

    def test_display_and_inheritance_defaults_and_opt_ins(self):
        rule = f'AbductionMapRules=(Map="{BASE}")'
        source = line(tail='')
        for flag in (False, True):
            policy = dict(self.identity, includeMiniMods=True, borrowPicture=True) if flag else self.identity
            config = manifest([source], identity=policy, mods_file=[rule, ';' + rule])['config']
            self.assertEqual(config['miniMods'], [rule.replace(BASE, OUT)] if flag else [])
            self.assertIs(config['identity']['borrowPicture'], flag)
            self.assertEqual(mapsini.field(config['maps'][0], 'DisplayName'), 'NorthQuay (Pier 7, Abduction)')
        self.assertIsNone(manifest([source], identity=self.identity)['config']['miniMods'])
        manual = manifest([line(tail=' |12')], identity={'mode': 'independent'}, output='NorthQuay_2')
        text = manual['config']['maps'][0]
        self.assertEqual(mapsini.field(text, 'MapFamily'), 'NorthQuay_2')
        self.assertEqual(mapsini.field(text, 'DisplayName'), 'NorthQuay_2 (Abduction) |12')

    def test_refusals_are_per_record_and_cannot_be_published_as_other_missions(self):
        for row in (line('EWI_MeldTutorial'), line('URB_SmallCemetery'), line('Act1_IntroLevel'),
                    line(mission='Special', council='Bomb'), line(mission='Crash', ship='eShip_UFOLargeScout'),
                    line(mission='LandedUFO', ship='11'), line(mission='Custom'), line(rotation=False),
                    line().replace('MapFamily=', 'OtherField='), line().replace('TimeOfDay=', 'CustomTag='),
                    line().replace('TimeOfDay=', 'MissionType=eMission_Final, TimeOfDay=')):
            for lwr in (False, True):
                p = map_identity.preview([row], OUT, self.identity, lwr=lwr)
                self.assertFalse(p['ok'], row)
                self.assertTrue(p['rows'][0]['errors'], row)
                with self.assertRaises(build.BuildError):
                    manifest([row], identity=self.identity, lwr=lwr)
        rows = [mapsini.set_field(line(), 'DisplayName', installs.FIRST_MISSIONS[0]),
                line(text='Covert extraction', mission='CovertOpsExtraction', streams=('CIN_FastropeIntros', 'Level'))]
        both = map_identity.preview(rows, OUT, self.identity)
        self.assertIn('first campaign mission', both['rows'][0]['errors'][0])
        self.assertFalse(both['rows'][1]['errors'])
        self.assertTrue(map_identity.preview(rows, OUT, self.identity, [dict(record=1)])['ok'])
        for invalid in ([], [dict(record=True)], [dict(record=0), dict(record=0)], [dict(record=5)], [dict(kind='Other')]):
            with self.assertRaises(build.BuildError):
                manifest(rows, invalid, identity=self.identity)

    def test_aliases_and_same_kind_discriminators_survive_filtering(self):
        first = line()
        alias = mapsini.set_field(first, 'DisplayName', 'Alias (Auto Repair) |0')
        other = mapsini.set_field(first, 'TimeOfDay', 'eMissionTime_Night', quoted=False)
        records = [first, alias, other]
        config = manifest(records, identity=self.identity)['config']
        self.assertEqual(config['recordMissions'], [[0, 1], [2]])
        self.assertEqual([mapsini.field(r, 'DisplayName') for r in config['maps']],
                         ['NorthQuay (Pier 7, Abduction) |0', 'NorthQuay (Pier 7, Abduction 2) |0'])
        last = manifest(records, [dict(record=2)], identity=self.identity)['config']
        self.assertEqual(last['maps'], config['maps'][1:])
        self.assertEqual(last['recordMissions'], [[2]])
        self.assertEqual(map_identity.preview(records, OUT)['rows'][2]['display'], 'NorthQuay (Auto Repair, Abduction 2) |0')

    def test_added_generic_mission_drops_a_raid_label_and_preserves_needed_streams(self):
        talk = 'EWI_ExaltHQAssault_Stream'
        source = line('EWI_ExaltHQAssault', 'Exalt Headquarters Assault', 'ExaltRaid', streams=(talk, 'CIN_FastropeIntros'))
        only_added = [dict(kind='Abduction')]
        changed = manifest([source], only_added, identity=self.identity, leave_out=[talk])['config']
        self.assertEqual(changed['recordMissions'], [['Abduction']])
        self.assertEqual(mapsini.slot_streams(changed['maps'][0]), ['CIN_FastropeIntros'])
        self.assertEqual(mapsini.field(changed['maps'][0], 'DisplayName'), 'NorthQuay (Pier 7, Abduction) |0')

    def test_new_map_can_keep_or_replace_abduction_with_independent_missions(self):
        source = line('Fresh', 'Abduction')
        extras = [dict(kind=k) for k in ('TerrorSite', 'CaptureAndHold', 'CovertOpsExtraction')]
        for selected in ([dict(record=0)], [dict(record=0), *extras], extras, extras[:1]):
            with self.subTest(selected=selected):
                package = manifest([source], selected, blank=True, identity=self.identity, intros={INTRO: OWN}, lwr=True)
                package.update(mapIdentity=self.identity, blankBase=dict(version=2))
                package['source'].update(imported=True, records=[source])
                ids = [e.get('kind', 0) for e in selected]
                self.assertEqual(package['config']['recordMissions'], [[key] for key in ids])
                campaign = installs.rotation_plan([], package, pack=True)
                lines = campaign['block'][1:]
                self.assertEqual(len(lines), len(ids))
                self.assertEqual([r['MapFamily'] for r in packed(lines)], [OUT] * len(ids))
                for key, row, built in zip(ids, lines, package['config']['maps']):
                    kind = key or 'Abduction'
                    donor = missions.donor_streams().get(kind)
                    self.assertEqual(missions.kind_key(row.decode('latin-1')), kind)
                    self.assertEqual(mapsini.unquoted(row, 'bInRotation'), 'True')
                    self.assertEqual(mapsini.slot_streams(row.decode('latin-1')), [OWN] + ([donor] if donor else []))
                    played, picked, _, own = installs.build_record(package, [], key)
                    self.assertEqual((picked, own, played.decode('latin-1')), (key, True, built))

    def test_new_map_keeps_its_single_source_template_and_independent_restrictions(self):
        source = line('Fresh', 'Abduction')
        with self.assertRaises(build.BuildError):
            manifest([source], blank=True)
        for rows in ([line('CB2_MP_Blank', mission='MPDeathmatch')], [line('Fresh', mission='TerrorSite')],
                     [source, line('Fresh', mission='TerrorSite')]):
            with self.subTest(rows=rows), self.assertRaisesRegex(build.BuildError, 'Abduction record'):
                manifest(rows, [dict(kind='TerrorSite')], blank=True, identity=self.identity)
        for selected in ([], [dict(record=1)], [dict(kind='Crash')], [dict(kind='LandedUFO', ship='11')],
                         [dict(kind='Crash', ship=ship) for ship in missions.UFO_TYPES[:2]]):
            with self.subTest(selected=selected), self.assertRaises(build.BuildError):
                manifest([source], selected, blank=True, identity=self.identity, lwr=True)

    def test_new_map_ufo_words_are_stable_and_match_the_ship_in_build_and_pack(self):
        source = line('Fresh', 'Abduction', tail=' |6')
        for kind, action in (('Crash', 'Crashed'), ('LandedUFO', 'Landed')):
            for n, name in enumerate(('Small Scout', 'Large Scout', 'Abductor', 'Supply Ship', 'BattleShip', 'Overseer Ship'), 4):
                ship = pack_lines.SHIPS[n]
                if n == 5 and kind == 'Crash':
                    name = 'Destroyer Ship'
                selected = [dict(kind=kind, ship=ship)]
                for policy in (self.identity, dict(mode='independent')):
                    with self.subTest(kind=kind, ship=ship, policy=policy):
                        config = manifest([source], selected, blank=True, identity=policy, lwr=True)['config']
                        row, = config['identity']['rows']
                        expected = f"{OUT} ({policy.get('title', 'Site')}, {action} {name} UFO) |6"
                        self.assertEqual((row['ship'], row['display'], row['markers']), (ship, expected, []))
                        self.assertTrue(row['inRotation'])
                        self.assertEqual(bool(config['identity']['warnings']), n == 9 and kind == 'LandedUFO')
                        built, = config['maps']
                        self.assertEqual(mapsini.field(built, 'DisplayName'), expected)
                        self.assertEqual(mapsini.unquoted(built, 'ShipType'), ship)
                        packed_row, = packed([built])
                        self.assertEqual((packed_row['DisplayName'], packed_row['ShipType']), (expected, n))
                ew = map_identity.preview([line('Fresh', 'Abduction', tail='')], OUT, self.identity, selected, blank=True)
                self.assertTrue(ew['ok'], ew['errors'])
                self.assertNotIn('|', ew['rows'][0]['display'])
                self.assertFalse(ew['warnings'])

    def test_new_map_bomb_marker_is_trusted_only_on_the_added_lwr_bomb(self):
        source = line('Fresh', 'Abduction', tail=' |5')
        bomb = dict(kind='Special/Bomb')
        selected = [dict(record=0), bomb, dict(kind='Crash', ship='eShip_UFOAbductor')]
        config = manifest([source], selected, blank=True, identity=self.identity, lwr=True)['config']
        self.assertEqual([r['markers'] for r in config['identity']['rows']], [[], ['_Bomb'], []])
        self.assertEqual([r['inRotation'] for r in config['identity']['rows']], [True, False, True])
        _, record, _ = config['maps']
        self.assertEqual(mapsini.field(record, 'DisplayName'), 'NorthQuay_Bomb (Pier 7, Council bomb) |5')
        self.assertEqual(mapsini.field(record, 'Name'), OUT)
        self.assertEqual(mapsini.slot_streams(record), [INTRO, missions.BOMB_STREAM])
        self.assertEqual(mapsini.unquoted(record, 'CouncilType'), 'eFCMType_Bomb')
        self.assertEqual(mapsini.unquoted(record, 'ShipType'), 'eShip_None')
        with self.assertRaisesRegex(build.BuildError, 'Plain Enemy Within'):
            manifest([source], [bomb], blank=True, identity=self.identity, lwr=False)
        for entry in selected[1:]:
            self.assertFalse(map_identity.preview([source], OUT, self.identity, [entry], lwr=True)['ok'])
            for output in ('Pier_Bomb', 'NorthTempleShip'):
                self.assertFalse(map_identity.preview([source], output, self.identity, [entry], blank=True, lwr=True)['ok'])
            for bad in (line('EWI_MeldTutorial'), line(rotation=False), line(ship='11'), line(text='Small Scout')):
                self.assertFalse(map_identity.preview([bad], OUT, self.identity, [entry], blank=True, lwr=True)['ok'])

    def test_new_map_ufo_titles_cannot_identify_a_different_long_war_ship(self):
        for title in ('Crashed Fighter', 'Old Raider Road', 'The Harvester Farm', 'The Terror Ship Site',
                      'Landed Transport', 'Landed Terrorship', 'Old Assault Carrier'):
            option = dict(self.identity, title=title)
            selected = [dict(kind='Crash', ship='eShip_UFOSmallScout')]
            self.assertFalse(map_identity.preview([line()], OUT, option, selected, blank=True, lwr=True)['ok'], title)
            self.assertTrue(map_identity.preview([line()], OUT, option, [dict(record=0)], blank=True, lwr=True)['ok'])

    def test_new_map_compiler_uses_its_template_when_only_terror_is_selected(self):
        import new_map
        recipe = dict(version=2, game='lwr', grid=[54, 54, 12], ground='flat', mission='Abduction',
                      inputs={key: 'a' * 64 for key in new_map.INPUTS})
        name = new_map.source_name(recipe)
        doc = editor_fixtures.document(schemaVersion=21, mapIdentity=self.identity, blankBase=recipe,
                                       source=new_map._source(name, editor_fixtures.SHA), missions=[dict(kind='TerrorSite')])
        source = line(name, 'Abduction')
        scene = dict(editor_fixtures.scene(), name=name, objects=[],
                     missions=[dict(kind='Abduction', type='Abduction', display=mapsini.field(source, 'DisplayName'))])
        with tempfile.TemporaryDirectory() as root, mock.patch.object(new_map.map_sources, 'records_of', return_value=[source]):
            library = compiler.Library(root, Path(root))
            spec, report = compiler.compile_project(doc, scene, library=library)
            self.assertTrue(report['ok'], report['errors'])
            self.assertEqual(report['missions'], doc['missions'])
            self.assertEqual([row['kind'] for row in report['mapIdentity']['rows']], ['TerrorSite'])
            operative = dict(actor=editor_fixtures.PL + 'XComSpawnPoint_7', actorClass='XComSpawnPoint',
                             kind='operative', location=[48, 48, 64], rotation=[0, 0, 0], unitType=10)
            for kind in ('CaptureAndHold', 'CovertOpsExtraction'):
                # Accept the independent name, but refuse an EXALT stream without its operative placed.
                scene['donors'] = {kind: dict(stream=missions.donor_streams()[kind], missionObjects=[operative])}
                unplaced = dict(doc, missions=[dict(kind=kind)])
                spec, report = compiler.compile_project(unplaced, scene, library=library)
                self.assertIsNone(spec, report['errors'])
                self.assertIn('mission-exalt-needs', editor_fixtures.codes(report))
                self.assertNotIn('map-identity', editor_fixtures.codes(report))

    def test_compiler_checks_the_actual_record_and_detects_a_stale_export(self):
        doc = editor_fixtures.document(schemaVersion=21, mapIdentity=self.identity)
        row = line('URB_Bar')
        scene = dict(editor_fixtures.scene(), missions=[dict(kind='Abduction', type='Abduction',
                                                             label='Abduction', display=mapsini.field(row, 'DisplayName'))])
        with tempfile.TemporaryDirectory() as root:
            game = Path(root)
            settings.game_cooked(game).mkdir(parents=True)
            cfg = settings.game_config(game)
            cfg.mkdir()
            ini = cfg / 'DefaultMaps.ini'
            ini.write_bytes(row.encode('latin-1'))
            library = compiler.Library(root, game)
            spec, report = compiler.compile_project(doc, scene, library=library)
            self.assertTrue(report['ok'], report['errors'])
            self.assertEqual(spec['objects'], [])
            self.assertEqual(report['mapIdentity']['family'], doc['output']['shipAs'])
            for changes in (dict(mapIdentity=None), dict(mapIdentity={'mode': 'other'}), dict(schemaVersion=20),
                            dict(missions=[dict(record=99)])):
                spec, report = compiler.compile_project(dict(doc, **changes), scene, library=library)
                self.assertIsNone(spec)
                self.assertIn('map-identity', editor_fixtures.codes(report))
            ini.write_bytes(row.replace('Auto Repair', 'Changed').encode('latin-1'))
            spec, report = compiler.compile_project(doc, scene, library=library)
            self.assertIsNone(spec)
            self.assertIn('Prepare', report['errors'][0]['message'])


class RecordRestrictions(unittest.TestCase):
    def test_named_and_family_checks_must_consider_the_selected_mission(self):
        for family, (value, _) in missions.COUNCIL_BY_MAP.items():
            source = line('Imported', family=family, mission='Special', council='Assault', rotation=False)
            self.assertEqual(audit.review(source, 'lwr'), ('protected', 'council family'))
            command, = missions.play_setup(source, try_untried=True)['lines']
            self.assertIn(value, command)
            self.assertFalse(missions.play_setup(mapsini.set_field(source, 'MapFamily', OUT), try_untried=True)['lines'])
        for name in missions.NAMED_MAPS:
            self.assertEqual(audit.review(line(name), 'lwr'), ('review', 'named dependency'))
        first = mapsini.set_field(line(), 'DisplayName', installs.FIRST_MISSIONS[0])
        other = line(mission='CovertOpsExtraction', text='Covert Extraction',
                     streams=('CIN_FastropeIntros', 'URB_CommercialAlley_CovExt'))
        summary = audit.inspect_map([first, other], 'lwr', 'live', OUT)
        self.assertEqual([r['category'] for r in summary['records']], ['protected', 'candidate'])
        self.assertEqual(summary['records'][1]['variantStreams'], ['CIN_FastropeIntros_NorthQuay', 'URB_CommercialAlley_CovExt'])

    def test_raid_kept_and_replaced_by_an_added_abduction(self):
        stream = 'EWI_ExaltHQAssault_Stream'
        raid = line('EWI_ExaltHQAssault', 'Exalt Headquarters Assault', 'ExaltRaid', tail='',
                    streams=(stream, 'CIN_FastropeIntros'))
        self.assertEqual(audit.review(raid, 'lwr'), ('protected', 'scripted mission'))
        package = manifest([raid], [dict(record=0), dict(kind='Abduction')], leave_out=[stream])
        c = package['config']
        kept, added = c['maps']
        self.assertEqual(c['recordMissions'], [[0], ['Abduction']])
        self.assertIn('Exalt Headquarters Assault', mapsini.field(kept, 'DisplayName'))
        self.assertEqual(mapsini.field(added, 'DisplayName'), 'NorthQuay (Abduction)')
        self.assertIn(stream, mapsini.slot_streams(kept))
        self.assertEqual(mapsini.slot_streams(added), ['CIN_FastropeIntros'])
        plan = installs.rotation_plan([raid.encode('latin-1')], package)
        self.assertTrue(plan['missions'][1]['added'])
        self.assertFalse(plan['missions'][1]['byName'])
        self.assertEqual(missions.kind_key(plan['block'][2]), 'Abduction')
        temple = editor_fixtures.record('templeship').decode('latin-1')
        self.assertEqual(audit.review(temple, 'lwr')[0], 'protected')
        self.assertIn('TempleShip', mapsini.field(manifest([temple])['config']['maps'][0], 'DisplayName'))

    def test_bomb_marker_once_and_campaign_availability_by_flavour(self):
        for output in (OUT, OUT + '_Bomb'):
            m = manifest([line()], [dict(kind='Special/Bomb')], output=output)
            record, = m['config']['maps']
            self.assertEqual(mapsini.field(record, 'DisplayName').count('_Bomb'), 1)
            self.assertIn(missions.BOMB_STREAM, mapsini.slot_streams(record))
            plan = installs.rotation_plan([line().encode('latin-1')], m)
            self.assertEqual(audit.review(record, 'lwr')[0], 'review')
            self.assertEqual(audit.review(record, 'ew')[0], 'protected')
            self.assertIn('extra bomb', installs.mission_warnings(plan['missions'], BASE, 'additional', lwr=True)[0])
            self.assertIn('never picked', installs.mission_warnings(plan['missions'], BASE, 'additional', lwr=False)[0])

    def test_named_and_numeric_ufo_fields_through_build_and_pack(self):
        names = ('Small Scout', 'Large Scout', 'Abductor', 'Supply Ship', 'Battleship', 'Overseer Ship')
        numeric = ('Fighter', 'Raider', 'Harvester', 'Terror Ship', 'Assault Carrier')
        for kind, action in (('Crash', 'Crashed'), ('LandedUFO', 'Landed')):
            for number, label in enumerate(names + numeric, 4):
                ship = pack_lines.SHIPS[number] if number < 10 else str(number)
                with self.subTest(kind=kind, ship=ship):
                    if kind == 'Crash' and number == 5:
                        label = 'Destroyer Ship'
                    if number < 10:
                        selected = [dict(kind=kind, ship=ship)]
                        self.assertEqual(missions.added_words(selected[0]), f'{action} {label} UFO')
                        made, = manifest([line()], selected)['config']['maps']
                        self.assertIn(f'{action} {label} UFO', mapsini.field(made, 'DisplayName'))
                    source = line('Woods', f'{action} {label} - Woods', kind, tail=' |6', ship=ship)
                    self.assertEqual(audit.review(source, 'lwr')[0], 'review')
                    if number >= 10:
                        self.assertEqual(audit.review(source, 'ew')[0], 'unknown')
                    result, = packed(manifest([source])['config']['maps'])
                    self.assertEqual(result['ShipType'], number)
                    self.assertEqual(result['DisplayName'], f'NorthQuay ({action} {label} - Woods) |6')

    def test_duplicate_display_and_normalised_ship_are_the_pack_key(self):
        original = line('Woods', 'Crashed Destroyer Ship', 'Crash', tail=' |5', ship='eShip_UFOLargeScout')
        folded = mapsini.set_field(original, 'DisplayName', mapsini.field(original, 'DisplayName').upper())

        def notes(ship):
            other = mapsini.set_field(folded, 'ShipType', ship, quoted=False)
            return manager._pack_notes([original, other], [], None, 'Example')

        self.assertTrue(any('one ShipType' in n for n in notes('5')))
        self.assertEqual(notes('11'), [])

    def test_unresolved_missions_stay_identifiable_without_guessing_a_ship(self):
        for row in (line(mission='Custom'), line(mission='Crash', ship='15'), line(mission='Crash', ship='eShip_Other'),
                    line().replace('bInRotation=True,', ''), line().replace('MapFamily=', 'CustomFamily=')):
            self.assertEqual(audit.inspect_record(row, 'lwr')['category'], 'unknown')
        custom = line(mission='Custom', ship='15')
        built, = manifest([custom])['config']['maps']
        self.assertEqual(missions.kind_key(built), 'Custom')
        self.assertEqual(mapsini.unquoted(built, 'ShipType'), '15')

    def test_own_intro_and_template_index_for_an_import(self):
        base = 'Harbour'
        own = INTRO + '_' + base
        rows = [line(base, 'Terror', 'TerrorSite', streams=(own,)), line(base, streams=(own,))]
        summary = audit.inspect_map(rows, 'lwr', 'imported', OUT)
        self.assertEqual(summary['template'], 1)
        self.assertEqual(summary['introCopies'], {own: OWN})
        for record in summary['records']:
            self.assertTrue(record['ownIntro'])
            self.assertEqual(record['variantStreams'], [OWN])
            self.assertEqual(record['category'], 'review')
