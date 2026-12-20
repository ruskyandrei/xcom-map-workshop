"""What a bundle's Replace changes beyond the bundle (asset_exchange.uses_of, the plan's `uses`; the asset library plan,
5; the branch review's KB-180): the saved prefabs and projects (maps) that use a model or a material from pictures,
counted through every way a placement uses it, so the notice "nothing saved places it" is only said when it is so: a
model placed, or left as another placed model's wreck; a material named by a made piece's zone, bound to a placed
model's slot, or to the slot of a placed model's wreck. Every model, picture, prefab and project is made by the test."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_bundles  # noqa: E402
import asset_exchange  # noqa: E402
from projects import ProjectStore  # noqa: E402
from test_asset_exchange import PL, PREFAB, Exchange, bare, ground_piece, prefab_doc  # noqa: E402
from viewer_fixtures import ID, document  # noqa: E402


def bind(store, aid, material):
    record = store.load('model', aid)
    slots = [dict(s, material=dict(asset=material, revision=1)) for s in record['slots']]
    return store.save('model', aid, dict(bare(record), slots=slots), expected=record['revision'])


def breaking(store, aid, wreck):
    record = store.load('model', aid)
    return store.save('model', aid, dict(bare(record), breaks=dict(hitPoints=20, wreck=dict(asset=wreck, revision=1))),
                      expected=record['revision'])


class ReplaceUses(Exchange):
    def setUp(self):
        super().setUp()
        self.projects = ProjectStore(self.temp / 'b' / 'projects')

    def placed(self, aid, n=1):
        """A project on the Bar placing the model `aid` `n` times, saved in B's projects."""
        added = [dict(prefab_doc(asset=aid)['pieces'][0], id='00000000-0000-4000-8000-%012d' % k,
                      actor=PL + 'Placed_copy%d' % k) for k in range(n)]
        self.projects.save(ID, document(ID, name='Market', added=added), 0)

    def judged(self, data):
        return asset_exchange.plan(asset_bundles.read(self.bundle(data)), self.b, self.pb, self.projects)

    def row(self, judged, key):
        (row,) = [r for r in judged['models'] + judged['materials'] if r['key'] == key]
        return row

    def test_a_material_bound_to_placed_models_slots_is_used_by_the_maps_and_prefabs_placing_them(self):
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        data = asset_bundles.of_material(self.a, 'sand')[0]
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))
        self.b.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        bind(self.b, 'crate', 'sand')
        self.pb.save(PREFAB, prefab_doc(asset='crate', revision=2), 0)      # (places the crate; no zone names sand)
        self.placed('crate', 2)
        uses = self.row(self.judged(data), 'material/sand')['uses']
        self.assertEqual(uses, dict(models=['crate'], prefabs=[dict(id=PREFAB, name='Yard', placements=1)],
                                    projects=[dict(id=ID, name='Market', placements=2)]))

    def test_a_material_bound_to_a_placed_models_wrecks_slot_is_used_too(self):
        sf.save_material(self.a, 'soot', colour=(200, 180, 120))
        data = asset_bundles.of_material(self.a, 'soot')[0]
        sf.save_material(self.b, 'soot', colour=(20, 20, 20))
        self.b.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Wreck', asset_id='crate-wreck', file_name='w.glb')
        bind(self.b, 'crate-wreck', 'soot')
        self.b.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        breaking(self.b, 'crate', 'crate-wreck')
        self.placed('crate')
        doc = prefab_doc(asset='crate', revision=2)
        doc['pieces'].append(ground_piece('soot'))              # (and a zone naming it, counted once with them)
        self.pb.save(PREFAB, doc, 0)
        uses = self.row(self.judged(data), 'material/soot')['uses']
        self.assertEqual(uses, dict(models=['crate', 'crate-wreck'], prefabs=[dict(id=PREFAB, name='Yard', placements=2)],
                                    projects=[dict(id=ID, name='Market', placements=1)]))
        # A slot on the intact model as well as on the wreck still counts just once in the open and saved maps.
        bind(self.b, 'crate', 'soot')
        self.assertEqual(self.row(self.judged(data), 'material/soot')['uses'], uses)

    def test_a_model_left_only_as_a_placed_models_wreck_is_used_by_its_maps_and_prefabs(self):
        self.a.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Wreck', asset_id='cart-wreck', file_name='w.glb')
        data = asset_bundles.of_model(self.a, 'cart-wreck')[0]
        self.b.import_model(sf.box_model(size=(2.0, 1.0, 0.5)), name='Mine', asset_id='cart-wreck', file_name='m.glb')
        self.b.import_model(sf.box_model(), name='Cart', asset_id='cart', file_name='cart.glb')
        breaking(self.b, 'cart', 'cart-wreck')
        self.pb.save(PREFAB, prefab_doc(asset='cart', revision=2), 0)
        self.placed('cart', 3)
        row = self.row(self.judged(data), 'model/cart-wreck')
        self.assertEqual(row['state'], 'conflict')
        self.assertEqual(row['uses'], dict(prefabs=[dict(id=PREFAB, name='Yard', placements=1)],
                                           projects=[dict(id=ID, name='Market', placements=3)]))

    def test_nothing_saved_using_it_is_said_only_when_so(self):
        sf.save_material(self.a, 'sand', colour=(200, 180, 120))
        data = asset_bundles.of_material(self.a, 'sand')[0]
        sf.save_material(self.b, 'sand', colour=(20, 20, 20))
        self.b.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        bind(self.b, 'crate', 'sand')                          # (bound, but placed nowhere)
        self.pb.save(PREFAB, prefab_doc(asset='other'), 0)
        self.assertEqual(self.row(self.judged(data), 'material/sand')['uses'], dict(models=['crate'], prefabs=[], projects=[]))


class SharedRule(unittest.TestCase):
    def test_the_placements_using_a_model_are_counted_as_the_page_counts_them(self):
        """break_cases.json `uses`: the rule the page's Import window counts what is open by (asset_breaks_rules.js
        usesOf, KB-195), held to the one saved work is counted by."""
        import json
        cases = json.loads((HERE / 'break_cases.json').read_text(encoding='utf-8'))['uses']
        through = asset_exchange.users_among(list(cases['counts']), 'model', cases['records'])
        for aid, want in cases['counts'].items():
            with self.subTest(aid):
                self.assertEqual(sum(1 for placed in cases['placed'] if placed in through[aid]), want)


if __name__ == '__main__':
    unittest.main()
