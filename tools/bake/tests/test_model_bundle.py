"""A .gltf with its files made into one .glb (model_bundle.py; the asset library plan, 6.1 and D12): read only from the
files given and resolved against them, the originals kept under the asset's source/, the .glb the one checked reader
reads; every address that would leave those files refused (a URL, a file: or drive address, an absolute, parent or
device path, a stream, a link), names differing only in case refused, the file count, bytes and decoded pixels bounded
at the limit and one over. Every file is made in code."""
import base64
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
from fixtures import box_model, png_bytes, to_gltf  # noqa: E402
import model_bundle  # noqa: E402
import model_file  # noqa: E402


def supplied(files):
    return {n: len(b) for n, b in files.items()}, files.__getitem__


def gltf_files(folder='', **change):
    """{name: bytes} of a box model written as a .gltf with its buffer and four pictures (under `folder`), the
    document changed by `change` ({path: value} applied to its JSON)."""
    text, files = to_gltf(box_model())
    doc = json.loads(text)
    for key, value in change.items():
        kind, k, field = key.split('__')
        doc[kind][int(k)][field] = value
    prefix = folder + '/' if folder else ''
    out = {prefix + 'Crate.gltf': json.dumps(doc).encode()}
    out.update({prefix + n: b for n, b in files.items()})
    return out


class Bundling(unittest.TestCase):
    def test_a_gltf_and_its_files_make_the_glb_the_reader_reads_as_the_original(self):
        files = gltf_files('model')
        sizes, read = supplied(files)
        made = model_bundle.bundle('model/Crate.gltf', sizes, read)
        a, b = model_file.read(made['glb']), model_file.read(box_model())
        self.assertTrue((a['positions'] == b['positions']).all() and (a['uvs'] == b['uvs']).all())
        self.assertEqual([i['data'] for i in a['images']], [i['data'] for i in b['images']])
        self.assertEqual([s['role'] for s in made['sources']], ['gltf', 'buffer'] + ['picture'] * 4)
        self.assertEqual(model_bundle.stored_names(made['sources'])['model/picture-1.png'], 'source/picture-1.png')
        self.assertEqual(made['unused'], [])

    def test_written_in_addresses_and_spaces_in_names_and_unused_files(self):
        text, files = to_gltf(box_model())
        doc = json.loads(text)
        doc['buffers'][0]['uri'] = 'data:application/octet-stream;base64,' + base64.b64encode(files['model.bin']).decode()
        doc['images'][0]['uri'] = 'my%20picture.png'
        given = {'Crate.gltf': json.dumps(doc).encode(), 'my picture.png': files['picture-0.png'], 'notes.txt': b'x'}
        given.update({n: files[n] for n in ('picture-1.png', 'picture-2.png', 'picture-3.png')})
        made = model_bundle.bundle('Crate.gltf', *supplied(given))
        self.assertEqual(model_file.read(made['glb'])['images'][0]['data'], files['picture-0.png'])
        self.assertEqual(made['unused'], ['notes.txt'])
        self.assertEqual(made['notes'][0]['code'], 'bundle-unused')

    def test_every_address_that_leaves_the_files_given_is_refused(self):
        for uri, code in (('http://example.com/model.bin', 'bundle-uri'), ('file:///model.bin', 'bundle-uri'),
                          ('X:model.bin', 'bundle-uri'), ('/model.bin', 'bundle-uri'), ('\\\\server\\x.bin', 'bundle-uri'),
                          ('../model.bin', 'bundle-uri'), ('sub/../../model.bin', 'bundle-uri'), ('CON.bin', 'bundle-uri'),
                          ('model.bin:stream', 'bundle-uri'), ('Model.bin', 'bundle-case'), ('other.bin', 'bundle-missing'),
                          ('data:application/octet-stream,abc', 'bundle-uri')):
            with self.subTest(uri):
                files = gltf_files(buffers__0__uri=uri)
                with self.assertRaises(model_bundle.BundleError) as refused:
                    model_bundle.bundle('Crate.gltf', *supplied(files))
                self.assertEqual(refused.exception.code, code)

    def test_names_given_that_differ_only_in_case_or_are_no_plain_names_are_refused(self):
        files = gltf_files()
        files['MODEL.bin'] = files['model.bin']
        with self.assertRaises(model_bundle.BundleError) as refused:
            model_bundle.bundle('Crate.gltf', *supplied(files))
        self.assertEqual(refused.exception.code, 'bundle-case')
        for bad in ('../x.png', 'a\\b.png', 'c:x.png', 'nul.png', 'a/./b.png', 'trailing. ', ''):
            with self.subTest(bad):
                self.assertIsNotNone(model_bundle.name_problem(bad))
        self.assertIsNone(model_bundle.name_problem('textures/wood 2.png'))

    def test_the_file_count_bytes_and_pixels_at_the_limit_and_one_over(self):
        files = gltf_files()
        sizes, read = supplied(files)
        named = 5                               # (its buffer and four pictures)
        model_bundle.bundle('Crate.gltf', sizes, read, dict(files=named))
        with self.assertRaises(model_bundle.BundleError) as refused:
            model_bundle.bundle('Crate.gltf', sizes, read, dict(files=named - 1))
        self.assertEqual((refused.exception.code, refused.exception.numbers['found']), ('limit-bundle-files', named))
        total = sum(sizes.values())
        model_bundle.bundle('Crate.gltf', sizes, read, dict(bytes=total))
        with self.assertRaises(model_bundle.BundleError) as refused:
            model_bundle.bundle('Crate.gltf', sizes, read, dict(bytes=total - 1))
        self.assertEqual((refused.exception.code, refused.exception.numbers['found']), ('limit-bundle-bytes', total))
        pixels = 4 * 8 * 8                       # (four pictures of 8 by 8)
        model_bundle.bundle('Crate.gltf', sizes, read, dict(pixels=pixels))
        with self.assertRaises(model_bundle.BundleError) as refused:
            model_bundle.bundle('Crate.gltf', sizes, read, dict(pixels=pixels - 1))
        self.assertEqual(refused.exception.code, 'limit-bundle-pixels')
        # (nothing is read before the counts: a file asked for past a limit is never opened)
        opened = []
        with self.assertRaises(model_bundle.BundleError):
            model_bundle.bundle('Crate.gltf', sizes, lambda n: opened.append(n) or files[n], dict(bytes=total - 1))
        self.assertEqual(opened, ['Crate.gltf'])

    def test_a_folders_listing_follows_no_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'model'
            (root / 'textures').mkdir(parents=True)
            for name, data in gltf_files().items():
                (root / name).write_bytes(data)
            (root / 'textures' / 'spare.png').write_bytes(png_bytes())
            self.assertEqual(sorted(model_bundle.listing(root)), sorted(list(gltf_files()) + ['textures/spare.png']))
            outside = Path(tmp) / 'outside'
            outside.mkdir()
            (outside / 'secret.png').write_bytes(png_bytes())
            made = False
            try:
                os.symlink(outside / 'secret.png', root / 'link.png')
                made = True
            except (OSError, NotImplementedError):
                try:                    # (Windows: a junction needs no more rights than the user's)
                    import _winapi
                    _winapi.CreateJunction(str(outside), str(root / 'linked'))
                    made = True
                except (ImportError, AttributeError, OSError):
                    pass
            if not made:
                self.skipTest('this computer makes neither a symbolic link nor a junction')
            with self.assertRaises(model_bundle.BundleError) as refused:
                model_bundle.listing(root)
            self.assertEqual(refused.exception.code, 'bundle-link')
            for link in (root / 'link.png', root / 'linked'):
                if os.path.lexists(link):
                    os.unlink(link) if link.name.endswith('.png') else os.rmdir(link)

    def test_files_given_outside_the_gltfs_folder_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'a').mkdir()
            gltf = Path(tmp) / 'a' / 'Crate.gltf'
            gltf.write_bytes(b'{}')
            elsewhere = Path(tmp) / 'model.bin'
            elsewhere.write_bytes(b'0000')
            with self.assertRaises(model_bundle.BundleError) as refused:
                model_bundle.files_listing([gltf, elsewhere])
            self.assertEqual(refused.exception.code, 'bundle-outside')


