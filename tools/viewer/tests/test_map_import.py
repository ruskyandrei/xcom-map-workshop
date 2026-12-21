"""Import a map (map_import.py; the import map plan, M2): what the import step reads beside a package (a map pack's
lines, DefaultMaps.ini and Long War's files, a build's folder with its manifest), the name it suggests, the copy into
the library of imported maps (the map's own texture cache moved inside it, its own copies named for its name, records
made where none was found), the removal, the routes, and what a map maker's workspace may read of a library map to copy
it (its files by their hashes, no other path), on a scratch install and made-up packages."""
from functools import partial
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from viewer_fixtures import SLOT, dep, game_folder, library_map, made_up_map, prefab, record, tiny_package  # noqa: E402
from library import LibraryRunner  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
import map_import  # noqa: E402
import map_sources  # noqa: E402
import mapsini  # noqa: E402
from viewer import Handler, Live, LocalServer  # noqa: E402

PLACE = '(X=0, Y=0, Z=0), Rot=(Pitch=0, Yaw=0, Roll=0)'


def zone(name, x=1):
    return f'LZArray=(MapName="{name}",ESpawnLoc=ESL_Normal,StartLoc=(X={x},Y=2,Z=3),StartDir=ELZD_North)'


def rule(name):
    return f'AbductionMapRules=(iMaxDifficulty=eMissionDiff_Moderate, Map="{name}")'


def map_record(name, streams=('CIN_DropshipIntros',), mission='eMission_Abduction', display=None, rotation='True'):
    """A record as the game's and the builds' are written (blanks inside, streams last)."""
    slots = ', '.join(f'StreamingMaps[{k}]=( MapName="{s}", Loc={PLACE} )' for k, s in enumerate(streams))
    return (f'Maps=( MapFamily="URB_Shop", Name="{name}", DisplayName="{display or name + " (Beta/Functionality Complete Shop) |0"}", '
            f'MissionType={mission}, bInRotation={rotation}, TimeOfDay=eMissionTime_Night, ShipType=eShip_None, '
            f'CouncilType=eFCMType_None, NewMap=True, {slots} )')


