"""A placed model through the map maker (the asset library plan, 22.3 to 22.5): a generator places a model of the
workspace's assets (map_doc.Doc.model, prefab_doc.Prefab.model) checked by the compiler's own rule and against the
workspace's store, its box the asset's at its scale. Every model is made by the test (shared_fixtures.box_model) and
kept in a scratch folder; the user's own assets are never read. No game install is read."""
import copy
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import spine_fixtures as sf
import mapmaking_fixtures as fx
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
# a forecast and the Build's measure of the same map agree within 1/AGREE of the measure, on disk and in memory (10
# before the forecast counted the slots' material instances; with them a quick build of the fixture came within 3.2%
# on disk and 1.8% in memory, its mesh the rest)
AGREE = 25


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


class OneRevision(unittest.TestCase):
    """A model's geometry is made from one revision's record, bytes and digest together, also when the asset is saved
    between its record's read and its geometry's (KB-167): the reader keeps the revision it read first, and the cache
    keeps under each digest that revision's own geometry, so a later reader of the saved one measures it."""

    def test_a_save_between_the_record_and_the_geometry_keeps_each_digest_its_own(self):
        import asset_model
        assets = store_with_models(self, 'crate')
        first = assets.model('crate')
        self.assertEqual(first['facts']['box'], [0.0, 0.0, 0.0, 128.0, 256.0, 64.0])
        record = assets.store.load('model', 'crate')
        assets.store.save('model', 'crate', dict(record, size=record['size'] * 2), expected=record['revision'])
        # (the reader's geometry: of the revision its record was read at)
        self.assertEqual(asset_model.facts(assets.geometry('crate'))['box'], first['facts']['box'])
        # a later reader with the same cache, and one with a clean cache, measure the saved revision alike
        later = model_assets.Assets(assets.root, assets.cache)
        clean = model_assets.Assets(assets.root, Path(assets.cache).parent / 'clean')
        doubled = [0.0, 0.0, 0.0, 256.0, 512.0, 128.0]
        self.assertEqual(asset_model.facts(clean.geometry('crate'))['box'], doubled)
        self.assertEqual(asset_model.facts(later.geometry('crate'))['box'], doubled)
        self.assertEqual(later.model('crate')['facts']['box'], doubled)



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

    def test_a_model_is_built_broken_and_whole_again_by_damage_and_refused_where_its_asset_stays_whole(self):
        # (stage B3, D30: destroyed or restore on a placed model; its asset must break)
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        r = store.load('model', 'market-stall')
        r['breaks'] = dict(hitPoints=30, wreck=dict(asset='water-tank', revision=1))
        store.save('model', 'market-stall', r, expected=r['revision'])
        code, answer = self.apply([dict(op='model', asset='market-stall', at=[0, 3400, -32], state='destroyed'),
                                   dict(op='model', asset='water-tank', at=[960, 3400, -32])], 'add')
        self.assertEqual(code, 0, answer)
        placed = {r['generated']['model']['asset']: r for r in self.now()[0]['added'] if (r.get('generated') or {}).get('kind') == 'model'}
        self.assertEqual(placed['market-stall']['state'], 'destroyed')
        stall, tank = ('added:' + placed[k]['id'] for k in ('market-stall', 'water-tank'))
        code, answer = self.apply([dict(op='damage', target=stall, state='restore')], 'whole')
        self.assertEqual(code, 0, answer)
        self.assertNotIn('state', next(r for r in self.now()[0]['added'] if r['id'] == placed['market-stall']['id']))
        code, answer = self.apply([dict(op='damage', target=stall, state='destroyed')], 'broken')
        self.assertEqual(code, 0, answer)
        _, data, _ = self.now()
        for name, change, words in (('whole asset', dict(op='damage', target=tank, state='destroyed'), 'stays whole in battle'),
                                    ('damaged', dict(op='damage', target=stall, state='damaged'), 'no damaged look'),
                                    ('add whole', dict(op='model', asset='water-tank', at=[0, 0, 0], state='destroyed'),
                                     'stays whole in battle')):
            with self.subTest(name):
                code, answer = self.apply([change], 'bad-' + name.replace(' ', '-'))
                self.assertIn(code, (1, 2), answer)
                self.assertIn(words, answer['summary'])
                self.assertEqual(self.now()[1], data)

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



class Element:
    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi


class BuiltPiece:
    """A built piece as tile_world reads one: its actor's name, class and what the cover sweep meets of it."""

    def __init__(self, name, box, cls='XComLevelActor'):
        self.actor, self.name, self.cls = 0, name, cls
        self.box_solids = [Element(box[0::2], box[1::2])] if box else []


class FakeBuilt:
    corner, dims = (0.0, 0.0, 0.0), (20, 20, 3)

    def __init__(self, pieces):
        self._poses = {pc: ((0, 0, 0), (0, 0, 0)) for pc in pieces}

    def poses(self):
        return self._poses

    def pieces_of(self, record, mesh=None):
        return []


