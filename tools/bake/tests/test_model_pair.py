"""A wreck in the same file (model_pair.py; the asset library plan's D26, stage B3): which top-level objects are the
wreck (a name ending _wreck or _destroyed, any case, Blender's .001 passed over), a collision helper going with the
half that draws what it names, no pair where either half would be empty, and each half a self-contained .glb the one
checked reader takes, holding only its own objects, materials and pictures, in the file's frame."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import model_file  # noqa: E402
import model_pair  # noqa: E402
import shared_fixtures as sf  # noqa: E402


class Names(unittest.TestCase):
    def test_a_wreck_is_named_so_in_any_case_and_a_copy_counts(self):
        for name in ('Crate_wreck', 'crate_WRECK', 'Car_Destroyed', 'car_destroyed.001', 'Crate_wreck '):
            self.assertTrue(model_pair.is_wreck_name(name), name)
        for name in ('Crate', 'wreck', '_wreck', 'Crate_wrecked', 'Crate-wreck', 'Wreck_crate', 'UCX_Crate_wreck_01', None, 3):
            self.assertFalse(model_pair.is_wreck_name(name), name)


class Halves(unittest.TestCase):
    def test_a_file_with_a_wreck_beside_its_model_is_a_pair(self):
        found = model_pair.halves(sf.pair_model())
        self.assertEqual([r['name'] for r in found['whole']], ['Crate'])
        self.assertEqual([r['name'] for r in found['wreck']], ['Crate_wreck'])

    def test_a_destroyed_object_counts_and_a_helper_goes_with_what_it_names(self):
        found = model_pair.halves(sf.pair_model(name='Van', wreck='van_DESTROYED', helper=True))
        self.assertEqual([r['name'] for r in found['wreck']], ['van_DESTROYED', 'UCX_Stump_01'])
        self.assertEqual([r['name'] for r in found['whole']], ['Van'])

    def test_no_pair_without_a_wreck_or_without_anything_beside_it(self):
        self.assertIsNone(model_pair.halves(sf.pair_model(wreck=None)))
        self.assertIsNone(model_pair.halves(sf.box_model()))
        self.assertIsNone(model_pair.split(sf.box_model()))
        # (a file of nothing but a wreck is one model, as any file is)
        alone = sf.Glb()
        pos, nrm, uv, idx = sf.box_arrays()
        alone.scene([alone.node(alone.mesh(pos, idx, nrm, uv), name='Crate_wreck')])
        self.assertIsNone(model_pair.halves(alone.data()))

    def test_a_wreck_named_below_the_top_level_is_part_of_the_whole(self):
        g = sf.Glb()
        pos, nrm, uv, idx = sf.box_arrays()
        inner = g.node(g.mesh(pos, idx, nrm, uv), name='Crate_wreck')
        g.scene([g.node(g.mesh(pos, idx, nrm, uv), name='Crate', children=[inner])])
        self.assertIsNone(model_pair.halves(g.data()))

    def test_a_file_the_reader_refuses_is_refused_here_too(self):
        with self.assertRaises(model_file.ModelError):
            model_pair.halves(b'not a glb')


class Split(unittest.TestCase):
    def test_each_half_is_a_whole_glb_of_its_own_objects_in_the_files_frame(self):
        data = sf.pair_model(size=(2.0, 1.0, 2.0), wreck_at=(0.5, 0.0, -0.25), helper=True)
        both = model_file.read(data)
        out = model_pair.split(data)
        self.assertEqual(out['objects'], dict(whole=['Crate'], wreck=['Crate_wreck', 'UCX_Stump_01']))
        whole, wreck = model_file.read(out['whole']), model_file.read(out['wreck'])
        self.assertEqual(whole['parts'], ['Crate'])
        self.assertEqual(wreck['parts'], ['Slab', 'Stump'])
        self.assertEqual(len(whole['positions']) + len(wreck['positions']), len(both['positions']))
        # (the corners where the file has them: each half's triangles are the whole file's own)
        part = [both['parts'][k] for k in both['part']]
        mine = both['positions'][[p == 'Crate' for p in part]]
        self.assertTrue((abs(whole['positions'] - mine) < 1e-6).all())
        theirs = both['positions'][[p != 'Crate' for p in part]]
        self.assertTrue((abs(wreck['positions'] - theirs) < 1e-6).all())
        # (its own material and picture alone, and the helper that names its stump)
        self.assertEqual([m['name'] for m in whole['materials']], ['Paint'])
        self.assertEqual([m['name'] for m in wreck['materials']], ['Burnt'])
        self.assertEqual(len(whole['images']), 1)
        self.assertEqual(len(wreck['images']), 1)
        self.assertEqual([h['name'] for h in wreck['helpers']], ['UCX_Stump_01'])
        self.assertTrue(wreck['helpers'][0]['matched'])
        self.assertEqual(whole['helpers'], [])
        model_file.verify_pictures(whole)
        model_file.verify_pictures(wreck)

    def test_a_half_the_reader_refuses_says_which(self):
        g = sf.Glb()
        pos, nrm, uv, idx = sf.box_arrays()
        g.scene([g.node(g.mesh(pos, idx, nrm, uv), name='Crate'),
                 g.node(g.mesh([(0, 0, 0)] * 3, None), name='Crate_wreck')])      # (a wreck of no area)
        with self.assertRaises(model_file.ModelError) as caught:
            model_pair.split(g.data())
        self.assertIn('its wreck (Crate_wreck)', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
