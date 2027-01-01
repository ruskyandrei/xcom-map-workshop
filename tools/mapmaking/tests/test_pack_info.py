"""Inspect a map pack through the installed command interface without a workspace, server or game."""
import contextlib
import io
import json
import zipfile

import mapmaking_fixtures as fx
import mapmaker


INI = 'XComLWRMapPacks.ini'
HEADER = b'[XComMutator.LWRMapPacks]\r\n'
OLD = HEADER + b'; Map pack v99\r\n+Maps=(Name="Yard", DisplayName="Old station")\r\n'
PACK = OLD + (
    b'+Maps=(Name="YARD", DisplayName="Other mission")\r\n'
    b'+MapInfo=(Map="Yard", Key="AlienDensity", Value="Light")\r\n'
    b'+MapInfo=(Map="Yard", Key="WorkshopPackName", Value="Rail maps")\r\n'
    b'+MapInfo=(Map="Yard", Key="WorkshopPackVersion", Value="3")\r\n'
    b'+MapInfo=(Map="Yard", Key="WorkshopMapRevision", Value="0")\r\n'
    b'+MapInfo=(Map="Yard", Key="WorkshopBuildVersion", Value="1.0.1")\r\n'
    b'+Maps=(Name="Dock")\r\n')
YARD = dict(map='Yard', packName='Rail maps', packVersion='3', mapRevision='0', buildVersion='1.0.1')


class PackInfo(fx.Computer):
    def command(self, path, *args, code=0):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            actual = mapmaker.main(['pack-info', str(path), *args, '--json'])
        answer = json.loads(output.getvalue())
        self.assertEqual(actual, code, answer)
        if code:
            self.assertIn('next', answer)
        return answer['data']

    def test_zip_folder_and_file_give_the_same_build_without_extraction(self):
        folder = self.home / 'Rail maps'
        folder.mkdir()
        ini = folder / INI
        ini.write_bytes(PACK)
        archive = self.home / 'Rail maps v99.zip'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('CookedPCConsole/LWRMapPacks/Rail_maps/' + INI, PACK)
            z.writestr('pack.json', '{"version":99}')
        before = {p: p.read_bytes() for p in self.home.rglob('*') if p.is_file()}
        for source in (archive, folder, ini):
            with self.subTest(source=source):
                self.assertEqual(self.command(source, '--map', 'yaRd.UPK')['maps'], [YARD])
        self.assertEqual(self.command(archive)['maps'], [
            YARD, dict(map='Dock', packName=None, packVersion=None, mapRevision=None, buildVersion=None)])
        self.assertEqual(before, {p: p.read_bytes() for p in self.home.rglob('*') if p.is_file()})

    def test_legacy_pack_and_display_name_filter(self):
        ini = self.home / INI
        ini.write_bytes(OLD)
        self.assertEqual(self.command(ini, '--map', 'Yard')['maps'], [
            dict(map='Yard', packName=None, packVersion=None, mapRevision=None, buildVersion=None)])
        self.assertEqual(self.command(ini, '--map', 'Old station', code=2)['code'], 'pack-map-missing')
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(mapmaker.main(['pack-info', str(ini)]), 0)
        self.assertIn('unknown', output.getvalue())
        self.assertNotIn('v99', output.getvalue())

    def test_reject_missing_ambiguous_conflicting_or_damaged_input(self):
        ini, archive = self.home / INI, self.home / 'packs.zip'
        self.assertEqual(self.command(ini, code=4)['code'], 'pack-unreadable')
        for count in (0, 2):
            with zipfile.ZipFile(archive, 'w') as z:
                for i in range(count):
                    z.writestr(f'{i}/{INI}', PACK)
            self.assertEqual(self.command(archive, code=1)['code'], 'pack-ini-count')
        archive.write_bytes(b'broken')
        self.assertEqual(self.command(archive, code=1)['code'], 'pack-unreadable')
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr(INI, OLD + b' ' * (4 << 20))
        self.assertEqual(self.command(archive, code=1)['code'], 'pack-ini-size')
        for data in (HEADER, OLD.replace(b'+Maps', b'Maps'),
                     HEADER + b'+Maps=(Name="Dock",Name[1]="broken")',
                     PACK + b'+MapInfo=(Map="Dock",Key="WorkshopBuildVersion",Value=(bad=1))',
                     PACK + b'+MapInfo=(Map="YARD", Key="WorkshopPackVersion", Value="4")\r\n'):
            ini.write_bytes(data)
            self.assertEqual(self.command(ini, code=1)['code'], 'pack-unreadable')

    def test_help_names_the_input_and_output(self):
        with contextlib.redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit) as stop:
            mapmaker.main(['pack-info', '--help'])
        self.assertEqual(stop.exception.code, 0)
        for term in (INI, '--map', 'data.maps', 'null'):
            self.assertIn(term, output.getvalue())
