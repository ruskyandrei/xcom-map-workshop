"""Work passed whole between two users (the asset library plan, 5 and 17.4; stage M5), through the page's routes on two
real servers, each with a clean scratch library of its own (asset_exchange.py, asset_bundles.py; research/editor-
contracts.md section 27e): from library A to an empty library B, a model alone, a model and its wreck imported as a
pair, a material made from pictures alone, a saved look with the material it names, and a prefab holding a placed
model whose slot is bound to a library material and a made wall whose face names the same material and whose trims
name another look's side; in B each is read by the page's own routes, placed or given, and built to the same bytes as
in A (the compile's and the Build's generators: shared_fixtures.built_offline). Then the conflicts, each leaving B
whole: the same id holding other content kept both, replaced or cancelled (the upload let go, nothing written); a
bundle whose path leaves it and one cut short refused whole; an import stopped part way settled, then taken again
whole; and a material replaced while a build of a project naming it waits in the build queue, the build taking one
revision whole whichever side of its capture the replace falls on. Every model and picture is made by the test."""
import copy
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
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
import asset_pairs  # noqa: E402
import asset_pins  # noqa: E402
import paths  # noqa: E402
import prefabs  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
paths.use('editor', 'bake')

PL = 'TheWorld.PersistentLevel.'
PREFAB = '0f8b2c4e-1d2a-4b6c-8e9f-123456789abc'
BAR_A = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                  tall='repeat', openings=[], seed=2, look=dict(mesh=BAR_B, measure=1)))


def files_of(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob('*')) if p.is_file()} if root.exists() else {}


def library_of(root):
    """What a library holds that an import may change: its assets and their previous revisions, not its bookkeeping."""
    return {k: v for k, v in files_of(root).items() if not k.startswith(('.workshop/uploads', '.workshop/journal', '.workshop/staging'))
            and not k.endswith('store.lock')}


def bare(record):
    return {k: v for k, v in record.items() if k != 'files'}


def wall(**sides):
    """A made wall whose faces are `sides` (made_materials' entries)."""
    return dict(WALL, wall=dict(WALL['wall'], sides=sides))


class Library:
    """A user's editor: a clean scratch library (assets, prefabs, cache) and a real server on it."""

    def __init__(self, test, root):
        from viewer import Handler
        self.root = root
        self.store = AssetStore(root / 'assets')
        self.prefabs = PrefabStore(root / 'prefabs')
        self.cache = root / 'cache'
        builds = SimpleNamespace(assets=root / 'assets', cache=self.cache)
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=dict(maps={}, defaultMap=None), builds=builds,
                                                               prefabs=self.prefabs))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        test.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.base = f'http://127.0.0.1:{server.server_port}'

    def ask(self, method, path, body=None, raw=None, headers=None, plain=False):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        h = dict(headers or {})
        if body is not None:
            h['Content-Type'] = 'application/json'
        try:
            with urlopen(Request(self.base + path, data=data, method=method, headers=h), timeout=120) as r:
                payload = r.read()
                return (r.status, payload) if plain else (r.status, json.loads(payload or b'null'))
        except HTTPError as error:
            return error.code, json.loads(error.read() or b'null')

    def upload(self, data, name='bundle.zip'):
        status, sent = self.ask('POST', '/assets/uploads?name=%s&bundle=import' % quote(name), raw=data,
                                headers={'Content-Type': 'application/octet-stream'})
        assert status == 201, sent
        return sent['upload']

    def uploads(self):
        folder = self.store.state('uploads')
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def judged(self, data):
        """A bundle sent and checked as the import window does: (upload, check)."""
        token = self.upload(data)
        status, check = self.ask('GET', '/assets/bundles/%s.json' % token)
        assert status == 200, check
        return token, check

    def take(self, data, choices=None):
        """A bundle imported as the window does it: sent, checked, judged, written as `choices` answers each conflict."""
        token, check = self.judged(data)
        assert check['ok'], check
        plan = check['plan']
        rows = plan['models'] + plan['materials'] + plan['looks'] + ([plan['prefab']] if plan['prefab'] else [])
        seen = {r['key']: dict(state=r['state'], revision=(r.get('here') or {}).get('revision')) for r in rows}
        status, answer = self.ask('POST', '/assets/bundles/%s/import' % token, {'choices': choices or {}, 'seen': seen})
        return status, answer, plan


