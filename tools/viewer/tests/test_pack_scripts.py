"""A map pack's Install.cmd and Uninstall.cmd (pack_scripts.py) on the temporary game installs of viewer_fixtures.PlayInstalls:
- review finding 26: Uninstall keeps a map whose records were edited since in the game, with its files, and keeps
  noting what it left; the folder install does not say no file was changed after adding drop-in lines;
- the fixes batch plan's B3: the folder way's drop-in lines taken back with the folder; this pack as 0.6.0 to 0.7.2
  left it taken out first (by its state file of the cards way, and a folder copied by hand with its card), another
  pack's folder left; a classic install whose lines an LWR update took away; an LWR 3 beta that reads cards; the
  running-game test by the image's folder (KB-7: a renamed copy of the exe);
- review finding 25: the scripts run the same from a shell that set PowerShell 7's module path;
- a config is written beside itself and put in its place, or left as it was."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import installs  # noqa: E402,F401  (it puts tools/bake on the path)
import deploy_fixture as dep  # noqa: E402
import manager  # noqa: E402
from viewer_fixtures import (ID, MUTATOR_LOADER, RANDOM_SPAWNS, VARIANT, ManagerInstalls, PlayInstalls,  # noqa: E402
                             pack_env, powershell_report)
from viewer_fixtures import SECOND_ID as OTHER_ID, SECOND_VARIANT as OTHER  # noqa: E402

WINDOWS_POWERSHELL = sys.platform == 'win32' and shutil.which('powershell')


def packed_files(folder):
    """{the pack's folder's file names: bytes} of an unzipped pack."""
    described = json.loads((folder / 'pack.json').read_text(encoding='utf-8'))
    there = folder / 'CookedPCConsole' / 'LWRMapPacks' / described['folder']
    return described, {p.name: p.read_bytes() for p in there.iterdir()}


@unittest.skipUnless(WINDOWS_POWERSHELL, 'the pack\'s scripts run with Windows PowerShell')
class PackScripts(unittest.TestCase):
    setUp = PlayInstalls.setUp
    M = ManagerInstalls
    player, package, files, records, more_missions, second, card_game, packs_game = (
        M.player, M.package, M.files, M.records, M.more_missions, M.second, M.card_game, M.packs_game)
    run_script, run_script_with = M.run_script, M.run_script_with
    del M

    def setup_pack(self, name, **request):
        """Two projects on Bar built and packed (the request's mode, additional by default), unzipped: its folder."""
        self.package()
        self.second()
        r = manager.pack(self.store, self.builds, self.player(), dict(dict(projects=[ID, OTHER_ID], mode='additional'),
                                                                       name=name, **request))
        folder = Path(self.temp.name) / f'unzipped {name}'
        with zipfile.ZipFile(r['zip']) as z: z.extractall(folder)
        return folder, r

    def edit_record(self, game, variant):
        path = game / 'XEW/XComGame/Config/DefaultMaps.ini'
        lines = dep.lines_of(path.read_bytes())
        at = next(i for i, l in enumerate(lines) if dep.is_record(l) and dep.field(l, 'Name') == variant)
        lines[at] = dep.set_field(lines[at], 'DisplayName', 'Edited by hand')
        path.write_bytes(dep.EOL.join(lines))

    def drop_records(self, game, variant):
        path = game / 'XEW/XComGame/Config/DefaultMaps.ini'
        path.write_bytes(dep.EOL.join(l for l in dep.lines_of(path.read_bytes())
                                      if not (dep.is_record(l) and dep.field(l, 'Name') == variant)))

    def test_paired_council_switch_only_comments_the_source_mission_and_uninstalls(self):
        folder, _ = self.setup_pack('Paired Council', mode='replace')
        path = self.copy / 'XEW/XComGame/Config/DefaultMaps.ini'
        record = b'Maps=(Name="Original", DisplayName="Original_Rescue")'
        other = record.replace(b'Rescue', b'Assault')
        before = path.read_bytes() + dep.EOL.join([b'', record, other, b''])
        path.write_bytes(before)
        metadata = folder / 'pack.json'
        packed = json.loads(metadata.read_bytes())
        row = packed['maps'][0]
        row['pairedSources'] = ['Original']
        row['switch'].append('Original_Rescue')
        metadata.write_text(json.dumps(packed), encoding='utf-8', newline='\n')
        self.run_script(folder, 'Install.cmd', self.copy)
        after = dep.lines_of(path.read_bytes())
        self.assertIn(b';' + record, after)
        self.assertIn(other, after)
        self.run_script(folder, 'Uninstall.cmd', self.copy)
        self.assertEqual(path.read_bytes(), before)

    def test_uninstall_keeps_a_map_whose_records_were_edited_and_notes_what_it_left(self):
        self.more_missions(self.copy)
        folder, r = self.setup_pack('Edited')
        cooked = self.copy / 'XEW/XComGame/CookedPCConsole'
        state = self.copy / 'XCOM Map Workshop/packs' / f'{r["folder"]}.json'
        own = sorted(p.name for p in cooked.iterdir())
        self.run_script(folder, 'Install.cmd', self.copy)
        self.edit_record(self.copy, VARIANT)
        out = self.run_script(folder, 'Uninstall.cmd', self.copy)
        self.assertIn(f'the records of {VARIANT} have changed', out)
        self.assertIn(f'{VARIANT}.upk stays', out)
        self.assertTrue((cooked / f'{VARIANT}.upk').is_file())               # the edited map's files stay
        self.assertFalse((cooked / f'{OTHER}.upk').exists())                 # the other map's go
        self.assertEqual(self.records(self.copy, OTHER), [])
        left = json.loads(state.read_text(encoding='utf-8-sig'))             # still noted, with only what is left
        self.assertEqual([b['variant'] for b in left['added']], [VARIANT])
        self.assertIn(f'{VARIANT}.upk', [f['name'] for f in left['files']])
        self.assertNotIn(f'{OTHER}.upk', [f['name'] for f in left['files']])
        # an install over it stops until it is put right
        out = self.run_script_with(folder, 'Install.cmd', self.copy, code=1)
        self.assertIn('could not be taken out', out)
        # the records taken out by hand: the next Uninstall takes the files and forgets the pack
        self.drop_records(self.copy, VARIANT)
        self.run_script(folder, 'Uninstall.cmd', self.copy)
        self.assertEqual(sorted(p.name for p in cooked.iterdir()), own)
        self.assertFalse(state.exists())

    def test_the_folder_way_takes_its_drop_in_lines_back_with_the_folder(self):
        """On LWR 3.00.00 beta 18 and later the drop-in exclusion is the one line the scripts write in a config (the
        pack's ini can't carry it); the install says it changed that file, and Uninstall takes the line back with the
        folder, an ini the player edited included."""
        game = self.copy
        self.packs_game(game)
        (game / 'XEW/XComGame/Config/DefaultMutatorLoader.ini').write_bytes(MUTATOR_LOADER)
        spawns = game / 'XEW/XComGame/Config/DefaultRandomSpawns.ini'
        spawns.write_bytes(RANDOM_SPAWNS)
        self.package(exclusion=True)
        self.second()
        r = manager.pack(self.store, self.builds, self.player(), dict(projects=[ID, OTHER_ID], mode='additional', name='Dropped'))
        folder = Path(self.temp.name) / 'unzipped dropped'
        with zipfile.ZipFile(r['zip']) as z: z.extractall(folder)
        out = self.run_script(folder, 'Install.cmd', game)
        self.assertIn('drop-in exclusion(s) were added', out)
        self.assertIn('No other file of the game was changed', out)
        self.assertNotIn('No file of the game was changed', out)
        self.assertIn(VARIANT.encode(), spawns.read_bytes())
        there = game / 'XEW/XComGame/CookedPCConsole/LWRMapPacks' / r['folder']
        (there / 'XComLWRMapPacks.ini').write_bytes((there / 'XComLWRMapPacks.ini').read_bytes() + b'; edited by a player\r\n')
        out = self.run_script(folder, 'Uninstall.cmd', game)
        self.assertIn('Taken out', out)
        self.assertFalse(there.exists())
        self.assertEqual(spawns.read_bytes(), RANDOM_SPAWNS)
        self.assertFalse((game / 'XCOM Map Workshop/packs' / f'{r["folder"]}.json').exists())

    def test_this_pack_installed_the_cards_way_is_taken_out_first(self):
        """A state file of the cards way (Install.cmd of 0.6.0 to 0.7.2 on LWR 3.00.00 betas 15 to 17): its files are
        deleted by checksum and its folder once empty, then the pack goes into LWRMapPacks."""
        import hashlib
        game = self.copy
        self.packs_game(game)
        folder, r = self.setup_pack('Carded')
        described, mine = packed_files(folder)
        cooked = game / 'XEW/XComGame/CookedPCConsole'
        old = cooked / r['folder']
        old.mkdir()
        files = dict(mine, **{described['oldCard']: b'an old card'})
        files.pop('XComLWRMapPacks.ini')
        for name, data in files.items(): (old / name).write_bytes(data)
        state = game / 'XCOM Map Workshop/packs' / f'{r["folder"]}.json'
        state.parent.mkdir(parents=True)
        state.write_text(json.dumps(dict(pack=r['folder'], name='Carded', mode='additional', route='cards', folder=r['folder'],
                                         installedAt='2026-11-20T10:00:00', exclusions=[],
                                         files=[dict(name=f'{r["folder"]}\\{n}', sha256=hashlib.sha256(d).hexdigest())
                                                for n, d in files.items()])), encoding='utf-8')
        out = self.run_script(folder, 'Install.cmd', game)
        self.assertIn('taking the earlier install out first', out)
        self.assertIn(f'Taken out: the pack\'s folder {r["folder"]}, {len(files)} file(s)', out)
        self.assertFalse(old.exists())
        self.assertEqual(sorted(p.name for p in (cooked / 'LWRMapPacks' / r['folder']).iterdir()), sorted(mine))
        self.assertEqual(json.loads(state.read_text(encoding='utf-8-sig'))['route'], 'packs')

    def test_this_packs_copy_by_hand_in_the_old_place_is_taken_out_and_another_packs_folder_left(self):
        """A folder CookedPCConsole\\<Folder> holding this pack's own card (pack.json's oldCard), copied by hand: its card,
        README and map files deleted before the install, and said; a file of another kind stays, with the folder. A
        folder of that name with another pack's card is left as it is, and named."""
        game = self.copy
        self.packs_game(game)
        folder, r = self.setup_pack('By hand')
        described, mine = packed_files(folder)
        cooked = game / 'XEW/XComGame/CookedPCConsole'
        old = cooked / r['folder']
        old.mkdir()
        for name in (described['oldCard'], 'README.txt', f'{VARIANT}.upk', f'{OTHER}.upk'): (old / name).write_bytes(b'old')
        (old / 'My notes.txt').write_bytes(b'mine')
        out = self.run_script(folder, 'Install.cmd', game)
        self.assertIn(f'this pack\'s copy in CookedPCConsole\\{r["folder"]} (with its card {described["oldCard"]}', out)
        self.assertIn('was taken out: 4 file(s)', out)
        self.assertNotIn('is also in', out)
        self.assertEqual([p.name for p in old.iterdir()], ['My notes.txt'])
        self.assertTrue((cooked / 'LWRMapPacks' / r['folder'] / f'{VARIANT}.upk').is_file())
        self.run_script(folder, 'Uninstall.cmd', game)
        # another pack's card in a folder of that name: left, and named
        other = 'LWRMapPack_%04d.upk' % ((r['card'] + 1) % 10000)
        (old / other).write_bytes(b'someone else')
        (old / f'{VARIANT}.upk').write_bytes(b'theirs')
        out = self.run_script(folder, 'Install.cmd', game)
        self.assertIn(f'CookedPCConsole\\{r["folder"]} holds another pack\'s card ({other}): it is left as it is', out)
        self.assertIn(f'{VARIANT}.upk is also in {r["folder"]}', out)
        self.assertEqual(sorted(p.name for p in old.iterdir()), sorted(['My notes.txt', other, f'{VARIANT}.upk']))

    def test_a_classic_install_whose_lines_an_lwr_update_took_away_is_taken_out_first(self):
        """An Install.cmd of 0.6.0 to 0.7.2 on beta 18 found no card class and went the classic way; LWR's installer
        then put its own DefaultMaps.ini back. The new install takes the old one out (its lines are gone: as if taken
        out by hand; its files deleted) and puts the folder in LWRMapPacks."""
        game = self.copy
        self.more_missions(game)
        folder, r = self.setup_pack('Updated')
        maps = game / 'XEW/XComGame/Config/DefaultMaps.ini'
        before = maps.read_bytes()
        cooked = game / 'XEW/XComGame/CookedPCConsole'
        self.run_script_with(folder, 'Install.cmd', game, 'classic')
        self.assertTrue((cooked / f'{VARIANT}.upk').is_file())
        maps.write_bytes(before)                    # LWR's installer replaced the file
        self.packs_game(game)
        out = self.run_script(folder, 'Install.cmd', game)
        self.assertIn('taking the earlier install out first', out)
        self.assertNotIn('Left:', out)
        self.assertFalse((cooked / f'{VARIANT}.upk').exists() or (cooked / f'{OTHER}.upk').exists())
        self.assertEqual(maps.read_bytes(), before)
        self.assertTrue((cooked / 'LWRMapPacks' / r['folder'] / f'{OTHER}.upk').is_file())

    def test_an_lwr_beta_that_reads_cards_gets_the_classic_way(self):
        """LWR 3.00.00 betas 15 to 17 read cards and no folders: no card is made any more, so the pack goes in the
        classic way there, and the script says why."""
        game = self.copy
        self.more_missions(game)
        self.card_game(game)
        folder, r = self.setup_pack('Old beta')
        out = self.run_script(folder, 'Install.cmd', game)
        self.assertIn('reads map packs from cards and no pack folders', out)
        self.assertIn('Installed 2 map(s)', out)
        self.assertTrue((game / 'XEW/XComGame/CookedPCConsole' / f'{VARIANT}.upk').is_file())
        self.assertFalse((game / 'XEW/XComGame/CookedPCConsole/LWRMapPacks').exists())
        self.run_script(folder, 'Uninstall.cmd', game)

    def test_a_renamed_copy_of_the_games_exe_running_from_its_folder_stops_the_install(self):
        """KB-7's test on the players' side: a process whose image lies in the game's XEW\\Binaries\\Win32 and is a copy of
        the XComEW.exe there under another name (the same size and first 64 KB) is the game, and Install.cmd refuses;
        a program of another size there under a launcher's name is not. (A small Windows program stands in for the
        game: it runs a minute, with no window.)"""
        import os
        stand_in = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'PING.EXE'
        other = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'whoami.exe'
        if not stand_in.is_file() or not other.is_file(): self.skipTest('no PING.EXE or whoami.exe to stand in for the game')
        game = self.copy
        folder, r = self.setup_pack('Running')
        binaries = game / 'XEW/Binaries/Win32'
        binaries.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(stand_in, binaries / 'XComEW.exe')
        shutil.copyfile(stand_in, binaries / 'XCOMLauncher.exe')
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        running = subprocess.Popen([str(binaries / 'XCOMLauncher.exe'), '-n', '60', '127.0.0.1'], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, creationflags=flags)
        try:
            out = self.run_script_with(folder, 'Install.cmd', game, code=1)
            self.assertIn('XCOM is running', out)
            self.assertFalse((game / 'XCOM Map Workshop/packs' / f'{r["folder"]}.json').exists())
        finally:
            running.kill()
            running.wait(timeout=30)
        # the game's exe another program: what runs under the launcher's name is no copy of it
        shutil.copyfile(other, binaries / 'XComEW.exe')
        running = subprocess.Popen([str(binaries / 'XCOMLauncher.exe'), '-n', '60', '127.0.0.1'], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, creationflags=flags)
        try:
            self.assertIn('Installed 2 map(s)', self.run_script(folder, 'Install.cmd', game))
        finally:
            running.kill()
            running.wait(timeout=30)
        self.run_script(folder, 'Uninstall.cmd', game)

    def test_replace_switches_off_a_record_written_by_hand_with_spaces_around_its_equals_signs(self):
        """KB-11's twin for map packs: a base map's record written by hand as Name = "URB_Bar", DisplayName = "..."
        (the game reads it so, and so does the editor's own install since KB-11's fix) is one of the base map's
        records to the pack's Install.cmd too: Replace comments it out as it does the record written without blanks,
        and Uninstall.cmd puts it back."""
        folder, r = self.setup_pack('Spaced', mode='replace')
        switch = {m['variant']: m.get('switch') for m in json.loads((folder / 'pack.json').read_text(encoding='utf-8'))['maps']}
        self.more_missions(self.copy)       # Bar's terror and council records, which the pack's maps have none for
        path = self.copy / 'XEW/XComGame/Config/DefaultMaps.ini'
        lines = dep.lines_of(path.read_bytes())
        bar = [l for l in lines if dep.is_record(l) and dep.field(l, 'Name') == 'URB_Bar']
        mine = [l for l in bar if dep.field(l, 'DisplayName') in switch[VARIANT]]
        self.assertEqual((len(bar), len(mine)), (3, 1))
        spaced = mine[0].replace(b'Name="URB_Bar"', b'Name = "URB_Bar"', 1).replace(b'DisplayName="', b'DisplayName  =  "')
        self.assertEqual((dep.field(spaced, 'Name'), dep.field(spaced, 'DisplayName')), ('URB_Bar', dep.field(mine[0], 'DisplayName')))
        lines[lines.index(mine[0])] = spaced
        path.write_bytes(dep.EOL.join(lines))
        before = path.read_bytes()
        self.run_script(folder, 'Install.cmd', self.copy)
        maps = dep.lines_of(path.read_bytes())
        self.assertIn(b';' + spaced, maps)
        self.assertNotIn(spaced, maps)
        for line in bar:
            if line != mine[0]: self.assertIn(line, maps)      # the records the pack's maps have none for stay in use
        self.run_script(folder, 'Uninstall.cmd', self.copy)
        self.assertEqual(path.read_bytes(), before)

        # Plain EW's Covert Extraction records can omit the quotes on Name as well as MapName.
        bare = spaced.replace(b'Name = "URB_Bar"', b'Name = URB_Bar')
        bare_config = before.replace(spaced, bare)
        path.write_bytes(bare_config)
        self.run_script(folder, 'Install.cmd', self.copy)
        self.assertIn(b';' + bare, dep.lines_of(path.read_bytes()))
        self.run_script(folder, 'Uninstall.cmd', self.copy)
        self.assertEqual(path.read_bytes(), bare_config)

    def test_a_config_is_replaced_whole_or_left_as_it_was(self):
        """(review finding 26's leftover) The scripts write a config beside itself and put it in its place: none of
        their temporary files is left, and a config that can't be replaced (here read-only) stays byte for byte."""
        import os
        import stat
        self.more_missions(self.copy)
        folder, r = self.setup_pack('Whole')
        config = self.copy / 'XEW/XComGame/Config'
        maps = config / 'DefaultMaps.ini'
        before = maps.read_bytes()
        self.assertIn('Installed 2 map(s)', self.run_script(folder, 'Install.cmd', self.copy))
        self.assertNotEqual(maps.read_bytes(), before)
        self.assertEqual(list(config.glob('*.pack-new')), [])
        self.assertIn('exactly as it was before the pack', self.run_script(folder, 'Uninstall.cmd', self.copy))
        self.assertEqual((maps.read_bytes(), list(config.glob('*.pack-new'))), (before, []))
        os.chmod(maps, stat.S_IREAD)
        try:
            out = self.run_script_with(folder, 'Install.cmd', self.copy, code=1)
        finally:
            os.chmod(maps, stat.S_IREAD | stat.S_IWRITE)
        self.assertIn('could not be replaced', out)
        self.assertIn('it is left as it was', out)
        self.assertEqual(maps.read_bytes(), before)
        self.assertEqual(list(config.glob('*.pack-new')), [])

    def test_the_scripts_run_from_powershell_7(self):
        """Review finding 25: a suite (or a user) in PowerShell 7 hands Windows PowerShell 7's module path, where it does
        not find Get-FileHash. Install.cmd clears it, so the scripts work the same."""
        pwsh = shutil.which('pwsh')
        if not pwsh: self.skipTest('PowerShell 7 is not installed')
        home = subprocess.run([pwsh, '-NoProfile', '-Command', '$PSHOME'], capture_output=True, text=True, timeout=60).stdout.strip()
        if not home or not (Path(home) / 'Modules').is_dir(): self.skipTest('PowerShell 7 has no Modules folder')
        env = pack_env([Path(home) / 'Modules'])
        self.assertIn('Get-FileHash: False', powershell_report(env))       # the trap, as a PowerShell 7 shell sets it
        self.more_missions(self.copy)
        folder, r = self.setup_pack('From seven')
        out = self.run_script_with(folder, 'Install.cmd', self.copy, env=env)
        self.assertIn('Installed 2 map(s)', out)
        self.assertIn('exactly as it was before the pack', self.run_script_with(folder, 'Uninstall.cmd', self.copy, env=env))


if __name__ == '__main__':
    unittest.main()
