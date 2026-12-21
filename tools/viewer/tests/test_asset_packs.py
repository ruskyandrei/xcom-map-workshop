"""Complete selections versus best-effort bundles. All inputs belong to a temporary library."""
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_bundles as bundles  # noqa: E402
import asset_exchange  # noqa: E402
import asset_packs  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402


class Packs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = AssetStore(self.root / 'source')
        sf.pack_library(self.store)

    def read(self, data):
        path = self.root / 'pack.zip'
        path.write_bytes(data)
        return bundles.read(path, asset_exchange.IMPORT_BYTES)

    def test_selection_and_required_files_share_one_identity_per_kind_and_id(self):
        sf.save_material(self.store, 'crate', 'Crate trim')
        keys = ['material/crate', 'model/crate', 'look/wall-a', 'model/kiosk', 'material/paint']
        data, preview = asset_packs.prepare(self.store, keys + keys)
        self.assertEqual(preview['selected'], keys)
        self.assertEqual((preview['bundleVersion'], preview['gameReferences']), (1, 1))
        rows = {r['kind'] + '/' + r['id']: r['requiredBy'] for r in preview['contents']}
        self.assertEqual(set(rows), set(keys) | {'model/debris', 'material/soot'})
        self.assertEqual(rows['material/paint'], ['model/crate', 'look/wall-a', 'model/kiosk'])
        self.assertEqual(rows['model/debris'], ['model/crate'])
        self.assertEqual(rows['material/soot'], ['model/debris'])
        self.assertEqual((data, preview), asset_packs.prepare(self.store, keys))
        self.assertEqual(self.read(data)['manifest']['selected'], keys)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertIn('materials/soot/normal.png', z.namelist())
            self.assertFalse(any(n.startswith(('.workshop/', 'prefabs/')) for n in z.namelist()))

    def test_incomplete_or_damaged_dependencies_are_not_exported(self):
        folder = self.store.place('material', 'soot')
        (folder / 'colour.png').write_bytes(b'damaged')
        with self.assertRaisesRegex(ProjectError, 'Crate debris needs material/soot') as error:
            asset_packs.prepare(self.store, ['model/crate'])
        self.assertEqual(error.exception.extra['code'], 'damaged')
        self.store.record_path('model', 'debris').unlink()
        with self.assertRaisesRegex(ProjectError, 'Freight crate needs model/debris'):
            asset_packs.prepare(self.store, ['model/crate'])
        self.assertTrue(bundles.of_model(self.store, 'crate')[1]['missing'])

    def test_import_verifies_real_references_instead_of_trusting_a_manifest(self):
        model = bundles.model_content(self.store, 'crate')
        material = bundles.material_content(self.store, 'paint')
        for chosen, contents in [(['model/crate'], [model, material]), (['material/missing'], [material]),
                                 ([], [material]), (['material/paint'], [material, model]),
                                 (['material/paint'] * 2, [material]), ([3], [material])]:
            with self.subTest(chosen=chosen), self.assertRaises(bundles.BundleRefused) as caught:
                self.read(bundles.write(contents, selected=chosen)[0])
            self.assertEqual(caught.exception.extra['code'], 'pack-incomplete')

    def test_bad_selections_and_reader_limits(self):
        for bad in (None, [], 'model/crate', [None], ['../crate'], ['prefab/crate'], ['model/bad/id']):
            with self.subTest(bad=bad), self.assertRaises(ProjectError) as error:
                asset_packs.prepare(self.store, bad)
            self.assertEqual(error.exception.extra['code'], 'pack-selection')
        for limit, value in [('CONTENTS', 3), ('ENTRIES', 5), ('EXPANDED', 100), ('RECORD_BYTES', 45)]:
            with self.subTest(limit=limit), patch.object(bundles, limit, value), self.assertRaises(ProjectError) as error:
                asset_packs.prepare(self.store, ['model/crate'])
            self.assertEqual(error.exception.extra['code'], 'bundle-size')

    def test_an_existing_asset_needs_its_actual_files_for_reuse(self):
        data, _ = asset_packs.prepare(self.store, ['model/crate'])
        other = AssetStore(self.root / 'dest')
        sf.save_material(other, 'other-id', colour=(25, 25, 25))
        checked = self.read(data)
        matched = asset_exchange.plan(checked, other)
        self.assertIn('reuse', [m['state'] for m in matched['materials']])
        (other.place('material', 'other-id') / 'colour.png').unlink()
        with self.assertRaisesRegex(ProjectError, 'other-id'):
            asset_exchange.plan(checked, other)

    def test_a_reused_material_changed_after_review_requires_a_new_decision(self):
        data, _ = asset_packs.prepare(self.store, ['model/crate'])
        checked = self.read(data)
        other = AssetStore(self.root / 'dest')
        sf.save_material(other, 'ash', colour=(25, 25, 25))
        seen = asset_exchange.seen_of(asset_exchange.plan(checked, other))
        self.assertEqual(seen['material/soot']['reuse'], 'ash')
        ash = other.load('material', 'ash')
        other.save('material', 'ash', dict(ash, repeat=[512, 512]), expected=1)
        with self.assertRaises(ProjectError) as caught:
            asset_exchange.commit_import(checked, other, None, None, {}, seen)
        self.assertEqual(caught.exception.extra['code'], 'changed')
        self.assertEqual(other.list('model'), [])

    def test_pack_requires_decodable_pixels_even_when_the_picture_header_is_valid(self):
        paint = self.store.load('material', 'paint')
        data = self.store.read_file('material', 'paint', 'colour.png')
        self.store.save('material', 'paint', paint, {'colour.png': data[:48]}, expected=1)
        with self.assertRaisesRegex(ProjectError, 'colour.png'):
            asset_packs.prepare(self.store, ['material/paint'])
        raw = bundles.material_content(self.store, 'paint')
        with self.assertRaisesRegex(bundles.BundleRefused, 'colour.png'):
            self.read(bundles.write([raw], selected=['material/paint'])[0])