class Store(unittest.TestCase):
    def test_the_asset_keeps_its_glb_and_its_sources_under_source(self):
        from asset_store import AssetStore
        import asset_pins
        with tempfile.TemporaryDirectory() as tmp:
            store = AssetStore(Path(tmp) / 'assets')
            files = gltf_files()
            answer = store.import_gltf('Crate.gltf', *supplied(files), name='Crate', asset_id='crate')
            record = store.load('model', 'crate')
            self.assertEqual(sorted(record['files']), ['model.glb', 'source/buffer-0.bin', 'source/picture-0.png',
                                                       'source/picture-1.png', 'source/picture-2.png',
                                                       'source/picture-3.png', 'source/scene.gltf'])
            self.assertEqual({r['file']: r['name'] for r in record['origin']['sources']}['source/buffer-0.bin'], 'model.bin')
            self.assertEqual(store.read_file('model', 'crate', 'source/scene.gltf'), files['Crate.gltf'])
            self.assertEqual(answer['facts']['sources'][0]['file'], 'source/scene.gltf')
            pins = asset_pins.capture(store, dict(added=[dict(generated=dict(kind='model', version=1,
                                                                             model=dict(asset='crate', revision=1)))]),
                                      Path(tmp) / 'pins')
            self.assertEqual(pins.model('crate')['data'][:4], b'glTF')
            self.assertTrue((Path(tmp) / 'pins' / 'models' / 'crate' / 'source' / 'scene.gltf').is_file())
            # (a new revision keeps them; a hand-made name outside source/ for a source is refused)
            store.save('model', 'crate', dict(record, name='Crate 2'), expected=1)
            self.assertIn('source/scene.gltf', store.load('model', 'crate')['files'])


if __name__ == '__main__':
    unittest.main()
