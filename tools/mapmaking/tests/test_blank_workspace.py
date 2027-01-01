"""New map command results, plus real creation, workspace variants and handoff on two isolated test ports.

Run through tools/run_tests.py mapmaking --pre-release -k test_blank_workspace. Both ends
are disposable workspaces. No user project, installation or campaign receives anything.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import mapmaking_fixtures as fx
import spine_fixtures as sf
import game_scene
import map_ownership
import map_runs
import map_sources
import projects
import settings
import workspace
import workspace_server


def inventory(folder):
    return {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in folder.rglob('*') if path.is_file()}


class BlankCommand(fx.Computer):
    def test_prepare_reports_the_exact_recovery_and_keeps_digest_conflicts_structured(self):
        import blank_maps
        from editor_client import EditorError
        ws = self.workspace()
        doc = sf.project_document('starter', blankBase={'version': 2})
        folder = map_runs.MapFolder(ws, 'pier')
        folder.write_record(id=doc['id'])
        args = ('prepare', '--blank', 'pier', '--no-library', '--workspace', ws.root)
        generation = dict(method='legacy-compact', attempts=2, seconds=21.5)
        with mock.patch.object(map_ownership, 'saved_file', return_value=(doc, None, None)), \
                mock.patch.object(workspace_server, 'session') as session:
            client = session.return_value.__enter__.return_value
            client.post.return_value = dict(map=doc['source']['map'], source=doc['source'],
                                            requirements=dict(ready=True), starterBuild=generation)
            code, restored, err = sf.run_main(*args)
            self.assertEqual(code, 0, (restored, err))
            client.post.assert_called_once_with(blank_maps.ROUTE, dict(restore='starter'), timeout=600)
            self.assertEqual(restored['data']['starterBuild'], generation)
            self.assertIn('blank-historical', [f['code'] for f in restored['findings']])
            client.post.side_effect = EditorError(409, 'Mismatched package', dict(code='blank-digest', found='e' * 64))
            code, failed, err = sf.run_main(*args)
            self.assertEqual(code, 3, (failed, err))
            self.assertEqual(failed['data']['code'], 'blank-digest')
            self.assertEqual(failed['data']['found'], 'e' * 64)
            self.assertEqual(failed['data']['expected'], doc['source']['sha256'])
            self.assertIn('map.json', failed['next'])

    def test_help_describes_the_starter_and_landing_choices(self):
        import io
        import mapmaker
        parser = mapmaker.parser()
        self.assertIn('Start an independent Abduction map', parser.format_help())
        with mock.patch('sys.stdout', new_callable=io.StringIO) as out, self.assertRaises(SystemExit) as shown:
            parser.parse_args(['blank', '--help'])
        self.assertEqual(shown.exception.code, 0)
        self.assertIn('Skyranger or Rope', out.getvalue())
        self.assertIn('5 to 256 tiles', ' '.join(out.getvalue().split()))
        self.assertIn('144,480 cells', ' '.join(out.getvalue().split()))
        self.assertIn('blue fog of war', ' '.join(out.getvalue().split()))
        self.assertIn('added:starter-ground', out.getvalue())
        self.assertNotIn('experimental', out.getvalue().lower())
        self.assertIn('generates mission names automatically', out.getvalue())
        self.assertNotIn('title', out.getvalue().lower())

    def test_preview_and_interrupted_create_give_current_landing_guidance_as_a_note(self):
        ws = self.workspace()
        for name in ('CB2_MP_Blank', 'URB_Bar'):
            (settings.game_cooked(self.game) / (name + '.upk')).write_bytes(name.encode('ascii'))
        (self.game / 'XEW/XComGame/Config/DefaultMaps.ini').write_bytes(
            b'Maps=(MapFamily="CB2_MP_Blank", Name="CB2_MP_Blank", DisplayName="CB2_MP_Blank", '
            b'MissionType=eMission_MPDeathmatch, bInRotation=False, TimeOfDay=eMissionTime_Day, '
            b'ShipType=eShip_None, CouncilType=eFCMType_None, NewMap=True)')
        args = ('blank', 'Jetty', '--key', 'jetty', '--workspace', ws.root)
        code, preview, err = sf.run_main(*args, '--preview')
        self.assertEqual(code, 0, (preview, err))
        self.assertEqual(preview['data']['mapIdentity'], dict(mode='independent'))
        self.assertEqual(preview['data']['identityPreview']['rows'][0]['display'],
                         preview['data']['output']['shipAs'] + ' (Abduction) |0')
        code, legacy, err = sf.run_main(*args, '--title', 'Pier 7', '--preview')
        self.assertEqual(code, 0, (legacy, err))
        self.assertEqual(legacy['data']['mapIdentity'], dict(mode='independent', title='Pier 7'))
        self.assertIn('(Pier 7, Abduction)', legacy['data']['identityPreview']['rows'][0]['display'])
        code, tall, err = sf.run_main(*args, '--size', '47', '53', '21', '--preview')
        self.assertEqual(code, 0, (tall, err))
        self.assertEqual(tall['data']['grid'], [47, 53, 21])
        self.assertTrue(any(f['code'] == 'blank-grid' and 'crash' in f['message'] for f in tall['findings']))
        code, wide, err = sf.run_main('blank', 'Trial', '--size', '128', '128', '9', '--preview', '--workspace', ws.root)
        self.assertEqual(code, 0, (wide, err))
        self.assertEqual(wide['data']['grid'], [128, 128, 9])
        warning, = [f for f in wide['findings'] if f['code'] == 'blank-grid']
        self.assertIn('128 × 128 × 9', warning['message'])
        plan = preview['data']
        request = dict(name='Jetty', grid=plan['grid'], ground='flat', mission='Abduction')
        journal = ws.maps / 'jetty' / 'blank.json'
        map_runs.write_json(journal, dict(request=request, id='jetty', plan=dict(plan, note='Experimental.')))
        code, conflict, err = sf.run_main(*args, '--preview')
        self.assertEqual((code, conflict['data']['code']), (3, 'blank-pending'), err)
        saved = dict(id='jetty', revision=1, name='Jetty', blankBase=plan['blankBase'], output=plan['output'],
                     mapIdentity=plan['mapIdentity'], source=dict(plan['source'], sha256='a' * 64))
        with mock.patch.object(workspace_server, 'session') as session:
            client = session.return_value.__enter__.return_value
            client.project_or_none.return_value = saved
            client.post.return_value = dict(requirements=dict(ready=True, sha256=saved['source']['sha256']))
            code, resumed, err = sf.run_main(*args)
        self.assertEqual(code, 0, (resumed, err))
        self.assertFalse(journal.exists())
        for answer in (preview, resumed):
            note = answer['data']['note']
            self.assertIn('Skyranger or Rope', note)
            self.assertNotIn('experimental', note.lower())
            self.assertNotIn('warning', answer['counts'])
            self.assertIn(dict(level='note', code='blank-status', message=note), answer['findings'])


@unittest.skipUnless(os.environ.get('XCOM_PRE_RELEASE_TESTS'), 'New map on real packages, run with --pre-release')
class NewMap(unittest.TestCase):
    def setUp(self):
        game, why = settings.game_install(settings.load_settings())
        if not game or settings.game_kind(game) not in ('lwr', 'ew'):
            self.skipTest('requires Enemy Within or Long War Rebalance (%s)' % why)
        for name in ('CB2_MP_Blank', 'URB_Bar'):
            if not (settings.game_cooked(game) / (name + '.upk')).is_file():
                self.skipTest('requires the blank stage and Bar on the selected install')
        if not fx.VENDOR.is_file() or workspace_server.port_taken(8794):
            self.skipTest('requires installed viewer files and test port 8794')
        tmp = tempfile.TemporaryDirectory(prefix='blank-workspace-')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.ws = self.fresh('source')

    def fresh(self, name):
        workspace.init(self.home / name)
        ws = workspace.Workspace(self.home / name)
        self.addCleanup(workspace_server.stop, ws, wait=600)
        return ws

    def command(self, *args, code=0):
        got, result, err = sf.run_main(*args, '--workspace', self.ws.root)
        self.assertEqual(got, code, '%s\n%s\n%s' % (args, str(result)[:1700], err[-1200:]))
        return result.get('data', {})

    def legacy_start(self, key):
        """A revision-1 starter saved before the editable patch, on the same real source."""
        folder = map_runs.map_of(self.ws, key)
        saved = dict(folder.base(), added=[], overrides=[], nextSerial=1)
        path = projects.ProjectStore(self.ws.projects).path(saved['id'])
        map_runs.write_json(path, saved)
        map_runs.write_json(folder.base_file, saved)
        return folder

    def test_prepare_old_starter_reproduces_exact_local_package_and_keeps_playable_boundary(self):
        import blank_source
        import new_map
        game, _ = settings.game_install(self.ws.settings())
        # The source was made with pre-boundary settings. Keep just its recipe and digest in the workspace.
        recipe = dict(version=2, grid=[26, 34, 8], game=settings.game_kind(game), ground='flat',
                      mission='Abduction', inputs=new_map._inputs(game))
        original = self.home / 'original.upk'
        blank_source.generate(game, recipe, original, legacy='standard')
        source = new_map._source(new_map.source_name(recipe), hashlib.sha256(original.read_bytes()).hexdigest())
        pid = 'ee818341-319b-4877-869f-a523ced493aa'
        doc = sf.project_document(pid, name='Earlier starter', source=source, blankBase=recipe,
                                  mapIdentity=dict(mode='independent'), missions=[dict(record=0)])
        doc.pop('cleared')
        doc.pop('landingZones')
        store = projects.ProjectStore(self.ws.projects)
        store.save(pid, doc, 0)
        before = store.path(pid).read_bytes()
        map_runs.MapFolder(self.ws, 'early').write_record(id=pid, name=doc['name'], map=source['map'],
                                                         sha256=source['sha256'], output=doc['output'])
        workspace_server.start(self.ws, ports=[8794])
        self.assertFalse(self.command('needs', 'early')['settled'])
        self.assertIsNone(map_sources.library_entry(self.ws.imported, source['map']))
        args = ('prepare', '--blank', 'early', '--no-library')
        got = self.command(*args)
        self.assertEqual(got['starterBuild']['method'], 'legacy-standard')
        self.assertEqual(got['starterBuild']['attempts'], 3)
        self.assertTrue(self.command('needs', 'early')['settled'])
        self.assertEqual(self.command(*args)['starterBuild']['method'], 'existing')
        self.assertEqual(store.path(pid).read_bytes(), before)
        entry = map_sources.library_entry(self.ws.imported, source['map'])
        self.assertEqual(entry['package'].read_bytes(), original.read_bytes())
        self.command('compile', 'early')
        self.command('build', 'early', '--quick')
        report = self.command('check', 'build', 'early', '--only', 'start')
        self.assertEqual(report['coverage']['start']['cutOff'], 0)
        border = report['coverage']['tiles']['border']
        self.assertEqual(border, dict(perLayer=116, keptByLayer=[116] * 8, queued=0, interior=0))

    def test_new_map_adds_only_the_selected_sound_and_can_return_to_silence(self):
        import background_sound
        from package import Package
        game, _ = settings.game_install(settings.load_settings())
        if not (settings.game_cooked(game) / 'CLrgScout_DeepWoods.upk').is_file():
            self.skipTest('requires the Forest sound donor')
        workspace_server.start(self.ws, ports=[8794])
        self.command('blank', 'Forest Run', '--key', 'woods', '--size', '26', '34', '8')
        folder = map_runs.map_of(self.ws, 'woods')
        original = folder.base()['source']
        self.assertIsNone(self.command('settings', 'show', 'woods')['sound']['cue'])
        picked = self.command('settings', 'sound', 'woods', 'Forest', '--volume', '60')
        cue = 'SoundAmbience-NorthAmerica.ForestAmbienceCue'
        self.assertEqual(picked['record'], dict(cue=cue, volume=0.6))
        self.assertEqual(folder.base()['backgroundSound'], picked['record'])
        self.assertEqual(self.command('settings', 'show', 'woods')['sound']['cue'], cue)

        def package():
            self.command('compile', 'woods')
            name = self.command('build', 'woods', '--quick')['variant']
            return Package(self.ws.builds / name / settings.COOKED / (name + '.upk'))

        built = package()
        seq, event, action, sound = background_sound.starter_pair(built)
        self.assertEqual(built.refs(built.own(seq, 'SequenceObjects')), [event, action])
        original_sound = built.by_name[cue]
        self.assertNotEqual(sound, original_sound)
        self.assertEqual(built.exports[sound - 1]['outer'], action)
        self.assertEqual(built.own(original_sound, 'VolumeMultiplier'), 1.75)
        self.assertAlmostEqual(built.own(sound, 'VolumeMultiplier'), 1.75 * 0.6, places=5)
        self.assertEqual(built.own(sound, 'FirstNode'), built.own(original_sound, 'FirstNode'))
        self.assertEqual(background_sound.waves(built, sound), ['SoundAmbience-NorthAmerica.ForestAmbience'])
        self.assertEqual(background_sound.background_sound(built)['volume'], 0.6)
        self.command('settings', 'sound', 'woods', '--none')
        self.assertNotIn('backgroundSound', folder.base())
        self.assertEqual(folder.base()['source'], original)
        silent = package()
        self.assertIsNone(background_sound.background_sound(silent))
        self.assertFalse(silent.refs(silent.own(seq, 'SequenceObjects')))

    def test_new_map_fog_survives_generation_and_is_editable(self):
        workspace_server.start(self.ws, ports=[8794])
        self.command('blank', 'Harbour', '--key', 'dock', '--size', '16', '16', '8')
        folder = map_runs.map_of(self.ws, 'dock')
        def colours():
            members = self.command('settings', 'show', 'dock')['atmosphere']['members']
            return {m['member']: m['value'] for m in members}
        expected = {'postProcess.XComFogOfWarColor': [0.054902, 0.070588, 0.121569, 1.0]}
        self.assertEqual(colours(), expected)
        folder.generator.write_text("def generate(ctx):\n    ctx.doc.colour(Scene_Desaturation=0.1)\n",
                                    encoding='utf-8', newline='\n')
        self.command('generate', 'dock')
        self.assertEqual(colours(), {**expected, 'postProcess.Scene_Desaturation': 0.1})
        folder.generator.write_text("def generate(ctx):\n    ctx.doc.colour(XComFogOfWarColor=None)\n",
                                    encoding='utf-8', newline='\n')
        self.command('generate', 'dock')
        self.assertNotIn('postProcess.XComFogOfWarColor', colours())

    def test_legacy_starter_stores_mutual_steps_before_the_rebuild(self):
        workspace_server.start(self.ws, ports=[8794])
        self.command('blank', 'Plain', '--key', 'plain', '--size', '45', '54', '12')
        self.legacy_start('plain')
        self.command('compile', 'plain')
        name = self.command('build', 'plain', '--quick')['variant']
        start = self.command('check', 'build', 'plain', '--only', 'start')['coverage']['start']
        self.assertEqual((start['cutOff'], start['reachedStored']), (0, 45 * 54))
        if map_runs.map_of(self.ws, 'plain').base()['blankBase']['game'] == 'lwr':
            import gen_mesh
            import starter_surface
            from package import Package
            self.assertEqual(start['storedLinks'], 18556 + 214)
            self.assertEqual(self.command('inspect', 'plain')['starterGround']['target'], 'starter:ground')
            self.assertFalse(self.command('paint', 'inspect', 'plain', 'starter:ground')['assigned'])
            built = self.ws.builds / name
            charts = json.loads((built / 'manifest.json').read_bytes())['starterCharts']
            self.assertEqual(charts['blocks'], 30)
            self.assertTrue(any('quickBias' in row for row in charts['placements']))
            package = Package(built / settings.COOKED / (name + '.upk'))
            original = gen_mesh.read(package, package.by_name[starter_surface.PLANE])
            drawn = gen_mesh.read(package, package.by_name['XComStarterGeo.Starter_Grass'])
            for field in ('bodySetup', 'kdop', 'bounds'):
                self.assertEqual(original[field], drawn[field])
            old, new = original['lods'][0], drawn['lods'][0]
            self.assertEqual(old, dict(new, vertices=old['vertices']))
            for i, (a, b) in enumerate(zip(old['vertices'], new['vertices'])):
                self.assertEqual(a[:2], b[:2])
                self.assertEqual(a[2][0], b[2][0])
                self.assertEqual(a != b, 4 <= i <= 7)

    def test_legacy_ground_replacement_keeps_startup_routes(self):
        workspace_server.start(self.ws, ports=[8794])
        self.command('blank', 'Field', '--key', 'field', '--size', '26', '34', '8')
        folder = self.legacy_start('field')
        for top in (0, 1):
            with self.subTest(top=top):
                folder.generator.write_text(
                    "def generate(ctx):\n"
                    "    d = ctx.doc\n"
                    f"    top = {top}\n"
                    "    if top == 0:\n"
                    "        plates = [a for a, o in d.scene.by.items() if d.scene.mesh(o) == 'CFloor_864']\n"
                    "        assert len(plates) == 12\n"
                    "        for a in plates:\n"
                    "            d.delete_base(a)\n"
                    "    look = ctx.sources.look('ground', 'Ground Farm Outskirts Dirt')\n"
                    "    d.ground(look, 'patch', d.x(-1), d.y(-1), 0, 28*96, 36*96, z0=top-6, z1=top)\n",
                    encoding='utf-8', newline='\n')
                self.command('generate', 'field')
                self.command('build', 'field', '--quick')
                start = self.command('check', 'build', 'field', '--only', 'start')['coverage']['start']
                # On the uninterrupted flat patch, every tile has a step to each neighbour.
                self.assertEqual(start['storedLinks'], 2*25*34 + 2*26*33 + 4*25*33, start)
                self.assertEqual(start['differ'], 0, start)
                self.assertEqual(start['reachedStored'], 26 * 34, start)
                self.assertEqual(start['cutOff'], 0, start)
                self.assertEqual((start['goneActors'], start['noFloor']), (0, 0), start)
                if top == 0:
                    self.assertNotIn('starterGround', self.command('inspect', 'field'))

    def test_editable_starter_builds_walkable_ground_and_survives_generation(self):
        workspace_server.start(self.ws, ports=[8794])
        made = self.command('blank', 'Meadow', '--key', 'meadow', '--size', '26', '34', '8')
        folder = map_runs.map_of(self.ws, 'meadow')
        base = folder.base()
        scene = game_scene.scene_of(self.ws, base)
        patch, = base['added']
        target = 'added:starter-ground'
        self.assertEqual(made['starterGround'], dict(target=target, actor=patch['actor']))
        self.assertEqual(self.command('inspect', 'meadow')['starterGround'], made['starterGround'])
        self.assertEqual({game_scene.short(r['target']['actor']) for r in base['overrides'] if r['deleted']},
                         {a for a, o in scene.by.items() if scene.mesh(o).endswith('CFloor_864')})
        shape = patch['generated']['ground']
        self.assertEqual((shape['x0'], shape['y0'], shape['x1'], shape['y1'], shape['z0'], shape['z1']),
                         (0, 0, 26 * 96, 34 * 96, -6, 0))
        self.assertTrue(shape['plain'])
        self.assertNotIn('look', shape)
        paint = self.command('paint', 'inspect', 'meadow', target)
        self.assertIn('patch-local', paint['frame'])
        self.assertEqual(paint['bounds'], [0, 0, 26 * 96, 34 * 96])
        self.command('build', 'meadow', '--quick')
        start = self.command('check', 'build', 'meadow', '--only', 'start')['coverage']['start']
        self.assertEqual((start['differ'], start['cutOff'], start['reachedStored']), (0, 0, 26 * 34))

        folder.generator.write_text(
            "def generate(ctx):\n"
            "    d = ctx.doc\n"
            "    d.paint(d.starter_ground(), dict(op='paint', paths=[[[96, 96]]],\n"
            "        source={'game': 'TexLibrary_Floor.Materials.FloorWood_ADark'}))\n"
            "    d.set('stage', {'grid': [27, 35, 8]})\n", encoding='utf-8', newline='\n')
        self.command('generate', 'meadow')
        client = workspace_server.client_of(self.ws)
        saved = client.project(base['id'])
        updated, = saved['added']
        self.assertEqual((updated['id'], updated['actor']), (patch['id'], patch['actor']))
        self.assertFalse(saved['stage']['ground'])
        self.assertEqual(saved['overrides'], base['overrides'])
        painted = self.command('paint', 'inspect', 'meadow', target)
        self.assertEqual(painted['bounds'], paint['bounds'])
        self.assertEqual(painted['cost']['strokes'], 1)
        self.assertEqual(folder.base(), base)

        folder.generator.write_text(
            "def generate(ctx):\n"
            "    d = ctx.doc\n"
            "    assert d.starter_ground(remove=True)\n"
            "    assert d.starter_ground() is None\n"
            "    look = ctx.sources.look('ground', 'Ground Farm Outskirts Dirt')\n"
            "    d.ground(look, 'patch', d.x(0), d.y(0), 0, 26*96, 34*96, z0=-6, z1=0)\n",
            encoding='utf-8', newline='\n')
        self.command('generate', 'meadow')
        replaced, = client.project(base['id'])['added']
        self.assertNotEqual((replaced['id'], replaced['actor']), (patch['id'], patch['actor']))
        self.assertNotIn('starterGround', self.command('inspect', 'meadow'))

    def test_patch_can_assign_a_look_and_size_the_plain_starter(self):
        import library
        game, _ = settings.game_install(settings.load_settings())
        # Match a prepared workspace with the one donor this test uses.
        library.scan(game, self.ws.cache, only=['LAbductor_FarmOutskirts'], imported=self.ws.imported)
        workspace_server.start(self.ws, ports=[8794])
        made = self.command('blank', 'Meadow', '--key', 'meadow', '--size', '26', '34', '8')
        target = made['starterGround']['target']
        inspected = self.command('inspect', 'meadow', '--target', target)
        copy = inspected['copy']
        edits = self.ws.root / 'choose-look.json'
        stroke = dict(op='paint', paths=[[[96, 96]]], source={'game': 'TexLibrary_Floor.Materials.FloorWood_ADark'})
        changes = [dict(op='paint', target=target, stroke=stroke),
                   dict(op='paint', target=target, stroke=dict(op='reset')),
                   dict(op='made', target=target, set=dict(look='Ground Farm Outskirts Dirt', x1=27 * 96, y1=35 * 96))]
        map_runs.write_json(edits, dict(format='mapmaker-changes', version=1, operation='change-floor', snap='off',
                                        project=copy['project'], copy=dict(sha256=copy['sha256'], revision=copy['revision']),
                                        changes=changes))
        result = self.command('patch', 'apply', 'meadow', edits)
        self.assertEqual([p['cost']['strokes'] for p in result['paint']], [1, 0])
        client = workspace_server.client_of(self.ws)
        saved, = client.project(made['id'])['added']
        self.assertEqual(saved['id'], 'starter-ground')
        self.assertEqual(saved['from']['package'], 'LAbductor_FarmOutskirts')
        ground = saved['generated']['ground']
        self.assertNotIn('plain', ground)
        self.assertEqual(ground['look']['material'], 'GroundForest.Materials.GroundFarmOutskirts_Dirt')
        self.assertEqual((ground['x1'], ground['y1'], ground['z0'], ground['z1']), (27 * 96, 35 * 96, -6, 0))

    def test_two_scratch_editors(self):
        if workspace_server.port_taken(8795):
            self.skipTest('requires a second test port, 8795')
        args = ('blank', 'Jetty Park', '--key', 'jetty', '--title', 'Pier 7', '--size', '47', '53', '14')
        before = inventory(self.ws.root)
        self.command('blank', 'Small', '--size', '7', '7', '12', '--preview', code=2)
        plan = self.command(*args, '--preview')
        self.assertEqual(plan['grid'], [47, 53, 14])
        self.assertEqual(inventory(self.ws.root), before)
        workspace_server.start(self.ws, ports=[8794])
        client = workspace_server.client_of(self.ws)
        with mock.patch.object(map_runs.MapFolder, 'write_record', side_effect=OSError('interrupted')):
            self.assertEqual(self.command(*args, code=1)['code'], 'blank-pending')
        journal = self.ws.maps / 'jetty' / 'blank.json'
        pending = map_runs.read_json(journal)
        self.assertEqual(self.command('blank', 'Different', '--key', 'jetty', code=3)['code'], 'blank-pending')
        made = self.command(*args)
        self.assertEqual(made['id'], pending['id'])
        self.assertFalse(journal.exists())
        self.assertEqual(made['map'], plan['map'])
        self.assertFalse(self.command('maps', plan['map'])['maps'])
        self.assertTrue(made['requirements']['ready'])
        self.assertTrue(self.command('needs', 'jetty')['settled'])
        self.assertEqual(self.command(*args, code=3)['code'], 'key-taken')
        doc = client.project(made['id'])
        self.assertEqual(len(doc['landingZones']), 1)
        self.assertTrue(doc['landingZones'][0]['ew'])
        preview = self.command('settings', 'show', 'jetty')['identity']
        self.assertEqual(preview, client.post('/projects/map-identity', dict(document=doc)))
        self.assertEqual(preview['family'], doc['output']['shipAs'])
        self.assertEqual([r['kind'] for r in preview['rows']], ['Abduction'])
        self.assertEqual(preview['rows'][0]['streams'], ['CIN_DropshipIntros'])
        self.command('settings', 'identity', 'jetty', '--variant', code=2)
        self.assertEqual(client.project(doc['id']), doc)
        lwr = doc['blankBase']['game'] == 'lwr'
        if lwr:
            self.command('settings', 'identity', 'jetty', '--loadout-area', 'railway')
        self.command('settings', 'identity', 'jetty', '--independent', '--title', 'Pier 8')
        project = client.project(doc['id'])
        folder = map_runs.map_of(self.ws, 'jetty')
        self.assertEqual(folder.base()['mapIdentity'], project['mapIdentity'])
        self.assertEqual(self.command('inspect', 'jetty')['identity']['family'], project['output']['shipAs'])
        self.command('compile', 'jetty')
        built = self.command('build', 'jetty', '--quick')
        self.assertEqual(built['mapIdentity'], project['mapIdentity'])
        if lwr:
            self.assertEqual(built['loadoutArea'], 8)
            self.assertTrue(built['identity']['rows'][0]['display'].endswith('|8'))
        self.assertEqual(built['identity']['family'], project['output']['shipAs'])
        self.assertEqual(built['identity']['rows'][0]['streams'], ['CIN_DropshipIntros_' + project['output']['shipAs']])
        folder.generator.write_text(
            "def generate(ctx):\n"
            "    ctx.doc.set('stage', {'grid': [39, 49, 11]})\n"
            "    ctx.doc.set('missions', [{'record': 0}, {'kind': 'TerrorSite'}])\n",
            encoding='utf-8', newline='\n')
        self.command('generate', 'jetty', '--into', 'sister')
        sister = self.command('build', 'sister', '--quick')
        self.assertEqual([row['kind'] for row in sister['identity']['rows']], ['Abduction', 'TerrorSite'])
        if lwr:
            self.assertTrue(all(row['display'].endswith('|8') for row in sister['identity']['rows']))
        edited = client.project(map_runs.map_of(self.ws, 'sister').record()['id'])
        self.assertEqual(edited['stage']['grid'], [39, 49, 11])
        self.assertEqual(edited['blankBase']['grid'], [47, 53, 14])
        self.assertEqual(edited['added'], project['added'])
        # Tile counts alone can hide a level volume that stops short of the far edges.
        import scene_metadata
        from package import Package
        name = edited['output']['shipAs']
        grid = scene_metadata.game_grid(Package(self.ws.builds / name / settings.COOKED / (name + '.upk')))
        self.assertEqual(grid['dimensions'], edited['stage']['grid'])
        self.assertEqual(grid['notes'], [])
        self.assertNotIn('cleared', edited)
        self.command('variant', 'jetty', 'seawall')
        for key in ('sister', 'seawall'):
            copy = client.project(map_runs.map_of(self.ws, key).record()['id'])
            self.assertEqual(copy['mapIdentity'], project['mapIdentity'])
            self.assertEqual(copy['blankBase'], project['blankBase'])
            self.assertNotEqual(copy['output'], project['output'])
        self.transfer(project)

    def transfer(self, project):
        # Only a confirmed proposal can create a package on the receiving test server.
        dest = self.fresh('other')
        workspace_server.start(dest, ports=[8795])
        editor = workspace_server.client_of(dest)
        name = project['source']['map']
        send = ('publish', 'jetty', '--editor', editor.base)
        proposal = self.command(*send)
        self.assertEqual(proposal['identity']['family'], project['output']['shipAs'])
        self.assertFalse(proposal['blankRequirements']['ready'])
        self.command(*send, '--apply', '--proposal', 'wrong', code=3)
        self.assertIsNone(map_sources.library_entry(dest.imported, name))
        self.assertIsNone(editor.project_or_none(project['id']))
        self.command(*send, '--apply', '--proposal', proposal['proposal'])
        saved = editor.project(project['id'])
        self.assertEqual(saved['blankBase'], project['blankBase'])
        self.assertEqual(saved['added'], project['added'])
        self.assertEqual(saved['overrides'], project['overrides'])
        self.assertEqual(saved.get('loadoutArea'), project.get('loadoutArea'))
        self.assertEqual(game_scene.scene_of(dest, saved).sha256, project['source']['sha256'])
        # A cold agent workspace rebuilds the source from the original recipe after fetch.
        workspace_server.stop(self.ws, wait=600)
        self.ws = self.fresh('cold')
        workspace_server.start(self.ws, ports=[8794])
        got = self.command('fetch', saved['id'], '--key', 'copy', '--editor', editor.base)
        base = got['needs'][0]
        self.assertEqual((base['origin'], base['state']), ('generated', 'missing'))
        self.assertEqual(base['next'], 'mapmaker prepare --blank copy --no-library')
        self.assertIsNone(map_sources.library_entry(self.ws.imported, name))
        self.command('prepare', '--blank', 'copy', '--no-library')
        self.assertTrue(self.command('needs', 'copy')['settled'])
        self.assertEqual(self.command('inspect', 'copy')['starterGround']['target'], 'added:starter-ground')
        result = self.command('settings', 'identity', 'copy', '--independent', '--title', 'Pier 9')
        self.assertEqual((result['owner'], result['keptInBase']), ('user', []))
        send = ('put', 'copy', '--editor', editor.base)
        answer = self.command(*send)
        self.assertEqual(editor.project(project['id']), saved)
        self.command(*send, '--proposal', answer['proposal'], '--apply')
        self.assertEqual(editor.project(saved['id'])['mapIdentity']['title'], 'Pier 9')
        self.assertEqual(editor.project(saved['id']).get('loadoutArea'), project.get('loadoutArea'))

    def test_upgrade_keeps_the_generator_base_separate(self):
        if workspace_server.port_taken(8795):
            self.skipTest('requires a second test port, 8795')
        import page_runner
        if not page_runner.probe()['ok']:
            self.skipTest('needs a headless browser for the page migration')
        workspace_server.start(self.ws, ports=[8794])
        source = 'CB2_MP_Blank'
        result = self.command('new', source, 'Before', '--key', 'before', '--keep-layout')
        folder = map_runs.map_of(self.ws, 'before')
        old = dict(folder.base(), schemaVersion=20)
        map_runs.write_json(folder.base_file, old)
        # Simulate a later generated save with one removal. The starter must never acquire it.
        path = projects.ProjectStore(self.ws.projects).path(result['id'])
        target = dict(package=source, level='base', actor='TheWorld.PersistentLevel.XComDecoFracLevelActor_0')
        map_runs.write_json(path, dict(old, overrides=[dict(target=target, deleted=True)], revision=2))
        folder.write_record(generated=dict(sha256=map_runs.sha256(path.read_bytes()), revision=2))
        # The temporary starter's server uses the other test port.
        start = workspace_server._start
        with mock.patch.object(workspace_server, '_start', lambda ws, **kw: start(ws, ports=[8795], **kw)):
            self.command('upgrade', 'before')
        document, _, digest = map_ownership.saved_file(self.ws, result['id'])
        self.assertEqual(document['schemaVersion'], projects.SCHEMA_VERSION)
        self.assertEqual(document['overrides'], [dict(target=target, deleted=True)])
        self.assertTrue(map_ownership.saved_state(folder, map_ownership.classify(folder), document, digest))
        self.assertEqual(folder.base()['schemaVersion'], projects.SCHEMA_VERSION)
        self.assertEqual(folder.base()['overrides'], [])
        self.command('settings', 'identity', 'before', '--independent', '--title', 'Harbor')
        self.assertEqual(folder.base()['mapIdentity'], dict(mode='independent', title='Harbor'))
