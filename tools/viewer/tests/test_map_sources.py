"""One source of maps (map_sources.py; the import map plan, M1): a scratch install and a scratch library of imported
maps, and what the map list, the exporter's runner, the names and the texture caches' link make of them."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from viewer_fixtures import SLOT, dep, game_folder, library_map, library_record, record  # noqa: E402
import catalogue  # noqa: E402
import exports  # noqa: E402
import map_sources  # noqa: E402
import outputnames  # noqa: E402
import package  # noqa: E402

ZONE = 'LZArray=(MapName="EU_Place",ESpawnLoc=ESL_Normal,StartLoc=(X=1,Y=2,Z=3),StartDir=ELZD_North)'
RULE = '+arrMapRules=(Map="EU_Place")'


class Sources(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.game, self.library = root / 'game', root / 'Imported maps'
        game_folder(self.game, dep.set_field(record('liquorstore'), 'DisplayName', SLOT))
        (self.game / 'XEW/XComGame/Config/DefaultMiniMods.ini').write_text('[X]\n+arrMapRules=(Map="URB_Bar")\n',
                                                                            encoding='latin-1')
        (self.game / 'XComGame/CookedPCConsole').mkdir(parents=True)
        (self.game / 'XComGame/CookedPCConsole/patch_base.upk').write_bytes(b'base game')
        self.place = library_map(self.library, 'EU_Place', label='Place',
                                 records=[library_record('EU_Place', streams=('CIN_DropshipIntros_EU_Place', 'patch_base')),
                                          library_record('EU_Place', mission='eMission_TerrorSite',
                                                         display='EU_Place (Place, Terror) |0')],
                                 landing=[ZONE], minimods=[RULE], streams=['CIN_DropshipIntros_EU_Place'])
        library_map(self.library, 'Bare')       # no record at all

    def test_the_librarys_maps_are_read_from_their_folders(self):
        found = map_sources.library(self.library)
        self.assertEqual(sorted(found), ['Bare', 'EU_Place'])
        self.assertEqual(found['EU_Place']['package'], self.place / 'EU_Place.upk')
        self.assertEqual(map_sources.library(None), {})
        self.assertEqual(map_sources.library(self.library / 'nowhere'), {})

    def test_a_folder_that_is_not_a_map_is_left_out(self):
        (self.library / 'Stray').mkdir()
        (self.library / 'Stray' / 'map.json').write_text('{"schema": "something else"}', encoding='utf-8')
        other = library_map(self.library, 'Renamed')
        (other / 'Renamed.upk').rename(other / 'Other.upk')        # no package of its name
        broken = library_map(self.library, 'Broken')
        (broken / 'map.json').write_text('{', encoding='utf-8')
        self.assertEqual(sorted(map_sources.library(self.library)), ['Bare', 'EU_Place'])

    def test_the_map_list_has_the_installs_maps_and_the_librarys(self):
        maps = map_sources.maps(self.game, self.library)
        self.assertIn('URB_Bar', maps)
        self.assertNotIn('imported', maps['URB_Bar'])
        place = maps['EU_Place']
        self.assertTrue(place['imported'])
        self.assertEqual((place['label'], place['groups']), ('Place', ['abduction', 'terror']))
        self.assertEqual([m['type'] for m in place['missions']], ['Abduction', 'TerrorSite'])
        self.assertEqual((maps['Bare']['groups'], maps['Bare']['missions']), ([], []))
        self.assertEqual(sorted(map_sources.maps(self.game, None)), sorted(n for n in maps if n not in ('Bare', 'EU_Place')))

    def test_the_games_map_comes_first_on_a_shared_name(self):
        library_map(self.library, 'urb_bar', data=b'not the game\'s')
        self.assertNotIn('imported', map_sources.maps(self.game, self.library)['URB_Bar'])
        self.assertNotIn('urb_bar', map_sources.maps(self.game, self.library))
        self.assertEqual(map_sources.package_of(self.game, self.library, 'URB_Bar'),
                         self.game / 'XEW/XComGame/CookedPCConsole/URB_Bar.upk')
        self.assertFalse(map_sources.is_imported(self.game, self.library, 'URB_Bar'))

    def test_files_records_and_lines_of_a_library_map(self):
        self.assertEqual(map_sources.package_of(self.game, self.library, 'eu_place'), self.place / 'EU_Place.upk')
        self.assertIsNone(map_sources.package_of(self.game, None, 'EU_Place'))
        self.assertTrue(map_sources.is_imported(self.game, self.library, 'EU_Place'))
        # its streams: the install's folders first (the base game's too), then its own folder
        self.assertEqual(map_sources.stream_file(self.game, self.library, 'EU_Place', 'CIN_DropshipIntros_EU_Place'),
                         self.place / 'CIN_DropshipIntros_EU_Place.upk')
        self.assertEqual(map_sources.stream_file(self.game, self.library, 'EU_Place', 'patch_base'),
                         self.game / 'XComGame/CookedPCConsole/patch_base.upk')
        self.assertEqual(map_sources.stream_file(self.game, self.library, 'URB_Bar', 'CIN_DropshipIntros'),
                         self.game / 'XEW/XComGame/CookedPCConsole/CIN_DropshipIntros.upk')
        self.assertIsNone(map_sources.stream_file(self.game, None, 'EU_Place', 'CIN_DropshipIntros_EU_Place'))
        self.assertEqual(len(map_sources.records_of(self.game, self.library, 'EU_Place')), 2)
        self.assertEqual(len(map_sources.records_of(self.game, self.library, 'URB_Bar')), 1)      # the install's
        self.assertEqual(map_sources.landing_zones_of(self.game, self.library, 'EU_Place'), [ZONE])
        self.assertEqual(map_sources.landing_zones_of(self.game, self.library, 'URB_Bar'),
                         ['LZArray=(MapName="URB_Bar",StartLoc=(X=1,Y=2,Z=3))'])
        self.assertEqual(map_sources.mini_mods_of(self.game, self.library, 'EU_Place'), [RULE])
        self.assertEqual(map_sources.mini_mods_of(self.game, self.library, 'URB_Bar'), ['+arrMapRules=(Map="URB_Bar")'])
        self.assertEqual(map_sources.caches_elsewhere(self.game), self.game / 'XEW/XComGame/CookedPCConsole')

    def test_the_librarys_names_are_claimed(self):
        self.assertEqual(map_sources.library_names(self.library), ['Bare', 'EU_Place', 'CIN_DropshipIntros_EU_Place'])
        claims = outputnames.Claims(games=[self.game], imported=self.library)
        self.assertIn('imported maps', claims.taken(['eu_place']))
        self.assertIsNone(outputnames.Claims(games=[self.game]).taken(['EU_Place']))
        # a new project on it gets the names of the intro its records stream
        self.assertEqual(outputnames.base_streams(self.game, 'EU_Place', self.library),
                         ['CIN_DropshipIntros_EU_Place', 'patch_base', 'CIN_DropshipIntros'])
        self.assertEqual(outputnames.base_streams(self.game, 'EU_Place'), [])

    def test_the_catalogue_lists_a_library_map_as_imported(self):
        listed = catalogue.with_install(dict(defaultMap=None, maps={}), map_sources.maps(self.game, self.library))
        shown = {m['id']: m for m in catalogue.public_catalogue(listed)['maps']}
        self.assertTrue(shown['EU_Place']['imported'])
        self.assertNotIn('imported', shown['URB_Bar'])
        self.assertEqual(shown['Bare']['groups'], ['other'])
        # first open exports it like any map, with its own records and the install's folders
        runner = exports.ExportRunner(listed, self.library.parent / 'cache', self.game, imported=self.library)
        command = runner.export_command('EU_Place')
        self.assertEqual(command[command.index('export') + 1], str(self.place / 'EU_Place.upk'))
        self.assertEqual(command[command.index('--records') + 1], str(self.place / 'map.json'))
        self.assertEqual(command[command.index('--game') + 1], str(self.game))
        self.assertNotIn('--records', runner.export_command('URB_Bar'))

        # An imported build prepared before the actor-list fix is offered for re-export on open.
        import export
        listed['maps']['EU_Place'].update(ready=True, priority=(60,))
        shown = {m['id']: m for m in catalogue.public_catalogue(listed, export.EXPORT_VERSION)['maps']}
        self.assertTrue(shown['EU_Place']['outdated'])

    def test_a_map_taken_out_is_not_listed_again(self):
        """Its exports stay in the cache; the server's list, made at its start, leaves them out (map_import.remove keeps
        the map's folder under .workshop/deleted)."""
        import viewer
        kept = self.library.joinpath(*map_sources.REMOVED)
        for folder in ('Gone 2026-12-08 010101', 'Gone 2026-12-08 020202 (2)', 'EU_Place 2026-12-07 101010', 'not a map!'):
            (kept / folder).mkdir(parents=True)
        self.assertEqual(map_sources.removed_names(self.library), ['EU_Place', 'Gone'])
        self.assertEqual(map_sources.removed_names(None), [])
        exported = lambda name: dict(id=name, name=name, label=name, root=self.library.parent, scope='map', ready=True,  # noqa: E731
                                    sha256='0' * 64)
        listed, _ = viewer.install_catalogue(dict(defaultMap='Gone', maps=dict(Gone=exported('Gone'), EU_Place=exported('EU_Place'))),
                                             self.library.parent / 'cache', dict(game=self.game), imported=self.library)
        self.assertNotIn('Gone', listed['maps'])
        self.assertIn('EU_Place', listed['maps'])         # imported again since: listed
        self.assertNotEqual(listed['defaultMap'], 'Gone')

    def test_records_from_a_file(self):
        lines = self.library.parent / 'lines.txt'
        lines.write_text('; a comment\n+Maps=( Name="A" )\n;Maps=( Name="Off" )\n  Maps=( Name="B" )\n', encoding='latin-1')
        self.assertEqual(map_sources.records_file(lines), ['Maps=( Name="A" )', 'Maps=( Name="B" )'])
        self.assertEqual(len(map_sources.records_file(self.place / 'map.json')), 2)
        other = self.library.parent / 'other.json'
        other.write_text(json.dumps(dict(schema='x')), encoding='utf-8')
        with self.assertRaises(ValueError):
            map_sources.records_file(other)

    def test_the_default_folder_is_beside_the_projects(self):
        import settings
        temp = Path(tempfile.mkdtemp(dir=self.library.parent))
        path = temp / 'settings.json'
        path.write_text(json.dumps(dict(projects=str(temp / 'here' / 'projects'))), encoding='utf-8')
        self.assertEqual(settings.load_settings(path)['imported'], temp / 'here' / 'Imported maps')
        path.write_text(json.dumps(dict(imported=str(temp / 'mine'))), encoding='utf-8')
        self.assertEqual(settings.load_settings(path)['imported'], temp / 'mine')


