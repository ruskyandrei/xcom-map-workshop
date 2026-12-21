"""Work passed whole between two workspaces through mapmaker (asset_bundle_commands.py; the asset library plan, 5 and
22.2; stage M5), as an agent passes it: from a workspace's assets to a second, empty one, a model and its wreck
imported as a pair (`asset import` makes the pair), a material made from pictures alone (`--type material`), a saved
look with the material it names (`--type look`), and a prefab holding a placed model whose slot is bound to a library
material and a made wall whose face names the same material and whose trims name another look's side (`prefab export
--with-assets`); in the second each is shown and checked by `mapmaker asset show|check`, and placed or given and built
to the same bytes as in the first (the compile and the Build's generators: shared_fixtures.built_offline). A conflict
stops an import with nothing written, and a bundle whose path leaves it is refused whole. The user's own asset library
is never read or written. Every model and picture is made by the test."""
import io
import json
from pathlib import Path
import sys
import uuid
import zipfile

import mapmaking_fixtures as fx
import mapmaker
import prefab_fixtures as pfx

import paths
paths.use('viewer', 'bake', 'editor')
import shared_fixtures as sf  # noqa: E402
import asset_pins  # noqa: E402
import asset_store  # noqa: E402
import compiler  # noqa: E402
import look_writes  # noqa: E402
from prefabs import PrefabStore  # noqa: E402

PL = 'TheWorld.PersistentLevel.'
BAR_A = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                  tall='repeat', openings=[], seed=2, look=dict(mesh=BAR_B, measure=1)))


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


def bare(record):
    return {k: v for k, v in record.items() if k != 'files'}


