"""Game materials named on a made piece's zones (made_materials.py; the asset library plan, 11.1 as its sections 35, 39
and 41 correct it): every case of made_material_cases.json, which the page's twin (web/made_materials.js) passes too
(made_materials_test.mjs), and what the words of a refusal say."""
import copy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import made_materials  # noqa: E402

CASES = json.loads((HERE / 'made_material_cases.json').read_text(encoding='utf-8'))['cases']


class Cases(unittest.TestCase):
    def test_every_case(self):
        self.assertGreaterEqual(len(CASES), 40)
        for c in CASES:
            with self.subTest(c['name']):
                p = made_materials.problem(c['generated'])
                self.assertEqual(p[0] if p else None, c['problem'])
                if p:
                    continue
                self.assertEqual([z for z, _ in made_materials.named(c['generated'])], c['named'])
                self.assertEqual([[z, code] for z, code, _ in made_materials.left(c['generated'])], c['left'])
                if c['generated']['kind'] == 'fracWall':
                    self.assertEqual(made_materials.stripped(c['generated'])['wall'].get('sides'), c['stripped'])
                    self.assertEqual(made_materials.stripped(c['generated'])['wall'].get('trims'), c.get('trims'))

    def test_setting_a_zone(self):
        cases = json.loads((HERE / 'made_material_cases.json').read_text(encoding='utf-8'))['setZone']
        self.assertGreaterEqual(len(cases), 15)
        for c in cases:
            with self.subTest(c['name']):
                before = copy.deepcopy(c['generated'])
                try:
                    got = dict(result=made_materials.set_zone(c['generated'], c['zone'], c['entry']))
                except made_materials.ZoneError as error:
                    got = dict(problem=error.code)
                    self.assertGreater(len(str(error)), 10)
                self.assertEqual(got, {k: c[k] for k in ('result', 'problem') if k in c})
                self.assertEqual(c['generated'], before)
                if 'result' in c:
                    self.assertEqual(made_materials.zone_of(c['result'], c['zone']), c['entry'])

    def test_setting_a_faces_trims(self):
        cases = json.loads((HERE / 'made_material_cases.json').read_text(encoding='utf-8'))['setTrims']
        self.assertGreaterEqual(len(cases), 6)
        for c in cases:
            with self.subTest(c['name']):
                before = copy.deepcopy(c['generated'])
                try:
                    got = dict(result=made_materials.set_trims(c['generated'], c['face'], c['value']))
                except made_materials.ZoneError as error:
                    got = dict(problem=error.code)
                    self.assertGreater(len(str(error)), 10)
                self.assertEqual(got, {k: c[k] for k in ('result', 'problem') if k in c})
                self.assertEqual(c['generated'], before)

    def test_a_record_naming_nothing_is_itself(self):
        g = next(c['generated'] for c in CASES if c['name'] == 'a wall naming nothing')
        self.assertIs(made_materials.stripped(g), g)
        self.assertEqual(made_materials.named(g), [])
        self.assertIsNone(made_materials.problem({'kind': 'model', 'version': 1}))

    def test_the_words_say_why(self):
        # (a material from pictures is named, as a game one is: stage L4a; the compiler judges its use)
        custom = next(c['generated'] for c in CASES if c['name'] == 'a material from pictures')
        self.assertEqual(made_materials.left(custom), [])
        self.assertEqual(made_materials.asset_of(made_materials.named(custom)[0][1]), dict(asset='blue-tile', revision=2))
        self.assertEqual(made_materials.document_assets(dict(added=[dict(generated=custom)])), {'blue-tile': [2]})
        inside = next(c['generated'] for c in CASES if c['name'] == "a floor's inside, not offered yet")
        self.assertIn('F-830', made_materials.left(inside)[0][2])
        wall = next(c['generated'] for c in CASES if c['name'] == "a wall's inside, offered")
        self.assertEqual(made_materials.left(wall), [])
        mapped = dict(wall['wall']['materials']['inside'], mapping=dict(mode='size', u=100, v=100))
        code, words = made_materials.zone_problem(mapped, 'inside', 'fracWall')
        self.assertEqual(code, 'zone-mapping')
        self.assertIn("take its material's own repeat", words)
        older = next(c['generated'] for c in CASES if c['name'] == 'an older wall naming a material')
        self.assertIn('free form', made_materials.problem(older)[1])

    def test_stripping_keeps_the_record(self):
        g = next(c['generated'] for c in CASES if c['name'] == 'both faces and the trim')
        before = copy.deepcopy(g)
        s = made_materials.stripped(g)
        self.assertEqual(g, before)
        self.assertNotIn('materials', s['wall'])
        self.assertNotIn('sides', s['wall'])

    def test_both_sides_say_the_same_words(self):
        page = (HERE.parent / 'web' / 'made_materials.js').read_text(encoding='utf-8')
        for words in made_materials.LATER_WORDS.values():
            self.assertNotIn('untried', words)
        for phrase in ('materials are named on a made piece of the free form', "a trim's strips keep their own",
                       'with its trims or a zone', 'a face names its surface and band in its sides entry',
                       "a face's trims go in its sides entry", "trims are 'none', 'A' or 'B', a side of the wall's own look",
                       "base is what it shows: 'A' or 'B', a side of the wall's own look"):
            self.assertIn(phrase, page)
            self.assertIn(phrase, (HERE.parent / 'made_materials.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