class Scratch(unittest.TestCase):
    """A scratch install (Bar, its landing intro, LWR's first mission), a library of imported maps and folders of files
    from elsewhere."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game, self.library = self.root / 'game', self.root / 'Imported maps'
        game_folder(self.game, dep.set_field(record('liquorstore'), 'DisplayName', SLOT))

    def put(self, folder, name, licensee=64, cache=None, streams=(), tfc=True, **texture):
        """The map `name` in `folder` (made_up_map, its texture's `mips` and `size` from `texture`), with its cache's
        file when `tfc`, and a file for each of `streams`. Its path."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        data, cached = made_up_map(licensee, cache, **texture)
        (folder / f'{name}.upk').write_bytes(data)
        if cache and tfc:
            (folder / f'{cache}.tfc').write_bytes(cached)
        for stream in streams:
            (folder / f'{stream}.upk').write_bytes(stream.encode())
        return folder / f'{name}.upk'

    def pack(self):
        """A converted map as a map pack holds it (EU_Maps/): Enemy Unknown's format, its own landing copy, an ini of
        records and zones for it and another map, and a stream the install lacks (one of Long War's patch levels)."""
        folder = self.root / 'EU_Maps'
        path = self.put(folder, 'EU_Place', licensee=59, streams=['CIN_DropshipIntros_EU_Place'])
        lines = ['[XComMutator.LWRMapPacks]',
                 '+Maps=' + map_record('EU_Place', ('CIN_DropshipIntros_EU_Place', 'patch_gone', 'CIN_DropshipIntros'))[5:],
                 '+Maps=' + map_record('EU_Other')[5:],
                 '+LZArray=' + zone('EU_Place')[8:], '+LZArray=' + zone('EU_Place', 9)[8:], '+LZArray=' + zone('EU_Other')[8:], '']
        (folder / 'XComLWRMapPacks.ini').write_text('\r\n'.join(lines), encoding='latin-1', newline='')
        (folder / 'README.txt').write_text('Drop the files into the pack folder.\n', encoding='latin-1')
        return path

    def build(self, name='My_Build', variant=None):
        """A map this editor built (<builds>/<name>/CookedPCConsole/<name>.upk, its manifest.json one folder up, its
        lightmaps in <name>_Lighting.tfc beside it, its landing copy and a stream copy named for it): on Bar, its
        records the Build's own lines (out of rotation, for plays), one for Bar's abduction record and one for an added
        bomb mission."""
        top = self.root / 'builds' / name
        cooked = top / 'CookedPCConsole'
        streams = [f'CIN_DropshipIntros_{name}', f'URB_Shop_Stream_{name}']
        path = self.put(cooked, name, cache=f'{name}_Lighting', streams=streams)
        records = [map_record(name, streams + ['patch_shop'], rotation='False') + '   ',
                   map_record(name, streams[:1], mission='eMission_Special', rotation='False')]
        manifest = dict(schema=map_import.BUILD_SCHEMA, schemaVersion=1, variant=variant or name, patch=f'patch_{name.lower()}',
                        source=dict(map='URB_Bar', sha256='b' * 64),
                        files={f'CookedPCConsole/{f}.upk': 'a' * 64 for f in [name] + streams},
                        config=dict(maps=records, missions=['Abduction', 'Council bomb'], recordMissions=[[0], ['Special/Bomb']],
                                    landingZones=[zone(name), zone(name, 5)],
                                    miniMods=[rule(name)], missionsFromProject=True, landingZonesFromProject=True))
        (top / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8', newline='\n')
        (self.game / 'XEW/XComGame/CookedPCConsole/patch_shop.upk').write_bytes(b'patch')
        return path


class Lines(unittest.TestCase):
    def test_rope_intro_for_a_map_with_two_different_fast_rope_landings(self):
        for name in ('CIN_FastropeIntros_Map', 'CIN_FastropeIntros_Rope_Map'):
            self.assertEqual(map_import.own_intro(name, 'Map'), 'CIN_FastropeIntros')
            self.assertIsNone(map_import.own_intro(name, 'Other'))

    def test_the_lines_naming_the_map(self):
        text = '\r\n'.join(['; the pack', '+Maps=( Name="EU_Place", MissionType=eMission_Abduction )', '+Maps=( Name="EU_Other" )',
                            ';Maps=( Name="EU_Place", MissionType=eMission_TerrorSite )', '+LZArray=(MapName="EU_Place",X=1)',
                            '+LZArray=(MapName="EU_Other",X=1)', rule('EU_Place'), ';' + rule('EU_Place'), rule('EU_Placed')])
        records, zones, rules = map_import.lines_in(text, 'eu_place')
        self.assertEqual(records, ['Maps=( Name="EU_Place", MissionType=eMission_Abduction )'])
        self.assertEqual((zones, rules), (['LZArray=(MapName="EU_Place",X=1)'], [rule('EU_Place')]))
        # a record switched off counts only in a DefaultMaps.ini with no live one
        off = ';Maps=( Name="EU_Place" )\r\n'
        self.assertEqual(map_import.lines_in(off, 'EU_Place')[0], [])
        self.assertEqual(map_import.lines_in(off, 'EU_Place', commented=True)[0], ['Maps=( Name="EU_Place" )'])
        self.assertEqual(len(map_import.lines_in(text, 'EU_Place', commented=True)[0]), 1)

    def test_a_readable_name_from_the_package_name(self):
        for name, label in (('EU_GasStation', 'EU Gas Station'), ('URB_Museum_Euro', 'URB Museum Euro'),
                            ('Test_exalt_fast_food', 'Test exalt fast food'), ('Farm2', 'Farm 2')):
            self.assertEqual(map_import.label_of(name), label)

    def test_lines_take_the_new_name(self):
        line = map_record('Old_Map', ('CIN_DropshipIntros_Old_Map', 'URB_Shop_Stream_Old_Map', 'CIN_DropshipIntros'))
        copies = {'CIN_DropshipIntros_Old_Map': 'CIN_DropshipIntros_New_Map', 'URB_Shop_Stream_Old_Map': 'URB_Shop_Stream_New_Map'}
        out = map_import.renamed(line, 'Old_Map', 'New_Map', copies)
        self.assertEqual(mapsini.field(out, 'Name'), 'New_Map')
        self.assertEqual(mapsini.field(out, 'DisplayName'), 'New_Map (Beta/Functionality Complete Shop) |0')
        self.assertEqual(mapsini.field(out, 'MapFamily'), 'URB_Shop')
        self.assertEqual(mapsini.slot_streams(out), ['CIN_DropshipIntros_New_Map', 'URB_Shop_Stream_New_Map', 'CIN_DropshipIntros'])
        bare = line.replace('MapName="URB_Shop_Stream_Old_Map"', 'MapName=URB_Shop_Stream_Old_Map')
        self.assertEqual(map_import.renamed(bare, 'Old_Map', 'New_Map', copies), out)
        self.assertEqual(map_import.renamed(zone('Old_Map'), 'Old_Map', 'New_Map'), zone('New_Map'))
        self.assertEqual(map_import.renamed(rule('Old_Map'), 'Old_Map', 'New_Map'), rule('New_Map'))
        self.assertEqual(map_import.renamed(line, 'Old_Map', 'Old_Map'), line)
        # a display name that does not start with the map's name is kept whole
        other = map_record('Old_Map', display='Somewhere (Shop) |0')
        self.assertEqual(mapsini.field(map_import.renamed(other, 'Old_Map', 'New_Map'), 'DisplayName'), 'Somewhere (Shop) |0')


class Reading(Scratch):
    def test_many_taken_names_read_the_library_once_for_a_suggestion(self):
        path = self.put(self.root / 'incoming', 'Place')
        for n in range(1, 65):
            library_map(self.library, 'Place' if n == 1 else f'Place_{n}')
        with mock.patch.object(map_sources, 'library_names', wraps=map_sources.library_names) as names:
            self.assertEqual(map_import.read(path, self.game, self.library)['name']['suggestion'], 'Place_65')
            names.assert_called_once_with(self.library)

    def test_actor_list_warning_distinguishes_unreadable_from_empty(self):
        for name, owner in [('Empty', 2), ('Damaged', 0)]:
            path = self.put(self.root / 'loose', name, actor_owner=owner)
            found = map_import.read(path, self.game, self.library)
            entry = map_import.import_map(path, {}, self.game, self.library)
            for record in (found, entry):
                self.assertEqual(record.get('actorListUnreadable', False), owner == 0)
                self.assertEqual(record['notes'].count(map_sources.ACTOR_LIST_NOTE), int(owner == 0))

    def test_a_map_packs_map(self):
        found = map_import.read(self.pack(), self.game, self.library)
        self.assertEqual((found['fileName'], found['licensee'], found['format']), ('EU_Place.upk', 59, 'eu'))
        self.assertEqual(found['name'], dict(value='EU_Place', free=True, why=None, suggestion=None))
        self.assertEqual(found['label'], 'EU Place')
        self.assertEqual({k: found['records'][k] for k in ('source', 'count', 'landingZones', 'zonesSource', 'miniMods')},
                         dict(source='XComLWRMapPacks.ini', count=1, landingZones=2, zonesSource='XComLWRMapPacks.ini', miniMods=0))
        self.assertEqual(found['records']['missions'], [dict(group='abduction', type='Abduction', label='Abduction')])
        self.assertEqual([(s['name'], s['state'], s['patch']) for s in found['streams']],
                         [('CIN_DropshipIntros_EU_Place', 'beside', False), ('patch_gone', 'missing', True),
                          ('CIN_DropshipIntros', 'game', False)])
        # its own landing copy (a file the reader can't read for its cases here)
        self.assertEqual(found['landing'], dict(stream='CIN_DropshipIntros_EU_Place', state='beside', own=True, names=None))
        self.assertEqual(found['caches'], [])
        self.assertEqual(len(found['notes']), 1)
        self.assertIn("Long War's patch levels", found['notes'][0])
        self.assertEqual(len(found['missionKinds']), 7)
        self.assertTrue(all(k['label'] and k['needs'] for k in found['missionKinds']))

    def test_defaultmaps_and_long_wars_files(self):
        folder = self.root / 'loose'
        path = self.put(folder, 'My_Map')
        (folder / 'DefaultMaps.ini').write_text('[XComGame.XComMapManager]\r\n' + map_record('Other') + '\r\n;'
                                                + map_record('My_Map') + '\r\n', encoding='latin-1', newline='')
        (folder / 'DefaultLZMutator.ini').write_text('[XComLZMutator.XComLZMutator]\r\n' + zone('My_Map') + '\r\n', encoding='latin-1')
        (folder / 'DefaultMiniMods.ini').write_text('[XComMiniMods]\r\n' + rule('My_Map') + '\r\n', encoding='latin-1')
        found = map_import.read(path, self.game, self.library)['records']
        self.assertEqual((found['source'], found['count'], found['zonesSource'], found['landingZones'], found['miniMods']),
                         ('DefaultMaps.ini', 1, 'DefaultLZMutator.ini', 1, 1))
        beside = map_import.records_beside(path, 'My_Map')
        self.assertEqual((beside['modsSource'], beside['miniMods']), ('DefaultMiniMods.ini', [rule('My_Map')]))

    def test_a_map_this_editor_built(self):
        found = map_import.read(self.build(), self.game, self.library)
        self.assertEqual((found['licensee'], found['format']), (64, 'ew'))
        self.assertEqual({k: found['records'][k] for k in ('source', 'count', 'landingZones', 'miniMods')},
                         dict(source='My_Build/manifest.json', count=2, landingZones=2, miniMods=1))
        self.assertEqual([(s['name'], s['state']) for s in found['streams']],
                         [('CIN_DropshipIntros_My_Build', 'beside'), ('URB_Shop_Stream_My_Build', 'beside'), ('patch_shop', 'game')])
        self.assertEqual(found['caches'], [dict(name='My_Build_Lighting', textures=1, state='beside', inside=True)])
        self.assertEqual(found['notes'], [])
        # its records in rotation as a campaign install puts them: as Bar's record is, the added bomb mission out
        beside = map_import.records_beside(self.build(), 'My_Build', self.game)['records']
        self.assertEqual([mapsini.unquoted(r, 'bInRotation') for r in beside], ['True', 'False'])
        self.assertEqual([mapsini.slot_streams(r) for r in beside],
                         [['CIN_DropshipIntros_My_Build', 'URB_Shop_Stream_My_Build', 'patch_shop'], ['CIN_DropshipIntros_My_Build']])
        # (as the manifest has them where the install is not known)
        beside = map_import.records_beside(self.build(), 'My_Build')['records']
        self.assertEqual([mapsini.unquoted(r, 'bInRotation') for r in beside], ['False', 'False'])
        # a manifest of another build is not this map's
        other = self.build('Elsewhere', variant='Someone_Else')
        self.assertEqual(map_import.read(other, self.game, self.library)['records']['count'], 0)

    def test_a_map_with_no_record(self):
        found = map_import.read(self.put(self.root / 'loose', 'Bare_Map'), self.game, self.library)
        self.assertEqual((found['records']['count'], found['records']['source'], found['landing']), (0, None, None))
        self.assertEqual(len(found['notes']), 1)
        self.assertIn('No record of it was found', found['notes'][0])

    def test_a_taken_name_gets_a_free_one(self):
        # the game's package
        found = map_import.read(self.put(self.root / 'loose', 'URB_Bar'), self.game, self.library)['name']
        self.assertEqual((found['free'], found['why'], found['suggestion']), (False, 'the game has a package of that name', 'URB_Bar_2'))
        # the library's map
        library_map(self.library, 'EU_Place')
        found = map_import.read(self.pack(), self.game, self.library)['name']
        self.assertEqual((found['why'], found['suggestion']), ('your imported maps have a map of that name', 'EU_Place_2'))
        # what a project or a build holds, the map's own copies' names too
        held = {'my_build', 'cin_dropshipintros_my_build_2'}
        taken = lambda names: next((f'a build holds {n}' for n in names if n.casefold() in held), None)  # noqa: E731
        found = map_import.read(self.build(), self.game, self.library, taken)['name']
        self.assertEqual((found['why'], found['suggestion']), ('a build holds My_Build', 'My_Build_3'))
        # too long: cut to the limit
        long = 'A_very_long_map_name_of_thirty'
        found = map_import.read(self.put(self.root / 'loose', long), self.game, self.library)['name']
        self.assertEqual((found['free'], found['suggestion']), (False, long[:24]))

    def test_enemy_unknowns_empty_top_mips(self):
        """A texture under 2048 texels whose top mip entry holds nothing (EU-5): a note, which says the map was not
        converted when there are many; EW's own maps have such entries on 2048 textures only, which are no sign."""
        (self.game / 'XEW/XComGame/CookedPCConsole/Textures.tfc').write_bytes(b'tfc')
        folder = self.root / 'loose'
        few = map_import.read(self.put(folder, 'EU_Few', licensee=59, cache='Textures', tfc=False, mips=(None, b'B' * 4), size=1024),
                              self.game, self.library)
        self.assertEqual(len(few['notes']), 2)
        self.assertIn('1 of its textures keeps an empty largest mip', few['notes'][0])
        self.assertIn('(Wall_Diff)', few['notes'][0])
        with mock.patch.object(map_import, 'UNCONVERTED', 1):
            many = map_import.read(folder / 'EU_Few.upk', self.game, self.library)
        self.assertIn('not converted for Enemy Within (1 textures keep their largest mip elsewhere)', many['notes'][0])
        self.assertIn('it lends no pieces to other maps', many['notes'][0])
        self.assertEqual((few['unconverted'], many['unconverted']), (False, True))
        big = map_import.read(self.put(folder, 'EU_Big', licensee=59, cache='Textures', tfc=False, mips=(None, b'B' * 4), size=2048),
                              self.game, self.library)
        self.assertEqual(len(big['notes']), 1)          # (no record found) alone
        self.assertEqual(map_import.package_facts(folder / 'EU_Big.upk')['emptyTop'], [])

    def test_texture_caches_found_or_not(self):
        folder = self.root / 'loose'
        lost = map_import.read(self.put(folder, 'Lost_Map', cache='Lost_Textures', tfc=False), self.game, self.library)
        self.assertEqual(lost['caches'], [dict(name='Lost_Textures', textures=1, state='missing', inside=True)])
        self.assertIn('Lost_Textures.tfc, which is not beside it', ' '.join(lost['notes']))
        eu = map_import.read(self.put(folder, 'EU_Cached', licensee=59, cache='EU_Textures'), self.game, self.library)
        self.assertEqual(eu['caches'], [dict(name='EU_Textures', textures=1, state='beside', inside=True)])
        # a cache the game has is no cache of its own
        (self.game / 'XEW/XComGame/CookedPCConsole/Shared_Textures.tfc').write_bytes(b'tfc')
        shared = map_import.read(self.put(folder, 'Shared_Map', cache='Shared_Textures', tfc=False), self.game, self.library)
        self.assertEqual((shared['caches'], shared['gameCaches'], shared['notes']), ([], True, ['No record of it was found beside the '
                         'file: tick the missions it serves, and its records are made from the game\'s own (landing with the game\'s '
                         'intro, which has no case for it: no fly-in).']))

    def test_files_that_are_not_maps_are_refused(self):
        folder = self.root / 'loose'
        folder.mkdir(parents=True)
        (folder / 'notes.txt').write_text('x', encoding='utf-8')
        (folder / 'Junk.upk').write_bytes(b'not a package at all')
        (folder / 'Script.upk').write_bytes(tiny_package('Script'))
        from shared_fixtures import made_up_package
        (folder / 'Content.upk').write_bytes(made_up_package()[0])
        for file, code in ((None, 'import-file'), (folder / 'notes.txt', 'import-file'), (folder / 'Gone.upk', 'import-file'),
                           (folder / 'Junk.upk', 'import-format'), (folder / 'Script.upk', 'import-format'),
                           (folder / 'Content.upk', 'import-not-map')):
            with self.subTest(file), self.assertRaises(map_import.ImportRefused) as caught:
                map_import.read(file, self.game, self.library)
            self.assertEqual(caught.exception.extra.get('code'), code)


class Importing(Scratch):
    def test_import_from_a_game_folder_leaves_the_original_alone(self):
        cooked = self.game / 'XEW/XComGame/CookedPCConsole'
        path = self.put(cooked, 'GameExample')
        before = {p.name: p.read_bytes() for p in cooked.iterdir()}
        read = map_import.read(path, self.game, self.library)
        self.assertEqual(read['name']['suggestion'], 'GameExample_2')
        request = dict(name=read['name']['suggestion'], preview=read['preview'], missions=['Abduction'])
        entry = map_import.import_map(path, request, self.game, self.library)
        self.assertEqual(entry['package'].read_bytes(), before[path.name])
        self.assertEqual(entry['sha256'], hashlib.sha256(before[path.name]).hexdigest())
        self.assertEqual(mapsini.field(entry['records'][0], 'Name'), 'GameExample_2')
        self.assertEqual({p.name: p.read_bytes() for p in cooked.iterdir()}, before)

    def test_import_rejects_a_changed_preview_and_a_bad_copy(self):
        import shutil
        path = self.pack()
        request = dict(preview=map_import.read(path, self.game, self.library)['preview'])
        (path.parent / 'XComLWRMapPacks.ini').write_bytes(b'')
        with self.assertRaises(map_import.ImportRefused) as stale:
            map_import.import_map(path, request, self.game, self.library)
        self.assertEqual(stale.exception.status, 409)
        request = dict(preview=map_import.read(path, self.game, self.library)['preview'])
        path.write_bytes(made_up_map()[0])
        with self.assertRaises(map_import.ImportRefused):
            map_import.import_map(path, request, self.game, self.library)
        with mock.patch.object(shutil, 'copyfile', side_effect=lambda src, dst: Path(dst).write_bytes(b'wrong')):
            with self.assertRaises(map_import.ImportRefused):
                map_import.import_map(path, {}, self.game, self.library)
        self.assertEqual(list(self.library.iterdir()), [])

    def test_submission_reads_one_package_and_one_set_of_records(self):
        import package_edit
        import upkinfo
        path = self.put(self.root / 'loose', 'Plain')
        path.write_bytes(package_edit.compressed_layout(path.read_bytes()))
        with mock.patch.object(upkinfo, 'load', wraps=upkinfo.load) as load, \
                mock.patch.object(map_import, 'records_beside', wraps=map_import.records_beside) as records:
            entry = map_import.import_map(path, {}, self.game, self.library)
        self.assertEqual(load.call_count, 1)
        self.assertIsInstance(load.call_args.kwargs['snapshot'], bytes)
        records.assert_called_once()
        self.assertEqual(entry['source']['sha256'], entry['sha256'])

    def test_only_an_explicit_independent_build_renames_its_own_family(self):
        path = self.put(self.root / 'published', 'NorthQuay')
        line = map_record('NorthQuay', (), display='NorthQuay (Pier 7, Abduction) |0')
        own = dep.set_field(line, 'MapFamily', 'NorthQuay')
        manifest = dict(schema=map_import.BUILD_SCHEMA, variant='NorthQuay', config=dict(maps=[own, line]))
        for name, policy, family in [('QuayOne', {}, 'NorthQuay'),
                                     ('QuayTwo', dict(mapIdentity=dict(mode='independent')), 'QuayTwo'),
                                     ('QuayThree', dict(mapIdentity=dict(mode='independent', typo=True)), 'NorthQuay')]:
            with self.subTest(name=name):
                (path.parent / 'manifest.json').write_text(json.dumps(dict(manifest, **policy)), encoding='utf-8')
                entry = map_import.import_map(path, dict(name=name), None, self.library)
                renamed, foreign = entry['records']
                self.assertEqual(dep.field(renamed, 'MapFamily'), family)
                self.assertEqual(dep.field(renamed, 'DisplayName'), f'{name} (Pier 7, Abduction) |0')
                self.assertEqual(dep.field(foreign, 'MapFamily'), 'URB_Shop')
        (path.parent / 'manifest.json').write_text(json.dumps(dict(manifest, mapIdentity=dict(mode='independent'),
                                                                   config=dict(maps=[]))), encoding='utf-8')
        (path.parent / 'DefaultMaps.ini').write_text(own, encoding='latin-1')
        entry = map_import.import_map(path, dict(name='FromIni'), None, self.library)
        self.assertEqual(dep.field(entry['records'][0], 'MapFamily'), 'NorthQuay')

    def test_a_map_packs_map_is_copied_with_its_lines(self):
        path = self.pack()
        entry = map_import.import_map(path, {}, self.game, self.library)
        folder = self.library / 'EU_Place'
        self.assertEqual((entry['name'], entry['folder'], entry['label']), ('EU_Place', folder, 'EU Place'))
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ['CIN_DropshipIntros_EU_Place.upk', 'EU_Place.upk', 'map.json'])
        self.assertEqual((folder / 'EU_Place.upk').read_bytes(), path.read_bytes())       # an EU map is copied as it is
        self.assertEqual(len(entry['records']), 1)
        # the stream nobody has is taken out of its record, with the note
        self.assertEqual(mapsini.slot_streams(entry['records'][0]), ['CIN_DropshipIntros_EU_Place', 'CIN_DropshipIntros'])
        self.assertEqual(entry['landingZones'], [zone('EU_Place'), zone('EU_Place', 9)])
        self.assertIn("Long War's patch levels", ' '.join(entry['notes']))
        doc = json.loads((folder / 'map.json').read_text(encoding='utf-8'))
        self.assertEqual((doc['licensee'], doc['recordsFrom'], doc['source']['file'], doc['streams']),
                         (59, 'XComLWRMapPacks.ini', 'EU_Place.upk', ['CIN_DropshipIntros_EU_Place.upk']))
        self.assertEqual(len(doc['sha256']), 64)
        self.assertNotIn(b'\r\n', (folder / 'map.json').read_bytes())
        self.assertEqual([p.name for p in self.library.iterdir()], ['EU_Place'])          # no scratch folder left
        self.assertEqual(sorted(map_sources.library(self.library)), ['EU_Place'])
        # once imported, its name is the library's
        with self.assertRaises(map_import.ImportRefused) as caught:
            map_import.import_map(path, {}, self.game, self.library)
        self.assertEqual(caught.exception.extra.get('code'), 'import-name')

    def test_a_built_map_imported_under_a_free_name(self):
        path = self.build()
        taken = lambda names: 'a build holds it' if any(n.casefold() == 'my_build' for n in names) else None  # noqa: E731
        with self.assertRaises(map_import.ImportRefused):
            map_import.import_map(path, {}, self.game, self.library, taken)
        entry = map_import.import_map(path, dict(name='My_Build_2', label='  My   build '), self.game, self.library, taken)
        folder = self.library / 'My_Build_2'
        self.assertEqual(entry['label'], 'My build')
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ['CIN_DropshipIntros_My_Build_2.upk', 'My_Build_2.upk',
                                                                    'URB_Shop_Stream_My_Build_2.upk', 'map.json'])
        # its lightmaps' cache moved inside it, and the map compressed as a build's is
        facts = map_import.package_facts(folder / 'My_Build_2.upk')
        self.assertEqual((facts['caches'], facts['compressed']), ({}, True))
        self.assertEqual(entry['inside'], [dict(cache='My_Build_Lighting', textures=1, mips=2, bytes=20)])
        self.assertEqual(entry['caches'], [])
        # its records, zones and rules named for it, its copies too; the rest as built, but the records in rotation as a
        # campaign install of the build puts them (the Build's own lines are out of rotation, for plays)
        self.assertEqual([(mapsini.field(line, 'Name'), mapsini.unquoted(line, 'bInRotation')) for line in entry['records']],
                         [('My_Build_2', 'True'), ('My_Build_2', 'False')])
        for line in entry['records']:
            self.assertTrue(mapsini.field(line, 'DisplayName').startswith('My_Build_2 (Beta/'))
        self.assertEqual(mapsini.slot_streams(entry['records'][0]),
                         ['CIN_DropshipIntros_My_Build_2', 'URB_Shop_Stream_My_Build_2', 'patch_shop'])
        self.assertEqual(entry['landingZones'], [zone('My_Build_2'), zone('My_Build_2', 5)])
        self.assertEqual(entry['miniMods'], [rule('My_Build_2')])
        self.assertEqual(entry['recordsFrom'], 'My_Build/manifest.json')
        # a landing copy the reader can't open is copied under the new name, with a note
        self.assertIn('CIN_DropshipIntros_My_Build.upk could not be given the new name inside', ' '.join(entry['notes']))
        self.assertEqual((folder / 'URB_Shop_Stream_My_Build_2.upk').read_bytes(), b'URB_Shop_Stream_My_Build')
        self.assertEqual(map_sources.library_names(self.library),
                         ['My_Build_2', 'CIN_DropshipIntros_My_Build_2', 'URB_Shop_Stream_My_Build_2'])

    def test_a_landing_copy_is_renamed_inside(self):
        """intro_copy.make gives the copy's case the new name; what it writes is the library's copy."""
        path = self.build()

        def make(src, dst, base, variant):
            self.assertEqual((Path(src).name, base, variant), ('CIN_DropshipIntros_My_Build.upk', 'My_Build', 'Mine'))
            Path(dst).write_bytes(b'renamed inside')
            return dict(renamed=[1])

        def stream(src, dst, base, variant):
            return dict(renamed=[])            # no switch names the map: nothing written, the file copied as it is
        import paths
        paths.use('bake')
        import intro_copy
        with mock.patch.object(intro_copy, 'make', side_effect=lambda src, dst, base, variant:
                               (make if 'CIN_' in Path(src).name else stream)(src, dst, base, variant)):
            entry = map_import.import_map(path, dict(name='Mine'), self.game, self.library)
        self.assertEqual((self.library / 'Mine' / 'CIN_DropshipIntros_Mine.upk').read_bytes(), b'renamed inside')
        self.assertEqual((self.library / 'Mine' / 'URB_Shop_Stream_Mine.upk').read_bytes(), b'URB_Shop_Stream_My_Build')
        self.assertEqual(entry['notes'], [])

    def test_records_made_for_a_map_with_none(self):
        path = self.put(self.root / 'loose', 'Bare_Map')
        entry = map_import.import_map(path, dict(missions=['Abduction', 'LandedUFO', 'Nonsense', 'Abduction']),
                                      self.game, self.library)
        self.assertEqual(len(entry['records']), 2)
        abduction, ufo = entry['records']
        for line, mission in ((abduction, 'eMission_Abduction'), (ufo, 'eMission_LandedUFO')):
            self.assertEqual((mapsini.field(line, 'Name'), mapsini.field(line, 'MapFamily')), ('Bare_Map', 'Bare_Map'))
            self.assertEqual(mapsini.unquoted(line, 'MissionType'), mission)
            self.assertEqual(mapsini.slot_streams(line), ['CIN_DropshipIntros'])        # the game's landing intro alone
            self.assertEqual(mapsini.unquoted(line, 'bInRotation'), 'True')
        self.assertEqual(mapsini.field(abduction, 'DisplayName'), 'Bare_Map (Abduction) |0')
        self.assertEqual(mapsini.unquoted(ufo, 'ShipType'), 'eShip_UFOSmallScout')
        self.assertEqual(map_sources.listing(entry)['groups'], ['abduction', 'ufo'])
        # none ticked: no record, listed under Other
        none = map_import.import_map(self.put(self.root / 'other', 'Bare_Two'), {}, self.game, self.library)
        self.assertEqual((none['records'], map_sources.listing(none)['groups']), ([], []))

    def test_caches_not_moved_inside(self):
        folder = self.root / 'loose'
        lost = self.put(folder, 'Lost_Map', cache='Lost_Textures', tfc=False)
        entry = map_import.import_map(lost, {}, self.game, self.library)
        self.assertEqual((self.library / 'Lost_Map' / 'Lost_Map.upk').read_bytes(), lost.read_bytes())
        self.assertEqual((entry['caches'], 'inside' in entry), ([], False))
        # Enemy Unknown's format: its cache moved inside as EW's is, but where an unconverted map's textures keep an
        # empty mip entry, which can't be written inline: then the cache is kept beside it, for the editor
        eu = self.put(folder, 'EU_Cached', licensee=59, cache='EU_Textures')
        entry = map_import.import_map(eu, {}, self.game, self.library)
        self.assertEqual((entry['caches'], entry['inside']), ([], [dict(cache='EU_Textures', textures=1, mips=2, bytes=20)]))
        self.assertFalse((self.library / 'EU_Cached' / 'EU_Textures.tfc').exists())
        raw = self.put(folder, 'EU_Raw', licensee=59, cache='EU_Raw_Textures', mips=(None, b'B' * 4))
        entry = map_import.import_map(raw, {}, self.game, self.library)
        self.assertEqual((entry['caches'], 'inside' in entry), (['EU_Raw_Textures.tfc'], False))
        self.assertTrue((self.library / 'EU_Raw' / 'EU_Raw_Textures.tfc').is_file())
        self.assertIn('EU_Raw_Textures.tfc could not be put inside the map', ' '.join(entry['notes']))

    def test_a_failed_import_leaves_nothing(self):
        path = self.build()
        with mock.patch.object(map_import, '_move_inside', side_effect=OSError(28, 'No space left on device')):
            with self.assertRaises(OSError):
                map_import.import_map(path, dict(name='Mine'), self.game, self.library)
        self.assertEqual(list(self.library.iterdir()), [])

    def test_a_removed_map_is_kept_aside(self):
        map_import.import_map(self.pack(), {}, self.game, self.library)
        done = map_import.remove(self.library, 'eu_place')
        kept = Path(done['kept'])
        self.assertEqual((done['name'], kept.parent), ('EU_Place', self.library / '.workshop' / 'deleted'))
        self.assertTrue((kept / 'EU_Place.upk').is_file())
        self.assertEqual(map_sources.library(self.library), {})
        with self.assertRaises(map_import.ImportRefused) as caught:
            map_import.remove(self.library, 'EU_Place')
        self.assertEqual((caught.exception.status, caught.exception.extra.get('code')), (404, 'import-missing'))
        # the name is free again
        self.assertTrue(map_import.read(self.pack(), self.game, self.library)['name']['free'])


