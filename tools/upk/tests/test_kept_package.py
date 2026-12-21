"""A decoded package belongs only to the bytes used to produce it (F-1032)."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import decomp  # noqa: E402
import package_edit  # noqa: E402
from upk_fixtures import made_up_package  # noqa: E402


def package(body):
    return made_up_package([('StaticMesh', 'Sample', 0, body)])[0]


def digest(data):
    return hashlib.sha256(data).hexdigest()


class KeptPackage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'source.upk'
        self.cache = self.path.parent / 'cache'
        self.enterContext(mock.patch.dict(decomp._MEMO, clear=True))
        self.enterContext(mock.patch.dict(os.environ, {decomp.WORK_ENV: '', decomp.KEEP_ENV: str(self.cache)}))
        self.a, self.b = (package_edit.compressed_layout(package(body)) for body in (b'first', b'other'))
        self.assertEqual(len(self.a), len(self.b))

    def test_replacement_during_decode_cannot_publish_the_old_image_under_the_new_key(self):
        self.path.write_bytes(self.a)
        replacement = self.path.with_suffix('.new')
        replacement.write_bytes(self.b)
        decode = decomp._image

        def replace(data, layout):
            image = decode(data, layout)
            replacement.replace(self.path)
            return image

        with mock.patch.object(decomp, '_image', replace):
            decomp.keep(self.path, self.cache)
        self.assertEqual(self.path.read_bytes(), self.b)
        decomp._MEMO.clear()
        with mock.patch.object(decomp, 'decode_blocks', side_effect=AssertionError('did not hit disk')):
            self.assertTrue(decomp.decompress_bytes(self.a)[0].endswith(b'first'))
        self.assertTrue(decomp.decompress_pkg(self.path)[0].endswith(b'other'))

    def test_loading_the_package_decodes_the_bytes_already_inspected(self):
        import upkinfo
        self.path.write_bytes(self.b)
        with mock.patch.object(decomp, 'decompress_pkg', side_effect=AssertionError('reopened the package')):
            self.assertTrue(upkinfo.load(self.path, snapshot=self.a)[0].endswith(b'first'))
            self.assertTrue(upkinfo.load(self.path)[0].endswith(b'other'))
            self.assertEqual(upkinfo.load(self.path, raw=True, snapshot=self.a)[0], self.a)

    def test_expected_input_is_checked_before_cache_use_even_for_raw_packages(self):
        for data in (self.b, package(b'other')):
            self.path.write_bytes(data)
            with self.assertRaises(decomp.SourceChanged):
                decomp.keep(self.path, self.cache, expected_digest=digest(self.a))
        self.assertFalse(self.cache.exists())
        decomp.keep(self.path, self.cache, expected_digest=digest(data))
        self.assertFalse(self.cache.exists())

    def test_old_same_length_hints_cannot_warm_a_new_build(self):
        self.path.write_bytes(self.b)
        self.cache.mkdir()
        previous = self.cache / (digest(self.b) + '.unpacked')
        previous.write_bytes(decomp.decompress_bytes(self.a)[0])
        os.environ[decomp.WORK_ENV] = str(self.cache)
        self.assertFalse(decomp.in_work(digest(self.b)))
        decomp.keep(self.path, self.cache, expected_digest=digest(self.b))
        self.assertTrue(decomp.in_work(digest(self.b)))
        decomp._MEMO.clear()
        self.assertTrue(decomp.decompress_pkg(self.path)[0].endswith(b'other'))

    def test_abandoned_write_leaves_no_partial_hint_and_can_retry(self):
        self.path.write_bytes(self.a)
        with mock.patch.object(os, 'replace', side_effect=OSError('interrupted')):
            decomp.keep(self.path, self.cache)
        self.assertEqual(list(self.cache.iterdir()), [])
        decomp.keep(self.path, self.cache)
        kept, = self.cache.iterdir()
        self.assertTrue(kept.read_bytes().endswith(b'first'))
