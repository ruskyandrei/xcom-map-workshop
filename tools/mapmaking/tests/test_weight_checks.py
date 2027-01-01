"""What a built map's pieces are lit by, what it weighs and lighter places to copy its pieces from (weight_checks.py),
on made-up pieces, surveys, scenes and documents, and the commands' wiring on a scratch workspace. No game install is
read."""
import json
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import build_check_fixtures as fx
from command_results import Result
import map_runs
import mapmaker
import piece_sources
import weight_checks as wc

P = 'TheWorld.PersistentLevel.'


def codes(result, level=None):
    return [f['code'] for f in result.findings if level is None or f['level'] == level]


class Light(unittest.TestCase):
    def test_pieces_lit_unlike_the_games_own(self):
        built = [fx.lit('CrateA', actor=1), fx.lit('CrateA', kind='vertex', actor=2), fx.lit('CrateA', scale=0.2, actor=3),
                 fx.lit('CrateA', flags={'bAcceptsLights': False}, actor=4), fx.lit('Barrel', actor=5)]
        games = {'URB_Bar': [fx.lit('CrateA', actor=k, scale=1.0 + k / 10) for k in range(1, 6)]}
        result = Result('check light')
        got = wc.compare_light(result, built, games, {2: 'the crate by the door'})
        judged = [f for f in result.findings if f['code'] == 'light-differs']
        self.assertEqual([f['where'] for f in judged], ['XComLevelActor_2', 'XComLevelActor_3', 'XComLevelActor_4'])
        self.assertIn('the crate by the door (CrateA): its lightmap is vertex where the game\'s are texture', judged[0]['message'])
        self.assertIn('darker', judged[1]['message'])
        self.assertIn('bAcceptsLights False (most of the game\'s: True)', judged[2]['message'])
        self.assertEqual(codes(result, 'skipped'), ['no-game-pieces'])         # no game piece of Barrel was read
        self.assertEqual((got['compared'], got['judged'], got['game']['CrateA']['kind']), (5, 3, 'texture'))

    def test_rows_count_alike_pieces(self):
        rows = wc.lighting_rows([fx.lit('CrateA', actor=1), fx.lit('CrateA', actor=2), fx.lit('CrateA', kind='none', actor=3)])
        self.assertEqual([(r['count'], r['kind']) for r in rows], [(2, 'texture'), (1, 'none')])

    def test_property_names(self):
        self.assertEqual((wc.prop_name(('Scale3D', 0)), wc.prop_name(('Materials', 2)), wc.prop_name('x')),
                         ('Scale3D', 'Materials[2]', 'x'))


