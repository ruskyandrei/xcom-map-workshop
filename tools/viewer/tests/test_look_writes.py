"""Saved looks read and written from the page (look_writes.py; the asset library plan, 12.4; mock 8A; stage M6), on a
real server with a scratch assets folder: what a look saved from a wall would keep, Save as look (a material the library
lacks a note, never a refusal), the listing with what the page's In this map compares by, one look, a look given to two
walls with what does not fit said, a rename at the revision it was made on (409 otherwise), Duplicate, a star, Delete
and Restore with the walls' copies untouched, and a page elsewhere refused. The walls are made in code."""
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
from asset_store import AssetStore  # noqa: E402
import saved_looks  # noqa: E402

BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
BAR_A = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
TIRE_C = 'URB_TireMerchant_FRAC.Meshes.TireMerchantWallC_FRACTURED'


def wall(**numbers):
    n = dict(free=1, x0=0, x1=288, y0=-8, y1=8, z0=-16, z1=256, tall='repeat', openings=[], seed=7,
             look=dict(mesh=BAR_B, measure=1))
    n.update(numbers)
    return dict(kind='fracWall', version=5, wall=n)


DRESSED = wall(sides={'A': {'surface': {'material': {'asset': 'red-brick', 'revision': 1}},
                            'band': {'material': {'game': 'URB_Bar.Materials.Bar_Tile'}}},
                      'B': {'look': {'mesh': BAR_A, 'measure': 1}, 'side': 'B'}},
               materials={'trim': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}}, seed=3, x1=480)


