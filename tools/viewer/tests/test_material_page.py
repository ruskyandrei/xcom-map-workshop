"""What the page reads of a material made from pictures, and what it adds to a map (material_page.py, material_weight.py;
the asset library plan, 8.5, 10.7 and 10.8; stage L4a): its listing, its page record (the Build's instance as a page
material, its textures DDS files around the exact mip blocks the Build writes, served from the cache), its sample, the
zones' answer naming it on a wall by the store's live capture, a model's bound slot drawn in it, its weight once a map
with each smaller size's cost, the forecast box's row of it, and who names it."""
import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402
paths.use('bake', 'editor')
import asset_page  # noqa: E402
import material_assets  # noqa: E402
import material_make  # noqa: E402
import material_page  # noqa: E402
import material_pictures  # noqa: E402
import material_weight  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402

WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                  tall='repeat', openings=[], seed=2))


class Page(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='material-page-'))
        self.cache = self.root / 'cache'
        self.store = AssetStore(self.root / 'assets')
        sf.save_material(self.store, 'dado', 'Blue dado', colour=(40, 70, 160), size=(256, 64), repeat=[128, 64],
                         mapping='along', surface='tile')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_its_listing_and_record(self):
        rows = material_page.listing(self.store, self.cache)['materials']
        self.assertEqual([(r['id'], r['name'], r['record']) for r in rows], [('dado', 'Blue dado', '/assets/materials/dado.json')])
        rec = material_page.record(self.store, self.cache, 'dado')
        self.assertEqual((rec['kind'], rec['revision'], rec['fields']['mapping']), ('material', 1, 'along'))
        self.assertEqual(rec['mapping'], dict(mode='size', u=128.0, v=64.0, world=True, modeV='fit'))
        self.assertEqual(rec['built']['Diffuse'], [256, 64])
        self.assertTrue(all(u['works'] and u['base'] == 'PROP_Objects' for u in rec['uses']))
        # (no control read here: a plain material, said)
        self.assertIn('plain material', rec['approximation'])
        page = rec['materials'][rec['material']]
        self.assertEqual(rec['textures'][page['diffuse']]['role'], 'Diffuse')
        self.assertEqual(rec['textures'][page['normal']]['srgb'], False)

    def test_its_textures_are_the_builds_exact_blocks(self):
        rec = material_page.record(self.store, self.cache, 'dado')
        record, files, _ = self.store.capture('material', 'dado')
        made = material_pictures.textures(record, files)
        for tid, t in rec['textures'].items():
            path = asset_page.file_path(self.cache, t['url'][len(asset_page.URL):])
            data = path.read_bytes()
            want = made[t['role']]
            mips = material_make.encoded(self.cache, t['role'], want['key'], want['make'], None, None)
            self.assertEqual(data[128:], b''.join(b for _, _, b in mips), t['role'])
            self.assertEqual(struct.unpack_from('<II', data, 12), (mips[0][1], mips[0][0]))      # (height, width)
        self.assertEqual(material_page.sample(self.store, self.cache, 'dado')[:8], b'\x89PNG\r\n\x1a\n')

    def test_one_missing_is_a_404_and_the_live_capture_says_so(self):
        with self.assertRaises(ProjectError) as caught:
            material_page.record(self.store, self.cache, 'gone')
        self.assertEqual(caught.exception.status, 404)
        live = material_page.Live(self.store)
        self.assertEqual(live('gone')['state'], 'missing')
        got = live('dado')
        self.assertEqual((got['state'], got['revision']), ('ok', 1))

    def test_the_zones_answer_names_it_on_a_wall(self):
        import zone_edits
        g = json.loads(json.dumps(WALL))
        g['wall']['sides'] = dict(A=dict(band=dict(material=dict(asset='dado', revision=1))))
        answer = zone_edits.page_answer(g, lambda: dict(indexed=False, entries={}, twins={}, notes=[]),
                                        material_page.Live(self.store))
        self.assertEqual([s['asset'] for s in answer['slots']], ['dado'])
        self.assertEqual(answer['slots'][0]['revision'], 1)
        self.assertEqual(answer['rows'][0]['label'], 'Blue dado (dado)')
        self.assertEqual(answer['slotMapping'][0]['surface']['modeV'], 'fit')

    def test_a_models_bound_slot_is_drawn_in_it(self):
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.store.load('model', 'crate')
        record['slots'][0]['material'] = dict(asset='dado', revision=1)
        self.store.save('model', 'crate', record, expected=1)
        rec = asset_page.model(self.store, self.cache, 'crate')
        slot = rec['slots'][0]
        self.assertEqual(slot['bound'], 'dado')
        drawn = rec['materials'][slot['material']]
        own = material_page.record(self.store, self.cache, 'dado')
        self.assertEqual(drawn['diffuse'], own['materials'][own['material']]['diffuse'])
        self.assertIn(drawn['diffuse'], rec['textures'])
        # (the file's own material beside it, which Reset draws at once: the one an unbound slot is drawn in)
        whole = asset_page.model(self.store, self.cache, 'crate')
        record['slots'][0].pop('material')
        self.store.save('model', 'crate', record, expected=2)
        unbound = asset_page.model(self.store, self.cache, 'crate')
        self.assertNotIn('own', unbound['slots'][0])
        self.assertEqual(whole['materials'][slot['own']], unbound['materials'][unbound['slots'][0]['material']])
        self.assertIn(whole['materials'][slot['own']]['diffuse'], whole['textures'])

    def test_who_names_it(self):
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.store.load('model', 'crate')
        record['slots'][0]['material'] = dict(asset='dado', revision=1)
        self.store.save('model', 'crate', record, expected=1)
        g = json.loads(json.dumps(WALL))
        g['wall']['sides'] = dict(A=dict(band=dict(material=dict(asset='dado', revision=1))))
        found = material_assets.users(self.store, 'dado', [('project', 'farm', 'Farm', dict(added=[dict(generated=g)]))])
        self.assertEqual([(u['kind'], u['id']) for u in found], [('model', 'crate'), ('project', 'farm')])
        self.assertIn('the model crate (its slot', material_assets.users_words(found))


