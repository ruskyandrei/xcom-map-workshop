"""The donor of a placed model (model_donor.py; the asset library plan, 7.1): each case of model_donor_cases.json,
which the page's twin (web/model_donor.js) passes too (shared_cases_test.mjs), and the words of a map with none."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import model_donor  # noqa: E402

CASES = json.loads((HERE / 'model_donor_cases.json').read_text(encoding='utf-8'))['cases']


class Cases(unittest.TestCase):
    def test_every_case(self):
        self.assertGreaterEqual(len(CASES), 15)
        for c in CASES:
            with self.subTest(c['name']):
                got = model_donor.choose(c['objects'], c['package'], c['hint'])
                self.assertEqual(got and got['actor'].split('.')[-1], c['chosen'])
                self.assertEqual(bool(got and got['hint']), c['taken'])
                if got:
                    self.assertEqual(got['from'], dict(package=c['package'] if not got['hint'] else got['from']['package'],
                                                       level='base', actor=got['actor']))

    def test_the_reason_each_piece_is_no_donor(self):
        base = dict(actor='a', actorClass='XComLevelActor', sourcePackage='URB_Bar', layer='base', mesh='m')
        self.assertIsNone(model_donor.usable(base, 'urb_bar'))
        for change, words in ((dict(collides=False), 'collision is off'), (dict(scale=[1, 1, -1]), 'sized'),
                              (dict(actorClass='XComOpacityFadeLevelActor'), 'not a plain piece'),
                              (dict(hidden=True), 'hidden'), (dict(prefab='P'), 'assembly')):
            self.assertIn(words, model_donor.usable(dict(base, **change), 'URB_Bar'))

    def test_a_map_with_none_is_told_what_to_do(self):
        words = model_donor.none_words('URB_Bar')
        self.assertIn('no plain piece', words)
        self.assertIn('New map', words)


if __name__ == '__main__':
    unittest.main()
