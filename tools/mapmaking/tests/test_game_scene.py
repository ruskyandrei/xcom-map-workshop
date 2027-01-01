"""A game map's export as data and the commands that get maps and the piece library ready (game_scene.py): the
scene's lookups and maths on a made-up export, a map found in the workspace's cache only by its own name, the waits
for an export and a library scan against a stand-in editor (each bounded), the library's plain-word search, and the
maps, prepare, library and scene buildings commands. No game install is read."""
import math
import unittest

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import FAILED, UNAVAILABLE, Stop
import game_scene


class SceneMaths(unittest.TestCase):
    def setUp(self):
        self.scene = game_scene.Scene(sf.scene_data())

    def test_lookups(self):
        s = self.scene
        self.assertEqual((s.map, s.sha256, s.exporter), (sf.MAP, sf.SHA, sf.EXPORTER))
        self.assertEqual((s.origin, s.dimensions), (sf.ORIGIN, sf.DIMENSIONS))
        # a hidden piece is known by its name but is no piece of the map's to copy or study
        self.assertIn('XComLevelActor_50', s.by)
        self.assertNotIn('XComLevelActor_50', [game_scene.short(o['actor']) for o in s.objs])
        self.assertEqual(len(s.by_mesh['CrateA']), 5)
        self.assertEqual(s.mesh(s.by['XComLevelActor_9']), 'RailLong')
        self.assertEqual(game_scene.short(None), '?')

    def test_tile_and_place_round_trip_with_the_grids_origin(self):
        s = self.scene
        self.assertEqual(s.place(0, 0), tuple(sf.ORIGIN))
        self.assertEqual(s.place(3, 5, 2), (sf.ORIGIN[0] + 288, sf.ORIGIN[1] + 480, sf.ORIGIN[2] + 128))
        for i, j in ((0, 0), (3, 5), (2.5, 7.25), (-1, 40), (12.375, 0.125)):
            x, y, _ = s.place(i, j)
            self.assertEqual(s.tile(x, y), (i, j))
        # a place between tiles keeps its fraction
        self.assertEqual(s.tile(sf.ORIGIN[0] + 100, sf.ORIGIN[1] + 10), (100 / 96, 10 / 96))

    def assertBox(self, got, want):
        self.assertEqual(len(got), 6)
        for a, b in zip(got, want):
            self.assertAlmostEqual(a, b, places=6, msg='%s against %s' % (got, want))

    def test_local_and_box_at_turns_and_scales(self):
        s = self.scene
        rail = s.by['XComLevelActor_9']        # 200 by 20 by 10 from its pivot along x, turned a quarter, stretched twice across
        self.assertBox(s.local(rail), [-20, 20, 0, 200, 0, 10])
        self.assertBox(s.local(rail, deg=0), [0, 200, -20, 20, 0, 10])
        self.assertBox(s.local(rail, deg=180), [-200, 0, -20, 20, 0, 10])
        r = math.radians(30)
        xs =[x * math.cos(r) - y * math.sin(r) for x in (0, 200) for y in (-20, 20)]
        ys = [x * math.sin(r) + y * math.cos(r) for x in (0, 200) for y in (-20, 20)]
        self.assertBox(s.local(rail, deg=30), [min(xs), max(xs), min(ys), max(ys), 0, 10])
        x, y, z = rail['location']
        self.assertBox(s.box(rail), [x - 20, x + 20, y, y + 200, z, z + 10])
        big = s.by['XComDestructibleActor_1']      # scaled twice on every axis
        self.assertBox(s.local(big), [-80, 80, -60, 60, 0, 160])
        # a mesh with no bounds has no box
        self.assertIsNone(s.local(s.by['XComLevelActor_60']))
        self.assertIsNone(s.box(s.by['XComLevelActor_60']))

    def test_first_takes_the_commonest_class_of_the_play_area_and_an_unscaled_placing(self):
        s = self.scene
        # two destructible crates (one scaled) in the play area, one level actor crate there and two in the backdrop:
        # the destructibles are the commonest where it is played, and the unscaled one is taken
        self.assertEqual(game_scene.short(s.first('CrateA')['actor']), 'XComDestructibleActor_3')
        self.assertEqual(game_scene.short(s.first('CrateA', unscaled=False)['actor']), 'XComDestructibleActor_1')
        self.assertEqual(game_scene.short(s.first('CrateA', cls='XComLevelActor')['actor']), 'XComLevelActor_2')
        self.assertIsNone(s.first('CrateA', cls='XComFracLevelActor'))
        self.assertIsNone(s.first('NoSuchMesh'))