class Size(unittest.TestCase):
    def survey(self, inside, box, held=None):
        return dict(summary=dict(inside=inside, boxBytes=box, insideTextures=40, whole=3, cached=0, unread=0), textures=[])

    def test_shared_blocks_have_bounds_and_estimates_add_up(self):
        spans = [(0, 10, 'tables'), (10, 15, 'paint'), (15, 26, 'shells')]
        rows = wc._shares({0: (10, 80, 4), 10: (10, 84, 7), 20: (10, 91, 5)}, spans, 100)
        self.assertEqual(rows['paint'], dict(logical=5, exclusive=0, inclusive=7, estimate=4))
        self.assertEqual(rows['tables']['exclusive'], 4)
        self.assertEqual(rows['shells']['inclusive'], 12)
        self.assertEqual(rows['unassigned']['estimate'], 2)
        self.assertEqual(rows['headers']['estimate'], 84)
        self.assertEqual(sum(row['estimate'] for row in rows.values()), 100)
        self.assertIsNone(wc._shares({}, spans + [(1, 15, 'overlap')], 0))
        self.assertEqual(wc._group('Texture2D', 'XMW_M_paint_a'), 'paint')
        self.assertEqual(wc._group('StaticMesh', 'Shell_2'), 'shells')
        self.assertEqual(wc._group('LightMapTexture2D', 'Map'), 'lighting')

    def test_findings(self):
        result = Result('check size')
        wc.size_findings(result, self.survey(150e6, 20e6), dict(lightingInside=dict(held=dict(bytes=120e6, textures=38))), 100e6)
        self.assertEqual(codes(result), ['large-lightmaps', 'lightmaps-loose', 'report-differs'])
        result = Result('check size')
        wc.size_findings(result, self.survey(0.3e6, 0.07e6), dict(quick=True), 100e6)     # small: nothing to say
        self.assertEqual(result.findings, [])

    def test_lightmaps_by_piece(self):
        textures = [dict(inside=1000, readers=[P + 'XComLevelActor_1.StaticMeshComponent_0 LOD0', P + 'XComLevelActor_2.StaticMeshComponent_0 LOD0']),
                    dict(inside=300, readers=[P + 'XComLevelActor_2.StaticMeshComponent_0.ShadowMap2D_3']),
                    dict(inside=50, readers=[]), dict(inside=0, readers=[P + 'XComLevelActor_9.X'])]
        got = wc.lighting_by_piece(textures, {'XComLevelActor_2': 'the crate'}, live={'XComLevelActor_2'})
        self.assertEqual(got, [[800, 'the crate'], [500, 'XComLevelActor_1 (taken out of the level)'], [50, '(read by nothing)']])

    def test_light_and_size_use_the_same_manifest_copy_when_poses_match(self):
        actor = P + 'XComLevelActor_2'
        pieces = [dict(actor=P + label, location=[10, 20, 30], **{'from': dict(package='Bar', actor=P + 'Source')})
                  for label in ('Panel', 'Generator')]
        run = types.SimpleNamespace(run=types.SimpleNamespace(name='trial'), label=lambda result: None,
                                    finish=lambda result, *args, **kwargs: result, package=Path('trial'),
                                    upk=Path('trial.upk'), scene=fx.scene('Bar', []), document=dict(added=pieces),
                                    sources=None, tags=None, manifest=dict(quick=True, builtActors={P + 'Generator': actor}))
        args = types.SimpleNamespace(key='yard', mesh=['Generator'], props=[])
        survey = self.survey(1200, 1200)
        survey['textures'] = [dict(inside=1200, readers=[actor + '.StaticMeshComponent_0 LOD0'])]
        package = types.SimpleNamespace(name=lambda i: actor)
        with patch('package.Package', return_value=package), patch('native_copy.level_actors', return_value=[2]), \
                patch('build_sizes.installed_files', return_value=[]), patch('build_sizes.measure', return_value={}), \
                patch('lighting_size.survey', return_value=survey), patch.object(wc, 'heavy_exports', return_value={}), \
                patch.object(wc, 'packed_groups', return_value={}):
            result = wc.check_size(run, args)
            self.assertEqual(result.data['lightmapsByPiece'], [[1200, 'Generator']])
        with patch('package.Package', return_value=package), patch.object(wc, 'install_package', return_value='Bar.upk'), \
                patch.object(wc, 'lit_pieces', side_effect=[[fx.lit('Power', actor=2, scale=5)], [fx.lit('Power')]]):
            result = wc.check_light(None, run, args)
            self.assertIn('not-baked', codes(result))
            judgment, = [row for row in result.findings if row['code'] == 'light-differs']
            self.assertIn('Generator (Power)', judgment['message'])

    def test_heavy_exports_and_their_doubles(self):
        data = b'A' * 100 + b'A' * 100 + b'B' * 50
        exports = [dict(off=0, size=100), dict(off=100, size=100), dict(off=200, size=50)]
        p = types.SimpleNamespace(exports=exports, data=data, cls=lambda k: 'StaticMesh', name=lambda k: 'Pkg.Mesh%d' % k)
        got = wc.heavy_exports(p, classes=('StaticMesh',))
        self.assertEqual(got['StaticMesh']['count'], 3)
        self.assertEqual(got['StaticMesh']['bytes'], 250)
        self.assertEqual(got['StaticMesh']['sameBytes'], 100)
        self.assertEqual(got['StaticMesh']['largest'][0][0], 100)


