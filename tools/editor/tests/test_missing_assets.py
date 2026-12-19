"""What an asset the library lacks does (the asset library plan, section 5 "Missing assets"; stage M5): a project and a
prefab naming a model, a material from pictures (on a made wall's face and on a model's slot) and a wreck that the
library lacks open and save keeping every reference as it was; the page draws each by what the server says of it (a
model's 404 with code missing, its marker; a zone left to its look; a wreck that can't be read, its tiles freed); the
Build leaves each out, or builds the piece without it, and says so with the remedy; and when the assets arrive under
their ids, the same document builds them, with no edit to it, and the build made before is stale, naming each one
that came back. The models and materials are made by the test."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_page  # noqa: E402
import asset_pins  # noqa: E402
import compiler  # noqa: E402
import material_page  # noqa: E402
import prefabs  # noqa: E402
import zone_edits  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from prefabs import PrefabStore  # noqa: E402
from projects import ProjectError, ProjectStore  # noqa: E402

PREFAB = '0f8b2c4e-1d2a-4b6c-8e9f-123456789abc'
WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                  tall='repeat', openings=[], seed=2,
                                                  sides=dict(A=dict(surface=dict(material=dict(asset='limewash', revision=1))))))


def bare(record):
    return {k: v for k, v in record.items() if k != 'files'}


def generated_of(records):
    return [copy.deepcopy(r['generated']) for r in records]


class Missing(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='missing-assets-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.store = AssetStore(self.root / 'assets')
        self.cache = self.root / 'cache'
        # (a cart that breaks leaving a wreck the library lacks, saved, said and let through; and a kiosk whose slot is
        # bound to a material the library held, deleted since)
        self.store.import_model(sf.box_model(size=(2.0, 1.0, 2.0)), name='Cart', asset_id='cart', file_name='cart.glb')
        cart = self.store.load('model', 'cart')
        self.store.save('model', 'cart', dict(bare(cart), breaks=dict(hitPoints=60, wreck=dict(asset='cart-wreck', revision=1))),
                        expected=1)
        self.store.import_model(sf.box_model(size=(1.0, 2.0, 1.0)), name='Kiosk', asset_id='kiosk', file_name='kiosk.glb')
        kiosk = self.store.load('model', 'kiosk')
        sf.save_material(self.store, 'blue-tile', 'Blue tile', colour=(40, 70, 160), surface='tile')
        self.store.save('model', 'kiosk', dict(bare(kiosk), slots=[dict(s, material=dict(asset='blue-tile', revision=1))
                                                                   for s in kiosk['slots']]), expected=1)
        self.store.delete('material', 'blue-tile')
        self.added = [sf.placed_model('Lamp_copy1', 'lamp'), sf.placed_model('Cart_copy2', 'cart', revision=2),
                      sf.placed_model('Kiosk_copy3', 'kiosk', revision=2), sf.made_piece(WALL, 'Wall_copy4', at=(0.0, 600.0, 0.0))]
        self.document = sf.compile_document(self.added)

    def prefab_document(self):
        pieces = []
        for rec in self.document['added']:
            piece = {k: v for k, v in rec.items() if k != 'id'}
            piece.update(prefab=None, partner=None)
            pieces.append(piece)
        return dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=PREFAB, name='Yard',
                    floor=dict(tiles=[8, 8]), pieces=pieces, groups=[], buildings=[], donors=[], mission=None)

    def compile(self, document, tag):
        pins = asset_pins.capture(self.store, document, self.root / ('pins-' + tag))
        spec, report = compiler.compile_project(document, sf.compile_scene(), assets=pins)
        self.assertTrue(report['ok'], report['errors'])
        return spec, report, pins

    def restore(self):
        """The assets the documents name brought in under their ids (as an import of another library's bundle would),
        and the deleted material restored."""
        self.store.import_model(sf.box_model(size=(1.0, 3.0, 1.0)), name='Lamp', asset_id='lamp', file_name='lamp.glb')
        self.store.import_model(sf.box_model(size=(2.0, 0.25, 2.0)), name='Cart wreck', asset_id='cart-wreck',
                                file_name='cart.glb')
        sf.save_material(self.store, 'limewash', 'Limewash', surface='plaster')
        (entry,) = [d['entry'] for d in self.store.deleted('material') if d['id'] == 'blue-tile']
        self.store.restore('material', entry)

    def test_a_project_and_a_prefab_open_and_save_keeping_their_references(self):
        projects_store = ProjectStore(self.root / 'projects')
        doc = dict(self.document, revision=0)
        projects_store.save(doc['id'], doc, 0)
        before = (self.root / 'projects').glob('*.json')
        saved = projects_store.load(doc['id'])
        self.assertEqual(generated_of(saved['added']), generated_of(self.document['added']))
        # (saved again as the page saves it: the same references, the next revision)
        projects_store.save(doc['id'], dict(saved), saved['revision'])
        again = projects_store.load(doc['id'])
        self.assertEqual((again['revision'], generated_of(again['added'])), (2, generated_of(self.document['added'])))
        self.assertTrue(list(before))
        prefab_store = PrefabStore(self.root / 'prefabs')
        prefab_store.save(PREFAB, self.prefab_document(), 0)
        opened = prefab_store.load(PREFAB)
        self.assertEqual(generated_of(opened['pieces']), generated_of(self.document['added']))
        prefab_store.save(PREFAB, opened, opened['revision'])
        self.assertEqual(generated_of(prefab_store.load(PREFAB)['pieces']), generated_of(self.document['added']))

    def test_the_page_is_told_what_is_missing_to_draw_it_so(self):
        # (a model: its 404, code missing, which the page draws as a marker, model_wiring.js and made_models.js)
        with self.assertRaises(ProjectError) as caught:
            asset_page.model(self.store, self.cache, 'lamp')
        self.assertEqual((caught.exception.status, caught.exception.extra['code'], caught.exception.extra['deleted']),
                         (404, 'missing', None))
        # (a wreck that can't be read: the Wreck view says it, its tiles freed)
        wreck = asset_page.tiles(self.store, self.cache, 'cart', turn=0, wreck=True)
        self.assertEqual((wreck['missing'], wreck['none'], wreck['wreck']), (True, True, 'cart-wreck'))
        self.assertIn('leaves nothing', wreck['words'])
        # (a slot bound to a missing material: drawn in its file's own, said in the record's approximation)
        record = asset_page.model(self.store, self.cache, 'kiosk')
        self.assertEqual(record['slots'][0]['bound'], 'blue-tile')
        self.assertIn('blue-tile', record['approximation'])
        # (a zone naming a missing material: left to its look in the page's answer, as the Build leaves it)
        answer = zone_edits.page_answer(WALL, lambda: None, material_page.Live(self.store))
        rows = {r['zone']: r for r in answer['rows']}
        self.assertNotEqual(rows['A.surface']['status'], 'named')
        self.assertFalse([s for s in answer['slots'] if s.get('asset')])

    def test_the_build_leaves_each_out_with_its_reason_and_mends_when_they_arrive(self):
        for name, document in (('project', self.document), ('prefab', sf.compile_document(pieces=self.prefab_document()['pieces']))):
            with self.subTest(name):
                spec, report, pins = self.compile(document, name + '-before')
                # (the model the library lacks left out, with the remedy; the project keeps it)
                self.assertEqual([r['code'] for r in report['leftOut']], ['model-missing'])
                self.assertIn('Lamp_copy1', report['leftOut'][0]['message'])
                self.assertIn('lamp', report['leftOut'][0]['message'])
                self.assertIn('restore it', report['leftOut'][0]['message'])
                warned = {w['code']: w['message'] for w in report['warnings']}
                # (the cart breaks leaving nothing, the kiosk's slot in its file's own, the wall's face its look's)
                self.assertIn('cart-wreck', warned['model-wreck-missing'])
                self.assertIn('blue-tile', warned['model-slot-material-missing'])
                self.assertIn('limewash', warned['custom-material-missing'])
                self.assertIn('restore it', warned['custom-material-missing'])
                rows = {(r['kind'], r['id']): r['state'] for r in report['assets']}
                self.assertEqual({k: rows[k] for k in (('model', 'lamp'), ('model', 'cart-wreck'), ('material', 'blue-tile'),
                                                        ('material', 'limewash'))},
                                 {('model', 'lamp'): 'missing', ('model', 'cart-wreck'): 'missing',
                                  ('material', 'blue-tile'): 'missing', ('material', 'limewash'): 'missing'})
                out = sf.built_offline(spec, pins, self.cache)
                self.assertEqual(sorted(out['meshes']), ['Cart_copy2', 'Kiosk_copy3', 'Wall_copy4'])
                self.assertFalse([n for n in out['mips'] if n.startswith('XMW_M_')])
                manifest = dict(assets=pins.table())
                self.assertEqual(asset_pins.build_changes(manifest, self.store.root, None), [])
        # the assets arrive under their ids: the same documents build them, nothing of them edited
        self.restore()
        for name, document in (('project', self.document), ('prefab', sf.compile_document(pieces=self.prefab_document()['pieces']))):
            with self.subTest(name + ' mended'):
                was = json.dumps(document, sort_keys=True)
                old = asset_pins.Pins(self.root / ('pins-%s-before' % name))
                found = asset_pins.build_changes(dict(assets=old.table()), self.store.root, None)
                self.assertEqual(sorted((f['kind'], f['id']) for f in found),
                                 [('material', 'blue-tile'), ('material', 'limewash'), ('model', 'cart-wreck'), ('model', 'lamp')])
                self.assertTrue(all('in the library again' in f['words'] for f in found), found)
                spec, report, pins = self.compile(document, name + '-after')
                self.assertEqual(report['leftOut'], [])
                self.assertFalse({w['code'] for w in report['warnings']} & {'model-wreck-missing', 'model-slot-material-missing',
                                                                            'custom-material-missing'})
                _, native = compiler.native_split(spec)
                copies = {c['label']: c for c in native['copies'] if c.get('generated')}
                self.assertEqual(copies['Cart_copy2']['generated']['build']['breaks']['wreck']['asset'], 'cart-wreck')
                self.assertEqual(copies['Kiosk_copy3']['generated']['build']['slots'][0]['material']['asset'], 'blue-tile')
                self.assertIn('limewash', [r['material'].get('asset') for r in copies['Wall_copy4']['materialSlots']])
                out = sf.built_offline(spec, pins, self.cache)
                self.assertEqual(sorted(out['meshes']), ['Cart_copy2', 'Kiosk_copy3', 'Lamp_copy1', 'Wall_copy4'])
                self.assertEqual(sorted({n[:13] for n in out['mips'] if n.startswith('XMW_M_')}), ['XMW_M_blue_ti', 'XMW_M_limewas'])
                self.assertEqual(json.dumps(document, sort_keys=True), was)
                self.assertEqual(asset_pins.build_changes(dict(assets=pins.table()), self.store.root, None), [])
        # (the page draws them now)
        self.assertEqual(asset_page.model(self.store, self.cache, 'lamp')['id'], 'lamp')
        self.assertFalse(asset_page.tiles(self.store, self.cache, 'cart', turn=0, wreck=True).get('missing'))


if __name__ == '__main__':
    unittest.main()
