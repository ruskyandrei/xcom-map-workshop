"""Builds on a map of the library of imported maps in the game, and Play in game of such a map alone (import-map plan,
section 4.4), on the temporary game installs of viewer_fixtures (ManagerInstalls): the install has no record of the
base, so a build's record goes after the map records, its landing lines (the base's, from the Build) at the end, a
campaign install and a pack go in beside (nothing of the game's to replace), the base's own landing copy ships as the
build's, and a map of the library plays under play names and comes out again byte for byte."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import installs  # noqa: E402  (it puts tools/bake on the path)
import deploy_fixture as dep  # noqa: E402
import manager  # noqa: E402
import outputnames  # noqa: E402
from projects import ProjectError  # noqa: E402
from viewer_fixtures import ID, VARIANT, ManagerInstalls, library_map, library_record, record  # noqa: E402

BASE = 'Gas_Import'
OWN_INTRO = f'CIN_DropshipIntros_{BASE}'        # the imported map's own landing copy (a converted map's, a build's)
COPY = f'CIN_DropshipIntros_{VARIANT}'          # the build's copy of it (outputnames.copy_name)
ZONE = f'LZArray=(MapName="{BASE}",ESpawnLoc=ESL_Normal,StartLoc=(X=10,Y=20,Z=64),StartDir=ELZD_East)'


class Names(unittest.TestCase):
    def test_a_copy_of_an_imported_maps_own_stream_keeps_the_streams_head(self):
        self.assertEqual(outputnames.copy_name('CIN_DropshipIntros', 'Mine'), 'CIN_DropshipIntros_Mine')
        self.assertEqual(outputnames.copy_name(OWN_INTRO, 'Mine', BASE), 'CIN_DropshipIntros_Mine')
        self.assertEqual(outputnames.copy_name('patch_gas_import', 'Mine', BASE), 'patch_Mine')     # any case
        # a stream of another map, or a stream named for the map alone, is copied under its whole name
        self.assertEqual(outputnames.copy_name('CIN_DropshipIntros_Other', 'Mine', BASE), 'CIN_DropshipIntros_Other_Mine')
        self.assertEqual(outputnames.copy_name(f'_{BASE}', 'Mine', BASE), f'_{BASE}_Mine')
        self.assertEqual(outputnames.derived('Mine', ['CIN_DropshipIntros', OWN_INTRO], BASE),
                         ['Mine', outputnames.patch_name('Mine'), 'CIN_DropshipIntros_Mine'])

    def test_a_record_goes_after_the_map_records_where_the_install_has_none_of_the_base(self):
        lines = [b'[XComGame.XComMapManager]', record("bar"), b'; a comment', b'', b'[Other]', b'x=1']
        self.assertIsNone(installs._after_base(lines, {}, BASE))
        self.assertEqual(installs._after_base(lines, {}, BASE, imported=True), 2)
        self.assertEqual(installs._after_base(lines, {}, 'URB_Bar', imported=True), 2)     # its own records first


class OnAnImportedMap(ManagerInstalls, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.library = Path(self.temp.name) / 'imported'
        self.base_record = library_record(BASE, streams=(OWN_INTRO,))
        folder = library_map(self.library, BASE, records=[self.base_record], landing=[ZONE], streams=(OWN_INTRO,))
        (folder / f'{OWN_INTRO}.upk').write_bytes(b'its own landing')       # (no package: copied as it is)
        self.catalogue['maps'][BASE] = dict(id=BASE, name=BASE, root=folder, imported=True)

    def built(self, revision=1):
        """A build of the project (ID, VARIANT) on the imported map: its map, its copy of the map's own landing
        streamed in its place, the base's records in its manifest (the Build's source.imported), its landing lines
        the base's renamed."""
        folder = self.output / VARIANT
        (folder / 'CookedPCConsole').mkdir(parents=True, exist_ok=True)
        files = {}
        for name, data in [(f'{VARIANT}.upk', b'relit map %d' % revision), (f'{COPY}.upk', b'intro copy')]:
            (folder / 'CookedPCConsole' / name).write_bytes(data)
            files[f'CookedPCConsole/{name}'] = hashlib.sha256(data).hexdigest()
        # (the Build's own line: under the variant's name, out of rotation, streaming its copy)
        own = dep.set_field(library_record(VARIANT, streams=(COPY,), display=f'{VARIANT} (Bar remix) |0'), 'bInRotation', 'False', quoted=False)
        m = dict(schema=installs.PACKAGE_SCHEMA, schemaVersion=1, buildId=f'{VARIANT}-{revision}', builtAt='2026-12-08T12:00:00',
                 project=dict(id=ID, name='Bar remix', revision=revision),
                 source=dict(map=BASE, sha256='s' * 64, imported=True, records=[self.base_record]),
                 compressed=dict(files=2, before=40, after=30, seconds=0.1), variant=VARIANT, patch=None, files=files,
                 streams=[], replaceStreams={OWN_INTRO: COPY},
                 config=dict(maps=[own], missions=['Abduction'], recordMissions=[[0]],
                             landingZones=[ZONE.replace(BASE, VARIANT)]))
        (folder / 'manifest.json').write_text(json.dumps(m), encoding='utf-8')
        return folder

    def test_the_plans_take_the_bases_records_and_landing_lines_from_the_build(self):
        self.built()
        m, _ = installs.read_package(self.output / VARIANT)
        lines = installs.pristine_lines(self.lwr)
        self.assertEqual(installs.package_base_records(lines, m), [(None, self.base_record.encode())])
        for mode in installs.ROTATION_MODES:
            plan = installs.rotation_plan(lines, m, 'note', mode)
            # in rotation as the base's record is
            self.assertEqual(plan['block'][1:], [library_record(VARIANT, streams=(COPY,), display=f'{VARIANT} (Bar remix) |0').encode()])
            self.assertIn('beside', plan['block'][0].decode())       # never in place of: the game has no Gas_Import
            self.assertTrue(plan['imported'])
        # (a council mission's map is asked for by name: the warning gives no advice to replace an imported map)
        council = [dict(type='eMission_Special', label='Council', inRotation=False, byName=True, bomb=False)]
        self.assertNotIn('Replace', ' '.join(installs.mission_warnings(council, BASE, 'additional', imported=True)))
        self.assertIn('Replace the original', ' '.join(installs.mission_warnings(council, 'URB_Bar', 'additional')))
        lz = dep.lines_of(self.files(self.lwr)['DefaultLZMutator.ini'])
        at, new = installs.plan_variant_lz(lz, m, 'note')
        self.assertEqual((at, new[0], new[1:]), (len(lz) - 1, f';{VARIANT} locations = {BASE}\'s landing zones (note)'.encode(),
                                                 [ZONE.replace(BASE, VARIANT).encode()]))
        # a build on a map of the game's is planned from the install as before
        self.package()
        m, _ = installs.read_package(self.output / VARIANT)
        self.assertEqual(installs.package_base_records(lines, m), installs.base_records(lines, 'URB_Bar'))

    def test_a_project_on_an_imported_map_plays_installs_and_comes_out_byte_for_byte(self):
        before = self.files(self.lwr)
        cooked = installs.cooked(self.lwr)
        self.built()
        player = self.player()
        r = player.play(dict(project=ID))
        play = f'{VARIANT}_Play'
        self.assertEqual(r['played']['map'], play)
        self.assertEqual(sorted(p.name for p in cooked.iterdir() if 'Play' in p.name), sorted([f'{play}.upk', f'{COPY}_Play.upk']))
        maps = dep.lines_of(self.files(self.lwr)['DefaultMaps.ini'])
        record = self.records(self.lwr, play)
        self.assertEqual(len(record), 1)
        self.assertEqual(maps.index(record[0]), len([l for l in maps if dep.is_record(l)]) + 1)    # after the map records
        self.assertIn(f'MapName="{COPY}_Play"'.encode(), record[0])
        self.assertEqual(dep.unquoted(record[0], 'bInRotation'), 'False')
        lz = dep.lines_of(self.files(self.lwr)['DefaultLZMutator.ini'])
        self.assertEqual(lz[-2], ZONE.replace(BASE, play).encode())
        self.settle(player)
        done = player.remove()['removed']
        self.assertEqual(sorted(done['files']), sorted([f'{play}.upk', f'{COPY}_Play.upk']))
        self.assertEqual(self.files(self.lwr), before)
        # for campaigns: beside, whichever way is asked, its record after the map records and its landing lines at the end
        for mode in installs.ROTATION_MODES:
            done = manager.install(self.store, self.builds, player, dict(projects=[ID], mode=mode))
            self.assertEqual(done['results'][0]['mode'], 'additional')
            row = next(p for p in done['projects'] if p['id'] == ID)
            self.assertEqual((row['inGame']['rotation'], row['build']['imported']), ('additional', True))
            record = self.records(self.lwr, VARIANT)
            self.assertEqual((len(record), dep.unquoted(record[0], 'bInRotation')), (1, 'True'))
            self.assertEqual(dep.lines_of(self.files(self.lwr)['DefaultLZMutator.ini'])[-2], ZONE.replace(BASE, VARIANT).encode())
            self.assertTrue((cooked / f'{COPY}.upk').is_file())
            installs.reset(self.lwr)
            self.assertEqual(self.files(self.lwr), before)
            self.assertFalse((cooked / f'{VARIANT}.upk').exists() or (cooked / f'{COPY}.upk').exists())

    def test_a_map_of_the_library_alone_plays_under_play_names_and_comes_out_byte_for_byte(self):
        before = self.files(self.lwr)
        cooked = installs.cooked(self.lwr)
        player = self.player(imported=self.library)
        r = player.play(dict(map=BASE))
        play = f'{BASE}_Play'
        p = r['played']
        self.assertEqual((p['kind'], p['map'], p['base'], p['project'], p['imported']), ('map', play, BASE, None, True))
        self.assertEqual((cooked / f'{play}.upk').read_bytes(), b'map')
        self.assertEqual((cooked / f'{OWN_INTRO}_Play.upk').read_bytes(), b'its own landing')
        record = self.records(self.lwr, play)
        self.assertEqual(len(record), 1)
        self.assertIn(f'MapName="{OWN_INTRO}_Play"'.encode(), record[0])
        self.assertEqual((dep.field(record[0], 'DisplayName'), dep.unquoted(record[0], 'bInRotation')),
                         (f'{play} (Somewhere) |0', 'False'))
        lz = dep.lines_of(self.files(self.lwr)['DefaultLZMutator.ini'])
        self.assertEqual(lz[-2], ZONE.replace(BASE, play).encode())
        self.assertTrue(lz[-3].startswith(f';{play} locations = {BASE}\'s landing zones ('.encode()), lz[-3])
        lines = (self.lwr / 'XEW/Binaries' / installs.PLAY_FILE).read_text(encoding='ascii').split('\n')
        self.assertEqual(lines[-2], f'open {play}?Meld=1')
        self.assertNotIn('note', p)
        self.settle(player)
        # Remove from game takes it all out
        done = player.remove()['removed']
        self.assertEqual(sorted(done['files']), sorted([f'{play}.upk', f'{OWN_INTRO}_Play.upk']))
        self.assertEqual(self.files(self.lwr), before)
        self.assertFalse(any('Play' in f.name for f in cooked.iterdir()))
        # a texture cache kept beside the map is not shipped, and the play says so
        doc = self.library / BASE / 'map.json'
        doc.write_text(json.dumps(dict(json.loads(doc.read_text(encoding='utf-8')), caches=['Gas_Textures.tfc'])), encoding='utf-8')
        (self.library / BASE / 'Gas_Textures.tfc').write_bytes(b'tfc')
        p = player.play(dict(map=BASE))['played']
        self.assertIn('Gas_Textures.tfc are not put into the game', p['note'])
        self.assertFalse(any(f.suffix == '.tfc' for f in cooked.iterdir()))
        self.settle(player)
        player.remove()
        # a map with no record can't be played alone, and one taken out of the library is said to be gone
        doc.write_text(json.dumps(dict(json.loads(doc.read_text(encoding='utf-8')), records=[])), encoding='utf-8')
        with self.assertRaisesRegex(ProjectError, 'has no record'): player.play(dict(map=BASE))
        shutil.rmtree(self.library / BASE)
        with self.assertRaisesRegex(ProjectError, 'no longer in your imported maps'): player.play(dict(map=BASE))
        self.assertEqual(self.files(self.lwr), before)

    @unittest.skipUnless(sys.platform == 'win32' and shutil.which('powershell'), 'the pack\'s scripts run with Windows PowerShell')
    def test_a_pack_puts_it_beside_and_its_scripts_install_it_as_the_editor_does(self):
        before = self.files(self.copy)
        player = self.player()
        self.built()
        request = dict(projects=[ID], mode='replace', modes={})
        r = manager.pack(self.store, self.builds, player, dict(request, name='Imported base'))
        self.assertEqual([p['mode'] for p in r['packed']], ['additional'])
        folder = Path(self.temp.name) / 'unzipped imported'
        with zipfile.ZipFile(r['zip']) as z:
            z.extractall(folder)
        packed = json.loads((folder / 'pack.json').read_text(encoding='utf-8'))['maps'][0]
        self.assertEqual((packed['mode'], packed['imported']), ('additional', True))
        self.assertIn(f'{COPY}.upk', [Path(f).name for f in packed['files']])
        out = self.run_script(folder, 'Install.cmd', self.copy)
        self.assertIn('Installed 1 map(s)', out)
        manager.install(self.store, self.builds, player, request)
        self.assertEqual(self.files(self.copy), self.files(self.lwr))
        self.assertIn('exactly as it was before the pack', self.run_script(folder, 'Uninstall.cmd', self.copy))
        self.assertEqual(self.files(self.copy), before)


if __name__ == '__main__':
    unittest.main()