class CacheLinks(unittest.TestCase):
    """A library map's caches: its own folder's first, then the install's, through one link beside a copy of it in a
    build's work folder (package.link_caches), and a map written from that copy follows the link."""

    def test_a_link_names_several_folders_in_order(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            own, game, work, grown = root / 'own', root / 'game', root / 'work', root / 'grown'
            for folder in (own, game):
                folder.mkdir()
            (own / 'Mine.tfc').write_bytes(b'mine')
            (game / 'Textures.tfc').write_bytes(b'game')
            package.link_caches(work, own, game)
            self.assertEqual(package.linked_folders(work), [own.resolve(), game.resolve()])
            self.assertEqual(package.cache_file(work, 'Mine'), own.resolve() / 'Mine.tfc')
            self.assertEqual(package.cache_file(work, 'Textures'), game.resolve() / 'Textures.tfc')
            self.assertEqual(package.cache_file(work, 'Nowhere'), own.resolve() / 'Nowhere.tfc')     # the first named
            # a folder linked elsewhere gives the folders it names (a staged map's, a grown map's)
            package.link_caches(grown, work)
            self.assertEqual(package.linked_folders(grown), [own.resolve(), game.resolve()])
            # one folder: the one line, as before
            package.link_caches(grown, game)
            self.assertEqual((grown / package.CACHE_FOLDER_LINK).read_text(encoding='utf-8'), f'{game.resolve()}\n')


if __name__ == '__main__':
    unittest.main()
