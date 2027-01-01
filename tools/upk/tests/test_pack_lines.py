"""A map pack's lines (pack_lines.py): ini lines parsed and typed, the check that leaves out a line the game can't
read, a map line written as text, the pack's XComLWRMapPacks.ini written byte for byte and read back with the problems
that make the game read nothing, LWR's guide's full example, and, when an LWR install is configured, every map and
landing line of that install through the check and the packs installed in it through the writer."""
import os
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import pack_lines  # noqa: E402
from pack_lines import LineError, check_lines, ini_text, map_line, map_text, parse_record, read_ini, zone_line  # noqa: E402

MARKET = ('Maps=( MapFamily="EXP_Market", Name="EXP_Market", DisplayName="EXP_Market (Example Night Market) |0", '
          'MissionType=eMission_Abduction, bInRotation=True, TimeOfDay=eMissionTime_Night, ShipType=eShip_None, '
          'eRegion=eMissionRegion_None, CouncilType=eFCMType_None, NewMap=True, InitialChance=20, InitialGain=1.04, '
          'DynamicAliens[0]=eChar_None, DynamicAliens[1]=eChar_None, StreamingMaps[0]=( MapName="CIN_DropshipIntros", '
          'Loc=( X=0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) ), StreamingMaps[5]=( MapName="patch_hide", '
          'Loc=( X=-0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) ) )')
FARM = ('Maps=(MapFamily="CSmallScout_Farm_2001",Name="EXP_Farm",DisplayName="EXP_Farm (Crashed Small Scout - A Farm) |6",'
        'MissionType=eMission_Crash,bInRotation=false,TimeOfDay=eMissionTime_Day,ShipType=eShip_UFOSmallScout,'
        'ERegion=eMissionRegion_None,DynamicAliens[1]=eChar_Sectoid,StreamingMaps[1]=(MapName="patch_EXP_Farm"))')
ZONE = 'LZArray=(MapName="EXP_Market",ESpawnLoc=ESL_Normal,StartLoc=(X=719,Y=-1681,Z=64),StartDir=ELZD_North)'
ZONE_FULL = ('LZArray=(MapName="EXP_Farm",MissionType=eMission_Crash,CouncilType=eFCMType_None,ESpawnLoc=ESL_Alt,'
             'StartLoc=(X=-1536,Y=960.5,Z=64),StartDir=ELZD_East,AltSpawnLoc=(X=1,Y=2,Z=3),AltSpawnDir=ELZD_West)')
PICTURE = 'Pictures=(Map="EXP_Farm", Picture="UILibrary_MapImages.CAbductor_Cliffside")'
INFO = 'MapInfo=(Map="EXP_Market", Key="AlienDensity", Value="Moderate")'

# LWR's guide (LWR Map Packs Guide.txt, FULL PACK EXAMPLE, betas 18 and 19 alike): the pack's ini as it gives it
_STREAMS = ('StreamingMaps[0]=( MapName="CIN_DropshipIntros", Loc=( X=0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) ), '
            'StreamingMaps[5]=( MapName="patch_hide_randomized_objects", Loc=( X=0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) ) )')