class Weight(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='material-weight-'))
        self.cache = self.root / 'cache'
        self.store = AssetStore(self.root / 'assets')
        sf.save_material(self.store, 'limewash', 'Limewash', size=(512, 512))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_its_card_and_each_smaller_size(self):
        record, files, digest = self.store.capture('material', 'limewash')
        card = material_weight.card(record, files, self.cache, digest)
        self.assertEqual(sorted(t['role'] for t in card['textures']), ['colour', 'mask', 'normal'])
        self.assertEqual(card['instances'], 1)
        colour = next(t for t in card['textures'] if t['role'] == 'colour')
        self.assertEqual(colour['size'], [512, 512])
        # (a 512 DXT1 with its mips: 174,776 bytes of blocks and the export's few properties)
        self.assertGreater(colour['bytes'], 174776)
        self.assertLess(colour['bytes'], 176000)
        sizes = [c['size'] for c in card['choices']['colour']]
        self.assertEqual(sizes, [[512, 512], [256, 256], [128, 128], [64, 64]])
        self.assertEqual(card['choices']['colour'][0]['memory'], colour['bytes'])
        self.assertLess(card['choices']['colour'][1]['memory'], colour['bytes'] / 3)
        self.assertEqual(card['memory'], sum(t['bytes'] for t in card['textures']) +
                         (card['memory'] - sum(t['bytes'] for t in card['textures'])))
        self.assertIn('however many pieces', card['words'])

    def test_a_document_counts_it_once_however_many_name_it(self):
        g = json.loads(json.dumps(WALL))
        g['wall']['sides'] = dict(A=dict(surface=dict(material=dict(asset='limewash', revision=1))),
                                  B=dict(surface=dict(material=dict(asset='limewash', revision=1))))
        doc = dict(added=[dict(generated=g), dict(generated=g), dict(generated=dict(g, wall=dict(g['wall'])))])
        rows, missing = material_weight.rows(self.store, self.cache, doc)
        self.assertEqual(missing, [])
        (row,) = rows
        self.assertEqual((row['kind'], row['id']), ('material', 'limewash'))
        import asset_weight
        box = asset_weight.forecast_box(self.store, self.cache, doc)
        self.assertEqual([(a['kind'], a['id']) for a in box['assets']], [('material', 'limewash')])
        self.assertEqual(box['memory'], row['memory'])
        doc['added'].append(dict(generated=dict(g, wall=dict(g['wall'], sides=dict(A=dict(surface=dict(material=dict(
            asset='gone', revision=1))))))))
        self.assertEqual(asset_weight.forecast_box(self.store, self.cache, doc)['missing'], ['gone'])


class Routes(unittest.TestCase):
    """The routes on a real server with a scratch assets folder (research/editor-contracts.md section 27g)."""

    def setUp(self):
        import threading
        from functools import partial
        from http.server import ThreadingHTTPServer
        from types import SimpleNamespace
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='material-routes-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        sf.save_material(self.store, 'dado', 'Blue dado', size=(128, 64), mapping='along')
        builds = SimpleNamespace(assets=self.root / 'assets', cache=self.root / 'cache')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=dict(maps={}, defaultMap=None), builds=builds))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.base = f'http://127.0.0.1:{server.server_port}'

    def get(self, path):
        from urllib.error import HTTPError
        from urllib.request import urlopen
        try:
            with urlopen(self.base + path, timeout=60) as r:
                return r.status, r.read(), r.headers.get('Content-Type')
        except HTTPError as error:
            return error.code, error.read(), None

    def test_the_listing_the_record_its_textures_and_its_sample(self):
        status, body, _ = self.get('/assets/materials.json')
        self.assertEqual(status, 200)
        self.assertEqual([r['id'] for r in json.loads(body)['materials']], ['dado'])
        status, body, _ = self.get('/assets/materials/dado.json')
        self.assertEqual(status, 200, body)
        rec = json.loads(body)
        for t in rec['textures'].values():
            status, data, _ = self.get(t['url'])
            self.assertEqual((status, data[:4]), (200, b'DDS '))
        status, data, kind = self.get('/assets/materials/dado/sample.png')
        self.assertEqual((status, kind, data[:4]), (200, 'image/png', b'\x89PNG'))
        status, body, _ = self.get('/assets/materials/gone.json')
        self.assertEqual(status, 404)
        self.assertEqual(json.loads(body)['code'], 'missing')


if __name__ == '__main__':
    unittest.main()
