"""A bundle naming a material from pictures it does not carry (asset_exchange.plan's `missing`, resolve, AssetStore.
commit_many; the asset library plan, 5; the branch review's KB-179): the import does what the preview says of it. A
material the receiving library lacks: the model comes in with its slot still naming it, drawn in its file's own
material until it is imported (a note says so, and the Build's capture names it missing), never refused. A material
the receiving library holds at an earlier revision: the slot, the prefab's zone and the look take the library's,
as the preview says. Every model, picture and look is made by the test."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
import asset_pins  # noqa: E402
import made_materials  # noqa: E402
from test_asset_exchange import PREFAB, Exchange, bare, ground_piece, prefab_doc  # noqa: E402
from test_look_bundles import save_look  # noqa: E402


def bind(store, aid, material, revision):
    record = store.load('model', aid)
    slots = [dict(s, material=dict(asset=material, revision=revision)) for s in record['slots']]
    return store.save('model', aid, dict(bare(record), slots=slots), expected=record['revision'])


class MissingMaterials(Exchange):
    def test_one_material_snapshot_per_review_and_a_changed_dependency_stops_the_write(self):
        from unittest.mock import patch
        path, _ = self.without_its_material()
        checked = asset_bundles.read(path)
        for name in ('sand', 'paving', 'walls', 'posts', 'stairs'):
            sf.save_material(self.b, name)
        with patch.object(self.b, 'load', wraps=self.b.load) as load:
            plan = asset_exchange.plan(checked, self.b, self.pb)
        self.assertEqual(sum(c.args[0] == 'material' for c in load.call_args_list), 5)
        self.assertEqual(self.b.list('model'), [])
        seen = asset_exchange.seen_of(plan)
        self.b.delete('material', 'sand')
        sf.save_material(self.b, 'sand', colour=(2, 10, 40))
        self.refused(409, 'changed', asset_exchange.commit_import, checked, self.b, self.pb, None, {}, seen)
        self.assertEqual(self.b.list('model'), [])
        self.assertEqual(self.pb.list(), [])

    def test_dependency_cannot_change_between_final_review_and_write(self):
        import threading
        from unittest.mock import patch
        path, _ = self.without_its_material()
        checked = asset_bundles.read(path)
        sf.save_material(self.b, 'sand')
        seen = asset_exchange.seen_of(asset_exchange.plan(checked, self.b, self.pb))
        started, held = threading.Event(), threading.Event()
        def writer():
            started.set()
            with self.b.locked():
                held.set()
        thread = threading.Thread(target=writer, daemon=True)
        resolve = asset_exchange.resolve
        def writing(*args):
            result = resolve(*args)
            thread.start()
            self.assertTrue(started.wait(5))
            self.assertFalse(held.wait(0.05))
            return result
        with patch.object(asset_exchange, 'resolve', writing):
            asset_exchange.commit_import(checked, self.b, self.pb, None, {}, seen)
        thread.join(5)
        self.assertTrue(held.is_set())
        self.assertEqual(self.b.load('model', 'crate')['slots'][0]['material']['asset'], 'sand')

    def test_missing_references_keep_their_identity_across_libraries(self):
        # Both slots fall back to their file today, but each one must take its own material when it arrives.
        prefab, look = self.without_its_material()
        sf.save_material(self.b, 'other')
        self.b.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        bind(self.b, 'crate', 'other', 1)
        self.b.delete('material', 'other')
        choices = self.a.load('look', 'sand-wall')['choices']
        choices['sides']['A']['surface']['material']['asset'] = 'other'
        save_look(self.b, 'sand-wall', choices=choices)
        _, outcome = self.taken(prefab, self.b, self.pb, {'model/crate': 'keep'})
        placed = self.pb.load(PREFAB)['pieces'][0]['generated']['model']['asset']
        self.assertEqual(self.b.load('model', placed)['slots'][0]['material']['asset'], 'sand', outcome)
        _, outcome = self.taken(look, self.b, choices={'look/sand-wall': 'keep'})
        saved = next(r['id'] for r in outcome if r['kind'] == 'look')
        self.assertEqual(self.b.load('look', saved)['choices']['sides']['A']['surface']['material']['asset'], 'sand')

    def test_keep_both_reserves_ids_of_missing_dependencies(self):
        sf.save_material(self.a, 'sand')
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))
        for store, size in ((self.a, 1.0), (self.b, 2.0)):
            store.import_model(sf.box_model(size=(size, 1, 1)), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.a.load('model', 'crate')
        self.a.save('model', 'crate', dict(bare(record), breaks=dict(hitPoints=20, wreck=dict(asset='crate-2', revision=1))),
                    expected=1)
        bind(self.a, 'crate', 'sand', 1)
        doc = prefab_doc(revision=3)
        doc['pieces'].append(ground_piece('sand-2'))
        self.pa.save(PREFAB, doc, 0)
        path = self.bundle(asset_bundles.of_prefab(self.pa, self.a, PREFAB)[0])
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        self.assertEqual([r['keepAs'] for r in judged['materials'] + judged['models']], ['sand-3', 'crate-3'])
        self.taken(path, self.b, self.pb, {'material/sand': 'keep', 'model/crate': 'keep'})
        self.assertEqual(self.b.load('model', 'crate-3')['breaks']['wreck']['asset'], 'crate-2')
        self.assertEqual([r['id'] for r in self.b.list('material') if r['id'] == 'sand-2'], [])

    def test_two_unavailable_wrecks_can_be_restored_independently(self):
        for store, wreck in ((self.a, 'wreck-a'), (self.b, 'wreck-b')):
            store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
            record = store.load('model', 'crate')
            store.save('model', 'crate', dict(bare(record), breaks=dict(hitPoints=20, wreck=dict(asset=wreck, revision=1))),
                       expected=1)
        path = self.bundle(asset_bundles.of_model(self.a, 'crate')[0])
        _, outcome = self.taken(path, self.b, choices={'model/crate': 'keep'})
        self.assertEqual(self.b.load('model', outcome[0]['id'])['breaks']['wreck']['asset'], 'wreck-a')

    def without_its_material(self, revisions=1):
        """A's crate bound to its sand (at `revisions`), in a prefab whose ground names it too, and a look naming it;
        then A's sand deleted: (the prefab's bundle, the look's bundle), neither carrying the sand."""
        sf.save_material(self.a, 'sand')
        for n in range(1, revisions):
            record = self.a.load('material', 'sand')
            self.a.save('material', 'sand', dict({k: v for k, v in record.items() if k != 'files'}, tags=['t%d' % n]),
                        expected=n)
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        bind(self.a, 'crate', 'sand', revisions)
        doc = prefab_doc(revision=2)
        doc['pieces'].append(ground_piece('sand', revisions))
        self.pa.save(PREFAB, doc, 0)
        save_look(self.a, 'sand-wall', choices=dict(look=dict(mesh='URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', measure=1),
                                                    sides={'A': {'surface': {'material': {'asset': 'sand', 'revision': revisions}}}}))
        self.a.delete('material', 'sand')
        prefab = self.bundle(asset_bundles.of_prefab(self.pa, self.a, PREFAB)[0], 'prefab.zip')
        look = self.bundle(asset_bundles.of_look(self.a, 'sand-wall')[0], 'look.zip')
        return prefab, look

    def test_a_slot_material_the_library_lacks_comes_in_drawn_in_the_files_own_as_the_preview_says(self):
        path, _ = self.without_its_material()
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        words = [m['words'] for m in judged['missing'] if m['kind'] == 'material' and m['by'] == 'crate']
        self.assertEqual(len(words), 1)
        self.assertIn('a slot in its file\'s own until a material sand is imported', words[0])
        checked = asset_bundles.read(path)
        items, prefab, outcome, look = asset_exchange.resolve(checked, judged, self.b, self.pb, {},
                                                              asset_exchange.seen_of(judged))
        answer = self.b.commit_many(items, prefab, look=look)
        self.assertEqual([(o['kind'], o['id'], o['action']) for o in outcome], [('model', 'crate', 'add'), ('prefab', PREFAB, 'add')])
        self.assertEqual(self.b.load('model', 'crate')['slots'][0]['material'], dict(asset='sand', revision=1))
        (crate,) = [a for a in answer['assets'] if a['id'] == 'crate']
        self.assertEqual([n['code'] for n in crate['notes']], ['slot-material-missing'])
        # (a Build captures the model and names the material missing, so the slot is drawn in its file's own)
        pins = asset_pins.capture(self.b, dict(added=self.pb.load(PREFAB)['pieces']), self.temp / 'pins')
        self.assertEqual((pins.row('model', 'crate')['state'], pins.row('material', 'sand')['state']), ('ok', 'missing'))
        # (through the route's import: the imported row says it)
        import io
        from unittest import mock
        import asset_writes
        from asset_store import AssetStore
        from prefabs import PrefabStore
        c, pc = AssetStore(self.temp / 'c' / 'assets'), PrefabStore(self.temp / 'c' / 'prefabs')
        data = path.read_bytes()
        token = asset_writes.receive(c, io.BytesIO(data), len(data), 'prefab.zip', most=asset_exchange.IMPORT_BYTES)['upload']
        with mock.patch('editor_log.write'):
            got = asset_exchange.import_bundle(c, pc, None, token, dict(choices={}, seen=asset_exchange.seen_of(
                asset_exchange.plan(checked, c, pc))))
        (row,) = [r for r in got['imported'] if r['kind'] == 'model']
        self.assertEqual([n['code'] for n in row['notes']], ['slot-material-missing'])
        # (once a material sand is imported, the slot takes it)
        sf.save_material(self.b, 'sand')
        self.assertEqual(asset_pins.capture(self.b, dict(added=self.pb.load(PREFAB)['pieces']),
                                            self.temp / 'pins-2').row('material', 'sand')['state'], 'ok')

    def test_a_material_the_library_holds_at_an_earlier_revision_is_the_one_they_take(self):
        prefab_path, look_path = self.without_its_material(revisions=3)
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))          # B's own sand, at revision 1
        judged = asset_exchange.plan(asset_bundles.read(prefab_path), self.b, self.pb)
        words = [m['words'] for m in judged['missing'] if m['kind'] == 'material' and m['by'] == 'crate']
        self.assertIn('your library has one (revision 1), which they take', words[0])
        _, outcome = self.taken(prefab_path, self.b, self.pb)
        self.assertEqual(self.b.load('model', 'crate')['slots'][0]['material'], dict(asset='sand', revision=1))
        zones = [made_materials.asset_of(e) for p in self.pb.load(PREFAB)['pieces'] if p['generated']['kind'] == 'ground'
                 for _, e in made_materials.named(p['generated'])]
        self.assertEqual(zones, [dict(asset='sand', revision=1)])
        self.taken(look_path, self.b)
        self.assertEqual(self.b.load('look', 'sand-wall')['choices']['sides']['A']['surface']['material'],
                         dict(asset='sand', revision=1))


if __name__ == '__main__':
    unittest.main()