class OpenScene(fx.Computer):
    def test_named_lookup_parses_one_scene_and_checks_the_whole_digest(self):
        from unittest.mock import patch
        import catalogue
        ws = self.workspace()
        scene = sf.write_scene(ws.cache)
        unrelated = sf.write_scene(ws.cache, sf.scene_data(name='Other', sha=sf.OTHER_SHA))
        unrelated.write_text('[' * 1000000, encoding='ascii')
        with patch.object(catalogue, 'read_scene', wraps=catalogue.read_scene) as read:
            self.assertEqual(game_scene.open_scene(ws, sf.MAP).path, scene)
            read.assert_called_once_with(scene.parent)
        with self.assertRaises(Stop):
            game_scene.open_scene(ws, '../' + sf.MAP)
        # Two sources with the same shortened folder key still require the complete digest.
        collision = sf.SHA[:16] + 'f' * 48
        bad = sf.write_scene(ws.cache, sf.scene_data(sha=collision), version=sf.EXPORTER + 2)
        cooked = self.game / 'XEW/XComGame/CookedPCConsole'
        (cooked / (sf.MAP + '.upk')).write_bytes(sf.MAP.encode())
        self.assertEqual(game_scene.open_scene(ws, sf.MAP).path, scene)
        self.assertEqual(game_scene.scene_of(ws, dict(source=dict(map=sf.MAP, sha256=collision))).path, bad)
        bad.write_bytes(b'{')
        self.assertEqual(game_scene.open_scene(ws, sf.MAP).path, scene)
        scene.write_bytes(b'{')
        with self.assertRaises(Stop):
            game_scene.open_scene(ws, sf.MAP)

    def test_prepare_follows_queued_imports_unless_the_library_was_excluded(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import patch, Mock
        ws = self.workspace()
        sf.write_scene(ws.cache)
        for skip in (True, False):
            client = Mock()
            states = iter(('running', 'ready'))
            def get(path):
                if path == '/maps.json':
                    return dict(maps=[dict(id=sf.MAP, ready=True)])
                self.assertEqual(path, '/library.json')
                return dict(status=dict(ready=True, scan=dict(state=next(states)), summary=dict(entries=4, donors=3)))
            def follow(path, done, wait, **kwargs):
                self.assertEqual(path, '/library/scan.json')
                self.assertFalse(done(dict(state='running', merge='First')))
                self.assertFalse(done(dict(state='running', merge='Second')))
                self.assertTrue(done(dict(state='ready')))
            client.get.side_effect = get
            client.follow.side_effect = follow
            with patch.object(game_scene.workspace, 'current', return_value=ws), \
                    patch.object(game_scene.workspace_server, 'session', return_value=nullcontext(client)):
                game_scene.run_prepare(SimpleNamespace(blank=None, map=[sf.MAP], no_library=skip, refresh_library=False))
            self.assertEqual(client.follow.call_count, int(not skip))
            client.post.assert_not_called()

    def imported_scene(self, ws, **metadata):
        import json
        import map_sources
        folder = ws.imported / sf.MAP
        folder.mkdir(parents=True, exist_ok=True)
        source = folder / (sf.MAP + '.upk')
        source.write_bytes(sf.MAP.encode())
        record = dict(schema=map_sources.SCHEMA, name=sf.MAP, records=[], **metadata)
        (folder / 'map.json').write_text(json.dumps(record), encoding='utf-8')
        return source, record, sf.write_scene(ws.cache)

    def test_an_import_needs_its_current_records_for_both_scene_readers(self):
        import catalogue
        import json
        ws = self.workspace()
        source, record, path = self.imported_scene(ws)
        doc = dict(source=dict(map=sf.MAP, sha256=sf.SHA))
        readers = [lambda: game_scene.open_scene(ws, sf.MAP.lower()), lambda: game_scene.scene_of(ws, doc)]
        for read in readers:
            with self.assertRaises(Stop):
                read()
        key = catalogue.import_key((source, [], self.game))
        (path.parent / catalogue.IMPORT_RECEIPT).write_text(key, encoding='ascii')
        for read in readers:
            self.assertEqual(read().path, path)
        record['records'] = ['Maps=(Name="URB_Spine",MissionType=eMission_TerrorSite)']
        (source.parent / 'map.json').write_text(json.dumps(record), encoding='utf-8')
        for read in readers:
            with self.assertRaises(Stop) as stopped:
                read()
            self.assertEqual(stopped.exception.code, 'not-prepared')

    def test_prepare_repeats_an_imports_actor_list_warning(self):
        from contextlib import nullcontext
        from unittest.mock import Mock, patch
        import catalogue
        import map_sources
        ws = self.workspace()
        client = Mock()
        client.get.return_value = dict(maps=[dict(id=sf.MAP, ready=True)])
        for local in ({}, dict(actorListUnreadable=True)):
            source, _, path = self.imported_scene(ws, **local)
            key = catalogue.import_key((source, [], self.game))
            (path.parent / catalogue.IMPORT_RECEIPT).write_text(key, encoding='ascii')
            with patch.object(game_scene.workspace_server, 'session', return_value=nullcontext(client)):
                code, answer, _ = sf.run_main('prepare', sf.MAP, '--no-library', '--workspace', ws.root)
            self.assertEqual(code, 0, answer)
            warnings = [f['message'] for f in answer['findings'] if f['code'] == 'unreadable-actor-list']
            self.assertEqual(warnings, [map_sources.ACTOR_LIST_NOTE] if local else [])

    def test_a_map_not_prepared_stops_with_the_prepare_command(self):
        ws = self.workspace()
        with self.assertRaises(Stop) as stop:
            game_scene.open_scene(ws, sf.MAP)
        self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'not-prepared'))
        self.assertEqual(stop.exception.next, 'mapmaker prepare %s' % sf.MAP)

    def test_the_id_matches_in_any_case_and_a_similar_name_is_never_taken(self):
        ws = self.workspace()
        sf.write_scene(ws.cache)
        sf.write_scene(ws.cache, sf.scene_data(name=sf.MAP + 'North', sha=sf.OTHER_SHA))
        scene = game_scene.open_scene(ws, sf.MAP.lower())
        self.assertEqual(scene.map, sf.MAP)
        self.assertEqual(scene.path.parent.parent.name, sf.MAP)
        for near in ('URB_Spin', 'URB_Spine_', 'URB_SpineN', 'Spine'):
            with self.assertRaises(Stop, msg=near) as stop:
                game_scene.open_scene(ws, near)
            self.assertEqual(stop.exception.status, UNAVAILABLE, near)

    def test_scene_of_a_project_by_its_maps_sha256(self):
        ws = self.workspace()
        sf.write_scene(ws.cache)
        document = sf.project_document('00000000-0000-4000-8000-000000000001')
        self.assertEqual(game_scene.scene_of(ws, document).sha256, sf.SHA)
        other = dict(document, source=dict(document['source'], sha256=sf.OTHER_SHA))
        with self.assertRaises(Stop) as stop:
            game_scene.scene_of(ws, other)
        self.assertEqual((stop.exception.status, stop.exception.next), (UNAVAILABLE, 'mapmaker prepare %s' % sf.MAP))


