"""References to the user's assets and the game's materials, and the two scales (asset_refs.py; the asset library plan,
sections 3 and 7.1): each case of asset_ref_cases.json, which the page's twin (web/asset_refs.js) passes too
(shared_cases_test.mjs), and what the words of a refusal say."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import asset_refs  # noqa: E402

CASES = json.loads((HERE / 'asset_ref_cases.json').read_text(encoding='utf-8'))


def code(problem):
    return problem[0] if problem else None


class Cases(unittest.TestCase):
    def test_references(self):
        self.assertGreaterEqual(len(CASES['references']), 30)
        for c in CASES['references']:
            with self.subTest(c['case']):
                self.assertEqual(code(asset_refs.reference_problem(c['value'], c['field'])), c['problem'])

    def test_the_assets_size(self):
        for c in CASES['sizes']:
            with self.subTest(c['case']):
                self.assertEqual(code(asset_refs.size_problem(c['value'])), c['problem'])

    def test_a_placements_scale(self):
        for c in CASES['scales']:
            with self.subTest(c['case']):
                self.assertEqual(code(asset_refs.scale_problem(c['value'])), c['problem'])

    def test_both_sides_read_every_case_and_say_the_same_words(self):
        page = (HERE.parent / 'web' / 'asset_refs.js').read_text(encoding='utf-8')
        for problem in (asset_refs.reference_problem({'asset': 'Bad'}, 'model'),
                        asset_refs.reference_problem({'asset': 'x', 'revision': 0}),
                        asset_refs.scale_problem([1, 1])):
            self.assertIn(problem[1].split("'s")[-1][:30], page)
        with self.assertRaises(ValueError):
            asset_refs.reference_problem({'asset': 'x', 'revision': 1}, 'mesh')

    def test_a_models_request(self):
        """model_record_cases.json: the one check every side asks of a placed model's request (plan 7.1)."""
        cases = json.loads((HERE / 'model_record_cases.json').read_text(encoding='utf-8'))['cases']
        self.assertGreaterEqual(len(cases), 20)
        for c in cases:
            with self.subTest(c['name']):
                self.assertEqual(code(asset_refs.model_problem(c['generated'])), c['problem'])
        self.assertEqual(asset_refs.model_problem({'kind': 'shell'})[0], 'model-record')
        self.assertEqual(asset_refs.scale_of({'kind': 'model'}), [1.0, 1.0, 1.0])
        self.assertIn('cut', asset_refs.model_problem(dict(cases[0]['generated'], cut=[0, 1]))[1])

    def test_a_refusal_says_what_a_reference_is(self):
        words = asset_refs.reference_problem({'game': 'Pkg.Group.Name'}, 'model')[1]
        self.assertIn('one of your assets', words)
        self.assertIn('Package.Group.Name', asset_refs.reference_problem('stall')[1])
        self.assertIn('a negative one mirrors', asset_refs.scale_problem([0, 1, 1])[1])


if __name__ == '__main__':
    unittest.main()