class Checks(unittest.TestCase):
    """What the checks know of a placed model: its box from its asset at its scale, its roles, the overlap, support and
    door parts, a missing asset named, inspect and the diff's words, the cover audit over its built cuts."""

    def setUp(self):
        self.assets = store_with_models(self, 'market-stall')
        self.scene = game_scene.Scene(sf.scene_data())
        self.doc = Doc(base(), self.scene, sf.kept_sources(), assets=self.assets)

    def pieces(self, document=None, assets='mine'):
        import project_checks
        return project_checks.Pieces(document or self.doc.document(), None, None, self.doc.tags,
                                     assets=self.assets if assets == 'mine' else assets)

    def test_its_box_and_roles_are_its_assets(self):
        d = self.doc
        a = d.model('market-stall', 960, 0, 0, deg=90, scale=[1, 1, 1.5], flags={'floor': True})
        item = next(p for p in self.pieces().items if p['actor'] == a)
        self.assertEqual((item['kind'], item['cls'], item['how'], item['asset']), ('model', 'model', 'asset', 'market-stall'))
        want = turned_box([0, 128, 0, 256, 0, 96], 960, 0, 0, 90)
        for got, w in zip(item['box'], want):
            self.assertAlmostEqual(got, w, places=2)
        self.assertTrue(item['collides'])
        self.assertTrue(item['roles']['cover'])
        self.assertTrue(item['roles']['floor'])          # (the placement's flag over the asset's role: a deck)

    def test_overlap_and_support_take_models(self):
        import command_results
        import project_checks
        d = self.doc
        d.model('market-stall', 0, 0, 0, tag='one')
        d.model('market-stall', 10, 10, 0, tag='two')
        d.model('market-stall', 960, 960, 300, tag='high')
        result = command_results.Result('check project', 'yard')
        project_checks.check_overlaps(result, self.pieces(), [0, 0, 0])
        floors = [(48 + 96 * i, 48 + 96 * j, 0) for i in range(12) for j in range(12)]
        project_checks.check_support(result, self.pieces(), [0, 0, 0], floors)
        found = {(f['code'], f['message'].split(' ')[0]) for f in result.findings}
        self.assertIn('overlap', {c for c, _ in found})
        floats = [f for f in result.findings if f['code'] == 'floats']
        self.assertEqual(len(floats), 1)
        self.assertIn('high', floats[0]['message'])

    def floating(self, *under):
        """The `floats` errors of the support part for a top 192 square at 168 to 184 standing on `under`: [(x, y, z,
        size x, size y, height)] boxes made of the fixture's box model (128 by 256 by 64, from its low corner)."""
        import command_results
        import project_checks
        d = Doc(base(), self.scene, sf.kept_sources(), assets=self.assets)
        self.doc = d
        d.model('market-stall', 0, 0, 168, scale=[1.5, 0.75, 16 / 64], tag='top')
        for x, y, z, sx, sy, h in under:
            d.model('market-stall', x, y, z, scale=[sx / 128, sy / 256, h / 64], tag='under')
        result = command_results.Result('check project', 'yard')
        floors = [(48 + 96 * i, 48 + 96 * j, 0) for i in range(12) for j in range(12)]
        project_checks.check_support(result, self.pieces(), [0, 0, 0], floors)
        return [f['message'] for f in result.findings if f['code'] == 'floats']

    def test_a_top_on_thin_posts_stands(self):
        # (KB-204, F-981) a deck's top as a model of its own, 192 square at 168 to 184, on four post models 12 square
        # under its corners, their tops at its underside: no one post holds a fifth of its footprint, and the support
        # check called it floating, an error. Now what is under it holds it together: the box round the posts holds its
        # middle. (The test as recorded scaled the posts and the top as if the box model were 96 high: posts 112 high,
        # 56 short of the top's underside, which floats by any rule.)
        posts = [(x, y, 0, 12, 12, 168) for x in (0, 180) for y in (0, 180)]
        self.assertEqual(self.floating(*posts), [])
        # the other ways: the same posts 56 short of it; posts reaching it that stand on nothing themselves
        [words] = self.floating(*[(x, y, z, sx, sy, 112) for x, y, z, sx, sy, _ in posts])
        self.assertIn('top', words)
        self.assertIn('nothing under it for 168 units', words)
        # (those hang from the top, as a lamp from a ceiling, and hold it up no more than nothing: the top is said)
        [words] = self.floating(*[(x, y, 100, sx, sy, 68) for x, y, z, sx, sy, _ in posts])
        self.assertIn('(top) has nothing under it for 168 units', words)

    def test_a_top_on_one_column_under_its_middle_stands(self):
        self.assertEqual(self.floating((84, 84, 0, 24, 24, 168)), [])
        # the other way: the same column under one corner holds nothing up
        [words] = self.floating((0, 0, 0, 24, 24, 168))
        self.assertIn('nothing under its middle or along a whole side', words)

    def test_a_top_on_a_wall_along_one_edge_stands(self):
        self.assertEqual(self.floating((0, 0, 0, 192, 12, 168)), [])
        self.assertEqual(self.floating((0, 180, 0, 192, 12, 168)), [])
        self.assertEqual(self.floating((0, 0, 0, 12, 192, 168)), [])
        # the other ways: a stub of wall at the middle of one edge, and the wall 20 under it
        self.assertEqual(len(self.floating((72, 0, 0, 48, 12, 168))), 1)
        self.assertEqual(len(self.floating((0, 0, 0, 192, 12, 148))), 1)

    def test_a_top_with_nothing_under_it_floats(self):
        [words] = self.floating()
        self.assertIn('nothing under it for 168 units (the surface under it is at 0)', words)
        # (and one on two blocks that cover a fifth of it between them, off its middle and no side's length, stands:
        # before, one alone had to)
        self.assertEqual(self.floating((0, 0, 0, 64, 64, 168), (64, 0, 0, 64, 64, 168)), [])
        self.assertEqual(len(self.floating((0, 0, 0, 64, 64, 168))), 1)

    def test_a_tree_is_judged_by_its_trunk_not_its_crown(self):
        """A model whose collision is a trunk inside a crown (boxes of its own) overlaps what its trunk meets, and only
        a judging of what its crown reaches: a palm's crown over a wall is meant (the closing map's palm)."""
        import command_results
        import project_checks
        assets = store_with_models(self, 'market-stall', 'tree')
        record = copy.deepcopy(assets.model('tree')['record'])
        record['collision'] = dict(mode='own', boxes=[dict(centre=[64.0, 128.0, 32.0], size=[20.0, 20.0, 64.0])])
        assets.store.save('model', 'tree', record, expected=record['revision'])
        assets = model_assets.Assets(assets.root, assets.cache)
        d = Doc(base(), self.scene, sf.kept_sources(), assets=assets)
        d.model('tree', 0, 0, 0, tag='tree')                     # its drawn box 0..128 by 0..256, its trunk 54..74 by 118..138
        d.model('market-stall', 100, 0, 0, tag='stall')          # within the crown's box, clear of the trunk
        pieces = project_checks.Pieces(d.document(), None, None, d.tags, assets=assets)
        result = command_results.Result('check project', 'yard')
        project_checks.check_overlaps(result, pieces, [0, 0, 0])
        self.assertEqual([f['code'] for f in result.findings], ['overlap-drawn'], result.findings)
        self.assertEqual(result.findings[0]['level'], 'judge')
        self.assertIn('tree', result.findings[0]['message'])
        trunk = next(p for p in pieces.items if p['asset'] == 'tree')['solidBox']
        for got, want in zip(trunk, [54, 74, 118, 138, 0, 64]):
            self.assertAlmostEqual(got, want, places=3)
        # the stall moved onto the trunk: an overlap again
        d.model('market-stall', 40, 100, 0, tag='stall on the trunk')
        result = command_results.Result('check project', 'yard')
        project_checks.check_overlaps(result, project_checks.Pieces(d.document(), None, None, d.tags, assets=assets), [0, 0, 0])
        self.assertIn('overlap', [f['code'] for f in result.findings if f['level'] == 'error'])

    def test_a_missing_asset_is_named_and_nothing_crashes(self):
        import command_results
        import project_checks
        d = self.doc
        a = d.model('market-stall', 0, 0, 0, tag='stall')
        document = d.document()
        gone = store_with_models(self, 'water-tank')
        result = command_results.Result('check project', 'yard')
        data = dict(sf.scene_data(), lights=[], lightMetadata=dict(version=1, areaMatcher=1))
        project_checks.check_document(result, document, game_scene.Scene(data), assets=gone, key='yard')
        missing = [f for f in result.findings if f['code'] == 'model-missing']
        self.assertEqual(len(missing), 1, result.findings)
        self.assertIn('market-stall', missing[0]['message'])
        self.assertIn(game_scene.short(a), missing[0]['message'])
        self.assertIn('water-tank', missing[0]['message'])       # (the ids the workspace has)
        self.assertFalse([f for f in result.findings if f['code'] == 'part-failed'], result.findings)

    def test_inspect_and_the_diff_say_it_by_its_asset(self):
        import patch_ops
        import project_view
        d = self.doc
        d.model('market-stall', 960, 0, 0)
        before = copy.deepcopy(d.document())
        a = d.model('market-stall', 0, 0, 0, scale=[-1, 1, 1])
        after = d.document()
        record = next(r for r in after['added'] if r['actor'] == a)
        e = project_view.View(after, self.scene, assets=self.assets).added_entry(record)
        self.assertEqual(e.kind, 'made model')
        out = e.as_dict()
        self.assertEqual(out['model'], dict(asset='market-stall', revision=1, scale=[-1.0, 1.0, 1.0], hitPoints='none',
                                            name='Market Stall', current=1))
        self.assertIn('no hit points', e.line())
        self.assertIn('"Market Stall"', e.line())
        self.assertNotIn('durability', out)
        self.assertIsNotNone(out['box'])
        changes = patch_ops.diff(before, after)['changes']
        said = [c['text'] for c in changes if c['part'] == 'added']
        self.assertTrue(any('the model market-stall, revision 1, scale -1/1/1' in s for s in said), said)
        again = copy.deepcopy(after)
        next(r for r in again['added'] if r['actor'] == a)['generated']['scale'] = [2, 2, 2]
        said = [c['text'] for c in patch_ops.diff(after, again)['changes']]
        self.assertTrue(any('scale -1/1/1' in s and 'scale 2/2/2' in s for s in said), said)
        gone = project_view.View(after, self.scene, assets=store_with_models(self)).added_entry(record)
        self.assertIn('no model market-stall', gone.as_dict()['model']['missing'])

    def test_the_cover_audit_judges_a_model_over_its_cuts_and_warns_of_the_gap(self):
        import command_results
        import cover_checks
        d = self.doc
        a = d.model('market-stall', 10, 0, 0, tag='stall')
        b = d.model('market-stall', 480, 480, 0, tag='kiosk', flags={'cover': False})
        name = game_scene.short(a)
        # (the stall built as two cuts; its collision ends 42 units into the tile past its +X side)
        built = FakeBuilt([BuiltPiece(name + '_part1', [10, 74, 0, 256, 0, 64]),
                           BuiltPiece(name + '_part2', [74, 138, 0, 256, 0, 64]),
                           BuiltPiece(game_scene.short(b), [480, 608, 480, 736, 0, 64])])
        rows, passed = cover_checks.judged(built, self.pieces())
        row, = rows
        self.assertEqual(row['item']['actor'], a)
        self.assertEqual(len(row['built']), 2)
        self.assertEqual(row['box'], [10.0, 138.0, 0.0, 256.0, 0.0, 64.0])
        self.assertEqual(row['gaps'], [('+X', 42)])
        self.assertIn('kiosk', ' '.join(passed['its cover switched off']))
        result = command_results.Result('check cover', 'yard')
        cover_checks.report_audit(result, [dict(label=row['item']['label'], actor=a, block=None, gaps=row['gaps'], lacking=[],
                                                sides=4, tile=[0, 0, 0])], passed)
        gap, = [f for f in result.findings if f['code'] == 'cover-gap']
        self.assertEqual(gap['level'] if 'level' in gap else gap.get('kind'), 'warning')
        self.assertIn('42 units into the tile past its +X side', gap['message'])

    def test_with_no_build_the_check_forecasts_a_models_tiles_and_warns_of_a_gap(self):
        import command_results
        import project_checks
        d = self.doc
        # (128 by 256: placed on a tile corner, its +X side is 32 units into its tile and the next tile gets no cover)
        a = d.model('market-stall', 0, 0, 0, tag='stall')
        d.model('market-stall', 960, 0, 0, tag='kiosk', flags={'cover': False})
        result = command_results.Result('check project', 'yard')
        counts = project_checks.check_models(result, self.pieces(), [0, 0, 0])
        self.assertEqual(counts, dict(models=2, forecast=1, gaps=3))
        gaps = [f for f in result.findings if f['code'] == 'cover-gap']
        self.assertEqual(len(gaps), 3)
        self.assertTrue(all(f['actor'] == a and f['ways'] == ['-X'] for f in gaps))
        self.assertIn('forecast', gaps[0]['message'])
        # (on the tiles the game counts, a unit under the level volume's grid: KB-135)
        import re
        beside = [[float(v) for v in re.search(r'the tile beside (-?\d+), (-?\d+)', f['message']).groups()] for f in gaps]
        self.assertTrue(all(round(v + 1) % 96 == 48 for xy in beside for v in xy), beside)
        # (moved 32 units, both its sides are 64 into their tiles, within 88 of the next tiles' middles: cover)
        d2 = Doc(base(), self.scene, sf.kept_sources(), assets=self.assets)
        d2.model('market-stall', 32, 0, 0, tag='moved')
        result = command_results.Result('check project', 'yard')
        project_checks.check_models(result, project_checks.Pieces(d2.document(), None, None, d2.tags, assets=self.assets),
                                    [0, 0, 0])
        self.assertEqual([f for f in result.findings if f['code'] == 'cover-gap'], [])

    def test_the_drop_waits_for_a_models_mesh_where_the_page_says(self):
        import surface_drop
        self.assertIn("typeof viewer.modelMeshReady === 'function'", surface_drop.DROP)
        self.assertIn('unwaitedModels', surface_drop.DROP)



