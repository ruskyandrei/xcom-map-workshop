"""A map pack's zip (manager.pack) on the temporary game installs of viewer_fixtures.PlayInstalls:
- review finding 13: a project left out (a file of another build's name with other bytes, the conflict last in its
  manifest) leaves nothing in the pack: no file, line of its ini, picture or README line;
- review finding 14: no text in the zip names a folder of this computer, with the editor projects in it or not;
- review finding 44: a line the game can't read leaves its project out, with why;
- the export's notes (fixes batch, B2): a map name the game cuts before it looks for a picture, a map file of a name
  another file of the install has, two lines LWR takes for one (a DisplayName and a ShipType);
- review finding 46: a zip that fails part-way answers why and leaves no .zip.tmp; Game maps refuses records that
  are no ids."""
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest
from unittest import mock
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import installs  # noqa: E402  (it puts tools/bake on the path)
import deploy_fixture as dep  # noqa: E402
import gamemaps  # noqa: E402
import manager  # noqa: E402
import pack_lines  # noqa: E402
from projects import ProjectError  # noqa: E402
from viewer_fixtures import ID, VARIANT, ManagerInstalls, PlayInstalls, compressible_package, pack_ini, record  # noqa: E402
from viewer_fixtures import SECOND_ID as OTHER_ID, SECOND_VARIANT as OTHER  # noqa: E402

TEXT = ('.txt', '.json', '.ini', '.cmd', '.ps1')