class Uses(unittest.TestCase):
    def test_the_records_that_name_a_maps_pieces_are_counted(self):
        # (the import map lending plan, 3.4) a copied piece's `from`, a copy's `donor`, an effect's record, at any depth
        piece = lambda package: dict(actor='A_copy1', **{'from': dict(package=package, level='base', actor='A')})  # noqa: E731
        document = dict(added=[piece('EU_Place'), piece('eu_place'), piece('URB_Bar')],
                        effects=dict(copies=[dict(source='Emitter_1', donor=dict(package='EU_PLACE', sha256='0' * 64))]),
                        groups=[dict(members=[dict(added='A_copy1')])])
        self.assertEqual(map_import.pieces_of(document, 'EU_Place'), 3)
        self.assertEqual(map_import.pieces_of(document, 'URB_Bar'), 1)
        self.assertEqual(map_import.pieces_of(document, 'Other'), 0)


class RouteServer(Scratch):
    """A server with the library, its catalogue gaining the map at once, and a file dialog that answers with the pack's
    map."""

    def setUp(self):
        super().setUp()
        self.file = self.pack()
        self.catalogue = dict(defaultMap='URB_Bar', maps=dict(URB_Bar=dict(id='URB_Bar', name='URB_Bar', label='Bar', root=self.root,
                                                                          ready=True, scope='map', groups=['abduction'], missions=[])))
        player = SimpleNamespace(settings=dict(game=self.game), lock=threading.Lock())
        self.live = Live(self.catalogue, None, player)
        placed = lambda package, k: dict(actor=f'A_copy{k}', **{'from': dict(package=package, level='base', actor='A')})  # noqa: E731
        documents = dict(p1=dict(added=[placed('EU_Place', 1)]), p2=dict(added=[placed('URB_Bar', 1)]),
                         p3=dict(added=[placed('EU_Place', 1), placed('URB_Bar', 2), placed('EU_Place', 3)]),
                         f1=dict(pieces=[placed('EU_Place', 1)]), f2=dict(pieces=[placed('URB_Bar', 1)]))
        projects = SimpleNamespace(list=lambda: [dict(id='p1', name='On it', map='EU_Place'), dict(id='p2', name='Bar', map='URB_Bar'),
                                                 dict(id='p3', name='Bar with its pieces', map='URB_Bar')],
                                   load=lambda pid: documents[pid])
        prefabs = SimpleNamespace(list=lambda: [dict(id='f1', name='Its pumps'), dict(id='f2', name='Bar stools')],
                                  load=lambda pid: documents[pid])
        imports = map_import.Imports(self.live, self.library, projects, pick=lambda: str(self.file), prefabs=prefabs)
        self.server = LocalServer(('127.0.0.1', 0), partial(Handler, live=self.live, imported=self.library, imports=imports,
                                                            prefabs=PrefabStore(self.root / 'prefabs')))
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close(), thread.join(timeout=5)))

    def call(self, path, body=None, method='POST'):
        request = Request(f'http://127.0.0.1:{self.server.server_port}{path}', method=method,
                          data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
        try:
            with urlopen(request) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, json.load(error)


class Routes(RouteServer):
    """The import's routes through that server."""

    def test_prefab_warning_follows_a_moved_pack_during_another_scan(self):
        runner = self.live.library = LibraryRunner(self.root / 'cache', self.game, imported=self.library)
        runner.index = lambda: (dict(donors=[]), None)
        runner.job = dict(state='running')
        doc = prefab(donors=[dict(package='EU_Place')])
        for piece in doc['pieces']:
            if 'from' in piece:
                piece['from']['package'] = 'EU_Place'
        self.assertEqual(self.call('/prefabs/import', dict(document=doc))[0], 200)

        def missing():
            row, = self.call('/prefabs.json', method='GET')[1]['prefabs']
            return row['missingMaps']

        self.assertEqual(self.call('/maps/import', dict(file=str(self.file)))[0], 200)
        self.assertEqual(missing(), [])
        self.assertEqual(self.call('/maps/EU_Place/remove', {})[0], 200)
        self.assertEqual(missing(), ['EU_Place'])
        moved = self.file.parent.rename(self.root / 'elsewhere') / self.file.name
        status, done = self.call('/maps/import', dict(file=str(moved)))
        self.assertEqual((status, done['library']['merging']), (200, False))
        self.assertEqual(missing(), [])

    def test_the_file_dialog_gives_several_files(self):
        # the dialog writes a file a line; a pick may also give a list, one path or nothing
        self.assertEqual(map_import.picked('One.upk\r\nTwo.upk\n'), ['One.upk', 'Two.upk'])
        self.assertEqual(map_import.picked(['x.upk', Path('y.upk')]), ['x.upk', 'y.upk'])
        self.assertEqual((map_import.picked(None), map_import.picked('')), ([], []))
        several = map_import.Imports(self.live, self.library, pick=lambda: ['one.upk', 'two.upk'])
        self.assertEqual(several.browse(), dict(file='one.upk', files=['one.upk', 'two.upk']))
        self.assertEqual(map_import.Imports(self.live, self.library, pick=lambda: None).browse(), dict(file=None, files=[]))
        # the dialog takes several files, and both dialogs open owned by the window brought to the front
        import gamesetup
        self.assertIn('$dialog.Multiselect = $true', map_import.BROWSE)
        self.assertIn('$dialog.FileNames', map_import.BROWSE)
        for script in (gamesetup.FRONT + map_import.BROWSE, gamesetup.BROWSE):
            self.assertIn('SetForegroundWindow($owner.Handle)', script)
            self.assertIn('ShowDialog($owner)', script)
            self.assertLess(script.index('$owner.Show()'), script.index('ShowDialog($owner)'))

    def test_browse_read_import_and_remove(self):
        self.assertEqual(self.call('/maps/import/browse', {}), (200, dict(file=str(self.file), files=[str(self.file)])))
        status, found = self.call('/maps/import/read', dict(file=str(self.file)))
        self.assertEqual((status, found['name']['value'], found['records']['count']), (200, 'EU_Place', 1))
        status, done = self.call('/maps/import', dict(file=str(self.file), name='EU_Place', label='Place'))
        self.assertEqual(status, 200, done)
        # (the map as /maps.json lists it)
        self.assertEqual(done['map'], dict(id='EU_Place', name='EU_Place', label='Place', ready=False, checked=False,
                                           groups=['abduction'], imported=True,
                                           missions=[dict(type='Abduction', label='Abduction',
                                                          display='EU_Place (Beta/Functionality Complete Shop) |0')]))
        self.assertEqual(Path(done['folder']), self.library / 'EU_Place')
        # listed at once, as imported and to be exported on first open, in the label's order
        status, catalogue = self.call('/maps.json', method='GET')
        listed = {m['id']: m for m in catalogue['maps']}
        self.assertTrue(listed['EU_Place']['imported'])
        self.assertFalse(listed['EU_Place']['ready'])
        self.assertEqual([m['id'] for m in catalogue['maps']], ['URB_Bar', 'EU_Place'])
        # what uses it, asked before it is removed: the project on it, the other projects and the prefabs that hold
        # pieces of it (the import map lending plan, 3.4)
        uses = dict(projects=[dict(id='p1', name='On it')], placing=[dict(id='p3', name='Bar with its pieces', pieces=2)],
                    prefabs=[dict(id='f1', name='Its pumps', pieces=1)])
        self.assertEqual(self.call('/maps/EU_Place/uses.json', method='GET'), (200, uses))
        self.assertEqual(self.call('/maps/Nothing/uses.json', method='GET')[0], 404)
        self.assertEqual(self.call('/maps/EU_Place/uses.json', {})[0], 405)
        # taken out: the projects on it named, and what used its pieces
        # (exported meanwhile, as its first open does)
        self.catalogue['maps']['EU_Place'].update(root=self.root, ready=True)
        status, removed = self.call('/maps/EU_Place/remove', {})
        self.assertEqual((status, removed['name'], removed['projects']), (200, 'EU_Place', [dict(id='p1', name='On it')]))
        self.assertEqual((removed['placing'], removed['prefabs']), (uses['placing'], uses['prefabs']))
        self.assertNotIn('EU_Place', self.catalogue['maps'])
        self.assertEqual(self.catalogue['defaultMap'], 'URB_Bar')
        # This older export has no proof of the missions it prepared. A real matching
        # generation is reused on reimport (test_export_freshness).
        status, done = self.call('/maps/import', dict(file=str(self.file)))
        self.assertEqual((status, done['map']['ready']), (200, False))

    def test_refusals_answer_with_their_code(self):
        status, error = self.call('/maps/import/read', dict(file=str(self.root / 'nowhere.upk')))
        self.assertEqual((status, error['code']), (404, 'import-file'))
        status, error = self.call('/maps/import', dict(file=str(self.file), name='Bad name!'))
        self.assertEqual((status, error['code']), (409, 'import-name'))
        status, error = self.call('/maps/Nothing/remove', {})
        self.assertEqual((status, error['code']), (404, 'import-missing'))
        request = Request(f'http://127.0.0.1:{self.server.server_port}/maps/import/read', method='POST', data=b'{}',
                          headers={'Content-Type': 'application/json', 'Origin': 'http://elsewhere.example'})
        with self.assertRaises(HTTPError) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 403)


