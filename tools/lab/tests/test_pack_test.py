"""pack_test.py without the game: a pack put into a made-up lab copy's LWRMapPacks and taken out again, an old copy put
where 0.6.0 to 0.7.2 put it, the first mission pack, and a made-up Launch.log read (its lines as LWR 3.00.00 beta 19's
script and the engine's DLC finder write them)."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pack_test  # noqa: E402
import installs  # noqa: E402
import pack_lines  # noqa: E402
from pack_test import TestError  # noqa: E402

INTRO = ('Maps=( MapFamily="URB_CommercialAlley", Name="URB_CommercialAlley_EWI", DisplayName="URB_CommercialAlley_EWI '
         '(Commercial Alley Redux) |0", MissionType=eMission_Abduction, bInRotation=False, TimeOfDay=eMissionTime_Night, '
         'ShipType=eShip_None, eRegion=eMissionRegion_None, StreamingMaps[0]=( MapName="CIN_DropshipIntros" ) )')
BAR = ('Maps=( MapFamily="URB_Bar", Name="Pinkbar", DisplayName="Pinkbar (Night Bar) |0", MissionType=eMission_Abduction, '
       'bInRotation=True, TimeOfDay=eMissionTime_Night, StreamingMaps[0]=( MapName="CIN_DropshipIntros_Pinkbar" ), '
       'StreamingMaps[1]=( MapName="patch_bar" ) )')
FARM = ('Maps=( MapFamily="CSmallScout_Farm", Name="FarmTwo", DisplayName="CSmallScout_Farm (Crashed Small Scout - Farm) |6", '
        'MissionType=eMission_Crash, ShipType=eShip_UFOSmallScout, StreamingMaps[0]=( MapName="CIN_DropshipIntros_FarmTwo" ) )')
ZONE = 'LZArray=(MapName="Pinkbar",ESpawnLoc=ESL_Normal,StartLoc=(X=719,Y=-1681,Z=64),StartDir=ELZD_North)'
INFO = 'MapInfo=(Map="Pinkbar", Key="AlienDensity", Value="Moderate")'


def make_game(root, marker=True):
    game = Path(root) / 'game'
    pack_test.cooked(game).mkdir(parents=True)
    pack_test.config(game).mkdir(parents=True)
    (pack_test.cooked(game) / 'URB_Bar.upk').write_bytes(b'bar')
    (pack_test.cooked(game) / 'Voice').mkdir()
    (pack_test.cooked(game) / 'Voice' / 'Voice1.upk').write_bytes(b'voice')
    (pack_test.config(game) / 'DefaultMaps.ini').write_bytes(('[XComGame.XComMapManager]\r\n' + INTRO + '\r\n').encode())
    if marker: (game / pack_test.MARKER).write_text('copy=test\n', newline='\n')
    return game


def make_pack(root, name='TestPack', lines=(BAR, ZONE, INFO, FARM), version=1, number=42):
    """An exported pack, unzipped: pack.json, and CookedPCConsole/LWRMapPacks/<name> with its ini, a map and a README."""
    top = Path(root) / 'packs' / f'v{version}'
    folder = top / 'CookedPCConsole' / 'LWRMapPacks' / name
    folder.mkdir(parents=True)
    (folder / pack_lines.INI_FILE).write_bytes(pack_lines.ini_text([('the maps', list(lines))], f'Test Pack v{version}'))
    (folder / 'Pinkbar.upk').write_bytes(b'map %d' % version)
    (folder / 'README.txt').write_text('a pack\n', newline='\n')
    (top / 'pack.json').write_text(json.dumps(dict(schemaVersion=3, folder=name, oldCard='LWRMapPack_%04d.upk' % number,
                                                   ini=dict(file=pack_lines.INI_FILE, lines=list(lines)))), encoding='utf-8')
    return top


def quiet(*_): pass


class PutAndTake(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.game = make_game(self.temp.name)

    def test_put_then_take_leaves_the_copy_as_it_was(self):
        before = pack_test.survey(self.game, hashed=True)
        target = pack_test.put(make_pack(self.temp.name), self.game, echo=quiet)
        self.assertEqual(target, pack_test.cooked(self.game) / 'LWRMapPacks' / 'TestPack')
        self.assertEqual(sorted(p.name for p in target.iterdir()), ['Pinkbar.upk', 'README.txt', pack_lines.INI_FILE])
        self.assertTrue(pack_test.take(self.game, echo=quiet))
        self.assertEqual(pack_test.survey(self.game, hashed=True), before)
        self.assertFalse((pack_test.cooked(self.game) / 'LWRMapPacks').exists())     # made by the test: gone with it
        self.assertFalse((self.game / pack_test.NOTE).exists())

    def test_lwrmappacks_there_before_stays(self):
        other = pack_test.cooked(self.game) / 'LWRMapPacks' / 'Someone'
        other.mkdir(parents=True)
        (other / pack_lines.INI_FILE).write_bytes(pack_lines.ini_text([('x', [FARM])], 'Someone'))
        pack_test.put(make_pack(self.temp.name), self.game, echo=quiet)
        self.assertEqual([folder.name for folder, _ in pack_test.installed_packs(self.game)], ['Someone', 'TestPack'])
        self.assertTrue(pack_test.take(self.game, echo=quiet))
        self.assertEqual([p.name for p in (pack_test.cooked(self.game) / 'LWRMapPacks').iterdir()], ['Someone'])

    def test_the_pack_is_found_in_its_folder_above_it_and_in_a_zip(self):
        top = make_pack(self.temp.name)
        folder = top / 'CookedPCConsole' / 'LWRMapPacks' / 'TestPack'
        for source in (folder, top):
            pack_test.put(source, self.game, echo=quiet)
            self.assertTrue((pack_test.cooked(self.game) / 'LWRMapPacks' / 'TestPack' / 'Pinkbar.upk').is_file())
            pack_test.take(self.game, echo=quiet)
        archive = Path(self.temp.name) / 'pack.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('README.txt', 'x')
            z.write(top / 'pack.json', 'pack.json')
            for path in folder.iterdir(): z.write(path, f'CookedPCConsole/LWRMapPacks/TestPack/{path.name}')
        pack_test.put(archive, self.game, echo=quiet)
        self.assertTrue((pack_test.cooked(self.game) / 'LWRMapPacks' / 'TestPack' / pack_lines.INI_FILE).is_file())

    def test_a_newer_version_replaces_or_goes_over(self):
        pack_test.put(make_pack(self.temp.name), self.game, echo=quiet)
        there = pack_test.cooked(self.game) / 'LWRMapPacks' / 'TestPack'
        (there / 'Old.upk').write_bytes(b'old')
        newer = make_pack(self.temp.name, version=2)
        pack_test.put(newer, self.game, over=True, echo=quiet)
        self.assertEqual((there / 'Pinkbar.upk').read_bytes(), b'map 2')
        self.assertTrue((there / 'Old.upk').is_file())
        pack_test.put(newer, self.game, echo=quiet)
        self.assertFalse((there / 'Old.upk').exists())

    def test_an_old_copy_goes_where_0_7_2_put_it_with_its_card(self):
        """--old-place: the folder in CookedPCConsole itself, without the ini, with a stand-in named as the pack's
        old card (what Install.cmd looks for); take removes it too."""
        target = pack_test.put(make_pack(self.temp.name, number=4242), self.game, old_place=True, echo=quiet)
        self.assertEqual(target, pack_test.cooked(self.game) / 'TestPack')
        self.assertEqual(sorted(p.name for p in target.iterdir()), ['LWRMapPack_4242.upk', 'Pinkbar.upk', 'README.txt'])
        self.assertEqual((target / 'LWRMapPack_4242.upk').read_bytes(), pack_test.STAND_IN)
        self.assertTrue(pack_test.take(self.game, echo=quiet))
        self.assertFalse(target.exists())
        # an old zip's folder keeps its own card
        old = Path(self.temp.name) / 'old' / 'CookedPCConsole' / 'OldPack'
        old.mkdir(parents=True)
        (old / 'LWRMapPack_0007.upk').write_bytes(b'a real card')
        (old / 'Pinkbar.upk').write_bytes(b'map')
        target = pack_test.put(old.parents[1], self.game, old_place=True, echo=quiet)
        self.assertEqual((target / 'LWRMapPack_0007.upk').read_bytes(), b'a real card')
        with self.assertRaisesRegex(TestError, 'one is wanted'): pack_test.put(old.parents[1], self.game, echo=quiet)

    def test_take_names_what_else_changed(self):
        pack_test.put(make_pack(self.temp.name), self.game, echo=quiet)
        (pack_test.config(self.game) / 'DefaultMaps.ini').write_bytes(b'changed')
        (pack_test.cooked(self.game) / 'Stray.upk').write_bytes(b'stray')
        said = []
        self.assertFalse(pack_test.take(self.game, echo=said.append))
        self.assertIn('  config: DefaultMaps.ini changed', said)
        self.assertIn('  cooked: Stray.upk is new', said)
        self.assertTrue((self.game / pack_test.NOTE).is_file())

    def test_only_a_lab_copy_is_written_to(self):
        other = make_game(Path(self.temp.name) / 'other', marker=False)
        with self.assertRaisesRegex(TestError, 'not a lab copy'): pack_test.put(make_pack(self.temp.name), other, echo=quiet)
        with self.assertRaisesRegex(TestError, 'not a lab copy'): pack_test.first_mission(other, 'Pinkbar', echo=quiet)

    def test_a_folder_already_there_is_not_touched(self):
        (pack_test.cooked(self.game) / 'LWRMapPacks' / 'TestPack').mkdir(parents=True)
        with self.assertRaisesRegex(TestError, 'there already'): pack_test.put(make_pack(self.temp.name), self.game, echo=quiet)

    def test_a_source_without_an_ini_is_refused(self):
        empty = Path(self.temp.name) / 'empty'
        empty.mkdir()
        with self.assertRaisesRegex(TestError, '0 folders with a XComLWRMapPacks.ini'): pack_test.put(empty, self.game, echo=quiet)


class FirstMission(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.game = make_game(self.temp.name)
        pack_test.put(make_pack(self.temp.name), self.game, echo=quiet)

    def test_the_pack_gives_the_first_missions_name_to_a_pack_map(self):
        target = pack_test.first_mission(self.game, 'pinkbar', echo=quiet)
        self.assertEqual(target, pack_test.cooked(self.game) / 'LWRMapPacks' / pack_test.FIRST_FOLDER / pack_lines.INI_FILE)
        # the folder sorts after the others, so its line wins the display name
        self.assertEqual([folder.name for folder, _ in pack_test.installed_packs(self.game)][-1], pack_test.FIRST_FOLDER)
        held = pack_lines.read_ini(target.read_bytes())
        self.assertEqual(held['problems'], [])
        line, = [pack_lines.map_line(m) for m in held['maps']]
        self.assertEqual((line['DisplayName'], line['Name'], line['MapFamily']),
                         ('URB_CommercialAlley_EWI (Commercial Alley Redux) |0', 'Pinkbar', 'URB_Bar'))
        self.assertEqual((line['MissionType'], line['bInRotation'], line['TimeOfDay'], line['ShipType']),
                         ('eMission_Abduction', False, 'eMissionTime_Night', 0))
        self.assertEqual([s['MapName'] for s in line['StreamingMaps']], ['CIN_DropshipIntros_Pinkbar', 'patch_bar'])

    def test_off_and_take_remove_it(self):
        pack_test.first_mission(self.game, 'Pinkbar', echo=quiet)
        pack_test.first_mission(self.game, off=True, echo=quiet)
        self.assertFalse((pack_test.cooked(self.game) / 'LWRMapPacks' / pack_test.FIRST_FOLDER).exists())
        pack_test.first_mission(self.game, 'Pinkbar', echo=quiet)
        self.assertTrue(pack_test.take(self.game, echo=quiet))
        self.assertFalse((pack_test.cooked(self.game) / 'LWRMapPacks').exists())

    def test_a_map_no_pack_names_is_refused(self):
        with self.assertRaisesRegex(TestError, 'no pack'): pack_test.first_mission(self.game, 'Nowhere', echo=quiet)

    def test_the_first_missions_names_are_the_installers(self):
        # one home, installs.FIRST_MISSIONS: LWR's display name, and plain EW's (the same without " |0")
        ini = pack_test.config(self.game) / 'DefaultMaps.ini'
        for name in installs.FIRST_MISSIONS:
            ini.write_bytes(('[XComGame.XComMapManager]\r\n' + INTRO.replace(installs.FIRST_MISSIONS[0], name) + '\r\n').encode())
            self.assertEqual(pack_test.intro_record(self.game)['DisplayName'], name)
        ini.write_bytes(('[XComGame.XComMapManager]\r\n' + BAR + '\r\n').encode())
        with self.assertRaisesRegex(TestError, 'no record'): pack_test.intro_record(self.game)


W = 'MutatorLoader XComShell'
T = 'MutatorLoader XComTacticalGame'
P = '..\\..\\XComGame\\CookedPCConsole\\LWRMapPacks'
# the forms of LWR 3.00.00 beta 19's and the engine's lines, from a run of the LWR v3 lab copy (the names made up)
LOG = f'''[0003.10] Log: something else
[0003.83] ScriptLog: LWRMAPPACK: {W}: DefaultLWRMapPacks.ini has 0 map line(s), 0 map info line(s); DefaultMaps.ini has 42 map info line(s)
[0003.83] DevDlc: Looking for DLC...
[0003.83] DevDlc: Found DLC dir TestPack
[0003.83] DevDlc: \tFound 2 package files
[0003.83] DevDlc: \tFound 2 content files
[0003.83] DevDlc: Caching file: README: {P}\\TestPack\\README.txt
[0003.84] DevDlc: Merged DLC config file ({P}\\TestPack\\XComLWRMapPacks.ini) into existing config file (..\\..\\XComGame\\Config\\XComLWRMapPacks.ini)
[0003.84] DevDlc: Removing : DroppedPack
[0003.84] ScriptLog: LWRMAPPACK: {W}: folder 'TestPack': 2 map line(s), 0 picture line(s), 1 LZ line(s), 1 map info line(s)
[0003.84] ScriptLog: LWRMAPPACK: {W}: folder 'Nameless': no XComLWRMapPacks.ini
[0003.84] DevDlc: UDownloadableContentManager::ClearDLC
[0003.84] ScriptLog: LWRMAPPACK: {W}: 2 pack folder(s), 1 ini(s) read and their merge undone; DefaultLWRMapPacks.ini has 0 map line(s) again (2 before they were put back)
[0003.84] ScriptLog: LWRMAPPACK: {W}: pack folders read in 10 ms
[0003.84] ScriptLog: LWRMAPPACK: {W}: 3 pack line(s); the game's map line before the merge: '' (file ''), 0 picture line(s), 1 LZ line(s)
[0004.71] ScriptLog: LWRMAPPACK: {W}: skipped 'Gone (A Map) |0' (folder 'TestPack'): map file 'Gone' is not installed
[0004.71] ScriptLog: LWRMAPPACK: {W}: 'Twice (A Map) |0' is in several packs: folder 'Other' (file 'TwiceB') is used, over folder 'TestPack' (file 'TwiceA')
[0004.71] ScriptLog: LWRMAPPACK: {W}: looked for 3 map file(s), 1 missing, 0 merged before
[0004.71] ScriptLog: LWRMAPPACK:   1 replaced or out-voted line(s) kept out of rotation, for missions saved on their maps
[0004.72] ScriptLog: LWRMAPPACK: {W}: merged - class defaults 1 added, 1 replaced, 0 already in, 277 lines; engine MapManager 1 added, 1 replaced, 0 already in, 277 lines
[0004.72] ScriptLog: LWRMAPPACK:   'Pinkbar (Night Bar) |0': the game finds it (file 'Pinkbar', type 2, in rotation True)
[0004.72] ScriptLog: LWRMAPPACK:   it is among the game's 58 maps of its type
[0004.80] ScriptLog: LWRMAPPACK: Map packs: 2 pack(s), 3 map line(s) (0 from DefaultLWRMapPacks.ini), 2 used, 1 map info line(s). Details in Launch.log
[0060.00] ScriptLog: LWRMAPPACK: Packs: 2 pack(s)
[0060.00] ScriptLog: LWRMAPPACK:   folder 'TestPack': 2 map line(s), 0 picture line(s), 1 LZ line(s), 1 map info line(s)
[0060.01] ScriptLog: LWRMAPPACK:   'Pinkbar (Night Bar) |0', file 'Pinkbar', from folder 'TestPack': used
[0060.01] ScriptLog: LWRMAPPACK:   'Gone (A Map) |0', file 'Gone', from folder 'TestPack': NOT used: map file missing
[0061.00] ScriptLog: LWRMAPINFO: 'Pinkbar': map file Pinkbar, a pack map
[0061.00] ScriptLog: LWRMAPINFO: AlienDensity = Moderate (folder 'TestPack')
[0090.00] ScriptLog: XComLZMutator: 1 LZ line(s) from map packs added
[0090.05] ScriptLog: LWRMAPPACK: {T}: 3 pack line(s); the game's map line before the merge: 'Pinkbar (Night Bar) |0' (file 'Pinkbar'), 0 picture line(s), 1 LZ line(s)
[0090.10] ScriptLog: LWRMAPPACK: mission start (from a save False): map file 'Pinkbar'; the game's map line 'Pinkbar (Night Bar) |0' (file 'Pinkbar', type 2); streamed levels: CIN_DropshipIntros_TestPack_0042 patch_bar
[0095.00] ScriptLog: LWRMAPPACK: no picture for pack map FarmTwo (no FarmTwo_Picture.upk, no MapPicture inside the map)
[0096.00] ScriptLog: MAPFRAME Pinkbar (Night Bar) |0 -> Pinkbar image 512x256 on True
'''


class Log(unittest.TestCase):
    def setUp(self):
        self.log = pack_test.read_log(LOG)

    def test_the_folders_the_engine_found_and_read(self):
        self.assertEqual(self.log['dlcFound'], ['TestPack'])
        self.assertEqual(self.log['dlcMerged'], [f'{P}\\TestPack\\XComLWRMapPacks.ini'])
        self.assertEqual(self.log['removing'], ['DroppedPack'])
        self.assertEqual(self.log['folders'], [dict(name='TestPack', maps=2, pictures=0, zones=1, info=1)])   # listed once
        self.assertEqual(self.log['noIni'], ['Nameless'])
        self.assertEqual(self.log['reads'], [dict(when=W, folders=2, inis=1, ini=0)])
        self.assertEqual(self.log['summary'], [dict(packs=2, maps=3, ini=0, used=2, info=1)])
        self.assertEqual((self.log['packs'], self.log['kept'], self.log['looked']), ([2], [1], [dict(looked=3, missing=1)]))
        self.assertEqual(self.log['among'], 1)                  # counted, not listed among the other lines
        self.assertFalse([o for o in self.log['other'] if 'among' in o])

    def test_skipped_and_shared_lines(self):
        self.assertEqual(self.log['skipped'], [dict(display='Gone (A Map) |0', source="folder 'TestPack'", file='Gone')])
        self.assertEqual(self.log['several'][0]['file'], 'TwiceB')
        self.assertIn("folder 'TestPack' (file 'TwiceA')", self.log['several'][0]['lost'])

    def test_what_the_game_finds_and_lists(self):
        self.assertEqual(self.log['finds'], [dict(display='Pinkbar (Night Bar) |0', file='Pinkbar', type=2, rotation='True')])
        self.assertEqual([(l['file'], l['state'], l['source']) for l in self.log['listed']],
                         [('Pinkbar', 'used', "folder 'TestPack'"), ('Gone', 'NOT used: map file missing', "folder 'TestPack'")])
        self.assertEqual(self.log['info'], [dict(key='AlienDensity', value='Moderate', source="folder 'TestPack'")])

    def test_a_mission_start(self):
        # beta 19 lists the streamed levels with a space between them
        self.assertEqual(self.log['starts'], [dict(save=False, mapFile='Pinkbar', display='Pinkbar (Night Bar) |0', file='Pinkbar',
                                                   type=2, levels=['CIN_DropshipIntros_TestPack_0042', 'patch_bar'])])

    def test_pictures_and_landings(self):
        self.assertEqual(self.log['noPicture'], ['FarmTwo'])
        self.assertEqual(self.log['frames'], ['MAPFRAME Pinkbar (Night Bar) |0 -> Pinkbar image 512x256 on True'])
        self.assertEqual(self.log['zonesAdded'], [1])

    def test_verdicts(self):
        lines = [('Pinkbar (Night Bar) |0', 'Pinkbar'), ('Gone (A Map) |0', 'Gone'), ('Twice (A Map) |0', 'TwiceA'),
                 ('Quiet (A Map) |0', 'Quiet')]
        found = pack_test.verdicts(self.log, lines, 'TestPack')
        self.assertEqual([(name, ok) for _, name, ok, _ in found], [('Pinkbar', True), ('Gone', False), ('TwiceA', False), ('Quiet', True)])
        self.assertIn('a mission started on it under this line', found[0][3])
        self.assertIn('not installed', found[1][3])
        self.assertIn("folder 'Other'", found[2][3])
        # a folder the engine dropped (the exe not patched), or one with no ini: every line fails
        for folder, why in (('DroppedPack', 'Removing : DroppedPack'), ('Nameless', 'no XComLWRMapPacks.ini')):
            said = pack_test.verdicts(self.log, lines[:1], folder)
            self.assertEqual([ok for _, _, ok, _ in said], [False])
            self.assertIn(why, said[0][3])

    def test_a_log_without_pack_folders_passes_nothing(self):
        found = pack_test.verdicts(pack_test.read_log('[0001.00] Log: nothing\n'), [('A (B) |0', 'A')])
        self.assertEqual([ok for _, _, ok, _ in found], [False])

    def test_the_report_its_counts_and_its_exit(self):
        out = io.StringIO()
        want = dict(folder='TestPack', maps=2, pictures=0, zones=1, info=1)
        good = pack_test.report(self.log, [('Pinkbar (Night Bar) |0', 'Pinkbar')], want, echo=lambda s: out.write(s + '\n'))
        self.assertTrue(good, out.getvalue())
        self.assertIn("ok  folder 'TestPack': the log", out.getvalue())
        self.assertIn('engine DROPPED: DroppedPack', out.getvalue())
        self.assertFalse(pack_test.report(self.log, [('Gone (A Map) |0', 'Gone')], want, echo=quiet))
        self.assertFalse(pack_test.report(self.log, [('Pinkbar (Night Bar) |0', 'Pinkbar')], dict(want, zones=2), echo=quiet))
        self.assertFalse(pack_test.report(self.log, None, dict(want, folder='Elsewhere'), echo=quiet))

    def test_a_packs_lines_and_counts_from_its_pack_json_or_its_ini(self):
        with tempfile.TemporaryDirectory() as temp:
            top = make_pack(temp)
            ini = top / 'CookedPCConsole' / 'LWRMapPacks' / 'TestPack' / pack_lines.INI_FILE
            old = Path(temp) / 'old.json'
            old.write_text(json.dumps(dict(folder='TestPack', card=dict(lines=[BAR, FARM]))), encoding='utf-8')
            want = [('Pinkbar (Night Bar) |0', 'Pinkbar'), ('CSmallScout_Farm (Crashed Small Scout - Farm) |6', 'FarmTwo')]
            for source in (top / 'pack.json', ini, old):
                self.assertEqual(pack_test.map_lines_of(source), want, source)
            self.assertEqual(pack_test.expected(top / 'pack.json'), dict(folder='TestPack', maps=2, pictures=0, zones=1, info=1))
            self.assertEqual(pack_test.expected(ini), pack_test.expected(top / 'pack.json'))
            self.assertEqual(pack_test.main(['read', str(Path(temp) / 'missing.log')]), 2)


if __name__ == '__main__':
    unittest.main()
