"""What a bundle's import relies on in the library it comes into (asset_exchange.plan and resolve, AssetStore.commit_many;
the asset library plan, 5; the branch review's KB-164, KB-165 and KB-178): a model or a saved look naming a material
from pictures is judged by that material's content, so one whose material here holds other pictures is never `same` or
reused, and after Keep both every model, wreck and look that came in is drawn with what came in; a library asset the
import relies on (reused, or the same) is never one it may also replace or change; and Replace goes ahead only on the
very content that was reviewed, its id deleted and made again at the same revision meanwhile being a fresh review, in
the plan the window saw and between the import's own plan and its write. Every model, picture and look is made by the
test."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
from test_asset_exchange import PL, PREFAB, Exchange, bare, ground_piece, prefab_doc  # noqa: E402
from test_look_bundles import save_look  # noqa: E402

SAND_A, SAND_B = (200, 180, 120), (20, 20, 20)


def bind(store, aid, material, revision=1):
    """The model `aid`'s slots all bound to the material `material` (its next revision)."""
    record = store.load('model', aid)
    slots = [dict(s, material=dict(asset=material, revision=revision)) for s in record['slots']]
    return store.save('model', aid, dict(bare(record), slots=slots), expected=record['revision'])


class Dependencies(Exchange):
    def ends_as(self, outcome, kind, source):
        """(id, revision) where the bundle's `kind` `source` ended up in the receiving library."""
        row, = [o for o in outcome if o['kind'] == kind and o['source'] == source]
        return row['id'], row['revision']

    def drawn_with(self, store, aid):
        """The content digest of the material each slot of the model `aid` is bound to in `store`."""
        return [store.capture('material', s['material']['asset'])[2] for s in store.load('model', aid)['slots']]

    def two_crates(self, here_id='crate'):
        """Library A's crate bound to its sand, in a prefab; library B holding a sand of other pictures and, as
        `here_id`, the same model file bound to B's sand: (the bundle's path, A's sand's digest)."""
        sf.save_material(self.a, 'sand', colour=SAND_A)
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        bind(self.a, 'crate', 'sand')
        self.pa.save(PREFAB, prefab_doc(revision=2), 0)
        path = self.bundle(asset_bundles.of_prefab(self.pa, self.a, PREFAB)[0])
        sf.save_material(self.b, 'sand', colour=SAND_B)
        self.b.import_model(sf.box_model(), name='Mine', asset_id=here_id, file_name='mine.glb')
        bind(self.b, here_id, 'sand')
        return path, self.a.capture('material', 'sand')[2]

    # ---- KB-164: judged by the pictures a material holds, every dependency after Keep both what came in

    def test_a_model_bound_to_a_material_of_other_pictures_here_is_not_the_same(self):
        path, theirs = self.two_crates()
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        self.assertEqual([(r['id'], r['state']) for r in judged['materials']], [('sand', 'conflict')])
        self.assertEqual([(r['id'], r['state']) for r in judged['models']], [('crate', 'conflict')])
        mine = self.drawn_with(self.b, 'crate')
        _, outcome = self.taken(path, self.b, self.pb, {'material/sand': 'keep', 'model/crate': 'keep'})
        aid, revision = self.ends_as(outcome, 'model', 'crate')
        self.assertEqual(self.drawn_with(self.b, aid), [theirs])
        self.assertEqual(self.pb.load(PREFAB)['pieces'][0]['generated']['model'], dict(asset=aid, revision=revision))
        self.assertEqual(self.drawn_with(self.b, 'crate'), mine)              # (B's own as it was)

    def test_a_model_reused_only_where_its_materials_hold_the_same_pictures(self):
        path, theirs = self.two_crates(here_id='box')
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        self.assertEqual([(r['id'], r['state']) for r in judged['models']], [('crate', 'add')])
        _, outcome = self.taken(path, self.b, self.pb, {'material/sand': 'keep'})
        aid, revision = self.ends_as(outcome, 'model', 'crate')
        self.assertEqual((aid, self.drawn_with(self.b, aid)), ('crate', [theirs]))
        self.assertEqual(self.b.load('model', 'crate')['slots'][0]['material'], dict(asset='sand-2', revision=1))
        # (where B's own model is bound to a material of the same pictures under another id, it is reused)
        c, pc = AssetStore(self.temp / 'c' / 'assets'), PrefabStore(self.temp / 'c' / 'prefabs')
        sf.save_material(c, 'dune', colour=SAND_A)
        c.import_model(sf.box_model(), name='Mine', asset_id='box', file_name='mine.glb')
        bind(c, 'box', 'dune')
        judged, _ = self.taken(path, c, pc)
        self.assertEqual([(r['id'], r['state'], r.get('reuse')) for r in judged['materials'] + judged['models']],
                         [('sand', 'reuse', 'dune'), ('crate', 'reuse', 'box')])

    def test_a_saved_look_naming_a_material_of_other_pictures_here_is_not_the_same(self):
        sf.save_material(self.a, 'sand', colour=SAND_A)
        save_look(self.a, 'sand-wall')
        path = self.bundle(asset_bundles.of_look(self.a, 'sand-wall')[0])
        sf.save_material(self.b, 'sand', colour=SAND_B)
        save_look(self.b, 'sand-wall')                     # (the same choices, naming B's own sand)
        judged = asset_exchange.plan(asset_bundles.read(path), self.b)
        self.assertEqual([(r['kind'], r['state']) for r in judged['materials'] + judged['looks']],
                         [('material', 'conflict'), ('look', 'conflict')])
        _, outcome = self.taken(path, self.b, None, {'material/sand': 'keep', 'look/sand-wall': 'keep'})
        aid, _ = self.ends_as(outcome, 'look', 'sand-wall')
        named = self.b.load('look', aid)['choices']['sides']['A']['surface']['material']
        self.assertEqual(self.b.capture('material', named['asset'])[2], self.a.capture('material', 'sand')[2])

    def test_a_wreck_bound_to_a_material_of_other_pictures_here_comes_in_with_the_pictures_that_came(self):
        sf.save_material(self.a, 'soot', colour=SAND_A)
        self.a.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Wreck', asset_id='crate-wreck', file_name='w.glb')
        bind(self.a, 'crate-wreck', 'soot')
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        record = self.a.load('model', 'crate')
        self.a.save('model', 'crate', dict(bare(record), breaks=dict(hitPoints=20, wreck=dict(asset='crate-wreck', revision=2))),
                    expected=1)
        path = self.bundle(asset_bundles.of_model(self.a, 'crate')[0])
        sf.save_material(self.b, 'soot', colour=SAND_B)
        self.b.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Mine', asset_id='crate-wreck', file_name='m.glb')
        bind(self.b, 'crate-wreck', 'soot')
        judged = asset_exchange.plan(asset_bundles.read(path), self.b)
        self.assertEqual({r['id']: r['state'] for r in judged['models']}, {'crate-wreck': 'conflict', 'crate': 'add'})
        _, outcome = self.taken(path, self.b, None, {'material/soot': 'keep', 'model/crate-wreck': 'keep'})
        wreck = self.b.load('model', 'crate')['breaks']['wreck']['asset']
        self.assertEqual(self.drawn_with(self.b, wreck), [self.a.capture('material', 'soot')[2]])

    # ---- KB-165: what the import relies on is never what it replaces

    def test_a_reuse_target_is_never_replaced_in_the_same_import(self):
        self.a.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='First', asset_id='first', file_name='first.glb')
        self.a.import_model(sf.box_model(size=(3.0, 1.0, 1.0)), name='Second', asset_id='second', file_name='second.glb')
        doc = prefab_doc(asset='first')
        doc['pieces'].append(dict(doc['pieces'][0], actor=PL + 'Second_copy2',
                                  generated=dict(kind='model', version=1, model=dict(asset='second', revision=1))))
        self.pa.save(PREFAB, doc, 0)
        path = self.bundle(asset_bundles.of_prefab(self.pa, self.a, PREFAB)[0])
        # (B's `second` is the very model A calls `first`)
        self.b.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Mine', asset_id='second', file_name='m.glb')
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        self.assertNotEqual(judged['models'][0].get('reuse'), 'second')
        _, outcome = self.taken(path, self.b, self.pb, {'model/second': 'replace'})
        placed = [p['generated']['model'] for p in self.pb.load(PREFAB)['pieces']]
        got = [self.b.capture('model', m['asset'])[2] for m in placed]
        self.assertEqual(got, [self.a.capture('model', 'first')[2], self.a.capture('model', 'second')[2]])
        self.assertEqual(len({m['asset'] for m in placed}), 2)

    def test_a_same_model_whose_material_the_import_may_replace_is_not_relied_on(self):
        # (B's crate is A's, bound to B's dune of A's pictures; the bundle's sand, of other pictures, may replace B's
        # sand: B's crate is relied on only where nothing of it can change)
        sf.save_material(self.a, 'dune', colour=SAND_A)
        sf.save_material(self.a, 'sand', colour=SAND_B)
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        bind(self.a, 'crate', 'dune')
        doc = prefab_doc(revision=2)
        doc['pieces'].append(ground_piece('sand'))
        self.pa.save(PREFAB, doc, 0)
        path = self.bundle(asset_bundles.of_prefab(self.pa, self.a, PREFAB)[0])
        sf.save_material(self.b, 'sand', colour=SAND_A)          # B's sand holds A's dune's pictures
        self.b.import_model(sf.box_model(), name='Mine', asset_id='crate', file_name='m.glb')
        bind(self.b, 'crate', 'sand')
        judged = asset_exchange.plan(asset_bundles.read(path), self.b, self.pb)
        states = {r['key']: r['state'] for r in judged['models'] + judged['materials']}
        self.assertEqual(states['material/sand'], 'conflict')
        self.assertNotEqual(judged['materials'][0].get('reuse'), 'sand')     # (dune is not pointed at B's sand)
        self.assertNotEqual(states['model/crate'], 'same')
        choices = {k: 'replace' for k, s in states.items() if s == 'conflict'}
        _, outcome = self.taken(path, self.b, self.pb, choices)
        aid, _ = self.ends_as(outcome, 'model', 'crate')
        self.assertEqual(self.drawn_with(self.b, aid), [self.a.capture('material', 'dune')[2]])


    # ---- KB-178: Replace holds to the content reviewed

    def test_replace_after_the_target_was_made_again_at_the_same_revision_is_a_fresh_review(self):
        from projects import ProjectError
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        path = self.bundle(asset_bundles.of_model(self.a, 'crate')[0])
        self.b.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Reviewed', asset_id='crate', file_name='r.glb')
        checked = asset_bundles.read(path)
        seen = asset_exchange.seen_of(asset_exchange.plan(checked, self.b))
        # (while the window is open: the reviewed crate deleted and another made under its id, at revision 1 again)
        self.b.delete('model', 'crate')
        self.b.import_model(sf.box_model(size=(5.0, 1.0, 1.0)), name='Another', asset_id='crate', file_name='a.glb')
        other = self.b.capture('model', 'crate')[2]
        judged = asset_exchange.plan(checked, self.b)
        self.assertEqual((judged['models'][0]['state'], judged['models'][0]['here']['revision']), ('conflict', 1))
        with self.assertRaises(ProjectError) as caught:
            asset_exchange.resolve(checked, judged, self.b, None, {'model/crate': 'replace'}, seen)
        self.assertEqual((caught.exception.status, caught.exception.extra.get('code')), (409, 'changed'))
        self.assertEqual(self.b.capture('model', 'crate')[2], other)
        # (reviewed again, it goes ahead)
        items, prefab, _, look = asset_exchange.resolve(checked, judged, self.b, None, {'model/crate': 'replace'},
                                                        asset_exchange.seen_of(judged))
        self.b.commit_many(items, prefab, look=look)
        self.assertEqual(self.b.capture('model', 'crate')[2], self.a.capture('model', 'crate')[2])

    def test_a_target_made_again_between_the_imports_plan_and_its_write_is_a_fresh_review(self):
        import io
        from unittest import mock
        import asset_writes
        from projects import ProjectError
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        data = asset_bundles.of_model(self.a, 'crate')[0]
        self.b.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Reviewed', asset_id='crate', file_name='r.glb')
        token = asset_writes.receive(self.b, io.BytesIO(data), len(data), 'crate.zip', most=asset_exchange.IMPORT_BYTES)['upload']
        seen = asset_exchange.seen_of(asset_exchange.plan(asset_bundles.read(asset_writes._staged(self.b, token)[0]), self.b))
        real = asset_exchange.resolve

        def meanwhile(*args, **kwargs):
            out = real(*args, **kwargs)
            # (after this import's own plan and before its write: the crate deleted and another made at revision 1)
            self.b.delete('model', 'crate')
            self.b.import_model(sf.box_model(size=(5.0, 1.0, 1.0)), name='Another', asset_id='crate', file_name='a.glb')
            return out
        with mock.patch('editor_log.write'), mock.patch.object(asset_exchange, 'resolve', meanwhile):
            with self.assertRaises(ProjectError) as caught:
                asset_exchange.import_bundle(self.b, None, None, token, {'choices': {'model/crate': 'replace'}, 'seen': seen})
        self.assertEqual((caught.exception.status, caught.exception.extra.get('code')), (409, 'changed'))
        self.assertEqual(caught.exception.extra['plan']['models'][0]['here']['digest'], self.b.capture('model', 'crate')[2])
        self.assertEqual(self.b.load('model', 'crate')['name'], 'Another')


if __name__ == '__main__':
    unittest.main()
