"""The shape tools as map maker commands (shape_commands.py): each tool's options taken as it takes them (the
commands' options against the tools' own --help, so a tool's new option is not lost), a tool's report read into
findings, a tool run as the workspace's own, and the wiring on a scratch workspace. No game install is read."""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import sys
import unittest

import build_check_fixtures as fx
from command_results import FAILED, UNAVAILABLE, USAGE, Result, Stop
import mapmaker
import shape_commands as sc

OPTION = re.compile(r'(?<![\w-])(--[a-z][a-z-]*)')


def tool_options(main, argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        try:
            main(argv)
        except SystemExit:
            pass
    return set(OPTION.findall(out.getvalue())) - {'--help'}


def our_options(*names):
    parser = mapmaker.parser()
    sub = parser._subparsers._group_actions[0].choices
    for name in names:
        sub = sub[name]
        if name != names[-1]:
            sub = sub._subparsers._group_actions[0].choices
    return {s for a in sub._actions for s in a.option_strings}


class TheToolsOptions(unittest.TestCase):
    def test_check_py(self):
        import check
        theirs = tool_options(check.main, ['--help'])
        self.assertIn('--deck', theirs)
        self.assertEqual(theirs - our_options('shapes', 'check'), set())

    def test_kit_py(self):
        import kit
        ours = our_options('shapes', 'kit')
        seen = set()
        for what in sc.KIT_WHATS:
            theirs = tool_options(kit.main, [what, '--help'])
            self.assertEqual(theirs - ours, set(), what)
            seen |= theirs
        self.assertLessEqual({'--frame', '--reach', '--tolerance', '--detail', '--texture'}, seen)

    def test_kit_land_py(self):
        import kit_land
        ours = our_options('shapes', 'kit-land')
        seen = set()
        for what in sc.LAND_WHATS:
            theirs = tool_options(kit_land.main, [what, '--help'])
            self.assertEqual(theirs - ours, set(), what)
            seen |= theirs
        self.assertLessEqual({'--step', '--no-drawn', '--cache'}, seen)


class PassingOn(unittest.TestCase):
    def test_options_as_the_tool_takes_them(self):
        args = fx.args(quick=True, deck=['A_1', 'B_2'], opening=[[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]], directions=None, only=[],
                       bands=None, pieces=None, family='fam.json', like=None)
        self.assertEqual(sc.options(args, sc.CHECK_OPTIONS),
                         ['--opening', 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, '--deck', 'A_1', 'B_2', '--quick', '--family', 'fam.json'])

    def test_a_tool_runs_as_the_workspaces(self):
        ws = fx.args(settings_file=Path('ws-settings.json'))
        seen = {}
        before = os.environ.get('XCOM_MAP_WORKSHOP_SETTINGS')

        def main(argv):
            seen['env'] = os.environ.get('XCOM_MAP_WORKSHOP_SETTINGS')
            seen['argv'] = argv
            print('the tool\'s own line')
            return 0
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            sc.call(main, ['section', 'URB_Bar', 3.5], ws, 'kit.py')
        self.assertEqual(seen, dict(env='ws-settings.json', argv=['section', 'URB_Bar', '3.5']))
        self.assertEqual(out.getvalue(), '')                     # (its printing goes to the error stream)
        self.assertEqual(os.environ.get('XCOM_MAP_WORKSHOP_SETTINGS'), before)

    def test_a_tool_that_stops(self):
        ws = fx.args(settings_file=Path('s.json'))
        for code, status in ((2, USAGE), ('no map URB_Nowhere in the install', UNAVAILABLE), ('it broke', FAILED)):
            def main(argv, code=code):
                raise SystemExit(code)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(Stop) as stop:
                sc.call(main, [], ws, 'kit.py')
            self.assertEqual(stop.exception.status, status)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sc.call(lambda argv: (_ for _ in ()).throw(SystemExit(0)), [], ws, 'kit.py'), 0)