class Readiness(unittest.TestCase):
    """ensure_export and ensure_library against a stand-in editor, every wait bounded by a clock that moves a second a
    poll."""

    def setUp(self):
        self.stand = sf.Stand(self)
        self.routes = self.stand.editor.routes
        self.maps = [dict(id=sf.MAP, label='Spine Yard', ready=True, outdated=False, missions=[dict(type='TerrorSite')]),
                     dict(id='URB_Bar', label='Bar', ready=False),
                     dict(id='URB_Old', label='Old', ready=True, outdated=True)]
        self.routes[('GET', '/maps.json')] = lambda body: dict(maps=self.maps)

    def export(self, map_id, states, post=None):
        self.routes[('GET', '/maps/%s/export.json' % map_id)] = sf.scripted(states)
        self.routes[('POST', '/maps/%s/export' % map_id)] = post or (lambda body: (202, dict(map=map_id, state='running')))

    def test_listed_by_its_id_in_any_case_or_stopped_naming_the_map(self):
        self.assertEqual(game_scene.listed(self.stand.client, 'urb_bar')['id'], 'URB_Bar')
        with self.assertRaises(Stop) as stop:
            game_scene.listed(self.stand.client, 'URB_Barn')
        self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'no-map'))
        self.assertIn("'URB_Barn'", stop.exception.message)
        self.assertIn('URB_Bar', stop.exception.message)        # named as near it, not taken

    def test_a_ready_map_is_not_exported_again(self):
        self.assertEqual(game_scene.ensure_export(self.stand.client, sf.MAP)['id'], sf.MAP)
        self.assertEqual(self.stand.asked('POST'), [])

    def test_a_map_not_ready_is_exported_and_followed_to_ready(self):
        def ready(body):
            self.maps[1]['ready'] = True
            return dict(state='ready', busy=False)
        self.export('URB_Bar', [dict(state='running', progress=dict(done=1, total=3)), dict(state='running'), ready])
        self.assertTrue(game_scene.ensure_export(self.stand.client, 'URB_Bar')['ready'])
        self.assertEqual([c[2] for c in self.stand.asked('POST', '/maps/URB_Bar/export')], [{}])
        self.assertEqual(len(self.stand.asked('GET', '/maps/URB_Bar/export.json')), 3)

    def test_an_outdated_export_is_prepared_again(self):
        self.export('URB_Old', [dict(state='ready', busy=False)])
        game_scene.ensure_export(self.stand.client, 'URB_Old')
        self.assertEqual([c[2] for c in self.stand.asked('POST', '/maps/URB_Old/export')], [dict(prepare=True)])

    def test_a_failed_export_stops_as_failed(self):
        self.export('URB_Bar', [dict(state='running'), dict(state='failed', error='the package could not be read')])
        with self.assertRaises(Stop) as stop:
            game_scene.ensure_export(self.stand.client, 'URB_Bar')
        self.assertEqual(stop.exception.status, FAILED)
        self.assertIn('the package could not be read', stop.exception.message)

    def test_another_map_being_prepared_is_waited_for(self):
        posts = []

        def post(body):
            posts.append(body)
            if len(posts) == 1:
                return 409, dict(error='Old is being prepared. One map at a time.', exporting='URB_Old')
            return 202, dict(state='running')
        self.routes[('GET', '/maps/URB_Old/export.json')] = sf.scripted([dict(exporting='URB_Old', state='running'),
                                                                          dict(exporting=None, state='ready')])
        self.export('URB_Bar', [dict(state='running'), dict(state='ready', busy=False)], post=post)
        game_scene.ensure_export(self.stand.client, 'URB_Bar')
        self.assertEqual(len(posts), 2)
        self.assertEqual(len(self.stand.asked('GET', '/maps/URB_Old/export.json')), 2)

    def test_a_wait_that_ends_is_a_failure(self):
        self.export('URB_Bar', [dict(state='running')])
        with self.assertRaises(Stop) as stop:
            game_scene.ensure_export(self.stand.client, 'URB_Bar', wait=30)
        self.assertEqual(stop.exception.status, FAILED)
        self.assertIn('again', stop.exception.next)
        self.assertLess(len(self.stand.asked('GET', '/maps/URB_Bar/export.json')), 40)

    def test_a_wait_for_another_maps_export_that_ends_is_a_failure(self):
        self.routes[('GET', '/maps/URB_Old/export.json')] = sf.scripted([dict(exporting='URB_Old', state='running')])
        self.export('URB_Bar', [dict(state='ready')],
                    post=lambda body: (409, dict(error='Old is being prepared.', exporting='URB_Old')))
        with self.assertRaises(Stop) as stop:      # a Stop, not a TimeoutError the command would call its own fault
            game_scene.ensure_export(self.stand.client, 'URB_Bar', wait=30)
        self.assertEqual(stop.exception.status, FAILED)

    def library(self, status, scans=None, post=None):
        self.routes[('GET', '/library.json')] = sf.scripted([dict(status=s, index=None) for s in status])
        if scans is not None:
            self.routes[('GET', '/library/scan.json')] = sf.scripted(scans)
        self.routes[('POST', '/library/scan')] = post or (lambda body: (202, dict(state='running')))

    def test_a_ready_and_fresh_library_is_not_scanned(self):
        self.library([dict(ready=True, stale=None, scan=dict(state='idle'), summary=dict(entries=7, donors=2))])
        self.assertEqual(game_scene.ensure_library(self.stand.client), dict(entries=7, donors=2))
        self.assertEqual(self.stand.asked('POST'), [])

    def test_a_stale_library_is_scanned_and_read_again(self):
        fresh = dict(ready=True, stale=None, scan=dict(state='done'), summary=dict(entries=9, donors=3))
        self.library([dict(ready=True, stale='the install changed', scan=dict(state='idle'), summary=dict(entries=7, donors=2)), fresh],
                     scans=[dict(state='running', progress='URB_Bar'), dict(state='running'), dict(state='done')])
        self.assertEqual(game_scene.ensure_library(self.stand.client), dict(entries=9, donors=3))
        self.assertEqual(len(self.stand.asked('POST', '/library/scan')), 1)
        # a scan already running is followed, not started again
        self.library([dict(ready=False, scan=dict(state='running')), fresh], scans=[dict(state='running'), dict(state='done')])
        game_scene.ensure_library(self.stand.client)
        self.assertEqual(len(self.stand.asked('POST', '/library/scan')), 1)

    def test_a_failed_scan_stops_as_failed(self):
        self.library([dict(ready=False, scan=dict(state='idle'))], scans=[dict(state='running'), dict(state='failed', error='a map was locked')])
        with self.assertRaises(Stop) as stop:
            game_scene.ensure_library(self.stand.client)
        self.assertEqual(stop.exception.status, FAILED)
        self.assertIn('a map was locked', stop.exception.message)
        # a scan that ends with no library is no library
        self.library([dict(ready=False, scan=dict(state='idle')), dict(ready=False, scan=dict(state='done'))], scans=[dict(state='done')])
        with self.assertRaises(Stop) as stop:
            game_scene.ensure_library(self.stand.client)
        self.assertEqual(stop.exception.status, FAILED)
        # and a scan that never ends is waited for a bounded time
        self.library([dict(ready=False, scan=dict(state='idle'))], scans=[dict(state='running')])
        with self.assertRaises(Stop) as stop:
            game_scene.ensure_library(self.stand.client, wait=20)
        self.assertEqual(stop.exception.status, FAILED)


