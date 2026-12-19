"""The Tiles view's forecast at a quarter turn (asset_tiles.py, asset_page.tiles; the asset library plan, 9.4): an
L-shaped model's forecast at each turn is its unturned forecast turned with it (a quarter turn about a tile corner maps
the grid onto itself), its cover's ways turned too; the route answers the rows the overlay draws and refuses a turn
that is not a quarter. Every model is made by the test."""
import math
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_page  # noqa: E402
import asset_tiles  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402

TURN_WAY = {'+X': '+Y', '+Y': '-X', '-X': '-Y', '-Y': '+X'}


def turned(row, k):
    """A forecast row's middle and ways turned by `k` quarter turns of yaw ((x, y) to (-y, x) each)."""
    x, y, z = row['at']
    ways = dict(row.get('cover') or {})
    for _ in range(k):
        x, y = -y, x
        ways = {TURN_WAY[w]: v for w, v in ways.items()}
    return (round(x), round(y), row['tile'][2], row['filled'], row['partly'], tuple(sorted(ways.items())))


def plain(row):
    x, y, _ = row['at']
    return (round(x), round(y), row['tile'][2], row['filled'], row['partly'], tuple(sorted((row.get('cover') or {}).items())))


class Turns(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='asset-tiles-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        # (an L of two blocks, 1.5 m a tile: one 3 tiles long, one 1 tile, a storey high, its corner on the pivot)
        l_shape = sf.parts_model([('Long', (4.5, 1.6, 1.5), (2.25, 0.8, 0.75)), ('Foot', (1.5, 1.6, 3.0), (0.75, 0.8, 3.0))])
        self.store.import_model(l_shape, name='L wall', asset_id='l-wall', file_name='l.glb')

    def test_a_turned_forecast_is_the_unturned_one_turned_with_the_model(self):
        cache = self.root / 'cache'
        base = asset_page.tiles(self.store, cache, 'l-wall', 'boxes', 24, 0)
        self.assertGreater(base['counts']['filled'], 2)
        self.assertTrue(base['counts']['covered'])
        for k in (1, 2, 3):
            with self.subTest(turn=k):
                got = asset_page.tiles(self.store, cache, 'l-wall', 'boxes', 24, k)
                self.assertEqual(got['turn'], k)
                self.assertEqual(sorted(plain(r) for r in got['rows']), sorted(turned(r, k) for r in base['rows']))
                self.assertEqual(got['counts'], base['counts'])

    def test_the_route_answers_rows_and_refuses_a_turn_that_is_no_quarter(self):
        got = asset_page.tiles(self.store, self.root / 'cache', 'l-wall', None, None, 0)
        self.assertEqual(set(got) >= {'corner', 'dims', 'rows', 'turn', 'counts', 'words'}, True)
        row = next(r for r in got['rows'] if r['filled'])
        self.assertEqual(sorted(row), sorted(k for k in ('tile', 'at', 'filled', 'partly', 'floor', 'onModel', 'cover', 'gaps') if k in row))
        with self.assertRaises(ProjectError) as caught:
            asset_page.tiles(self.store, self.root / 'cache', 'l-wall', None, None, 5)
        self.assertEqual(caught.exception.status, 400)
        self.assertEqual(asset_tiles.QUARTER * 4, 65536)
        self.assertTrue(math.isclose(asset_tiles.QUARTER / 65536 * 360, 90))


if __name__ == '__main__':
    unittest.main()