class SharedReads(RouteServer):
    """What a map maker's workspace reads of an imported map (map_import.shared and shared_file, GET
    /maps/<name>/imported.json and /maps/<name>/imported/<file>): the files its record names, each by its SHA-256, and no
    other path; other bytes refused; nothing of the library written."""

    def setUp(self):
        super().setUp()
        status, done = self.call('/maps/import', dict(file=str(self.file), name='EU_Place'))
        self.assertEqual(status, 200, done)
        self.folder = self.library / 'EU_Place'
        self.digest = hashlib.sha256((self.folder / 'EU_Place.upk').read_bytes()).hexdigest()

    def read(self, path, method='GET'):
        request = Request(f'http://127.0.0.1:{self.server.server_port}{path}', method=method)
        try:
            with urlopen(request) as response:
                return response.status, response.read()
        except HTTPError as error:
            return error.code, json.load(error)

    def stored(self):
        return {p.relative_to(self.library).as_posix(): p.read_bytes() for p in sorted(self.library.rglob('*')) if p.is_file()}

    def test_the_files_its_record_names_are_read_by_their_hash(self):
        before = self.stored()
        status, shared = self.call('/maps/EU_Place/imported.json', method='GET')
        self.assertEqual(status, 200, shared)
        self.assertEqual((shared['name'], shared['sha256'], shared['recorded'], shared['licensee'], shared['missing']),
                         ('EU_Place', self.digest, self.digest, 59, []))
        self.assertEqual([(f['file'], f['role']) for f in shared['files']],
                         [('EU_Place.upk', 'package'), ('CIN_DropshipIntros_EU_Place.upk', 'stream'), ('map.json', 'record')])
        # the package's hash asked for, in any case of the name
        self.assertEqual(self.call('/maps/eu_place/imported.json?sha256=' + self.digest, method='GET'), (200, shared))
        for f in shared['files']:
            data = (self.folder / f['file']).read_bytes()
            self.assertEqual(f['sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(self.read('/maps/EU_Place/imported/%s?sha256=%s' % (f['file'], f['sha256'])), (200, data))
        self.assertEqual(self.stored(), before)

    def test_other_bytes_other_paths_and_writes_are_refused(self):
        before = self.stored()
        status, error = self.call('/maps/EU_Place/imported.json?sha256=' + '0' * 64, method='GET')
        self.assertEqual((status, error['code'], error['found']), (409, 'import-changed', self.digest))
        status, error = self.read('/maps/EU_Place/imported/EU_Place.upk?sha256=' + '0' * 64)
        self.assertEqual((status, error['code'], error['found']), (409, 'import-changed', self.digest))
        # a file is asked for by its hash, and only by one
        for query in ('', '?sha256=abc'):
            status, error = self.read('/maps/EU_Place/imported/EU_Place.upk' + query)
            self.assertEqual((status, error['code']), (400, 'import-request'), query)
        # a file of the folder its record does not name, a path out of the folder, a map the library lacks
        (self.folder / 'notes.txt').write_text('not the map\'s', encoding='utf-8')
        for path in ('/maps/EU_Place/imported/notes.txt', '/maps/EU_Place/imported/..%2F..%2Fgame%2Fx.upk',
                     '/maps/EU_Place/imported/..%5CEU_Place%5Cmap.json', '/maps/EU_Place/imported/%2E%2E'):
            status, error = self.read('%s?sha256=%s' % (path, self.digest))
            self.assertEqual((status, error['code']), (404, 'import-file'), path)
        for path in ('/maps/Nothing/imported.json', '/maps/..%2Fgame/imported.json'):
            status, error = self.call(path, method='GET')
            self.assertEqual((status, error['code']), (404, 'import-missing'), path)
        # only read
        for path in ('/maps/EU_Place/imported.json', '/maps/EU_Place/imported/map.json'):
            self.assertEqual(self.read(path, method='POST')[0], 405)
        (self.folder / 'notes.txt').unlink()
        self.assertEqual(self.stored(), before)

    def test_a_file_its_record_names_that_is_not_there_is_said_missing(self):
        doc = json.loads((self.folder / 'map.json').read_text(encoding='utf-8'))
        doc['streams'].append('../escape.upk')
        (self.folder / 'map.json').write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8', newline='\n')
        (self.folder / 'CIN_DropshipIntros_EU_Place.upk').unlink()
        status, shared = self.call('/maps/EU_Place/imported.json', method='GET')
        self.assertEqual(status, 200, shared)
        self.assertEqual(shared['missing'], [dict(file='CIN_DropshipIntros_EU_Place.upk', role='stream'),
                                             dict(file='../escape.upk', role='stream')])
        self.assertEqual([f['file'] for f in shared['files']], ['EU_Place.upk', 'map.json'])
        status, error = self.read('/maps/EU_Place/imported/..%2Fescape.upk?sha256=' + self.digest)
        self.assertEqual((status, error['code']), (404, 'import-file'))


if __name__ == '__main__':
    unittest.main()