class Search(unittest.TestCase):
    def test_plain_words_in_any_case(self):
        self.assertTrue(game_scene.matches('crate a', 'Big CrateA thing'))
        self.assertTrue(game_scene.matches('CRATE', 'woodenCrateA_D'))
        self.assertFalse(game_scene.matches('crate b', 'CrateA'))
        # the signs a .cmd launcher mangles are not patterns: they are taken as they are
        self.assertFalse(game_scene.matches('crate|barrel', 'CrateA'))
        self.assertFalse(game_scene.matches('^crate', 'CrateA'))
        self.assertTrue(game_scene.matches('', 'anything'))

    def test_search(self):
        index = sf.Library().index()
        names = lambda found: [e['name'] for e in found]  # noqa: E731
        self.assertEqual(names(game_scene.search(index, 'crate')), ['CrateA', 'CrateA', 'CrateBig'])
        # the most placed first among entries of one name; the mesh's name is searched too
        self.assertEqual([e['key'] for e in game_scene.search(index, 'cratea')], ['crate-other', 'crate-spine', 'crate-big'])
        self.assertEqual(names(game_scene.search(index, 'crate', placeable=False)), ['CrateA', 'CrateA', 'CrateA', 'CrateBig'])
        # the mesh and an effect's system are searched too, and a kind narrows it
        self.assertEqual(names(game_scene.search(index, 'sedanbody')), ['SedanA'])
        self.assertEqual(names(game_scene.search(index, 'fire small')), ['FireSmall'])
        self.assertEqual(names(game_scene.search(index, 'a', kind='car')), ['SedanA'])
        self.assertEqual(game_scene.search(index, 'crate', kind='scenery'), [])
        # a kind in any case and as part of a word, or the family
        self.assertEqual(names(game_scene.search(index, 'crate', kind='DESTRUCT')), ['CrateA', 'CrateA', 'CrateBig'])
        sedan = dict(index, entries=[dict(e, kind='Van') if e['key'] == 'sedan' else e for e in index['entries']])
        self.assertEqual(names(game_scene.search(sedan, 'a', kind='car')), ['SedanA'])          # (its family)
        self.assertEqual(game_scene.kinds_of(index)[0], ['Car', 'Destructible', 'Effect', 'Scenery'])