class Lightest(unittest.TestCase):
    def document(self):
        def rec(actor, package='URB_A', **more):
            return dict(dict(actor=P + 'X_copy', **{'from': dict(package=package, level='base', actor=P + actor)}), **more)
        return dict(added=[rec('Crate_1'), rec('Crate_1'), rec('Crate_1'), rec('Car_1', prefab='copy3:Car'),
                           rec('Glass_1', partner='Car_copy'), rec('Wall_1', generated=dict(kind='fracWall')),
                           rec('Fire_1', kind='effect'), rec('Barrel_1', package='URB_C'),
                           dict(actor=P + 'CoverBlock_copy9', template=dict(kind='cover'))])

    def scenes(self):
        a = fx.scene('URB_A', [dict(actor='Crate_1', mesh='m1'), dict(actor='Crate_2', mesh='m1'),
                               dict(actor='Crate_3', mesh='m1', scale=[2.0, 1.0, 1.0]), dict(actor='Crate_4', mesh='m1', hidden=True)],
                     meshes={'m1': 'Props.Crate'})
        b = fx.scene('URB_B', [dict(actor='Crate_9', mesh='k7')], meshes={'k7': 'Props.Crate'})
        return {'urb_a': a, 'urb_b': b}

    COSTS = {('URB_A', 'Crate_1'): 65536, ('URB_A', 'Crate_2'): 30000, ('URB_A', 'Crate_3'): 100,
             ('URB_A', 'Crate_4'): 10, ('URB_B', 'Crate_9'): 4096}

    def weigh(self, package, actor):
        return self.COSTS.get((package, actor.split('.')[-1]))

    def test_whole_copies_by_the_placing_named(self):
        used = wc.copied(self.document(), {})
        self.assertEqual(dict(used), {('URB_A', 'Crate_1'): 3, ('URB_C', 'Barrel_1'): 1})
        # a record already copied from a lighter placing counts for the placing it stands for
        doc = dict(added=[dict(actor=P + 'X', **{'from': dict(package='URB_B', level='base', actor=P + 'Crate_9')})])
        lighter = {'URB_A:Crate_1': dict(package='URB_B', actor=P + 'Crate_9')}
        self.assertEqual(dict(wc.copied(doc, lighter)), {('URB_A', 'Crate_1'): 1})

    def test_the_lightest_alike_placing_among_the_prepared_maps(self):
        rows = wc.lightest(wc.copied(self.document(), {}), self.scenes(), self.weigh)
        crate = next(r for r in rows if r['actor'] == 'Crate_1')
        self.assertEqual((crate['best']['package'], crate['best']['actor'], crate['best']['texels']), ('URB_B', 'Crate_9', 4096))
        self.assertEqual(crate['saving'], 3 * (65536 - 4096))
        self.assertTrue(crate['worth'])
        barrel = next(r for r in rows if r['actor'] == 'Barrel_1')
        self.assertEqual(barrel['why'], 'its map is not prepared here')

    def test_too_small_a_saving_is_not_worth_it(self):
        self.COSTS = {**self.COSTS, ('URB_B', 'Crate_9'): 60000, ('URB_A', 'Crate_2'): 64000}
        rows = wc.lightest({('URB_A', 'Crate_1'): 2}, self.scenes(), self.weigh)
        self.assertEqual(rows[0]['best']['actor'], 'Crate_9')
        self.assertFalse(rows[0]['worth'])

    def test_lightest_preserves_collision_when_cover_flags_match(self):
        scenes = self.scenes()
        for scene in scenes.values():
            for piece in scene.objs:
                piece['pieceFlags'] = dict(roles=dict(cover='on'), collides=scene.map == 'URB_A')
        row, = wc.lightest({('URB_A', 'Crate_1'): 3}, scenes, self.weigh)
        self.assertEqual(row['best']['actor'], 'Crate_2')

    def test_kept_where_a_generator_copies_from(self):
        rows = wc.lightest({('URB_A', 'Crate_1'): 3}, self.scenes(), self.weigh)
        sources = piece_sources.Sources(None)
        self.assertEqual(wc.keep_lighter(sources.kept, rows), ['URB_A:Crate_1'])
        part = dict(package='URB_A', actor=P + 'Crate_1', component='StaticMeshComponent_0')
        got = sources.lighter(part)
        self.assertEqual((got['package'], got['actor']), ('URB_B', P + 'Crate_9'))
        # kept already: nothing changes
        rows = wc.lightest({('URB_A', 'Crate_1'): 3}, self.scenes(), self.weigh, sources.kept['lighter'])
        self.assertEqual(rows[0]['now'], 4096)
        self.assertEqual(wc.keep_lighter(sources.kept, rows), [])


