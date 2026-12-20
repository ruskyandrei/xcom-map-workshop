"""`mapmaker shots asset` (asset_pictures.py): the map the page opens beneath the model, the command line, and what
a picture set holds. The pictures themselves are taken in a page by browser_assets.py's checks and by a workspace's
run (the ledger says how)."""
import types
import unittest
import unittest.mock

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

    def test_a_new_maps_blank_base_is_never_chosen(self):
        # (a fresh workspace whose only prepared map is `mapmaker blank`'s base: the page would ask for another map and
        # wait, as it opens a blank base only with its project)
        base = dict(id='NMap_039d36c995e50f2a3571', ready=True, blankBase=True)
        with self.assertRaises(Stop) as stop:
            ap.chosen_map(Client([base, dict(id='URB_Bar', ready=False)]), None)
        self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'not-prepared'))
        self.assertIn('blank base', str(stop.exception))
        self.assertIn('mapmaker prepare CB2_MP_Blank', str(stop.exception.next))
        self.assertEqual(ap.chosen_map(Client([base, dict(id='URB_Bar', ready=True)]), None), 'URB_Bar')
        with self.assertRaises(Stop) as stop:
            ap.chosen_map(Client([base]), base['id'].lower())
        self.assertEqual((stop.exception.status, stop.exception.code), (USAGE, 'blank-base'))


class PageAsksForAMap(unittest.TestCase):
    def test_the_page_asking_for_another_map_is_said_at_once(self):
        # (page_runner.READY: the Open window over the loading screen with a warning ends the wait with its words; the
        # window preparing the map asked for, its first open, is waited for)
        import json
        import shutil
        import subprocess
        import page_runner
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed')
        script = '''const READY = %s;
const els = { mapDialog: { hidden: false }, mapMessage: { hidden: false, textContent: 'No map called NMap_x is listed. Choose one.',
              classList: { contains: c => c === 'warn' } } };
globalThis.window = globalThis; globalThis.viewer = {};
globalThis.document = { getElementById: id => els[id] ?? null, querySelector: s => (s === '#loading' ? { hidden: false } : null) };
const out = [READY(['NMap_x', null, null])];
els.mapMessage.classList = { contains: () => false };
out.push(READY(['NMap_x', null, null]));
console.log(JSON.stringify(out));''' % page_runner.READY
        done = subprocess.run([node, '-e', script], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), [{'asked': 'No map called NMap_x is listed. Choose one.'}, False])


class CommandLine(unittest.TestCase):
    def test_help_says_which_light_is_baked(self):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as stop:
            mapmaker.parser().parse_args(['shots', 'asset', '--help'])
        self.assertEqual(stop.exception.code, 0)
        self.assertIn("the map's sun and indirect sky light", ' '.join(out.getvalue().split()))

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


class Materials(unittest.TestCase):
    """A material made from pictures: taken in the material view (material_shots.py), its samples near and far."""

    def test_the_parser_takes_a_type(self):
        args = mapmaker.parser().parse_args(['shots', 'asset', 'limewash', '--type', 'material', '--turn', '2'])
        self.assertEqual((args.id, args.type, args.turn), ('limewash', 'material', 2))
        self.assertIsNone(mapmaker.parser().parse_args(['shots', 'asset', 'crate']).type)

    def test_the_sets(self):
        import material_shots as ms
        outs = [s['out'] for s in ms.SETS]
        self.assertEqual(len(outs), len(set(outs)))
        self.assertEqual({s['sample'] for s in ms.SETS}, {None, 'wall', 'floor', 'ground'})
        self.assertEqual({s['look'] for s in ms.SETS}, {'game', 'neutral'})
        for s in ms.SETS:
            self.assertIn(s['out'], ms.__doc__)

    def test_a_model_s_options_are_refused(self):
        import material_shots as ms
        for extra in (dict(baked=True, wreck=False), dict(baked=False, wreck=True)):
            with self.assertRaises(Stop) as stop:
                ms.run_material(types.SimpleNamespace(id='limewash', **extra), None, None, 'CB2_MP_Blank')
            self.assertEqual(stop.exception.status, USAGE)

    def test_a_material_id_goes_to_the_material_view(self):
        seen = []

        class Listing:
            def get(self, path):
                seen.append(path)
                return dict(models=[dict(id='crate')]) if path == '/assets/models.json' else dict(materials=[dict(id='limewash')])

        import contextlib
        import material_shots as ms
        import workspace
        import workspace_server
        args = types.SimpleNamespace(turn=None, id='limewash', type=None, map='URB_Bar')
        with contextlib.ExitStack() as stack:
            stack.enter_context(unittest.mock.patch.object(workspace, 'current', lambda a: 'ws'))
            stack.enter_context(unittest.mock.patch.object(workspace_server, 'session', lambda ws, timeout: contextlib.nullcontext(Listing())))
            stack.enter_context(unittest.mock.patch.object(ap, 'chosen_map', lambda client, asked: asked))
            stack.enter_context(unittest.mock.patch.object(ms, 'run_material', lambda a, client, ws, m: ('material', a.id, m)))
            self.assertEqual(ap.run_asset(args), ('material', 'limewash', 'URB_Bar'))
            with self.assertRaises(Stop) as stop:
                ap.run_asset(types.SimpleNamespace(turn=None, id='nothing', type=None, map=None))
            self.assertEqual(stop.exception.status, UNAVAILABLE)
        self.assertIn('/assets/materials.json', seen)


if __name__ == '__main__':
    unittest.main()
