"""A model and its wreck imported from one file (asset_pairs.py; the asset library plan's D26, stage B3), on a real
server with a scratch assets folder: the import's check offers the pair (its halves' objects, ids and rows), the
import as a pair writes both together (the wreck first, the whole model breaking and leaving it, the wreck standing
where the file puts it) or as one model as before, and a reimport of a model that leaves a wreck offers to update
both, writing both together and pointing the model at its wreck's new revision. The store's own calls are held to the
same: a preview writes nothing, an id taken refuses the pair whole, a file holding no pair is refused as one."""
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
from urllib.parse import quote
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_breaks  # noqa: E402
import asset_pairs  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402


class Store(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='asset-pairs-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')

    def test_a_pair_is_two_models_the_whole_leaving_its_wreck(self):
        answer = asset_pairs.import_pair(self.store, sf.pair_model(), name='Crate', tags=['Prop'], file_name='crate.glb')
        self.assertEqual(answer['id'], 'crate')
        wreck = answer['pair']['wreck']
        self.assertEqual((wreck['id'], wreck['name'], wreck['revision']), ('crate-wreck', 'Crate wreck', 1))
        whole = self.store.load('model', 'crate')
        self.assertEqual(whole['breaks'], dict(hitPoints=asset_breaks.DEFAULT_HIT_POINTS,
                                               wreck=dict(asset='crate-wreck', revision=1)))
        left = self.store.load('model', 'crate-wreck')
        self.assertNotIn('breaks', left)
        self.assertEqual((left['tags'], left['origin']['file'], left['pivot'], left['size']), (['Prop'], 'crate.glb', [0, 0, 0], 1))
        self.assertEqual([s['name'] for s in whole['slots']], ['Paint'])
        self.assertEqual([s['name'] for s in left['slots']], ['Burnt'])
        self.assertEqual(answer['pair']['objects'], dict(whole=['Crate'], wreck=['Crate_wreck']))
        # (both pivots the file's origin at size 1: the wreck stands where the file puts it with no offset)
        self.assertIsNone(asset_pairs.offset_between(whole, left))
        self.assertEqual(asset_breaks.wreck_users(self.store, 'crate-wreck'), [dict(id='crate', name='Crate')])

    def test_an_id_given_names_the_wreck_after_it_and_a_preview_writes_nothing(self):
        seen = asset_pairs.import_pair(self.store, sf.pair_model(), name='Van', asset_id='van-a', preview=True)
        self.assertEqual((seen['id'], seen['pair']['wreck']['id'], seen['preview']), ('van-a', 'van-a-wreck', True))
        self.assertEqual(seen['record']['breaks']['wreck'], dict(asset='van-a-wreck', revision=1))
        self.assertFalse(self.store.kind_folder('model').exists() and any(self.store.kind_folder('model').iterdir()))

    def test_a_wreck_id_made_from_its_name_is_a_free_one_and_a_taken_id_given_refuses_the_pair_whole(self):
        self.store.import_model(sf.box_model(), name='Crate wreck', asset_id='crate-wreck')
        made = asset_pairs.import_pair(self.store, sf.pair_model(), name='Crate')
        self.assertEqual((made['id'], made['pair']['wreck']['id']), ('crate', 'crate-wreck-2'))
        self.store.import_model(sf.box_model(), name='Van wreck', asset_id='van-wreck')
        with self.assertRaises(ProjectError) as caught:
            asset_pairs.import_pair(self.store, sf.pair_model(), name='Van', asset_id='van')
        self.assertEqual(caught.exception.status, 409)
        self.assertFalse(self.store.place('model', 'van').exists())
        self.assertEqual(self.store.load('model', 'van-wreck')['revision'], 1)

    def test_a_file_holding_no_pair_is_refused_as_a_pair(self):
        with self.assertRaises(ProjectError) as caught:
            asset_pairs.import_pair(self.store, sf.box_model(), name='Box')
        self.assertEqual((caught.exception.status, caught.exception.extra.get('code')), (422, 'no-pair'))

    def test_an_offset_is_made_where_pivots_or_sizes_differ(self):
        self.assertIsNone(asset_pairs.offset_between(dict(size=2, pivot=[1, 2, 3]), dict(size=2, pivot=[1, 2, 3])))
        self.assertEqual(asset_pairs.offset_between(dict(size=2, pivot=[0, 0, 0]), dict(size=1, pivot=[10, 0, -4])),
                         dict(move=[20.0, 0.0, -8.0], size=2.0))


