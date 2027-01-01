"""The study commands (scene_study.py) on a made-up map in a workspace's cache: for each command what it finds and
what it says when nothing matches; a map that is not prepared; and what a cleared project still has of its base map.
No game install is read; `scene find`'s library is a stand-in server."""
import contextlib
import struct
import sys
import unittest
from unittest import mock

import mapmaking_fixtures as fx
import study_fixtures as sf
from command_results import FAILED, UNAVAILABLE, USAGE
from editor_client import EditorClient
import game_scene
import scene_study
import workspace_server


class Study(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        sf.write_scene(self.ws.cache)

    def scene(self, *argv):
        code, answer, _ = sf.run_main('scene', *argv, '--workspace', self.ws.root)
        return code, answer

    def ok(self, *argv):
        code, answer = self.scene(*argv)
        self.assertEqual(code, 0, answer)
        return answer


class Pieces(Study):
    def test_built_map_uses_the_levels_actors_when_imported(self):
        """Build leaves deleted actors in the package and zeros their slots in the level."""
        import export
        import map_import
        with mock.patch.object(sys, 'path', [str(fx.REPO / 'tools/tests'), *sys.path]):
            from shared_fixtures import made_up_package

        none = bytes(12)  # net index and end of properties
        level = none + struct.pack('<8i', 2, 6, 0, 5, 0, 9, 0, 12)
        objects = [('World', 'TheWorld', 0, none), ('Level', 'PersistentLevel', 1, level),
                   ('StaticMeshActor', 'OldCrate', 2, none), ('StaticMeshComponent', 'Mesh', 3, none),
                   ('StaticMeshActor', 'NewCrate', 2, none), ('StaticMeshComponent', 'Mesh', 5, none),
                   ('PointLight', 'OldLamp', 2, none), ('PointLightComponent', 'Light', 7, none),
                   ('PointLight', 'NewLamp', 2, none), ('PointLightComponent', 'Light', 9, none),
                   ('XComBuildingVolume', 'OldBuilding', 2, none), ('XComBuildingVolume', 'NewBuilding', 2, none)]
        names = ('LightComponent', 'ObjectProperty')
        index = made_up_package(objects, extra_names=names)[1]['index']
        for i in (7, 9):
            prop = struct.pack('<7i', index['LightComponent'], 0, index['ObjectProperty'], 0, 4, 0, i + 1)
            objects[i - 1] = (*objects[i - 1][:3], none[:4] + prop + none[4:])
        path = self.home / 'Rebuilt.upk'
        path.write_bytes(made_up_package(objects, extra_names=names)[0])
        entry = map_import.import_map(path, {}, self.game, self.home / 'imports')
        package = export.Package(entry['package'])
        exporter = export.Exporter(package, self.home)
        # Use the study's crate mesh and grid in place of real game assets.
        study = sf.study_scene()
        exporter.meshes['1'] = study['meshes']['1']

        def crate(actor, component):
            return sf.placed(package.name(actor).split('.')[-1], '1', package.cls(actor), sf.at(1, 1))

        with mock.patch.object(exporter, 'component', crate):
            data = exporter.run()
        data['tileGrid'] = study['tileGrid']
        sf.write_scene(self.ws.cache, data, version=export.EXPORT_VERSION)
        rows = self.ok('pieces', 'Rebuilt', '--each')['data']['groups']
        self.assertCountEqual([p['actor'] for g in rows for p in g['placings']], ['NewCrate', 'NewLamp'])
        self.assertEqual([b['actor'] for b in data['buildings']], ['NewBuilding'])

    def test_not_loaded_records_are_not_placements(self):
        data = sf.study_scene()
        for key in ('effects', 'sounds', 'decals', 'spawns'):
            data[key][0]['listed'] = False
        sf.write_scene(self.ws.cache, data)
        groups = self.ok('pieces', sf.MAP)['data']['groups']
        self.assertEqual({g['kind'] for g in groups}, {'piece', 'light'})
        self.assertNotIn('P', self.ok('plan', sf.MAP)['data']['levels'][0]['rows'][1])
        sf.cleared_project(self.ws, cleared={})
        left = self.ok('left', 'study')['data']
        self.assertNotIn('pod', {sp['kind'] for sp in left['spawnPoints']})
        self.assertEqual(left['effects'], [])

    def test_kinds_counts_and_places(self):
        a = self.ok('pieces', sf.MAP)
        rows = {(g['kind'], g['name']): g for g in a['data']['groups']}
        crates = rows[('piece', 'WoodenCrateA')]
        self.assertEqual(crates['count'], 4)                    # the hidden crate is left out
        self.assertEqual(crates['size'], [80, 80, 80])
        self.assertEqual(crates['tiles'], [2.5, 2.5, 3.5, 3.5])
        self.assertEqual(sorted(t for t, _ in crates['turns']), [0, 90])
        self.assertEqual(crates['roles'], ['walking', 'cover', 'sight'])
        self.assertEqual(rows[('piece', 'LampPost')]['outside'], 1)
        self.assertIn(('light', 'point light'), rows)
        self.assertIn(('effect', 'P_FireSmall'), rows)
        self.assertIn(('sound', 'CampFireCue'), rows)
        self.assertIn(('decal', 'OilStain'), rows)
        self.assertIn('tile (0, 0) is at -480, -960, 0', a['summary'])

    def test_words_kind_and_box(self):
        a = self.ok('pieces', sf.MAP, 'crate', '--box', '2', '2', '2', '3')
        self.assertEqual(a['data']['found'], 2)
        a = self.ok('pieces', sf.MAP, '--kind', 'backdrop')
        self.assertEqual([g['name'] for g in a['data']['groups']], ['LampPost'])
        a = self.ok('pieces', sf.MAP, 'crate', '--each')
        self.assertEqual(len(a['summary'].splitlines()), 5)    # a head and one line for each crate
        # a kind in any case, part of a word
        self.assertEqual([g['name'] for g in self.ok('pieces', sf.MAP, '--kind', 'BACKD')['data']['groups']], ['LampPost'])

    def test_each_class_and_destroyed_look_of_a_shared_mesh(self):
        data = sf.study_scene()
        crates = [o for o in data['objects'] if o['mesh'] == '1']
        crates[0]['destruction'] = dict(states=dict(destroyed=dict(look='mesh', mesh='7')))
        crates[1]['destruction'] = dict(states=dict(destroyed=dict(look='gone')))
        crates[2]['destruction'] = dict(states=dict(damaged=dict(look='mesh', mesh='7'), destroyed=dict(look='material')))
        crates[4]['hidden'] = False  # same mesh on a level actor
        sf.write_scene(self.ws.cache, data)
        rows = self.ok('pieces', sf.MAP, 'crate')['data']['groups']
        self.assertEqual({r.get('destroyedLook'): r['count'] for r in rows}, {'mesh': 1, 'gone': 1, 'unknown': 2, None: 1})
        levels = self.ok('pieces', sf.MAP, 'crate', '--actor-class', 'xcomlevelactor')['data']['groups']
        self.assertEqual([r['cls'] for r in levels], ['XComLevelActor'])
        self.assertNotIn('destroyedLook', levels[0])
        for query, actor, label in [('wreckage', 'XComDestructibleActor_10', 'leaves wreckage'),
                                    ('gone', 'XComDestructibleActor_11', 'disappears')]:
            args = ('pieces', sf.MAP, 'crate', '--actor-class', 'XComDestructibleActor', '--after-destruction', query)
            result = self.ok(*args, '--each')
            self.assertEqual(result['data']['found'], 1)
            self.assertEqual(result['data']['groups'][0]['placings'][0]['actor'], actor)
            self.assertIn(label, result['summary'])
            self.assertIn(label, self.ok(*args)['summary'])
        self.assertEqual(self.ok('pieces', sf.MAP, 'crate', '--after-destruction', 'unknown')['data']['found'], 2)

    def test_no_cover_on_one_placing_of_a_mesh_with_collision_off(self):
        data = sf.study_scene()
        crates = [o['pieceFlags'] for o in data['objects'] if o['mesh'] == '1' and not o.get('hidden')]
        crates[1]['collides'] = False
        crates[2]['collides'] = False
        crates[2]['roles']['cover'] = 'off'
        del crates[3]['collides']
        sf.write_scene(self.ws.cache, data)
        self.assertIn('flags vary', self.ok('pieces', sf.MAP, 'crate')['summary'])
        answer = self.ok('pieces', sf.MAP, 'crate', '--each')
        self.assertEqual(answer['summary'].count('No cover'), 1)
        self.assertIn('XComDestructibleActor_11  [No cover', answer['summary'])
        rows = answer['data']['groups'][0]['placings']
        self.assertEqual([p['collides'] for p in rows], [True, False, False, None])
        self.assertEqual([p.get('coverWarning') for p in rows], [None, 'no-collision', None, None])
        found = self.ok('find', sf.MAP, 'crate')['data']['placings']
        self.assertEqual([p['actor'] for p in found if p.get('coverWarning')], ['XComDestructibleActor_11'])
        self.assertEqual(self.ok('plan', sf.MAP)['data']['levels'][0]['rows'][2][2:4], 'o.')

    def test_a_kind_that_matches_nothing_names_the_kinds(self):
        a = self.ok('pieces', sf.MAP, '--kind', 'vehicle')
        self.assertEqual(a['data']['found'], 0)
        for word in ('piece', 'effect', 'sound', 'backdrop', 'XComDestructibleActor'):
            self.assertIn(word, a['data']['kinds'])
        self.assertIn('is of a kind holding \'vehicle\'', a['summary'])
        # a kind there is, with words that find nothing, is no such answer
        self.assertNotIn('kinds', self.ok('pieces', sf.MAP, 'barrel', '--kind', 'piece')['data'])

    def test_nothing_matches(self):
        a = self.ok('pieces', sf.MAP, 'barrel')
        self.assertEqual(a['data']['found'], 0)
        self.assertIn('places nothing holding "barrel"', a['summary'])
        self.assertIn('scene find', a['next'])

    def test_a_map_not_prepared_is_named_not_guessed(self):
        code, a = self.scene('pieces', 'URB_Stud')
        self.assertEqual(a['status'], UNAVAILABLE)
        self.assertEqual(a['next'], 'mapmaker prepare URB_Stud')

    def test_a_box_of_three_numbers_is_refused(self):
        code, a = self.scene('pieces', sf.MAP, '--box', '1', '2', '3')
        self.assertEqual(a['status'], USAGE)


class Plan(Study):
    def test_floors_cover_walls_and_marks(self):
        a = self.ok('plan', sf.MAP)
        level = a['data']['levels'][0]
        rows = level['rows']
        self.assertEqual(len(rows), 10)
        self.assertEqual(len(rows[0]), 12)
        self.assertEqual(rows[2][2], 'o')               # a crate: low cover
        self.assertEqual(rows[2][8], '|')               # the brick wall on the low-i side of (8, 2) and (8, 3)
        self.assertEqual(rows[3][8], '|')
        self.assertEqual(rows[6][5], '-')               # the shed's front wall on the low-j side of its tiles
        self.assertEqual(rows[7][5], ',')               # in the shed
        self.assertEqual(rows[1][9], 'P')
        self.assertEqual(rows[1][10], 'a')
        self.assertEqual(rows[8][10], 'S')
        self.assertEqual(rows[8][0], 'n')
        self.assertEqual(rows[0][0], '.')
        self.assertEqual([lv['level'] for lv in a['data']['levels']], [0, 3])
        self.assertIn('Other levels with floors: 3 (9 floor tiles)', a['summary'])
        upstairs = self.ok('plan', sf.MAP, '--level', '3')['data']['levels'][1]['rows']
        self.assertEqual(upstairs[7][5], ',')
        self.assertEqual(upstairs[0][0], ' ')

    def test_a_level_without_floors(self):
        a = self.ok('plan', sf.MAP, '--level', '2')
        self.assertIn('has no floor tiles on level 2', a['summary'])

    def test_a_map_without_tile_data(self):
        data = sf.study_scene()
        data['tactical'] = {}
        data['name'] = 'URB_Bare'
        data['source'] = dict(file='<game>/URB_Bare.upk', sha256='1' * 64)
        sf.write_scene(self.ws.cache, data)
        a = self.ok('plan', 'URB_Bare')
        self.assertEqual(a['data']['levels'], [])
        self.assertIn('no floor tiles in its export', a['summary'])


class Kit(Study):
    def test_parts_spacing_and_heights(self):
        a = self.ok('kit', sf.MAP)
        rows = {r['mesh']: r for r in a['data']['pieces']}
        panel = rows['ShedWallPanel']
        self.assertEqual((panel['part'], panel['count'], panel['steps']), ('wall', 3, [[96, 2]]))
        self.assertEqual(rows['ShedDoorA']['part'], 'door')
        self.assertEqual(rows['ShedWindowGlass']['part'], 'window')
        self.assertEqual(rows['ShedWindowGlass']['over'], [[60, 1]])
        self.assertEqual([r['part'] for r in a['data']['pieces']], ['wall', 'door', 'window'])
        shed = a['data']['buildings'][0]
        self.assertEqual((shed['volume'], shed['storeys']), ('XComBuildingVolume_7', [[192, 2]]))

    def test_a_building_named_without_its_option(self):
        a = self.ok('kit', sf.MAP, 'xcombuildingvolume_7')
        self.assertEqual(len(a['data']['pieces']), 3)
        self.assertTrue(a['summary'].startswith('xcombuildingvolume_7: 1 building(s)'))

    def test_nothing_matches_and_no_such_building(self):
        a = self.ok('kit', sf.MAP, 'stair')
        self.assertEqual(a['data']['pieces'], [])
        self.assertIn('No piece holding "stair"', a['summary'])
        code, a = self.scene('kit', sf.MAP, '--building', 'XComBuildingVolume_99')
        self.assertEqual(a['status'], FAILED)
        self.assertIn('XComBuildingVolume_7', a['summary'] + str(a.get('findings')))

    def test_part_of_by_words_and_shape(self):
        self.assertEqual(scene_study.part_of('URB_BarIntWallA', 'XComLevelActor', None), 'wall')
        self.assertEqual(scene_study.part_of('GlassWine', 'XComLevelActor', [10, 10, 30]), 'other')
        self.assertEqual(scene_study.part_of('MeatCleaver', 'XComLevelActor', [30, 5, 10]), 'other')
        self.assertEqual(scene_study.part_of('PaneBig', 'XComLevelActor', [200, 8, 200]), 'wall')
        self.assertEqual(scene_study.part_of('PennantGroupD', 'XComDestructibleActor', [225, 2, 143]), 'other')
        self.assertEqual(scene_study.part_of('Thing', 'XComLadder', None), 'ladder')


class Find(Study):
    @contextlib.contextmanager
    def library(self):
        status = dict(ready=True, stale=None, scan=dict(state='idle'), summary=dict(entries=3, donors=2))
        editor = fx.FakeEditor({('GET', '/library.json'): lambda body: dict(status=status, index=sf.library_index())})
        self.addCleanup(editor.close)
        client = EditorClient(editor.url, timeout=20)

        @contextlib.contextmanager
        def session(ws, timeout=60):
            yield client
        with mock.patch.object(workspace_server, 'session', session):
            yield editor

    def test_prepared_maps_and_the_library(self):
        with self.library():
            a = self.ok('find', 'crate')
        self.assertEqual([(r['map'], r['name'], r['count']) for r in a['data']['inPrepared']], [(sf.MAP, 'WoodenCrateA', 4)])
        self.assertEqual([(r['name'], r['placed'], r['maps']) for r in a['data']['inLibrary']],
                         [('WoodenCrateA', 9, [sf.MAP, 'URB_Other']), ('WoodenCrateBig', 2, ['URB_Other'])])
        a = self.ok('find', 'fire', '--prepared')
        self.assertEqual([(r['kind'], r['name']) for r in a['data']['inPrepared']], [('effect', 'P_FireSmall'), ('sound', 'CampFireCue')])
        self.assertIsNone(a['data']['inLibrary'])

    def test_in_one_map_each_placing(self):
        a = self.ok('find', sf.MAP.lower(), 'crate')
        self.assertEqual([(p['actor'], p['tile'][:2]) for p in a['data']['placings']],
                         [('XComDestructibleActor_10', [2.5, 2.5]), ('XComDestructibleActor_11', [3.5, 2.5]),
                          ('XComDestructibleActor_12', [2.5, 3.5]), ('XComDestructibleActor_13', [3.5, 3.5])])
        self.assertEqual(a['data']['placings'][0]['size'], [80, 80, 80])
        a = self.ok('find', sf.MAP, 'shed', 'door')
        self.assertEqual(a['data']['placings'][0]['floors'], [dict(building=7, floor=0)])
        a = self.ok('find', sf.MAP, 'piano')
        self.assertEqual(a['data']['placings'], [])
        self.assertIn('places nothing holding "piano"', a['summary'])

    def test_nothing_matches(self):
        with self.library():
            a = self.ok('find', 'piano')
        self.assertEqual((a['data']['inPrepared'], a['data']['inLibrary']), ([], []))
        self.assertIn('none places anything holding "piano"', a['summary'])
        self.assertIn('no piece of the library holds "piano"', a['summary'])


class Near(Study):
    def test_one_actor_in_its_own_frame(self):
        a = self.ok('near', sf.MAP, 'XComDestructibleActor_10', '--radius', '120')
        names = [(n['name'], n['offset'][:2]) for n in a['data']['neighbours']]
        self.assertIn(('WoodenCrateA', [96, 0]), names)         # the next crate along x
        self.assertIn(('WoodenCrateA', [0, 96]), names)         # and along y, to its left
        self.assertNotIn('ConcreteGround', [n['name'] for n in a['data']['neighbours']])
        self.assertTrue(all(n['distance'] <= 120 for n in a['data']['neighbours']))

    def test_every_placing_of_a_mesh(self):
        a = self.ok('near', sf.MAP, 'crate', '--radius', '200')
        self.assertEqual(len(a['data']['targets']), 4)
        rows = {r['name']: r for r in a['data']['around']}
        self.assertEqual(rows['WoodenCrateA']['targets'], 4)
        self.assertIn('P_FireSmall', rows)

    def test_nothing_called_so(self):
        code, a = self.scene('near', sf.MAP, 'piano')
        self.assertEqual(a['status'], FAILED)
        self.assertIn('no-target', str(a))


class Left(Study):
    def test_what_a_cleared_project_keeps(self):
        sf.cleared_project(self.ws, overrides=[sf.deleted('XComDestructibleActor_13')])
        code, a = self.scene('left', 'study')
        self.assertEqual(code, 0, a)
        d = a['data']
        on_grid = {r['actor'] for r in d['pieces'] if r['where'] == 'grid'}
        self.assertIn('XComDestructibleActor_10', on_grid)
        self.assertNotIn('XComDestructibleActor_13', on_grid)   # deleted by the project
        self.assertEqual([(r['name'], r['where']) for r in d['pieces'] if r['name'] == 'LampPost'], [('LampPost', 'outside')])
        self.assertEqual(d['effects'], [])                      # the effects part is cleared, and the fire is in play
        self.assertEqual(d['lights'], [])
        self.assertEqual((d['landing'], d['sun'], d['hidden']), (0, 1, 1))
        self.assertEqual(d['patches']['dropped'], ['URB_Study_LWR_Patch'])
        self.assertEqual(d['sound']['cue'], 'SoundAmb.StudyAmbienceCue')
        self.assertIn('base-pieces-on-grid', [f['code'] for f in a['findings']])

    def test_the_play_a_layout_must_deal_with(self):
        # each spawn point kept, moved or deleted and where it stands now, and where the landing puts the squad
        moved = dict(target=dict(package=sf.MAP, level='base', actor=sf.P + 'XComAlienPod_1'), location=sf.at(3, 4, 64), rotation=[0, 0, 0])
        sf.cleared_project(self.ws, overrides=[moved, sf.deleted('XComSpawnPoint_7')])
        a = self.ok('left', 'study')
        spawns = {r['actor']: (r['kind'], r['state'], r['tile']) for r in a['data']['spawnPoints']}
        self.assertEqual(spawns, {'XComAlienPod_1': ('pod', 'moved', [3.5, 4.5]), 'XComSpawnPoint_7': ('point', 'deleted', [10.5, 1.5]),
                                  'XComNoSpawnVolume_1': ('noSpawn', 'kept', [1.0, 9.0])})
        self.assertEqual([r['tile'] for r in a['data']['landingPoints']], [[10.5, 8.5], [11.5, 8.5]])
        self.assertIn('The base\'s alien pods, Meld, drop-in and no-spawn places: 1 kept, 1 moved', a['summary'])
        self.assertIn('pod      XComAlienPod_1', a['summary'])
        self.assertIn('Other spawn points of the map: 1 point (--json lists them).', a['summary'])
        self.assertIn('2 soldier start point(s) about tiles (10.5, 8.5) to (11.5, 8.5): the project sets no landing zones', a['summary'])

    def test_a_project_that_keeps_everything(self):
        sf.cleared_project(self.ws, cleared={})
        a = self.ok('left', 'study')
        self.assertIn('Cleared: nothing', a['summary'])
        self.assertEqual({r['name'] for r in a['data']['effects']}, {'P_FireSmall', 'CampFireCue'})
        self.assertEqual(a['data']['patches']['streamed'], {'URB_Study_LWR_Patch': 2})

    def test_no_such_map_folder(self):
        code, a = self.scene('left', 'nothere')
        self.assertEqual(a['status'], UNAVAILABLE)


class Things(unittest.TestCase):
    def test_the_bare_play_area_past_a_smaller_grid(self):
        # a play area of 20 by 30 tiles cleared, a grid of 10 by 30 at its low x: the half past x 960 shows bare
        left = dict(parts=dict(pieces=True), grid=[0, 0, 0, 960, 2880, 256], playArea=[0, 0, 1920, 2880])
        line = scene_study.bare_area_line(left)
        self.assertIn('The play area cleared is 20 by 30 tiles', line)
        self.assertIn('past it (x 960 to 1920)', line)
        self.assertIsNone(scene_study.bare_area_line(dict(left, playArea=[0, 0, 960, 2880])))
        self.assertIsNone(scene_study.bare_area_line(dict(left, parts={})))

    def test_tile_of_and_sound_names(self):
        scene = game_scene.Scene(sf.study_scene())
        self.assertEqual(scene_study.tile_of(scene, sf.at(2, 3)), [2.5, 3.5, 0.0])
        self.assertEqual(scene_study.sound_name(dict(cue=dict(path='A.B.Cue', private=False))), 'Cue')
        self.assertEqual(scene_study.sound_name(dict(cue=dict(path='X', private=True), waves=['Map|Pkg.Wave'])), 'Wave')


if __name__ == '__main__':
    unittest.main()