class Writes(unittest.TestCase):
    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='look-writes-'))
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

    def ask(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        h = dict(headers or {})
        if body is not None:
            h['Content-Type'] = 'application/json'
        try:
            with urlopen(Request(self.base + path, data=data, method=method, headers=h), timeout=120) as r:
                return r.status, json.loads(r.read() or b'null')
        except HTTPError as error:
            return error.code, json.loads(error.read() or b'null')

    def saved(self, name='Red brick wall', generated=DRESSED, **more):
        status, made = self.ask('POST', '/assets/looks.json', dict(name=name, generated=generated, **more))
        self.assertEqual(status, 201, made)
        return made

    def test_a_walls_look_drafted_saved_listed_and_read(self):
        status, draft = self.ask('POST', '/assets/looks/draft.json', dict(generated=DRESSED))
        self.assertEqual(status, 200, draft)
        self.assertEqual(draft['choices'], saved_looks.choices_of(DRESSED))
        self.assertTrue(draft['keeps'][0].startswith('Face 1: Bar Int Wall B, side A'))
        self.assertEqual(draft['leaves'], list(saved_looks.LEAVES))
        # (a material from pictures the library lacks: warned of, never refused)
        self.assertEqual([n['code'] for n in draft['notes']], ['look-material-missing'])
        self.assertEqual([r.get('state') for r in draft['materials']], ['missing', None, None])
        self.assertEqual(self.store.list('look'), [])               # (nothing written)
        made = self.saved(setting='bar interior', tags=['brick'])
        self.assertEqual((made['id'], made['revision'], made['kind']), ('red-brick-wall', 1, 'look'))
        self.assertEqual([n['code'] for n in made['notes']], ['look-material-missing'])
        record = self.store.load('look', 'red-brick-wall')
        self.assertEqual((record['piece'], record['setting'], record['tags'], record['origin']['how']),
                         ('wall', 'bar interior', ['brick'], 'made'))
        self.assertEqual(record['choices'], saved_looks.choices_of(DRESSED))
        status, listed = self.ask('GET', '/assets/looks.json')
        self.assertEqual(status, 200, listed)
        self.assertEqual(listed['left'], sorted(saved_looks.LEFT))
        row = listed['looks'][0]
        self.assertEqual((row['id'], row['base']['name'], row['choices']), ('red-brick-wall', 'Bar Int Wall B', record['choices']))
        status, read = self.ask('GET', '/assets/looks/red-brick-wall.json')
        self.assertEqual((status, read['record']['revision'], read['leaves']), (200, 1, list(saved_looks.LEAVES)))
        self.assertIn(dict(do='save', assetKind='look', id='red-brick-wall', name='Red brick wall', revision=1, missing=1,
                           kind='asset'), self.logged)
        # (a piece that is no made wall has no look to save)
        status, refused = self.ask('POST', '/assets/looks/draft.json', dict(generated=dict(kind='fracSlab', version=4, slab={})))
        self.assertEqual((status, refused['code']), (400, 'look-piece'))

    def test_a_look_given_to_two_walls_and_what_does_not_fit(self):
        self.saved()
        thin = wall(x1=96)
        status, out = self.ask('POST', '/assets/looks/applied.json', dict(look='red-brick-wall', targets=[wall(x1=192, seed=11), thin]))
        self.assertEqual(status, 200, out)
        first, second = out['applied']
        self.assertEqual((first['generated']['wall']['x1'], first['generated']['wall']['seed']), (192, 11))
        self.assertEqual(first['generated']['wall']['sides'], DRESSED['wall']['sides'])
        self.assertEqual((first['notes'], out['look']['revision'], out['look']['base']['mesh']), ([], 1, BAR_B))
        # (a face of a look the wall is too thin for is given as near as it can be, and said)
        self.store.save('look', 'deep', dict(name='Deep', tags=[], origin=dict(how='made'), licence=None, credits=None,
                                             piece='wall', choices=dict(sides={'B': {'look': {'mesh': TIRE_C, 'measure': 1}, 'side': 'A'}})),
                        expected=0)
        status, out = self.ask('POST', '/assets/looks/applied.json', dict(look='deep', targets=[thin, dict(kind='fracWall', version=3, wall={})]))
        self.assertEqual([n['code'] for n in out['applied'][0]['notes']], ['look-face-thin'])
        self.assertNotIn('sides', out['applied'][0]['generated']['wall'])
        self.assertEqual(out['applied'][1]['problem']['code'], 'look-form')

    def test_rename_duplicate_star_delete_and_restore(self):
        self.saved()
        status, conflict = self.ask('PUT', '/assets/looks/red-brick-wall.json', dict(expectedRevision=2, changes=dict(name='X')))
        self.assertEqual((status, conflict.get('code')), (409, 'conflict'))
        status, renamed = self.ask('PUT', '/assets/looks/red-brick-wall.json', dict(expectedRevision=1, changes=dict(name='Brick')))
        self.assertEqual((status, renamed['revision'], renamed['name']), (200, 2, 'Brick'))
        status, refused = self.ask('PUT', '/assets/looks/red-brick-wall.json', dict(expectedRevision=2, changes=dict(choices={})))
        self.assertEqual(status, 400, refused)
        status, copy = self.ask('POST', '/assets/looks/red-brick-wall/duplicate', {})
        self.assertEqual((status, copy['name'], copy['revision']), (201, 'Brick copy', 1))
        self.assertEqual(self.store.load('look', copy['id'])['choices'], saved_looks.choices_of(DRESSED))
        status, star = self.ask('POST', '/assets/looks/red-brick-wall/favourite', dict(on=True))
        self.assertEqual((status, star['favourites']), (200, ['look/red-brick-wall']))
        self.assertTrue(self.ask('GET', '/assets/looks.json')[1]['looks'][0].get('favourite'))
        status, gone = self.ask('DELETE', '/assets/looks/red-brick-wall.json?expectedRevision=2')
        self.assertEqual(status, 200, gone)
        self.assertIn('keep', gone['words'])
        status, deleted = self.ask('GET', '/assets/deleted.json')
        row = [d for d in deleted['deleted'] if d['kind'] == 'look'][0]
        self.assertEqual((row['id'], row['revision']), ('red-brick-wall', 2))
        status, back = self.ask('POST', '/assets/restore', dict(kind='look', entry=row['entry']))
        self.assertEqual((status, back['id'], back['revision']), (200, 'red-brick-wall', 2))

    def test_looks_named_as_the_routes_are_read_renamed_and_deleted(self):
        """KB-203: a look saved as Draft or Applied (ids `draft` and `applied`) opens, is renamed and deleted as any other;
        the draft and applied routes stay a POST's alone and save nothing."""
        for name, aid in (('Draft', 'draft'), ('Applied', 'applied')):
            with self.subTest(aid):
                self.assertEqual(self.saved(name=name)['id'], aid)
                status, read = self.ask('GET', f'/assets/looks/{aid}.json')
                self.assertEqual((status, read.get('name'), read.get('record', {}).get('revision')), (200, name, 1), read)
                status, renamed = self.ask('PUT', f'/assets/looks/{aid}.json', dict(expectedRevision=1, changes=dict(name=f'{name} 2')))
                self.assertEqual((status, renamed.get('revision'), renamed.get('name')), (200, 2, f'{name} 2'), renamed)
                status, gone = self.ask('DELETE', f'/assets/looks/{aid}.json?expectedRevision=2')
                self.assertEqual((status, gone.get('id')), (200, aid), gone)
        self.assertEqual(self.store.list('look'), [])
        # (the draft and the look given to walls are still the POSTs': nothing saved by them)
        self.saved()
        status, draft = self.ask('POST', '/assets/looks/draft.json', dict(generated=DRESSED))
        self.assertEqual((status, draft.get('choices')), (200, saved_looks.choices_of(DRESSED)), draft)
        status, out = self.ask('POST', '/assets/looks/applied.json', dict(look='red-brick-wall', targets=[wall(x1=192)]))
        self.assertEqual((status, len(out.get('applied') or [])), (200, 1), out)
        self.assertEqual([r['id'] for r in self.store.list('look')], ['red-brick-wall'])

    def test_a_page_elsewhere_is_refused(self):
        status, _ = self.ask('POST', '/assets/looks.json', dict(name='X', generated=DRESSED), headers={'Origin': 'http://elsewhere.test'})
        self.assertEqual(status, 403)
        self.assertEqual(self.store.list('look'), [])


if __name__ == '__main__':
    unittest.main()
