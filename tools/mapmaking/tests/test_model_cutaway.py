"""A placed model in a building floor's cutaway through the map maker (KB-170): a generator's model hides with the
floor it stands in where it collides, and `hides=True` asks for one that collides with nothing to hide too, as
`Prefab.model` asks for it; the record's hidesWithFloor reaches the copy the compiler makes for the Build. Every model
is made by the test and kept in a scratch folder; no game install is read."""
import shutil
import tempfile
import unittest
from pathlib import Path

import spine_fixtures as sf
from mapmaking_fixtures import box_model
import asset_store
import game_scene
import model_assets
from map_doc import Doc
import projects

ID = '0b7f4c2e-5a1d-4e8b-9c3f-7d2a6e1b4c90'


def base(project_id=ID):
    return dict(sf.project_document(project_id), revision=3, savedAt='2026-12-20T10:00:00Z',
                created='2026-12-20T09:00:00Z', file='Cutaway.json')


class Hides(unittest.TestCase):
    def setUp(self):
        root = Path(tempfile.mkdtemp(prefix='models-'))
        self.addCleanup(shutil.rmtree, root, True)
        store = asset_store.AssetStore(root / 'assets')
        store.import_model(box_model(), name='Rug', asset_id='rug', file_name='rug.glb')
        record = store.load('model', 'rug')
        store.save('model', 'rug', dict(record, collision=dict(mode='none')), expected=record['revision'])
        self.root = root
        self.assets = model_assets.Assets(root / 'assets', root / 'cache')
        self.doc = Doc(base(), game_scene.Scene(sf.scene_data()), sf.kept_sources(), assets=self.assets)

    def test_hides_asks_the_build_to_list_it_with_its_floor(self):
        import asset_pins
        import compiler
        d = self.doc
        listed = d.model('rug', d.x(4), d.y(6), d.z(0), hides=True, tag='rug')
        plain = d.model('rug', d.x(8), d.y(6), d.z(0), tag='rug')
        records = {r['actor']: r for r in d.added}
        self.assertIs(records[listed].get('hidesWithFloor'), True)
        self.assertNotIn('hidesWithFloor', records[plain])
        document = d.document()
        projects.validate(document, ID)
        pins = asset_pins.capture(self.assets.store, document, self.root / 'pins')
        data = sf.scene_data()
        objects = [dict(o, sourcePackage=sf.MAP, layer='base') for o in data['objects']]
        scene = dict(data, objects=objects, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[],
                     exporterVersion=62)
        spec, report = compiler.compile_project(document, scene, assets=pins)
        self.assertEqual(sorted(m['actor'] for m in report['models']),
                         sorted([game_scene.short(listed), game_scene.short(plain)]))
        _, native = compiler.native_split(spec)
        by_label = {c['label']: bool(c.get('hidesWithFloor')) for c in native['copies']}
        self.assertEqual(by_label, {game_scene.short(listed): True, game_scene.short(plain): False})

    def test_the_api_names_it(self):
        code, answer, _ = sf.run_main('api', 'model')
        self.assertEqual(code, 0)
        self.assertIn('hides=False', answer['summary'])


if __name__ == '__main__':
    unittest.main()
