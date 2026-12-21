"""The routes of passing assets on (asset_exchange.py; research/editor-contracts.md section 27e), on a real server with
scratch assets and prefabs folders: a reimport's preview writes nothing and its POST saves the next revision (the upload
let go either way, a refused file's at once), a model's and a prefab's export (what it holds, then the .zip, saved under
the name of what it carries), a bundle sent to be imported checked and judged, written as the choices say, a conflict
unanswered refused naming it, a refused bundle let go, a plain prefab file's import naming the models the library lacks,
and a page elsewhere refused."""
import io
import json
import shutil
import sys
import tempfile
import threading
import unittest
import zipfile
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
import shared_fixtures as sf  # noqa: E402
import asset_exchange  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
from test_asset_exchange import PREFAB, prefab_doc, slotted  # noqa: E402


class Routes(unittest.TestCase):
    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='asset-exchange-routes-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        self.prefabs = PrefabStore(self.root / 'prefabs')
        builds = SimpleNamespace(assets=self.root / 'assets', cache=self.root / 'cache')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=dict(maps={}, defaultMap=None), builds=builds,
                                                               prefabs=self.prefabs))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.base = f'http://127.0.0.1:{server.server_port}'
        self.logged = []
        patch = mock.patch('editor_log.write', side_effect=lambda kind, **f: self.logged.append(dict(f, kind=kind)))
        patch.start()
        self.addCleanup(patch.stop)

    def ask(self, method, path, body=None, raw=None, headers=None, plain=False):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        h = dict(headers or {})
        if body is not None:
            h['Content-Type'] = 'application/json'
        try:
            with urlopen(Request(self.base + path, data=data, method=method, headers=h), timeout=60) as r:
                payload = r.read()
                return (r.status, payload, dict(r.headers)) if plain else (r.status, json.loads(payload or b'null'))
        except HTTPError as error:
            return error.code, json.loads(error.read() or b'null')

    def upload(self, data, name, bundle=False):
        return self.ask('POST', '/assets/uploads?name=%s%s' % (quote(name), '&bundle=import' if bundle else ''), raw=data,
                        headers={'Content-Type': 'application/octet-stream'})

    def uploads(self):
        folder = self.store.state('uploads')
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def test_pack_download_is_bound_to_the_selection_and_its_dependencies(self):
        sf.pack_library(self.store)
        post, save = '/assets/packs/preview', '/assets/packs/export'
        selection = dict(selected=['model/crate', 'look/wall-a', 'look/wall-b'])
        self.assertEqual(self.ask('POST', post, selection, headers={'Origin': 'https://example.invalid'})[0], 403)
        self.assertEqual(self.ask('GET', post)[0], 405)
        status, plan = self.ask('POST', post, selection)
        self.assertEqual(status, 200, plan)
        self.assertEqual(len(plan['contents']), 6)
        self.assertEqual(plan['bundleVersion'], 2)
        request = dict(selection, name='Freight yard.zip', stamp=plan['stamp'])
        status, data, headers = self.ask('POST', save, request, plain=True)
        self.assertEqual((status, len(data)), (200, plan['zipBytes']))
        self.assertIn('Freight%20yard.zip', headers['Content-Disposition'])
        self.assertEqual(headers['Content-Type'], 'application/zip')
        self.assertEqual(self.ask('POST', save, dict(request, selected=['model/crate']))[0], 409)
        self.assertEqual(self.ask('POST', save, dict(request, stamp=None))[0], 409)
        soot = self.store.load('material', 'soot')
        self.store.save('material', 'soot', dict(soot, name='Black soot'), expected=1)
        status, error = self.ask('POST', save, request)
        self.assertEqual((status, error['code']), (409, 'changed'))
        status, sent = self.upload(data, 'Freight yard.zip', bundle=True)
        url = '/assets/bundles/' + sent['upload']
        status, check = self.ask('GET', url + '.json')
        self.assertTrue(check['ok'], check)
        self.assertEqual(check['plan']['selected'], selection['selected'])
        status, result = self.ask('POST', url + '/import', dict(choices={}, seen=asset_exchange.seen_of(check['plan'])))
        self.assertEqual((status, result['selected'], result['written']), (201, selection['selected'], 0))

    def test_a_reimport_is_previewed_then_saved(self):
        self.store.import_model(slotted(['Wood', 'Metal']), name='Crate', asset_id='crate', file_name='crate.glb')
        status, sent = self.upload(slotted(['Wood']), 'crate v2.glb')
        self.assertEqual(status, 201, sent)
        status, preview = self.ask('GET', '/assets/models/crate/reimport.json?upload=' + sent['upload'])
        self.assertEqual(status, 200, preview)
        self.assertTrue(preview['ok'])
        self.assertEqual([(s['state'], s['name']) for s in preview['slots']], [('kept', 'Wood'), ('removed', 'Metal')])
        self.assertEqual(preview['fileName'], 'crate v2.glb')
        self.assertIn('weight', preview)
        self.assertEqual(self.store.load('model', 'crate')['revision'], 1)
        # (a page elsewhere is refused)
        status, _ = self.ask('POST', '/assets/models/crate/reimport', {'upload': sent['upload'], 'expectedRevision': 1},
                             headers={'Origin': 'http://elsewhere.test'})
        self.assertEqual(status, 403)
        status, saved = self.ask('POST', '/assets/models/crate/reimport', {'upload': sent['upload'], 'expectedRevision': 1})
        self.assertEqual(status, 200, saved)
        self.assertEqual((saved['revision'], [s['name'] for s in self.store.load('model', 'crate')['slots']]), (2, ['Wood']))
        self.assertEqual(self.uploads(), [])
        self.assertEqual([l['id'] for l in self.logged if l['kind'] == 'asset' and l['do'] == 'reimport'], ['crate'])
        # a refused file: said, and let go at once
        status, sent = self.upload(sf.rigged_model(), 'rigged.glb')
        status, preview = self.ask('GET', '/assets/models/crate/reimport.json?upload=' + sent['upload'])
        self.assertEqual((status, preview['ok'], preview['refused']['code']), (200, False, 'skin'))
        self.assertEqual(self.uploads(), [])

    def test_a_prefab_exported_with_its_model_is_imported_into_another_library(self):
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.prefabs.save(PREFAB, prefab_doc(), 0)
        status, summary = self.ask('GET', f'/assets/bundles/prefab/{PREFAB}.json?models=1')
        self.assertEqual(status, 200, summary)
        self.assertEqual(([c['kind'] for c in summary['contents']], summary['file'], summary['missing']), (['model', 'prefab'], 'Yard.zip', []))
        status, alone = self.ask('GET', f'/assets/bundles/prefab/{PREFAB}.json?models=0')
        self.assertEqual([m['id'] for m in alone['missing']], ['crate'])
        status, data, headers = self.ask('GET', f'/assets/bundles/prefab/{PREFAB}.zip?models=1', plain=True)
        self.assertEqual((status, headers['Content-Type']), (200, 'application/zip'))
        self.assertIn("filename*=UTF-8''Yard.zip", headers['Content-Disposition'])
        self.assertEqual(len(data), summary['zipBytes'])
        status, model_zip, _ = self.ask('GET', '/assets/bundles/model/crate.zip', plain=True)
        self.assertEqual(zipfile.ZipFile(io.BytesIO(model_zip)).namelist(), ['README.txt', 'bundle.json', 'models/crate/asset.json', 'models/crate/model.glb'])
        # into this library again, its crate changed meanwhile: two conflicts
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict({k: v for k, v in record.items() if k != 'files'}, size=2), expected=1)
        status, sent = self.upload(data, 'Yard.zip', bundle=True)
        self.assertEqual(status, 201, sent)
        status, check = self.ask('GET', f'/assets/bundles/{sent["upload"]}.json')
        self.assertEqual(status, 200, check)
        self.assertTrue(check['ok'])
        plan = check['plan']
        self.assertEqual([(r['key'], r['state']) for r in plan['models']], [('model/crate', 'conflict')])
        self.assertEqual(plan['models'][0]['uses']['prefabs'], [dict(id=PREFAB, name='Yard', placements=1)])
        seen = asset_exchange.seen_of(plan)
        status, answer = self.ask('POST', f'/assets/bundles/{sent["upload"]}/import', {'choices': {}, 'seen': seen})
        # (the prefab is this library's own, but its crate is not this library's crate now: another prefab)
        self.assertEqual(plan['prefab']['state'], 'conflict')
        self.assertEqual((status, answer.get('code'), answer.get('conflicts')), (400, 'choice', ['model/crate', f'prefab/{PREFAB}']))
        choices = {'model/crate': 'keep', f'prefab/{PREFAB}': 'keep'}
        status, answer = self.ask('POST', f'/assets/bundles/{sent["upload"]}/import', {'choices': choices, 'seen': seen})
        self.assertEqual(status, 201, answer)
        self.assertEqual([(r['kind'], r['id'], r['action']) for r in answer['imported']][0], ('model', 'crate-2', 'kept both'))
        self.assertEqual(sorted(r['id'] for r in self.store.list('model')), ['crate', 'crate-2'])
        kept = [p for p in self.prefabs.list() if p['id'] != PREFAB]
        self.assertEqual(self.prefabs.load(kept[0]['id'])['pieces'][0]['generated']['model'], dict(asset='crate-2', revision=1))
        self.assertEqual(self.prefabs.load(PREFAB)['pieces'][0]['generated']['model'], dict(asset='crate', revision=1))
        self.assertEqual(self.uploads(), [])

    def test_a_refused_bundle_is_let_go_and_a_plain_prefab_names_what_the_library_lacks(self):
        status, sent = self.upload(b'PK\x03\x04 not a zip at all', 'cut.zip', bundle=True)
        status, check = self.ask('GET', f'/assets/bundles/{sent["upload"]}.json')
        self.assertEqual((status, check['ok'], check['refused']['code']), (200, False, 'bundle-zip'))
        self.assertTrue(check['refused']['remedy'])
        self.assertEqual(self.uploads(), [])
        status, taken = self.ask('POST', '/prefabs/import', {'document': prefab_doc(asset='lamp'), 'clash': 'copy'})
        self.assertIn(status, (200, 201), taken)
        self.assertEqual(taken['missingModels'], ['lamp'])


if __name__ == '__main__':
    unittest.main()