GUIDE = [
    '[XComMutator.LWRMapPacks]',
    '; ===== Example Pack 1.0 (by YourName) =====',
    '; --- EXP_Market: night market, abductions (picture: EXP_Market_Picture.upk) ---',
    '+Maps=( MapFamily="EXP_Market", Name="EXP_Market", DisplayName="EXP_Market (Example Pack Night Market) |0", '
    'MissionType=eMission_Abduction, bInRotation=True, TimeOfDay=eMissionTime_Night, ShipType=eShip_None, '
    'eRegion=eMissionRegion_None, CouncilType=eFCMType_None, NewMap=True, InitialChance=20, InitialGain=1.04, '
    'DynamicAliens[0]=eChar_None, DynamicAliens[1]=eChar_None, ' + _STREAMS,
    '+LZArray=(MapName="EXP_Market",ESpawnLoc=ESL_Normal,StartLoc=(X=719,Y=-1681,Z=64),StartDir=ELZD_North)',
    '+LZArray=(MapName="EXP_Market",ESpawnLoc=ESL_Normal,StartLoc=(X=-2065,Y=1583,Z=64),StartDir=ELZD_South)',
    '+MapInfo=(Map="EXP_Market", Key="AlienDensity", Value="Moderate")',
    '; --- EXP_Farm: crashed Abductor in farmland (picture borrowed) ---',
    '+Maps=( MapFamily="EXP_Farm", Name="EXP_Farm", DisplayName="EXP_Farm (Example Pack Crashed Abductor Farmland) |5", '
    'MissionType=eMission_Crash, bInRotation=True, TimeOfDay=eMissionTime_Day, ShipType=eShip_UFOAbductor, '
    'eRegion=eMissionRegion_None, CouncilType=eFCMType_None, NewMap=True, InitialChance=20, InitialGain=1.04, '
    'DynamicAliens[0]=eChar_None, DynamicAliens[1]=eChar_None, ' + _STREAMS,
    '+Pictures=(Map="EXP_Farm", Picture="UILibrary_MapImages.CAbductor_Cliffside")',
    '+LZArray=(MapName="EXP_Farm",ESpawnLoc=ESL_Normal,StartLoc=(X=-1536,Y=960,Z=64),StartDir=ELZD_East)',
    '+LZArray=(MapName="EXP_Farm",ESpawnLoc=ESL_Normal,StartLoc=(X=1824,Y=-672,Z=64),StartDir=ELZD_West)',
    '+LZArray=(MapName="EXP_Farm",ESpawnLoc=ESL_Normal,StartLoc=(X=96,Y=2208,Z=64),StartDir=ELZD_South)',
    '; ===== end Example Pack =====',
]


class Lines(unittest.TestCase):
    def test_a_map_line_is_parsed(self):
        record = parse_record(MARKET)
        self.assertEqual(record.kind, 'Maps')
        self.assertEqual(record.fields['DisplayName'], 'EXP_Market (Example Night Market) |0')
        self.assertEqual(record.fields['DynamicAliens'], {0: 'eChar_None', 1: 'eChar_None'})
        self.assertEqual(sorted(record.fields['StreamingMaps']), [0, 5])
        self.assertEqual(record.fields['StreamingMaps'][5]['MapName'], 'patch_hide')

    def test_keys_are_read_without_regard_to_capitals(self):
        record = parse_record(FARM)
        self.assertEqual(record.fields['eRegion'], 'eMissionRegion_None')
        self.assertNotIn('ERegion', record.fields)
        self.assertEqual(parse_record('+lzarray=(mapname="A",startloc=(x=1,y=2,z=3),startdir=ELZD_North)').fields,
                         {'MapName': 'A', 'StartLoc': {'X': '1', 'Y': '2', 'Z': '3'}, 'StartDir': 'ELZD_North'})

    def test_other_lines_are_no_records(self):
        for text in ('', '; Maps=( Name="X" )', '[XComGame.XComMapManager]', 'MapsVersion=3', b';Maps=(Name="X")'):
            self.assertIsNone(parse_record(text), text)

    def test_a_broken_record_is_refused(self):
        for text in ('Maps=( Name="X', 'Maps=( Name= )', 'Maps=( Name="X", ', 'Maps=( ="X" )'):
            with self.subTest(text), self.assertRaises(LineError): parse_record(text)

    def test_a_map_line_has_every_field(self):
        line = map_line(parse_record(FARM).fields)
        self.assertEqual(line['ShipType'], 4)
        self.assertIs(line['bInRotation'], False)
        self.assertIs(line['NewMap'], True)
        self.assertEqual((line['InitialChance'], round(line['InitialGain'], 4)), (20.0, 1.04))
        self.assertEqual((line['TimeOfDay'], line['CouncilType']), ('eMissionTime_Day', 'eFCMType_None'))
        self.assertEqual(line['DynamicAliens'], ['eChar_None', 'eChar_Sectoid'])
        # slot 1 used, slot 0 not: an empty element holds slot 0's place
        self.assertEqual([s['MapName'] for s in line['StreamingMaps']], ['', 'patch_EXP_Farm'])
        self.assertEqual(map_line(line), line)

    def test_a_gap_in_the_streamed_maps_is_filled(self):
        streams = map_line(parse_record(MARKET).fields)['StreamingMaps']
        self.assertEqual([s['MapName'] for s in streams], ['CIN_DropshipIntros', '', '', '', '', 'patch_hide'])
        self.assertEqual(streams[2], dict(MapName='', Loc=(0.0, 0.0, 0.0), Rot=(0, 0, 0)))

    def test_ship_types(self):
        self.assertEqual([pack_lines.ship_number(v) for v in ('eShip_None', 'eship_ufoethereal', '12', 7)], [0, 9, 12, 7])
        with self.assertRaises(LineError): pack_lines.ship_number('eShip_Nothing')

    def test_a_zone_line_has_every_field(self):
        self.assertEqual(zone_line(parse_record(ZONE).fields),
                         dict(MapName='EXP_Market', MissionType='eMission_None', CouncilType='eFCMType_None',
                              StartLoc=(719.0, -1681.0, 64.0), StartDir='ELZD_North', ESpawnLoc='ESL_Normal',
                              AltSpawnLoc=(0.0, 0.0, 0.0), AltSpawnDir='None'))

    def test_a_map_line_written_as_text_reads_back_the_same(self):
        for text in (MARKET, FARM):
            written = map_text(parse_record(text).fields)
            self.assertEqual(map_line(parse_record(written).fields), map_line(parse_record(text).fields), written)
        written = map_text(parse_record(FARM).fields)
        self.assertIn('ShipType=eShip_UFOSmallScout', written)
        self.assertIn('StreamingMaps[1]=( MapName="patch_EXP_Farm"', written)
        self.assertNotIn('StreamingMaps[0]', written)                    # an empty slot is not written
        self.assertIn('ShipType=12', map_text(dict(Name='X', ShipType='12')))   # Long War's own UFOs as numbers
        self.assertIn('InitialGain=1.04,', written)