class Routes(unittest.TestCase):
    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='asset-pairs-routes-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        builds = SimpleNamespace(assets=self.root / 'assets', cache=self.root / 'cache')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=dict(maps={}, defaultMap=None), builds=builds))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.base = f'http://127.0.0.1:{server.server_port}'
        self.logged = []
        patch = mock.patch('editor_log.write', side_effect=lambda kind, **f: self.logged.append(dict(f, kind=kind)))
        patch.start()
        self.addCleanup(patch.stop)

    def ask(self, method, path, body=None, raw=None, headers=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        h = dict(headers or {})
        if body is not None:
            h['Content-Type'] = 'application/json'
        try:
            with urlopen(Request(self.base + path, data=data, method=method, headers=h), timeout=60) as r:
                return r.status, json.loads(r.read() or b'null')
        except HTTPError as error:
            return error.code, json.loads(error.read() or b'null')

    def upload(self, data, name='Crate.glb'):
        status, sent = self.ask('POST', '/assets/uploads?name=' + quote(name), raw=data,
                                headers={'Content-Type': 'application/octet-stream'})
        self.assertEqual(status, 201, sent)
        return sent['upload']

    def test_the_check_offers_the_pair_and_the_import_takes_either(self):
        token = self.upload(sf.pair_model())
        status, check = self.ask('GET', f'/assets/uploads/{token}.json')
        self.assertEqual(status, 200, check)
        pair = check['pair']
        self.assertEqual((pair['default'], pair['ids'], pair['names']),
                         ('pair', dict(whole='crate', wreck='crate-wreck'), dict(whole='Crate', wreck='Crate wreck')))
        self.assertEqual(pair['objects'], dict(whole=['Crate'], wreck=['Crate_wreck']))
        self.assertEqual((pair['whole']['facts']['triangles'], pair['wreck']['facts']['triangles']), (12, 24))
        self.assertEqual(check['found']['facts']['triangles'], 36)        # (the file as one model, as before)
        status, saved = self.ask('POST', f'/assets/uploads/{token}/save', {'name': 'Crate', 'tags': [], 'as': 'pair'})
        self.assertEqual(status, 201, saved)
        self.assertEqual((saved['id'], saved['pair']['wreck']['id'], saved['pair']['wreck']['revision']), ('crate', 'crate-wreck', 1))
        self.assertEqual(self.store.load('model', 'crate')['breaks']['wreck'], dict(asset='crate-wreck', revision=1))
        self.assertEqual(sorted(l['id'] for l in self.logged if l['kind'] == 'asset' and l.get('do') == 'import'),
                         ['crate', 'crate-wreck'])
        # as one model: the whole file, nothing breaking
        token = self.upload(sf.pair_model(), name='Crate two.glb')
        status, saved = self.ask('POST', f'/assets/uploads/{token}/save', {'name': 'Crate two', 'tags': [], 'as': 'one'})
        self.assertEqual(status, 201, saved)
        self.assertNotIn('pair', saved)
        self.assertNotIn('breaks', self.store.load('model', saved['id']))
        status, bad = self.ask('POST', f'/assets/uploads/{self.upload(sf.pair_model())}/save', {'name': 'X', 'as': 'both'})
        self.assertEqual(status, 400, bad)

    def test_a_plain_file_has_no_pair(self):
        token = self.upload(sf.box_model(), name='Box.glb')
        status, check = self.ask('GET', f'/assets/uploads/{token}.json')
        self.assertEqual(status, 200)
        self.assertNotIn('pair', check)

    def test_a_reimport_of_a_paired_model_offers_and_updates_both(self):
        asset_pairs.import_pair(self.store, sf.pair_model(), name='Crate')
        # (another model leaving the same wreck: named in the preview, and it takes the new wreck too)
        other = self.store.import_model(sf.box_model(), name='Other')
        self.store.save('model', other['id'], dict(self.store.load('model', other['id']),
                                                   breaks=dict(hitPoints=5, wreck=dict(asset='crate-wreck', revision=1))),
                        expected=1)
        token = self.upload(sf.pair_model(size=(3.0, 1.0, 2.0)), name='Crate new.glb')
        status, preview = self.ask('GET', f'/assets/models/crate/reimport.json?upload={token}')
        self.assertEqual(status, 200, preview)
        pair = preview['pair']
        self.assertEqual((pair['default'], pair['wreck']['id'], pair['wreck']['revision'], pair['wreck']['users']),
                         ('both', 'crate-wreck', 1, [other['id']]))
        self.assertEqual(pair['whole']['after']['triangles'], 12)
        self.assertEqual(pair['wreckPreview']['after']['triangles'], 24)
        self.assertEqual(preview['after']['triangles'], 36)           # (as one model, as before)
        status, saved = self.ask('POST', '/assets/models/crate/reimport', {'upload': token, 'expectedRevision': 1,
                                                                            'both': True, 'wreckRevision': 1})
        self.assertEqual(status, 200, saved)
        self.assertEqual((saved['revision'], saved['wreck']), (2, dict(id='crate-wreck', revision=2, changes=saved['wreck']['changes'])))
        whole, left = self.store.load('model', 'crate'), self.store.load('model', 'crate-wreck')
        self.assertEqual((whole['revision'], whole['breaks']['wreck']), (2, dict(asset='crate-wreck', revision=2)))
        self.assertEqual((left['revision'], left['origin']['file']), (2, 'Crate new.glb'))
        self.assertEqual(sorted(l['id'] for l in self.logged if l['kind'] == 'asset' and l.get('do') == 'reimport'),
                         ['crate', 'crate-wreck'])

    def test_a_reimport_of_both_is_refused_whole_where_the_wreck_moved_on(self):
        asset_pairs.import_pair(self.store, sf.pair_model(), name='Crate')
        token = self.upload(sf.pair_model(size=(3.0, 1.0, 2.0)))
        status, said = self.ask('POST', '/assets/models/crate/reimport', {'upload': token, 'expectedRevision': 1,
                                                                           'both': True, 'wreckRevision': 7})
        self.assertEqual((status, said.get('code')), (409, 'conflict'), said)
        self.assertEqual((self.store.load('model', 'crate')['revision'], self.store.load('model', 'crate-wreck')['revision']), (1, 1))

    def test_a_model_with_no_wreck_is_reimported_as_one(self):
        self.store.import_model(sf.box_model(), name='Crate')
        token = self.upload(sf.pair_model())
        status, preview = self.ask('GET', f'/assets/models/crate/reimport.json?upload={token}')
        self.assertEqual(status, 200)
        self.assertNotIn('pair', preview)
        status, said = self.ask('POST', '/assets/models/crate/reimport', {'upload': token, 'expectedRevision': 1, 'both': True})
        self.assertEqual((status, said.get('code')), (422, 'no-wreck'), said)


if __name__ == '__main__':
    unittest.main()