class Commands(fx.Computer):
    def map_with_a_run(self, ws, document):
        folder = map_runs.MapFolder(ws, 'yard')
        folder.write_record(id='p1', name='Yard', map='URB_A')
        folder.new_run().keep_project(document, json.dumps(document).encode('utf-8'))
        return folder

    def test_lightest_with_nothing_prepared_skips_each_placing(self):
        ws = self.workspace()
        doc = dict(id='p1', revision=3, added=[dict(actor=P + 'X', **{'from': dict(package='URB_A', level='base', actor=P + 'Crate_1')})])
        import study_fixtures as sf
        self.map_with_a_run(ws, dict(doc, added=[]))
        current = sf.cleared_project(ws, key='yard', added=doc['added'])
        applied = self.answer(['sources', 'lightest', 'yard', '--apply', '--workspace', str(ws.root), '--json'])
        self.assertEqual(applied['revision'], current['revision'])
        self.assertIn('not-weighed', [f['code'] for f in applied['findings']])
        out = self.answer(['sources', 'lightest', 'yard', '--workspace', str(ws.root), '--json'])
        self.assertEqual(out['status'], 'ok')
        self.assertEqual([f['code'] for f in out['findings']], ['not-weighed'])
        self.assertEqual(out['data']['applied'], [])
        self.assertIsNone(out['data']['unprepared'])            # (no piece library read: nothing to count)
        # with the library read, the install's maps that are not prepared are counted and said
        import library
        path = library.index_path(ws.cache)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(version=library.INDEX_VERSION, entries=[], donors=[
            dict(package='URB_A', role='base'), dict(package='URB_B', role='base'), dict(package='URB_A_Patch', role='stream')])),
            encoding='utf-8', newline='\n')
        out = self.answer(['sources', 'lightest', 'yard', '--workspace', str(ws.root), '--json'])
        self.assertEqual(out['data']['unprepared'], ['URB_A', 'URB_B'])
        note = next(f['message'] for f in out['findings'] if f['code'] == 'weighed-against')
        self.assertIn('the 0 map(s) prepared in this workspace only; 2 map(s) of the install with pieces are not prepared, '
                      'and preparing more (mapmaker prepare <map>) may find lighter placings', note)

    def test_light_and_size_need_a_build(self):
        ws = self.workspace()
        self.map_with_a_run(ws, dict(id='p1', revision=3, added=[]))
        for line in (['check', 'light', 'yard', 'crate'], ['check', 'size', 'yard']):
            self.assertEqual(mapmaker.main(line + ['--workspace', str(ws.root)]), 4)

    def test_forecast_the_saved_assets_before_build_and_after_a_change(self):
        import asset_store
        import asset_weight
        import shared_fixtures
        import study_fixtures
        from test_placed_models import model_record
        ws = self.workspace()
        store = asset_store.AssetStore(ws.settings()['assets'])
        shared_fixtures.save_material(store, 'paint')
        store.import_model(shared_fixtures.box_model(), name='Box', asset_id='box', file_name='box.glb')
        record = store.load('model', 'box')
        record['slots'][0]['material'] = dict(asset='paint', revision=1)
        store.save('model', 'box', record, expected=1)
        doc = study_fixtures.cleared_project(ws, key='yard', added=[model_record(1, 'box'), model_record(2, 'box')])
        args = ['check', 'size', 'yard', '--forecast', '--workspace', str(ws.root), '--json']
        out = self.answer(args)
        self.assertEqual(out['status'], 'ok', out)
        self.assertEqual(out['revision'], doc['revision'])
        box = out['data']['forecast']
        self.assertEqual(box, asset_weight.forecast_box(store, ws.cache, doc))
        self.assertEqual({r['id'] for r in box['assets']}, {'paint', 'box'})
        self.assertEqual(box['light'], dict(known=0, left=2))
        self.assertIn('paint', out['summary'])
        store.delete('material', 'paint', expected=1)
        changed = self.answer(args)
        self.assertEqual(changed['data']['forecast']['missing'], ['paint'])
        self.assertIn('asset-missing', [r['code'] for r in changed['findings']])
        with self.assertRaises(SystemExit) as bad:
            mapmaker.parser().parse_args(args + ['--build-run', 'old'])
        self.assertEqual(bad.exception.code, 2)

    def test_forecast_separates_last_build_from_the_asset_estimate_without_models(self):
        import study_fixtures
        import spine_fixtures as sf
        ws = self.workspace()
        doc = study_fixtures.cleared_project(ws, key='yard')
        name = doc['output']['shipAs']
        sf.write_package(ws.builds, doc['id'], doc['revision'], 'a-1', variant=name)
        folder = ws.builds / name
        (folder / 'README.txt').write_bytes(b'instructions')
        out = self.answer(['check', 'size', 'yard', '--forecast', '--workspace', str(ws.root), '--json'])
        prior = out['data']['lastBuild']
        self.assertEqual(prior['folderBytes'], sum(f.stat().st_size for f in folder.rglob('*') if f.is_file()))
        self.assertEqual(prior['packageBytes'], prior['mainBytes'])
        self.assertEqual(out['data']['forecast']['disk'], 0)

    def test_forecast_an_empty_saved_project(self):
        import study_fixtures
        ws = self.workspace()
        study_fixtures.cleared_project(ws, key='yard')
        out = self.answer(['check', 'size', 'yard', '--forecast', '--workspace', str(ws.root), '--json'])
        self.assertEqual(out['data']['forecast']['assets'], [])
        self.assertEqual(out['data']['forecast']['memory'], 0)
        self.assertEqual(out['findings'], [])

    def answer(self, line):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            mapmaker.main(line)
        return json.loads(out.getvalue())


if __name__ == '__main__':
    unittest.main()
