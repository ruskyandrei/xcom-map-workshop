"""A real edited level through Quick Build, import, an edit, baked Build and another import.

Run with python -B tools/run_tests.py mapmaking --pre-release -k test_import_roundtrip.
It needs the configured game and a headless browser. The workspace, projects, older exports,
imports and builds live under one temporary folder. No installation or game launch.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
import uuid

import mapmaking_fixtures as fx
import spine_fixtures as sf
import catalogue
import game_scene
import map_runs
import map_sources
import mapsini
import page_runner
import page_steps
import projects
import settings
import workspace
import workspace_server

BAR = 'URB_Bar'
LEVEL = 'TheWorld.PersistentLevel.'
REMOVED = LEVEL + 'XComLevelActor_108'
MOVED = LEVEL + 'XComLevelActor_149'
LIGHT = LEVEL + 'PointLight_0'
BUILDING = LEVEL + 'XComBuildingVolume_0'


def target(actor, package=BAR):
    return dict(package=package, level='base', actor=actor)


def shifted(obj, dx):
    x, y, z = obj['location']
    return [x + dx, y, z]


def copy_of(obj, serial):
    return {'id': str(uuid.uuid4()), 'actor': obj['actor'] + '_copy' + str(serial), 'from': target(obj['actor']),
            'components': [obj['component']], 'location': shifted(obj, 96), 'rotation': obj['rotation']}


def move(obj, package):
    return dict(target=target(obj['actor'], package), location=shifted(obj, -96), rotation=obj['rotation'])


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def material_names(scene, obj):
    return [scene['materials'][key]['name'] for key in obj['materials']]


@unittest.skipUnless(os.environ.get('XCOM_PRE_RELEASE_TESTS'), 'real builds and a browser, run with --pre-release')
class ImportedBuild(unittest.TestCase):
    def setUp(self):
        self.game, why = settings.game_install(settings.load_settings())
        if not self.game or not (settings.game_cooked(self.game) / (BAR + '.upk')).is_file():
            self.skipTest('requires the game with the Bar map (%s)' % why)
        if not fx.VENDOR.is_file() or not page_runner.probe()['ok']:
            self.skipTest('requires the installed vendor files and a headless browser')
        self.temp = tempfile.TemporaryDirectory(prefix='import-build-')
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name) / 'ws'
        workspace.init(folder)
        self.ws = workspace.Workspace(folder)
        self.addCleanup(workspace_server.stop, self.ws, wait=600)
        self.start()

    def start(self):
        workspace_server.start(self.ws, ports=(8794, 8795))
        self.client = workspace_server.client_of(self.ws, timeout=600)

    def command(self, *argv):
        code, answer, err = sf.run_main(*argv, '--workspace', self.ws.root)
        self.assertEqual(code, 0, '%s\n%s\n%s' % (argv, json.dumps(answer)[:1800], err[-1000:]))
        return answer

    def new(self, name, title, key):
        made = self.command('new', name, title, '--key', key, '--keep-layout')['data']
        self.assertTrue(made['keptLayout'])
        doc = self.client.project(made['id'])
        self.assertEqual(doc['source']['map'], name)
        self.assertFalse(doc.get('cleared') or doc['overrides'] or doc['added'])
        return doc

    def first_project(self):
        self.command('prepare', BAR, '--no-library')
        doc = self.new(BAR, 'River Yard', 'yard')
        self.base = game_scene.open_scene(self.ws, BAR).s
        self.by = {o['actor']: o for o in self.base['objects'] + self.base['lights']}
        doc.update(overrides=[dict(target=target(REMOVED), deleted=True), move(self.by[MOVED], BAR),
                              dict(target=target(LIGHT), deleted=True)],
                   added=[copy_of(self.by[REMOVED], 1), copy_of(self.by[LIGHT], 2)], nextSerial=3,
                   buildings=[dict(id='map:PersistentLevel.XComBuildingVolume_0', replaces=target(BUILDING), deleted=True)])
        self.client.save_project(doc['id'], doc, doc['revision'])
        # An editable checkpoint uses the same base, independent project and package names.
        branch = self.command('variant', 'yard', 'branch')['data']
        self.command('diff', 'branch@parent', 'branch')
        saved = self.client.project(branch['id'])
        self.assertNotEqual(saved['id'], doc['id'])
        self.assertNotEqual(saved['output'], doc['output'])
        for field in ('source', 'added', 'overrides', 'buildings'):
            self.assertEqual(saved[field], doc[field])
        return doc['id']

    def build_and_import(self, key, quick):
        folder = map_runs.map_of(self.ws, key)
        built = self.command('build', key, *(['--quick'] if quick else []))
        package, manifest = map_runs.package_of(folder.run(built['run']))
        self.assertEqual(manifest['quick'], quick)
        old = manifest['variant']
        file = package / 'CookedPCConsole' / (old + '.upk')
        read = self.client.post('/maps/import/read', dict(file=str(file)))
        name = read['name']['suggestion']
        self.assertEqual(name, old + '_2')
        self.assertTrue(read['records']['source'].endswith('manifest.json'))
        done = self.client.post('/maps/import', dict(file=str(file), name=name))
        self.assertEqual(done['map']['id'], name)
        entry = map_sources.library_entry(self.ws.imported, name)
        self.assertEqual(entry['source']['sha256'], digest(file))
        self.assertEqual(len(entry['records']), len(manifest['config']['maps']))
        for row in entry['records']:
            self.assertEqual(mapsini.field(row, 'Name'), name)
        for field, label in [('landingZones', 'MapName'), ('miniMods', 'Map')]:
            self.assertEqual(len(entry[field]), len(manifest['config'].get(field) or []))
            for row in entry[field]:
                self.assertEqual(mapsini.field(row, label), name)
        for intro in manifest['intros']:
            stream = intro['copy'].removesuffix(old) + name
            self.assertIn(stream + '.upk', entry['streams'])
            self.assertTrue(any(stream in mapsini.slot_streams(row) for row in entry['records']))
        return package, entry

    def old_generation(self, entry, browser=False):
        """Restart on a version 60 export of exactly the imported bytes. The page needs real assets.
        The prepare command needs only the manifest (and must replace it before looking at any mesh)."""
        import export
        workspace_server.stop(self.ws, wait=600)
        if browser:
            with mock.patch.object(export, 'EXPORT_VERSION', 60), \
                    mock.patch.object(export, 'listed_actors', lambda p: range(1, len(p.paths) + 1)):
                folder, scene = export.export_map(entry['package'], self.ws.cache, 'map', game=self.game,
                                                 records=entry['records'])
            self.assertIn(REMOVED, {o['actor'] for o in scene['objects']})
            old = folder / 'scene.json'
        else:
            bad = dict(self.base, name=entry['name'], source=dict(file=entry['package'].name, sha256=entry['sha256']))
            old = sf.write_scene(self.ws.cache, bad, version=60)
            # Only the exporter version is stale. Without the receipt the catalogue has
            # no matching generation for the imported map and its companion files.
            key = catalogue.import_key((entry['package'], entry['records'], self.game))
            (old.parent / catalogue.IMPORT_RECEIPT).write_text(key, encoding='ascii', newline='\n')
        self.start()
        listing = game_scene.listed(self.client, entry['name'])
        self.assertTrue(listing['ready'] and listing.get('outdated'), listing)
        return old, digest(old)

    def check_page_upgrade(self, entry):
        # A project made while the bad export showed a removed planter. A failed update must be
        # retryable, and the project URL and the unresolved target must survive the resulting reload.
        import export
        name = entry['name']
        pid = str(uuid.uuid4())
        missing = dict(target=target(REMOVED, name), deleted=True)
        doc = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=pid, mode='edit',
                   name='Earlier Project', output=dict(shipAs='EarlierProject', patch='patch_earlierproject'),
                   source=dict(map=name, package=entry['package'].name, sha256=entry['sha256'], exporterVersion=60),
                   overrides=[missing], added=[], groups=[], nextSerial=1)
        self.client.save_project(pid, doc, 0)
        url = self.client.base + '/?map=' + name + '&project=' + pid
        with page_runner.PageSession(self.client) as session:
            page = session.page
            attempts = []

            def retry(route):
                attempts.append(route.request.post_data_json)
                if len(attempts) == 1:
                    route.fulfill(status=409, json={'error': 'forced retry'})
                else:
                    route.continue_()

            page.route('**/maps/' + name + '/export', retry)
            page.goto(url)
            retry_button = page.locator('#prepareOk', has_text='Try again')
            retry_button.click(timeout=120000)
            page.wait_for_function('''([v, id]) => window.viewer?.data.exporterVersion === v &&
                document.querySelector('#loading').hidden && viewer.project()?.id === id''',
                                   arg=[export.EXPORT_VERSION, pid], timeout=300000)
            self.assertEqual(page.url, url)
            self.assertEqual(attempts, [{'prepare': True}, {'prepare': True}])
            self.assertEqual(page.evaluate('viewer.project().carried.overrides'), [missing])
            self.assertEqual(self.client.project(pid)['revision'], 1)
            roots = page.evaluate("""[...viewer.roots.values()].map(r => r.userData.source)
                                      .filter(o => o.layer === 'base').map(o => o.component)""")
            scene = game_scene.open_scene(self.ws, name).s
            self.assertCountEqual(roots, [o['component'] for o in scene['objects']])
            self.assertEqual(session.run(page_steps.SAVE)['revision'], 2)
        kept = self.client.project(pid)
        self.assertEqual(kept['overrides'], [missing])
        self.assertEqual(kept['source']['exporterVersion'], export.EXPORT_VERSION)

    def check_slots(self, package, scene, absent=()):
        """Read the actor slots independently of the exporter, also for each mission stream."""
        fx.paths.use('bake', 'upk')
        import native_copy
        from package import Package
        p = Package(package)
        live = set(native_copy.level_actors(p)) - {0}
        for actor in absent:
            self.assertNotIn(p.by_name[actor], live, actor)   # stored as a template, absent as a placement
        for key in ('objects', 'lights', 'decals', 'effects', 'flares', 'sounds', 'spawns'):
            for row in scene.get(key, []):
                self.assertEqual(p.by_name[row['actor']] in live, row.get('listed') is not False, row['actor'])
                if row.get('component'):
                    self.assertIn(row['component'], p.by_name)
        for row in scene.get('buildings', []) + scene.get('cursorVolumes', []):
            self.assertIn(p.by_name[row['name']], live)
        for landing in scene.get('landings', []):
            for obj in landing['actors']:
                self.assertIn(p.by_name[obj['path']], live)

    def check_scene(self, entry, dx):
        import export
        name = entry['name']
        scene = game_scene.open_scene(self.ws, name)
        self.assertEqual((scene.exporter, scene.sha256), (export.EXPORT_VERSION, entry['sha256']))
        self.assertGreaterEqual(scene.exporter, 61)
        self.assertFalse(game_scene.listed(self.client, name).get('outdated'))
        s = scene.s
        gone = (REMOVED, MOVED, LIGHT, BUILDING)
        self.check_slots(entry['package'], s, gone)
        for stream, layer in s['streams'].items():
            self.check_slots(map_sources.stream_file(self.game, self.ws.imported, name, stream), layer)
        self.assertEqual([m['streams'] for m in s['missions']], [m['streams'] for m in self.base['missions']])
        self.assertEqual({o['component'] for o in s['objects'] if o['hidden']},
                         {o['component'] for o in self.base['objects'] if o['hidden']})
        self.assertGreater(sum(o['hidden'] for o in s['objects']), 1)
        rows = self.command('scene', 'pieces', name, '--each')['data']['groups']
        actors = {p['actor'] for g in rows for p in g['placings']}
        self.assertFalse({game_scene.short(actor) for actor in gone} & actors)
        buildings = self.command('scene', 'buildings', name)['data']['buildings']
        self.assertTrue(buildings)
        self.assertNotIn(game_scene.short(BUILDING), {b['volume'] for b in buildings})
        self.assertEqual(len(s['buildings']), len(self.base['buildings']) - 1)
        # The writer assigns fresh actor numbers to both moved and copied objects.
        placed = {}
        for original, offset in [(REMOVED, 96), (LIGHT, 96), (MOVED, dx)]:
            src = self.by[original]
            at = shifted(src, offset)
            matches = [o for o in s['lights' if original == LIGHT else 'objects']
                       if o['actorClass'] == src['actorClass'] and
                       all(abs(a - b) < 0.01 for a, b in zip(o['location'], at))]
            self.assertEqual(len(matches), 1, (original, at))
            self.assertIn(game_scene.short(matches[0]['actor']), actors)
            if original != LIGHT:
                self.assertEqual(material_names(s, matches[0]), material_names(self.base, src))
            placed[original] = matches[0]
        return s, placed[MOVED]

    def check_cleared_layout(self, name, scene):
        # Without --keep-layout the very same command runs Clear map. Keep the outside and
        # compare actor identities, since several pieces can share a single visible mesh.
        created = self.command('new', name, 'River Clear', '--key', 'cleared')['data']
        doc = self.client.project(created['id'])
        self.assertTrue(doc['cleared']['pieces']['keepOutside'])
        removed = {o['target']['actor'] for o in doc['overrides'] if o.get('deleted')}
        omitted = {o['actor'] for o in scene['objects'] if o['actor'] in removed}
        self.assertGreater(len(omitted), 100)
        _, entry = self.build_and_import('cleared', True)
        self.command('prepare', entry['name'], '--no-library')
        after = game_scene.open_scene(self.ws, entry['name']).s
        self.check_slots(entry['package'], after, omitted)
        self.assertFalse(omitted & {o['actor'] for o in after['objects']})
        self.assertTrue(any(not o['hidden'] for o in after['objects']))
        self.assertLess(len(after['lights']), len(scene['lights']))
        self.assertLess(len(after['buildings']), len(scene['buildings']))
        self.assertFalse(any(mapsini.is_patch(s) for m in after['missions'] for s in m['streams']))

    def test_build_import_edit_rebuild(self):
        pid = self.first_project()
        package, first = self.build_and_import('yard', True)
        store = projects.ProjectStore(self.ws.projects)
        protected = [store.path(pid), first['package'], *store.state(pid).rglob('*'), *package.rglob('*')]
        hashes = {p: digest(p) for p in protected if p.is_file()}
        loose = self.ws.root / 'Bare.upk'
        shutil.copyfile(first['package'], loose)
        found = self.client.post('/maps/import/read', dict(file=str(loose)))
        self.assertEqual(found['records']['count'], 0)
        self.assertIn('Abduction', [kind['kind'] for kind in found['missionKinds']])
        old, before = self.old_generation(first)
        name = first['name']
        self.command('prepare', name, '--no-library')
        self.assertEqual(digest(old), before)
        scene, moved = self.check_scene(first, -96)
        doc = self.new(name, 'River Project', 'again')
        self.assertNotEqual(doc['id'], pid)
        self.assertEqual(doc['source']['sha256'], first['sha256'])
        doc['overrides'] = [move(moved, name)]
        self.client.save_project(doc['id'], doc, doc['revision'])
        with page_runner.PageSession(self.client) as page:
            page.open(name, project=doc['id'])
            actual, = page.run('return viewer.editState().overrides')
            expected = doc['overrides'][0]
            # The page writes four decimal places, the UPK supplies single-precision coordinates.
            for a, b in zip(actual['location'], expected['location']):
                self.assertAlmostEqual(a, b, places=4)
            self.assertEqual(actual, dict(expected, location=actual['location']))
        _, second = self.build_and_import('again', False)
        older, before = self.old_generation(second, browser=True)
        self.check_page_upgrade(second)
        self.assertEqual(digest(older), before)
        rebuilt, _ = self.check_scene(second, -192)
        for field in ('objects', 'lights', 'buildings', 'decals', 'landings', 'spawns', 'cursorVolumes', 'effects'):
            self.assertEqual(len(rebuilt[field]), len(scene[field]), field)
        for a, b in zip(scene['missions'], rebuilt['missions']):
            self.assertEqual(b['display'], a['display'].replace(name, second['name'], 1))
        self.check_cleared_layout(name, scene)
        self.assertEqual({p: digest(p) for p in hashes}, hashes)
