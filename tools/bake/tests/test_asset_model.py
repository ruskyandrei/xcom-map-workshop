"""What one of the user's models comes to (asset_model.py; the asset library plan, 6.2, 6.7 and 4.2's last
paragraph): its triangles in the game's frame at the asset's size and pivot, its size in tiles and storeys, the import
limits it meets, and the derived cache under <cache>/assets/<digest>/, made again when it is missing, damaged or of
other code and never the only copy of anything."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fixtures import box_model  # noqa: E402
import asset_model  # noqa: E402
import made_store  # noqa: E402
import model_file  # noqa: E402

RECORD = dict(size=1, pivot=[0, 0, 0])
DIGEST = 'ab' * 32


class Geometry(unittest.TestCase):
    def test_the_games_frame_at_the_assets_size_and_pivot(self):
        data = box_model()               # 2 m wide (x), 1 m high (y), 4 m deep (z)
        geo = asset_model.geometry(RECORD, data)
        np.testing.assert_allclose(geo['box'], [0, 0, 0, 128, 256, 64])
        # the pivot is a point of the model at size 1: at size 2 it stays at the same point of the model
        geo = asset_model.geometry(dict(size=2, pivot=[64, 128, 0]), data)
        np.testing.assert_allclose(geo['box'], [-128, -256, 0, 128, 256, 128])
        facts = asset_model.facts(geo)
        self.assertEqual((facts['tiles'], facts['levels'], facts['storeys'], facts['triangles']),
                         ([2.67, 5.33], 2.0, 0.67, 12))

    def test_the_limits_it_meets(self):
        data = box_model()
        table = asset_model.limit_table(RECORD, model_file.read(data), len(data))
        self.assertEqual(table['triangles'], dict(found=12, limit=250_000, within=True))
        self.assertEqual(table['slots'], dict(found=1, limit=16, within=True))
        self.assertEqual(table['picture'], dict(found=8, limit=4096, within=True))
        self.assertEqual(table['bytes'], dict(found=len(data), limit=256 << 20, within=True))


class Cache(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = Path(self.temp.name) / 'cache'
        self.data = box_model()

    def entry(self, digest=DIGEST):
        return self.cache / 'assets' / digest / 'geometry'

    def same(self, a, b):
        for key in ('positions', 'normals', 'uvs', 'part', 'material'):
            np.testing.assert_array_equal(a[key], b[key])
        self.assertEqual([a[k] for k in ('parts', 'slots', 'box', 'triangles', 'dropped')],
                         [b[k] for k in ('parts', 'slots', 'box', 'triangles', 'dropped')])

    def test_made_once_then_read_back_exactly(self):
        made, fresh = asset_model.cached(self.cache, DIGEST, RECORD, self.data)
        self.assertTrue(fresh)
        self.assertTrue(self.entry().is_file())
        with mock.patch.object(asset_model, 'geometry', side_effect=AssertionError('made again')):
            again, fresh = asset_model.cached(self.cache, DIGEST, RECORD, self.data)
        self.assertFalse(fresh)
        self.same(again, made)
        self.same(again, asset_model.geometry(RECORD, self.data))        # (cold and warm the same)
        self.assertEqual([p.name for p in self.entry().parent.iterdir()], ['geometry'])

    def test_a_missing_damaged_or_other_codes_entry_is_made_again(self):
        made, _ = asset_model.cached(self.cache, DIGEST, RECORD, self.data)
        for damage in (lambda b: b[:-5], lambda b: b[:20] + bytes([b[20] ^ 0xFF]) + b[21:], lambda b: b''):
            self.entry().write_bytes(damage(self.entry().read_bytes()))
            again, fresh = asset_model.cached(self.cache, DIGEST, RECORD, self.data)
            self.assertTrue(fresh)
            self.same(again, made)
        # the cache deleted whole: made again from the files
        import shutil
        shutil.rmtree(self.cache)
        self.assertTrue(asset_model.cached(self.cache, DIGEST, RECORD, self.data)[1])
        with mock.patch.object(made_store, 'code_digest', return_value=b'other code' * 4):
            self.assertTrue(asset_model.cached(self.cache, DIGEST, RECORD, self.data)[1])
        self.assertTrue(asset_model.cached(self.cache, DIGEST, RECORD, self.data)[1])   # (and back)

    def test_no_cache_keeps_nothing_and_a_digest_is_a_digest(self):
        geo, fresh = asset_model.cached(None, DIGEST, RECORD, self.data)
        self.assertEqual((fresh, geo['triangles']), (True, 12))
        self.assertFalse(self.cache.exists())
        for bad in ('../x', 'AB' * 32, 'ab' * 31):
            with self.assertRaises(ValueError):
                asset_model.cached(self.cache, bad, RECORD, self.data)

    def test_a_folder_that_cant_be_written_costs_only_the_making(self):
        self.cache.mkdir()
        (self.cache / 'assets').write_bytes(b'a file, not a folder')
        geo, fresh = asset_model.cached(self.cache, DIGEST, RECORD, self.data)
        self.assertEqual((fresh, geo['triangles']), (True, 12))

    def test_the_cap_lets_the_entries_read_longest_ago_go(self):
        digests = ['%064x' % k for k in range(5)]
        for k, digest in enumerate(digests):
            asset_model.cached(self.cache, digest, RECORD, self.data)
            os.utime(self.entry(digest), (1000 + k, 1000 + k))
        os.utime(self.entry(digests[0]), (5000, 5000))          # (read last)
        size = self.entry(digests[1]).stat().st_size
        stale = self.entry(digests[2]).parent / 'geometry.1.2.tmp'
        stale.write_bytes(b'x')
        os.utime(stale, (1000, 1000))
        asset_model.prune(self.cache / 'assets', cap=size * 3)
        left = sorted(p.name for p in (self.cache / 'assets').iterdir())
        self.assertEqual(left, sorted([digests[0], digests[4]]))
        self.assertFalse(stale.exists())


class Sources(unittest.TestCase):
    def test_the_code_digest_holds_every_file_that_decides_the_geometry(self):
        import ast
        bake = HERE.parent
        local = {p.stem for p in bake.glob('*.py')}
        mine, todo = set(), ['asset_model.py']
        while todo:
            name = todo.pop()
            if name in mine:
                continue
            mine.add(name)
            for node in ast.walk(ast.parse((bake / name).read_text(encoding='utf-8'))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
                todo.extend(n.split('.')[0] + '.py' for n in names if n.split('.')[0] in local)
        self.assertEqual(sorted(mine), sorted(asset_model.SOURCES))


if __name__ == '__main__':
    unittest.main()