class Weight(unittest.TestCase):
    """What placed models add to a map: `check size`'s part read from the build's manifest (assetWeight, never worked
    out again), and `asset show`'s forecast of one placement before any build."""

    MANIFEST = dict(models=[dict(placement='a', asset='market-stall'), dict(placement='b', asset='market-stall'),
                            dict(placement='c', asset='water-tank')],
                    assetWeight=dict(version=1, disk=300000, memory=900000, assets=[
                        dict(kind='model', id='market-stall', disk=200000, memory=600000, bytes=dict(mesh=1, texture=2),
                             exports=[dict(kind='mesh', name='m', bytes=1, disk=1), dict(kind='mesh', name='m.b', collision=True,
                                                                                          bytes=1, disk=1),
                                      dict(kind='texture', name='t1', bytes=1, disk=1), dict(kind='texture', name='t2', bytes=1, disk=1),
                                      dict(kind='material', name='i', bytes=1, disk=1)]),
                        dict(kind='model', id='water-tank', disk=100000, memory=300000, bytes={}, exports=[])]))

    def test_the_size_part_reads_the_manifest(self):
        import weight_checks
        part = weight_checks.asset_part(self.MANIFEST, 3000000)
        self.assertEqual(part['diskEstimate'], 'standard-per-export')
        stall, tank = part['assets']
        self.assertEqual((stall['placements'], stall['meshes'], stall['textures'], stall['materials']), (2, 1, 2, 1))
        self.assertEqual((stall['disk'], stall['memory'], stall['share']), (200000, 600000, 0.0667))
        self.assertEqual((tank['placements'], part['disk'], part['memory'], part['share']), (1, 300000, 900000, 0.1))
        lines = weight_checks.asset_lines(part)
        self.assertIn('Your assets: 0.3 MB on disk (10.0% of the package) and 0.9 MB in the game\'s memory', lines[0])
        self.assertIn('model market-stall: 2 placement(s), 1 mesh(es), 2 texture(s): 0.2 MB on disk, 0.6 MB in memory', lines[1])
        self.assertIsNone(weight_checks.asset_part({}, 100))
        older = weight_checks.asset_part(dict(models=self.MANIFEST['models']), 100)
        self.assertEqual(older['unweighed'], ['market-stall', 'water-tank'])
        self.assertIn('no weight of them', weight_checks.asset_lines(older)[0])

    def test_a_material_from_pictures_is_counted_by_its_zones(self):
        """A material made from pictures goes on made pieces' zones, never as a placement: its line says the zones the
        Build put it on (its manifest's namedMaterials.pictured), not '0 placement(s), 0 mesh(es)' (the closing map's
        five materials read as unused before)."""
        import weight_checks
        manifest = dict(self.MANIFEST, namedMaterials=dict(pictured=[dict(asset='limewash', revision=1, zones=[[1, 'A'], [2, 'B'], [3, 'trim']])]))
        manifest['assetWeight'] = dict(manifest['assetWeight'], assets=manifest['assetWeight']['assets'] + [
            dict(kind='material', id='limewash', disk=50000, memory=70000, bytes={},
                 exports=[dict(kind='texture', name='c', bytes=1, disk=1), dict(kind='texture', name='n', bytes=1, disk=1)])])
        part = weight_checks.asset_part(manifest, 3000000)
        lime = part['assets'][-1]
        self.assertEqual((lime['kind'], lime['zones'], lime['placements']), ('material', 3, 0))
        self.assertNotIn('zones', part['assets'][0])
        lines = weight_checks.asset_lines(part)
        self.assertIn('material limewash: on 3 zone(s) of made pieces, 2 texture(s): 50 KB on disk, 70 KB in memory', lines[-1])
        self.assertIn('model market-stall: 2 placement(s), 1 mesh(es), 2 texture(s)', lines[1])

    def test_asset_show_forecasts_one_placement(self):
        import model_forecast
        import model_weight
        assets = store_with_models(self, 'market-stall')
        record, files, digest = assets.store.capture('model', 'market-stall')
        table, counted = model_forecast.forecast(record, files, digest, assets.cache)
        self.assertEqual(table['version'], model_weight.WEIGHT_VERSION)
        a, = table['assets']
        self.assertEqual(a['id'], 'market-stall')
        self.assertEqual(sorted({e['kind'] for e in a['exports']}), ['mesh', 'texture'])
        self.assertEqual((counted['meshes'], counted['textures'], counted['collision']), (1, 3, True))
        self.assertGreater(a['memory'], a['disk'])          # (compressed on disk; held whole in memory)
        self.assertTrue(all(e['name'].startswith('XComMapEdGeo.') for e in a['exports'] if e['kind'] == 'texture'))
        self.assertEqual(counted['instances'], 0)
        self.assertIn('material instance', counted['left'][0])
        # (with the control's data, each slot's material instance as long as it, its own name, the instances said)
        table, counted = model_forecast.forecast(record, files, digest, assets.cache, instance=bytes(range(256)) * 2)
        instances = [e for e in table['assets'][0]['exports'] if e['kind'] == 'material']
        self.assertEqual([e['bytes'] for e in instances], [512] * len(record['slots']))
        self.assertEqual(counted['instances'], len(record['slots']))
        self.assertFalse(any('material instance' in w for w in counted['left']))
        self.assertEqual(table['assets'][0]['memory'], a['memory'] + 512 * len(record['slots']))