class Buildings(unittest.TestCase):
    def test_building_rows(self):
        rows = game_scene.building_rows(game_scene.Scene(sf.scene_data()))
        self.assertEqual([r['volume'] for r in rows], ['XComBuildingVolume_3', 'XComBuildingVolume_7'])     # one with no boxes is left out
        z = sf.ORIGIN[2]
        self.assertEqual(rows[0], dict(volume='XComBuildingVolume_3', ufo=False, floors=2, low=[250, 2550, z], high=[550, 2650, z + 384],
                                       pieces=2, tiles=[3.1, 1.0], at=[round((250 - sf.ORIGIN[0]) / 96, 1), round((2550 - sf.ORIGIN[1]) / 96, 1)],
                                       levels=[0.0, 3.0]))
        self.assertEqual((rows[1]['ufo'], rows[1]['low'], rows[1]['high'], rows[1]['pieces']), (True, [-1000, 4000, z], [-600, 4200, z + 192], 0))


class Commands(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        sf.write_scene(self.ws.cache)
        self.stand = sf.Stand(self, self.ws, sf.Library())
        self.maps = [dict(id=sf.MAP, label='Spine Yard', ready=False, missions=[dict(type='TerrorSite')]),
                     dict(id='URB_Bar', label='Bar', ready=True, outdated=False, missions=[])]
        routes = self.stand.editor.routes
        routes[('GET', '/maps.json')] = lambda body: dict(maps=self.maps)

        def exported(body):
            self.maps[0]['ready'] = True
            return dict(state='ready', busy=False)
        routes[('POST', '/maps/%s/export' % sf.MAP)] = lambda body: (202, dict(state='running'))
        routes[('GET', '/maps/%s/export.json' % sf.MAP)] = sf.scripted([dict(state='running'), exported])

    def test_maps(self):
        with self.stand.serving():
            code, answer, _ = sf.run_main('maps', 'spine', '--workspace', self.ws.root)
        self.assertEqual(code, 0)
        self.assertEqual(answer['data']['maps'], [dict(id=sf.MAP, label='Spine Yard', prepared=False, missions=['TerrorSite'])])
        with self.stand.serving():
            code, answer, _ = sf.run_main('maps', '--workspace', self.ws.root)
        self.assertEqual([m['prepared'] for m in answer['data']['maps']], [False, True])

    def test_maps_by_piece_use_all_indexed_placements(self):
        from unittest.mock import patch
        entry = dict(name='Loading Dock', mesh='DepotMesh', placed={'count': 2, 'in': [0, 1]})
        van = dict(name='Panel Van', placed={'count': 1, 'in': [1]})
        index = dict(entries=[entry, van], donors=[dict(package=sf.MAP), dict(package='URB_Bar')])
        with self.stand.serving(), patch('game_scene.library_index', return_value=index):
            code, answer, _ = sf.run_main('maps', '--contains', 'depot', '--workspace', self.ws.root)
            _, both, _ = sf.run_main('maps', '--contains', 'dock', '--contains', 'van', '--workspace', self.ws.root)
            self.assertEqual([r['id'] for r in both['data']['maps']], ['URB_Bar'])
        self.assertEqual(code, 0, answer)
        self.assertEqual([r['matches'] for r in answer['data']['maps']], [['Loading Dock']] * 2)
        self.assertFalse(self.maps[0]['ready'])

    def test_prepare_reports_the_package_problem_and_stops_before_the_library(self):
        error = 'Invalid chunk extent in the source package'
        self.stand.editor.routes[('GET', '/maps/%s/export.json' % sf.MAP)] = sf.scripted([
            dict(state='failed', error=error)])
        with self.stand.serving():
            code, answer, _ = sf.run_main('prepare', sf.MAP, '--workspace', self.ws.root)
        self.assertEqual((code, answer['status']), (1, FAILED))
        self.assertIn(error, answer['summary'])
        self.assertFalse(self.stand.asked('POST', '/library/scan'))

    def test_prepare(self):
        with self.stand.serving():
            code, answer, _ = sf.run_main('prepare', sf.MAP, '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        notes = {f['code']: f['message'] for f in answer['findings']}
        self.assertIn('24 by 30 tiles, 4 levels, 7 pieces', notes['prepared'])
        self.assertIn('7 kinds of piece from 2 maps', notes['library'])
        # a map the install does not have is named, and nothing is prepared in its place
        with self.stand.serving():
            code, answer, _ = sf.run_main('prepare', 'URB_Spin', '--no-library', '--workspace', self.ws.root)
        self.assertEqual((code, answer['status'], answer['data']['code']), (4, UNAVAILABLE, 'no-map'))

    def test_library(self):
        with self.stand.serving():
            code, answer, _ = sf.run_main('library', 'crate', '--workspace', self.ws.root)
        self.assertEqual(code, 0)
        self.assertEqual([e['key'] for e in answer['data']['entries']], ['crate-other', 'crate-spine', 'crate-big'])
        self.assertIn('URB_Other:XComLevelActor_7', answer['summary'])
        with self.stand.serving():
            code, answer, _ = sf.run_main('library', 'crate', '--all', '--limit', '2', '--workspace', self.ws.root)
        self.assertEqual(len(answer['data']['entries']), 2)
        self.assertIn('2 more', answer['summary'])
        # a kind the library has none of answers with the kinds there are
        with self.stand.serving():
            code, answer, _ = sf.run_main('library', 'crate', '--kind', 'cover', '--workspace', self.ws.root)
        self.assertEqual(code, 0)
        self.assertEqual((answer['data']['entries'], answer['data']['kinds']), ([], ['Car', 'Destructible', 'Effect', 'Scenery']))
        self.assertIn('Destructible', answer['summary'])
        self.assertEqual(answer['next'], 'mapmaker library crate --kind <one of these>')

    def test_library_distinguishes_identical_meshes_by_class_and_destroyed_look(self):
        base = sf.entry('static', 'Walk', sf.MAP, 'Walk_1', 3, kind='Scenery', mesh='Walk', actorClass='StaticMeshActor')
        prop = sf.entry('wreck', 'Box', sf.MAP, 'Box_1', 3, destroyedLook='mesh')
        library = self.stand.library
        library.entries = [base, dict(base, key='level', actorClass='XComLevelActor'), prop,
                           dict(prop, key='hide', destroyedLook='gone'), dict(prop, key='unclear', destroyedLook='unknown')]
        index = dict(library.index(), destroyedLooks=1)
        self.stand.editor.routes[('GET', '/library.json')] = lambda body: dict(status=library.status, index=index)

        def query(*args):
            with self.stand.serving():
                code, answer, _ = sf.run_main('library', *args, '--workspace', self.ws.root)
            self.assertEqual(code, 0, answer)
            self.assertFalse(answer['findings'])
            return answer['data']['entries'], answer['summary']

        rows, summary = query('Walk', '--kind', 'Scenery')
        self.assertEqual([r['actorClass'] for r in rows], ['StaticMeshActor', 'XComLevelActor'])
        self.assertTrue(all(r['actorClass'] in summary and 'destroyedLook' not in r for r in rows))
        self.assertEqual(query('Walk', '--actor-class', 'xcomlevelactor')[0], [rows[1]])
        self.assertEqual(query('--actor-class', 'levelactor')[0], [])
        for word, look, label in [('wreckage', 'mesh', 'leaves wreckage'), ('gone', 'gone', 'disappears'),
                                  ('unknown', 'unknown', 'destroyed look unknown')]:
            rows, summary = query('--after-destruction', word)
            self.assertEqual([r['destroyedLook'] for r in rows], [look])
            self.assertIn(label, summary)
        self.assertEqual(query('--after-destruction', 'unknown', '--actor-class', 'StaticMeshActor')[0], [])

    def test_library_old_index_is_unknown_until_an_explicit_refresh(self):
        with self.stand.serving():
            code, answer, _ = sf.run_main('library', 'crate', '--after-destruction', 'unknown', '--workspace', self.ws.root)
            self.assertEqual(code, 0, answer)
            self.assertEqual([r['destroyedLook'] for r in answer['data']['entries']], ['unknown'] * 3)
            self.assertIn('mapmaker prepare --refresh-library', answer['findings'][0]['message'])
            self.assertFalse(self.stand.asked('POST'))
            self.stand.editor.routes[('POST', '/library/scan')] = lambda body: (202, dict(state='running'))
            self.stand.editor.routes[('GET', '/library/scan.json')] = lambda body: dict(state='done')
            code, answer, _ = sf.run_main('prepare', '--refresh-library', '--workspace', self.ws.root)
            self.assertEqual(code, 0, answer)
            self.assertEqual(len(self.stand.asked('POST', '/library/scan')), 1)
            self.stand.library.status['scan'] = dict(state='running', merge='Import')
            code, answer, _ = sf.run_main('prepare', '--refresh-library', '--workspace', self.ws.root)
            self.assertEqual((code, answer['next']), (3, 'mapmaker prepare --refresh-library'))
            self.assertEqual(len(self.stand.asked('POST', '/library/scan')), 1)

    def test_scene_buildings(self):
        code, answer, _ = sf.run_main('scene', 'buildings', sf.MAP, '--workspace', self.ws.root)
        self.assertEqual(code, 0)
        self.assertEqual([b['volume'] for b in answer['data']['buildings']], ['XComBuildingVolume_3', 'XComBuildingVolume_7'])
        self.assertIn('(UFO)', answer['summary'])
        code, answer, _ = sf.run_main('scene', 'buildings', 'URB_Bar', '--workspace', self.ws.root)
        self.assertEqual((code, answer['data']['code']), (4, 'not-prepared'))

    def test_scene_buildings_lists_volume_names_for_base_floor_box(self):
        data = sf.scene_data()
        b = data['buildings'][0]
        b['id'] = '8'
        for k, f in enumerate(b['floors']):
            f.update(volumes=[sf.P + 'XComFloorVolume_%d' % k], plain=[k == 0])
        sf.write_scene(self.ws.cache, data)
        code, answer, _ = sf.run_main('scene', 'buildings', sf.MAP, '--boxes', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        first, second = answer['data']['buildings']
        self.assertIsNone(first['fixed'])
        self.assertEqual(first['boxes'][1]['volume'], 'XComFloorVolume_1')
        self.assertEqual(first['boxes'][1]['box'], b['floors'][1]['boxes'][0]['min'] + b['floors'][1]['boxes'][0]['max'])
        self.assertIn('notched', answer['summary'])
        self.assertIn('no floor volume', second['fixed'])


if __name__ == '__main__':
    unittest.main()