class Check(unittest.TestCase):
    def test_the_lines_are_typed_by_kind_and_other_lines_passed_over(self):
        held, notes = check_lines([MARKET, '; a comment', ZONE, '+' + FARM, PICTURE, ZONE_FULL, INFO, '[Section]'])
        self.assertEqual(notes, [])
        self.assertEqual(held['Maps'], [map_line(parse_record(MARKET).fields), map_line(parse_record(FARM).fields)])
        self.assertEqual(held['Pictures'], [dict(Map='EXP_Farm', Picture='UILibrary_MapImages.CAbductor_Cliffside')])
        self.assertEqual(held['LZArray'][1]['StartLoc'], (-1536.0, 960.5, 64.0))
        self.assertEqual(held['MapInfo'], [dict(Map='EXP_Market', Key='AlienDensity', Value='Moderate')])

    def test_a_line_the_game_cant_read_is_refused_with_why(self):
        """Review finding 44: each is a LineError (a ValueError, which the pack export reports for its project), not an
        error of another kind, a huge line or one read a character at a time."""
        for text in ('Maps=( Name="X", InitialChance=abc )', 'Maps=( Name="X", InitialGain=1e300 )',
                     'Maps=( Name="X", ShipType=99999999999 )',
                     'Maps=( Name="X", StreamingMaps[0]=( MapName="A", Rot=( Pitch=inf ) ) )',
                     'Maps=( Name="X", StreamingMaps[100000]=( MapName="A" ) )', 'Maps=( Name="X", StreamingMaps="XY" )',
                     'Maps=( Name="X", StreamingMaps=( MapName="A" ) )', 'Maps=( Name="X", DynamicAliens[2]=eChar_Sectoid )',
                     'LZArray=( MapName="X", StartLoc=( X=nope ) )'):
            with self.subTest(text), self.assertRaises(LineError): check_lines([text])
        # the highest slot taken, and one alien with no slot is slot 0, as the ini reads it
        line = map_line(parse_record(f'Maps=( Name="X", StreamingMaps[{pack_lines.MAX_STREAM_SLOT}]=( MapName="A" ) )').fields)
        self.assertEqual(len(line['StreamingMaps']), pack_lines.MAX_STREAM_SLOT + 1)
        self.assertEqual(map_line(parse_record('Maps=( Name="X", DynamicAliens=eChar_Sectoid )').fields)['DynamicAliens'],
                         ['eChar_Sectoid', 'eChar_None'])

    def test_an_unknown_key_is_named(self):
        held, notes = check_lines(['Maps=( Name="X", Colour=Red )'])
        self.assertEqual(notes, ['Maps line X: LWR\'s line has no field Colour, which the game passes over'])
        self.assertEqual(held['Maps'][0]['Name'], 'X')

    def test_map_info_lwr_does_not_know_is_named(self):
        self.assertEqual(pack_lines.info_text('EXP_Market', 'AlienDensity', 'Moderate'), INFO)    # as LWR's guide writes it
        held = dict(MapInfo=[dict(Map='A', Key='AlienDensity', Value='Heavy'), dict(Map='A', Key='AlienDensity', Value='Huge'),
                             dict(Map='A', Key='HoldTheLine', Value='Never'), dict(Map='B', Key='Weather', Value='Rain')])
        self.assertEqual(pack_lines.info_warnings(held), ['map info of A: AlienDensity is Light, Moderate, Heavy or Swarming, not Huge',
                                                          'map info of A: HoldTheLine is No or Yes, not Never',
                                                          'map info of B: LWR has no key Weather'])

    def test_enum_warnings(self):
        held, _ = check_lines([MARKET, FARM, ZONE_FULL])
        enums = dict(EMissionType=['eMission_None', 'eMission_Abduction'], ECharacter=['eChar_None'])
        self.assertEqual(pack_lines.enum_warnings(held, enums),
                         ['EXP_Farm (Crashed Small Scout - A Farm) |6: the game has no EMissionType eMission_Crash',
                          'EXP_Farm (Crashed Small Scout - A Farm) |6: the game has no ECharacter eChar_Sectoid',
                          'landing zone of EXP_Farm: the game has no EMissionType eMission_Crash'])


