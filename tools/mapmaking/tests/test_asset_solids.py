"""A model's own collision boxes through mapmaker (asset_solids.py, asset_commands.py; the asset library's stage C1): an
agent gives a model boxes of its own from a solids file (a list, or a kit's file keyed by models' names) with asset
set and with the import, reads them back from asset show as the file gave them with the forecast of the tiles they
fill, sees a box that fills open space warned of, keeps them when it switches to another mode and back, and is refused
a malformed file, an unknown key or mode own with no boxes, with nothing written. Every model and file is made by the
test; the user's own asset library is never read or written."""
import json
import unittest

import mapmaking_fixtures as fx
from mapmaking_fixtures import box_model
from test_asset_commands import main_json, main_text

# (the market stall: 2 m wide, 1 m high, 4 m deep: x 0 to 128, y 0 to 256, z 0 to 64 from its pivot at the file's origin)
TRUNK = {'box': [44, 84, 108, 148, 0, 64]}
TURNED = {'box': [10, 50, 10, 30, 0, 64], 'turn': 30}


class Solids(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.file = self.home / 'downloads' / 'Market Stall.glb'
        self.file.parent.mkdir()
        self.file.write_bytes(box_model())

    def asset(self, *argv):
        return main_json('asset', *argv, '--workspace', self.ws.root)

    def solids(self, content, name='solids.json'):
        path = self.home / name
        path.write_text(json.dumps(content), encoding='utf-8', newline='\n')
        return path

    def record(self, aid='market-stall'):
        return json.loads((self.ws.assets / 'models' / aid / 'asset.json').read_text(encoding='utf-8'))

    def test_an_agent_gives_a_model_its_own_boxes_and_reads_them_back(self):
        self.asset('import', self.file)
        code, answer = self.asset('set', 'market-stall', '--solids', self.solids([TRUNK, TURNED]))
        self.assertEqual((code, answer['status'], answer['revision']), (0, 'ok', 2), answer)
        self.assertEqual(answer['data']['changes'], ['collision cell 24, mode boxes -> boxes 2, mode own (from solids.json)'])
        record = self.record()
        self.assertEqual(record['collision'], dict(mode='own', boxes=[dict(centre=[64.0, 128.0, 32.0], size=[40.0, 40.0, 64.0]),
                                                                       dict(centre=[30.0, 20.0, 32.0], size=[40.0, 20.0, 64.0], turn=30.0)]))
        self.assertEqual((answer['data']['collision']['mode'], answer['data']['collision']['pieces']), ('own', 2))
        code, answer = self.asset('show', 'market-stall')
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['solids'], [dict(box=[44.0, 84.0, 108.0, 148.0, 0.0, 64.0]),
                                                    dict(box=[10.0, 50.0, 10.0, 30.0, 0.0, 64.0], turn=30.0)])
        self.assertIn('tiles', answer['data'])
        self.assertIn('2 box(es) of its own', ' '.join(f['message'] for f in answer['findings'] if f['code'] == 'collision'))
        # (the pivot moved to the stall's middle: the boxes stay on the mesh, and read from the new pivot)
        record = self.record()
        record['pivot'] = [64, 128, 0]
        import asset_store
        store = asset_store.AssetStore(self.ws.assets)
        store.save('model', 'market-stall', record, expected=record['revision'])
        code, answer = self.asset('show', 'market-stall')
        self.assertEqual(answer['data']['solids'][0], dict(box=[-20.0, 20.0, -20.0, 20.0, 0.0, 64.0]))

    def test_a_kits_file_is_read_by_the_models_name_or_the_key_given(self):
        kit = self.solids({'MarketStall': {'mode': 'given', 'solids': [TRUNK]}, 'Other Thing': {'solids': [TRUNK, TRUNK]}})
        code, answer = self.asset('import', self.file, '--solids', kit)
        self.assertEqual((code, answer['revision']), (0, 2), answer)
        self.assertIn('its entry "MarketStall"', answer['data']['changes'][0])
        self.assertEqual(len(self.record()['collision']['boxes']), 1)
        code, answer = self.asset('set', 'market-stall', '--solids', kit, '--solids-for', 'other-thing')
        self.assertEqual((code, answer['revision']), (0, 3), answer)
        self.assertEqual(len(self.record()['collision']['boxes']), 2)
        code, answer = self.asset('set', 'market-stall', '--solids', kit, '--solids-for', 'Nothing')
        self.assertEqual((answer['status'], answer['data']['code']), ('usage', 'solids-for'), answer)
        self.assertIn('MarketStall', answer['summary'])

    def test_a_box_that_fills_open_space_is_warned_of_and_mode_changes_keep_the_boxes(self):
        self.asset('import', self.file)
        # (a box 128 wide reaching 96 past the stall's +x side: it fills a space the drawing leaves open)
        wide = self.solids([{'box': [0, 224, 0, 256, 0, 64]}])
        code, answer = self.asset('set', 'market-stall', '--solids', wide)
        self.assertEqual(code, 0, answer)
        self.assertIn('collision-own-closed', [f['code'] for f in answer['findings'] if f['level'] == 'warning'])
        code, answer = self.asset('set', 'market-stall', '--collision', 'hulls')
        self.assertEqual((code, self.record()['collision']['mode'], len(self.record()['collision']['boxes'])), (0, 'hulls', 1))
        code, answer = self.asset('show', 'market-stall')
        self.assertIn('kept but not built', ' '.join(f['message'] for f in answer['findings'] if f['code'] == 'solids'))
        code, answer = self.asset('set', 'market-stall', '--collision', 'own')
        self.assertEqual((code, self.record()['collision']['mode']), (0, 'own'), answer)

    def test_a_bad_file_or_no_boxes_is_refused_with_nothing_written(self):
        self.asset('import', self.file)
        cases = ((['--collision', 'own'], 'solids-none'),
                 (['--solids', self.solids([], 'empty.json')], 'solids-none'),
                 (['--solids', self.solids([{'box': [0, 1, 0, 1]}], 'four.json')], 'solids-form'),
                 (['--solids', self.solids([{'box': [5, 5, 0, 10, 0, 10]}], 'flat.json')], 'solids-size'),
                 (['--solids', self.solids([dict(TRUNK, turn=400)], 'turn.json')], 'solids-turn'),
                 (['--solids', self.solids([dict(TRUNK, colour='red')], 'colour.json')], 'solids-form'),
                 (['--solids', self.home / 'missing.json'], 'solids-missing'),
                 (['--solids-for', 'x'], 'usage'),
                 (['--solids', self.solids([TRUNK], 'cell.json'), '--cell', '12'], 'cell'))
        for argv, code_word in cases:
            with self.subTest(argv):
                code, answer = self.asset('set', 'market-stall', *argv)
                self.assertNotEqual(code, 0, answer)
                self.assertEqual(answer['data']['code'], code_word, answer)
        broken = self.home / 'broken.json'
        broken.write_text('{not json', encoding='utf-8')
        code, answer = self.asset('set', 'market-stall', '--solids', broken)
        self.assertEqual(answer['data']['code'], 'solids-json', answer)
        self.assertEqual(self.record()['revision'], 1)

    def test_the_help_names_the_solids(self):
        import contextlib
        import io
        import mapmaker
        for leaf in ('set', 'import'):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                mapmaker.main(['asset', leaf, '--help'])
            self.assertIn('--solids-for', out.getvalue())
            self.assertIn('{"box": [min X, max X', ' '.join(out.getvalue().split()))


if __name__ == '__main__':
    unittest.main()
