"""The map maker's proof of a build (map_runs.prove; stage M5): a material made from pictures that a build captured,
changed in the workspace's assets since, makes the build's checks stale as a model does (`stale-assets`, naming it),
never as a game material from a changed map (`stale-materials`, which a changed holder map gives). Every model and
picture is made by the test; the user's own assets are never read."""
import hashlib
import json
import types

import mapmaking_fixtures as fx

import paths
paths.use('viewer')
import shared_fixtures as sf  # noqa: E402
import asset_pins  # noqa: E402
import asset_store  # noqa: E402
import map_runs  # noqa: E402
from command_results import CONFLICT, Stop  # noqa: E402


class Proof(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.store = asset_store.AssetStore(self.ws.settings()['assets'])
        self.store.import_model(sf.box_model(), name='Kiosk', asset_id='kiosk', file_name='kiosk.glb')
        sf.save_material(self.store, 'tile', 'Tile', surface='tile')
        r = self.store.load('model', 'kiosk')
        self.store.save('model', 'kiosk', dict({k: v for k, v in r.items() if k != 'files'},
                                               slots=[dict(s, material=dict(asset='tile', revision=1)) for s in r['slots']]),
                        expected=1)
        document = dict(added=[dict(actor='A_copy1', generated={'kind': 'model', 'version': 1,
                                                                'model': {'asset': 'kiosk', 'revision': 2}})])
        asset_pins.capture(self.store, document, self.home / 'pins')
        rows = json.loads((self.home / 'pins' / asset_pins.PINS).read_text(encoding='utf-8'))['rows']
        self.holder = self.game / 'XEW' / 'XComGame' / 'CookedPCConsole' / 'URB_Foo.upk'
        self.holder.write_bytes(b'URB_Foo, as cooked')
        named = dict(materials=[dict(path='URB_Foo.Materials.M_Brick', how='holder', package='URB_Foo',
                                     file=asset_pins.INSTALL + '\\XEW\\XComGame\\CookedPCConsole\\URB_Foo.upk',
                                     sha256=hashlib.sha256(self.holder.read_bytes()).hexdigest())])
        self.manifest = dict(project=dict(id='p', revision=1, sha256='a' * 64), source=dict(map='URB_Spine', sha256='b' * 64),
                             variant='Yard', attempt='1', quick=True, assets=dict(version=1, rows=rows), namedMaterials=named)
        self.run = types.SimpleNamespace(name='0001', map=types.SimpleNamespace(ws=self.ws, key='yard'), record=dict(build=dict(
            identity=map_runs.manifest_identity(self.manifest), files={'Yard.upk': 'c' * 64}, mode='quick', variant='Yard')))

    def prove(self):
        map_runs.prove(self.run, self.manifest, {'Yard.upk': 'c' * 64})

    def test_a_material_from_pictures_changed_is_a_stale_asset(self):
        self.prove()                                                            # (as built: proven)
        r = self.store.load('material', 'tile')
        self.store.save('material', 'tile', dict({k: v for k, v in r.items() if k != 'files'}, repeat=[64, 64]),
                        {n: self.store.read_file('material', 'tile', n, r) for n in r['files']}, expected=r['revision'])
        with self.assertRaises(Stop) as stale:
            self.prove()
        self.assertEqual((stale.exception.status, stale.exception.code), (CONFLICT, 'stale-assets'))
        self.assertIn('material tile changed since the build', stale.exception.message)
        self.assertNotIn('game materials', stale.exception.message)

    def test_a_game_materials_map_changed_is_stale_materials(self):
        self.holder.write_bytes(b'URB_Foo, patched')
        with self.assertRaises(Stop) as stale:
            self.prove()
        self.assertEqual(stale.exception.code, 'stale-materials')
        self.assertIn('URB_Foo.Materials.M_Brick', stale.exception.message)