class Ini(unittest.TestCase):
    def test_workshop_build_details_are_optional_and_never_parsed_as_new_lines(self):
        for revision, version in ((None, None), (False, 'unknown'), (-1, {'old': 1}),
                                  ('4"', '1.0.0"\r\n+Maps=(Name="Other")')):
            with self.subTest(revision=revision, version=version):
                lines = pack_lines.workshop_lines('EXP_Market', 'Markets', 9, revision, version)
                data = ini_text([('Market', [MARKET, INFO] + lines)], 'Markets v9')
                self.assertEqual(pack_lines.workshop_info(read_ini(data)), [
                    dict(map='EXP_Market', packName='Markets', packVersion='9', mapRevision=None, buildVersion=None)])
                self.assertEqual(len(lines), 2)

    def test_diagnostics_follow_the_file_and_do_not_hide_unrecognised_gameplay_keys(self):
        lines = [MARKET, FARM, INFO, pack_lines.info_text('exp_market', 'workshopmaprevision', '12'),
                 pack_lines.info_text('EXP_Farm', 'WorkshopMapRevision', '0'),
                 pack_lines.info_text('EXP_Farm', 'WorkshopWeather', 'Snow')]
        data = ini_text([('Maps', lines)], 'Maps')
        rows = pack_lines.workshop_info(read_ini(data))
        self.assertEqual([(r['map'], r['mapRevision']) for r in rows], [('EXP_Market', '12'), ('EXP_Farm', '0')])
        self.assertEqual(pack_lines.info_warnings(check_lines(lines)[0]),
                         ['map info of EXP_Farm: LWR has no key WorkshopWeather'])

    def test_the_ini_byte_for_byte(self):
        data = ini_text([('EXP_Market: Night market', [ZONE, INFO, MARKET]), ('EXP_Farm: Farm', [ZONE_FULL, PICTURE, FARM])],
                        'Example v2 by Someone', ['Made with the XCOM Map Workshop'])
        want = '\r\n'.join(['[XComMutator.LWRMapPacks]', '; ===== Example v2 by Someone =====', '; Made with the XCOM Map Workshop',
                            '; --- EXP_Market: Night market ---', '+' + MARKET, '+' + ZONE, '+' + INFO,
                            '; --- EXP_Farm: Farm ---', '+' + FARM, '+' + PICTURE, '+' + ZONE_FULL,
                            '; ===== end Example v2 by Someone =====']) + '\r\n'
        self.assertEqual(data, want.encode('ascii'))
        self.assertTrue(data.startswith(b'[XComMutator.LWRMapPacks]\r\n'))          # no byte order mark
        self.assertTrue(data.endswith(b'\r\n'))
        self.assertNotIn(b'\n', data.replace(b'\r\n', b''))

    def test_a_line_keeps_its_spacing_and_its_plus(self):
        spaced = 'Maps=( MapFamily="URB_Bar",\t\tName="Bar2",   DisplayName="Bar2 (B) |0" ) '
        data = ini_text([('Bar2', ['+' + spaced, PICTURE])], 'P')
        self.assertIn(b'\r\n+' + spaced.encode() + b'\r\n', data)
        self.assertNotIn(b'++', data)

    def test_what_the_ini_cant_hold_is_refused(self):
        for groups, title in (([('A', [MARKET + '\n' + ZONE])], 'P'), ([('A', [MARKET])], 'P\r\nQ'),
                              ([('A\nB', [MARKET])], 'P'), ([('A', ['; a comment'])], 'P'), ([('A', ['Name=X'])], 'P'),
                              ([('A', ['.' + MARKET])], 'P')):
            with self.subTest(groups=groups, title=title), self.assertRaises(LineError): ini_text(groups, title)
        # a name that is not ASCII in a comment is written with ?
        self.assertIn(b'; ===== Caf? v1 =====', ini_text([], 'Café v1'))

    def test_the_ini_reads_back(self):
        data = ini_text([('EXP_Market', [MARKET, ZONE, INFO]), ('EXP_Farm', [FARM, PICTURE, ZONE_FULL])], 'P')
        held = read_ini(data)
        self.assertEqual(held['problems'], [])
        self.assertEqual(held['lines'], [MARKET, ZONE, INFO, FARM, PICTURE, ZONE_FULL])
        self.assertEqual([m['Name'] for m in held['maps']], ['EXP_Market', 'EXP_Farm'])
        self.assertEqual((len(held['pictures']), len(held['zones']), len(held['info'])), (1, 2, 1))

    def test_what_makes_the_game_read_nothing_is_named(self):
        good = ini_text([('EXP_Market', [MARKET, ZONE])], 'P')
        for data, problem in ((b'\xef\xbb\xbf' + good, 'byte order mark'),
                              (good.decode().encode('utf-16'), 'byte order mark'),
                              (good.replace(b'[XComMutator.LWRMapPacks]', b'[XComMutator.Something]'), 'first line'),
                              (good.replace(b'+LZArray', b'LZArray'), 'no + in front'),
                              (good + b'+Maps=( Name="X\r\n', 'can\'t be read'),
                              (good + b'[Other]\r\n+Maps=( Name="Y" )\r\n', 'other than')):
            with self.subTest(problem):
                problems = read_ini(data)['problems']
                self.assertTrue(any(problem in p for p in problems), problems)
        self.assertEqual(len(read_ini(good.replace(b'+LZArray', b'LZArray'))['zones']), 0)
        self.assertEqual([m['Name'] for m in read_ini(good + b'[Other]\r\n+Maps=( Name="Y" )\r\n')['maps']], ['EXP_Market'])
        self.assertEqual(len(read_ini(b'\xef\xbb\xbf' + good)['maps']), 1)        # the lines are still listed

    def test_lwrs_guide_example(self):
        data = ('\r\n'.join(GUIDE) + '\r\n').encode('ascii')
        held = read_ini(data)
        self.assertEqual(held['problems'], [])
        self.assertEqual((len(held['maps']), len(held['pictures']), len(held['zones']), len(held['info'])), (2, 1, 5, 1))
        typed, notes = check_lines(held['lines'])
        self.assertEqual(notes, [])
        self.assertEqual([m['ShipType'] for m in typed['Maps']], [0, 6])
        self.assertEqual(pack_lines.info_warnings(typed), [])
        # the guide's lines, grouped by map, written again: the same data lines in the same order
        groups = [('EXP_Market', held['lines'][:4]), ('EXP_Farm', held['lines'][4:])]
        again = read_ini(ini_text(groups, 'Example Pack 1.0 (by YourName)'))
        self.assertEqual(again['lines'], held['lines'])
        self.assertEqual([l for l in GUIDE if l.startswith('+')],
                         [l for l in ini_text(groups, 'X').decode('ascii').split('\r\n') if l.startswith('+')])


