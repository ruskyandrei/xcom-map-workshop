"""The review's cases of a model through the editor's routes, each test under the known bug it holds fixed: the
Tiles route of a model whose own box is a hundred thousand units a side answers at once with the forecast refused
(422, the limit said), unturned and turned, as the asset view shows a refusal (KB-163). Every model is made by the
test, in a scratch assets folder."""
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_page  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402


class Routes(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='asset-review-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.store = AssetStore(self.root / 'assets')
        self.cache = self.root / 'cache'

    def test_the_tiles_of_a_box_past_the_forecasts_bound_are_refused_at_once_saying_the_limit(self):
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, collision=dict(mode='own', boxes=[
            dict(centre=[0, 0, 50000], size=[100000, 100000, 100000])])), expected=record['revision'])
        for query in ({}, dict(turn=['1'])):
            with self.subTest(query=query):
                start = time.perf_counter()
                with self.assertRaises(ProjectError) as refused:
                    asset_page.answer(['models', 'crate', 'tiles.json'], query, self.store, self.cache)
                self.assertLess(time.perf_counter() - start, 10.0)
                e = refused.exception
                self.assertEqual((e.status, e.extra.get('code')), (422, 'limit-forecast-tiles'))
                self.assertIn('131,072', e.message)
        # (a box of a sensible size is forecast as before)
        self.store.save('model', 'crate', dict(record, collision=dict(mode='own', boxes=[
            dict(centre=[64, 128, 32], size=[128, 256, 64])])), expected=record['revision'] + 1)
        status, answer = asset_page.answer(['models', 'crate', 'tiles.json'], {}, self.store, self.cache)
        self.assertEqual(status, 200)
        self.assertGreater(answer['counts']['filled'], 0)


if __name__ == '__main__':
    unittest.main()
