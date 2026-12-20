"""An agent's offer and a map maker's copy write exactly the revision approved (asset_offers.offer, AssetStore.adopt;
the asset library plan, 22.4; the branch review's KB-185): a model made from a .gltf and its files, then offered or
copied as a self-contained .glb, keeps none of the files it was made from, so its content digest is the one the
offer was reviewed by. Every model is made by the test."""
import io
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_bundles  # noqa: E402
import asset_offers  # noqa: E402
import asset_writes  # noqa: E402
from asset_store import AssetStore  # noqa: E402


class Offers(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix='asset-offers-'))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.users = AssetStore(self.temp / 'users')
        self.workspace = AssetStore(self.temp / 'workspace')
        # (the user's model, made from a .gltf: its .glb and the .gltf's own files under source/)
        text, files = sf.to_gltf(sf.box_model())
        given = {'Crate.gltf': text, **files}
        self.users.import_gltf('Crate.gltf', {n: len(b) for n, b in given.items()}, given.__getitem__, name='Crate',
                               asset_id='crate')
        self.assertGreater(len([n for n in self.users.load('model', 'crate')['files'] if n.startswith('source/')]), 1)
        # (the workspace's next one: a self-contained .glb)
        self.workspace.import_model(sf.box_model(size=(3.0, 1.0, 1.0)), name='Crate', asset_id='crate', file_name='crate.glb')
        self.record, self.files, self.digest = self.workspace.capture('model', 'crate')

    def test_an_offered_update_writes_only_the_files_approved(self):
        data = asset_bundles.stored_zip([(n, self.files[n]) for n in self.record['files']])
        token = asset_writes.receive(self.users, io.BytesIO(data), len(data), 'offer.zip', most=asset_offers.BUNDLE_BYTES)['upload']
        with mock.patch('editor_log.write'):
            answer = asset_offers.offer(self.users, 'crate', dict(upload=token, record=self.record, expectedRevision=1))
        self.assertEqual((answer['revision'], answer['digest']), (2, self.digest))
        self.assertEqual(sorted(self.users.load('model', 'crate')['files']), ['model.glb'])
        self.assertEqual(self.users.capture('model', 'crate')[2], self.digest)
        self.assertEqual(sorted(p.name for p in (self.users.root / 'models' / 'crate').iterdir()), ['asset.json', 'model.glb'])

    def test_a_copy_of_a_revision_takes_only_its_own_files(self):
        answer = self.users.adopt('model', 'crate', self.record, self.files, expected=1)
        self.assertEqual(answer['digest'], self.digest)
        self.assertEqual(sorted(self.users.load('model', 'crate')['files']), ['model.glb'])


if __name__ == '__main__':
    unittest.main()