class Reports(unittest.TestCase):
    def test_the_two_lists_and_what_did_not_run(self):
        report = dict(mustBeNone=[dict(code='G1', name='leak', what='a leak', place=[1.0, 2.0, 3.0], pieces=['Wall_1'],
                                       picture='check-001-G1.png')],
                      toJudge=[dict(code='G4', name='seam', what='a crack of 2', prefab=[0.0, 1.0, 2.0])],
                      numbers=dict(L1=dict(skipped='a quick build'), G1=dict(seeds=4), F1=dict(skipped=True, why='no family')),
                      notes=['L1 skipped'])
        result = Result('shapes check')
        sc.report_findings(result, report)
        self.assertEqual([(f['level'], f['code']) for f in result.findings],
                         [('error', 'G1'), ('judge', 'G4'), ('skipped', 'F1'), ('skipped', 'L1'), ('note', 'shape-note')])
        self.assertIn('picture check-001-G1.png', result.findings[0]['message'])
        self.assertEqual(result.findings[0]['where'], [1.0, 2.0, 3.0])
        self.assertEqual(result.findings[1]['prefab'], [0.0, 1.0, 2.0])
        self.assertIn('no family', result.findings[2]['message'])

    def test_a_pasted_prefabs_own_pieces_are_to_judge(self):
        # wholly between pieces of one pasted prefab: to judge, as its prefab has it; one piece of it alone, or a pasted
        # piece against the map's own, stays must be none
        pasted = {'XComDecoFracLevelActor_22': 'Diner', 'XComDestructibleActor_1488': 'Diner', 'XComFracLevelActor_46': 'Diner',
                  'XComLevelActor_9': 'Shed'}
        flicker = lambda a, b: dict(code='G6', name='flicker', what='faces of %s and %s lie in one plane' % (a, b),  # noqa: E731
                                    pieces=['%s (Mesh)' % a, '%s (Mesh)' % b], place=[0, 0, 0])
        report = dict(mustBeNone=[flicker('XComDecoFracLevelActor_22', 'XComDestructibleActor_1488'),
                                  flicker('XComDecoFracLevelActor_22', 'XComLevelActor_9'),
                                  flicker('XComDecoFracLevelActor_22', 'XComLevelActor_300'),
                                  dict(code='P1', name='floors', what='a roof top is a floor', pieces=['XComFracLevelActor_46 (Roof)'])])
        result = Result('shapes check')
        sc.report_findings(result, report, pasted)
        self.assertEqual([(f['level'], f.get('pastedFrom')) for f in result.findings],
                         [('judge', 'Diner'), ('error', None), ('error', None), ('error', 'Diner')])
        self.assertIn('as its prefab Diner has it', result.findings[0]['message'])
        self.assertIn('mapmaker shapes check --prefab Diner', result.findings[3]['message'])

    def test_the_builds_names_of_pasted_pieces(self):
        import types
        import checks_fixtures as cfx
        import cover_checks
        P = cfx.P
        scene = cfx.scene([dict(actor='Plate', mesh='PlateMesh', size=(96, 96, 8), at=[0, 0, 0])])
        record = lambda n, x: {'actor': P + n, 'from': {'package': 'MadeMap', 'actor': P + 'Plate'}, 'location': [x, 100, 0],  # noqa: E731
                               'rotation': [0, 0, 0]}
        document = cfx.base(added=[record('XComLevelActor_copy1', 100), record('XComLevelActor_copy2', 300),
                                   record('XComLevelActor_copy3', 300), record('XComLevelActor_copy4', 500)])
        actors = [sc._Actor(n, 'XComLevelActor_%d' % (40 + n)) for n in range(3)]
        poses = {actors[0]: ([100, 100, 0], [0, 0, 0]), actors[1]: ([300, 100, 0], [0, 0, 0]), actors[2]: ([500, 100, 0], [0, 0, 0])}
        built = cover_checks.Built(loaded=types.SimpleNamespace(world=types.SimpleNamespace(pieces=actors), corner=(0, 0, 0), dims=(0, 0, 0), p=None),
                                   poses=poses, meshes={a: {'PlateMesh'} for a in actors})
        pasted = {P + 'XComLevelActor_copy1': 'Diner', P + 'XComLevelActor_copy2': 'Diner', P + 'XComLevelActor_copy4': 'Shed'}
        # (the built piece at 300 is a map's own record's too: not the prefab's alone)
        self.assertEqual(sc.pasted_names(document, pasted, built, scene), {'XComLevelActor_40': 'Diner', 'XComLevelActor_42': 'Shed'})

    def test_no_report_is_a_failure(self):
        with self.assertRaises(Stop) as stop:
            sc.read_json(Path('nowhere') / 'report.json', 'check.py')
        self.assertEqual((stop.exception.status, stop.exception.code), (FAILED, 'no-report'))