def install_folder():
    try:
        from settings import game_install, game_kind, load_settings
        game, _ = game_install(load_settings())
    except (OSError, ValueError, ImportError):
        return None
    if game is None or game_kind(game) != 'lwr': return None
    return Path(game) / 'XEW' / 'XComGame'


INSTALL = install_folder()
CONFIG = INSTALL / 'Config' if INSTALL and (INSTALL / 'Config' / 'DefaultMaps.ini').is_file() else None


@unittest.skipUnless(CONFIG, 'no LWR install configured')
class Install(unittest.TestCase):
    def _records(self, name, kind):
        path = CONFIG / name
        if not path.is_file(): self.skipTest(f'the install has no {name}')
        records = [parse_record(line) for line in path.read_bytes().decode('latin-1').splitlines()]
        return [r.fields for r in records if r is not None and r.kind == kind]

    def test_every_map_and_landing_line_passes_the_check(self):
        lines = [l for name in ('DefaultMaps.ini', 'DefaultLZMutator.ini') if (CONFIG / name).is_file()
                 for l in (CONFIG / name).read_bytes().decode('latin-1').splitlines() if not l.lstrip().startswith(';')]
        held, notes = check_lines(lines)
        self.assertGreater(len(held['Maps']), 100)
        self.assertEqual(notes, [])
        self.assertEqual([m['DisplayName'] for m in held['Maps']], [f['DisplayName'] for f in self._records('DefaultMaps.ini', 'Maps')])
        # the ini's own values, not defaults standing in for them: streams as the file has them
        for m, f in zip(held['Maps'], self._records('DefaultMaps.ini', 'Maps')):
            streams = f.get('StreamingMaps') or {}
            self.assertEqual({i: s['MapName'] for i, s in enumerate(m['StreamingMaps']) if s['MapName']},
                             {i: s['MapName'] for i, s in streams.items() if s.get('MapName')}, f['Name'])

    def test_the_installs_enum_values_are_the_scripts(self):
        import script_enums
        package = CONFIG.parent / 'CookedPCConsole' / 'XComGame.upk'
        enums = {name: record['entries'] for name, record in script_enums.read(package).items() if name}
        held = dict(Maps=self._records('DefaultMaps.ini', 'Maps'), LZArray=self._records('DefaultLZMutator.ini', 'LZArray'))
        self.assertEqual(pack_lines.enum_warnings(held, enums), [])