class Proof(fx.Computer):
    """The map maker's proof of a build (map_runs.prove, contracts section 23) compares the models it was built with,
    its manifest's pinned table, with the workspace's assets now: a model edited since makes the build stale, named."""

    def test_a_model_edited_after_the_build_makes_it_stale(self):
        import json
        import types
        import asset_pins
        import map_runs
        from command_results import CONFLICT, Stop
        ws = self.workspace()
        store = asset_store.AssetStore(ws.settings()['assets'])
        store.import_model(box_model(), name='Market Stall', asset_id='market-stall', file_name='stall.glb')
        document = dict(added=[dict(actor='A_copy1', generated={'kind': 'model', 'version': 1,
                                                                'model': {'asset': 'market-stall', 'revision': 1}})])
        asset_pins.capture(store, document, self.home / 'pins')
        rows = json.loads((self.home / 'pins' / asset_pins.PINS).read_text(encoding='utf-8'))['rows']
        manifest = dict(project=dict(id='p', revision=1, sha256='a' * 64), source=dict(map='URB_Spine', sha256='b' * 64),
                        variant='Yard', attempt='1', quick=True, assets=dict(version=1, rows=rows))
        run = types.SimpleNamespace(name='0001', map=types.SimpleNamespace(ws=ws, key='yard'), record=dict(build=dict(
            identity=map_runs.manifest_identity(manifest), files={'Yard.upk': 'c' * 64}, mode='quick', variant='Yard')))
        map_runs.prove(run, manifest, {'Yard.upk': 'c' * 64})           # (as built: proven)
        self.assertEqual(map_runs.assets_changed(ws, manifest), [])
        record = store.load('model', 'market-stall')
        store.save('model', 'market-stall', dict(record, size=2.0), expected=record['revision'])
        with self.assertRaises(Stop) as stale:
            map_runs.prove(run, manifest, {'Yard.upk': 'c' * 64})
        self.assertEqual((stale.exception.status, stale.exception.code), (CONFLICT, 'stale-assets'))
        self.assertIn('market-stall', stale.exception.message)
        self.assertIn('mapmaker build yard --quick', stale.exception.next)
        # (a build of no model has no table: nothing to compare)
        self.assertEqual(map_runs.assets_changed(ws, dict(manifest, assets=None)), [])



