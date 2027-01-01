"""Local New map recipes, first save and recovery using the installed service with temporary stores."""
from concurrent.futures import ThreadPoolExecutor
import json
import ntpath
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest import mock
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
from viewer_fixtures import game_folder, library_map  # noqa: E402
import blank_source  # noqa: E402
import catalogue  # noqa: E402
import export  # noqa: E402
import library_donors  # noqa: E402
import map_import  # noqa: E402
import map_sources  # noqa: E402
import mapsini  # noqa: E402
import new_map  # noqa: E402
import new_map_ground  # noqa: E402
import outputnames  # noqa: E402
import projects  # noqa: E402
import settings  # noqa: E402

MP = ('Maps=( MapFamily="CB2_MP_Blank", Name="CB2_MP_Blank", DisplayName="CB2_MP_Blank", '
      'MissionType=eMission_MPDeathmatch, bInRotation=False, TimeOfDay=eMissionTime_Day, '
      'ShipType=eShip_None, CouncilType=eFCMType_None, NewMap=True )')


def pretend_package(game, recipe, target, *, legacy=None):
    data = dict(recipe, encoding=legacy) if legacy else recipe
    target.write_bytes(json.dumps(data, sort_keys=True).encode('ascii'))


def pretend_export(src, cache, scope, game, records, starter):
    data = json.loads(src.read_bytes())
    sha = export.sha256(src)
    folder = cache / src.stem / f'{sha[:16]}-v{export.EXPORT_VERSION}-map-{uuid4().hex[:6]}'
    folder.mkdir(parents=True)
    scene = dict(name=src.stem, schemaVersion=1, scope=scope, source=dict(sha256=sha),
                 exporterVersion=export.EXPORT_VERSION, tileGrid=dict(dimensions=data['grid']),
                 missions=[dict(kind='Abduction')], intro=dict(stream=export.INTRO),
                 landings=[dict(actors=[dict(role='frame', location=[48, -144, 0],
                                             rotation=[0, 0, 0], path='Frame')])])
    scene['tileGrid'].update(origin=[-2112, -1344, 0], size=[96, 96, 64])
    scene['meshes'] = {'1': dict(name='Level_Design_Construction_Kit.Meshes.CFloor_864', vertices=24, triangles=12)}
    scene['objects'] = [dict(actor=f'TheWorld.PersistentLevel.XComLevelActor_{i}_{j}', layer='base',
                             actorClass='XComLevelActor', mesh='1', component=f'Floor_{i}_{j}',
                             location=[-1680 + i * 864, -912 + j * 864, 0], rotation=[0] * 3,
                             scale=[1] * 3, materials=['2'])
                        for i in range((data['grid'][0] + 8) // 9) for j in range((data['grid'][1] + 8) // 9)]
    (folder / 'scene.json').write_bytes(json.dumps(scene).encode('ascii'))
    (folder / 'plane.glb').write_bytes(b'ground')
    return folder, scene


class PatchChecks:
    def assert_patch(self, doc):
        nx, ny, _ = doc['blankBase']['grid']
        planes = doc['overrides']
        self.assertEqual(len(planes), ((nx + 8) // 9) * ((ny + 8) // 9))
        self.assertTrue(all(r['deleted'] and r['target']['package'] == doc['source']['map'] for r in planes))
        patch, = doc['added']
        self.assertIn(patch['from'], [r['target'] for r in planes])
        self.assertEqual(patch['location'], [-2112, -1344, 0])
        self.assertEqual(patch['generated'], dict(kind='ground', version=5, ground=dict(
            shape='patch', free=1, plain=True, x0=0, y0=0, x1=96 * nx, y1=96 * ny, z0=-6, z1=0)))
        self.assertNotIn('starterSurface', doc)


class NewMap(PatchChecks, unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game, self.library, self.cache = self.root / 'game', self.root / 'imports', self.root / 'cache'
        game_folder(self.game, MP.encode('ascii'))
        self.stock = settings.game_cooked(self.game) / 'CB2_MP_Blank.upk'
        self.stock.write_bytes(b'blank')
        self.store = projects.ProjectStore(self.root / 'projects')
        self.store.names = outputnames.Service(self.store, self.root / 'builds',
                                               lambda: [(self.game, 'game')], imported=self.library)
        self.live = SimpleNamespace(catalogue=dict(defaultMap=None, maps={}),
                                    exports=SimpleNamespace(cache=self.cache),
                                    player=SimpleNamespace(settings=dict(game=self.game), lock=threading.Lock()))
        self.imports = map_import.Imports(self.live, self.library, self.store)
        self.generator = self.enterContext(mock.patch.object(blank_source, 'generate', side_effect=pretend_package))
        self.exporter = self.enterContext(mock.patch.object(export, 'export_map', side_effect=pretend_export))
        self.options = dict(name='Pier', title='Harbour', grid=[54, 45, 12])

    def ask(self, **request):
        return new_map.handle(self.imports, request)

    def make(self, **kwargs):
        return self.ask(**dict(self.options, preview=False, **kwargs))

    def test_preview_reads_without_writing_or_reserving_and_records_the_real_requirements(self):
        before = sorted(self.root.rglob('*'))
        plan = self.ask(**self.options, preview=True)
        self.assertEqual(sorted(self.root.rglob('*')), before)
        self.assertFalse(plan['requirements']['ready'])
        self.assertEqual(set(plan['blankBase']['inputs']), set(new_map.INPUTS))
        self.assertIsNone(plan['source']['sha256'])
        self.assertEqual(plan['output']['shipAs'], 'Pier')
        self.assertEqual(plan['identityPreview']['rows'][0]['display'], 'Pier (Harbour, Abduction) |0')
        self.assertIn('Skyranger or Rope', plan['note'])
        self.assertNotRegex(plan['note'].lower(), 'experimental|unverified')
        with self.assertRaisesRegex(projects.ProjectError, 'output name changed'):
            self.make(expectedOutput='Pier_2')
        self.generator.assert_not_called()
        self.exporter.assert_not_called()

    def test_only_a_bound_starter_can_add_sound_to_a_silent_map(self):
        import background_sound
        recipe = self.ask(**self.options, preview=True)['blankBase']
        name = new_map.source_name(recipe)
        document = dict(blankBase=recipe, source=dict(map=name, package=name + '.upk', sha256='a' * 64))
        scene = dict(name=name, backgroundSound=None)
        self.assertIsNone(background_sound.editable(scene, {}))
        self.assertIsNone(background_sound.editable(dict(name=name), document))
        self.assertIsNone(background_sound.editable(dict(scene, name='CB2_MP_Blank'), document))
        self.assertIsNone(background_sound.editable(scene, dict(document, blankBase=dict(recipe, version=99))))
        base = background_sound.editable(scene, document)
        self.assertIsNone(base['cue'])
        self.assertEqual(base['starter'], dict(package='URB_Bar', sha256=recipe['inputs']['URB_Bar']))

    def test_plain_ew_template_streams_the_dropship_intro_without_a_long_war_suffix(self):
        for name in ('DefaultLZMutator.ini', 'DefaultLWRebalance.ini'):
            (settings.game_config(self.game) / name).unlink()
        recipe = self.ask(**self.options, preview=True)['blankBase']
        self.assertEqual(recipe['game'], 'ew')
        line = new_map.record(self.game, recipe)
        self.assertEqual(mapsini.unquoted(line, 'bInRotation'), 'True')
        self.assertEqual(mapsini.unquoted(line, 'MissionType'), 'eMission_Abduction')
        self.assertEqual(mapsini.slot_streams(line), [export.INTRO])
        self.assertFalse('|' in mapsini.field(line, 'DisplayName'))

    def test_the_intro_uses_an_empty_first_stream_slot_so_travel_reaches_it(self):
        empty = MP[:-2] + ', StreamingMaps[0]=( MapName="", Loc=(X=0,Y=0,Z=0) ) )'
        recipe = self.ask(**self.options, preview=True)['blankBase']
        with mock.patch.object(map_sources, 'install_records', return_value=[empty]):
            line = new_map.record(self.game, recipe)
        self.assertEqual(mapsini.stream_slots(line), [0])
        self.assertEqual(mapsini.slot_streams(line), [export.INTRO])

    def test_original_recipe_replaces_only_the_outdated_export_and_keeps_the_source(self):
        import compiler
        recipe = dict(self.ask(**self.options, preview=True)['blankBase'], version=1)
        name = new_map.source_name(recipe)
        folder = map_sources.generated_folder(self.library) / name
        folder.mkdir(parents=True)
        package = folder / (name + '.upk')
        pretend_package(self.game, recipe, package)
        digest = export.sha256(package)
        original = new_map._metadata(self.game, recipe, digest)
        self.assertEqual(mapsini.slot_streams(original['records'][0]), [])
        sidecar = folder / map_sources.MAP_FILE
        sidecar.write_bytes(json.dumps(original).encode())
        source = new_map._source(name, digest)
        old, data = pretend_export(package, self.cache, 'map', self.game, original['records'], package)
        (old / 'scene.json').write_bytes(json.dumps(dict(data, landings=[], intro=None)).encode())
        (old / '.blank-source.sha256').write_bytes(new_map._fingerprint(old).encode())
        document = dict(source=source, blankBase=recipe)
        with self.assertRaises(compiler.ExportMissing):
            compiler.find_export(self.cache, document)
        self.assertFalse(new_map.requirements(self.game, self.library, self.cache, recipe, source)['ready'])
        with mock.patch.object(blank_source, 'equip') as equip:
            entry = new_map.ensure(self.game, self.library, self.cache, recipe, source)
            equip.assert_called_once()
            self.assertNotEqual(equip.call_args.args[1], package)
            self.assertEqual(self.exporter.call_args.kwargs['starter'], equip.call_args.args[1])
        self.assertNotEqual(entry['exportPath'], old)
        self.assertEqual(compiler.find_export(self.cache, document)[0].parent, entry['exportPath'])
        self.assertTrue(new_map.requirements(self.game, self.library, self.cache, recipe, source)['ready'])
        self.assertEqual(map_sources.records_of(self.game, self.library, name), entry['records'])
        self.assertEqual(mapsini.slot_streams(entry['records'][0]), [export.INTRO])
        self.assertEqual(export.sha256(package), digest)
        self.assertEqual(json.loads(sidecar.read_bytes()), original)
        self.generator.assert_not_called()

    def test_custom_grids_keep_their_exact_dimensions_and_warn_only_about_real_risks(self):
        for grid in ([36, 36, 12], [47, 53, 14], [5, 8, 3], [8, 5, 3], [256, 256, 30]):
            with self.subTest(grid=grid):
                plan = self.ask(name='Jetty', grid=grid, preview=True)
                self.assertEqual(plan['blankBase']['grid'], grid)
                self.assertEqual(plan['grid'], grid)
                messages = ' '.join(plan['warnings'])
                self.assertEqual('29 tiles' in messages, max(grid[:2]) == 8)
                self.assertEqual('crash' in messages, grid[2] >= 21)
        self.assertEqual(self.ask(name='Jetty', preview=True)['warnings'], [])
        self.assertEqual(new_map._warnings(dict(game='ew', grid=[5, 8, 3])), [])
        self.assertEqual(len(new_map._warnings(dict(game='lwr', grid=[5, 8, 21]))), 2)
        self.assertEqual(new_map._warnings(dict(game='lwr', grid=[5, 39, 20])), [])
        self.generator.assert_not_called()

    def test_startup_advice_on_both_games_does_not_change_dimensions(self):
        for grid, code in json.loads(Path(__file__).with_name('startup_grid_cases.json').read_bytes()):
            with self.subTest(grid=grid):
                plan = self.ask(name='Jetty', grid=grid, preview=True)
                self.assertEqual(plan['grid'], grid)
                self.assertEqual(len(plan['warnings']), int(bool(code)))
                self.assertEqual(plan['warnings'], new_map._warnings(dict(game='ew', grid=grid)))
                if code:
                    for word in (' × '.join(map(str, grid)), 'LWR', 'crash', 'Quick', 'roof'):
                        self.assertIn(word, plan['warnings'][0])
        self.generator.assert_not_called()

    def test_bad_inputs_and_implicit_writes_fail_before_preparing_any_files(self):
        for values in ({'grid': [4, 20, 12]}, {'grid': [7, 7, 12]}, {'grid': [20, 4, 12]},
                       {'grid': [257, 20, 12]}, {'grid': [64, 257, 12]}, {'grid': [54, 54, 2]},
                       {'grid': [54, 54, 31]}, {'grid': [54, 54, 12.0]}, {'grid': [45, True, 12]},
                       {'mission': 'MPDeathmatch'}, {'ground': 'hidden'}, {'name': '   '}, {'title': 7},
                       {'id': '../x'}, {'source': {}}, {'output': {'shipAs': 'X'}}, {'foo': 'X'}):
            with self.subTest(values=values), self.assertRaises(projects.ProjectError):
                self.ask(**dict(self.options, **values, preview=False))
        for request in (self.options, dict(self.options, preview=0), {'prepare': False}, {'restore': 2}):
            with self.assertRaises(projects.ProjectError):
                self.ask(**request)
        self.stock.unlink()
        with self.assertRaisesRegex(projects.ProjectError, 'CB2_MP_Blank'):
            self.make()
        self.generator.assert_not_called()
        self.assertFalse(self.library.exists())

    def test_grid_changes_leave_the_ground_in_place_and_never_add_more_plates(self):
        doc = self.make()['project']
        initial = json.dumps(doc, sort_keys=True)
        for grid in ([54, 45, 19], [18, 45, 10], [54, 18]):
            self.assertEqual(new_map_ground.stage_for(doc, dict(grid=grid)), dict(grid=grid))
        for grid in ([55, 45, 12], [54, 47], [255, 245, 30]):
            stage = dict(grid=grid)
            self.assertEqual(new_map_ground.stage_for(doc, stage), dict(grid=grid, ground=False))
            self.assertEqual(stage, dict(grid=grid))
            for older in (dict(doc, added=[]), dict(doc, added=[dict(doc['added'][0], id='other')])):
                self.assertIs(new_map_ground.stage_for(older, stage), stage)
        self.assertEqual(json.dumps(doc, sort_keys=True), initial)

    def test_incomplete_original_floor_cannot_create_a_partial_project(self):
        with mock.patch('new_map_ground.initialize', side_effect=ValueError('missing plane')):
            with self.assertRaisesRegex(projects.ProjectError, 'missing plane'):
                self.make()
        self.assertFalse(self.store.list())

    def test_one_source_for_two_independent_projects_no_user_edits_or_multiplayer_record(self):
        project_id = str(uuid4())
        first = self.make(id=project_id)
        self.assertEqual(first['id'], project_id)
        self.assertEqual(first['project'], self.store.load(project_id))
        self.assertEqual(first['project']['missions'], [{'record': 0}])
        self.assertEqual(first['project']['atmosphere'], {
            'postProcess': {'XComFogOfWarColor': [0.054902, 0.070588, 0.121569, 1.0]}})
        self.assertEqual(first['project']['blankBase']['version'], 2)
        self.assertEqual(first['project']['landingZones'], [
            dict(id='start', ew=True, location=[48, -144, 64], direction='north', kind='normal')])
        self.assertEqual(first['project']['mapIdentity'], dict(mode='independent', title='Harbour'))
        self.assert_patch(first['project'])
        self.assertTrue(first['requirements']['ready'])
        with self.assertRaises(projects.ProjectError):
            self.make(id=project_id)
        second = self.make()
        self.assertEqual(first['source'], second['source'])
        self.assertNotEqual(first['output'], second['output'])
        self.assertEqual(self.generator.call_count, 1)
        self.assertEqual(self.exporter.call_count, 1)
        entry = map_sources.library_entry(self.library, first['map'].lower())
        self.assertTrue(entry['generated'])
        self.assertFalse(library_donors.lends(entry))
        self.assertIn(first['map'], map_sources.library_names(self.library))
        self.assertEqual(map_sources.records_of(self.game, self.library, first['map']), entry['records'])
        self.assertEqual(map_sources.install_records(self.game, blank_source.STOCK), [MP])
        [row] = catalogue.public_catalogue(self.live.catalogue)['maps']
        self.assertTrue(row['ready'] and row['blankBase'])
        restored = catalogue.with_install(catalogue.load_catalogue(self.cache), map_sources.maps(self.game, self.library))
        self.assertTrue(restored['maps'][first['map']]['blankBase'])
        self.assertIsNone(restored['defaultMap'])
        for action in (map_import.remove, map_import.shared):
            with self.assertRaisesRegex(projects.ProjectError, 'New map'):
                action(self.library, first['map'])
        with self.assertRaisesRegex(projects.ProjectError, 'New map'):
            map_import.shared_file(self.library, first['map'], entry['package'].name, entry['sha256'])
        self.assertTrue(entry['package'].is_file())

    def test_restore_after_cache_loss_and_transfer_to_an_empty_library(self):
        doc = self.make()['project']
        first = self.live.catalogue['maps'][doc['source']['map']]['root']
        (first / 'plane.glb').unlink()
        self.assertFalse(self.ask(preview=True, source=doc['source'], blankBase=doc['blankBase'])['requirements']['ready'])
        self.assertTrue(self.ask(restore=doc['id'])['requirements']['ready'])
        self.assertEqual(self.generator.call_count, 1)
        self.assertEqual(self.exporter.call_count, 2)
        self.assertEqual(self.store.load(doc['id']), doc)
        self.imports.imported = self.root / 'second'
        self.live.exports.cache = self.root / 'second-cache'
        bound = dict(source=doc['source'], blankBase=doc['blankBase'])
        self.assertFalse(self.ask(preview=True, **bound)['requirements']['ready'])
        self.assertFalse(self.imports.imported.exists())
        self.assertTrue(self.ask(prepare=True, **bound)['requirements']['ready'])
        self.assertEqual(self.generator.call_count, 2)
        self.assertEqual(self.exporter.call_count, 3)
        self.assertEqual(self.store.load(doc['id']), doc)

    def test_an_intact_sidecar_and_saved_project_can_restore_just_the_missing_package(self):
        result = self.make()
        entry = map_sources.library_entry(self.library, result['map'])
        meta = entry['folder'] / map_sources.MAP_FILE
        original = meta.read_bytes()
        entry['package'].unlink()
        self.ask(restore=result['id'])
        self.assertEqual(meta.read_bytes(), original)
        self.assertEqual(export.sha256(entry['package']), result['source']['sha256'])
        self.assertEqual(self.generator.call_count, 2)
        entry['package'].unlink()
        meta.write_bytes(b'{}')
        with self.assertRaisesRegex(projects.ProjectError, 'existing files were kept'):
            self.ask(restore=result['id'])
        self.assertFalse(entry['package'].exists())
        self.assertEqual(meta.read_bytes(), b'{}')
        self.assertEqual(self.generator.call_count, 2)

    def test_missing_package_recovery_accepts_only_the_exact_historical_note_for_each_recipe(self):
        notes = {
            1: ('Experimental. The starter has flat ground, six soldier starts and one Abduction mission. '
                'It has no landing intro. Deployment, enemies, campaign selection and saves are unverified.'),
            2: ('Experimental. The starter has flat ground, one landing zone, six soldier starts and one Abduction mission. '
                'Choose a Skyranger flight in Landing zones. Campaign selection and saves are unverified.'),
        }
        current = self.ask(**self.options, preview=True)['blankBase']
        for version, note in notes.items():
            with self.subTest(version=version), mock.patch.object(blank_source, 'equip'):
                recipe = dict(current, version=version)
                entry = new_map.ensure(self.game, self.library, self.cache, recipe)
                package = entry['package']
                source = new_map._source(package.stem, export.sha256(package))
                meta = entry['folder'] / map_sources.MAP_FILE
                original = json.loads(meta.read_bytes())
                self.assertEqual(original['notes'], [new_map.NOTE])
                package.unlink()
                for wrong in (notes[3 - version], note + ' '):
                    meta.write_bytes(json.dumps(dict(original, notes=[wrong])).encode())
                    with self.assertRaisesRegex(projects.ProjectError, 'existing files were kept'):
                        self.ask(prepare=True, blankBase=recipe, source=source)
                    self.assertFalse(package.exists())
                historical = json.dumps(dict(original, notes=[note])).encode()
                meta.write_bytes(historical)
                restored = self.ask(prepare=True, blankBase=recipe, source=source)
                self.assertEqual(restored['note'], new_map.NOTE)
                self.assertEqual(meta.read_bytes(), historical)
                self.assertEqual(export.sha256(package), source['sha256'])

    def test_changed_inputs_foreign_sources_and_wrong_digests_cannot_rebind_a_project(self):
        doc = self.make()['project']
        binding = dict(source=doc['source'], blankBase=doc['blankBase'])
        self.stock.write_bytes(b'changed')
        with self.assertRaisesRegex(projects.ProjectError, 'original CB2_MP_Blank'):
            self.ask(restore=doc['id'])
        self.stock.write_bytes(b'blank')
        for change in ({'map': '../x'}, {'package': 'Other.upk'}, {'sha256': None}):
            with self.assertRaisesRegex(projects.ProjectError, 'does not match'):
                self.ask(prepare=True, **dict(binding, source=dict(doc['source'], **change)))
        self.imports.imported = self.root / 'second'
        with self.assertRaisesRegex(projects.ProjectError, 'different package'):
            self.ask(prepare=True, **dict(binding, source=dict(doc['source'], sha256='a' * 64)))
        self.assertFalse(map_sources.library(self.imports.imported))
        library_map(self.imports.imported, doc['source']['map'], generated=True, blankBase=doc['blankBase'])
        with self.assertRaisesRegex(projects.ProjectError, 'existing files were kept'):
            self.ask(prepare=True, **binding)
        self.assertFalse(map_sources.library_entry(self.imports.imported, doc['source']['map']).get('generated'))
        self.assertEqual(self.store.load(doc['id']), doc)

    def test_simultaneous_preparations_publish_only_one_copy(self):
        recipe = self.ask(**self.options, preview=True)['blankBase']
        with ThreadPoolExecutor(max_workers=2) as pool:
            entries = list(pool.map(lambda _: new_map.ensure(self.game, self.library, self.cache, recipe), range(2)))
        self.assertEqual(entries[0]['exportPath'], entries[1]['exportPath'])
        self.assertEqual(self.generator.call_count, 1)
        self.assertEqual(self.exporter.call_count, 1)

    def historical(self, legacy, version=2):
        recipe = dict(self.ask(**self.options, preview=True)['blankBase'], version=version)
        target = self.root / 'original.upk'
        pretend_package(self.game, recipe, target, legacy=legacy)
        return dict(blankBase=recipe, source=new_map._source(new_map.source_name(recipe), export.sha256(target)))

    def test_older_source_tries_formats_in_order_stopping_at_the_first_exact_match(self):
        for version, legacy, expected in [(1, 'compact', [None, 'compact']),
                                          (2, 'standard', [None, 'compact', 'standard'])]:
            with self.subTest(version=version), mock.patch.object(blank_source, 'equip') as equip:
                self.generator.reset_mock()
                binding = self.historical(legacy, version)
                before = json.dumps(binding, sort_keys=True)
                self.assertFalse(self.ask(preview=True, **binding)['requirements']['ready'])
                self.generator.assert_not_called()
                restored = self.ask(prepare=True, **binding)
                report = restored['starterBuild']
                self.assertEqual((report['method'], report['attempts']), ('legacy-' + legacy, len(expected)))
                self.assertGreaterEqual(report['seconds'], 0)
                self.assertEqual([c.kwargs.get('legacy') for c in self.generator.call_args_list], expected)
                paths = [c.args[2] for c in self.generator.call_args_list]
                self.assertEqual(len(set(paths)), len(expected))
                self.assertFalse(any(p.exists() for p in paths))
                entry = map_sources.library_entry(self.library, binding['source']['map'])
                self.assertEqual(entry['package'].read_bytes(), (self.root / 'original.upk').read_bytes())
                self.assertEqual(equip.call_count, int(version == 1))
                self.assertTrue(restored['requirements']['ready'])
                self.assertEqual(json.dumps(binding, sort_keys=True), before)
                self.generator.reset_mock()
                self.assertEqual(self.ask(prepare=True, **binding)['starterBuild']['method'], 'existing')
                self.generator.assert_not_called()
                sidecar = entry['folder'] / map_sources.MAP_FILE
                saved = sidecar.read_bytes()
                entry['package'].unlink()
                self.assertEqual(self.ask(prepare=True, **binding)['starterBuild']['attempts'], len(expected))
                self.assertEqual(sidecar.read_bytes(), saved)
                self.assertEqual(export.sha256(entry['package']), binding['source']['sha256'])

    def test_all_candidates_wrong_report_current_digest_and_keep_storage_empty(self):
        binding = self.historical('unknown')
        current = self.root / 'current.upk'
        pretend_package(self.game, binding['blankBase'], current)
        with self.assertRaises(projects.ProjectError) as caught:
            self.ask(prepare=True, **binding)
        self.assertEqual(caught.exception.extra['code'], 'blank-digest')
        self.assertEqual(caught.exception.extra['found'], export.sha256(current))
        self.assertEqual(self.generator.call_count, 3)
        self.exporter.assert_not_called()
        self.assertFalse(map_sources.library(self.library))
        self.assertFalse(list(self.library.rglob('*.upk')))

    def test_recovery_stops_on_input_change_or_failure_before_publication(self):
        binding = self.historical('standard')
        for reason in ('game', 'disk', 'check'):
            def fail(game, recipe, target, *, legacy=None):
                pretend_package(game, recipe, target, legacy=legacy)
                if legacy == 'compact':
                    if reason == 'game':
                        self.stock.write_bytes(b'changed')
                    elif reason == 'disk':
                        raise OSError('disk full')
                    else:
                        raise projects.ProjectError(409, 'Bad layout', code='blank-check')

            with self.subTest(reason=reason):
                self.stock.write_bytes(b'blank')
                self.generator.reset_mock()
                self.generator.side_effect = fail
                with self.assertRaises(projects.ProjectError) as caught:
                    self.ask(prepare=True, **binding)
                self.assertEqual(caught.exception.extra['code'],
                                 {'game': 'blank-input', 'disk': 'blank-prepare', 'check': 'blank-check'}[reason])
                self.assertEqual(self.generator.call_count, 2)
                self.assertFalse(list(self.library.rglob('*.upk')))
                self.exporter.assert_not_called()

    def test_parallel_recovery_publishes_once_and_refuses_a_conflicting_digest(self):
        binding = self.historical('standard')
        def restore(_):
            return new_map.ensure(self.game, self.library, self.cache, **binding)
        with ThreadPoolExecutor(max_workers=2) as pool:
            entries = list(pool.map(restore, range(2)))
        self.assertEqual(entries[0]['exportPath'], entries[1]['exportPath'])
        self.assertEqual(self.generator.call_count, 3)
        self.assertEqual(self.exporter.call_count, 1)
        before = entries[0]['package'].read_bytes()
        with self.assertRaises(projects.ProjectError) as caught:
            self.ask(prepare=True, **self.historical('compact'))
        self.assertEqual(caught.exception.extra['code'], 'blank-conflict')
        self.assertEqual(self.generator.call_count, 3)
        self.assertEqual(entries[0]['package'].read_bytes(), before)

    @unittest.skipUnless(hasattr(ntpath, '_getfinalpathname'), 'Windows path resolution')
    def test_lock_directory_created_during_the_first_location_check(self):
        recipe = self.ask(**self.options, preview=True)['blankBase']
        folder = map_sources.generated_folder(self.library) / new_map.source_name(recipe)
        resolve = ntpath._getfinalpathname

        def concurrent(path):
            try:
                return resolve(path)
            except OSError:
                # A second writer takes the guard while Windows is resolving the missing path.
                if Path(path) == folder and not folder.parent.exists():
                    folder.parent.mkdir(parents=True)
                raise

        with mock.patch.object(ntpath, '_getfinalpathname', concurrent):
            entry = new_map.ensure(self.game, self.library, self.cache, recipe)
        self.assertEqual(entry['folder'], folder)
        self.generator.assert_called_once()

    def test_a_new_parent_outside_the_library_still_blocks_preparation(self):
        recipe = self.ask(**self.options, preview=True)['blankBase']
        folder = map_sources.generated_folder(self.library) / new_map.source_name(recipe)
        resolve = Path.resolve

        def redirected(path):
            if path == folder:
                folder.parent.mkdir(parents=True, exist_ok=True)
                return self.root / 'elsewhere' / folder.name
            return resolve(path)

        with mock.patch.object(Path, 'resolve', redirected), self.assertRaisesRegex(projects.ProjectError, 'conflicts'):
            new_map.ensure(self.game, self.library, self.cache, recipe)
        self.generator.assert_not_called()

    def test_two_creators_cannot_take_the_same_previewed_name(self):
        barrier = threading.Barrier(2)
        original = new_map.ensure

        def simultaneous(*args):
            barrier.wait(timeout=10)  # both requests have already checked the same proposed name
            return original(*args)

        def save(_):
            try:
                return self.make(expectedOutput='Pier')['output']['shipAs']
            except projects.ProjectError as error:
                return error.status

        with mock.patch.object(new_map, 'ensure', simultaneous), ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(save, range(2))), ['Pier', 409])
        self.assertEqual(len(self.store.list()), 1)
        self.assertEqual(self.generator.call_count, 1)

    def test_interrupted_creation_never_publishes_a_partial_package_or_project(self):
        self.generator.side_effect = OSError('no space')
        with self.assertRaisesRegex(projects.ProjectError, 'no space'):
            self.make()
        self.assertFalse(map_sources.library(self.library))
        self.assertFalse(self.store.list())
        self.generator.side_effect = pretend_package
        self.exporter.side_effect = OSError('out of space')
        with self.assertRaisesRegex(projects.ProjectError, 'out of space'):
            self.make()
        self.assertFalse(self.store.list())
        self.exporter.side_effect = pretend_export
        self.assertTrue(self.make()['requirements']['ready'])
        self.assertEqual(self.generator.call_count, 2)


class InstalledSource(PatchChecks, unittest.TestCase):
    def test_real_rectangular_starter_builds_and_reopens_in_disposable_stores(self):
        self.check_layout([45, 54, 12], 30)

    def test_uneven_edges_and_partial_storey(self):
        self.check_layout([47, 53, 14], 36)

    def test_smallest_rotated_landing_after_cropping_the_stock_map(self):
        self.check_layout([8, 5, 3], 1)

    def check_layout(self, grid, planes):
        game, _ = settings.game_install(settings.load_settings())
        if (not game or settings.game_kind(game) not in ('lwr', 'ew')
                or not all((settings.game_cooked(game) / (name + '.upk')).is_file() for name in new_map.INPUTS)):
            self.skipTest('The stock blank map and Bar are needed for the package readback.')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = projects.ProjectStore(root / 'projects')
            library = root / 'library'
            store.names = outputnames.Service(store, root / 'builds', lambda: [(game, 'game')], imported=library)
            live = SimpleNamespace(catalogue=dict(defaultMap=None, maps={}),
                                   exports=SimpleNamespace(cache=root / 'cache'),
                                   player=SimpleNamespace(settings=dict(game=game), lock=threading.Lock()))
            imports = map_import.Imports(live, library, store)
            doc = new_map.handle(imports, dict(name='New Map Test', grid=grid, preview=False))['project']
            self.assert_patch(doc)
            name = doc['source']['map']
            item, scene = catalogue.read_scene(live.catalogue['maps'][name]['root'])
            self.assertEqual(item['sha256'], doc['source']['sha256'])
            self.assertEqual(scene['tileGrid']['dimensions'], grid)
            self.assertEqual([m['kind'] for m in scene['missions']], ['Abduction'])
            self.assertEqual(len(scene['objects']), planes + 4)  # level volume, frame and both sky domes
            self.assertEqual(sum(bool(o.get('environment') and not o.get('hidden') and
                                      scene['meshes'][o['mesh']]['name'] == 'Skybox.Meshes.SkyDome')
                                 for o in scene['objects']), 2)
            self.assertEqual(len(scene['landings'][0]['actors']), 10)
            self.assertEqual(scene['intro']['stream'], export.INTRO)
            self.assertEqual(len(scene['intro']['places']), 1)
            self.assertEqual(len(doc['landingZones']), 1)
            self.assertEqual(map_sources.records_of(game, library, name), [new_map.record(game, doc['blankBase'])])
            with mock.patch.object(blank_source, 'generate', side_effect=AssertionError('unexpected rebuild')):
                restored = new_map.handle(imports, dict(restore=doc['id']))
            self.assertTrue(restored['requirements']['ready'])
            self.assertEqual(store.load(doc['id']), doc)