# a game's LWRMapPacks folder whose packs the game has read: XCOM_MAP_PACKS names one, else the configured install's
PACKS = (Path(os.environ['XCOM_MAP_PACKS']) if os.environ.get('XCOM_MAP_PACKS')
         else INSTALL / 'CookedPCConsole' / 'LWRMapPacks' if INSTALL else None)
INIS = sorted(PACKS.glob('*/' + pack_lines.INI_FILE)) if PACKS and PACKS.is_dir() else []


@unittest.skipUnless(INIS, 'no map pack folder: set XCOM_MAP_PACKS to a game\'s CookedPCConsole\\LWRMapPacks, or the settings')
class InstalledPacks(unittest.TestCase):
    def test_each_packs_ini_reads_and_writes_back_line_for_line(self):
        """Each pack in the folder: its ini has no problem, its lines pass the check, and written again by ini_text its
        + lines are the file's, byte for byte, in its kinds' order (fixes batch plan B, the check before the game run:
        the game read that file)."""
        for path in INIS:
            with self.subTest(path.parent.name):
                data = path.read_bytes()
                held = read_ini(data)
                self.assertEqual(held['problems'], [])
                check_lines(held['lines'])
                written = [l for l in ini_text([(path.parent.name, held['lines'])], path.parent.name).split(b'\r\n') if l.startswith(b'+')]
                # Source packs may use LF, as read_ini accepts. Compare each record byte for byte,
                # still requiring the writer's CRLF above.
                theirs = [l for l in data.splitlines() if l.startswith(b'+')]
                theirs = sorted(theirs, key=lambda l: pack_lines.ORDER.index(parse_record(l).kind))
                self.assertEqual(len(written), len(held['lines']))
                self.assertEqual(written, theirs)


if __name__ == '__main__':
    unittest.main()
