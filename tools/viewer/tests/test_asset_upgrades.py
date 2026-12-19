"""The user's assets kept across editor upgrades (the asset library plan, 4.2 "Kept across upgrades" and 17.4): a
library an older editor wrote (the kept schema-1 fixture: a model, a material with two pictures, a saved look) is found
and read by the newer one, with every file byte for byte as it was and nothing written on open, the saved look listed,
opened and given to a wall by the newer editor's routes (stage M6), the derived cache made again by the newer code, in
each way an upgrade happens without Setup. The library is under Documents\\XCOM Map
Workshop for every copy of the editor (settings.assets_default), never in a copy's own folder, so:

- a portable copy (the zip) unpacked over the old one finds it, as it does a library the settings name;
- a portable copy unpacked into a new folder finds the same one, and still does once the old copy's folder is deleted;
- a library an earlier build of the asset library kept beside an old copy's projects stays in use there while
  Documents holds none, through an upgrade over it, and is never moved or copied; a copy unpacked into a new folder is
  not told of it, and finds it once it is moved into Documents.

The zip holds no assets folder (make_release refuses one, held by the release suite). Setup over an installed release
and its uninstaller are held by the release suite too (test_release: their script deletes tools and python only,
applied to a scratch folder). Documents is a scratch folder throughout."""
import hashlib
import io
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
        self.library = self.home / 'assets'
        self.old = self.root / 'old copy'
        for rel, data in {'VERSION.txt': b'XCOM Map Workshop 0.11.1', 'tools/viewer/viewer.py': b'# the old editor',
                          'projects/yard.json': b'{}'}.items():
            (self.old / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.old / rel).write_bytes(data)
        self.new = self.root / 'new copy'

    def settings_of(self, editor):
        """The settings a release in `editor` reads (its folder can be written: projects and builds go there)."""
        with patch.object(settings_module, 'documents', return_value=self.docs), \
                patch.object(settings_module, 'editor_folder', return_value=editor):
            return settings_module.load_settings(self.settings)

    def old_editors_cache(self, library, cache):
        """What the older editor kept in the cache for the model: made by other code (its own code digest)."""
        record, files, digest = asset_store.AssetStore(library).capture('model', 'crate')
        with patch.object(made_store, 'code_digest', return_value=hashlib.sha256(b'the older editor').digest()):
            asset_model.cached(cache, digest, record, files['model.glb'])
        return digest

    def an_older_library(self, library):
        """The fixture library at `library` as the older editor left it, and its cache: (files, cache, digest)."""
        before = schema1_library(library)
        cache = self.settings_of(self.old)['cache']
        return before, cache, self.old_editors_cache(library, cache)

    def found(self, library, before):
        """The newer editor finds every asset as the older one left it and rewrites nothing: its store."""
        store = asset_store.AssetStore(library)
        rows = store.list()
        self.assertEqual([(r['kind'], r['id'], r['state']) for r in rows],
                         [('model', 'crate', 'ok'), ('material', 'blue-tile', 'ok'), ('look', 'brick-low', 'ok')])
        for kind, asset_id in KINDS:
            store.capture(kind, asset_id)
        self.look_used(store)
        self.assertEqual(files_of(library), before)                 # byte for byte, nothing added
        return store

    def look_used(self, store):
        """The saved look (stage M6) listed, opened and given to a wall by the newer editor's own routes, as its page
        and its picker ask them: the walls take what the older editor kept, and nothing of the library is written."""
        import look_writes
        import saved_looks
        listed = look_writes.listing(store)
        self.assertEqual([(r['id'], r['state'], r['base']['name']) for r in listed['looks']], [('brick-low', 'ok', 'Bar Int Wall B')])
        self.assertEqual(listed['left'], sorted(saved_looks.LEFT))
        opened = look_writes.one(store, 'brick-low')
        self.assertEqual((opened['record']['revision'], opened['materials'][0]['state']), (2, 'held'))
        wall = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0, x1=192, y0=-8, y1=8, z0=-16, z1=256, tall='repeat',
                                                          openings=[], seed=5))
        given = look_writes.given(store, dict(look='brick-low', targets=[wall]))['applied'][0]
        self.assertEqual(given['notes'], [])
        self.assertEqual((given['generated']['wall']['x1'], given['generated']['wall']['sides']),
                         (192, opened['record']['choices']['sides']))

    def held(self, library, before, cache, digest):
        """found, and the cache the older code made is made again by the newer code."""
        store = self.found(library, before)
        record, files, now = store.capture('model', 'crate')
        self.assertEqual(now, digest)                               # the same content, so the same cache folder
        geo, made = asset_model.cached(cache, digest, record, files['model.glb'])
        self.assertTrue(made)                                       # the older code's entry is made again
        self.assertEqual(geo['triangles'], 2)
        self.assertFalse(asset_model.cached(cache, digest, record, files['model.glb'])[1])

    def test_a_release_whose_folder_can_be_written_keeps_its_assets_in_documents(self):
        old = self.settings_of(self.old)
        self.assertEqual((old['projects'], old['assets']), (self.old / 'projects', self.library))
        self.assertFalse(self.library.exists())                     # (found, not made, by reading the settings)

    def test_a_portable_copy_unpacked_over_the_old_one(self):
        before, cache, digest = self.an_older_library(self.library)
        unpack(a_release(NEW), self.old)
        self.assertEqual((self.old / 'tools/viewer/viewer.py').read_bytes(), b'# the new editor')
        self.assertEqual(self.settings_of(self.old)['assets'], self.library)
        self.assertFalse((self.old / 'assets').exists())
        self.held(self.library, before, cache, digest)

    def test_a_portable_copy_unpacked_into_a_new_folder_finds_the_same_library(self):
        before, cache, digest = self.an_older_library(self.library)
        unpack(a_release(NEW), self.new)
        new = self.settings_of(self.new)
        self.assertEqual((new['projects'], new['assets']), (self.new / 'projects', self.library))
        self.found(self.library, before)
        # the older copy's folder deleted takes none of the user's assets with it
        shutil.rmtree(self.old)
        self.assertEqual(self.settings_of(self.new)['assets'], self.library)
        self.held(self.library, before, cache, digest)

    def test_a_portable_copy_unpacked_into_a_new_folder_takes_the_library_the_settings_name(self):
        library = self.root / 'my assets'
        before, cache, digest = self.an_older_library(library)
        with patch.object(settings_module, 'documents', return_value=self.docs):
            settings_module.save_settings({'assets': library}, self.settings)
        unpack(a_release(NEW), self.new)
        self.assertEqual(self.settings_of(self.new)['assets'], library.resolve())
        self.held(library, before, cache, digest)
        self.assertFalse(self.library.exists())

    def test_a_library_an_earlier_build_kept_beside_the_projects(self):
        earlier = self.old / 'assets'
        before, cache, digest = self.an_older_library(earlier)
        # taken there while Documents holds no assets, through an upgrade over the old copy, and never moved or copied
        self.assertEqual(self.settings_of(self.old)['assets'], earlier)
        unpack(a_release(NEW), self.old)
        self.assertEqual(self.settings_of(self.old)['assets'], earlier)
        self.found(earlier, before)
        self.assertFalse(self.library.exists())
        # a copy unpacked into a new folder is not told of it, and finds it once it is moved into Documents
        unpack(a_release(NEW), self.new)
        self.assertEqual(self.settings_of(self.new)['assets'], self.library)
        self.assertEqual(asset_store.AssetStore(self.library).list(), [])
        self.assertFalse(self.library.exists())
        shutil.move(str(earlier), str(self.library))
        self.assertEqual((self.settings_of(self.new)['assets'], self.settings_of(self.old)['assets']),
                         (self.library, self.library))
        self.held(self.library, before, cache, digest)


if __name__ == '__main__':
    unittest.main()
