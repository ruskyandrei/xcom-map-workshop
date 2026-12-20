"""Bake preview (bake_preview.py; the asset library plan's stage L3b, 9.3; contracts 27f): its inputs captured whole
and keyed, a draft's unsaved edits in them; a kept preview reused only on an exact match; a job on the shared build
slot from its start to ready, cancelled while it builds, refused while the slot is busy; a request for a model saved
again since the page read it refused; the routes; the files a /cache-assets/ address may name; and the blank stage's
one directional light as the sun a time of day sets."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_page  # noqa: E402
import bake_preview  # noqa: E402
import prefabs  # noqa: E402
import shared_fixtures as sf  # noqa: E402
import sun_curve  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from builds import BuildRunner  # noqa: E402
from projects import ProjectError  # noqa: E402

# a stand-in for build.py: waits for its gate, then writes a package and its manifest as a Build does
BUILDER = """
from pathlib import Path
import hashlib, json, sys, time
project, output, gate = map(Path, sys.argv[1:4])
doc = json.loads(project.read_text(encoding='utf8'))
variant = doc['output']['shipAs']
print('stage: building', flush=True)
while not gate.exists():
    time.sleep(.02)
folder = output / variant
(folder / 'CookedPCConsole').mkdir(parents=True)
(folder / 'CookedPCConsole' / (variant + '.upk')).write_bytes(b'package')
(folder / 'manifest.json').write_text(json.dumps(dict(buildId=variant + '-1', variant=variant)), encoding='utf8')
print('built ' + variant + '-1: ' + str(folder), flush=True)
"""

STAGE = dict(sun=dict(rotation=[-8192, 8192, 0], color=[255, 245, 215], brightness=1.1),
             light=dict(location=[120, -80, 140], color=[255, 200, 150], brightness=2, radius=400))


class Stage(unittest.TestCase):
    def test_a_stage_in_its_one_form(self):
        s = bake_preview.stage_of(STAGE)
        self.assertEqual(s['light']['location'], [120.0, -80.0, 140.0])
        self.assertEqual(s['sun']['rotation'], [-8192, 8192, 0])
        self.assertIsNone(bake_preview.stage_of(dict(STAGE, light=None))['light'])

    def test_what_is_wrong_is_named(self):
        bad = [dict(STAGE, sun=dict(STAGE['sun'], rotation=[0.5, 0, 0])),
               dict(STAGE, sun=dict(STAGE['sun'], color=[300, 0, 0])),
               dict(STAGE, light=dict(STAGE['light'], radius=1)),
               dict(STAGE, light=dict(STAGE['light'], brightness=-1)),
               dict(STAGE, other=1), dict(STAGE, sky=dict(color=[1, 2, 3])), dict(STAGE, map='../other'),
               dict(STAGE, map=None), dict(STAGE, map={}), None]
        for given in bad:
            with self.assertRaises(ProjectError) as caught:
                bake_preview.stage_of(given)
            self.assertEqual(caught.exception.extra['code'], 'bake-stage')

    def test_the_pages_stage_is_taken_as_it_is(self):
        """The shared cases (bake_stage_cases.json; asset_stage_rules_test.mjs makes each from the page's state): what the
        page gives, the server takes unchanged; what it refuses, refused."""
        cases = json.loads((HERE / 'bake_stage_cases.json').read_text(encoding='utf-8'))
        for case in cases['cases']:
            self.assertEqual(bake_preview.stage_of(case['inputs']), case['inputs'], case['name'])
        for bad in cases['bad']:
            with self.assertRaises(ProjectError):
                bake_preview.stage_of(bad)

    def test_the_stage_sun_record_is_a_time_of_day(self):
        rec = bake_preview.sun_record(bake_preview.stage_of(STAGE))
        self.assertIsNone(sun_curve.problem(rec))
        self.assertEqual(rec['light']['rotation'], [-8192, 8192, 0])

    def test_the_blank_stage_light_is_its_sun(self):
        """The game's blank stage has one baked directional light, as a New map's starter has: with `stage` it is the
        sun a time of day sets (light_edits.sun_mark), and without it the map has none."""
        light = dict(kind='directional', role='static', actorClass='DirectionalLight', enabled=True, layer='base')
        scene = dict(lights=[light], source=dict(sha256='x'))
        self.assertIsNone(sun_curve.sun_light(scene))
        self.assertIs(sun_curve.sun_light(scene, stage=True), light)


class Store(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = AssetStore(self.root / 'assets')
        glb = self.root / 'box.glb'
        glb.write_bytes(sf.box_model(size=(1.0, 1.0, 1.2)))
        self.store.import_model(glb, name='Box', asset_id='box')
        self.record = self.store.load('model', 'box')
        self.digest = asset_page._digest_of(self.record)

    def request(self, **over):
        return dict(dict(revision=self.record['revision'], digest=self.digest, changes={}, stage=STAGE, turn=0), **over)


class Inputs(Store):
    def key(self, changes=None, stage=STAGE, turn=0):
        draft = bake_preview.draft_of(self.record, changes or {})
        return bake_preview.inputs_of('box', self.record, draft, self.record['files'], bake_preview.stage_of(stage), turn)

    def test_the_same_inputs_the_same_key(self):
        self.assertEqual(self.key()[1], self.key()[1])
        self.assertEqual(self.key()[2], self.digest, 'no change: the draft is the saved model')

    def test_every_input_changes_the_key(self):
        base = self.key()[1]
        others = [self.key(dict(size=1.5)), self.key(dict(light=dict(density=0.4))),
                  self.key(dict(pivot=[self.record['pivot'][0] + 3.5, self.record['pivot'][1], self.record['pivot'][2]])),
                  self.key(stage=dict(STAGE, light=None)), self.key(stage=dict(STAGE, sun=dict(STAGE['sun'], brightness=2))),
                  self.key(turn=1)]
        keys = {base} | {k[1] for k in others}
        self.assertEqual(len(keys), len(others) + 1)

    def test_a_slots_base_and_backs_are_inputs(self):
        """A slot's base and its backs (stage L1d) are the saved record's: a record that differs in them bakes anew."""
        base = self.key()[1]
        keys = set()
        for change in (dict(base='PROP_Glass'), dict(backs=True)):
            record = dict(self.record, slots=[dict(self.record['slots'][0], **change)] + self.record['slots'][1:])
            draft = bake_preview.draft_of(record, {})
            keys.add(bake_preview.inputs_of('box', record, draft, record['files'], bake_preview.stage_of(STAGE), 0)[1])
        self.assertEqual(len(keys), 2)
        self.assertNotIn(base, keys)

    def test_an_unsaved_edit_is_in_the_draft(self):
        draft = bake_preview.draft_of(self.record, dict(size=1.5))
        self.assertEqual(draft['size'], 1.5)
        self.assertEqual(draft['revision'], self.record['revision'])
        self.assertNotEqual(self.key(dict(size=1.5))[2], self.digest)

    def test_a_bad_edit_is_refused(self):
        with self.assertRaises(ProjectError):
            bake_preview.draft_of(self.record, dict(size='large'))

    def test_the_snapshot_is_a_prefab(self):
        hint = {'from': dict(package='CB2_MP_Blank', level='base', actor='TheWorld.PersistentLevel.XComLevelActor_1'),
                'component': 'TheWorld.PersistentLevel.XComLevelActor_1.StaticMeshComponent_2'}
        snap = bake_preview.snapshot_of('2b0a6f86-2a1b-4bd6-a0a4-5d5c7b0e0f2c', 'box', 1, bake_preview.stage_of(STAGE), 3,
                                        hint, [-50, -50, 0, 50, 150, 120])
        prefabs.validate(snap, snap['id'])
        self.assertEqual(snap['floor']['tiles'], [2, 3])
        self.assertEqual(snap['pieces'][0]['rotation'], [0, 3 * 16384, 0])
        self.assertEqual(snap['pieces'][1]['light']['radius'], 400.0)
        none = bake_preview.snapshot_of('2b0a6f86-2a1b-4bd6-a0a4-5d5c7b0e0f2c', 'box', 1,
                                        bake_preview.stage_of(dict(STAGE, light=None)), 0, hint, [0, 0, 0, 1, 1, 1])
        self.assertEqual(len(none['pieces']), 1, 'a test light switched off is no piece')


class Files(Store):
    def test_only_a_kept_previews_files(self):
        cache = self.root / 'cache'
        good = '%s/bake-%s-%s/' % (self.digest, 'a' * 12, 'b' * 16)
        for name in ('preview.json', 'layout.bin', 'texture-build-12.dds', 'texture-build-3.png'):
            self.assertEqual(bake_preview.file_path(cache, good + name),
                             cache / 'assets' / self.digest / ('bake-%s-%s' % ('a' * 12, 'b' * 16)) / name)
        for rel in (good + 'model.glb', good + '../asset.json', '%s/page-x.glb' % self.digest,
                    'nothex/bake-%s-%s/preview.json' % ('a' * 12, 'b' * 16), good + 'texture-build-1.exe'):
            self.assertIsNone(bake_preview.file_path(cache, rel), rel)
        self.assertIsNone(bake_preview.file_path(None, good + 'preview.json'))


class Jobs(Store):
    def setUp(self):
        super().setUp()
        self.cache = self.root / 'cache'
        self.cache.mkdir()
        self.script, self.gate = self.root / 'builder.py', self.root / 'go'
        self.script.write_text(BUILDER, encoding='utf8')
        self.builds = BuildRunner(None, self.cache, self.root / 'builds', assets=self.root / 'assets',
                                  command=lambda _: [sys.executable, '-c', 'import time; time.sleep(60)'])
        self.commands = []

        def pinned(doc, output, game, udk, assets=None, work=None):
            command = [sys.executable, '-u', str(self.script), str(doc), str(output), str(self.gate)]
            self.commands.append(dict(doc=doc, assets=assets, work=work, command=command))
            return command
        self.builds.pinned_command = pinned
        live = SimpleNamespace(player=SimpleNamespace(settings=dict(udk=None)), exports=None)
        self.previews = bake_preview.BakePreviews(self.builds, live, prepare=self.prepare)
        self.exported = []
        for name, value in (('_game', lambda: self.root), ('_hint', lambda game: dict(
                {'from': dict(package='CB2_MP_Blank', level='base', actor='TheWorld.PersistentLevel.XComLevelActor_1')},
                component='TheWorld.PersistentLevel.XComLevelActor_1.StaticMeshComponent_2')),
                            ('_export', self.export)):
            p = patch.object(self.previews, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.stop_build)

    def stop_build(self):
        self.gate.write_text('go')
        end = time.monotonic() + 6
        while self.builds.busy() and time.monotonic() < end:
            time.sleep(.02)

    def prepare(self, snapshot, test, cache, game, assets=None):
        self.prepared = dict(snapshot=snapshot, assets=assets)
        added = [dict(p, actor='TheWorld.PersistentLevel.PrefabTest_copy%d' % i) for i, p in enumerate(snapshot['pieces'], 1)]
        added.append(dict(actor='TheWorld.PersistentLevel.PrefabTest_sky1'))
        return dict(project=dict(id=test, revision=1, name=snapshot['name'], added=added, stage=dict(hideGround=True)),
                    placement=dict(translation=[48.0, 48.0, 0.0]))

    def export(self, job, folder):
        """The export's stand-in: a kept preview of the job's inputs, as _export writes it."""
        self.exported.append(job['id'])
        self.assertTrue((folder / 'artifacts' / job['variant'] / 'manifest.json').is_file())
        target = bake_preview.kept_folder(self.cache, job['digest'], job['key'])
        target.mkdir(parents=True)
        (target / 'layout.bin').write_bytes(b'')
        (target / 'preview.json').write_text(json.dumps(dict(version=bake_preview.VERSION, key=job['key'], triangles=12)))

    def wait(self, job_id, state):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            view = self.previews.status(job_id)
            if view['state'] == state:
                return view
            if view['state'] in ('failed', 'cancelled', 'ready') and view['state'] != state:
                self.fail(str(view))
            time.sleep(.02)
        self.fail(str(self.previews.status(job_id)))

    def cleared(self, job_id):
        """Whether the job's temporary output is gone: the job says its end first and deletes after, so wait for
        the deletion a moment."""
        end = time.monotonic() + 10
        while self.previews.folder(job_id).exists() and time.monotonic() < end:
            time.sleep(.02)
        return not self.previews.folder(job_id).exists()

    def test_a_job_runs_to_ready_and_is_kept(self):
        status, view = self.previews.start('box', self.request(changes=dict(size=1.5)), self.store)
        self.assertEqual((status, view['state']), (202, 'running'))
        end = time.monotonic() + 6
        while not self.builds.busy() and time.monotonic() < end:
            time.sleep(.02)
        self.assertEqual(self.builds.job['origin'], 'bake')
        self.assertNotIn('--preview-environment', self.commands[0]['command'])
        project = json.loads(Path(self.commands[0]['doc']).read_text(encoding='utf-8'))
        self.assertFalse([a for a in project['added'] if 'PrefabTest_sky' in a['actor']], 'the stage sky is left out')
        self.assertEqual(project['sun']['light']['rotation'], STAGE['sun']['rotation'])
        self.assertNotIn('hideGround', project['stage'])
        self.assertTrue(project['output']['shipAs'].startswith('bp_'))
        # (its models from the job's own capture of the draft, never the library)
        assets = Path(self.commands[0]['assets'])
        captured = json.loads((assets / 'models' / 'box' / 'asset.json').read_text(encoding='utf-8'))
        self.assertEqual(captured['size'], 1.5)
        self.assertEqual(self.store.load('model', 'box')['size'], self.record['size'], 'the library is not written')
        self.gate.write_text('go')
        ready = self.wait(view['id'], 'ready')
        self.assertEqual(ready['preview']['key'], view['key'])
        self.assertTrue(self.cleared(view['id']), 'the temporary output is deleted')
        again, kept = self.previews.start('box', self.request(changes=dict(size=1.5)), self.store)
        self.assertEqual((again, kept['state'], kept['kept']), (200, 'ready', True))
        self.assertEqual(len(self.exported), 1)
        est = self.previews.overview('box', self.store, self.cache)['estimate']
        self.assertEqual(est['from'], 'last')

    def test_map_sky_is_captured_for_the_private_build_and_the_key(self):
        name = 'URB_TruckStop_EWI'
        path = self.root / (name + '.upk')
        path.write_bytes(b'sky')
        self.previews.live.exports = SimpleNamespace(catalogue=dict(maps={name: dict(installed=True)}),
                                                     package=lambda m: path if m == name else None)
        request = self.request(stage=dict(STAGE, map=name))
        self.gate.write_text('go')
        with patch('package.Package', return_value=object()), patch('relight.world_lightmass_settings') as settings:
            settings.return_value = dict(EnvironmentColor='d6b9bbff')
            _, view = self.previews.start('box', request, self.store)
            self.wait(view['id'], 'ready')
            command = self.commands[0]['command']
            self.assertEqual(command[-5:], ['--preview-environment', '187', '185', '214', '1.0'])
            self.assertNotIn('environment', json.dumps(self.prepared['snapshot']))
            self.assertEqual(self.previews.start('box', dict(request, look=True), self.store)[1]['state'], 'ready')
            self.assertEqual(settings.call_count, 1)
            for colour, intensity in [('d6b9bbff', 2.0), ('000000ff', 1.0)]:
                settings.return_value = dict(EnvironmentColor=colour, EnvironmentIntensity=intensity)
                path.write_bytes(path.read_bytes() + b'.')
                _, looked = self.previews.start('box', dict(request, look=True), self.store)
                self.assertEqual(looked['state'], 'none')
                self.assertNotEqual(looked['key'], view['key'])

    def test_only_a_map_in_the_catalogue_can_supply_a_sky(self):
        self.previews.live.exports = SimpleNamespace(catalogue=dict(maps={}), package=self.fail)
        with self.assertRaises(ProjectError) as error:
            self.previews.start('box', self.request(stage=dict(STAGE, map='Missing')), self.store)
        self.assertEqual(error.exception.extra['code'], 'bake-map')
        self.assertFalse(self.builds.busy())

    def test_a_look_finds_only_what_is_kept(self):
        status, answer = self.previews.start('box', self.request(look=True), self.store)
        self.assertEqual((status, answer['state']), (200, 'none'))
        self.assertFalse(self.builds.busy())

    def test_a_cancelled_job(self):
        status, view = self.previews.start('box', self.request(), self.store)
        end = time.monotonic() + 6
        while not self.builds.busy() and time.monotonic() < end:
            time.sleep(.02)
        self.previews.cancel(view['id'])
        done = self.wait(view['id'], 'cancelled')
        self.assertNotIn('preview', done)
        self.assertFalse(self.exported)
        self.assertTrue(self.cleared(view['id']))
        self.assertIsNone(bake_preview.kept(self.cache, self.digest, view['key']))

    def test_one_at_a_time_and_the_shared_slot(self):
        status, view = self.previews.start('box', self.request(), self.store)
        same, again = self.previews.start('box', self.request(), self.store)
        self.assertEqual((same, again['id']), (202, view['id']), 'the same inputs: the job running')
        with self.assertRaises(ProjectError) as caught:
            self.previews.start('box', self.request(turn=1), self.store)
        self.assertEqual(caught.exception.extra['code'], 'bake-busy')
        self.previews.cancel(view['id'])
        self.wait(view['id'], 'cancelled')
        with patch.object(self.builds, 'busy', lambda: ('project-1', 'Farm')):
            with self.assertRaises(ProjectError) as caught:
                self.previews.start('box', self.request(), self.store)
        self.assertEqual(caught.exception.extra['code'], 'build-slot')

    def test_a_model_saved_again_is_refused(self):
        for over in (dict(revision=self.record['revision'] + 1), dict(digest='0' * 64)):
            with self.assertRaises(ProjectError) as caught:
                self.previews.start('box', self.request(**over), self.store)
            self.assertEqual((caught.exception.status, caught.exception.extra['code']), (409, 'asset-changed'))

    def test_the_routes(self):
        out = bake_preview.answer(self.previews, 'GET', ['bakes.json'], dict(asset=['box']), self.store, None)
        self.assertEqual(out[0], 200)
        self.assertIn('estimate', out[1])
        self.assertEqual(out[1]['triangles'], 12)
        status, view = bake_preview.answer(self.previews, 'POST', ['bakes'], {}, self.store,
                                           lambda: dict(self.request(), asset='box'))
        self.assertEqual(status, 202)
        self.assertEqual(bake_preview.answer(self.previews, 'GET', ['bakes', view['id'] + '.json'], {}, self.store,
                                             None)[1]['id'], view['id'])
        self.assertEqual(bake_preview.answer(self.previews, 'POST', ['bakes', view['id'], 'cancel'], {}, self.store,
                                             None)[0], 200)
        self.wait(view['id'], 'cancelled')
        self.assertIsNone(bake_preview.answer(self.previews, 'GET', ['models'], {}, self.store, None))
        with self.assertRaises(ProjectError):
            bake_preview.answer(self.previews, 'GET', ['bakes', 'not-a-job.json'], {}, self.store, None)



class BoundMaterials(Jobs):
    """A model whose slot is bound to a material made from pictures (stage M5): the job's capture holds the material as
    the store keeps it, the draft's edits on the model alone (they were put on every asset captured with it, and the
    material was captured unreadable, so the preview was baked in the file's own material); and the material's
    textures are inputs, so a picture replaced is a new bake and a repeat changed is not."""

    def setUp(self):
        super().setUp()
        sf.save_material(self.store, 'tile', 'Blue tile', colour=(40, 70, 160), surface='tile')
        self.store.save('model', 'box', dict({k: v for k, v in self.record.items() if k != 'files'},
                                             slots=[dict(s, material=dict(asset='tile', revision=1)) for s in self.record['slots']]),
                        expected=1)
        self.record = self.store.load('model', 'box')
        self.digest = asset_page._digest_of(self.record)

    def material(self, **changes):
        record = self.store.load('material', 'tile')
        files = {n: self.store.read_file('material', 'tile', n, record) for n in record['files']}
        fields = {k: v for k, v in record.items() if k not in ('files',) and k not in changes}
        if 'colour' in changes:
            files = dict(files, **{record['pictures']['colour']: sf.png_bytes(changes.pop('colour'), (128, 64))})
        self.store.save('material', 'tile', dict(fields, **changes), files, expected=record['revision'])

    def look(self):
        return self.previews.start('box', self.request(look=True), self.store)[1]['state']

    def test_the_job_captures_the_material_as_kept_and_its_edits_on_the_model_alone(self):
        status, view = self.previews.start('box', self.request(changes=dict(size=1.5)), self.store)
        self.assertEqual(status, 202, view)
        assets = Path(self.wait_command()['assets'])
        pins = json.loads((assets / 'pins.json').read_text(encoding='utf-8'))
        rows = {(r['kind'], r['id']): r for r in pins['rows']}
        self.assertEqual(rows[('material', 'tile')]['state'], 'ok', rows)
        self.assertEqual(rows[('material', 'tile')]['digest'], self.store.capture('material', 'tile')[2])
        self.assertEqual(json.loads((assets / 'models' / 'box' / 'asset.json').read_text(encoding='utf-8'))['size'], 1.5)
        self.assertEqual(view['key'], bake_preview.inputs_of('box', self.record, bake_preview.draft_of(self.record, dict(size=1.5)),
                                                             self.record['files'], bake_preview.stage_of(STAGE), 0,
                                                             bake_preview.slot_materials(
                                                                 self.record, lambda i: self.store.capture('material', i)))[1])
        self.gate.write_text('go')
        self.wait(view['id'], 'ready')

    def wait_command(self):
        end = time.monotonic() + 6
        while not self.commands and time.monotonic() < end:
            time.sleep(.02)
        return self.commands[0]

    def test_a_picture_replaced_bakes_anew_and_a_repeat_changed_does_not(self):
        status, view = self.previews.start('box', self.request(), self.store)
        self.gate.write_text('go')
        self.wait(view['id'], 'ready')
        self.assertTrue(self.cleared(view['id']))
        self.assertEqual(self.look(), 'ready')
        self.material(repeat=[64, 64])
        self.assertEqual(self.look(), 'ready')          # (a slot's look is its model's mapping: the repeat is not read)
        self.material(colour=(200, 30, 30))
        self.assertEqual(self.look(), 'none')
        status, view = self.previews.start('box', self.request(), self.store)
        self.wait(view['id'], 'ready')
        self.assertTrue(self.cleared(view['id']))
        self.material(values=dict(shine=0.9))          # (its shine is light the relight reads)
        self.assertEqual(self.look(), 'none')
        # (baked again; then the material deleted: its state is the input, a new bake; restored, the kept one found)
        status, view = self.previews.start('box', self.request(), self.store)
        self.wait(view['id'], 'ready')
        self.assertTrue(self.cleared(view['id']))
        self.assertEqual(self.look(), 'ready')
        self.store.delete('material', 'tile')
        self.assertEqual(bake_preview.slot_materials(self.record, lambda i: self.store.capture('material', i)), dict(tile='missing'))
        self.assertEqual(self.look(), 'none')
        (entry,) = [d['entry'] for d in self.store.deleted('material') if d['id'] == 'tile']
        self.store.restore('material', entry)
        self.assertEqual(self.look(), 'ready')

    def test_the_installs_blank_stage_is_an_input(self):
        """Another install, or the install's blank stage changed: a new bake; the same bytes elsewhere: the same."""
        stage = self.root / 'XEW' / 'XComGame' / 'CookedPCConsole' / 'CB2_MP_Blank.upk'
        stage.parent.mkdir(parents=True)
        # (each version written a second after the last, as a map is replaced: the map's digest is kept by its path, size
        # and time, and two writes of the same size within one tick of the file system's clock, which a loaded run's can
        # give, look alike to it)
        when = time.time_ns()

        def write(data, k):
            stage.write_bytes(data)
            os.utime(stage, ns=(when + k * 10 ** 9,) * 2)
        write(b'blank stage, one', 0)
        none = self.look()
        self.gate.write_text('go')
        status, view = self.previews.start('box', self.request(), self.store)
        self.wait(view['id'], 'ready')
        self.assertTrue(self.cleared(view['id']))
        self.assertEqual((none, self.look()), ('none', 'ready'))
        self.assertEqual(self.previews.jobs[view['id']]['inputs']['stageMap'], bake_preview.stage_digest(self.root))
        write(b'blank stage, two', 1)
        self.assertEqual(self.look(), 'none')
        write(b'blank stage, one', 2)
        self.assertEqual(self.look(), 'ready')

    def test_a_model_bound_to_none_keeps_the_key_it_had(self):
        record = dict(self.record, slots=[{k: v for k, v in s.items() if k != 'material'} for s in self.record['slots']])
        draft = bake_preview.draft_of(record, {})
        plain = bake_preview.inputs_of('box', record, draft, record['files'], bake_preview.stage_of(STAGE), 0)
        self.assertEqual(bake_preview.inputs_of('box', record, draft, record['files'], bake_preview.stage_of(STAGE), 0,
                                                bake_preview.slot_materials(draft, None)), plain)
        self.assertNotIn('materials', plain[0])


if __name__ == '__main__':
    unittest.main()
