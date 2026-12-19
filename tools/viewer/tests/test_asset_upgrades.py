"""The user's assets kept across editor upgrades (the asset library plan, 4.2 "Kept across upgrades" and 17.4; stage
M5): a library an older editor wrote (the kept schema-1 fixtures: a model, a material with two pictures and a saved
look as schema 1 was first written, and beside them the fields later stages grew it by in place: a model with
collision boxes of its own whose slot is bound to that material, a model and its wreck as a pair's import writes them,
and a saved look whose faces' trims are set and whose fragments are smaller) is found and read by the newer one, with
every file byte for byte as it was and nothing written on open; each saved look listed, opened and given to a wall by
the newer editor's routes (stage M6), its trims and fragments carried; each model placed and the wall built by the
newer editor's compile and generators (the cart leaving its wreck, the kiosk's slot drawn in the library's material),
the same bytes in every way of upgrading; the derived cache the older code made (its models' geometry, its material's
mips) made again by the newer code; in each way an upgrade happens without Setup. The library is under
Documents\\XCOM Map Workshop for every copy of the editor (settings.assets_default), never in a copy's own folder, so:

- a portable copy (the zip) unpacked over the old one finds it, as it does a library the settings name;
- a portable copy unpacked into a new folder finds the same one, and still does once the old copy's folder is deleted;
- a library an earlier build of the asset library kept beside an old copy's projects stays in use there while
  Documents holds none, through an upgrade over it, and is never moved or copied; a copy unpacked into a new folder is
  not told of it, and finds it once it is moved into Documents.

After each, the uninstaller's rules (the installer script's [UninstallDelete], applied to the copy's folder as the
release suite applies them) leave the library in place, still listed and built. The zip holds no assets folder
(make_release refuses one, held by the release suite). Setup over an installed release is held by the release suite
too (test_release: its script deletes tools and python only, applied to a scratch folder). Documents is a scratch
folder throughout."""
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from viewer_fixtures import schema1_grown_library  # noqa: E402
import asset_pins  # noqa: E402
import asset_store  # noqa: E402
import paths  # noqa: E402
paths.use('bake', 'editor')
import asset_model  # noqa: E402
import made_store  # noqa: E402
import material_make  # noqa: E402
import material_pictures  # noqa: E402
import settings as settings_module  # noqa: E402
import shared_fixtures as sf  # noqa: E402

KINDS = [('model', 'cart'), ('model', 'cart-wreck'), ('model', 'crate'), ('model', 'kiosk'), ('material', 'blue-tile'),
         ('look', 'brick-low'), ('look', 'brick-trims')]
MODELS = [aid for kind, aid in KINDS if kind == 'model']
INSTALLER = Path(__file__).resolve().parents[2] / 'release' / 'installer.iss'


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


def uninstall(app):
    """The uninstaller's rules (installer.iss [UninstallDelete]: each a folder of {app}) applied to the folder `app`."""
    text = INSTALLER.read_bytes().decode('ascii')
    body = text.split('\n[UninstallDelete]\n', 1)[1].split('\n[', 1)[0]
    rules = [re.fullmatch(r'Type: filesandordirs; Name: "\{app\}\\(\w+)"', line) for line in body.splitlines()
             if line.strip() and not line.startswith(';')]
    assert rules and all(rules), body
    for rule in rules:
        shutil.rmtree(Path(app) / rule.group(1), ignore_errors=True)
    return sorted(rule.group(1) for rule in rules)


NEW = {'VERSION.txt': b'XCOM Map Workshop 9.9.9', 'tools/viewer/viewer.py': b'# the new editor',
       'XCOM Map Workshop.cmd': b'@echo off\r\n', 'python/python.exe': b'new python'}
WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0, x1=192, y0=-8, y1=8, z0=-16, z1=256, tall='repeat',
                                                  openings=[], seed=5))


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
                          'python/python.exe': b'old python', 'projects/yard.json': b'{}'}.items():
            (self.old / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.old / rel).write_bytes(data)
        self.new = self.root / 'new copy'

    def settings_of(self, editor):
        """The settings a release in `editor` reads (its folder can be written: projects and builds go there)."""
        with patch.object(settings_module, 'documents', return_value=self.docs), \
                patch.object(settings_module, 'editor_folder', return_value=editor):
            return settings_module.load_settings(self.settings)

    def old_editors_cache(self, library, cache):
        """What the older editor kept in the cache: each model's geometry made by other code (its own code digest),
        and the material's mips by another writer: {model id: digest}."""
        store = asset_store.AssetStore(library)
        digests = {}
        with patch.object(made_store, 'code_digest', return_value=hashlib.sha256(b'the older editor').digest()):
            for aid in MODELS:
                record, files, digest = store.capture('model', aid)
                asset_model.cached(cache, digest, record, files['model.glb'])
                digests[aid] = digest
        record, files, _ = store.capture('material', 'blue-tile')
        with patch.object(material_make, 'WRITER_VERSION', material_make.WRITER_VERSION - 1):
            for role, t in material_pictures.textures(record, files).items():
                material_make.encoded(cache, role, t['key'], t['make'], None, t['alpha'])
        return digests

    def an_older_library(self, library):
        """The fixture library at `library` as the older editor left it, and its cache: (files, cache, digests)."""
        before = schema1_grown_library(library)
        cache = self.settings_of(self.old)['cache']
        return before, cache, self.old_editors_cache(library, cache)

    def found(self, library, before):
        """The newer editor finds every asset as the older one left it and rewrites nothing: its store."""
        store = asset_store.AssetStore(library)
        rows = store.list()
        self.assertEqual(sorted((r['kind'], r['id'], r['state']) for r in rows), sorted((k, i, 'ok') for k, i in KINDS))
        for kind, asset_id in KINDS:
            store.capture(kind, asset_id)
        self.looks_used(store)
        self.assertEqual(files_of(library), before)                 # byte for byte, nothing added
        return store

    def looks_used(self, store):
        """The saved looks (stage M6) listed, opened and given to a wall by the newer editor's own routes, as its page
        and its picker ask them: the walls take what the older editor kept (the grown look's faces' trims and its
        fragments among it), and nothing of the library is written."""
        import look_writes
        import saved_looks
        listed = look_writes.listing(store)
        self.assertEqual(sorted((r['id'], r['state'], r['base']['name']) for r in listed['looks']),
                         [('brick-low', 'ok', 'Bar Int Wall B'), ('brick-trims', 'ok', 'Bar Int Wall B')])
        self.assertEqual(listed['left'], sorted(saved_looks.LEFT))
        opened = look_writes.one(store, 'brick-low')
        self.assertEqual((opened['record']['revision'], opened['materials'][0]['state']), (2, 'held'))
        given = look_writes.given(store, dict(look='brick-low', targets=[WALL]))['applied'][0]
        self.assertEqual(given['notes'], [])
        self.assertEqual((given['generated']['wall']['x1'], given['generated']['wall']['sides']),
                         (192, opened['record']['choices']['sides']))
        grown = look_writes.one(store, 'brick-trims')
        given = look_writes.given(store, dict(look='brick-trims', targets=[WALL]))['applied'][0]['generated']['wall']
        self.assertEqual((given['sides'], given['fragments'], given['x1'], given['seed']),
                         (grown['record']['choices']['sides'], 'smaller', 192, 5))
        self.assertEqual((given['sides']['A']['trims'], given['sides']['B']['trims']['side']), ('none', 'A'))

    def built(self, library, cache, tag):
        """Each model placed and a wall given the grown look, compiled and built by this editor from the library (its
        assets captured as a Build captures them): what the Build makes (shared_fixtures.built_offline), with what the
        compile said of each."""
        import compiler
        import look_writes
        store = asset_store.AssetStore(library)
        wall = look_writes.given(store, dict(look='brick-trims', targets=[WALL]))['applied'][0]['generated']
        added = [sf.placed_model('Crate_copy1', 'crate', revision=3), sf.placed_model('Kiosk_copy2', 'kiosk', revision=2),
                 sf.placed_model('Cart_copy3', 'cart', revision=2), sf.made_piece(wall, 'Wall_copy4', at=(0.0, 600.0, 0.0))]
        doc = sf.compile_document(added)
        pins = asset_pins.capture(store, doc, self.root / ('pins-' + tag))
        spec, report = compiler.compile_project(doc, sf.compile_scene(), assets=pins)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(report['leftOut'], [])
        models = {r['asset']: r for r in report['models']}
        self.assertEqual(sorted(models), ['cart', 'crate', 'kiosk'])
        self.assertEqual(models['kiosk']['collision'], 'own')
        rows = {(r['kind'], r['id']): r for r in report['assets']}
        self.assertEqual((rows[('model', 'cart-wreck')]['state'], pins.row('model', 'cart-wreck')['wreckOf']), ('ok', ['cart']))
        self.assertEqual(rows[('material', 'blue-tile')]['state'], 'ok')
        _, native = compiler.native_split(spec)
        copies = {c['label']: c['generated'] for c in native['copies'] if c.get('generated')}
        self.assertEqual((copies['Wall_copy4']['wall']['fragments'], copies['Wall_copy4']['wall']['trims']['A']), ('smaller', 'none'))
        self.assertEqual(copies['Cart_copy3']['build']['breaks']['wreck']['asset'], 'cart-wreck')
        self.assertEqual(copies['Kiosk_copy2']['build']['slots'][0]['material']['asset'], 'blue-tile')
        out = sf.built_offline(spec, pins, cache)
        self.assertEqual(sorted(out['meshes']), ['Cart_copy3', 'Crate_copy1', 'Kiosk_copy2', 'Wall_copy4'])
        # (the kiosk's slot and the wall's face in the library's material: its textures written once)
        self.assertEqual(len([n for n in out['mips'] if n.startswith('XMW_M_blue_tile_')]), 3)
        return out

    def held(self, library, before, cache, digests, editor):
        """found; each model placed and built by the newer editor, the same bytes whichever way it upgraded and the
        library's as they were; the cache the older code made made again by the newer code; and the uninstaller
        leaving the library as it was."""
        store = self.found(library, before)
        for aid in MODELS:
            record, files, now = store.capture('model', aid)
            self.assertEqual(now, digests[aid])                     # the same content, so the same cache folder
        record, files, _ = store.capture('model', 'crate')
        geo, made = asset_model.cached(cache, digests['crate'], record, files['model.glb'])
        self.assertTrue(made)                                       # the older code's entry is made again
        self.assertEqual(geo['triangles'], 2)
        out = self.built(library, cache, editor.name)
        self.assertEqual(out, self.reference())
        for aid in MODELS:
            record, files, _ = store.capture('model', aid)
            self.assertFalse(asset_model.cached(cache, digests[aid], record, files['model.glb'])[1], aid)
        record, files, _ = store.capture('material', 'blue-tile')
        for role, t in material_pictures.textures(record, files).items():
            head = (Path(cache) / 'materials' / 'custom' / t['key'] / 'mips').read_bytes().partition(b'\n')[0]
            self.assertEqual(json.loads(head)['version'], material_make.WRITER_VERSION, role)
        self.assertEqual(files_of(library), before)
        # uninstalled: the copy's tools and python go, the library stays, listed and built as before
        self.assertEqual(uninstall(editor), ['python', 'tools'])
        self.assertFalse((editor / 'tools').exists())
        self.assertEqual(files_of(library), before)
        self.assertEqual(self.built(library, cache, editor.name + '-after'), self.reference())

    def reference(self):
        """What this editor builds of the fixture library made afresh in a folder of its own, with a cache of its own."""
        if not hasattr(self, '_reference'):
            library = self.root / 'reference' / 'assets'
            schema1_grown_library(library)
            self._reference = self.built(library, self.root / 'reference' / 'cache', 'reference')
        return self._reference

    def test_a_release_whose_folder_can_be_written_keeps_its_assets_in_documents(self):
        old = self.settings_of(self.old)
        self.assertEqual((old['projects'], old['assets']), (self.old / 'projects', self.library))
        self.assertFalse(self.library.exists())                     # (found, not made, by reading the settings)

    def test_a_portable_copy_unpacked_over_the_old_one(self):
        before, cache, digests = self.an_older_library(self.library)
        unpack(a_release(NEW), self.old)
        self.assertEqual((self.old / 'tools/viewer/viewer.py').read_bytes(), b'# the new editor')
        self.assertEqual(self.settings_of(self.old)['assets'], self.library)
        self.assertFalse((self.old / 'assets').exists())
        self.held(self.library, before, cache, digests, self.old)

    def test_a_portable_copy_unpacked_into_a_new_folder_finds_the_same_library(self):
        before, cache, digests = self.an_older_library(self.library)
        unpack(a_release(NEW), self.new)
        new = self.settings_of(self.new)
        self.assertEqual((new['projects'], new['assets']), (self.new / 'projects', self.library))
        self.found(self.library, before)
        # the older copy's folder deleted takes none of the user's assets with it
        shutil.rmtree(self.old)
        self.assertEqual(self.settings_of(self.new)['assets'], self.library)
        self.held(self.library, before, cache, digests, self.new)

    def test_a_portable_copy_unpacked_into_a_new_folder_takes_the_library_the_settings_name(self):
        library = self.root / 'my assets'
        before, cache, digests = self.an_older_library(library)
        with patch.object(settings_module, 'documents', return_value=self.docs):
            settings_module.save_settings({'assets': library}, self.settings)
        unpack(a_release(NEW), self.new)
        self.assertEqual(self.settings_of(self.new)['assets'], library.resolve())
        self.held(library, before, cache, digests, self.new)
        self.assertFalse(self.library.exists())

    def test_a_library_an_earlier_build_kept_beside_the_projects(self):
        earlier = self.old / 'assets'
        before, cache, digests = self.an_older_library(earlier)
        # taken there while Documents holds no assets, through an upgrade over the old copy, and never moved or copied
        self.assertEqual(self.settings_of(self.old)['assets'], earlier)
        unpack(a_release(NEW), self.old)
        self.assertEqual(self.settings_of(self.old)['assets'], earlier)
        self.found(earlier, before)
        self.assertFalse(self.library.exists())
        # (uninstalled there, the library beside its projects is left in place as they are)
        self.assertEqual(uninstall(self.old), ['python', 'tools'])
        self.assertEqual(files_of(earlier), before)
        self.assertEqual((self.old / 'projects' / 'yard.json').read_bytes(), b'{}')
        # a copy unpacked into a new folder is not told of it, and finds it once it is moved into Documents
        unpack(a_release(NEW), self.new)
        self.assertEqual(self.settings_of(self.new)['assets'], self.library)
        self.assertEqual(asset_store.AssetStore(self.library).list(), [])
        self.assertFalse(self.library.exists())
        shutil.move(str(earlier), str(self.library))
        self.assertEqual((self.settings_of(self.new)['assets'], self.settings_of(self.old)['assets']),
                         (self.library, self.library))
        self.held(self.library, before, cache, digests, self.new)


if __name__ == '__main__':
    unittest.main()
