"""What `mapmaker check project` says of assets a workspace lacks (the asset library plan, section 5 "Missing assets";
stage M5): a project placing a model the workspace lacks, a model that breaks leaving a wreck it lacks, a model whose
slot is bound to a material from pictures it lacks (deleted since), and a made wall whose face names one, each warned
with what the Build does instead and what brings it back, nothing failing the check; and once the assets are in the
workspace under their ids, the same document checks with none of those warnings. Every model and material is made by
the test; the user's own assets are never read."""
import copy
import unittest

import spine_fixtures as sf
import mapmaking_fixtures  # noqa: F401  (puts tools/ and the suite's folders on the path)
from mapmaking_fixtures import box_model
import command_results
import game_scene
from map_doc import Doc
import material_page
import project_checks

from test_placed_models import base, store_with_models

import shared_fixtures

BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
CODES = {'model-missing', 'model-wreck-missing', 'model-slot-material-missing', 'custom-material-missing'}


def bare(record):
    return {k: v for k, v in record.items() if k != 'files'}


class MissingAssets(unittest.TestCase):
    def setUp(self):
        self.assets = store_with_models(self, 'cart', 'kiosk')
        store = self.store = self.assets.store
        cart = store.load('model', 'cart')
        store.save('model', 'cart', dict(bare(cart), breaks=dict(hitPoints=60, wreck=dict(asset='cart-wreck', revision=1))),
                   expected=1)
        shared_fixtures.save_material(store, 'blue-tile', 'Blue tile', surface='tile')
        kiosk = store.load('model', 'kiosk')
        store.save('model', 'kiosk', dict(bare(kiosk), slots=[dict(s, material=dict(asset='blue-tile', revision=1))
                                                               for s in kiosk['slots']]), expected=1)
        store.delete('material', 'blue-tile')
        self.scene = game_scene.Scene(sf.scene_data())
        sources = sf.kept_sources()
        # (a wall look by its donor's mesh, as the catalogue measures it: its zones' slots known before a Build)
        kept = sources.kept['sources']
        kept['look:wall:%s' % BAR_B] = dict(kept['look:wall:Warehouse Brick'], name='look:wall:%s' % BAR_B, mesh=BAR_B)
        d = Doc(base(), self.scene, sources, assets=self.assets)
        cart = d.model('cart', d.x(4), d.y(6), d.z(0), tag='cart')
        d.model('kiosk', d.x(10), d.y(6), d.z(0), tag='kiosk')
        d.wall(sources.get('look:wall:%s' % BAR_B), d.x(2), d.y(12), d.z(0), 0, 288, tag='limewash wall',
               materials={'A': {'asset': 'limewash', 'revision': 1}})
        document = d.document()
        lamp = copy.deepcopy(next(r for r in document['added'] if r['actor'] == cart))
        lamp.update(actor=lamp['actor'] + '_lamp', id='6c0a3f52-0000-4b8e-9d55-2f3c1e7a0b99', location=[d.x(16), d.y(6), d.z(0)])
        lamp['generated']['model']['asset'] = 'lamp'
        document['added'].append(lamp)
        self.document = document
        self.tags = d.tags

    def checked(self):
        result = command_results.Result('check project', 'yard')
        assets = type(self.assets)(self.assets.root, self.assets.cache)
        data = dict(sf.scene_data(), lights=[], lightMetadata=dict(version=1, areaMatcher=1))
        project_checks.check_document(result, self.document, game_scene.Scene(data), tags=self.tags, assets=assets,
                                      key='yard', materials=project_checks.no_materials,
                                      custom=material_page.Live(self.store))
        self.assertFalse([f for f in result.findings if f['code'] == 'part-failed'], result.findings)
        # (each a warning: none fails the check)
        self.assertEqual({f['level'] for f in result.findings if f['code'] in CODES} - {'warning'}, set())
        return result

    def test_each_missing_asset_is_warned_and_none_once_they_are_back(self):
        result = self.checked()
        found = {f['code']: f for f in result.findings if f['code'] in CODES}
        self.assertEqual(set(found), CODES)
        self.assertIn('lamp', found['model-missing']['message'])
        self.assertIn('cart-wreck', found['model-wreck-missing']['message'])
        slot = found['model-slot-material-missing']
        self.assertIn('blue-tile', slot['message'])
        self.assertIn("its file's own material", slot['message'])
        self.assertIn('mapmaker asset set kiosk --material', slot['next'])
        self.assertIn('limewash', found['custom-material-missing']['message'])
        self.assertEqual(result.data['coverage']['models']['slotMaterialsMissing'], 1)
        # back under their ids: an import, a restore, a new material; the document is the same
        self.store.import_model(box_model(size=(1.0, 3.0, 1.0)), name='Lamp', asset_id='lamp', file_name='lamp.glb')
        self.store.import_model(box_model(size=(2.0, 0.25, 4.0)), name='Cart wreck', asset_id='cart-wreck', file_name='w.glb')
        (entry,) = [d['entry'] for d in self.store.deleted('material') if d['id'] == 'blue-tile']
        self.store.restore('material', entry)
        shared_fixtures.save_material(self.store, 'limewash', 'Limewash', surface='plaster')
        result = self.checked()
        self.assertFalse([f for f in result.findings if f['code'] in CODES], result.findings)
        self.assertEqual(result.data['coverage']['models']['slotMaterialsMissing'], 0)


if __name__ == '__main__':
    unittest.main()
