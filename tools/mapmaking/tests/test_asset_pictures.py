"""`mapmaker shots asset` (asset_pictures.py): the map the page opens beneath the model, the command line, and what
a picture set holds. The pictures themselves are taken in a page by browser_assets.py's checks and by a workspace's
run (the ledger says how)."""
import types
import unittest

import asset_pictures as ap
from command_results import UNAVAILABLE, USAGE, Stop
import mapmaker


class Client:
    def __init__(self, maps):
        self.maps = maps

    def get(self, path):
        assert path == '/maps.json', path
        return dict(maps=self.maps)


class ChosenMap(unittest.TestCase):
    def test_the_blank_stage_first_then_the_first_prepared(self):
        maps = [dict(id='URB_Bar', ready=True), dict(id='CB2_MP_Blank', ready=True), dict(id='Lab', ready=False)]
        self.assertEqual(ap.chosen_map(Client(maps), None), 'CB2_MP_Blank')
        maps[1]['ready'] = False
        self.assertEqual(ap.chosen_map(Client(maps), None), 'URB_Bar')

    def test_a_map_asked_for_must_be_prepared(self):
        maps = [dict(id='URB_Bar', ready=True), dict(id='Lab', ready=False)]
        self.assertEqual(ap.chosen_map(Client(maps), 'urb_bar'), 'URB_Bar')
        with self.assertRaises(Stop) as stop:
            ap.chosen_map(Client(maps), 'Lab')
        self.assertEqual(stop.exception.status, UNAVAILABLE)
        self.assertIn('mapmaker prepare Lab', str(stop.exception.next))

    def test_none_prepared_says_what_to_prepare(self):
        with self.assertRaises(Stop) as stop:
            ap.chosen_map(Client([dict(id='URB_Bar', ready=False)]), None)
        self.assertIn('prepare', str(stop.exception.next))


class CommandLine(unittest.TestCase):
    def test_the_parser_takes_it(self):
        args = mapmaker.parser().parse_args(['shots', 'asset', 'crate', '--baked', '--light', 'map', '--map', 'URB_Bar', '--turn', '3'])
        self.assertEqual((args.id, args.baked, args.light, args.map, args.turn, args.timeout, args.wreck),
                         ('crate', True, 'map', 'URB_Bar', 3, ap.BAKE_SECONDS, False))
        self.assertTrue(mapmaker.parser().parse_args(['shots', 'asset', 'crate', '--wreck']).wreck)

    def test_a_turn_is_one_of_eight(self):
        with self.assertRaises(Stop) as stop:
            ap.run_asset(types.SimpleNamespace(turn=8, id='crate'))
        self.assertEqual(stop.exception.status, USAGE)

    def test_the_sets(self):
        """Each picture its own file; the looks and views the plan names (22.2), the baked ones only with --baked."""
        outs = [s['out'] for s in ap.SETS + ap.BAKED + ap.WRECK]
        self.assertEqual(len(outs), len(set(outs)))
        self.assertEqual({s['look'] for s in ap.SETS}, {'game', 'source', 'neutral'})
        self.assertEqual({s['view'] for s in ap.SETS}, {None, 'collision', 'tiles', 'lightmap'})
        self.assertTrue(all(s['look'] == 'game' and s['view'] is None for s in ap.BAKED))
        self.assertEqual([s['view'] for s in ap.WRECK], ['wreck'])      # (the Wreck view, stage B2: only with --wreck)


if __name__ == '__main__':
    unittest.main()