class TwoLibraries(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='two-libraries-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.a = Library(self, self.root / 'a')
        self.serial = 0
        patch = mock.patch('editor_log.write')
        patch.start()
        self.addCleanup(patch.stop)

    def fresh(self):
        self.serial += 1
        return Library(self, self.root / ('b%d' % self.serial))

    def exported(self, lib, address):
        status, data = lib.ask('GET', address, plain=True)
        self.assertEqual(status, 200, data[:200])
        self.assertEqual(zipfile.ZipFile(io.BytesIO(data)).testzip(), None)
        return data

    def built(self, lib, added=(), pieces=None):
        """What this editor's Build makes of `added` (or a prefab's `pieces`) from `lib`'s library: (digests, report)."""
        import compiler
        self.serial += 1
        doc = sf.compile_document(added, pieces)
        pins = asset_pins.capture(lib.store, doc, self.root / ('pins-%d' % self.serial))
        spec, report = compiler.compile_project(doc, sf.compile_scene(), assets=pins)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(report['leftOut'], [])
        self.assertFalse([w for w in report['warnings'] if w['code'].endswith('-missing')], report['warnings'])
        return sf.built_offline(spec, pins, lib.cache), report

    def given(self, lib, look, target):
        status, answer = lib.ask('POST', '/assets/looks/applied.json', {'look': look, 'targets': [target]})
        self.assertEqual(status, 200, answer)
        return answer['applied'][0]['generated']

    # ---- the five things passed on

    def test_a_model_alone(self):
        self.a.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb', licence='CC0')
        data = self.exported(self.a, '/assets/bundles/model/crate.zip')
        b = self.fresh()
        status, answer, plan = b.take(data)
        self.assertEqual((status, [(r['kind'], r['id'], r['action']) for r in answer['imported']]), (201, [('model', 'crate', 'add')]))
        status, record = b.ask('GET', '/assets/models/crate.json')
        self.assertEqual((status, record['digest']), (200, self.a.store.capture('model', 'crate')[2]))
        added = [sf.placed_model('Crate_copy1', 'crate')]
        self.assertEqual(self.built(b, added)[0], self.built(self.a, added)[0])
        self.assertEqual(b.uploads(), [])

    def test_a_model_and_its_wreck_imported_as_a_pair(self):
        made = asset_pairs.import_pair(self.a.store, sf.pair_model(), name='Cart', file_name='cart.glb')
        self.assertEqual(made['pair']['wreck']['id'], 'cart-wreck')
        data = self.exported(self.a, '/assets/bundles/model/cart.zip')
        b = self.fresh()
        status, answer, plan = b.take(data)
        self.assertEqual((status, sorted((r['id'], r['action']) for r in answer['imported'])),
                         (201, [('cart', 'add'), ('cart-wreck', 'add')]))
        self.assertEqual(b.store.load('model', 'cart')['breaks']['wreck'], dict(asset='cart-wreck', revision=1))
        status, record = b.ask('GET', '/assets/models/cart.json')
        self.assertEqual(status, 200, record)
        status, tiles = b.ask('GET', '/assets/models/cart/tiles.json?wreck=1')
        self.assertEqual((status, tiles.get('wreck'), tiles.get('missing')), (200, 'cart-wreck', None), tiles)
        added = [sf.placed_model('Cart_copy1', 'cart')]
        mine, report = self.built(b, added)
        self.assertEqual(mine, self.built(self.a, added)[0])
        self.assertIn('Cart_copy1', mine['meshes'])

    def test_a_material_alone(self):
        sf.save_material(self.a.store, 'sand', 'Sand', surface='sand', repeat=[256, 256])
        data = self.exported(self.a, '/assets/bundles/material/sand.zip')
        b = self.fresh()
        status, answer, plan = b.take(data)
        self.assertEqual((status, [(r['kind'], r['id'], r['action']) for r in answer['imported']]), (201, [('material', 'sand', 'add')]))
        status, record = b.ask('GET', '/assets/materials/sand.json')
        self.assertEqual((status, record['digest']), (200, self.a.store.capture('material', 'sand')[2]))
        status, sample = b.ask('GET', '/assets/materials/sand/sample.png', plain=True)
        self.assertEqual((status, sample[:4]), (200, b'\x89PNG'))
        added = [sf.made_piece(wall(A=dict(surface=dict(material=dict(asset='sand', revision=1)))), 'Wall_copy1')]
        mine, _ = self.built(b, added)
        self.assertEqual(mine, self.built(self.a, added)[0])
        self.assertEqual(len([n for n in mine['mips'] if n.startswith('XMW_M_sand_')]), 3)

    def test_a_saved_look_with_the_material_it_names(self):
        sf.save_material(self.a.store, 'dune', 'Dune', colour=(210, 180, 120), surface='sand')
        choices = dict(look=dict(mesh=BAR_B, measure=1),
                       sides={'A': {'surface': {'material': {'asset': 'dune', 'revision': 1}}},
                              'B': {'base': {'look': {'mesh': BAR_A, 'measure': 1}, 'side': 'B'}, 'trims': 'none'}},
                       fragments='larger')
        self.a.store.save('look', 'dune-wall', dict(name='Dune wall', tags=[], origin=dict(how='made'), licence=None,
                                                    credits=None, piece='wall', setting='Urban', choices=choices), expected=0)
        data = self.exported(self.a, '/assets/bundles/look/dune-wall.zip')
        b = self.fresh()
        status, answer, plan = b.take(data)
        self.assertEqual((status, [(r['kind'], r['id'], r['action']) for r in answer['imported']]),
                         (201, [('material', 'dune', 'add'), ('look', 'dune-wall', 'add')]))
        status, opened = b.ask('GET', '/assets/looks/dune-wall.json')
        self.assertEqual((status, opened['record']['choices']), (200, choices))
        target = dict(WALL, wall={k: v for k, v in WALL['wall'].items() if k != 'look'})
        mine = self.given(b, 'dune-wall', target)
        self.assertEqual(mine, self.given(self.a, 'dune-wall', target))
        added = [sf.made_piece(mine, 'Wall_copy1')]
        self.assertEqual(self.built(b, added)[0], self.built(self.a, added)[0])

    def composite(self, lib):
        """Library `lib`'s prefab of a kiosk whose slot is bound to the material `tile` and a made wall whose face 1
        names `tile` and whose face 2's trims are another look's side."""
        lib.store.import_model(sf.box_model(size=(1.0, 2.5, 1.0)), name='Kiosk', asset_id='kiosk', file_name='kiosk.glb')
        sf.save_material(lib.store, 'tile', 'Blue tile', colour=(40, 70, 160), surface='tile', repeat=[128, 128])
        record = lib.store.load('model', 'kiosk')
        lib.store.save('model', 'kiosk', dict(bare(record), slots=[dict(s, material=dict(asset='tile', revision=1))
                                                                   for s in record['slots']]), expected=1)
        made = wall(A=dict(surface=dict(material=dict(asset='tile', revision=1))),
                    B=dict(trims=dict(look=dict(mesh=BAR_A, measure=1), side='A')))
        pieces = [dict(sf.placed_model('Kiosk_copy1', 'kiosk', revision=2), components=[PL + 'XComLevelActor_1.StaticMeshComponent_0'],
                       location=[96.0, 48.0, 0.0], rotation=[0, 0, 0], prefab=None, partner=None,
                       **{'from': dict(package='URB_Bar', level='base', actor=PL + 'XComLevelActor_1')}),
                  dict(sf.made_piece(made, 'Wall_copy2', at=(0.0, 600.0, 0.0)),
                       components=[PL + 'XComFracLevelActor_11.StaticMeshComponent_0'], rotation=[0, 0, 0], prefab=None,
                       partner=None)]
        doc = dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=PREFAB, name='Kiosk corner',
                   floor=dict(tiles=[8, 8]), pieces=pieces, groups=[], buildings=[], donors=[], mission=None)
        lib.prefabs.save(PREFAB, doc, 0)
        return lib.prefabs.load(PREFAB)

    def test_a_prefab_with_a_bound_model_and_a_wall_sharing_its_material(self):
        theirs = self.composite(self.a)
        status, summary = self.a.ask('GET', '/assets/bundles/prefab/%s.json?models=1' % PREFAB)
        self.assertEqual((status, [(c['kind'], c['id']) for c in summary['contents']], summary['missing']),
                         (200, [('model', 'kiosk'), ('material', 'tile'), ('prefab', PREFAB)], []))
        data = self.exported(self.a, '/assets/bundles/prefab/%s.zip?models=1' % PREFAB)
        b = self.fresh()
        status, answer, plan = b.take(data)
        self.assertEqual((status, [(r['kind'], r['id'], r['action']) for r in answer['imported']]),
                         (201, [('material', 'tile', 'add'), ('model', 'kiosk', 'add'), ('prefab', PREFAB, 'add')]))
        mine = b.prefabs.load(PREFAB)
        # (its references point at this library's revisions: the material once, by the slot and the face alike)
        self.assertEqual(mine['pieces'][0]['generated']['model'], dict(asset='kiosk', revision=1))
        self.assertEqual(b.store.load('model', 'kiosk')['slots'][0]['material'], dict(asset='tile', revision=1))
        self.assertEqual(mine['pieces'][1]['generated']['wall']['sides'], theirs['pieces'][1]['generated']['wall']['sides'])
        strip = lambda p: [{k: v for k, v in x.items() if k != 'id'} for x in p]   # noqa: E731
        built_b, report = self.built(b, pieces=strip(mine['pieces']))
        built_a, _ = self.built(self.a, pieces=strip(theirs['pieces']))
        self.assertEqual(built_b, built_a)
        self.assertEqual(sorted(built_b['meshes']), ['Kiosk_copy1', 'Wall_copy2'])
        named = {(r['actor'], r['zone']): r for r in report['namedMaterials']}
        self.assertEqual(named[('Wall_copy2', 'A.surface')]['status'], 'named')
        self.assertIn('face-look', [n['code'] for n in report['notes']])
        self.assertEqual(len({n for n in built_b['mips'] if n.startswith('XMW_M_tile_')}), 3)

    # ---- the conflicts

    def conflicted(self):
        """A's crate exported; a fresh B holding another crate of that id: (B, the bundle, B's library before)."""
        if not self.a.store.list('model'):
            self.a.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        data = self.exported(self.a, '/assets/bundles/model/crate.zip')
        b = self.fresh()
        b.store.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Other crate', asset_id='crate', file_name='o.glb')
        return b, data, library_of(b.store.root)

    def test_the_same_id_with_other_content_is_kept_both_replaced_or_cancelled(self):
        b, data, before = self.conflicted()
        # (unanswered: refused naming it, nothing written, the upload kept for the window's choice)
        token, check = b.judged(data)
        plan = check['plan']
        self.assertEqual((plan['models'][0]['state'], plan['models'][0]['choices']), ('conflict', ['keep', 'replace']))
        seen = {r['key']: dict(state=r['state'], revision=(r.get('here') or {}).get('revision')) for r in plan['models']}
        status, answer = b.ask('POST', '/assets/bundles/%s/import' % token, {'choices': {}, 'seen': seen})
        self.assertEqual((status, answer.get('code'), answer.get('conflicts')), (400, 'choice', ['model/crate']))
        self.assertEqual(library_of(b.store.root), before)
        self.assertEqual(len(b.uploads()), 2)
        # cancelled: the upload let go, nothing written
        status, gone = b.ask('DELETE', '/assets/uploads/%s' % token)
        self.assertIn(status, (200, 204), gone)
        self.assertEqual(b.uploads(), [])
        self.assertEqual(library_of(b.store.root), before)
        status, answer = b.ask('POST', '/assets/bundles/%s/import' % token, {'choices': {'model/crate': 'keep'}, 'seen': {}})
        self.assertEqual((status, answer.get('code')), (404, 'missing'))
        self.assertEqual(library_of(b.store.root), before)
        # kept both: theirs under a new id, built as A builds it; B's own as it was
        status, answer, _ = b.take(data, {'model/crate': 'keep'})
        self.assertEqual((status, answer['imported'][0]['id'], answer['imported'][0]['action']), (201, 'crate-2', 'kept both'))
        self.assertEqual({k: v for k, v in library_of(b.store.root).items() if k in before}, before)
        self.assertEqual(self.built(b, [sf.placed_model('Crate_copy1', 'crate-2')])[0]['meshes'],
                         self.built(self.a, [sf.placed_model('Crate_copy1', 'crate')])[0]['meshes'])
        # replaced: the next revision of B's crate, the one before kept
        c, data, _ = self.conflicted()
        status, answer, _ = c.take(data, {'model/crate': 'replace'})
        self.assertEqual((status, answer['imported'][0]['action'], c.store.load('model', 'crate')['revision']), (201, 'replaced', 2))
        self.assertEqual(c.store.capture('model', 'crate')[2], self.a.store.capture('model', 'crate')[2])
        self.assertTrue(files_of(c.store.previous('model', 'crate')))

    def test_a_bundle_whose_path_leaves_it_or_cut_short_is_refused_whole(self):
        self.a.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        good = self.exported(self.a, '/assets/bundles/model/crate.zip')
        with zipfile.ZipFile(io.BytesIO(good)) as z:
            entries = [(i.filename, z.read(i)) for i in z.infolist()]
        manifest = json.loads(dict(entries)['bundle.json'])
        f = manifest['contents'][0]['files'][1]
        f['path'] = 'models/crate/../../../escaped.glb'
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as z:
            for name, blob in entries:
                if name == 'bundle.json':
                    blob = json.dumps(manifest).encode()
                elif name == 'models/crate/model.glb':
                    name = f['path']
                z.writestr(name, blob)
        b = self.fresh()
        before = library_of(b.store.root)
        for data, code in ((out.getvalue(), 'bundle-name'), (good[:len(good) // 2], 'bundle-zip')):
            with self.subTest(code):
                token, check = b.judged(data)
                self.assertEqual((check['ok'], check['refused']['code']), (False, code))
                self.assertTrue(check['refused']['remedy'])
                self.assertEqual(b.uploads(), [])
                self.assertEqual(library_of(b.store.root), before)
                self.assertFalse((b.root / 'escaped.glb').exists() or (self.root / 'escaped.glb').exists())

    def test_an_import_stopped_part_way_is_settled_then_taken_whole(self):
        # (a prefab with two models and their material: stopped at each step of its swap, then the library opened and
        # the same bundle taken again, as a user does after the editor stopped)
        self.composite(self.a)
        self.a.store.import_model(sf.box_model(size=(1, 1, 1)), name='Post', asset_id='post', file_name='post.glb')
        doc = self.a.prefabs.load(PREFAB)
        doc['pieces'].append(dict(doc['pieces'][0], actor=PL + 'Post_copy3',
                                  generated=dict(kind='model', version=1, model=dict(asset='post', revision=1))))
        self.a.prefabs.save(PREFAB, {k: v for k, v in doc.items()}, doc['revision'])
        data, _ = asset_bundles.of_prefab(self.a.prefabs, self.a.store, PREFAB)
        path = self.root / 'yard.zip'
        path.write_bytes(data)

        class Kill(BaseException):
            pass
        whole = None
        for step in ('journal', 'in-0', 'in-1', 'placed', 'then'):
            with self.subTest(step):
                b = self.fresh()
                b.store.import_model(sf.box_model(size=(3, 1, 1)), name='Mine', asset_id='post', file_name='m.glb')
                before = library_of(b.store.root)

                def stop(name, at=step):
                    if name == at:
                        raise Kill(name)
                checked = asset_bundles.read(path)
                judged = asset_exchange.plan(checked, b.store, b.prefabs)
                rows = judged['models'] + judged['materials'] + judged['looks'] + [judged['prefab']]
                seen = {r['key']: dict(state=r['state'], revision=(r.get('here') or {}).get('revision')) for r in rows}
                items, prefab, _, look = asset_exchange.resolve(checked, judged, b.store, b.prefabs, {'model/post': 'replace'}, seen)
                with self.assertRaises(Kill):
                    b.store.commit_many(items, prefab, stop, look=look)
                again = AssetStore(b.store.root)
                rows = {r['id']: r['revision'] for r in again.list()}
                if step == 'then':
                    self.assertEqual(rows, dict(kiosk=1, post=2, tile=1))
                else:
                    self.assertEqual(library_of(b.store.root), before)
                self.assertEqual(list((b.store.root / '.workshop' / 'journal').iterdir()), [])
                self.assertEqual(list((b.store.root / '.workshop' / 'staging').iterdir()), [])
                # taken again through the page's routes: whole, the same as a library that was never stopped
                status, answer, plan = b.take(data, {'model/post': 'replace'} if step != 'then' else {})
                self.assertEqual(status, 201, answer)
                now = {r['id']: (r['revision'], again.capture(r['kind'], r['id'])[2]) for r in AssetStore(b.store.root).list()}
                got = (sorted(now), b.prefabs.load(PREFAB)['pieces'][2]['generated']['model']['asset'])
                self.assertEqual(got, (['kiosk', 'post', 'tile'], 'post'))
                digests = {k: v[1] for k, v in now.items()}
                whole = whole or digests
                self.assertEqual(digests, whole)



class QueuedBuild(unittest.TestCase):
    """A material replaced (a bundle's import, replace) while a build of a project whose model's slot is bound to it
    waits in the build queue (buildqueue.py, builds.capture_assets): replaced before the build's turn, its capture takes
    the new revision whole; replaced after its capture, the build keeps the revision it captured whole, and is stale
    after, naming the material. Its build is the build runner's stand-in (viewer_fixtures.STANDIN)."""

    def setUp(self):
        import uuid
        from buildqueue import BuildQueue
        from builds import BuildRunner
        from projects import ProjectStore
        from viewer_fixtures import ID, STANDIN, document
        self.uuid = uuid
        self.root = Path(tempfile.mkdtemp(prefix='queued-assets-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        root = self.root
        self.assets = AssetStore(root / 'assets')
        self.assets.import_model(sf.box_model(size=(1.0, 2.5, 1.0)), name='Kiosk', asset_id='kiosk', file_name='kiosk.glb')
        sf.save_material(self.assets, 'tile', 'Blue tile', colour=(40, 70, 160), surface='tile')
        record = self.assets.load('model', 'kiosk')
        self.assets.save('model', 'kiosk', dict(bare(record), slots=[dict(s, material=dict(asset='tile', revision=1))
                                                                     for s in record['slots']]), expected=1)
        # (the other library's tile, of other pictures, as a bundle)
        other = AssetStore(root / 'other' / 'assets')
        sf.save_material(other, 'tile', 'Blue tile', colour=(10, 160, 90), surface='tile')
        self.bundle = root / 'tile.zip'
        self.bundle.write_bytes(asset_bundles.of_material(other, 'tile')[0])
        self.other = other.capture('material', 'tile')[2]
        self.mine = self.assets.capture('material', 'tile')[2]
        self.store = ProjectStore(root / 'projects')
        self.id = ID
        doc = document(ID, name='Bar remix', output=dict(shipAs='URB_Bar_Remix_0f8b', patch='patch_urb_bar_remix_0f8b'))
        doc['added'] = [dict(sf.placed_model('Kiosk_copy1', 'kiosk', revision=2), id='00000000-0000-4000-8000-000000000001',
                             location=[480.0, 480.0, 0.0], rotation=[0, 0, 0],
                             components=[PL + 'XComLevelActor_1.StaticMeshComponent_0'],
                             **{'from': dict(package='URB_Bar', level='base', actor=PL + 'XComLevelActor_1')})]
        self.store.save(ID, doc, 0)
        self.output, self.go = root / 'builds', root / 'go'
        self.output.mkdir()
        script = root / 'standin.py'
        script.write_text(STANDIN, encoding='utf-8')
        runner = BuildRunner(self.store, root / 'cache', self.output,
                             command=lambda f: [sys.executable, '-u', str(script), str(f), str(self.output), str(self.go), 'ok'])
        runner.queue_command = lambda snapshot, context, saved_file: [
            sys.executable, '-u', str(script), str(snapshot), str(self.output), str(self.go), 'ok']
        self.runner = runner
        ctx = dict(projects=str(root / 'projects'), output=str(self.output), cache=str(root / 'cache'), game='G', udk=None,
                   checkGames=[], assets=str(root / 'assets'))
        self.queue = BuildQueue(self.store, runner, lambda: dict(ctx))
        self.assertTrue(self.queue.activate())
        self.addCleanup(self.shutdown)

    def shutdown(self):
        self.go.touch()
        self.queue.close(wait=30)
        if self.runner.attempt:
            self.runner.attempt.done.wait(30)

    def replace(self):
        """The other library's tile taken in, replacing this one's (the page's import: asset_exchange)."""
        checked = asset_bundles.read(self.bundle)
        judged = asset_exchange.plan(checked, self.assets)
        seen = {r['key']: dict(state=r['state'], revision=(r.get('here') or {}).get('revision')) for r in judged['materials']}
        items, prefab, _, look = asset_exchange.resolve(checked, judged, self.assets, None, {'material/tile': 'replace'}, seen)
        self.assets.commit_many(items, prefab, look=look)
        self.assertEqual(self.assets.load('material', 'tile')['revision'], 2)

    def queued(self, step):
        """The project queued, the material replaced while the queue holds it at `step`: its attempt's captured
        assets (asset_pins.Pins) once it is built."""
        import time
        held, go = threading.Event(), threading.Event()

        def hold(item_id):
            held.set()
            self.assertTrue(go.wait(30))
        self.queue.hooks[step] = hold
        self.go.touch()
        view = self.queue.view()
        status, answer = self.queue.add(dict(queueId=view.get('queueId'), expectedRevision=view.get('revision') or 0,
                                              requestId=str(self.uuid.uuid4()), projects=[self.id]))
        self.assertEqual(status, 202, answer)
        self.assertTrue(held.wait(30))
        self.replace()
        go.set()
        end = time.monotonic() + 60
        while self.queue.view()['state'] != 'finished' and time.monotonic() < end:
            time.sleep(0.05)
        row = self.queue.view()['items'][0]
        self.assertEqual(row['state'], 'built', row)
        pins = asset_pins.Pins(self.queue.attempts / row['attempt'] / 'assets')
        # (the queue's record of the attempt names the captured table's digest, which the build's job carries)
        self.assertEqual(self.queue._row(row['itemId'])['attempt']['assets'], pins.digest())
        return pins

    def test_replaced_before_its_turn_the_build_takes_the_new_revision_whole(self):
        pins = self.queued('intent')
        row = pins.row('material', 'tile')
        self.assertEqual((row['revision'], row['digest']), (2, self.other))
        self.assertEqual(pins.material('tile')['digest'], self.other)          # (every file checked: one revision)
        self.assertEqual(asset_pins.build_changes(dict(assets=pins.table()), self.assets.root, None), [])

    def test_replaced_after_its_capture_the_build_keeps_its_revision_whole_and_is_stale_after(self):
        pins = self.queued('captured')
        row = pins.row('material', 'tile')
        self.assertEqual((row['revision'], row['digest']), (1, self.mine))
        self.assertEqual(pins.material('tile')['digest'], self.mine)
        (found,) = asset_pins.build_changes(dict(assets=pins.table()), self.assets.root, None)
        self.assertEqual((found['kind'], found['id'], found['built']['revision'], found['now']['revision']), ('material', 'tile', 1, 2))


if __name__ == '__main__':
    unittest.main()
