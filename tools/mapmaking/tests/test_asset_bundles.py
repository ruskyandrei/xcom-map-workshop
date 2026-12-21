"""Bundles of a workspace's assets through mapmaker (asset_bundle_commands.py; the asset library plan, 5 and 22.2): one
fresh workspace imports a model, places it in a prefab and exports both (the prefab with --with-assets, the model on its
own); a second, empty one imports the bundle and holds the same model, its mesh built to the same bytes, and the prefab
naming it; a conflict stops an import naming --keep-both and --replace, each of which then takes it; a prefab exported
without its models names them as left out; a bundle cut short is refused whole with nothing written. The user's own
asset library is never read or written. Every model is made by the test."""
import contextlib
import io
import json
from pathlib import Path
import sys
import uuid

import mapmaking_fixtures as fx
from mapmaking_fixtures import box_model
import mapmaker
import prefab_fixtures as pfx
import shared_fixtures as sf

import paths
paths.use('viewer', 'bake')
from prefabs import PrefabStore  # noqa: E402
from projects import ProjectStore  # noqa: E402
import asset_pins  # noqa: E402
import asset_store  # noqa: E402
import made_model  # noqa: E402

PL = 'TheWorld.PersistentLevel.'


def main_json(*argv):
    out, real = io.StringIO(), sys.stdout
    sys.stdout = out
    try:
        code = mapmaker.main([str(a) for a in argv] + ['--json'])
    finally:
        sys.stdout = real
    return code, json.loads(out.getvalue())


def files_of(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob('*')) if p.is_file()} if root.exists() else {}