def model_record(n, asset='market-stall', at=(96, 96, 0)):
    """A placed model as the editor saves one in a project (contracts section 26), on the Bar."""
    return {'id': '00000000-0000-4000-8000-0000000000%02d' % (90 + n), 'actor': P + 'XComLevelActor_2_copy%d' % (90 + n),
            'from': dict(package='URB_Bar', level='base', actor=P + 'XComLevelActor_2'),
            'components': [P + 'XComLevelActor_2.StaticMeshComponent_0'], 'location': list(at), 'rotation': [0, 0, 0],
            'prefab': None, 'partner': None, 'generated': {'kind': 'model', 'version': 1, 'model': {'asset': asset, 'revision': 1}}}


class Needs(unittest.TestCase):
    """What a project or prefab needs of the workspace's assets (project_needs' `asset` role). Which of its models a
    write to the user's editor would send to a library that lacks them is asked of that library
    (asset_transfers.library_check: tests/test_asset_transfers.py)."""

    def test_an_asset_is_a_need_and_a_models_hint_asks_for_no_map(self):
        import project_needs
        doc = sf.project_document(ID, added=[model_record(1), model_record(2), model_record(3, asset='water-tank'),
                                             dict(model_record(4), generated={'kind': 'model', 'version': 1, 'model': 'bad'})])
        rows = project_needs.requirements(doc)
        self.assertEqual([r['role'] for r in rows], ['base', 'asset', 'asset'])        # (no donor: URB_Bar is a hint only)
        stall = rows[1]
        self.assertEqual((stall['id'], stall['kind'], stall['revision'], stall['records'], stall['want']), ('market-stall', 'model', 1, 2, None))
        present = project_needs.judge_asset(stall, dict(state='ok', revision=3, digest='d' * 64))
        self.assertEqual((present['state'], present['digest']), ('present', 'd' * 64))
        self.assertIn('a Build takes the one held', present['why'])
        missing = project_needs.judge_asset(rows[2], dict(state='missing'))
        self.assertEqual(missing['state'], 'missing')
        self.assertIn('mapmaker asset import', missing['next'])
        self.assertIn('model-missing', missing['blocked'])
        self.assertEqual(project_needs.judge_asset(stall, dict(state='newer'))['state'], 'unavailable')
        prefab = dict(pieces=[{k: v for k, v in model_record(1).items() if k != 'id'}], donors=[])
        self.assertEqual([(r['role'], r['id']) for r in project_needs.requirements(prefab)], [('asset', 'market-stall')])

    def test_the_workspaces_assets_are_observed(self):
        import editor_reads
        import mapmaking_fixtures
        computer = mapmaking_fixtures.Computer('setUp')
        computer.setUp()
        self.addCleanup(computer.doCleanups)
        ws = computer.workspace()
        asset_store.AssetStore(ws.settings()['assets']).import_model(box_model(), name='Market Stall', asset_id='market-stall',
                                                                     file_name='stall.glb')
        seen = editor_reads.observe_assets(ws, [dict(kind='model', id='market-stall'), dict(kind='model', id='water-tank')])
        self.assertEqual((seen['market-stall']['state'], seen['market-stall']['revision']), ('ok', 1))
        self.assertEqual(len(seen['market-stall']['digest']), 64)
        self.assertEqual(seen['water-tank']['state'], 'missing')

    def test_a_missing_model_with_the_users_library_asked_is_fetched(self):
        import project_needs
        row, = project_needs.asset_requirements(dict(added=[model_record(1)]))
        missing = project_needs.judge_asset(row, dict(state='missing'), dict(state='ok', revision=4, digest='e' * 64,
                                                                            fetch='mapmaker asset fetch market-stall --editor'))
        self.assertEqual((missing['state'], missing['next']), ('missing', 'mapmaker asset fetch market-stall --editor'))
        self.assertIn('holds it at revision 4', missing['why'])
        present = project_needs.judge_asset(row, dict(state='ok', revision=1, digest='d' * 64),
                                            dict(state='none', offer='mapmaker asset import market-stall --editor --proposal'))
        self.assertEqual((present['state'], present['offer']), ('present', 'mapmaker asset import market-stall --editor --proposal'))
        self.assertIn('has none of it', present['why'])



