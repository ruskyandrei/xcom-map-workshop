"""The compiler and materials made from the user's pictures (custom_zones.py, zone_edits.py and model_edits.bound_slots;
the asset library plan, 8.3; stage L4a): a zone naming one goes on its look's slots as a game material does, each row
naming the asset at the build's captured revision and digest on PROP_Objects by the recipe with its surface's physical
material and no destroyed entry; its default mapping its repeat, fitted once across where it repeats along only; a
zone's own mapping wins; one the build did not capture is left to the look with the remedy; a model's slot bound to
one is planned from it; and a project that names none compiles as before."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_pins  # noqa: E402
import compiler  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from editor_fixtures import document, made, refused, scene, warned  # noqa: E402
from test_compiler_zones import BLOCK, SLAB, native_made, table, wall, zone, BRICK  # noqa: E402


def mine(aid, revision=1, mapping=None):
    return dict(material=dict(asset=aid, revision=revision), **({'mapping': mapping} if mapping else {}))


class Pictured(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='pictured-compile-'))
        self.store = AssetStore(self.root / 'assets')
        self.limewash = sf.save_material(self.store, 'limewash', 'Limewash', surface='plaster', repeat=[256, 256])
        self.dado = sf.save_material(self.store, 'dado', 'Blue dado', colour=(40, 70, 160), repeat=[128, 64],
                                     mapping='along', surface='tile')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def compile(self, added, store=True):
        doc = document((), added, schemaVersion=24)
        pins = asset_pins.capture(self.store if store else None, doc, self.root / ('pins-%d' % len(list(self.root.iterdir()))))
        return compiler.compile_project(doc, scene(), materials=table(), assets=pins)

    def test_a_face_names_a_material_from_pictures_on_its_slots(self):
        spec, report = self.compile([made(wall(sides=dict(A=dict(surface=mine('limewash'), band=mine('dado')))))])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        digest = asset_pins.Pins(self.root / 'pins-1').material('limewash')['digest']
        lime = dict(asset='limewash', revision=1, digest=digest, use='wall', base='PROP_Objects', route='recipe',
                    phys='PhysicalMaterials.PM_Masonry')
        by_slot = {r['slot']: r for r in c['materialSlots']}
        self.assertEqual(by_slot[1], dict(slot=1, material=lime, destroyed=None))
        self.assertEqual(by_slot[0]['material']['asset'], 'dado')
        self.assertIsNone(by_slot[0]['destroyed'])
        # (each zone mapped by the material's own: the limewash tiles 256 by 256, the dado runs along and fits once up)
        maps = {tuple(m['slots']): m['surface'] for m in c['generated']['wall']['slotMapping']}
        self.assertEqual(maps[(1,)], dict(mode='size', u=256.0, v=256.0, world=True))
        self.assertEqual(maps[(0,)], dict(mode='size', u=128.0, v=64.0, world=True, modeV='fit'))
        rows = {r['zone']: r for r in report['namedMaterials']}
        self.assertEqual(rows['A.surface']['status'], 'named')
        self.assertEqual(rows['A.surface']['label'], 'Limewash (limewash)')
        self.assertEqual(rows['A.band']['mapping'], 'material')
        self.assertIn('Blue dado (dado)', next(n['message'] for n in report['notes'] if n['code'] == 'named-material'))
        # (the capture's rows say what the build took)
        assets = {(r['kind'], r['id']): r for r in report.get('assets') or []}
        self.assertEqual(assets[('material', 'limewash')]['state'], 'ok')

    def test_a_zones_own_mapping_wins_and_a_slab_and_a_ground_take_theirs(self):
        own = dict(mode='size', u=96.0, v=96.0)
        spec, report = self.compile([made(wall(sides=dict(A=dict(surface=mine('limewash', mapping=own)))))])
        (c,) = native_made(spec)
        self.assertIn(own, [m['surface'] for m in c['generated']['wall']['slotMapping']])
        spec, report = self.compile([made(dict(SLAB, slab=dict(SLAB['slab'], materials=dict(top=mine('limewash')))),
                                          serial=2, at=(0, 1212, 0)),
                                     made(dict(BLOCK, ground=dict(BLOCK['ground'], materials=dict(top=mine('dado')))),
                                          name='XComLevelActor_1', serial=3, at=(0, 2400, 0))])
        self.assertTrue(report['ok'], refused(report))
        slab, block = native_made(spec)
        self.assertEqual(slab['materialSlots'][0]['material']['use'], 'floor')
        self.assertIsNone(slab['materialSlots'][0]['destroyed'])
        self.assertEqual(slab['generated']['slab']['mapping']['surfaces']['top'], dict(mode='size', u=256.0, v=256.0, world=True))
        self.assertEqual(block['materialSlots'][0]['material']['use'], 'ground')
        self.assertNotIn('destroyed', block['materialSlots'][0])
        self.assertEqual(block['generated']['ground']['mapping']['surfaces']['sides'],
                         dict(mode='size', u=128.0, v=64.0, world=True, modeV='fit'))

    def test_one_not_captured_is_left_to_the_look_with_the_remedy_and_a_newer_revision_noted(self):
        spec, report = self.compile([made(wall(sides=dict(A=dict(surface=mine('gone')))))])
        self.assertTrue(report['ok'], refused(report))
        self.assertNotIn('materialSlots', native_made(spec)[0])
        words = next(w['message'] for w in report['warnings'] if w['code'] == 'custom-material-missing')
        self.assertIn('not in the asset library', words)
        self.assertIn('restore it', words)
        # (a record naming revision 1 of one saved again since: the build takes the store's, and says so)
        record = self.store.load('material', 'limewash')
        self.store.save('material', 'limewash', dict(record, values=dict(shine=0.4)), expected=1)
        spec, report = self.compile([made(wall(sides=dict(A=dict(surface=mine('limewash')))))])
        self.assertEqual(native_made(spec)[0]['materialSlots'][0]['material']['revision'], 2)
        self.assertIn('custom-material-revision', [n['code'] for n in report['notes']])

    def test_game_and_pictured_zones_together(self):
        spec, report = self.compile([made(wall(sides=dict(A=dict(surface=mine('limewash')), B=dict(surface=zone(BRICK)))))])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        kinds = sorted('asset' in r['material'] for r in c['materialSlots'])
        self.assertEqual(kinds, [False, False, True, True])
        self.assertNotIn('custom-material-missing', warned(report))

    def test_a_project_naming_none_compiles_as_before(self):
        added = [made(wall(sides=dict(A=dict(surface=zone(BRICK)))))]
        a = compiler.compile_project(document((), added, schemaVersion=24), scene(), materials=table())
        b = self.compile(added)
        self.assertEqual(a[0], b[0])


if __name__ == '__main__':
    unittest.main()