class Bundles(fx.Computer):
    def setUp(self):
        super().setUp()
        self.a, self.b = self.workspace('first'), self.workspace('second')
        self.file = self.home / 'downloads' / 'Market Stall.glb'
        self.file.parent.mkdir()
        self.file.write_bytes(box_model())
        self.user_assets = self.user / 'assets'

    def run_in(self, ws, *argv):
        return main_json(*argv, '--workspace', ws.root)

    def test_asset_pack_discovery_and_preview_help(self):
        for command, phrases in [((), ['asset pack']), (('asset',), ['export', 'Workshop ZIP']),
                                 (('asset', 'export'), ['--select model/crate', '--preview', '--stamp', 'requiredBy']),
                                 (('asset', 'import'), ['data.plan.gameAssets', 'data.imported', '--keep-both'])]:
            text = io.StringIO()
            with contextlib.redirect_stdout(text), self.assertRaises(SystemExit) as stop:
                mapmaker.main([*command, '--help'])
            self.assertEqual(stop.exception.code, 0)
            for phrase in phrases:
                self.assertIn(phrase, ' '.join(text.getvalue().split()))

    def placed_prefab(self, ws, asset='market-stall', revision=1):
        piece = dict(actor=PL + 'Stall_copy1', **{'from': dict(package=pfx.DONOR, level='base', actor=PL + 'XComDestructibleActor_7')},
                     components=[PL + 'XComDestructibleActor_7.StaticMeshComponent_0'], location=[48.0, 48.0, 0.0],
                     rotation=[0, 0, 0], prefab=None, partner=None,
                     generated=dict(kind='model', version=1, model=dict(asset=asset, revision=revision)))
        doc = pfx.prefab_document(str(uuid.uuid4()), name='Market corner', pieces=[piece], buildings=[], tiles=(2, 2))
        PrefabStore(ws.prefabs).save(doc['id'], doc, 0)
        return doc['id']

    def built(self, ws, aid):
        """The model's mesh as the Build makes it from the workspace's assets."""
        store = asset_store.AssetStore(ws.assets)
        doc = dict(added=[dict(generated=dict(kind='model', version=1, model=dict(asset=aid, revision=store.load('model', aid)['revision'])))])
        pins = asset_pins.capture(store, doc, self.home / ('pins-' + ws.root.name))
        pins.cache = self.home / ('cache-' + ws.root.name)
        key = made_model.variant_key(pins.row('model', aid)['digest'], (1.0, 1.0, 1.0), 'boxes', 0.2)
        return made_model.build(pins.geometry(aid), (1.0, 1.0, 1.0), 0.2, 'boxes', key=key, cell=24)['mesh']

    def test_one_workspace_exports_and_an_empty_one_imports_and_builds(self):
        code, answer = self.run_in(self.a, 'asset', 'import', self.file)
        self.assertEqual(code, 0, answer)
        pid = self.placed_prefab(self.a)
        out = self.home / 'passed on' / 'corner.zip'
        code, answer = self.run_in(self.a, 'prefab', 'export', pid, '--with-assets', '--out', out)
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertTrue(out.is_file())
        self.assertEqual([c['kind'] for c in answer['data']['manifest']['contents']], ['model', 'prefab'])
        # (the same content, the same bytes)
        again = self.home / 'passed on' / 'again.zip'
        self.run_in(self.a, 'prefab', 'export', pid, '--with-assets', '--out', again)
        self.assertEqual(again.read_bytes(), out.read_bytes())
        code, answer = self.run_in(self.b, 'asset', 'import', out, '--preview')
        self.assertEqual(code, 0, answer)
        self.assertEqual([(r['id'], r['state']) for r in answer['data']['plan']['models']], [('market-stall', 'add')])
        self.assertEqual(files_of(self.b.assets / 'models'), {})
        code, answer = self.run_in(self.b, 'asset', 'import', out)
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertEqual([o['action'] for o in answer['data']['imported']], ['add', 'add'])
        code, shown = self.run_in(self.b, 'asset', 'show', 'market-stall')
        self.assertEqual(code, 0, shown)
        self.assertEqual(shown['data']['digest'], asset_store.AssetStore(self.a.assets).capture('model', 'market-stall')[2])
        self.assertEqual(PrefabStore(self.b.prefabs).load(pid)['pieces'][0]['generated']['model'],
                         dict(asset='market-stall', revision=1))
        self.assertEqual(self.built(self.b, 'market-stall'), self.built(self.a, 'market-stall'))
        code, checked = self.run_in(self.b, 'asset', 'check', 'market-stall')
        self.assertEqual(code, 0, checked)
        # (taken again: the same, nothing written)
        before = files_of(self.b.assets / 'models')
        code, answer = self.run_in(self.b, 'asset', 'import', out)
        self.assertEqual((code, [o['action'] for o in answer['data']['imported']]), (0, ['same', 'same']), answer)
        self.assertEqual(files_of(self.b.assets / 'models'), before)
        self.assertFalse(self.user_assets.exists())

    def test_a_conflict_is_named_then_kept_both_or_replaced(self):
        self.run_in(self.a, 'asset', 'import', self.file)
        code, answer = self.run_in(self.a, 'asset', 'export', 'market-stall')
        self.assertEqual(code, 0, answer)
        bundle = Path(answer['data']['file'])
        self.assertEqual(bundle.parent, self.a.root / 'bundles')
        other = self.home / 'downloads' / 'Other.glb'
        other.write_bytes(box_model(size=(1.0, 1.0, 1.0)))
        self.run_in(self.b, 'asset', 'import', other, '--id', 'market-stall')
        before = files_of(self.b.assets / 'models')
        code, answer = self.run_in(self.b, 'asset', 'import', bundle)
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'bundle-conflict'), answer)
        self.assertIn('--keep-both', answer['next'])
        self.assertIn('--replace', answer['next'])
        self.assertEqual(files_of(self.b.assets / 'models'), before)
        code, answer = self.run_in(self.b, 'asset', 'import', bundle, '--keep-both')
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['imported'][0], dict(kind='model', id='market-stall-2', source='market-stall', revision=1,
                                                             action='kept both'))
        code, answer = self.run_in(self.b, 'asset', 'import', bundle, '--replace')
        # (its content is in the workspace now as market-stall-2: the same content under another id, used, not written)
        self.assertEqual((code, answer['data']['imported'][0]['action']), (0, 'reuse'), answer)
        store = asset_store.AssetStore(self.b.assets)
        store.delete('model', 'market-stall-2')
        code, answer = self.run_in(self.b, 'asset', 'import', bundle, '--replace')
        self.assertEqual((code, answer['data']['imported'][0]['action'], store.load('model', 'market-stall')['revision']),
                         (0, 'replaced', 2), answer)

    def test_pack_export_rechecks_dependencies_and_preserves_the_destination(self):
        source = asset_store.AssetStore(self.a.assets)
        source.import_model(box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        sf.save_material(source, 'paint')
        code, bound = self.run_in(self.a, 'asset', 'set', 'crate', '--material', '1=paint')
        self.assertEqual(code, 0, bound)
        path = self.home / 'existing.zip'
        path.write_bytes(b'prior export')
        command = ('asset', 'export', '--select', 'model/crate', '--out', path)
        code, preview = self.run_in(self.a, *command, '--preview')
        self.assertEqual(code, 0, preview)
        code, changed = self.run_in(self.a, 'asset', 'set', 'paint', '--type', 'material', '--repeat', '128x64')
        self.assertEqual(code, 0, changed)
        code, result = self.run_in(self.a, *command, '--stamp', preview['data']['stamp'])
        self.assertEqual((code, result['data']['code']), (3, 'changed'), result)
        self.assertIn('--preview', result['next'])
        self.assertEqual(path.read_bytes(), b'prior export')
        source.delete('material', 'paint')
        code, result = self.run_in(self.a, *command)
        self.assertNotEqual(code, 0, result)
        self.assertEqual(result['data']['where'], 'material/paint')
        self.assertEqual(result['data']['requiredBy'], ['model/crate'])
        self.assertEqual(path.read_bytes(), b'prior export')

    def test_material_only_pack_points_at_the_resolved_selection_and_verifies_reused_files(self):
        source, dest = (asset_store.AssetStore(ws.assets) for ws in (self.a, self.b))
        sf.save_material(source, 'limewash')
        sf.save_material(source, 'blue-dado', colour=(10, 70, 110))
        sf.save_material(dest, 'existing')
        code, pack = self.run_in(self.a, 'asset', 'export', '--select', 'material/limewash', '--select', 'material/blue-dado')
        self.assertEqual(code, 0, pack)
        path = Path(pack['data']['file'])
        code, result = self.run_in(self.b, 'asset', 'import', path)
        self.assertEqual(code, 0, result)
        self.assertEqual(result['next'], 'mapmaker asset show existing --type material')
        self.assertEqual(dest.capture('material', 'blue-dado')[2], source.capture('material', 'blue-dado')[2])
        (dest.place('material', 'existing') / 'colour.png').write_bytes(b'damaged')
        for flags in [('--preview',), ()]:
            code, result = self.run_in(self.b, 'asset', 'import', path, *flags)
            self.assertNotEqual(code, 0, result)
            self.assertNotEqual(result['data']['code'], 'internal', result)
            self.assertIn('material/existing', result['summary'])

    def test_selection_requires_kind_and_id_and_stays_separate_from_single_export(self):
        for flags in [(), ('--select', 'crate'), ('--select', 'prefab/table'), ('--select', 'model/../crate'),
                      ('crate', '--select', 'model/crate'), ('--select', 'material/paint', '--type', 'material'),
                      ('--select', 'model/crate', '--out', self.home / 'archive.txt'), ('crate', '--stamp', 'abc')]:
            with self.subTest(flags=flags):
                code, result = self.run_in(self.a, 'asset', 'export', *flags)
                self.assertEqual((code, result['status']), (2, 'usage'), result)
                self.assertTrue(result['next'])
        self.assertFalse((self.a.root / 'bundles').exists())

    def test_explicit_kind_separates_same_id_and_a_dependency_is_included_only_once(self):
        source = asset_store.AssetStore(self.a.assets)
        source.import_model(box_model(), name='Cart', asset_id='cart', file_name='cart.glb')
        sf.save_material(source, 'cart')
        code, bound = self.run_in(self.a, 'asset', 'set', 'cart', '--material', '1=cart')
        self.assertEqual(code, 0, bound)
        code, pack = self.run_in(self.a, 'asset', 'export', '--select', 'model/cart', '--select', 'material/cart',
                                 '--select', 'model/cart', '--preview')
        self.assertEqual(code, 0, pack)
        self.assertEqual(pack['data']['selected'], ['model/cart', 'material/cart'])
        self.assertEqual(len(pack['data']['contents']), 2)
        self.assertFalse(Path(pack['data']['file']).exists())

    def test_material_preview_names_models_and_saved_maps_and_prefabs_using_them(self):
        source, dest = (asset_store.AssetStore(ws.assets) for ws in (self.a, self.b))
        sf.save_material(source, 'paint', colour=(210, 90, 80))
        sf.save_material(dest, 'paint', colour=(10, 40, 80))
        dest.import_model(box_model(), name='Box', asset_id='box', file_name='box.glb')
        record = dest.load('model', 'box')
        record['slots'][0]['material'] = dict(asset='paint', revision=1)
        dest.save('model', 'box', record, expected=1)
        pid = self.placed_prefab(self.b, 'box', revision=2)
        piece = PrefabStore(self.b.prefabs).load(pid)['pieces'][0]
        mid = str(uuid.uuid4())
        ProjectStore(self.b.projects).save(mid, pfx.project_document(mid, added=[dict(piece, id=str(uuid.uuid4()))]), 0)
        code, exported = self.run_in(self.a, 'asset', 'export', 'paint', '--type', 'material')
        self.assertEqual(code, 0, exported)
        code, preview = self.run_in(self.b, 'asset', 'import', exported['data']['file'], '--preview')
        self.assertEqual(code, 0, preview)
        uses = preview['data']['plan']['materials'][0]['uses']
        self.assertEqual(uses['models'], ['box'])
        self.assertEqual(uses['projects'], [dict(id=mid, name='Prefab Plaza', placements=1)])
        self.assertEqual(uses['prefabs'], [dict(id=pid, name='Market corner', placements=1)])
        self.assertEqual(dest.load('material', 'paint')['revision'], 1)

    def test_a_prefab_with_only_a_picture_material_offers_and_carries_it(self):
        source = asset_store.AssetStore(self.a.assets)
        sf.save_material(source, 'sand')
        pid = str(uuid.uuid4())
        doc = pfx.prefab_document(pid, name='Step', pieces=[sf.ground_piece('sand')], buildings=[], tiles=(2, 2))
        PrefabStore(self.a.prefabs).save(pid, doc, 0)
        code, plain = self.run_in(self.a, 'prefab', 'export', pid)
        self.assertEqual(code, 0, plain)
        self.assertIn('--with-assets', plain['next'])
        self.assertEqual([m['id'] for m in plain['data']['missing']], ['sand'])
        self.assertIn('1 material', plain['summary'])
        code, bundle = self.run_in(self.a, 'prefab', 'export', pid, '--with-assets')
        self.assertEqual(code, 0, bundle)
        self.assertIn('1 material', bundle['summary'])
        self.assertNotIn('0 model', bundle['summary'])
        self.assertEqual([c['kind'] for c in bundle['data']['manifest']['contents']], ['material', 'prefab'])
        code, imported = self.run_in(self.b, 'asset', 'import', bundle['data']['file'])
        self.assertEqual(code, 0, imported)
        self.assertEqual(asset_store.AssetStore(self.b.assets).load('material', 'sand')['id'], 'sand')
        self.assertEqual(PrefabStore(self.b.prefabs).load(pid)['pieces'], doc['pieces'])

    def test_a_prefab_alone_names_its_models_and_a_cut_bundle_is_refused_whole(self):
        self.run_in(self.a, 'asset', 'import', self.file)
        pid = self.placed_prefab(self.a)
        code, answer = self.run_in(self.a, 'prefab', 'export', pid)
        self.assertEqual(code, 0, answer)
        self.assertTrue(answer['data']['file'].endswith('.json'))
        self.assertEqual([f['code'] for f in answer['findings'] if f['code'] == 'left-out'], ['left-out'])
        self.assertIn('--with-assets', answer['next'])
        code, answer = self.run_in(self.a, 'asset', 'export', 'market-stall')
        cut = self.home / 'cut.zip'
        data = Path(answer['data']['file']).read_bytes()
        cut.write_bytes(data[:len(data) // 2])
        code, answer = self.run_in(self.b, 'asset', 'import', cut)
        self.assertNotEqual(code, 0)
        self.assertEqual(answer['data']['code'], 'bundle-zip', answer)
        self.assertTrue(answer['next'])
        self.assertEqual(files_of(self.b.assets / 'models'), {})
