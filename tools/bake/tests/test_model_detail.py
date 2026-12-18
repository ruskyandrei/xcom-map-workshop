"""A model's levels of detail (model_detail.py, asset_model.detail_of; the asset library plan, 6.1): node names with a
level's suffix grouped with their triangles, the finest built by an import and recorded, another level chosen, the
nodes of no level kept at every level, a level the file lacks refused, helpers of a level not built left out, and
nothing left out unsaid. Every model is made in code."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
from fixtures import parts_model  # noqa: E402
import asset_model  # noqa: E402
import model_detail  # noqa: E402
import model_file  # noqa: E402


def levels_model(helpers=()):
    """A crate at three levels (12 triangles each: boxes) and a sign of no level beside it."""
    return parts_model([('Crate_LOD0', (1, 1, 1), (0, 0, 0)), ('Crate_LOD1', (1, 1, 1), (0, 0, 0)),
                        ('Crate.lod2', (1, 1, 1), (0, 0, 0)), ('Sign', (0.5, 0.5, 0.1), (2, 0, 0))], helpers)


class Levels(unittest.TestCase):
    def test_names_with_a_levels_suffix(self):
        for name, want in (('Crate_LOD0', ('Crate', 0)), ('crate.lod1', ('crate', 1)), ('SM_Rock_LOD12', ('SM_Rock', 12)),
                           ('TreeLOD2', ('Tree', 2)), ('Crate_LOD1.001', ('Crate', 1)), ('Floodlight', None),
                           ('LOD1', None), ('Pod_1', None)):
            self.assertEqual(model_detail.level_of(name), want, name)

    def test_the_groups_and_their_triangles(self):
        g = model_detail.groups(model_file.read(levels_model()))
        self.assertEqual([(r['level'], r['parts'], r['triangles']) for r in g['levels']],
                         [(0, ['Crate_LOD0'], 12), (1, ['Crate_LOD1'], 12), (2, ['Crate.lod2'], 12)])
        self.assertEqual((g['other'], g['finest']), (dict(parts=['Sign'], triangles=12), 0))
        # (one level named, or none: no groups, nothing left out)
        self.assertIsNone(model_detail.groups(model_file.read(parts_model([('Crate_LOD0', (1, 1, 1), (0, 0, 0))]))))

    def test_the_chosen_level_is_built_with_the_parts_of_no_level_and_the_rest_said(self):
        data = levels_model()
        geo = asset_model.geometry(dict(size=1, pivot=[0, 0, 0], detail=dict(level=1), collision=dict(mode='hulls')), data)
        self.assertEqual(geo['triangles'], 24)
        self.assertEqual(geo['drawn'], ['Crate_LOD1', 'Sign'])
        self.assertEqual([p['part'] for p in geo['collision']['pieces']], ['Crate_LOD1', 'Sign'])
        note = next(n for n in geo['notes'] if n['code'] == 'detail-level')
        self.assertIn('level 1 is built with the 1 part of no level', note['message'])
        self.assertIn('(24 triangles) left out', note['message'])
        every = asset_model.geometry(dict(size=1, pivot=[0, 0, 0], collision=dict(mode='none')), data)
        self.assertEqual(every['triangles'], 48)
        self.assertIn('detail-all', [n['code'] for n in every['notes']])
        with self.assertRaises(model_file.ModelError) as refused:
            asset_model.geometry(dict(size=1, pivot=[0, 0, 0], detail=dict(level=3), collision=dict(mode='none')), data)
        self.assertEqual(refused.exception.code, 'detail-level')

    def test_a_levels_helper_is_left_out_with_its_level(self):
        data = levels_model([('UBX_Crate_LOD0_01', (1, 1, 1), (0, 0, 0)), ('UBX_Crate_LOD1_01', (1, 2, 1), (0, 0, 0))])
        geo = asset_model.geometry(dict(size=1, pivot=[0, 0, 0], detail=dict(level=0), collision=dict(mode='given')), data)
        self.assertEqual(len(geo['collision']['pieces']), 1)
        self.assertEqual(geo['collision']['pieces'][0]['hi'][2], 64.0)
        self.assertIn('collision-helper-skipped', [n['code'] for n in geo['collision']['notes']])


class Store(unittest.TestCase):
    def test_an_import_builds_the_finest_and_a_level_the_file_lacks_is_refused(self):
        from asset_store import AssetStore
        from projects import ProjectError
        with tempfile.TemporaryDirectory() as tmp:
            store = AssetStore(Path(tmp) / 'assets')
            answer = store.import_model(levels_model(), name='Crate', asset_id='crate', file_name='crate.glb')
            record = store.load('model', 'crate')
            self.assertEqual(record['detail'], dict(level=0))
            self.assertEqual([r['level'] for r in answer['facts']['detail']['levels']], [0, 1, 2])
            store.save('model', 'crate', dict(record, detail=dict(level=2)), expected=1)
            with self.assertRaises(ProjectError) as refused:
                store.save('model', 'crate', dict(record, detail=dict(level=5)), expected=2)
            self.assertEqual(refused.exception.extra['code'], 'detail-level')
            with self.assertRaises(ProjectError):
                store.save('model', 'crate', dict(record, detail=dict(level=-1)), expected=2)
            plain = store.import_model(parts_model([('Box', (1, 1, 1), (0, 0, 0))]), name='Box', asset_id='box',
                                       file_name='box.glb')
            self.assertNotIn('detail', store.load('model', 'box'))
            self.assertIsNone(plain['facts']['detail'])


if __name__ == '__main__':
    unittest.main()
