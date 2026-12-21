"""What the user's assets add to a map (asset_weight.py; the asset library plan, 10.8): one module for the forecast before
a Build and the measured box after it. The forecast of a document counts each asset's variants once a scale, its
textures once, takes a placement's light from the last Build where that placement is the same there and leaves the
rest out (counted); the measured box is the manifest's table, never weighed again, with the map's share and the
change since the build before; past WARN_MEMORY the box names the heaviest asset and its cheapest remedy; the routes
answer one asset's weight and a document's forecast. (That the forecast and a real Build's measure agree within a
tenth is the map maker's built check: tools/mapmaking/tests/test_placed_models.py BuiltEndToEnd, run with
--pre-release where an install is set.)"""
import json
import shutil
import sys
import tempfile
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_weight  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402


def placed(pid, asset, scale=None, revision=1):
    g = dict(kind='model', version=1, model=dict(asset=asset, revision=revision))
    if scale:
        g['scale'] = scale
    return dict(id=pid, actor=f'A_{pid}', generated=g)


class Forecast(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='asset-weight-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        self.cache = self.root / 'cache'
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.store.import_model(sf.box_model(size=(1, 1, 1), pictures=False), name='Post', asset_id='post', file_name='post.glb')

    def test_a_document_counts_each_variant_and_texture_once(self):
        doc = dict(added=[placed('p1', 'crate'), placed('p2', 'crate'), placed('p3', 'crate', [2, 2, 2]),
                          placed('p4', 'post'), placed('p5', 'gone')])
        box = asset_weight.forecast_box(self.store, self.cache, doc)
        self.assertEqual((box['state'], box['missing'], box['light']), ('forecast', ['gone'], dict(known=0, left=4)))
        crate = next(a for a in box['assets'] if a['id'] == 'crate')
        self.assertEqual((crate['placements'], crate['sizes'], crate['meshes'], crate['name']), (3, 2, 2, 'Crate'))
        one, _ = asset_weight.forecast(*self.store.capture('model', 'crate'), self.cache)
        # two meshes, the textures once: more than one placement's, less than twice
        self.assertGreater(crate['memory'], one['memory'])
        self.assertLess(crate['memory'], 2 * one['memory'])
        self.assertEqual(crate['bytes']['texture'], one['assets'][0]['bytes']['texture'])
        self.assertEqual(box['memory'], sum(a['memory'] for a in box['assets']))
        self.assertEqual(box['parts']['texture'], sum(a['bytes']['texture'] for a in box['assets']))
        # heaviest first
        self.assertEqual([a['id'] for a in box['assets']], ['crate', 'post'])
        self.assertIsNone(box['warn'])
        # (kept in the cache: asked again, the same)
        self.assertEqual(asset_weight.forecast_box(self.store, self.cache, doc), box)

    def test_a_placements_light_comes_from_the_last_build_when_it_is_the_same(self):
        record, files, digest = self.store.capture('model', 'crate')
        last = dict(quick=False, models=[dict(placement='p1', asset='crate', digest=digest, scale=[1, 1, 1]),
                                         dict(placement='p2', asset='crate', digest='0' * 64, scale=[1, 1, 1])],
                    assetWeight=dict(assets=[dict(id='crate', exports=[
                        dict(kind='light', name='L1', bytes=300000, disk=200000, placement='p1'),
                        dict(kind='light', name='L2', bytes=300000, disk=200000, placement='p2')])]))
        doc = dict(added=[placed('p1', 'crate'), placed('p2', 'crate'), placed('p3', 'crate')])
        box = asset_weight.forecast_box(self.store, self.cache, doc, last)
        self.assertEqual(box['light'], dict(known=1, left=2))
        self.assertEqual(box['assets'][0]['bytes']['light'], 300000)
        # a quick build's light (the flat light each placement takes, KB-41) counted as it made it, said to be a quick one's
        box = asset_weight.forecast_box(self.store, self.cache, doc, dict(last, quick=True))
        self.assertEqual(box['light'], dict(known=1, left=2, quick=True))
        # one asset's card: a placement's light where the last build holds one of it the same
        card = asset_weight.asset_box(self.store, self.cache, 'crate', last)
        self.assertEqual(card['light'], dict(disk=200000, memory=300000))
        self.assertEqual(card['memory'], asset_weight.forecast(record, files, digest, self.cache)[0]['memory'])
        # (its disk by kind, as its memory is: the asset view's Weight table)
        self.assertEqual(sum(card['disks'].values()), card['disk'])
        self.assertEqual(set(card['disks']), set(card['bytes']))
        self.assertIsNone(asset_weight.asset_box(self.store, self.cache, 'crate')['light'])

    def test_a_placement_built_broken_counts_as_its_wreck_alone(self):
        # (KB-138: the Build makes a placement built broken as its asset's wreck alone, under the asset's offset, lit as a
        # placement of the wreck: no mesh, light or effect of the whole model for it)
        self.store.import_model(sf.box_model(size=(2, 0.4, 2)), name='Wreck', asset_id='crate-wreck', file_name='w.glb')
        record = self.store.load('model', 'crate')
        record['breaks'] = dict(hitPoints=5, wreck=dict(asset='crate-wreck', revision=1), wreckOffset=dict(move=[24, 0, 0]),
                                blast='car')
        self.store.save('model', 'crate', record, expected=record['revision'])

        def rows(*placements, last=None):
            box = asset_weight.forecast_box(self.store, self.cache, dict(added=list(placements)), last)
            return {a['id']: a for a in box['assets']}, box
        broken = dict(placed('p2', 'crate'), state='destroyed')
        alone, box = rows(broken)
        self.assertEqual(sorted(alone), ['crate-wreck'])
        self.assertEqual((alone['crate-wreck']['placements'], alone['crate-wreck']['meshes']), (1, 1))
        self.assertEqual(alone['crate-wreck']['bytes']['effect'], 0)
        self.assertEqual(box['light'], dict(known=0, left=1))
        # (beside a whole one: the whole model's row is its own placement's, its blast's effects with it; the wreck's
        # its variant under the offset for the one built broken and the swap's for the whole one, each its own mesh,
        # as the Build writes them)
        both, _ = rows(placed('p1', 'crate'), broken)
        self.assertEqual((both['crate']['placements'], both['crate']['meshes']), (1, 1))
        self.assertGreater(both['crate']['bytes']['effect'], 0)
        self.assertEqual((both['crate-wreck']['placements'], both['crate-wreck']['meshes'], both['crate-wreck']['wreckOf']),
                         (1, 2, ['crate']))
        self.assertEqual(both['crate-wreck']['bytes']['mesh'], 2 * alone['crate-wreck']['bytes']['mesh'])
        # (its light the last Build's where it was built broken there the same: as a placement of the wreck)
        _, _, digest = self.store.capture('model', 'crate-wreck')
        last = dict(quick=False, models=[dict(placement='p2', asset='crate-wreck', digest=digest, scale=[1, 1, 1],
                                              builtBroken=dict(model='crate', wreck='crate-wreck',
                                                               offset=dict(move=[24.0, 0.0, 0.0], turn=0.0, size=1.0)))],
                    assetWeight=dict(assets=[dict(id='crate-wreck', exports=[
                        dict(kind='light', name='L2', bytes=1000, disk=500, placement='p2')])]))
        lit, box = rows(broken, last=last)
        self.assertEqual((box['light'], lit['crate-wreck']['bytes']['light']), (dict(known=1, left=0), 1000))
        # (built there under another offset: its light not taken)
        last['models'][0]['builtBroken']['offset'] = dict(move=[48.0, 0.0, 0.0], turn=0.0, size=1.0)
        self.assertEqual(rows(broken, last=last)[1]['light'], dict(known=0, left=1))
        # (a model that leaves nothing, built broken, builds nothing)
        record = self.store.load('model', 'crate')
        record['breaks'] = dict(hitPoints=5)
        self.store.save('model', 'crate', record, expected=record['revision'])
        self.assertEqual(rows(broken)[0], {})

    def test_a_placement_built_broken_counts_its_wrecks_materials_not_its_wholes(self):
        # (KB-194: the materials from pictures a document's models' slots name are those of what the Build makes: a
        # placement built broken is its asset's wreck alone, so the wreck's materials count and the whole model's do not,
        # unless another placement of it stands whole)
        sf.save_material(self.store, 'paint', name='Paint')
        sf.save_material(self.store, 'soot', name='Soot', colour=(40, 40, 40))
        self.store.import_model(sf.box_model(size=(2, 0.4, 2)), name='Wreck', asset_id='crate-wreck', file_name='w.glb')
        wreck = self.store.load('model', 'crate-wreck')
        wreck['slots'][0]['material'] = dict(asset='soot', revision=1)
        self.store.save('model', 'crate-wreck', wreck, expected=wreck['revision'])
        record = self.store.load('model', 'crate')
        record['slots'][0]['material'] = dict(asset='paint', revision=1)
        record['breaks'] = dict(hitPoints=5, wreck=dict(asset='crate-wreck', revision=2))
        self.store.save('model', 'crate', record, expected=record['revision'])

        def materials(*placements):
            box = asset_weight.forecast_box(self.store, self.cache, dict(added=list(placements)))
            return sorted(a['id'] for a in box['assets'] if a['kind'] == 'material'), box
        broken = dict(placed('p2', 'crate'), state='destroyed')
        alone, box = materials(broken)
        self.assertEqual(alone, ['soot'], box['assets'])
        self.assertEqual(sorted(a['id'] for a in box['assets'] if a['kind'] == 'model'), ['crate-wreck'])
        # (the same through the route the Build options window asks, POST /assets/weight)
        status, routed = asset_weight.answer('POST', ['weight'], {}, self.store, self.cache,
                                             lambda: dict(document=dict(added=[broken], source=dict(map='URB_Bar'))), lambda pid: None)
        self.assertEqual((status, sorted(a['id'] for a in routed['assets'])), (200, ['crate-wreck', 'soot']))
        # (a whole one beside it: its own materials, and its wreck's, which its break swaps in)
        both, _ = materials(placed('p1', 'crate'), broken)
        self.assertEqual(both, ['paint', 'soot'])
        # (a whole one alone: the same two, the wreck's being its break's)
        self.assertEqual(materials(placed('p1', 'crate'))[0], ['paint', 'soot'])

    def test_a_slots_base_its_dxt5_textures_backs_and_brought_master_are_weighed(self):
        """Stage L1d: with every base tried (as a trial builds them), the bases model's cut-out and glowing colours are
        DXT5 (heavier than DXT1), its recipe instances their own lengths, its sheet's backs in its mesh, and a base's
        master counted once a document where its map is not URB_Bar (the control's data names the map it was read from:
        asset_weight.ControlData)."""
        import material_bases
        self.store.import_model(sf.bases_model(), name='Bases', asset_id='bases', file_name='bases.glb')
        record = self.store.load('model', 'bases')
        slots = [dict(s) for s in record['slots']]
        slots[3]['backs'] = True
        self.store.save('model', 'bases', dict(record, slots=slots), expected=1)
        control = asset_weight.ControlData(b'\0' * 760)
        rows = [dict(name='GEN_MaterialParents.Master_Materials.X', kind='material', bytes=5000, disk=900, brought=True)]
        kept = set(material_bases.TRYING)
        try:
            material_bases.TRYING.add(('*',))
            with mock.patch.object(asset_weight.ControlData, 'master_exports', lambda self, base, aid: [
                    dict(r, name=r['name'] + base) for r in rows]):
                table, counted = asset_weight.forecast(*self.store.capture('model', 'bases'), self.cache, instance=control)
                doc = dict(source=dict(map='URB_Station'), added=[placed('p1', 'bases'), placed('p2', 'bases')])
                box = asset_weight.forecast_box(self.store, self.cache, doc, None, control)
                same = asset_weight.forecast_box(self.store, self.cache, dict(doc, source=dict(map='URB_Bar')), None, control)
        finally:
            material_bases.TRYING.clear()
            material_bases.TRYING.update(kept)
        a = table['assets'][0]
        lengths = sorted(e['bytes'] for e in a['exports'] if e['kind'] == 'material')
        self.assertEqual(lengths, sorted([760, 760, material_bases.recipe_length('PROP_DifOpc_Nrm', (), ('SpcColor_SpcGloss',)),
                                          material_bases.recipe_length('PROP_Glass'),
                                          material_bases.recipe_length('PROP_Objects', ('EmsValue',))]))
        self.assertEqual(counted['instances'], 5)
        # (the master of each recipe base once: the cut-out's and the glass's; the lamp is on PROP_Objects here)
        self.assertEqual(box['assets'][0]['bytes']['material'] - same['assets'][0]['bytes']['material'], 2 * 5000)

    def test_past_the_limit_it_names_the_heaviest_and_its_remedy(self):
        doc = dict(added=[placed('p1', 'crate'), placed('p3', 'crate', [2, 2, 2]), placed('p4', 'post')])
        with mock.patch.object(asset_weight, 'WARN_MEMORY', 1000):
            box = asset_weight.forecast_box(self.store, self.cache, doc)
        self.assertEqual((box['limit'], box['warn']['id'], box['warn']['name']), (1000, 'crate', 'Crate'))
        remedy = box['warn']['remedy']
        self.assertIn(remedy['what'], ('pictures', 'sizes', 'triangles'))
        self.assertGreater(remedy['saves'], 0)
        light = dict(id='x', bytes=dict(light=900, texture=10, mesh=10), density=0.2)
        self.assertEqual(asset_weight._remedy(light), dict(what='light', saves=675, density=0.1))
        self.assertEqual(asset_weight._remedy(dict(id='y', bytes=dict(light=0, texture=0, mesh=900), sizes=3)),
                         dict(what='sizes', sizes=3, saves=600))


class Measured(unittest.TestCase):
    MANIFEST = dict(quick=True, assetWeightBefore=dict(disk=100000, memory=200000), models=[
        dict(placement='p1', asset='stall', scale=[1, 1, 1]), dict(placement='p2', asset='stall', scale=[2, 2, 2]),
        dict(placement='p3', asset='tank')],
        assetWeight=dict(version=1, disk=500000, memory=1100000, assets=[
            dict(kind='model', id='tank', disk=100000, memory=300000, bytes={}, exports=[
                dict(kind='mesh', name='m3', bytes=300000, disk=100000)]),
            dict(kind='model', id='stall', disk=400000, memory=800000, bytes={}, exports=[
                dict(kind='mesh', name='m1', bytes=200000, disk=100000), dict(kind='mesh', name='m1.BodySetup', bytes=10000,
                                                                              disk=5000, collision=True),
                dict(kind='mesh', name='m2', bytes=190000, disk=95000), dict(kind='texture', name='t', bytes=400000, disk=200000)])]))

    def test_the_manifests_table_heaviest_first_with_its_share_and_change(self):
        box = asset_weight.measured_box(self.MANIFEST, 5000000)
        self.assertEqual((box['state'], box['disk'], box['memory'], box['quick']), ('measured', 500000, 1100000, True))
        self.assertEqual([a['id'] for a in box['assets']], ['stall', 'tank'])
        stall = box['assets'][0]
        self.assertEqual((stall['placements'], stall['sizes'], stall['meshes']), (2, 2, 2))
        self.assertEqual((box['map'], box['since']), (dict(disk=5000000), dict(disk=400000, memory=900000)))
        self.assertEqual(box['parts']['texture'], 400000)
        self.assertIsNone(asset_weight.measured_box(dict(models=[]), 100))
        self.assertNotIn('since', asset_weight.measured_box(dict(self.MANIFEST, assetWeightBefore=None)))
        # (its rows named as the library names them now, where it can; the manifest keeps ids)
        named = asset_weight.measured_box(self.MANIFEST, names=dict(stall='Market stall'))
        self.assertEqual([a.get('name') for a in named['assets']], ['Market stall', None])

    def test_measurement_separates_painted_pages_from_library_materials(self):
        m = dict(namedMaterials=dict(pictured=[dict(asset='clay', zones=['front', 'back'])]),
                 assetWeight=dict(assets=[dict(kind='material', id='clay'), dict(kind='material', id='paint')]))
        clay, paint = asset_weight.measured_box(m)['assets']
        self.assertEqual(clay['zones'], 2)
        self.assertTrue(paint['paint'])
        self.assertNotIn('zones', paint)

    def test_names_come_from_the_library_as_it_is(self):
        root = Path(tempfile.mkdtemp(prefix='asset-weight-'))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        AssetStore(root).import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.assertEqual(asset_weight.names_of(root, ['crate', 'gone']), dict(crate='Crate'))
        self.assertEqual(asset_weight.names_of(None, ['crate']), {})

    def test_the_package_summary_carries_it(self):
        import builds
        folder = Path(tempfile.mkdtemp(prefix='asset-weight-package-'))
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        (folder / 'CookedPCConsole').mkdir()
        (folder / 'CookedPCConsole' / 'Yard.upk').write_bytes(b'x' * 4096)
        box = builds.asset_weight_of(self.MANIFEST, folder, 'Yard')['assetWeight']
        self.assertEqual(box['map'], dict(disk=4096))
        self.assertEqual(builds.asset_weight_of(dict(models=[]), folder, 'Yard'), {})


class Routes(unittest.TestCase):
    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='asset-weight-routes-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        AssetStore(self.root / 'assets').import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        builds = SimpleNamespace(assets=self.root / 'assets', cache=self.root / 'cache', output=self.root / 'builds')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=dict(maps={}, defaultMap=None), builds=builds))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.base = f'http://127.0.0.1:{server.server_port}'

    def ask(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        try:
            with urlopen(Request(self.base + path, data=data, method=method,
                                 headers={'Content-Type': 'application/json'} if data else {}), timeout=60) as r:
                return r.status, json.loads(r.read())
        except HTTPError as error:
            return error.code, json.loads(error.read())

    def test_one_assets_weight_and_a_documents_forecast(self):
        status, card = self.ask('GET', '/assets/models/crate/weight.json')
        self.assertEqual((status, card['id'], card['meshes'], card['light']), (200, 'crate', 1, None))
        self.assertGreater(card['memory'], 0)
        status, box = self.ask('POST', '/assets/weight', dict(document=dict(added=[placed('p1', 'crate')])))
        self.assertEqual((status, box['state'], box['memory']), (200, 'forecast', card['memory']))
        self.assertEqual(self.ask('POST', '/assets/weight', dict(nothing=1))[0], 400)
        self.assertEqual(self.ask('GET', '/assets/models/lamp/weight.json')[0], 404)


if __name__ == '__main__':
    unittest.main()