class TwoWorkspaces(fx.Computer):
    def setUp(self):
        super().setUp()
        self.a, self.b = self.workspace('first'), self.workspace('second')
        self.store_a = asset_store.AssetStore(self.a.assets)
        self.store_b = asset_store.AssetStore(self.b.assets)
        self.serial = 0

    def run_in(self, ws, *argv):
        return main_json(*argv, '--workspace', ws.root)

    def passed(self, *export):
        """A bundle exported from the first workspace (`export`: the command's words) and imported into the second:
        the import's answer."""
        code, answer = self.run_in(self.a, *export)
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        bundle = Path(answer['data']['file'])
        code, answer = self.run_in(self.b, 'asset', 'import', bundle)
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        return answer

    def built(self, ws, added=(), pieces=None):
        """What the Build makes of `added` (or a prefab's `pieces`) from the workspace's assets: digests."""
        self.serial += 1
        store = asset_store.AssetStore(ws.assets)
        doc = sf.compile_document(added, pieces)
        pins = asset_pins.capture(store, doc, self.home / ('pins-%d' % self.serial))
        spec, report = compiler.compile_project(doc, sf.compile_scene(), assets=pins)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(report['leftOut'], [])
        self.assertFalse([w for w in report['warnings'] if w['code'].endswith('-missing')], report['warnings'])
        return sf.built_offline(spec, pins, self.home / ('cache-' + ws.root.name))

    def shown(self, aid, kind='model'):
        code, shown = self.run_in(self.b, 'asset', 'show', aid, '--type', kind)
        self.assertEqual(code, 0, shown)
        code, checked = self.run_in(self.b, 'asset', 'check', aid, '--type', kind)
        self.assertEqual(code, 0, checked)
        return shown

    def test_a_model_and_its_wreck_imported_as_a_pair(self):
        file = self.home / 'downloads' / 'Cart.glb'
        file.parent.mkdir()
        file.write_bytes(sf.pair_model())
        code, answer = self.run_in(self.a, 'asset', 'import', file)
        self.assertEqual(code, 0, answer)
        self.assertEqual(sorted(r['id'] for r in self.store_a.list('model')), ['cart', 'cart-wreck'])
        code, preview = self.run_in(self.a, 'asset', 'export', 'cart', '--preview')
        self.assertEqual(code, 0, preview)
        path = Path(preview['data']['file'])
        self.assertEqual(path.name, 'Cart.zip')
        self.assertFalse(path.exists())
        answer = self.passed('asset', 'export', 'cart')
        self.assertEqual(path.stat().st_size, preview['data']['bytes'])
        self.assertEqual(sorted((o['id'], o['action']) for o in answer['data']['imported']), [('cart', 'add'), ('cart-wreck', 'add')])
        self.assertEqual(self.store_b.load('model', 'cart')['breaks']['wreck'], dict(asset='cart-wreck', revision=1))
        self.assertIn('cart-wreck', ' '.join(self.shown('cart')['data'].get('breaksWords') or [self.shown('cart')['summary']]))
        added = [sf.placed_model('Cart_copy1', 'cart')]
        self.assertEqual(self.built(self.b, added), self.built(self.a, added))

    def test_reviewed_pack_of_saved_assets_builds_in_an_empty_workspace(self):
        self.store_a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        sf.save_material(self.store_a, 'paint', colour=(12, 32, 68))
        sf.save_material(self.store_a, 'tile')
        code, answer = self.run_in(self.a, 'asset', 'set', 'crate', '--material', '1=tile')
        self.assertEqual(code, 0, answer)
        face = dict(surface=dict(material=dict(asset='tile', revision=1)))
        self.store_a.save('look', 'brick', dict(name='Brick', tags=[], origin=dict(how='made'), licence=None,
                          credits=None, piece='wall', setting='Urban',
                          choices=dict(look=dict(mesh=BAR_B, measure=1), sides={'A': face})), expected=0)
        out = self.home / 'out' / 'yard.zip'
        select = ('asset', 'export', '--select', 'model/crate', '--select', 'material/paint', '--select', 'look/brick')
        code, preview = self.run_in(self.a, *select, '--preview', '--out', out)
        self.assertEqual(code, 0, preview)
        self.assertFalse(out.parent.exists())
        data = preview['data']
        self.assertEqual(data['selected'], ['model/crate', 'material/paint', 'look/brick'])
        self.assertEqual(data['bundleVersion'], 1)
        self.assertEqual(len(data['contents']), 4)
        row = next(r for r in data['contents'] if r['id'] == 'tile')
        self.assertCountEqual(row['requiredBy'], ['model/crate', 'look/brick'])
        self.assertIn(data['stamp'], preview['next'])
        code, exported = self.run_in(self.a, *select, '--stamp', data['stamp'], '--out', out)
        self.assertEqual(code, 0, exported)
        self.assertEqual(out.stat().st_size, data['zipBytes'])
        code, check = self.run_in(self.b, 'asset', 'import', out, '--preview')
        self.assertEqual(code, 0, check)
        self.assertEqual(check['data']['selected'], data['selected'])
        self.assertEqual(check['data']['plan']['gameAssets'], [BAR_B])
        self.assertFalse(self.store_b.list())
        code, answer = self.run_in(self.b, 'asset', 'import', out)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['next'], 'mapmaker asset show crate')
        self.assertEqual(len(answer['data']['imported']), 4)
        for aid, kind in [('crate', 'model'), ('paint', 'material'), ('brick', 'look')]:
            self.shown(aid, kind)
        results = []
        for ws, store in [(self.a, self.store_a), (self.b, self.store_b)]:
            wall = look_writes.given(store, dict(look='brick', targets=[WALL]))['applied'][0]['generated']
            revision = store.load('model', 'crate')['revision']
            results.append(self.built(ws, [sf.placed_model('Crate_copy1', 'crate', revision=revision),
                                          sf.made_piece(wall, 'Wall_copy2', at=(0., 600., 0.))]))
        self.assertEqual(results[0], results[1])
        self.assertFalse((self.user / 'assets').exists())

    def test_several_looks_share_a_material_and_keep_both_remaps_every_look(self):
        sf.pack_library(self.store_a)
        sf.save_material(self.store_b, 'paint', colour=(35, 90, 10))
        code, pack = self.run_in(self.a, 'asset', 'export', '--select', 'look/wall-a', '--select', 'look/wall-b',
                                 '--select', 'model/crate')
        self.assertEqual(code, 0, pack)
        self.assertEqual(pack['data']['bundleVersion'], 2)
        path = Path(pack['data']['file'])
        code, result = self.run_in(self.b, 'asset', 'import', path)
        self.assertEqual((code, result['data']['code']), (3, 'bundle-conflict'), result)
        self.assertEqual(self.store_b.list('look'), [])
        code, result = self.run_in(self.b, 'asset', 'import', path, '--keep-both')
        self.assertEqual(code, 0, result)
        self.assertEqual(result['next'], 'mapmaker asset show wall-a --type look')
        crate = self.store_b.load('model', 'crate')
        self.assertEqual(crate['slots'][0]['material'], dict(asset='paint-2', revision=1))
        self.assertEqual(crate['breaks']['wreck'], dict(asset='debris', revision=1))
        self.assertEqual(self.store_b.load('model', 'debris')['slots'][0]['material'], dict(asset='soot', revision=1))
        for aid, side in [('wall-a', 'A'), ('wall-b', 'B')]:
            record = self.store_b.load('look', aid)
            ref = record['choices']['sides'][side]['surface']['material']
            self.assertEqual(ref, dict(asset='paint-2', revision=1))
        code, again = self.run_in(self.b, 'asset', 'import', path)
        self.assertEqual(code, 0, again)
        self.assertCountEqual([r['action'] for r in again['data']['imported']], ['reuse'] + ['same'] * 5)

    def test_a_material_alone_and_a_look_with_the_material_it_names(self):
        sf.save_material(self.store_a, 'sand', 'Sand', surface='sand', repeat=[256, 256])
        answer = self.passed('asset', 'export', 'sand', '--type', 'material')
        self.assertEqual([(o['kind'], o['id'], o['action']) for o in answer['data']['imported']], [('material', 'sand', 'add')])
        self.assertEqual(self.shown('sand', 'material')['data']['digest'], self.store_a.capture('material', 'sand')[2])
        added = [sf.made_piece(dict(WALL, wall=dict(WALL['wall'], sides=dict(A=dict(surface=dict(material=dict(asset='sand', revision=1)))))),
                               'Wall_copy1')]
        self.assertEqual(self.built(self.b, added), self.built(self.a, added))
        # a look naming a second material, which comes with it
        sf.save_material(self.store_a, 'dune', 'Dune', colour=(210, 180, 120), surface='sand')
        choices = dict(look=dict(mesh=BAR_B, measure=1),
                       sides={'A': {'surface': {'material': {'asset': 'dune', 'revision': 1}}},
                              'B': {'base': {'look': {'mesh': BAR_A, 'measure': 1}, 'side': 'B'}, 'trims': 'none'}},
                       fragments='smaller')
        self.store_a.save('look', 'dune-wall', dict(name='Dune wall', tags=[], origin=dict(how='made'), licence=None,
                                                    credits=None, piece='wall', setting='Urban', choices=choices), expected=0)
        answer = self.passed('asset', 'export', 'dune-wall', '--type', 'look')
        self.assertEqual([(o['kind'], o['id'], o['action']) for o in answer['data']['imported']],
                         [('material', 'dune', 'add'), ('look', 'dune-wall', 'add')])
        self.shown('dune-wall', 'look')
        target = dict(WALL, wall={k: v for k, v in WALL['wall'].items() if k != 'look'})
        given = [look_writes.given(s, dict(look='dune-wall', targets=[target]))['applied'][0]['generated']
                 for s in (self.store_a, self.store_b)]
        self.assertEqual(given[0], given[1])
        added = [sf.made_piece(given[1], 'Wall_copy1')]
        self.assertEqual(self.built(self.b, added), self.built(self.a, added))

    def test_a_prefab_with_a_bound_model_and_a_wall_sharing_its_material(self):
        self.store_a.import_model(sf.box_model(size=(1.0, 2.5, 1.0)), name='Kiosk', asset_id='kiosk', file_name='kiosk.glb')
        sf.save_material(self.store_a, 'tile', 'Blue tile', colour=(40, 70, 160), surface='tile', repeat=[128, 128])
        code, answer = self.run_in(self.a, 'asset', 'set', 'kiosk', '--material', '1=tile')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.store_a.load('model', 'kiosk')['slots'][0]['material'], dict(asset='tile', revision=1))
        made = dict(WALL, wall=dict(WALL['wall'], sides=dict(A=dict(surface=dict(material=dict(asset='tile', revision=1))),
                                                             B=dict(trims=dict(look=dict(mesh=BAR_A, measure=1), side='A')))))
        pieces = [dict(sf.placed_model('Kiosk_copy1', 'kiosk', revision=2), location=[96.0, 48.0, 0.0], rotation=[0, 0, 0],
                       prefab=None, partner=None, components=[PL + 'XComLevelActor_1.StaticMeshComponent_0'],
                       **{'from': dict(package='URB_Bar', level='base', actor=PL + 'XComLevelActor_1')}),
                  dict(sf.made_piece(made, 'Wall_copy2', at=(0.0, 600.0, 0.0)), rotation=[0, 0, 0], prefab=None, partner=None,
                       components=[PL + 'XComFracLevelActor_11.StaticMeshComponent_0'])]
        pid = str(uuid.uuid4())
        doc = pfx.prefab_document(pid, name='Kiosk corner', pieces=pieces, buildings=[], tiles=(8, 8))
        PrefabStore(self.a.prefabs).save(pid, doc, 0)
        out = self.home / 'passed on' / 'corner.zip'
        code, answer = self.run_in(self.a, 'prefab', 'export', pid, '--with-assets', '--out', out)
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertEqual([(c['kind'], c['id']) for c in answer['data']['manifest']['contents']],
                         [('model', 'kiosk'), ('material', 'tile'), ('prefab', pid)])
        code, answer = self.run_in(self.b, 'asset', 'import', out)
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertEqual(sorted((o['kind'], o['action']) for o in answer['data']['imported']),
                         [('material', 'add'), ('model', 'add'), ('prefab', 'add')])
        self.shown('kiosk')
        theirs, mine = PrefabStore(self.a.prefabs).load(pid), PrefabStore(self.b.prefabs).load(pid)
        self.assertEqual(mine['pieces'][0]['generated']['model'], dict(asset='kiosk', revision=1))
        strip = lambda p: [{k: v for k, v in x.items() if k != 'id'} for x in p]   # noqa: E731
        built = self.built(self.b, pieces=strip(mine['pieces']))
        self.assertEqual(built, self.built(self.a, pieces=strip(theirs['pieces'])))
        self.assertEqual(sorted(built['meshes']), ['Kiosk_copy1', 'Wall_copy2'])
        # (taken again: the same, nothing written)
        before = files_of(self.b.assets)
        code, answer = self.run_in(self.b, 'asset', 'import', out)
        self.assertEqual((code, sorted(o['action'] for o in answer['data']['imported'])), (0, ['same', 'same', 'same']), answer)
        self.assertEqual({k: v for k, v in files_of(self.b.assets).items() if not k.startswith('.workshop/')},
                         {k: v for k, v in before.items() if not k.startswith('.workshop/')})
        self.assertFalse((self.user / 'assets').exists())

    def test_a_conflict_writes_nothing_and_a_path_out_of_the_bundle_is_refused(self):
        sf.save_material(self.store_a, 'sand', 'Sand', surface='sand')
        code, answer = self.run_in(self.a, 'asset', 'export', 'sand', '--type', 'material')
        bundle = Path(answer['data']['file'])
        sf.save_material(self.store_b, 'sand', 'Sand', colour=(20, 20, 20), surface='sand')
        before = files_of(self.b.assets)
        code, answer = self.run_in(self.b, 'asset', 'import', bundle)
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'bundle-conflict'), answer)
        self.assertEqual(files_of(self.b.assets), before)
        code, answer = self.run_in(self.b, 'asset', 'import', bundle, '--keep-both')
        self.assertEqual((code, answer['data']['imported'][0]['id']), (0, 'sand-2'), answer)
        self.assertEqual(self.store_b.capture('material', 'sand-2')[2], self.store_a.capture('material', 'sand')[2])
        # (a bundle naming a path out of itself: refused whole, nothing written)
        with zipfile.ZipFile(bundle) as z:
            entries = [(i.filename, z.read(i)) for i in z.infolist()]
        manifest = json.loads(dict(entries)['bundle.json'])
        f = next(f for f in manifest['contents'][0]['files'] if f['path'].endswith('colour.png'))
        old, f['path'] = f['path'], '../../outside.png'
        bad = self.home / 'bad.zip'
        with zipfile.ZipFile(bad, 'w') as z:
            for name, data in entries:
                z.writestr(f['path'] if name == old else name, json.dumps(manifest).encode() if name == 'bundle.json' else data)
        before = files_of(self.b.assets)
        code, answer = self.run_in(self.b, 'asset', 'import', bad)
        self.assertNotEqual(code, 0)
        self.assertEqual(answer['data']['code'], 'bundle-name', answer)
        self.assertEqual(files_of(self.b.assets), before)
        self.assertFalse((self.home / 'outside.png').exists())