class PackExport(unittest.TestCase):
    setUp = PlayInstalls.setUp
    M = ManagerInstalls
    player, package, second, more_missions = M.player, M.package, M.second, M.more_missions
    del M

    def manifest(self, variant):
        path = self.output / variant / 'manifest.json'
        return path, json.loads(path.read_text(encoding='utf-8'))

    def entries(self, zip_path):
        with zipfile.ZipFile(zip_path) as z: return {n: z.read(n) for n in z.namelist()}

    def test_diagnostics_identify_each_build_and_the_pack_that_actually_ships_it(self):
        self.more_missions(self.lwr)
        self.package(map_info=dict(alienDensity='Moderate'))
        self.second()
        # The saved project has moved on since this build. A stale diagnostic cannot override a new export.
        self.store.save(ID, self.store.load(ID), 1)
        path, m = self.manifest(VARIANT)
        m['editorVersion'] = '0.9.3'
        m['config']['mapInfo'].append(pack_lines.info_text(VARIANT, 'workshoppackversion', '42'))
        path.write_text(json.dumps(m), encoding='utf-8')
        request = dict(projects=[ID, OTHER_ID], mode='additional', modes={ID: 'replace'},
                       name='Harbour (Night)', author='Example', projectFiles=True)
        result = manager.pack(self.store, self.builds, self.player(), request)
        with zipfile.ZipFile(result['zip']) as z:
            described = json.loads(z.read('pack.json'))
            ini = pack_ini(z, described)
        self.assertEqual(ini['problems'], [])
        self.assertEqual(len(ini['Maps']), 6)  # three missions per physical file
        self.assertEqual(ini['lines'], described['ini']['lines'])
        self.assertEqual(ini['lines'], [l for part in described['maps'] for l in part['packLines']])
        self.assertEqual(described['projects'][0]['revision'], 2)
        self.assertEqual(described['maps'][0]['mapInfo'], [pack_lines.info_text(VARIANT, 'AlienDensity', 'Moderate')])
        self.assertEqual(pack_lines.info_warnings(ini), [])
        self.assertEqual(ini['MapInfo'], [dict(Map=VARIANT, Key='AlienDensity', Value='Moderate')] + [
            dict(Map=variant, Key=key, Value=value)
            for variant, version in ((VARIANT, '0.9.3'), (OTHER, '0.4.0'))
            for key, value in [('WorkshopPackName', 'Harbour (Night)'), ('WorkshopPackVersion', '1'),
                               ('WorkshopMapRevision', '1'), ('WorkshopBuildVersion', version)]])
        for part in described['maps']:
            self.assertFalse(any('MapInfo=' in line for line in part['records']))
        self.assertEqual(self.manifest(VARIANT)[1], m)

    def test_a_project_left_out_leaves_nothing_in_the_pack(self):
        self.package()
        self.second()
        # the second build also has a file of one of the first's names with other bytes, last in its manifest: its own
        # map was read before the conflict was found
        path, m = self.manifest(OTHER)
        clash = f'CIN_DropshipIntros_{VARIANT}.upk'
        (self.output / OTHER / 'CookedPCConsole' / clash).write_bytes(b'other intro')
        m['files'][f'CookedPCConsole/{clash}'] = hashlib.sha256(b'other intro').hexdigest()
        self.assertEqual(list(m['files'])[-1], f'CookedPCConsole/{clash}')
        path.write_text(json.dumps(m), encoding='utf-8')
        r = manager.pack(self.store, self.builds, self.player(), dict(projects=[ID, OTHER_ID], mode='additional', name='Left out'))
        self.assertEqual(([p['variant'] for p in r['packed']], [s['id'] for s in r['skipped']]), ([VARIANT], [OTHER_ID]))
        self.assertIn('two of the builds', r['skipped'][0]['error'])
        entries = self.entries(r['zip'])
        self.assertFalse([n for n in entries if OTHER in n])
        described = json.loads(entries['pack.json'])
        self.assertEqual([m['variant'] for m in described['maps']], [VARIANT])
        self.assertEqual(set(described['files']), {f'{VARIANT}.upk', f'CIN_DropshipIntros_{VARIANT}.upk'})
        for name, digest in described['files'].items():
            member = next(n for n in entries if n.endswith('/' + name))
            self.assertEqual(hashlib.sha256(entries[member]).hexdigest(), digest)
        with zipfile.ZipFile(r['zip']) as z: ini = pack_ini(z, described)
        self.assertEqual({m['Name'] for m in ini['Maps']}, {VARIANT})
        self.assertEqual({z['MapName'] for z in ini['LZArray']}, {VARIANT})
        self.assertNotIn(OTHER.encode(), ini['data'])
        self.assertNotIn(OTHER, entries['README.txt'].decode('latin-1'))
        self.assertEqual(entries[f'CookedPCConsole/LWRMapPacks/{r["folder"]}/{clash}'], b'intro copy')     # the accepted build's

    def test_a_build_whose_packages_are_uncompressed_is_compressed_in_the_pack(self):
        """The compressed builds plan, D4 (F-266): a build from before 29 November 2026, or one made with
        --no-compress (its manifest has no `compressed`), has its packages compressed in the pack's own copies: the
        zip holds them smaller and decoding to the same bytes, pack.json's hashes are of them as packed, and the
        build's own files stay as they were. A package that can't be compressed leaves its project out, saying why."""
        import decomp
        import package_edit
        import upkinfo
        self.package()
        self.second()
        path, m = self.manifest(VARIANT)
        built = {}
        for k, rel in enumerate(m['files']):
            built[Path(rel).name] = package_edit.compressed_layout(compressible_package(seed=k))
            (self.output / VARIANT / rel).write_bytes(built[Path(rel).name])
            m['files'][rel] = hashlib.sha256(built[Path(rel).name]).hexdigest()
        del m['compressed']
        path.write_text(json.dumps(m), encoding='utf-8')
        # the second build too, though its map is no package: it is left out, and the first goes on
        other_path, other = self.manifest(OTHER)
        del other['compressed']
        other_path.write_text(json.dumps(other), encoding='utf-8')
        r = manager.pack(self.store, self.builds, self.player(), dict(projects=[ID, OTHER_ID], mode='additional', name='Small'))
        self.assertEqual([p['variant'] for p in r['packed']], [VARIANT])
        self.assertEqual(r['skipped'][0]['id'], OTHER_ID)
        self.assertIn(f'{OTHER}.upk could not be compressed', r['skipped'][0]['error'])
        entries = self.entries(r['zip'])
        described = json.loads(entries['pack.json'])
        self.assertTrue(described['maps'][0]['compressedInPack'])
        for name, data in built.items():
            zipped = entries[f'CookedPCConsole/LWRMapPacks/{described["folder"]}/{name}']
            self.assertLess(len(zipped), len(data) // 4, name)
            self.assertEqual(described['files'][name], hashlib.sha256(zipped).hexdigest())
            lo = upkinfo.summary(data)['chunks'][0][0]
            self.assertEqual(decomp._decode(zipped, upkinfo.summary(zipped))[lo:], decomp._decode(data, upkinfo.summary(data))[lo:])
            self.assertEqual((self.output / VARIANT / 'CookedPCConsole' / name).read_bytes(), data)
        # a build that compressed its packages: the pack takes them as they are
        m['compressed'] = dict(files=2, before=1, after=1, seconds=0.0)
        path.write_text(json.dumps(m), encoding='utf-8')
        r = manager.pack(self.store, self.builds, self.player(), dict(projects=[ID], mode='additional', name='As built'))
        entries = self.entries(r['zip'])
        described = json.loads(entries['pack.json'])
        self.assertNotIn('compressedInPack', described['maps'][0])
        for name, data in built.items():
            self.assertEqual(entries[f'CookedPCConsole/LWRMapPacks/{described["folder"]}/{name}'], data)

    def test_a_line_the_game_cant_read_leaves_its_project_out(self):
        self.package()
        self.second()
        path, m = self.manifest(OTHER)
        line = dep.set_field(record('bar'), 'Name', OTHER).decode('latin-1')
        line = re.sub(r'InitialChance=[^,)]*', 'InitialChance=abc', line)
        m['config'] = dict(maps=[line], recordMissions=[[0]], missions=['Abduction'])
        path.write_text(json.dumps(m), encoding='utf-8')
        r = manager.pack(self.store, self.builds, self.player(), dict(projects=[ID, OTHER_ID], mode='additional', name='Bad line'))
        self.assertEqual(([p['variant'] for p in r['packed']], [s['id'] for s in r['skipped']]), ([VARIANT], [OTHER_ID]))
        self.assertIn('abc', r['skipped'][0]['error'])
        # alone, it is no pack, with why
        with self.assertRaises(ProjectError) as error:
            manager.pack(self.store, self.builds, self.player(), dict(projects=[OTHER_ID], mode='additional', name='Bad alone'))
        self.assertEqual(error.exception.status, 409)
        self.assertIn('abc', error.exception.message)

    def test_the_export_notes_what_the_game_may_trip_on(self):
        """Notes, nothing refused: a map whose name holds an ending the game cuts before it looks for a picture (each
        such map, with a picture of its own or not); a map file whose name another file under the install's
        CookedPCConsole has, outside the pack's own folders (the game uses one of two files of a name)."""
        import packs
        self.package()
        cooked = self.lwr / 'XEW/XComGame/CookedPCConsole'
        (cooked / 'Someone').mkdir()
        (cooked / 'Someone' / f'{VARIANT}.upk').write_bytes(b'x')
        (cooked / 'LWRMapPacks' / 'Noted').mkdir(parents=True)
        (cooked / 'LWRMapPacks' / 'Noted' / f'{VARIANT}.upk').write_bytes(b'x')      # the pack's own place: no note
        (cooked / 'Noted').mkdir()
        (cooked / 'Noted' / f'{VARIANT}.upk').write_bytes(b'x')                      # its old place: no note either
        with mock.patch.object(packs, 'picture_ending', lambda variant: '_Rescue'):
            r = manager.pack(self.store, self.builds, self.player(), dict(projects=[ID], mode='additional', name='Noted'))
        self.assertEqual(r['folder'], 'Noted')
        self.assertTrue(any('"_Rescue"' in w and 'picture' in w for w in r['packed'][0]['warnings']), r['packed'][0]['warnings'])
        self.assertEqual([n for n in r['notes'] if 'is also in' in n],
                         [f'{VARIANT}.upk is also in CookedPCConsole\\Someone of the game install the editor reads: the game '
                          'uses one of two files of a name.'])
        self.assertEqual(packs.same_names(cooked, [f'{VARIANT}.upk', 'URB_Bar.upk', 'Nothing.upk']),
                         {f'{VARIANT}.upk': ['CookedPCConsole\\LWRMapPacks\\Noted', 'CookedPCConsole\\Noted', 'CookedPCConsole\\Someone'],
                          'URB_Bar.upk': ['CookedPCConsole itself']})

    def test_two_lines_the_game_takes_for_one_are_noted(self):
        """LWR 3.00.00 beta 18 swaps a line in by its DisplayName and ShipType: two of the pack's lines with both alike
        are noted (the later is used), two with one DisplayName and two ShipTypes (a COverseer map's Destroyer and
        Raider lines) are right."""
        line = dep.set_field(dep.set_field(record('bar'), 'DisplayName', 'COverseer_X (Crashed Destroyer Ship X) |5'),
                             'ShipType', 'eShip_UFOLargeScout', quoted=False)
        raider = dep.set_field(line, 'ShipType', '11', quoted=False)
        lines = [l.decode('latin-1') for l in (line, raider)]
        self.assertEqual(manager._pack_notes(lines, {}, None, 'P'), [])
        notes = manager._pack_notes(lines + [line.decode('latin-1')], {}, None, 'P')
        self.assertEqual(notes, ['Two lines of the pack have the display name "COverseer_X (Crashed Destroyer Ship X) |5" and '
                                 'one ShipType: LWR uses the later one alone.'])

    def test_no_text_of_the_pack_names_a_folder_of_this_computer(self):
        """The build's manifest holds absolute paths (project.file, source.file, work, the stages' and a donor's file)
        and its README one too: none reaches the zip, with the editor projects in it or not, and what a recipient
        checks (names, hashes, the project's id and revision) is still there."""
        self.package()
        path, m = self.manifest(VARIANT)
        root = Path(self.temp.name)
        m['project'].update(file=str(root / 'projects' / 'Bar remix.json'), savedAt='2026-11-20T10:00:00')
        m['source'].update(file='C:\\Games\\SentinelGame\\XEW\\XComGame\\CookedPCConsole\\URB_Bar.upk', exporterVersion=36)
        m.update(work=str(self.output / '.work' / VARIANT), attempt='a' * 32,
                 stages=[dict(stage='snapshot', base='C:\\Games\\SentinelStage\\URB_Bar.upk', export=str(Path.home() / 'cache'))],
                 donors=[dict(map='URB_Other', sha256='d' * 64, file='D:\\Games\\SentinelDonor\\URB_Other.upk', pieces=2)],
                 tools={'tools/editor/build.py': 'e' * 64})
        path.write_text(json.dumps(m), encoding='utf-8')
        readme = self.output / VARIANT / 'README.txt'
        readme.write_bytes(b'A variant.\r\nKept in ' + str(self.output / VARIANT).encode('latin-1') + b'\r\n')
        local = [str(root), str(Path.home()), 'Sentinel']
        for with_projects in (False, True):
            with self.subTest(projectFiles=with_projects):
                r = manager.pack(self.store, self.builds, self.player(),
                                 dict(projects=[ID], mode='additional', name=f'Clean {with_projects}', projectFiles=with_projects))
                entries = self.entries(r['zip'])
                self.assertEqual(any(n.startswith('projects/') for n in entries), with_projects)
                for name, data in entries.items():
                    if not name.lower().endswith(TEXT): continue
                    text = data.decode('utf-8', 'replace').replace('\\\\', '\\').replace('/', '\\').lower()
                    for folder in local:
                        self.assertNotIn(folder.replace('/', '\\').lower(), text, f'{name} names {folder}')
                public = json.loads(entries[f'packages/{VARIANT}/manifest.json'])
                self.assertEqual(public['project'], dict(id=ID, name='Bar remix', revision=1, savedAt='2026-11-20T10:00:00'))
                self.assertEqual(public['source'], dict(map='URB_Bar', sha256='s' * 64, exporterVersion=36))
                self.assertEqual(public['files'], m['files'])
                self.assertEqual(public['donors'], [dict(map='URB_Other', sha256='d' * 64, pieces=2)])
                self.assertNotIn('stages', public)
                self.assertNotIn('work', public)
                self.assertIn('<builds>', entries[f'packages/{VARIANT}/README.txt'].decode('latin-1'))
        # the build's own manifest is as it was
        self.assertEqual(self.manifest(VARIANT)[1]['work'], str(self.output / '.work' / VARIANT))

    def test_a_folder_the_editor_was_not_told_of_is_taken_out_too(self):
        """(smaller built maps plan, P1) A folder of no root the scrubber knows (another drive, a share, a user's
        folder) in a public manifest field, a README line and a warning: <folder> or <user> in the zip, and the export
        says so. A saved project names no folder (its map by name and hash), so the projects go as they are."""
        self.package()
        path, m = self.manifest(VARIANT)
        m['pictureNote'] = 'the picture D:\\Games\\Somebody Else\\pic.png was not found'
        m['lights'] = dict(note='read from \\\\server\\Sentinelshare\\lights.json and /home/user/x and /Users/Sentineltwo/y')
        path.write_text(json.dumps(m), encoding='utf-8')
        readme = self.output / VARIANT / 'README.txt'
        readme.write_bytes(b'Made from C:\\Games\\Stash\\Bar.upk.\r\n')
        r = manager.pack(self.store, self.builds, self.player(), dict(projects=[ID], mode='additional', name='Unknown', projectFiles=True))
        entries = self.entries(r['zip'])
        public = json.loads(entries[f'packages/{VARIANT}/manifest.json'])
        self.assertEqual(public['pictureNote'], 'the picture <folder> Else\\pic.png was not found')
        self.assertEqual(public['lights']['note'], 'read from <folder> and /home/<user>/x and /Users/<user>/y')
        self.assertIn('Made from <folder>', entries[f'packages/{VARIANT}/README.txt'].decode('latin-1'))
        for name, data in entries.items():
            if name.lower().endswith(TEXT):
                text = data.decode('utf-8', 'replace')
                for leak in ('Somebody', 'Sentinelshare', 'Sentineltwo', 'Stash'):
                    self.assertNotIn(leak, text, f'{name} names {leak}')
        self.assertTrue(any('not told of' in n for n in r['notes']), r['notes'])
        # the project files go byte for byte, and name no folder
        projects = {n: d for n, d in entries.items() if n.startswith('projects/')}
        self.assertTrue(projects)
        for name, data in projects.items():
            text = data.decode('utf-8')
            self.assertIsNone(manager.UNKNOWN_FOLDER.search(text), name)
            self.assertIsNone(manager.USER_FOLDER.search(text), name)

    def test_the_guard_leaves_what_is_no_folder(self):
        scrub = manager.scrubber({})
        for text in ('https://example.com/a/b', 'CookedPCConsole/URB_Bar.upk', '12:30', 'note: a C++ thing',
                     'XComGame\\CookedPCConsole', '<LWR install>\\XComGame',
                     f'give the game folder instead: Install.cmd "{manager.EXAMPLE_GAME}".'):
            self.assertEqual(scrub(text), text)
        self.assertEqual(scrub.unknown, 0)

    def test_a_zip_that_fails_answers_why_and_leaves_nothing(self):
        self.package()
        with mock.patch('zipfile.ZipFile.write', side_effect=OSError('the disk is full')):
            with self.assertRaises(ProjectError) as error:
                manager.pack(self.store, self.builds, self.player(), dict(projects=[ID], mode='additional', name='Full disk'))
        self.assertEqual(error.exception.status, 500)
        self.assertIn('the disk is full', error.exception.message)
        self.assertEqual([p.name for p in (self.output / manager.PACKS).iterdir() if p.is_file()], [])

    def test_game_maps_refuses_records_that_are_no_ids(self):
        for records in ([['a']], [{'id': 'a'}], [1]):
            with self.subTest(records=records), self.assertRaises(ProjectError) as error:
                gamemaps.use(None, dict(records=records, use=False))
            self.assertEqual(error.exception.status, 400)


if __name__ == '__main__':
    unittest.main()
