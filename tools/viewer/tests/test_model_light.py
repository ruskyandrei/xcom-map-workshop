"""The light layout of a placed model's page mesh (model_light.py; the asset library plan's stage L3a, 9.3): the page
mesh's triangles in its order (asset_page's rule), each triangle's mesh of the Build's and its corners' lightmap
coordinates as the Build's own functions lay them out, judged by the Build's identity (made_model.light_key and
light_digest); two placements of a size sharing one, a sized and mirrored one its own, a model cut into meshes each
triangle in its mesh, a changed asset another key, a deleted one missing; the route, the file and what is kept."""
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
from urllib.request import urlopen

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_page  # noqa: E402
import made_model  # noqa: E402
import model_light  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402
from test_asset_page import case_geometry  # noqa: E402


def read_file(cache, record):
    """(cuts (n,), corners' coordinates (n, 3, 2)) of a layout's file."""
    data = model_light.file_path(cache, record['url'][len(asset_page.URL):]).read_bytes()
    n = record['triangles']
    cuts = np.frombuffer(data[:2 * n], '<u2')
    uv = np.frombuffer(data[2 * n:], '<f4').reshape(n, 3, 2)
    return cuts, uv


class Order(unittest.TestCase):
    def test_the_page_order_is_the_page_meshs(self):
        """page_order is the page GLB's triangles: those with area at scale one (page_arrays), by slot (glb_of)."""
        geo = case_geometry()
        order = model_light.page_order(geo)
        arrays = asset_page.page_arrays(geo)
        glb = sorted(range(len(arrays['slot'])), key=lambda t: arrays['slot'][t])
        self.assertEqual(len(order), len(glb))
        self.assertNotIn(4, order.tolist())         # (the triangle of no area)
        for j, t in enumerate(glb):
            page = np.array(arrays['positions'][9 * t:9 * t + 9]).reshape(3, 3)[:, [0, 2, 1]]     # (the game's axes)
            np.testing.assert_allclose(page, geo['positions'][order[j]][list(model_light.CORNERS)], atol=1e-9)


