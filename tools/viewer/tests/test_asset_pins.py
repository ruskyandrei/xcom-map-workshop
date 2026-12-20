"""The revisions of the user's assets a build uses (asset_pins.py; the asset library plan, 4.4): captured once, read
back with every file checked, the table's digest, the one judgement of a build against the store naming each changed
asset, and a missing asset kept as a row that a restore turns back to ok with no edit to the project."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_pins  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402


def doc(*assets):
    return dict(added=[dict(actor='TheWorld.PersistentLevel.M_%d' % k, generated=dict(kind='model', version=1,
                                                                                      model=dict(asset=a, revision=1)))
                       for k, a in enumerate(assets)])


class Pins(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='pins-'))
        self.store = AssetStore(self.root / 'assets')
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_references_take_projects_and_prefabs_and_skip_malformed_requests(self):
        d = doc('crate', 'crate')
        d['pieces'] = [dict(generated=dict(kind='model', version=1, model=dict(asset='lamp', revision=2)))]
        d['added'].append(dict(generated=dict(kind='model', version=9, model=dict(asset='bad', revision=1))))
        self.assertEqual(asset_pins.references(d), {('model', 'crate'): [1], ('model', 'lamp'): [2]})

    def test_a_capture_is_read_back_with_every_file_checked(self):
        pins = asset_pins.capture(self.store, doc('crate', 'gone'), self.root / 'cap')
        self.assertTrue(asset_pins.pinned_folder(self.root / 'cap'))
        rows = {r['id']: r for r in pins.rows}
        self.assertEqual(rows['crate']['state'], 'ok')
        self.assertEqual(rows['gone']['state'], 'missing')
        m = pins.model('crate')
        self.assertEqual(m['digest'], rows['crate']['digest'])
        self.assertEqual(asset_pins.Pins(self.root / 'cap').digest(), pins.digest())
        # (a file of the capture changed on disk is refused, never used)
        (self.root / 'cap' / 'models' / 'crate' / 'model.glb').write_bytes(b'not it')
        with self.assertRaises(asset_pins.PinError) as refused:
            asset_pins.Pins(self.root / 'cap').model('crate')
        self.assertEqual(refused.exception.code, 'damaged')
        with self.assertRaises(asset_pins.PinError):
            pins.model('gone')

    def test_no_assets_folder_makes_every_asset_missing(self):
        pins = asset_pins.capture(None, doc('crate'), self.root / 'cap')
        self.assertEqual(pins.rows[0]['state'], 'missing')
        self.assertIn('no assets folder', pins.rows[0]['reason'])
        self.assertEqual(asset_pins.capture(None, {}, self.root / 'none').rows, [])

    def test_a_change_makes_the_build_stale_naming_the_asset_and_a_restore_current_again(self):
        pins = asset_pins.capture(self.store, doc('crate'), self.root / 'cap')
        manifest = dict(assets=pins.table())
        self.assertEqual(asset_pins.build_changes(manifest, self.root / 'assets'), [])
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, light=dict(density=0.5)), expected=record['revision'])
        found = asset_pins.build_changes(manifest, self.root / 'assets')
        self.assertEqual([(f['id'], f['built']['revision'], f['now']['revision']) for f in found], [('crate', 1, 2)])
        self.assertIn('model crate changed since the build', asset_pins.stale_words(found))
        # (a rename alone changes no content: still current)
        pins = asset_pins.capture(self.store, doc('crate'), self.root / 'cap2')
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, name='Big crate'), expected=record['revision'])
        self.assertEqual(asset_pins.build_changes(dict(assets=pins.table()), self.root / 'assets'), [])
        # (a build that left a missing asset out is stale once it is back)
        gone = asset_pins.capture(self.store, doc('lamp'), self.root / 'cap3')
        self.store.import_model(sf.box_model(size=(1, 1, 1)), name='Lamp', asset_id='lamp', file_name='lamp.glb')
        found = asset_pins.build_changes(dict(assets=gone.table()), self.root / 'assets')
        self.assertIn('in the library again', found[0]['words'])
        # (a build of no asset, or no store set, says nothing it can't know)
        self.assertEqual(asset_pins.build_changes({}, None), [])

    def test_a_busy_store_is_waited_for_then_reported(self):
        class Busy:
            calls = 0

            def locked(self, **kw):
                Busy.calls += 1
                raise ProjectError(409, 'Another program is writing the asset library.', code='busy')
        with self.assertRaises(ProjectError):
            asset_pins.capture(Busy(), doc('crate'), self.root / 'cap', tries=3, wait=0)
        self.assertEqual(Busy.calls, 3)

    def test_a_capture_after_a_save_stopped_part_way_settles_it_first(self):
        # (KB-177: a save stopped with the model's folder set aside, read by a fresh store before any listing)
        class Kill(BaseException):
            pass
        for step, revision in (('old-aside', 1), ('new-in-place', 2)):
            with self.subTest(step):
                root = self.root / ('cut-' + step)
                store = AssetStore(root)
                store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
                record = store.load('model', 'crate')

                def stop(name, at=step):
                    if name == at:
                        raise Kill(name)
                with self.assertRaises(Kill):
                    store.save('model', 'crate', dict({k: v for k, v in record.items() if k != 'files'}, tags=['new']),
                               expected=1, boundary=stop)
                pins = asset_pins.capture(AssetStore(root), doc('crate'), self.root / ('cap-' + step))
                self.assertEqual((pins.rows[0]['state'], pins.rows[0].get('revision')), ('ok', revision))
                self.assertEqual(list((root / '.workshop' / 'journal').iterdir()), [])

    def test_a_bundle_stopped_part_way_is_never_read_half_written(self):
        # (KB-177: two models replaced together, stopped with the first in place: a fresh store's reads see neither)
        class Kill(BaseException):
            pass
        self.store.import_model(sf.box_model(size=(1, 1, 1)), name='Post', asset_id='post', file_name='post.glb')
        before = {aid: self.store.capture('model', aid)[2] for aid in ('crate', 'post')}
        items = []
        for aid, size in (('crate', (3, 1, 1)), ('post', (4, 1, 1))):
            record = self.store.load('model', aid)
            items.append(dict(kind='model', id=aid, expected=1, record={k: v for k, v in record.items() if k != 'files'},
                              files={'model.glb': sf.box_model(size=size)}))

        def stop(name):
            if name == 'in-0':
                raise Kill(name)
        with self.assertRaises(Kill):
            self.store.commit_many(items, boundary=stop)
        fresh = AssetStore(self.root / 'assets')
        self.assertEqual({aid: fresh.load('model', aid)['revision'] for aid in ('crate', 'post')}, dict(crate=1, post=1))
        self.assertEqual({aid: fresh.capture('model', aid)[2] for aid in ('crate', 'post')}, before)
        # (settled by the first read, and said once by the store's next recovery)
        self.assertEqual([r['state'] for r in fresh.recover()], ['restored'])
        self.assertEqual(fresh.recover(), [])

    def test_the_table_digest_ignores_words_and_names(self):
        rows = [dict(kind='model', id='a', state='ok', revision=1, digest='d' * 64, files={}, named=[1])]
        self.assertEqual(asset_pins.table_digest(rows), asset_pins.table_digest([dict(rows[0], named=[3], reason='x')]))
        self.assertNotEqual(asset_pins.table_digest(rows), asset_pins.table_digest([dict(rows[0], revision=2)]))
        table = json.loads((Path(asset_pins.capture(self.store, doc('crate'), self.root / 'c').folder) / 'pins.json').read_text())
        self.assertEqual(table['schema'], asset_pins.PINS_SCHEMA)


if __name__ == '__main__':
    unittest.main()
