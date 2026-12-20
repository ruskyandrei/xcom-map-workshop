"""A material made from pictures, written from the page (material_writes.py; the asset library plan, 10.6 and 10.7;
mock 5B; stage L4b), on a real server with a scratch assets folder: pictures sent are kept only until the draft that
names them is saved or let go, their reading says each one's role and why and each refusal with its remedy, a draft's
page record is made before anything is saved, Save makes a new material, an edit saves at the revision it was made on
(409 otherwise) with its pictures replaced, its sizes and green chosen, Save as new and Duplicate make new ones,
favourites, delete with who names it, the deleted list and restore for both kinds, a model's slot bound to a material
and back to the file's own, and a page elsewhere refused. Pictures made in code, no real picture."""
import json
import re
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
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402

FLAT = sf.png_bytes((128, 128, 255), (128, 64))


class Writes(unittest.TestCase):
    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='material-writes-'))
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
            with urlopen(Request(self.base + path, data=data, method=method, headers=h), timeout=120) as r:
                return r.status, json.loads(r.read() or b'null')
        except HTTPError as error:
            return error.code, json.loads(error.read() or b'null')

    def send(self, data, name):
        status, sent = self.ask('POST', '/assets/pictures?name=' + quote(name), raw=data,
                                headers={'Content-Type': 'application/octet-stream'})
        self.assertEqual(status, 201, sent)
        return sent['upload']

    def waiting(self):
        folder = self.store.state('pictures')
        return sorted(p.suffix for p in folder.iterdir()) if folder.is_dir() else []

    def made(self, name='Limewash'):
        colour = self.send(sf.png_bytes((210, 200, 180), (128, 64)), f'{name}_BaseColor.png')
        normal = self.send(FLAT, f'{name}_NormalDX.png')
        return colour, normal

    def test_pictures_read_drafted_and_saved(self):
        colour, normal = self.made()
        status, reading = self.ask('POST', '/assets/materials/reading.json', dict(uploads=[colour, normal]))
        self.assertEqual(status, 200, reading)
        self.assertEqual(reading['roles'], dict(colour=colour, normal=normal))
        self.assertEqual((reading['name'], reading['normal']['green'], reading['normal']['by']), ('Limewash', 'directx', 'name'))
        pictures = dict(colour=dict(upload=colour), normal=dict(upload=normal))
        status, page = self.ask('POST', '/assets/materials/draft.json', dict(pictures=pictures, fields={}, name='Limewash'))
        self.assertEqual(status, 200, page)
        self.assertTrue(page['draft'])
        self.assertEqual(page['built']['Diffuse'], [128, 64])
        self.assertEqual(page['fields']['repeat'], [192.0, 192.0])
        self.assertTrue(all(u['works'] for u in page['uses']))
        self.assertIn(page['material'], page['materials'])
        self.assertEqual([c['size'] for c in page['weight']['choices']['colour']], [[128, 64], [64, 64]])
        # (its textures are made in the cache, the Build's own blocks: the page draws them)
        for t in page['textures'].values():
            self.assertTrue(t['url'].startswith('/cache-assets/textures/'))
            with urlopen(self.base + t['url'], timeout=60) as r:
                self.assertEqual((r.status, r.read(4)), (200, b'DDS '))
        self.assertEqual(self.store.list('material'), [])          # (a draft writes nothing to the library)
        # a size chosen and the green given: the draft's record says so
        status, page = self.ask('POST', '/assets/materials/draft.json', dict(
            pictures=pictures, fields=dict(sizes=dict(colour=[64, 64]), normal=dict(green='opengl', by='given'),
                                           repeat=[288, 192], mapping='along', surface='plaster')))
        self.assertEqual(status, 200, page)
        self.assertEqual((page['built']['Diffuse'], page['fields']['normal'], page['fields']['mapping']),
                         ([64, 64], dict(green='opengl', by='given'), 'along'))
        self.assertEqual(page['mapping'], dict(mode='size', u=288.0, v=192.0, world=True, modeV='fit'))
        # saved: a new material, its pictures let go
        status, saved = self.ask('POST', '/assets/materials.json', dict(name='Limewash', tags=['plaster'], pictures=pictures,
                                                                       fields=dict(repeat=[192, 192], surface='plaster')))
        self.assertEqual((status, saved['id'], saved['revision'], saved['kind']), (201, 'limewash', 1, 'material'), saved)
        self.assertEqual(self.waiting(), [])
        record = self.store.load('material', 'limewash')
        self.assertEqual((record['pictures'], record['surface'], record['tags'], record['origin']['how']),
                         (dict(colour='colour.png', normal='normal.png'), 'plaster', ['plaster'], 'made'))
        listing = self.ask('GET', '/assets/materials.json')[1]['materials']
        self.assertEqual(listing[0]['facts'], dict(pictures=['colour', 'normal'], repeat=[192.0, 192.0], mapping='tile',
                                                   surface='plaster', sizes=dict(colour=[128, 64], normal=[128, 64])))
        self.assertEqual([line['do'] for line in self.logged if line['kind'] == 'asset' and line.get('id') == 'limewash'], ['save'])

    def test_refusals_say_their_remedy(self):
        bad = self.send(b'v/1\x01 an EXR is not taken', 'wall_normal.exr')
        colour = self.send(sf.png_bytes((90, 90, 90), (64, 64)), 'wall_BaseColor.png')
        reading = self.ask('POST', '/assets/materials/reading.json', dict(uploads=[colour, bad]))[1]
        refused = next(r for r in reading['rows'] if r['key'] == bad)['refused']
        self.assertEqual(refused['code'], 'picture-kind')
        self.assertIn('save it as a PNG', refused['remedy'])
        status, said = self.ask('POST', '/assets/materials/draft.json', dict(pictures=dict(normal=dict(upload=bad))))
        self.assertEqual((status, said['code']), (400, 'material-colour'))
        status, said = self.ask('POST', '/assets/materials/draft.json', dict(pictures=dict(colour=dict(upload=colour),
                                                                                             normal=dict(upload=bad))))
        self.assertEqual((status, said['code']), (422, 'picture-kind'), said)
        status, said = self.ask('POST', '/assets/materials/draft.json', dict(
            pictures=dict(colour=dict(upload=colour)), fields=dict(sizes=dict(colour=[100, 64]))))
        self.assertEqual(status, 422, said)
        self.assertEqual(self.ask('POST', '/assets/materials/draft.json', dict(pictures=dict(colour=dict(upload='0' * 32))))[0], 404)
        self.assertEqual(self.ask('DELETE', f'/assets/pictures/{bad}')[0], 200)
        # (a picture larger than the reader takes is refused before a byte is kept: picture_file.BYTES)
        with mock.patch('picture_file.BYTES', 32):
            status, said = self.ask('POST', '/assets/pictures?name=big.png', raw=b'\0' * 64,
                                    headers={'Content-Type': 'application/octet-stream'})
        self.assertEqual((status, said['code']), (413, 'limit-bytes'))
        self.assertIn('1,024 pixels', said['remedy'])

    def test_an_edit_at_its_revision_a_picture_replaced_save_as_new_and_duplicate(self):
        sf.save_material(self.store, 'dado', 'Blue dado', colour=(40, 70, 160), size=(128, 64))
        # a rename alone
        status, saved = self.ask('PUT', '/assets/materials/dado.json', dict(expectedRevision=1, changes=dict(name='Dado')))
        self.assertEqual((status, saved['revision']), (200, 2), saved)
        self.assertEqual(self.store.load('material', 'dado')['name'], 'Dado')
        # the pictures and fields whole: the normal replaced, the colour kept, the repeat and mapping set
        normal = self.send(sf.png_bytes((128, 128, 255), (64, 64)), 'dado_nrm_gl.png')
        body = dict(expectedRevision=2, changes=dict(tags=['tile']), pictures=dict(colour=dict(kept=True), normal=dict(upload=normal)),
                    fields=dict(repeat=[192, 180], mapping='along', surface='tile'))
        status, page = self.ask('POST', '/assets/materials/draft.json', dict(body, source=dict(id='dado', revision=2)))
        self.assertEqual((status, page['fields']['normal']['green']), (200, 'opengl'), page)
        status, saved = self.ask('PUT', '/assets/materials/dado.json', dict(body, expectedRevision=1))
        self.assertEqual((status, saved['code'], saved['revision']), (409, 'conflict', 2))
        status, saved = self.ask('PUT', '/assets/materials/dado.json', body)
        self.assertEqual((status, saved['revision']), (200, 3), saved)
        record = self.store.load('material', 'dado')
        self.assertEqual((record['repeat'], record['mapping'], record['normal'], record['tags'], record['name']),
                         ([192.0, 180.0], 'along', dict(green='opengl', by='name'), ['tile'], 'Dado'))
        self.assertEqual(self.waiting(), [])
        # a picture taken away
        status, saved = self.ask('PUT', '/assets/materials/dado.json', dict(expectedRevision=3, pictures=dict(colour=dict(kept=True)),
                                                                           fields=dict(repeat=[192, 180], mapping='along')))
        self.assertEqual(status, 200, saved)
        self.assertNotIn('normal', self.store.load('material', 'dado')['pictures'])
        # save as new, and duplicate
        status, saved = self.ask('PUT', '/assets/materials/dado.json', dict(expectedRevision=4, asNew=dict(name='Dado, green'),
                                                                           pictures=dict(colour=dict(kept=True)), fields=dict(repeat=[96, 96])))
        self.assertEqual((status, saved['id'], saved['asNew']), (200, 'dado-green', True), saved)
        self.assertEqual((self.store.load('material', 'dado-green')['repeat'], self.store.load('material', 'dado')['revision']),
                         ([96.0, 96.0], 4))
        status, copy = self.ask('POST', '/assets/materials/dado/duplicate', {})
        self.assertEqual((status, copy['id'], copy['name']), (201, 'dado-copy', 'Dado copy'))

    def test_a_picture_replaced_or_added_is_saved_with_its_bytes(self):
        """KB-168: a saved material's colour picture replaced by one sent is saved with the bytes sent, and a role it
        had no picture for is added; a picture kept where nothing is saved to keep is refused, never left out quietly;
        an upload that is gone says which picture it was and what to do, never keeping the saved one."""
        sf.save_material(self.store, 'dado', 'Blue dado', colour=(40, 70, 160), size=(128, 64), normal=False)
        small = sf.png_bytes((200, 30, 30), (64, 64))
        colour, normal = self.send(small, 'dado_64.png'), self.send(FLAT, 'dado_normal_dx.png')
        status, saved = self.ask('PUT', '/assets/materials/dado.json', dict(
            expectedRevision=1, pictures=dict(colour=dict(upload=colour), normal=dict(upload=normal)), fields=dict(repeat=[192, 192])))
        self.assertEqual((status, saved['revision']), (200, 2), saved)
        record, files, _ = self.store.capture('material', 'dado')
        self.assertEqual((files[record['pictures']['colour']], sorted(record['pictures'])), (small, ['colour', 'normal']))
        self.assertEqual(self.ask('GET', '/assets/materials/dado.json')[1]['pictures']['colour']['width'], 64)
        # a picture kept where nothing is saved to keep: a new material's, a draft's, a role the saved one lacks
        colour = self.send(small, 'new_colour.png')
        for path, body in (('/assets/materials/draft.json', dict(pictures=dict(colour=dict(upload=colour), shine=dict(kept=True)))),
                           ('/assets/materials.json', dict(name='New', pictures=dict(colour=dict(upload=colour), shine=dict(kept=True)))),
                           ('/assets/materials/dado.json', dict(expectedRevision=2, pictures=dict(colour=dict(kept=True), shine=dict(kept=True))))):
            with self.subTest(path):
                status, said = self.ask('PUT' if path.startswith('/assets/materials/dado') else 'POST', path, body)
                self.assertEqual((status, said.get('code')), (400, 'material-kept'), said)
                self.assertIn('shine', said['error'])
        self.assertEqual(self.store.load('material', 'dado')['revision'], 2)
        # an upload that is gone (let go, or left longer than pictures wait): the picture named, what to do said
        self.assertEqual(self.ask('DELETE', f'/assets/pictures/{colour}')[0], 200)
        status, said = self.ask('PUT', '/assets/materials/dado.json', dict(expectedRevision=2, pictures=dict(colour=dict(upload=colour)),
                                                                          fields=dict(repeat=[192, 192])))
        self.assertEqual((status, said['code']), (404, 'missing'), said)
        self.assertIn('colour picture', said['error'])
        self.assertIn('again', said['remedy'])
        self.assertEqual(self.store.load('material', 'dado')['revision'], 2)

    def test_materials_named_as_the_routes_are_edited_and_deleted(self):
        """KB-192: a material whose id is `draft` or `reading` (made from the page, as a name Draft gives, or by an
        agent) opens, is saved, renamed and deleted, as any other; the draft and reading routes stay POST's alone."""
        colour = self.send(sf.png_bytes((90, 120, 60), (64, 64)), 'draft_colour.png')
        status, made = self.ask('POST', '/assets/materials.json', dict(name='Draft', pictures=dict(colour=dict(upload=colour)), fields={}))
        self.assertEqual((status, made['id']), (201, 'draft'), made)
        sf.save_material(self.store, 'reading', 'Reading')
        for aid in ('draft', 'reading'):
            with self.subTest(aid):
                status, page = self.ask('GET', f'/assets/materials/{aid}.json')
                self.assertEqual((status, page['name']), (200, aid.title()), page)
                status, saved = self.ask('PUT', f'/assets/materials/{aid}.json', dict(expectedRevision=1, changes=dict(name=f'{aid.title()} 2')))
                self.assertEqual((status, saved.get('revision')), (200, 2), saved)
                status, saved = self.ask('PUT', f'/assets/materials/{aid}.json', dict(
                    expectedRevision=2, pictures=dict(colour=dict(kept=True)), fields=dict(repeat=[96, 96])))
                self.assertEqual((status, saved.get('revision')), (200, 3), saved)
                self.assertEqual(self.store.load('material', aid)['repeat'], [96.0, 96.0])
                status, gone = self.ask('DELETE', f'/assets/materials/{aid}.json?expectedRevision=3')
                self.assertEqual((status, gone.get('id')), (200, aid), gone)
        self.assertEqual(self.store.list('material'), [])
        # (the draft's page record and the reading are still the POSTs': nothing saved by them)
        colour = self.send(sf.png_bytes((90, 120, 60), (64, 64)), 'draft_colour.png')
        self.assertEqual(self.ask('POST', '/assets/materials/reading.json', dict(uploads=[colour]))[0], 200)
        status, page = self.ask('POST', '/assets/materials/draft.json', dict(pictures=dict(colour=dict(upload=colour))))
        self.assertEqual((status, page.get('draft')), (200, True), page)
        self.assertEqual(self.store.list('material'), [])

    def test_the_limits_on_pictures_are_the_pages_and_said(self):
        """KB-191: the most pictures read together is one number on both sides (the page refuses more before sending
        any), within what the pile keeps waiting; more is refused with the limit said; a full pile says what to do
        with pictures, not with models to import."""
        import asset_writes
        import material_writes
        page = (HERE.parent / 'web' / 'material_view_rules.js').read_text(encoding='utf-8')
        found = re.search(r'export const PICTURES_AT_ONCE = (\d+);', page)
        self.assertIsNotNone(found, 'material_view_rules.js names no PICTURES_AT_ONCE')
        self.assertEqual(int(found.group(1)), material_writes.READING_MOST)
        self.assertLessEqual(material_writes.READING_MOST, asset_writes.PICTURES_MOST)
        sent = [self.send(sf.png_bytes((90, 90, 90), (8, 8)), f'p{k}_BaseColor.png') for k in range(material_writes.READING_MOST + 1)]
        status, said = self.ask('POST', '/assets/materials/reading.json', dict(uploads=sent))
        self.assertEqual((status, said.get('code'), said.get('limit'), said.get('found')),
                         (400, 'limit-pictures', material_writes.READING_MOST, len(sent)), said)
        self.assertIn(f'at most {material_writes.READING_MOST}', said['error'])
        self.assertEqual(self.ask('POST', '/assets/materials/reading.json', dict(uploads=sent[:-1]))[0], 200)
        # (the pile full: the words are a picture's)
        sent += [self.send(sf.png_bytes((90, 90, 90), (8, 8)), f'q{k}.png') for k in range(asset_writes.PICTURES_MOST - len(sent))]
        status, said = self.ask('POST', '/assets/pictures?name=one.png', raw=sf.png_bytes(), headers={'Content-Type': 'application/octet-stream'})
        self.assertEqual((status, said.get('code'), said.get('limit')), (409, 'busy', asset_writes.PICTURES_MOST), said)
        self.assertIn('pictures', said['error'])
        self.assertNotIn('import', said['error'])
        self.assertIn('close', said['remedy'])

    def test_favourites_delete_the_deleted_list_and_restore(self):
        sf.save_material(self.store, 'dado', 'Blue dado')
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.store.load('model', 'crate')
        record['slots'][0]['material'] = dict(asset='dado', revision=1)
        self.store.save('model', 'crate', record, expected=1)
        self.assertEqual(self.ask('POST', '/assets/materials/dado/favourite', dict(on=True))[0], 200)
        self.assertTrue(self.ask('GET', '/assets/materials.json')[1]['materials'][0]['favourite'])
        status, gone = self.ask('DELETE', '/assets/materials/dado.json?expectedRevision=1')
        self.assertEqual((status, gone['kind'], [u['id'] for u in gone['users']]), (200, 'material', ['crate']), gone)
        [row] = self.ask('GET', '/assets/deleted.json')[1]['deleted']
        self.assertEqual((row['kind'], row['id']), ('material', 'dado'))
        status, back = self.ask('POST', '/assets/restore', dict(kind='material', entry=row['entry']))
        self.assertEqual((status, back['kind'], back['id']), (200, 'material', 'dado'), back)
        # (a kind the deleted list does not hold is refused; a saved look's is restored since stage M6: test_look_writes.py)
        self.assertEqual(self.ask('POST', '/assets/restore', dict(kind='prefab', entry='x'))[0], 400)

    def test_a_models_slot_bound_and_back_to_the_files_own(self):
        sf.save_material(self.store, 'dado', 'Blue dado')
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        slot = self.store.load('model', 'crate')['slots'][0]['name']
        status, saved = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=1, changes=dict(
            slots=[dict(name=slot, material=dict(asset='dado', revision=1))])))
        self.assertEqual(status, 200, saved)
        self.assertEqual(self.store.load('model', 'crate')['slots'][0]['material'], dict(asset='dado', revision=1))
        self.assertEqual(self.ask('GET', '/assets/models/crate.json')[1]['slots'][0]['bound'], 'dado')
        status, said = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=2, changes=dict(
            slots=[dict(name=slot, material=dict(asset='gone', revision=1))])))
        self.assertEqual((status, said['code']), (422, 'slot-material'))
        status, said = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=2, changes=dict(
            slots=[dict(name=slot, material=dict(game='A.B.C'))])))
        self.assertEqual(status, 400)
        status, saved = self.ask('PUT', '/assets/models/crate.json', dict(expectedRevision=2, changes=dict(
            slots=[dict(name=slot, material=None)])))
        self.assertEqual(status, 200, saved)
        self.assertNotIn('material', self.store.load('model', 'crate')['slots'][0])

    def test_the_slots_offer_is_the_users_materials(self):
        import material_offer
        sf.save_material(self.store, 'dado', 'Blue dado')
        [row] = material_offer.mine(self.store, 'slot', self.root / 'cache')
        self.assertEqual((row['asset'], row['status'], row['zone']), ('dado', 'offered', dict(material=dict(asset='dado', revision=1))))

    def test_a_page_elsewhere_is_refused(self):
        sf.save_material(self.store, 'dado', 'Blue dado')
        elsewhere = {'Origin': 'http://elsewhere.example'}
        for method, path, body in (('DELETE', '/assets/materials/dado.json', None), ('POST', '/assets/materials/dado/duplicate', {}),
                                   ('PUT', '/assets/materials/dado.json', dict(expectedRevision=1, changes=dict(name='X'))),
                                   ('POST', '/assets/materials.json', dict(name='X', pictures={})),
                                   ('POST', '/assets/materials/draft.json', dict(pictures={}))):
            status, _ = self.ask(method, path, body, headers=elsewhere)
            self.assertEqual(status, 403, (method, path))
        status, _ = self.ask('POST', '/assets/pictures?name=a.png', raw=b'\x89PNG', headers=dict(elsewhere, **{'Content-Type': 'application/octet-stream'}))
        self.assertEqual(status, 403)
        self.assertEqual(self.store.load('material', 'dado')['revision'], 1)


if __name__ == '__main__':
    unittest.main()
