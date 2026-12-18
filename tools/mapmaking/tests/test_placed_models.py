"""A placed model through the map maker (the asset library plan, 22.3 to 22.5): a generator places a model of the
workspace's assets (map_doc.Doc.model, prefab_doc.Prefab.model) checked by the compiler's own rule and against the
workspace's store, its box the asset's at its scale. Every model is made by the test (shared_fixtures.box_model) and
kept in a scratch folder; the user's own assets are never read. No game install is read."""
import copy
import shutil
import tempfile
import unittest
from pathlib import Path

import spine_fixtures as sf
import test_project_edits
from mapmaking_fixtures import box_model
import asset_store
import game_scene
import map_doc
import model_assets
from map_doc import Doc, turned_box
from piece_sources import P, yaw
import prefab_doc
import prefabs
import projects

ID = '6c0a3f52-91d2-4b8e-9d55-2f3c1e7a0b11'
# the fixture's box model: 2 m by 1 m by 4 m (glTF's y up), 128 by 256 game units across and 64 up, its pivot at its
# low corner (as the import sets it)
BOX = [0.0, 128.0, 0.0, 256.0, 0.0, 64.0]


def base(project_id=ID, **more):
    return dict(sf.project_document(project_id, **more), revision=3, savedAt='2026-12-14T10:00:00Z',
                created='2026-12-14T09:00:00Z', file='Spine Yard.json')


def store_with_models(test, *ids):
    """A scratch assets folder holding a box model under each id, and its scratch cache: model_assets.Assets."""
    root = Path(tempfile.mkdtemp(prefix='models-'))
    test.addCleanup(shutil.rmtree, root, True)
    store = asset_store.AssetStore(root / 'assets')
    for asset_id in ids:
        store.import_model(box_model(), name=asset_id.replace('-', ' ').title(), asset_id=asset_id,
                           file_name='%s.glb' % asset_id)
    return model_assets.Assets(root / 'assets', root / 'cache')


