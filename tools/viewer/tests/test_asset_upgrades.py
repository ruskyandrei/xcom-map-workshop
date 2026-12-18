"""The user's assets kept across editor upgrades (the asset library plan, 4.2 "Kept across upgrades" and 17.4): a
library an older editor wrote (the kept schema-1 fixture: a model, a material with two pictures, a saved look) is found
and read by the newer one, with every file byte for byte as it was and nothing written on open, the derived cache made
again by the newer code, in each way an upgrade happens without Setup:

- a portable copy (the zip) unpacked over the old one: the zip holds no assets folder (make_release refuses one, held
  by the release suite), so the old <editor>\\assets stays and the new copy takes it;
- a portable copy unpacked beside it: it finds a library under Documents (the default of an install for all users or
  an earlier copy), one the shared settings name, and one moved into its folder, as the guide says of projects and
  prefabs; an older copy's own folder it is not told of is left as it was.

Setup over an installed release and its uninstaller are held by the release suite (test_release: their script deletes
tools and python only, applied to a scratch folder)."""
import hashlib
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from viewer_fixtures import schema1_library  # noqa: E402
import asset_store  # noqa: E402
import paths  # noqa: E402
paths.use('bake')
import asset_model  # noqa: E402
import made_store  # noqa: E402
import settings as settings_module  # noqa: E402

KINDS = [('model', 'crate'), ('material', 'blue-tile'), ('look', 'brick-low')]


def files_of(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob('*')) if p.is_file()}


def a_release(names):
    """A zip as a release is laid out: one folder XCOM-Map-Workshop-<v>, holding `names` ({path: bytes})."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        for name, data in names.items():
            z.writestr('XCOM-Map-Workshop-9.9.9/' + name, data)
    return out.getvalue()


def unpack(zip_bytes, into):
    """The release's one folder unpacked into `into`, over whatever is there (as Windows' Extract All does)."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for info in z.infolist():
            rel = info.filename.split('/', 1)[1]
            if rel and not info.is_dir():
                (into / rel).parent.mkdir(parents=True, exist_ok=True)
                (into / rel).write_bytes(z.read(info))


NEW = {'VERSION.txt': b'XCOM Map Workshop 9.9.9', 'tools/viewer/viewer.py': b'# the new editor',
       'XCOM Map Workshop.cmd': b'@echo off\r\n', 'python/python.exe': b'new python'}


class Upgrades(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.docs = self.root / 'Documents'
        self.home = self.docs / settings_module.APP
        self.home.mkdir(parents=True)
        self.settings = self.home / 'settings.json'
        self.old = self.root / 'old copy'
        for rel, data in {'VERSION.txt': b'XCOM Map Workshop 0.11.1', 'tools/viewer/viewer.py': b'# the old editor',
                          'projects/yard.json': b'{}'}.items():
            (self.old / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.old / rel).write_bytes(data)

    def settings_of(self, editor):
        with patch.object(settings_module, 'documents', return_value=self.docs), \
                patch.object(settings_module, 'editor_folder', return_value=editor):
            return settings_module.load_settings(self.settings)

    def old_editors_cache(self, library, cache):
        """What the older editor kept in the cache for the model: made by other code (its own code digest)."""
        record, files, digest = asset_store.AssetStore(library).capture('model', 'crate')
        with patch.object(made_store, 'code_digest', return_value=hashlib.sha256(b'the older editor').digest()):
            asset_model.cached(cache, digest, record, files['model.glb'])
        return digest

    def held(self, library, before, cache, digest):
        """The newer editor finds every asset as the older one left it, rewrites nothing, and makes the cache again."""
        store = asset_store.AssetStore(library)
        rows = store.list()
        self.assertEqual([(r['kind'], r['id'], r['state']) for r in rows],
                         [('model', 'crate', 'ok'), ('material', 'blue-tile', 'ok'), ('look', 'brick-low', 'ok')])
        for kind, asset_id in KINDS:
            store.capture(kind, asset_id)
        self.assertEqual(files_of(library), before)                 # byte for byte, nothing added
        record, files, now = store.capture('model', 'crate')
        self.assertEqual(now, digest)                               # the same content, so the same cache folder
        geo, made = asset_model.cached(cache, digest, record, files['model.glb'])
        self.assertTrue(made)                                       # the older code's entry is made again
        self.assertEqual(geo['triangles'], 2)
        self.assertFalse(asset_model.cached(cache, digest, record, files['model.glb'])[1])

    def test_a_portable_copy_unpacked_over_the_old_one(self):
        library = self.old / 'assets'
        before = schema1_library(library)
        self.assertEqual(self.settings_of(self.old)['assets'], library)
        cache = self.settings_of(self.old)['cache']
        digest = self.old_editors_cache(library, cache)
        unpack(a_release(NEW), self.old)
        self.assertEqual((self.old / 'tools/viewer/viewer.py').read_bytes(), b'# the new editor')
        self.assertEqual(self.settings_of(self.old)['assets'], library)
        self.held(library, before, cache, digest)

    def test_a_portable_copy_unpacked_beside_finds_a_library_in_documents(self):
        library = self.home / 'assets'          # (an install for all users keeps it there, or an earlier copy)
        before = schema1_library(library)
        cache = self.settings_of(self.old)['cache']
        digest = self.old_editors_cache(library, cache)
        new = self.root / 'new copy'
        unpack(a_release(NEW), new)
        self.assertEqual(self.settings_of(new)['assets'], library)
        self.held(library, before, cache, digest)

    def test_a_portable_copy_unpacked_beside_takes_the_library_the_settings_name(self):
        library = self.old / 'assets'
        before = schema1_library(library)
        with patch.object(settings_module, 'documents', return_value=self.docs):
            settings_module.save_settings({'assets': library}, self.settings)
        cache = self.settings_of(self.old)['cache']
        digest = self.old_editors_cache(library, cache)
        new = self.root / 'new copy'
        unpack(a_release(NEW), new)
        self.assertEqual(self.settings_of(new)['assets'], library.resolve())
        self.held(library, before, cache, digest)

    def test_a_library_moved_into_a_copy_unpacked_beside(self):
        library = self.old / 'assets'
        before = schema1_library(library)
        cache = self.settings_of(self.old)['cache']
        digest = self.old_editors_cache(library, cache)
        new = self.root / 'new copy'
        unpack(a_release(NEW), new)
        # not told of the older copy, the new one starts its own library and leaves the old one as it was
        self.assertEqual(self.settings_of(new)['assets'], new / 'assets')
        self.assertEqual(asset_store.AssetStore(new / 'assets').list(), [])
        self.assertEqual(files_of(library), before)
        shutil.move(str(library), str(new / 'assets'))
        self.held(new / 'assets', before, cache, digest)


if __name__ == '__main__':
    unittest.main()