import patch_fixtures as pf  # noqa: E402


class Publishing(pf.Steps, pf.TwoEditors):
    """publish, put and prefab import refuse a project or prefab that places a model neither the user's library nor the
    workspace has, naming it, with nothing written to the user's editor (two real editor servers on a made-up game).
    The offer that brings a workspace's model there is tests/test_asset_transfers.py's."""

    def test_publish_and_put_refuse_a_model_and_write_nothing(self):
        import uuid
        key, _ = self.made_here('Stalls %s' % uuid.uuid4().hex[:6], added=[model_record(1)])
        before = self.editor_files()
        for more in ((), ('--apply',)):
            code, answer = self.mm('publish', key, '--editor', self.editor_url, *more)
            self.assertNotEqual(code, 0, answer)
            self.assertEqual(answer['data']['code'], 'assets-not-in-library', answer)
            self.assertIn('market-stall', answer['summary'])
            self.assertIn('Nothing was written', answer['summary'])
            self.assertIn('mapmaker asset import <file> --id market-stall', answer['next'])
        self.assertEqual(self.editor_files(), before)
        key, project_id = self.published('Yard %s' % uuid.uuid4().hex[:6])
        self.edit(self.work, project_id, lambda doc: doc['added'].append(model_record(2, asset='water-tank')))
        before = self.editor_files()
        code, answer = self.mm('put', key, '--editor', self.editor_url)
        self.assertNotEqual(code, 0, answer)
        self.assertEqual(answer['data']['code'], 'assets-not-in-library', answer)
        self.assertIn('water-tank', answer['summary'])
        self.assertEqual(self.editor_files(), before)

    def test_prefab_import_refuses_a_model(self):
        import uuid
        from prefabs import PrefabStore
        prefab_id, name = str(uuid.uuid4()), 'Stall %s' % uuid.uuid4().hex[:6]
        document = pf.prefab(prefab_id, name)
        document['pieces'].append({k: v for k, v in model_record(1).items() if k != 'id'})
        PrefabStore(self.ws.prefabs).save(prefab_id, document, 0)
        before = self.editor_files()
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', self.editor_url)
        self.assertNotEqual(code, 0, answer)
        self.assertEqual(answer['data']['code'], 'assets-not-in-library', answer)
        self.assertIn('market-stall', answer['summary'])
        self.assertEqual(self.editor_files(), before)