class Layout(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='model-light-'))
        self.store = AssetStore(self.root / 'assets')
        self.cache = self.root / 'cache'
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def built(self, scale):
        """(the Build's identity of each mesh at `scale`, its layout, the geometry) for the crate as the store has it."""
        live = asset_page.LiveAssets(self.store, self.cache)
        record, digest, geo = live.model('crate')['record'], live.model('crate')['digest'], live.geometry('crate')
        key = made_model.variant_key(digest, scale, record['collision']['mode'], record['light']['density'])
        lay = made_model.layout(geo, scale, record['light']['density'], key)
        n = len(lay['cuts'])
        outs = [made_model.build(geo, scale, record['light']['density'], record['collision']['mode'], None, (k, n), key)['light']
                for k in range(n)]
        return outs, lay, geo

    def test_each_corner_takes_the_coordinates_the_build_wrote_for_it(self):
        rec = model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0])
        outs, lay, geo = self.built([1.0, 1.0, 1.0])
        self.assertEqual((rec['asset'], rec['digest'], rec['key']), ('crate', asset_page.LiveAssets(self.store).model('crate')['digest'], outs[0]['key']))
        self.assertEqual([(c['layout'], c['rect'], c['triangles']) for c in rec['cuts']], [(o['layout'], o['rect'], o['triangles']) for o in outs])
        page = asset_page.model(self.store, self.cache, 'crate')
        self.assertEqual(rec['triangles'], page['facts']['triangles'])
        self.assertEqual([p['slot'] for p in rec['primitives']], page['mesh']['sections'])
        cuts, uv = read_file(self.cache, rec)
        self.assertEqual(set(cuts.tolist()), {0})
        c = made_model.cut_light(lay, 0, 0.2)
        order = model_light.page_order(geo)
        lm = c['lm'].astype(np.float16).astype(np.float32)
        row = {int(t): r for r, t in enumerate(c['tris'])}
        for j, t in enumerate(order):
            np.testing.assert_array_equal(uv[j], lm[row[int(t)]][list(model_light.CORNERS)])
        self.assertTrue(((uv >= 0) & (uv <= 1)).all())

    def test_two_placements_of_a_size_share_one_a_sized_and_mirrored_one_has_its_own(self):
        one = model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0])
        self.assertEqual(model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0]), one)
        other = model_light.layout(self.store, self.cache, 'crate', [-1.5, 1.5, 1.5])
        self.assertNotEqual(other['key'], one['key'])
        self.assertNotEqual(other['url'], one['url'])
        outs, lay, geo = self.built([-1.5, 1.5, 1.5])
        self.assertEqual([c['layout'] for c in other['cuts']], [o['layout'] for o in outs])
        # (mirrored: the placed triangle's corners turned round, and the page's corner k still its CORNERS[k])
        _, uv = read_file(self.cache, other)
        c = made_model.cut_light(lay, 0, 0.2)
        row = {int(t): r for r, t in enumerate(c['tris'])}
        for j, t in enumerate(model_light.page_order(geo)):
            np.testing.assert_array_equal(uv[j], c['lm'][row[int(t)]].astype(np.float16).astype(np.float32)[list(model_light.CORNERS)])

    def test_a_model_cut_into_meshes_gives_each_triangle_its_mesh(self):
        rec = model_light.layout(self.store, self.cache, 'crate', [15.0, 15.0, 15.0])
        outs, lay, geo = self.built([15.0, 15.0, 15.0])
        self.assertGreater(len(rec['cuts']), 1)
        self.assertEqual([c['layout'] for c in rec['cuts']], [o['layout'] for o in outs])
        cuts, uv = read_file(self.cache, rec)
        order = model_light.page_order(geo)
        for k, (first, end) in enumerate(lay['cuts']):
            mine = (order >= first) & (order < end)
            self.assertTrue((cuts[mine] == k).all())
            self.assertEqual(int(mine.sum()), rec['cuts'][k]['triangles'])
        self.assertNotIn(model_light.NONE, cuts.tolist())

    def test_a_changed_asset_is_another_key_and_a_deleted_one_is_missing(self):
        one = model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0])
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, light=dict(record['light'], density=0.4)), expected=record['revision'])
        two = model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0])
        self.assertNotEqual((two['digest'], two['key']), (one['digest'], one['key']))
        self.assertNotEqual(two['cuts'][0]['layout'], one['cuts'][0]['layout'])
        self.store.delete('model', 'crate')
        with self.assertRaises(ProjectError) as caught:
            model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0])
        self.assertEqual(caught.exception.status, 404)

    def test_another_density_than_the_records(self):
        """The Lightmap view asks for the density chosen and not saved yet (?density=): its own layout and file, the
        saved model's unchanged; outside the store's bounds refused."""
        one = model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0])
        code, dense = model_light.answer(['models', 'crate', 'light.json'], dict(scale=['1,1,1'], density=['0.8']),
                                         self.store, self.cache)
        self.assertEqual((code, dense['density'], dense['digest']), (200, 0.8, one['digest']))
        self.assertNotEqual((dense['key'], dense['url']), (one['key'], one['url']))
        self.assertGreater(dense['cuts'][0]['rect'][0] * dense['cuts'][0]['rect'][1],
                           one['cuts'][0]['rect'][0] * one['cuts'][0]['rect'][1])
        self.assertEqual(model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0]), one)
        for bad in ('0', '9', 'x', 'nan'):
            with self.assertRaises(ProjectError) as caught:
                model_light.answer(['models', 'crate', 'light.json'], dict(density=[bad]), self.store, self.cache)
            self.assertEqual(caught.exception.status, 400)

    def test_what_is_made_is_kept_and_only_its_file_is_served(self):
        one = model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0])
        with mock.patch.object(model_light, 'made', side_effect=AssertionError('made again')):
            self.assertEqual(model_light.layout(self.store, self.cache, 'crate', [1.0, 1.0, 1.0]), one)
        d = 'a' * 64
        good = f'{d}/light-0123456789ab-0123456789abcdef.bin'
        self.assertEqual(model_light.file_path(self.cache, good), self.cache / 'assets' / d / good.split('/')[1])
        for rel in (f'{d}/light-0123456789ab-0123456789abcdef.json', f'{d}/page-0123456789ab.glb', f'{d}/../x/light-0123456789ab-0123456789abcdef.bin',
                    'textures/light-0123456789ab-0123456789abcdef.bin'):
            self.assertIsNone(model_light.file_path(self.cache, rel), rel)
        self.assertIsNone(model_light.file_path(None, good))
        for bad in ('1,1', '0,1,1', 'a,b,c', '1,1,1000'):
            with self.assertRaises(ProjectError):
                model_light._scale(bad)
        self.assertEqual(model_light._scale('1.0000001,-1,2'), [1.0, -1.0, 2.0])


class Server(unittest.TestCase):
    """The route on a real server: the record (no-store) and its file from the cache."""

    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='model-light-routes-'))
        AssetStore(self.root / 'assets').import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        builds = SimpleNamespace(assets=self.root / 'assets', cache=self.root / 'cache')
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=dict(maps={}, defaultMap=None), builds=builds))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.base = f'http://127.0.0.1:{server.server_port}'

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def get(self, path):
        try:
            with urlopen(self.base + path, timeout=60) as r:
                return r.status, r.read(), r.headers
        except HTTPError as error:
            return error.code, error.read(), error.headers

    def test_the_layout_and_its_file(self):
        status, body, headers = self.get('/assets/models/crate/light.json?scale=-1,1,1')
        self.assertEqual((status, headers['Cache-Control']), (200, 'no-store'))
        rec = json.loads(body)
        self.assertEqual((rec['scale'], len(rec['cuts'])), ([-1.0, 1.0, 1.0], 1))
        # (which charts and why: a box with no second texture coordinates is laid out from its texture's islands)
        self.assertEqual(rec['charts'], 'first')
        self.assertEqual(rec['chartsWhy'][0]['method'], 'second')
        self.assertIn('no second texture coordinates', rec['chartsWhy'][0]['words'])
        status, data, _ = self.get(rec['url'])
        self.assertEqual((status, len(data)), (200, rec['triangles'] * (2 + 24)))
        self.assertEqual(self.get('/assets/models/crate/light.json?scale=1,1')[0], 400)
        self.assertEqual(self.get('/assets/models/lamp/light.json?scale=1,1,1')[0], 404)
        # (the model's record is as it was)
        self.assertEqual(json.loads(self.get('/assets/models/crate.json')[1])['id'], 'crate')


if __name__ == '__main__':
    unittest.main()