class Generators(unittest.TestCase):
    def setUp(self):
        self.assets = store_with_models(self, 'market-stall')
        self.scene = game_scene.Scene(sf.scene_data())
        self.doc = Doc(base(), self.scene, sf.kept_sources(), assets=self.assets)

    def assertClose(self, got, want, places=6):
        self.assertEqual(len(got), len(want))
        for a, b in zip(got, want):
            self.assertAlmostEqual(a, b, places=places)

    def test_a_model_is_placed_as_the_editor_saves_one(self):
        d = self.doc
        actor = d.model('market-stall', d.x(4) + 10, d.y(6), d.z(0), deg=30, tag='stall')
        record = next(a for a in d.added if a['actor'] == actor)
        self.assertTrue(actor.startswith(P + 'XComLevelActor_2_copy'))
        # (the copy's donor is the compiler's choice at each compile; the record's `from` is that rule's choice here, a hint)
        self.assertEqual(record['from'], dict(package=sf.MAP, level='base', actor=P + 'XComLevelActor_2'))
        self.assertEqual(record['components'], [P + 'XComLevelActor_2.StaticMeshComponent_0'])
        self.assertEqual(record['generated'], {'kind': 'model', 'version': 1, 'model': {'asset': 'market-stall', 'revision': 1}})
        self.assertEqual((record['location'], record['rotation'], d.tags[actor]), ([d.x(4) + 10, d.y(6), d.z(0)], [0, yaw(30), 0], 'stall'))
        self.assertClose(d.boxes[actor], turned_box(BOX, d.x(4) + 10, d.y(6), d.z(0), 30), 3)
        for k in ('durability', 'state', 'sizeBy', 'blasts'):
            self.assertNotIn(k, record)
        prefabs.check_piece({k: v for k, v in record.items() if k != 'id'}, record['actor'])
        projects.validate(d.document(), ID)

    def test_a_scale_sizes_and_mirrors_its_box(self):
        d = self.doc
        actor = d.model('market-stall', 0, 0, 0, scale=[-1, 1.5, 2], flags={'cover': False})
        record = next(a for a in d.added if a['actor'] == actor)
        self.assertEqual(record['generated']['scale'], [-1.0, 1.5, 2.0])
        self.assertEqual(record['flags'], {'cover': False})
        self.assertClose(d.boxes[actor], [-128, 0, 0, 384, 0, 128], 3)

    def test_refusals_name_the_reason_and_change_nothing(self):
        d = self.doc
        before = copy.deepcopy(d.added)
        with self.assertRaises(ValueError) as unknown:
            d.model('no-such-model', 0, 0, 0)
        self.assertIn('market-stall', str(unknown.exception))          # (the ids the workspace has)
        self.assertIn('mapmaker asset import', str(unknown.exception))
        for bad in ([1, 1], [0, 1, 1], [1, 1, 1000], 'big'):
            with self.assertRaises(ValueError):
                d.model('market-stall', 0, 0, 0, scale=bad)
        with self.assertRaises(ValueError):
            d.model('Market Stall', 0, 0, 0)                           # (an id, not a name)
        with self.assertRaises(ValueError) as none:
            Doc(base(), self.scene, sf.kept_sources()).model('market-stall', 0, 0, 0)
        self.assertIn('given none', str(none.exception))
        bare = game_scene.Scene(dict(sf.scene_data(), objects=[o for o in sf.scene_data()['objects']
                                                               if o['actorClass'] != 'XComLevelActor']))
        with self.assertRaises(ValueError) as donor:
            Doc(base(), bare, sf.kept_sources(), assets=self.assets).model('market-stall', 0, 0, 0)
        self.assertIn('no plain piece', str(donor.exception))
        self.assertEqual(d.added, before)

    def test_the_compiler_takes_the_record(self):
        import asset_pins
        import compiler
        d = self.doc
        actor = d.model('market-stall', d.x(4), d.y(6), d.z(0))
        document = d.document()
        folder = Path(tempfile.mkdtemp(prefix='pins-'))
        self.addCleanup(shutil.rmtree, folder, True)
        pins = asset_pins.capture(self.assets.store, document, folder / 'pins')
        data = sf.scene_data()
        # (as an export of the map's own level lists its pieces)
        objects = [dict(o, sourcePackage=sf.MAP, layer='base') for o in data['objects']]
        scene = dict(data, objects=objects, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[],
                     exporterVersion=62)
        _, report = compiler.compile_project(document, scene, assets=pins)
        self.assertFalse([w for w in report.get('warnings') or [] if str(w.get('code')).startswith('model')], report.get('warnings'))
        self.assertEqual([m['actor'] for m in report['models']], [game_scene.short(actor)])

    def test_a_prefab_places_a_model_and_names_no_map_for_it(self):
        p = prefab_doc.Prefab('Stall Corner', (3, 3), sf.kept_sources(), scene=self.scene, assets=self.assets)
        actor = p.model('market-stall', 96, 96, 0, deg=90, scale=[1, 1, 1.25])
        piece = next(r for r in p.pieces if r['actor'] == actor)
        self.assertEqual(piece['generated']['scale'], [1.0, 1.0, 1.25])
        self.assertNotIn('id', piece)
        self.assertEqual(p.packages, {})                               # (no donor map listed because of a model)
        self.assertClose(p.boxes[actor], turned_box([0, 128, 0, 256, 0, 80], 96, 96, 0, 90), 3)
        document = p.document()
        self.assertEqual(document['donors'], [])
        with self.assertRaises(ValueError):
            prefab_doc.Prefab('Stall Corner', (3, 3), sf.kept_sources(), assets=self.assets).model('market-stall', 0, 0, 0)

    def test_the_api_lists_them(self):
        code, answer, _ = sf.run_main('api', 'model')
        self.assertEqual(code, 0)
        for owner in ('d', 'p'):
            self.assertIn('%s.model(asset, x, y, z, deg=0, scale=None, tag=None, flags=None' % owner, answer['summary'])



