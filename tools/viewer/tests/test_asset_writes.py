"""The writes under /assets/ (asset_writes.py; the asset library plan, 10.7 and 4.2), on a real server with a scratch
assets folder: a file sent to be imported is kept only as an upload until it is imported, its check says what was
found or why it is refused (and a refused file leaves nothing), the upload is bounded (by its length, by how many
wait, cut short), a model's edits save at the revision they were made on (409 with the revision otherwise) and keep
what they do not edit, Save as new and Duplicate make new models of the same file, favourites, delete into the deleted
assets and restore, every write logged with the asset, and a page elsewhere refused."""
import json
import shutil
import socket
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
import asset_writes  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402


class EditFields(unittest.TestCase):
    def test_model_material_and_look_edits_require_a_revision_and_a_nonblank_name(self):
        import look_writes
        import material_writes
        from projects import ProjectError

        for writer in (asset_writes, material_writes, look_writes):
            with self.subTest(writer=writer.__name__):
                store = mock.Mock()
                for revision in (None, True, False, 0, -1, 1.5, '1'):
                    body = {} if revision is None else dict(expectedRevision=revision)
                    with self.assertRaises(ProjectError) as error:
                        writer.save_edit(store, 'stone', body)
                    self.assertEqual(error.exception.status, 400)
                    self.assertIn('expectedRevision', error.exception.message)
                store.load.assert_not_called()
                store.load.return_value = dict(name='Stone', revision=2)
                for name in (None, '  ', 1, ['Stone']):
                    with self.assertRaises(ProjectError) as error:
                        writer.save_edit(store, 'stone', dict(expectedRevision=2, changes=dict(name=name)))
                    self.assertEqual((error.exception.status, error.exception.message), (400, 'Give a name.'))
                store.save.assert_not_called()
                store.save.return_value = dict(revision=3)
                writer.save_edit(store, 'stone', dict(expectedRevision=2, changes=dict(name='  ' + 'x' * 122)))
                self.assertEqual(store.save.call_args.args[2]['name'], 'x' * 120)
                self.assertEqual(store.save.call_args.kwargs['expected'], 2)