STALLS = """\
def generate(ctx):
    d = ctx.doc
    d.model('market-stall', d.x(4), d.y(4), d.z(0), tag='stall')
    d.model('market-stall', d.x(8), d.y(4), d.z(0), deg=90, scale=[-1, 1, 1], tag='mirrored stall')
"""


class EndToEnd(fx.Computer):
    """An agent's run from a fresh workspace with the editor's own tools only, offline (a stand-in server, a made-up
    game): it imports a model, places it from a generator, checks the map, reads what it needs and what it weighs, and
    is refused clearly where it should be. The build and its proof are the pre-release run's (BuiltEndToEnd)."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, sf.Library())
        data = dict(sf.scene_data())
        data['objects'] = [dict(o, sourcePackage=sf.MAP, layer='base') for o in data['objects']]
        self.folder, _ = sf.make_map(self.ws, store=self.stand.projects, scene=data)

    def mm(self, *argv):
        with self.stand.serving():
            code, answer, err = sf.run_main(*argv, '--workspace', self.ws.root)
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err)
        return code, answer

    def generator(self, text):
        self.folder.generator.parent.mkdir(parents=True, exist_ok=True)
        self.folder.generator.write_text(text, encoding='utf-8', newline='\n')

    def test_import_place_check_and_be_refused(self):
        glb = self.home / 'downloads' / 'Market Stall.glb'
        glb.parent.mkdir()
        glb.write_bytes(box_model())
        code, answer = self.mm('asset', 'import', glb, '--id', 'market-stall')
        self.assertEqual(code, 0, answer)
        code, answer = self.mm('asset', 'show', 'market-stall')
        self.assertEqual(code, 0, answer)
        self.assertGreater(answer['data']['forecast']['memory'], 0)
        self.assertIn('One placement adds about', answer['summary'])
        # (a generator that names an id the workspace has not is refused with the ids it has)
        self.generator(STALLS.replace("'market-stall', d.x(4)", "'market-stal', d.x(4)"))
        code, answer = self.mm('generate', 'yard')
        self.assertNotEqual(code, 0, answer)
        self.assertIn('market-stall', json.dumps(answer))
        self.generator(STALLS)
        code, answer = self.mm('generate', 'yard')
        self.assertEqual(code, 0, answer)
        document = json.loads((self.ws.projects / 'Spine Yard.json').read_text(encoding='utf-8'))
        models = [r for r in document['added'] if (r.get('generated') or {}).get('kind') == 'model']
        self.assertEqual(len(models), 2)
        code, answer = self.mm('check', 'project', 'yard')
        self.assertNotIn('model-missing', [f['code'] for f in answer['findings']], answer)
        self.assertEqual(answer['data']['coverage']['pieces']['byHow'].get('asset'), 2, answer['data']['coverage'])
        code, answer = self.mm('inspect', 'yard')
        self.assertEqual(code, 0, answer)
        said = [e for e in answer['data']['entries'] if e.get('model')]
        self.assertEqual({e['model']['name'] for e in said}, {'Market Stall'})
        code, answer = self.mm('needs', 'yard')
        asset, = [r for r in answer['data']['needs'] if r['role'] == 'asset']
        self.assertEqual((asset['id'], asset['state'], asset['records']), ('market-stall', 'present', 2))
        self.assertFalse([r for r in answer['data']['needs'] if r['role'] == 'donor'])      # (a model asks for no map)
        # the asset gone from the workspace: named, nothing crashes, and needs says how to bring it back
        shutil.rmtree(asset_store.AssetStore(self.ws.settings()['assets']).place('model', 'market-stall'))
        code, answer = self.mm('check', 'project', 'yard')
        missing = [f for f in answer['findings'] if f['code'] == 'model-missing']
        self.assertEqual(len(missing), 2, answer['findings'])
        self.assertIn('market-stall', missing[0]['message'])
        code, answer = self.mm('needs', 'yard')
        asset, = [r for r in answer['data']['needs'] if r['role'] == 'asset']
        self.assertEqual(asset['state'], 'missing')
        self.assertIn('mapmaker asset import', asset['next'])



@unittest.skipUnless(os.environ.get('XCOM_PRE_RELEASE_TESTS'), 'a real quick build, run with --pre-release')
class BuiltEndToEnd(unittest.TestCase):
    """The same run on the selected install, in a scratch workspace on a test port: a New map places the model, it is
    compiled and built quick, `check size` says what it added, and the asset saved again since makes every check of
    that build a conflict naming it (stale-assets). Nothing of the user's is written; no game runs."""

    def setUp(self):
        import settings
        import workspace
        import workspace_server
        game, why = settings.game_install(settings.load_settings())
        if not game or settings.game_kind(game) not in ('lwr', 'ew'):
            self.skipTest('requires Enemy Within or Long War Rebalance (%s)' % why)
        for name in ('CB2_MP_Blank', 'URB_Bar'):
            if not (settings.game_cooked(game) / (name + '.upk')).is_file():
                self.skipTest('requires the blank stage and Bar on the selected install')
        if not fx.VENDOR.is_file() or workspace_server.port_taken(8794):
            self.skipTest('requires installed viewer files and test port 8794')
        tmp = tempfile.TemporaryDirectory(prefix='model-workspace-')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        workspace.init(self.home / 'work')
        self.ws = workspace.Workspace(self.home / 'work')
        self.addCleanup(workspace_server.stop, self.ws, wait=600)
        workspace_server.start(self.ws, ports=[8794])

    def command(self, *args, code=0):
        got, result, err = sf.run_main(*args, '--workspace', self.ws.root)
        self.assertEqual(got, code, '%s\n%s\n%s' % (args, str(result)[:1700], err[-1200:]))
        return result

    def test_build_and_proof(self):
        import map_runs
        glb = self.home / 'Market Stall.glb'
        glb.write_bytes(box_model())
        self.command('asset', 'import', glb, '--id', 'market-stall')
        self.command('blank', 'Stalls', '--key', 'stalls', '--size', '20', '20', '6')
        folder = map_runs.map_of(self.ws, 'stalls')
        folder.generator.write_text(STALLS, encoding='utf-8', newline='\n')
        self.command('generate', 'stalls')
        compiled = self.command('compile', 'stalls')
        self.assertNotIn('model-missing', [f['code'] for f in compiled['findings']], compiled['findings'])
        built = self.command('build', 'stalls', '--quick')
        self.assertEqual([a['id'] for a in built['data']['assets']], ['market-stall'])
        size = self.command('check', 'size', 'stalls')
        published = Path(built['data']['folder'])
        disk = sum(p.stat().st_size for p in published.rglob('*') if p.is_file())
        installed = sum(s for s, _ in size['data']['files'])
        for report in (built, size):
            self.assertEqual(report['data']['packageOptions'], dict(compact=True))
            self.assertEqual(report['data']['folderBytes'], disk)
            self.assertEqual(report['data']['packageBytes'], installed)
            self.assertEqual(report['data']['metadataBytes'], disk - installed)
        stall, = size['data']['assets']['assets']
        self.assertEqual((stall['id'], stall['placements']), ('market-stall', 2))
        self.assertGreater(stall['memory'], 0)
        self.assertIn('Your assets:', size['summary'])
        self.forecast_agrees(folder)
        runs = self.command('runs', 'stalls')
        self.assertEqual(runs['data']['runs'][0]['current'], True)
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        record = store.load('model', 'market-stall')
        store.save('model', 'market-stall', dict(record, size=1.5), expected=record['revision'])
        stale = self.command('check', 'size', 'stalls', code=3)
        self.assertEqual(stale['data']['code'], 'stale-assets')
        self.assertIn('market-stall', stale['summary'])
        runs = self.command('runs', 'stalls')
        self.assertFalse(runs['data']['runs'][0]['current'])
        self.assertTrue(runs['data']['runs'][0]['assetsChanged'])

    def forecast_agrees(self, folder):
        """The forecast of the project the build was made of and the Build's own measure agree within a tenth, on disk
        and in memory (asset_weight.py: the Build options window's box and the Build window's)."""
        import json
        import asset_weight
        run = sorted(p for p in folder.runs.iterdir() if (p / 'manifest.json').is_file())[-1]
        manifest = json.loads((run / 'manifest.json').read_text(encoding='utf-8'))
        document = json.loads((run / 'project.json').read_text(encoding='utf-8'))
        settings = self.ws.settings()
        # (the forecast of the same document after that build, as the Build options window asks it: each placement's
        # light from that build, the forecast's own mesh, collision, textures and the slots' material instances)
        instance = asset_weight.instance_bytes(settings.get('game'))
        self.assertIsNotNone(instance)
        box = asset_weight.forecast_box(asset_store.AssetStore(settings['assets']), settings['cache'], document, manifest,
                                        instance)
        self.assertEqual(box['light']['left'], 0, box['light'])
        measured = asset_weight.measured_box(manifest)
        self.assertEqual(box['parts']['material'], measured['parts']['material'])
        for k in ('disk', 'memory'):
            self.assertLessEqual(abs(box[k] - measured[k]), measured[k] / AGREE, (k, box[k], measured[k]))


if __name__ == '__main__':
    unittest.main()