class ChangeLists(test_project_edits.Editing):
    """The change list's `model` and `model-set` (change_lists.py, change_things.py) on a fetched project, as an agent
    runs `mapmaker patch apply`; moving, turning, flags and deleting a model as any made piece."""

    def setUp(self):
        super().setUp()
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        for asset_id in ('market-stall', 'water-tank'):
            store.import_model(box_model(), name=asset_id.replace('-', ' ').title(), asset_id=asset_id, file_name=asset_id + '.glb')

    def model(self):
        return next(r for r in self.now()[0]['added'] if (r.get('generated') or {}).get('kind') == 'model')

    def test_a_model_is_set_moved_turned_flagged_and_deleted(self):
        code, answer = self.apply([dict(op='model', ref='stall', asset='market-stall', at=[0, 3400, -32], deg=15)], 'add')
        self.assertEqual(code, 0, answer)
        record = self.model()
        target = 'added:' + record['id']
        self.assertEqual(record['generated'], {'kind': 'model', 'version': 1, 'model': {'asset': 'market-stall', 'revision': 1}})
        code, answer = self.apply([dict(op='model-set', target=target, asset='water-tank', scale=[-1, 1, 2]),
                                   dict(op='move', target=target, by=[96, 0, 0]),
                                   dict(op='rotate', target=target, by=90),
                                   dict(op='flags', target=target, flags={'cover': False})], 'change')
        self.assertEqual(code, 0, answer)
        now = self.model()
        self.assertEqual(now['generated'], {'kind': 'model', 'version': 1, 'model': {'asset': 'water-tank', 'revision': 1},
                                            'scale': [-1.0, 1.0, 2.0]})
        self.assertEqual((now['location'], now['flags'], now['id']), ([96, 3400, -32], {'cover': False}, record['id']))
        self.assertNotEqual(now['rotation'], record['rotation'])
        code, answer = self.apply([dict(op='model-set', target=target, scale=None)], 'own-size')
        self.assertEqual(code, 0, answer)
        self.assertNotIn('scale', self.model()['generated'])
        code, answer = self.apply([dict(op='delete', target=target)], 'delete')
        self.assertEqual(code, 0, answer)
        self.assertFalse([r for r in self.now()[0]['added'] if (r.get('generated') or {}).get('kind') == 'model'])

    def test_refusals_change_nothing(self):
        code, answer = self.apply([dict(op='model', asset='market-stall', at=[0, 3400, -32])], 'add')
        self.assertEqual(code, 0, answer)
        target = 'added:' + self.model()['id']
        _, data, _ = self.now()
        for name, change, finding, words in (
                ('unknown', dict(op='model', asset='no-such-model', at=[0, 0, 0]), 'model-refused', 'water-tank'),
                ('bad scale', dict(op='model', asset='market-stall', at=[0, 0, 0], scale=[0, 1, 1]), 'model-refused', 'scale'),
                ('set unknown', dict(op='model-set', target=target, asset='no-such-model'), 'model-refused', 'market-stall'),
                ('set bad scale', dict(op='model-set', target=target, scale=[1, 1, 500]), 'model-refused', 'scale'),
                ('set nothing', dict(op='model-set', target=target), 'usage', 'asset or the scale'),
                ('sized', dict(op='resize', target=target, sizeBy=[2, 1, 1]), 'not-sizable', 'model-set'),
                ('no hit points', dict(op='durability', target=target, value=10), None, None)):
            with self.subTest(name):
                code, answer = self.apply([change], 'bad-' + name.replace(' ', '-'))
                self.assertIn(code, (1, 2), answer)          # (a usage refusal is 2)
                if finding:
                    self.assertEqual(answer['data'].get('code'), finding, answer)
                    self.assertIn(words, answer['summary'])
                self.assertEqual(self.now()[1], data)


if __name__ == '__main__':
    unittest.main()