class Writes(unittest.TestCase):
    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='asset-writes-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        builds = SimpleNamespace(assets=self.root / 'assets', cache=self.root / 'cache')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=dict(maps={}, defaultMap=None), builds=builds))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.port = server.server_port
        self.base = f'http://127.0.0.1:{self.port}'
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

    def upload(self, data, name='Market Stall.glb'):
        from urllib.parse import quote
        return self.ask('POST', '/assets/uploads?name=' + quote(name), raw=data,
                        headers={'Content-Type': 'application/octet-stream'})

    def uploads(self):
        folder = self.store.state('uploads')
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def logs(self, do):
        return [line for line in self.logged if line['kind'] == 'asset' and line.get('do') == do]

    def test_an_import_is_kept_only_once_saved(self):
        status, sent = self.upload(sf.box_model(size=(3.0, 2.0, 1.5)))
        self.assertEqual(status, 201, sent)
        token = sent['upload']
        self.assertRegex(token, r'^[0-9a-f]{32}$')
        self.assertEqual(sent['fileName'], 'Market Stall.glb')
        # (the file's name chooses no path: the upload is the server's token)
        self.assertEqual(self.uploads(), sorted([f'{token}.glb', f'{token}.json']))
        self.assertEqual(self.store.list('model'), [])
        status, found = self.ask('GET', f'/assets/uploads/{token}.json')
        self.assertEqual(status, 200, found)
        self.assertTrue(found['ok'])
        self.assertEqual((found['id'], found['name']), ('market-stall', 'Market Stall'))
        facts = found['found']['facts']
        self.assertEqual(facts['tiles'], [2.0, 1.0])
        self.assertEqual(facts['triangles'], 12)
        self.assertEqual(found['found']['slots'][0]['name'], 'Baked')
        self.assertEqual({p['role'] for p in found['found']['slots'][0]['pictures']},
                         {'baseColor', 'normal', 'metallicRoughness', 'emissive'})
        self.assertTrue(all(v['within'] for v in found['found']['limits'].values()))
        # (the collision as the Build makes it from the start: filled boxes of the store's first cell)
        collision = found['found']['collision']
        self.assertEqual((collision['mode'], collision['cell'], collision['pieces'] >= 1), ('boxes', 24, True), collision)
        # still nothing in the library: the check writes nothing
        self.assertEqual(self.store.list('model'), [])
        status, saved = self.ask('POST', f'/assets/uploads/{token}/save', dict(name='Stall', tags=['Market', 'Urban']))
        self.assertEqual(status, 201, saved)
        self.assertEqual((saved['id'], saved['revision']), ('stall', 1))
        record = self.store.load('model', 'stall')
        self.assertEqual((record['tags'], record['origin']['file']), (['Market', 'Urban'], 'Market Stall.glb'))
        self.assertEqual(self.uploads(), [])
        self.assertEqual(self.logs('import')[0]['id'], 'stall')
        self.assertEqual(self.logs('import')[0]['assetKind'], 'model')
        # an upload imported is gone: saving it again finds nothing
        self.assertEqual(self.ask('POST', f'/assets/uploads/{token}/save', dict(name='Again'))[0], 404)

    def test_a_refused_file_says_why_and_leaves_nothing(self):
        status, sent = self.upload(sf.rigged_model(), 'vendor.glb')
        self.assertEqual(status, 201)
        status, found = self.ask('GET', f'/assets/uploads/{sent["upload"]}.json')
        self.assertEqual(status, 200)
        self.assertFalse(found['ok'])
        refused = found['refused']
        self.assertEqual(refused['code'], 'skin')
        self.assertIn('Vendor_Body', refused['where'])
        self.assertIn('Armature', refused['remedy'])
        self.assertEqual(self.uploads(), [])
        self.assertEqual(self.store.list('model'), [])
        # not a model at all
        status, sent = self.upload(b'not a model at all', 'notes.glb')
        status, found = self.ask('GET', f'/assets/uploads/{sent["upload"]}.json')
        self.assertFalse(found['ok'])
        self.assertTrue(found['refused']['remedy'])
        self.assertEqual(self.uploads(), [])

    def test_an_upload_is_bounded(self):
        # by its length, before a byte is kept
        with mock.patch.object(asset_writes, 'UPLOAD_BYTES', 64):
            status, said = self.upload(b'x' * 100)
        self.assertEqual((status, said['code'], said['limit'], said['found']), (413, 'limit-bytes', 64, 100))
        self.assertTrue(said['remedy'])
        self.assertEqual(self.uploads(), [])
        # by how many wait
        with mock.patch.object(asset_writes, 'UPLOADS_MOST', 1):
            self.assertEqual(self.upload(sf.box_model())[0], 201)
            status, said = self.upload(sf.box_model())
        self.assertEqual((status, said['code']), (409, 'busy'))
        # one cut short on the way keeps nothing
        before = self.uploads()
        with socket.create_connection(('127.0.0.1', self.port), timeout=10) as s:
            s.sendall(b'POST /assets/uploads?name=a.glb HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nContent-Type: '
                      b'application/octet-stream\r\nContent-Length: 5000\r\n\r\n' % self.port + b'glTF' * 10)
            s.shutdown(socket.SHUT_WR)
            reply = s.recv(4096)
        self.assertIn(b'400', reply.split(b'\r\n', 1)[0])
        self.assertEqual(self.uploads(), before)
        self.assertFalse(any(name.endswith('.part') for name in self.uploads()))
        # an empty one
        self.assertEqual(self.upload(b'')[0], 400)

    def test_cancel_lets_an_upload_go(self):
        status, sent = self.upload(sf.box_model())
        self.assertEqual(self.ask('DELETE', f'/assets/uploads/{sent["upload"]}')[0], 200)
        self.assertEqual(self.uploads(), [])
        self.assertEqual(self.ask('GET', f'/assets/uploads/{sent["upload"]}.json')[0], 404)
        self.assertEqual(self.ask('GET', '/assets/uploads/..%2f..%2fasset.json')[0], 404)

    def imported(self, name='Crate', aid='crate'):
        self.store.import_model(sf.box_model(), name=name, asset_id=aid, file_name='crate.glb', tags=['Prop'])

    def test_an_edit_saves_at_its_revision_and_keeps_the_rest(self):
        self.imported()
        status, saved = self.ask('PUT', '/assets/models/crate.json', dict(
            expectedRevision=1, changes=dict(size=1.5, pivot=[10, 0, 0], collision=dict(mode='none'),
                                             light=dict(density=0.5), flags=dict(cover=False))))
        self.assertEqual((status, saved['revision']), (200, 2), saved)
        record = self.store.load('model', 'crate')
        self.assertEqual((record['size'], record['pivot'], record['collision'], record['light'], record['flags']),
                         (1.5, [10, 0, 0], dict(mode='none', cell=24), dict(density=0.5), dict(cover=False)))
        # (a sub-record's fields the edit did not send are kept: the cell stays for a later Boxes)
        self.assertEqual((record['tags'], record['origin']['file'], record['name']), (['Prop'], 'crate.glb', 'Crate'))
        # an edit made on revision 1 now meets revision 2
        status, said = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=1, changes=dict(size=3)))
        self.assertEqual((status, said['code'], said['revision']), (409, 'conflict', 2))
        self.assertEqual(self.store.load('model', 'crate')['size'], 1.5)
        # flags none takes them out; a field this editor doesn't edit is refused
        status, saved = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=2, changes=dict(flags=None)))
        self.assertEqual(status, 200)
        self.assertNotIn('flags', self.store.load('model', 'crate'))
        self.assertEqual(self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=3, changes=dict(files={})))[0], 400)
        self.assertEqual(self.ask('PUT', '/assets/models/crate.json', dict(changes=dict(size=2)))[0], 400)
        # the store's own checks still hold
        status, said = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=3, changes=dict(size=0)))
        self.assertEqual(status, 422, said)
        # a rename is a save of the name, logged as one
        status, saved = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=3, changes=dict(name='Wooden crate')))
        self.assertEqual((status, self.store.load('model', 'crate')['name']), (200, 'Wooden crate'))
        self.assertEqual([line['name'] for line in self.logs('rename')], ['Wooden crate'])
        self.assertEqual(len(self.logs('save')), 2)

    def test_save_as_new_and_duplicate_make_new_models(self):
        self.imported()
        status, saved = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=1, changes=dict(size=2),
                                                                          asNew=dict(name='Crate, tall')))
        self.assertEqual((status, saved['id'], saved['revision'], saved['asNew']), (200, 'crate-tall', 1, True), saved)
        self.assertEqual(self.store.load('model', 'crate')['size'], 1)
        tall = self.store.load('model', 'crate-tall')
        self.assertEqual((tall['size'], tall['name'], tall['files']), (2, 'Crate, tall', self.store.load('model', 'crate')['files']))
        status, copy = self.ask('POST', '/assets/models/crate/duplicate', {})
        self.assertEqual((status, copy['id'], copy['name']), (201, 'crate-copy', 'Crate copy'))
        self.assertEqual(self.logs('duplicate')[0]['source'], 'crate')

    def test_favourites_delete_and_restore(self):
        self.imported()
        self.imported('Lamp', 'lamp')
        self.assertEqual(self.ask('POST', '/assets/models/crate/favourite', dict(on=True))[0], 200)
        listing = self.ask('GET', '/assets/models.json')[1]
        self.assertEqual({r['id']: r.get('favourite', False) for r in listing['models']}, dict(crate=True, lamp=False))
        self.assertEqual(listing['deleted'], 0)
        self.assertEqual(self.ask('POST', '/assets/models/ghost/favourite', dict(on=True))[0], 404)
        # delete at the revision shown: a newer one is refused
        self.assertEqual(self.ask('DELETE', '/assets/models/crate.json?expectedRevision=2')[0], 409)
        status, gone = self.ask('DELETE', '/assets/models/crate.json?expectedRevision=1')
        self.assertEqual((status, gone['name']), (200, 'Crate'), gone)
        listing = self.ask('GET', '/assets/models.json')[1]
        self.assertEqual(([r['id'] for r in listing['models']], listing['deleted']), (['lamp'], 1))
        status, kept = self.ask('GET', '/assets/deleted.json')
        [row] = kept['deleted']
        self.assertEqual((row['id'], row['name'], row['revision']), ('crate', 'Crate', 1))
        self.assertRegex(row['when'], r'^\d{8}$')
        # the record of a deleted model is a 404 that names what is kept of it
        status, said = self.ask('GET', '/assets/models/crate.json')
        self.assertEqual((status, said['deleted']['entry']), (404, row['entry']))
        # another model under its id since: the restore waits
        self.imported('Other crate', 'crate')
        status, said = self.ask('POST', '/assets/restore', dict(kind='model', entry=row['entry']))
        self.assertEqual((status, said['code']), (409, 'taken'))
        self.store.delete('model', 'crate')
        status, back = self.ask('POST', '/assets/restore', dict(kind='model', entry=row['entry']))
        self.assertEqual((status, back['id'], back['name']), (200, 'crate', 'Crate'), back)
        # back with its star
        listing = self.ask('GET', '/assets/models.json')[1]
        self.assertTrue(next(r for r in listing['models'] if r['id'] == 'crate').get('favourite'))
        self.assertEqual([line['do'] for line in self.logged if line['kind'] == 'asset' and line.get('id') == 'crate'],
                         ['favourite', 'delete', 'restore'])

    def test_a_page_elsewhere_is_refused(self):
        self.imported()
        for method, path, body in (('DELETE', '/assets/models/crate.json', None), ('POST', '/assets/models/crate/duplicate', {}),
                                   ('PUT', '/assets/models/crate.json', dict(expectedRevision=1, changes=dict(size=2)))):
            status, _ = self.ask(method, path, body, headers={'Origin': 'http://elsewhere.example'})
            self.assertEqual(status, 403, (method, path))
        self.assertEqual(self.store.load('model', 'crate')['revision'], 1)
        self.assertEqual(len(self.store.list('model')), 1)

    def test_the_record_says_what_the_asset_view_edits(self):
        self.imported()
        rec = self.ask('GET', '/assets/models/crate.json')[1]
        self.assertEqual((rec['size'], rec['pivot'], rec['origin']['file']), (1, [0, 0, 0], 'crate.glb'))
        # (the modes the Build makes: hulls and none today; a later stage's appear as the Build makes them)
        self.assertIn('hulls', rec['collision']['modes'])
        self.assertIn('none', rec['collision']['modes'])
        [slot] = rec['pictures']
        roles = {t['role']: t for t in slot['textures']}
        self.assertEqual(set(roles), {'Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc'})
        self.assertEqual({p['role'] for p in roles['Diffuse']['pictures']}, {'baseColor', 'emissive'})
        self.assertEqual(roles['Diffuse']['limit'], 1024)
        status, none = self.ask('GET', '/assets/models/crate/collision.json?mode=none')
        self.assertEqual((status, none['solids']), (200, []))
        status, hulls = self.ask('GET', '/assets/models/crate/collision.json?mode=hulls')
        self.assertEqual(len(hulls['solids']), 1)
        self.assertEqual(self.ask('GET', '/assets/models/crate/collision.json?mode=sponge')[0], 400)

    def test_the_tiles_and_cover_of_a_mode_and_cell_before_saving(self):
        self.imported()
        # (the crate, 128 by 256 by 64 units on a tile corner: what one placement does to the tiles round it)
        status, boxes = self.ask('GET', '/assets/models/crate/tiles.json')
        self.assertEqual((status, boxes['mode'], boxes['cell']), (200, 'boxes', 24), boxes)
        self.assertGreaterEqual(boxes['counts']['filled'] + boxes['counts']['partly'], 2, boxes)
        self.assertGreater(boxes['counts']['covered'], 0, boxes)
        self.assertEqual(sorted(boxes['covers']), sorted(k for k in ('low', 'high') if boxes['counts'][k]))
        self.assertIn('it fills', boxes['words'])
        status, hulls = self.ask('GET', '/assets/models/crate/tiles.json?mode=hulls')
        self.assertEqual((status, hulls['mode'], hulls['cell']), (200, 'hulls', None))
        self.assertEqual(self.ask('GET', '/assets/models/crate/tiles.json?mode=none')[1]['none'], True)
        self.assertEqual(self.ask('GET', '/assets/models/crate/tiles.json?mode=boxes&cell=12')[1]['cell'], 12)
        self.assertEqual(self.ask('GET', '/assets/models/crate/tiles.json?mode=sponge')[0], 400)
        self.assertEqual(self.ask('GET', '/assets/models/crate/tiles.json?mode=boxes&cell=7')[0], 400)
        self.assertEqual(self.ask('GET', '/assets/models/lamp/tiles.json')[0], 404)
        # (the same forecast as the map maker's asset show: model_tiles.of_asset)
        import asset_model
        import model_tiles
        record = self.store.load('model', 'crate')
        geo, _ = asset_model.cached(None, 'x' * 64, record, self.store.read_file('model', 'crate', 'model.glb', record))
        self.assertEqual(model_tiles.of_asset(record, geo)['counts'], boxes['counts'])
        self.assertEqual(self.store.load('model', 'crate')['revision'], 1)        # (a read writes nothing)

    def test_a_slots_glow_strength_is_saved_and_shown(self):
        self.imported()
        rec = self.ask('GET', '/assets/models/crate.json')[1]
        [slot] = rec['slots']
        self.assertEqual(slot['glow'], 1.0)
        status, saved = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=1, changes=dict(
            slots=[dict(name=slot['name'], glow=4.5)])))
        self.assertEqual((status, saved['revision']), (200, 2), saved)
        record = self.store.load('model', 'crate')
        self.assertEqual(record['slots'][0]['glow'], 4.5)
        self.assertEqual(record['slots'][0]['name'], slot['name'])          # (the rest of the slot kept)
        rec = self.ask('GET', '/assets/models/crate.json')[1]
        self.assertEqual(rec['slots'][0]['glow'], 4.5)
        self.assertEqual(next(iter(rec['materials'].values()))['scalars']['EmsValue'], 4.5)
        # back to 1: taken out of the record, as an import leaves it
        self.assertEqual(self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=2, changes=dict(
            slots=[dict(name=slot['name'], glow=1)])))[0], 200)
        self.assertNotIn('glow', self.store.load('model', 'crate')['slots'][0])
        # the store's range, an unknown slot and another field of a slot refused, nothing written
        for bad, code in ((dict(name=slot['name'], glow=17), 422), (dict(name='Other', glow=2), 400),
                          (dict(name=slot['name'], glow=2, source=None), 400), (dict(name=slot['name'], glow='bright'), 400)):
            self.assertEqual(self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=3, changes=dict(slots=[bad])))[0], code, bad)
        self.assertEqual(self.store.load('model', 'crate')['revision'], 3)

    def test_two_slots_named_alike_are_edited_by_their_place_in_the_file(self):
        # (KB-176: two of the file's materials both named Metal, sources 0 and 1; a glow given to one is saved on it
        # alone, by its source, and the page record shows each slot's own; a name two slots share names neither)
        g = sf.Glb()
        mats = [g.material('Metal', base=g.picture(sf.png_bytes(c), 'p%d' % k)) for k, c in enumerate(((90, 90, 95), (160, 60, 40)))]
        roots = []
        for k, m in enumerate(mats):
            pos, nrm, uv, idx = sf.box_arrays((1.0, 1.0, 1.0))
            roots.append(g.node(g.mesh(pos, idx, nrm, uv, m), name='Part%d' % k, translation=[k * 1.5, 0.0, 0.0]))
        g.scene(roots)
        self.store.import_model(g.data(), name='Twins', asset_id='twins', file_name='twins.glb')
        record = self.store.load('model', 'twins')
        self.assertEqual([(s['name'], s['source']) for s in record['slots']], [('Metal', 0), ('Metal', 1)])
        # a name both slots have, sent alone, is refused with what to send instead, and nothing written (it saved the
        # glow on the last of them alone)
        status, said = self.ask('PUT', '/assets/models/twins.json', dict(expectedRevision=1, changes=dict(
            slots=[dict(name='Metal', glow=5)])))
        self.assertEqual(status, 400, said)
        self.assertIn('source', said['error'])
        self.assertEqual(self.store.load('model', 'twins')['revision'], 1)
        rec = self.ask('GET', '/assets/models/twins.json')[1]
        self.assertEqual([s.get('source') for s in rec['slots']], [0, 1])
        status, saved = self.ask('PUT', '/assets/models/twins.json', dict(expectedRevision=1, changes=dict(
            slots=[dict(name='Metal', source=0, glow=2)])))
        self.assertEqual((status, saved.get('revision')), (200, 2), saved)
        slots = self.store.load('model', 'twins')['slots']
        self.assertEqual([s.get('glow') for s in slots], [2, None], slots)
        rec = self.ask('GET', '/assets/models/twins.json')[1]
        self.assertEqual([s['glow'] for s in rec['slots']], [2.0, 1.0], rec['slots'])
        self.assertEqual([rec['materials'][s['material']]['scalars']['EmsValue'] for s in rec['slots']], [2.0, 1.0])
        # a source the model has not, or one whose slot has another name, is refused too
        for bad in (dict(source=7, glow=3), dict(name='Glass', source=1, glow=3), dict(source=True, glow=3)):
            self.assertEqual(self.ask('PUT', '/assets/models/twins.json', dict(expectedRevision=2, changes=dict(slots=[bad])))[0], 400, bad)
        self.assertEqual(self.store.load('model', 'twins')['revision'], 2)
        # the other slot by its source, bound to a material of the user's: the first keeps its glow and stays unbound
        sf.save_material(self.store, 'steel')
        status, saved = self.ask('PUT', '/assets/models/twins.json', dict(expectedRevision=2, changes=dict(
            slots=[dict(name='Metal', source=1, material=dict(asset='steel', revision=1))])))
        self.assertEqual(status, 200, saved)
        slots = self.store.load('model', 'twins')['slots']
        self.assertEqual([(s.get('glow'), s.get('material')) for s in slots], [(2, None), (None, dict(asset='steel', revision=1))])
        rec = self.ask('GET', '/assets/models/twins.json')[1]
        self.assertEqual([s.get('binding') for s in rec['slots']], [None, dict(asset='steel', revision=1)], rec['slots'])
        self.assertEqual([s.get('bound') for s in rec['slots']], [None, 'steel'])


if __name__ == '__main__':
    unittest.main()