class Commands(fx.Computer):
    def test_a_floor_connecting_two_single_storey_halls_is_not_a_roof(self):
        from unittest.mock import patch
        import numpy as np
        import geometry
        import play_checks
        ws = self.workspace()
        plate = geometry.quad([96, 0, 0], [288, 0, 0], [288, 96, 0], [96, 96, 0])
        scene = geometry.Scene.made_up({'walkway': plate})
        scene.pieces[0].actor = 7
        halls = [dict(name='Hall', floors=[dict(boxes=[[x, 0, -12, x+96, 96, 192]])]) for x in (96, 192)]
        built = [dict(floors=[dict(boxes=geometry.written_boxes(h)[0], residents={7})]) for h in halls]
        target = geometry.Target(None, scene, [0], geometry.match_buildings(halls, built, {7: 0}))
        loc = {(x, 0, 0): dict(loc=[x*96+48, 48, 0], actor=7) for x in range(3)}
        grid = fx.args(corner=np.zeros(3), at=lambda p: np.floor(p/[96, 96, 64]), floor=loc,
                       flag=lambda t: play_checks.FLOOR)
        args = mapmaker.parser().parse_args(['shapes', 'check', 'yard', '--quick', '--only', 'P1', 'P5'])
        result = Result('shapes check', 'yard')
        with patch.object(geometry, 'load', return_value=target), patch('tile_links.Map', return_value=grid), \
                patch.object(play_checks.Tiles, 'links', return_value=fx.plain_links(loc)), \
                contextlib.redirect_stderr(io.StringIO()):
            sc.shapes_check(ws, args, result, 'yard.upk', None, ws.root/'shapes', 'quick')
        self.assertEqual(result.count('error'), 0)
        self.assertEqual(result.data['numbers']['P1']['roofTiles'], 0)
        self.assertEqual(result.data['numbers']['P1']['reached'], 2)
        self.assertEqual([f['level'] for f in result.findings if f['code'] == 'P5'], ['judge'])

    def test_kit_keeps_its_json_and_pictures_in_the_workspace(self):
        ws = self.workspace()

        def main(argv):
            out = Path(argv[argv.index('--out') + 1])
            shots = Path(argv[argv.index('--shots') + 1])
            out.write_text(json.dumps(dict(chains=[1, 2], plane=dict(label='z=mid'))), encoding='utf-8')
            shots.mkdir(parents=True, exist_ok=True)
            (shots / 'URB_Bar-X-section.png').write_bytes(b'png')
            return 0
        args = fx.args(workspace=ws.root, what='section', map='URB_Bar', more=['X', 'z=mid'], out=None, shots=None, cache=False,
                       frame='world', weld=None, near=None, reach=None, least=None, detail=None, tolerance=None, texture=False)
        with contextlib.redirect_stderr(io.StringIO()):
            result = sc.kit_run(args, 'kit.py', main, sc.KIT_OPTIONS, sc.DRAWN)
        self.assertEqual(result.data['result']['chains'], [1, 2])
        kept = [Path(e['path']) for e in result.evidence]
        self.assertTrue(all(ws.root / 'shapes' in p.parents for p in kept))
        self.assertEqual([p.suffix for p in kept], ['.json', '.png'])
        self.assertIn('chains: 2', result.summary)

    def test_deck_names_the_projects_or_the_builds(self):
        # the project's names of added pieces (its actor's short name, a tag for every piece of it, a prefab's own name
        # through the stage's) made the build's actors at their places; any other name passed as the build's own
        import types
        import checks_fixtures as cfx
        import cover_checks
        P = cfx.P
        scene = cfx.scene([dict(actor='Plate', mesh='PlateMesh', size=(96, 96, 8), at=[0, 0, 0])])
        document = cfx.base(added=[
            {'actor': P + 'XComLevelActor_copy1', 'from': {'package': 'MadeMap', 'actor': P + 'Plate'}, 'location': [100, 100, 0], 'rotation': [0, 0, 0]},
            {'actor': P + 'XComLevelActor_copy2', 'from': {'package': 'MadeMap', 'actor': P + 'Plate'}, 'location': [300, 100, 0], 'rotation': [0, 0, 0]},
            {'actor': P + 'XComLevelActor_copy3', 'from': {'package': 'MadeMap', 'actor': P + 'Plate'}, 'location': [500, 100, 0], 'rotation': [0, 0, 0]}])
        actors = [sc._Actor(n, name) for n, name in enumerate(['XComLevelActor_40', 'XComLevelActor_41', 'XComLevelActor_42', 'XComLevelActor_43'])]
        poses = {actors[0]: ([100, 100, 0], [0, 0, 0]), actors[1]: ([300.2, 100, 0], [0, 0, 0]),
                 actors[2]: ([500, 100, 0], [0, 0, 0]), actors[3]: ([500, 100, 0], [0, 0, 0])}
        meshes = {actors[2]: {'FloorMesh'}, actors[3]: {'PlateMesh'}}      # (two at one pivot: told apart by the mesh)
        built = cover_checks.Built(loaded=types.SimpleNamespace(world=types.SimpleNamespace(pieces=actors), corner=(0, 0, 0), dims=(0, 0, 0), p=None),
                                   poses=poses, meshes=meshes)
        tags = {P + 'XComLevelActor_copy1': 'deck', P + 'XComLevelActor_copy2': 'deck'}
        names, said = sc.deck_names(['deck', 'XComLevelActor_copy3', 'XComLevelActor_7'], document, tags=tags, scene=scene, built=built)
        self.assertEqual(names, ['XComLevelActor_40', 'XComLevelActor_41', 'XComLevelActor_43', 'XComLevelActor_7'])
        self.assertEqual(said, {'deck': ['XComLevelActor_40', 'XComLevelActor_41'], 'XComLevelActor_copy3': ['XComLevelActor_43']})
        # a prefab's own name, through the stage's
        names, _ = sc.deck_names(['Plate_copy9'], document, stage={'XComLevelActor_copy2': 'Plate_copy9'}, scene=scene, built=built)
        self.assertEqual(names, ['XComLevelActor_41'])

    def test_shapes_check_needs_a_build(self):
        ws = self.workspace()
        (ws.maps / 'yard').mkdir(parents=True)
        (ws.maps / 'yard' / 'map.json').write_text('{"key": "yard", "id": "p1"}', encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mapmaker.main(['shapes', 'check', 'yard', '--workspace', str(ws.root)]), 4)

    def test_shapes_check_takes_a_key_or_a_prefab(self):
        ws = self.workspace()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(mapmaker.main(['shapes', 'check', '--workspace', str(ws.root)]), 2)
            self.assertEqual(mapmaker.main(['shapes', 'check', 'yard', '--prefab', 'Shed', '--workspace', str(ws.root)]), 2)
            # a prefab the library does not have
            self.assertNotEqual(mapmaker.main(['shapes', 'check', '--prefab', 'Shed', '--workspace', str(ws.root)]), 0)


if __name__ == '__main__':
    unittest.main()
