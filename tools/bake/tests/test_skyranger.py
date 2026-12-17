"""The map's one Skyranger in the Build (the Skyranger place plan, stage 1: native_spawns.py skyranger_move,
share_skyranger, taken_out; intro_copy.py place_all, set_flights, name_levels, pack_copy; kismet_links.py
intro_anchors' groups), on the configured install's maps (skipped without them)."""
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import threading
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
import intro_chain  # noqa: E402
import intro_copy  # noqa: E402
import kismet_links  # noqa: E402
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import native_spawns  # noqa: E402
import package_grow  # noqa: E402
import scene_metadata  # noqa: E402
import spawns  # noqa: E402
from package import Package  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')
FARM, NO_FARM = labpaths.install_map('CsmallScout_Farm')
BARRENS, NO_BARRENS = labpaths.install_map('CLrgScout_TheBarrens')
INTRO, NO_INTRO = labpaths.test_file('XCOM_INTRO_UPK', labpaths.lwr_cooked('CIN_DropshipIntros.upk'), 'CIN_DropshipIntros.upk')
FASTROPE, NO_FASTROPE = labpaths.test_file('XCOM_FASTROPE_UPK', labpaths.lwr_cooked('CIN_FastropeIntros.upk'),
                                           'CIN_FastropeIntros.upk')
PL = 'TheWorld.PersistentLevel.'


def relight_args(path, variant, **lanes):
    """The relight's parsed arguments as a baked native_copy build hands them (the relight itself is not run)."""
    import subprocess
    import relight
    calls = []

    def run(cmd, check=True):
        calls.append(relight.arguments().parse_args([str(c) for c in cmd[4:]]))
        raise RuntimeError('captured')
    original, subprocess.run = subprocess.run, run
    try:
        with tempfile.TemporaryDirectory() as d:
            try:
                native_copy.build(native_copy.BuildState(path, d, variant, [], bake=True, cache='Lighting_7351', **lanes))
            except RuntimeError:
                pass
    finally:
        subprocess.run = original
    return calls[0]


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class SkyrangerAlone(unittest.TestCase):
    """The copy tool takes an edit whose only change to the map itself is its Skyranger (hidden after the landing, or put
    somewhere), as the Build's skyranger_edit sends it: a data recovery with one hold area resized (EXP-135's project)
    failed to build before (native_copy main's "give --copy, --copies")."""

    def test_the_skyranger_alone_is_an_edit_of_the_map(self):
        state = lambda **kw: native_copy.BuildState('src.upk', 'out', 'V', [], **kw)  # noqa: E731
        self.assertFalse(state().has_edit())
        # A paired mission can require only a new landing tag on the base map.
        self.assertTrue(state(retag=dict(actors=['Point'], tags={'Point': 'Group0_MapWorkshopLanding'})).has_edit())
        self.assertFalse(state(skyranger=dict(shown=True, takenOut=[])).has_edit())
        self.assertTrue(state(skyranger=dict(shown=False, takenOut=['XComLevelActor_5'])).has_edit())
        self.assertTrue(state(skyranger=dict(shown=True, takenOut=[], place=dict(location=[0, 0, 0], yaw=0))).has_edit())
        self.assertTrue(native_copy.BuildState('src.upk', 'out', 'V', [dict(actor='x')]).has_edit())


class BarSkyranger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = Package(BAR)
        cls.landing = scene_metadata.landing_metadata(cls.p)[0]
        cls.sky = cls.landing['skyranger']
        cls.mesh = spawns.grounded_mesh(cls.landing)

    def test_hidden_the_grounded_skyranger_goes_to_the_relight_as_a_removed_caster(self):
        args = relight_args(BAR, 'URB_BarSky', skyranger=dict(shown=False, takenOut=[self.sky['prefab']]))
        self.assertIn(self.mesh['path'].split('.')[-1], args.remove_caster)
        self.assertFalse(args.moved_in_place)

    def test_kept_with_a_place_it_moves_on_its_own_rigidly_and_the_zone_no_longer_carries_it(self):
        place = dict(location=[float(self.mesh['location'][0]) + 2000, float(self.mesh['location'][1]) - 500, 0.0], yaw=16384)
        lane = dict(shown=True, takenOut=[], keep=self.sky['prefab'], place=place)
        moves = native_spawns.skyranger_move(self.p, lane)
        self.assertEqual(len(moves), 1)
        by = {a['path']: a for a in moves[0]['actors']}
        self.assertEqual(sorted(by), sorted(a['path'] for a in self.sky['actors']))
        mesh = by[self.mesh['path']]
        self.assertEqual([round(v, 3) for v in mesh['new'][0]], [round(v, 3) for v in place['location']])
        self.assertEqual(mesh['new'][1][1], spawns.norm(16384))
        # each other actor keeps where it stands from the mesh, turned with it
        for a in self.sky['actors']:
            if a['path'] == self.mesh['path']:
                continue
            d0 = [a['location'][k] - self.mesh['location'][k] for k in range(3)]
            d1 = [by[a['path']]['new'][0][k] - place['location'][k] for k in range(3)]
            self.assertAlmostEqual(sum(v * v for v in d0), sum(v * v for v in d1), delta=1.0)
        # a baked build hands the relight its mesh moved in place, with its old pose, and the zone moving landing 1
        # carries the rest of the landing, not the Skyranger
        zone = dict(id='z', location=[719 + 384, -1681, 64], direction='east', kind='normal', ew=True)
        args = relight_args(BAR, 'URB_BarSky', skyranger=lane, landing_zones=dict(zones=[zone], own=[0], ownLandings=1))
        moved = dict(c.split('=', 1) for c in args.moved_in_place)
        old = [float(v) for v in moved[self.mesh['path'].split('.')[-1]].split(',')]
        self.assertEqual([round(v, 2) for v in old[:3]], [round(float(v), 2) for v in self.mesh['location']])
        # hidden or with no place: no move of its own
        self.assertEqual(native_spawns.skyranger_move(self.p, dict(lane, shown=False)), [])
        self.assertEqual(native_spawns.skyranger_move(self.p, dict(lane, place=None)), [])

    def test_taken_out_merges_both_lanes(self):
        self.assertIsNone(native_spawns.taken_out(None, None))
        self.assertEqual(native_spawns.taken_out(dict(takenOut=['A', 'B']), dict(takenOut=['B', 'C'])), dict(takenOut=['A', 'B', 'C']))


@unittest.skipUnless(FARM and FARM.exists(), NO_FARM)
class FarmOneSkyranger(unittest.TestCase):
    """S7, D1: a Skyranger kept on a map of three landings is landing 1's; the other two are taken out, and the one
    kept joins the other groups' lists in the map's script, so each group's end shows it."""
    def test_the_kept_skyranger_joins_every_group_list(self):
        import kismet_cut
        p = Package(FARM)
        landings = scene_metadata.landing_metadata(p)
        keep = landings[0]['skyranger']['prefab']
        others = [l['skyranger']['prefab'] for l in landings[1:]]
        g = package_grow.Grower(str(FARM))
        taken = native_spawns.taken_out(None, dict(takenOut=others))
        kismet_cut.cut(g, p, native_spawns.unheld_actors(p, taken))
        native_spawns.take_out(g, p, taken)
        shared = native_spawns.share_skyranger(g, p, keep, others)
        self.assertEqual(sorted(shared), ['SeqVar_ObjectList_0', 'SeqVar_ObjectList_10'])      # Group2's and Group1's
        # (Group0's list, SeqVar_ObjectList_8, holds it already)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / Path(FARM).name
            g.write(str(out))
            q = Package(out)
            walker = native_copy.Walker(q)
            for name in ('SeqVar_ObjectList_0', 'SeqVar_ObjectList_8', 'SeqVar_ObjectList_10'):
                i = next(k for n, k in q.by_name.items() if n.endswith('.' + name))
                e = q.exports[i - 1]
                start = native_spawns.legacy_props.props_start(q.data, e, q.names) - e['off']
                refs = native_spawns._obj_list(walker, q.data[e['off']:e['off'] + e['size']], start)[2]
                names = [q.name(r).split('.')[-1] for r in refs if r > 0]
                self.assertIn(keep, names, name)
                self.assertFalse(set(names) & set(others), name)      # (the cut took the others out)
        # nothing to share with no other Skyranger taken out
        self.assertEqual(native_spawns.share_skyranger(package_grow.Grower(str(FARM)), p, keep, []), [])


@unittest.skipUnless(BARRENS and BARRENS.exists(), NO_BARRENS)
class BarrensKeptDust(unittest.TestCase):
    def test_the_kept_skyrangers_dust_joins_the_lists_with_it(self):
        # (the Codex review) each group's list holds its Skyranger's prefab and its dust: the kept one's dust joins the
        # lists that held a taken-out one's, so it shows whichever group plays
        import kismet_cut
        p = Package(BARRENS)
        landings = scene_metadata.landing_metadata(p)
        keep = landings[0]['skyranger']['prefab']
        others = [l['skyranger']['prefab'] for l in landings[1:]]
        dust = next(a['path'].split('.')[-1] for a in landings[0]['skyranger']['actors'] if a['role'] == 'dust')
        g = package_grow.Grower(str(BARRENS))
        taken = native_spawns.taken_out(None, dict(takenOut=others))
        kismet_cut.cut(g, p, native_spawns.unheld_actors(p, taken))
        native_spawns.take_out(g, p, taken)
        shared = native_spawns.share_skyranger(g, p, keep, others)
        self.assertEqual(sorted(shared), ['SeqVar_ObjectList_0', 'SeqVar_ObjectList_1'])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / Path(BARRENS).name
            g.write(str(out))
            q = Package(out)
            walker = native_copy.Walker(q)
            for name in ('SeqVar_ObjectList_0', 'SeqVar_ObjectList_1', 'SeqVar_ObjectList_8'):
                i = next(k for n, k in q.by_name.items() if n.endswith('.' + name))
                e = q.exports[i - 1]
                start = native_spawns.legacy_props.props_start(q.data, e, q.names) - e['off']
                refs = native_spawns._obj_list(walker, q.data[e['off']:e['off'] + e['size']], start)[2]
                names = [q.name(r).split('.')[-1] for r in refs if r > 0]
                self.assertIn(keep, names, name)
                self.assertIn(dust, names, name)


@unittest.skipUnless(INTRO and INTRO.exists(), NO_INTRO)
class IntroSkyranger(unittest.TestCase):
    def make(self, base, variant, **kw):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        dst = Path(d) / ('CIN_DropshipIntros_%s.upk' % variant)
        report = intro_copy.make(INTRO, dst, base, variant, **kw)
        return report, intro_copy.lighting.Package(dst), dst

    def test_the_place_goes_into_every_flight_place_of_the_map_and_no_other(self):
        place = ([1000.0, -2000.0, 4.0], 8192)
        before = {a['action']: a for m, v in kismet_links.intro_anchors(str(INTRO)).items() for a in v}
        # the Farm's three groups, the River's three, Street Hurricane Terror's one place saved as none
        for base, n in (('CsmallScout_Farm', 3), ('LSmallScout_River', 3), ('URB_StreetHurricane_Terror', 1)):
            with self.subTest(base=base):
                report, q, dst = self.make(base, 'X_Test', place=place, map_path=BAR,
                                           moves=[dict(index=0, frame=dict(old=[[0.0, 0.0, 0.0], 0], new=[[1.0, 0.0, 0.0], 0]))])
                found = kismet_links.intro_anchors(str(dst))
                self.assertEqual(len(report['placed']), n)
                self.assertEqual(len(found['X_Test']), n)
                for a in found['X_Test']:
                    self.assertEqual([round(v, 3) for v in a['location']], place[0])
                    self.assertEqual(a['rotation'][1], 8192)
                # (the place stands for the fill and the moves)
                self.assertNotIn('filled', report)
                self.assertNotIn('moved', report)
                placed = {r['action'] for r in report['placed']}
                for m, v in found.items():
                    for a in v:
                        if a['action'] not in placed:
                            self.assertEqual(a['location'], before[a['action']]['location'], (m, a['action']))

    def test_the_flight_is_written_behind_every_place_of_the_map_and_nothing_when_none_is_picked(self):
        report, q, dst = self.make('CsmallScout_Farm', 'X_Test', flight='05')
        self.assertEqual(sorted(r['new'] for r in report['flights']), ['CIN_PlayDS_05'] * 3)
        found = kismet_links.intro_anchors(str(dst))
        self.assertEqual({a['flight'] for a in found['X_Test']}, {'CIN_PlayDS_05'})
        self.assertEqual(intro_copy.flight_names(dst, [r['event'] for r in report['flights']]),
                         {r['event']: 'CIN_PlayDS_05' for r in report['flights']})
        # another map's place is left as it was (URB_Bar's flight, CIN_PlayDS_03, is its own)
        self.assertEqual(found['URB_Bar'][0]['flight'], 'CIN_PlayDS_03')
        # the River's groups 0 and 2 both play flight 08, each by an event of its own: each written
        report, q, dst = self.make('LSmallScout_River', 'X_Test', flight='01')
        self.assertEqual([r['old'] for r in report['flights']].count('CIN_PlayDS_08'), 2)
        report, q, _ = self.make('CsmallScout_Farm', 'X_Test')
        self.assertNotIn('flights', report)
        with self.assertRaises(ValueError):
            self.make('CsmallScout_Farm', 'X_Test', flight='09')

    def test_a_place_west_of_the_origin_on_the_command_line(self):
        # F-351: the Build passes the place as one word, which argparse reads though it starts with a minus
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        code = intro_copy.main([str(INTRO), str(d / 'CIN_DropshipIntros_X_Test.upk'), 'URB_Bar', 'X_Test',
                                '--place=-517,3815,-4.6,16384', '--report', str(d / 'r.json')])
        self.assertEqual(code, 0)
        r = json.loads((d / 'r.json').read_text(encoding='utf-8'))
        self.assertEqual([round(v, 3) for v in r['placed'][0]['new']['location']], [-517.0, 3815.0, -4.6])

    def test_the_end_names_the_copy_and_a_kept_ship_leaves_the_unload(self):
        report, q, dst = self.make('URB_Bar', 'URB_Bar_Test_2')
        names = {r['kind']: r['new'] for r in report['levels']}
        self.assertEqual(names, dict(unload=dst.stem, visibility=dst.stem))
        read = {a['kind']: a['names'][0][1] for a in intro_copy.level_actions(q)}
        self.assertEqual(read, dict(unload=dst.stem, visibility=dst.stem))
        # (a name ending in digits is written split, as the engine makes the streaming level's: base and number)
        self.assertEqual(intro_copy.split_name(dst.stem), (dst.stem[:-2], 3))
        self.assertEqual(intro_copy.split_name('CIN_PlayDS_01'), ('CIN_PlayDS_01', 0))
        report, q, dst = self.make('URB_Bar', 'URB_Bar_Test', unload=False)
        read = {a['kind']: a['names'][0][1] for a in intro_copy.level_actions(q)}
        self.assertEqual(read, dict(unload='CIN_DropshipIntros', visibility=dst.stem))
        report, q, dst = self.make('URB_Bar', 'URB_Bar_Test', levels=False)
        self.assertNotIn('levels', report)

    def test_a_two_landing_maps_groups_are_each_read_once(self):
        # Part A's read 5: a two-landing map's Compare Int sends group 1 by `A >= B`, read as no group before, so a move
        # of landing 0 moved group 1's place too
        found = kismet_links.intro_anchors(str(INTRO))
        for base in ('CAbductor_Cliffside', 'CSupplyShip_OverlookA', 'LAbductor_FarmOutskirts', 'LSupplyShip_ForestGrove',
                     'LSupplyShip_RockyGorge'):
            groups = sorted(a['group'] for a in found[base])
            self.assertEqual(groups, [0, 1], base)
        move = dict(index=0, frame=dict(old=[[0.0, 0.0, 0.0], 0], new=[[960.0, 0.0, 0.0], 0]))
        report, q, _ = self.make('CAbductor_Cliffside', 'X_Test', moves=[move])
        self.assertEqual([r['group'] for r in report['moved']], [0])

    def test_a_place_two_groups_share_is_the_lowest_groups(self):
        # (the Codex review, 6 December 2026) two outputs of the Compare Int to one place: Roadhouse sends groups 1
        # and 2 to its landing 1's by `A == B` and `A > B`, the Barrens groups 0 and 2 to landing 0's by `A < B` and
        # `A > B`; read as the first output's group, landing 1's move of Roadhouse found no place
        found = kismet_links.intro_anchors(str(INTRO))
        for base in ('CSmallScout_Roadhouse', 'CLrgScout_TheBarrens'):
            self.assertEqual(sorted(a['group'] for a in found[base]), [0, 1], base)
        move = dict(index=1, frame=dict(old=[[0.0, 0.0, 0.0], 0], new=[[960.0, 0.0, 0.0], 0]))
        report, q, _ = self.make('CSmallScout_Roadhouse', 'X_Test', moves=[move])
        self.assertEqual([r['group'] for r in report['moved']], [1])
        self.assertEqual(report['notFound'], [])

    def test_the_first_groups_place_alone(self):
        # (the Codex review) hidden and not set by hand, the first group's flight lands where the editor draws the
        # Skyranger, after the moves: the Farm's groups 1 and 2 keep theirs, moved with their landings
        before = {a['group']: a for a in kismet_links.intro_anchors(str(INTRO))['CsmallScout_Farm']}
        move = dict(index=1, frame=dict(old=[[0.0, 0.0, 0.0], 0], new=[[96.0, 0.0, 0.0], 0]))
        report, q, dst = self.make('CsmallScout_Farm', 'X_Test', first_place=([100.0, -200.0, 4.0], -16384), moves=[move])
        after = {a['group']: a for a in kismet_links.intro_anchors(str(dst))['X_Test']}
        self.assertEqual([r['group'] for r in report['placed']], [0])
        self.assertEqual([round(v, 3) for v in after[0]['location']], [100.0, -200.0, 4.0])
        self.assertEqual(after[0]['rotation'][1], -16384)
        self.assertEqual([round(v, 3) for v in after[1]['location']], [round(v + d, 3) for v, d in zip(before[1]['location'], (96, 0, 0))])
        self.assertEqual(after[2]['location'], before[2]['location'])

    def test_a_long_number_ends_the_variants_name(self):
        # (the Codex review) the engine splits a last number off a name only where it fits its 32-bit count: a longer
        # one stays in the name, and the copy is written
        self.assertEqual(intro_copy.split_name('River_202612061234'), ('River_202612061234', 0))
        self.assertEqual(intro_copy.split_name('River_2147483646'), ('River', 2147483647))
        self.assertEqual(intro_copy.split_name('River_2147483647'), ('River_2147483647', 0))
        report, q, dst = self.make('URB_Bar', 'River_202612061234')
        read = {a['kind']: a['names'][0][1] for a in intro_copy.level_actions(q)}
        self.assertEqual(read, dict(unload=dst.stem, visibility=dst.stem))

    def test_a_yaw_past_a_turn_is_written_as_its_turn(self):
        # (the Codex review) a place's yaw any number of turns round (valid in the project) goes into the package as
        # the same facing within one turn
        report, q, dst = self.make('URB_Bar', 'X_Test', place=([10.0, 20.0, 0.0], 2147483648 + 16384))
        a = kismet_links.intro_anchors(str(dst))['X_Test'][0]
        self.assertEqual(a['rotation'][1], 16384)
        report, q, dst = self.make('URB_Bar', 'X_Test', place=([10.0, 20.0, 0.0], -49152.4))
        self.assertEqual(kismet_links.intro_anchors(str(dst))['X_Test'][0]['rotation'][1], 16384)

    def test_a_packs_copy_gives_a_map_of_one_base_its_own_where_flights_or_ends_differ(self):
        report, q, a = self.make('URB_Bar', 'URB_Bar_A', flight='05')
        report_b, q, b = self.make('URB_Bar', 'URB_Bar_B', flight='06')
        event = report['flights'][0]['event']
        maps = [dict(base='URB_Bar', variant='URB_Bar_A', places={}, flights=intro_copy.flight_names(a, [event])),
                dict(base='URB_Bar', variant='URB_Bar_B', places={}, flights=intro_copy.flight_names(b, [event]))]
        with tempfile.TemporaryDirectory() as d:
            # (stage 2: B's flight differs from A's, so B gets a branch of its own, no longer a copy of its own)
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0001.upk', maps)
            self.assertEqual([c['variant'] for c in out['cases']], ['URB_Bar_A', 'URB_Bar_B'])
            self.assertEqual((out['left'], [o['variant'] for o in out['own']]), ([], ['URB_Bar_B']))
            self.assertEqual(out['flights'], [dict(event=event, flight='CIN_PlayDS_05', variants=['URB_Bar_A'])])
            self.assertEqual({r['new'] for r in out['levels']}, {'CIN_DropshipIntros_Pack_0001'})
            found = kismet_links.intro_anchors(out['copy'])
            self.assertEqual((found['URB_Bar_A'][0]['flight'], found['URB_Bar_B'][0]['flight']), ('CIN_PlayDS_05', 'CIN_PlayDS_06'))
            self.assertNotEqual(found['URB_Bar_A'][0]['action'], found['URB_Bar_B'][0]['action'])
            self.assertEqual(out['made'], 2)                 # (B's Set Location and its remote event)
            # the same flight shares the copy and its actions, and nothing is made
            same = [maps[0], dict(maps[1], flights=maps[0]['flights'])]
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0002.upk', same)
            self.assertEqual((len(out['cases']), out['own'], out['made']), (2, [], 0))
            # a kept ship's end and an unloaded one: a switch on the map's name picks each one's
            kept = [maps[0], dict(maps[0], variant='URB_Bar_C', unload=False)]
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0003.upk', kept)
            self.assertEqual([c['variant'] for c in out['cases']], ['URB_Bar_A', 'URB_Bar_C'])
            self.assertEqual([(c['variant'], c['to']) for c in out['ends']['cases']],
                             [('URB_Bar_A', 'SeqAct_MultiLevelStreaming_1'), ('URB_Bar_C', None)])
            self.assertEqual({r['new'] for r in out['levels']}, {'CIN_DropshipIntros_Pack_0003'})


@unittest.skipUnless(INTRO and INTRO.exists(), NO_INTRO)
class IntroChain(unittest.TestCase):
    """Stage 2 (F2, F3; F-356): the chain written in front of a map's case (intro_chain.write_chain), read back by
    kismet_links; the end that puts the ship at the Skyranger place (write_end); a pack's copy with a chain for each map."""
    Z = [dict(zone='b', box=[0.0, 500.0, 0.0, 500.0, 96.25, 96.75], location=[100.0, 200.0, 0.0], yaw=16384, flight='05'),
         dict(zone='c', box=[-1000.0, -500.0, 2000.0, 2600.0, 64.25, 64.75], location=[-700.0, 2000.0, 4.0], yaw=0)]
    BOX_B, BOX_C = [0.0, 500.0, 0.0, 500.0, 96.25, 96.75], [-1000.0, -500.0, 2000.0, 2600.0, 64.25, 64.75]

    def make(self, base, variant, **kw):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        dst = Path(d) / ('CIN_DropshipIntros_%s.upk' % variant)
        report = intro_copy.make(INTRO, dst, base, variant, **kw)
        return report, intro_copy.lighting.Package(dst), dst

    def zones(self, chain):
        return [(z['box'], [round(v, 3) for v in z['location']], z['rotation'][1], z['flight']) for z in chain['zones']]

    def tampered(self, src, change, name='Tampered'):
        """A copy of the package at `src` with change(g, p, w, at) made to it (g a grower over it, p the package, w a
        walker, at(name) an export's index and the offset of its properties), written beside it as <stem>_<name>."""
        p = intro_copy.lighting.Package(src)
        g = package_grow.Grower(str(src))
        w = native_copy.Walker(p, g)
        by = {n.split('.')[-1]: i for n, i in p.by_name.items() if '.Main_Sequence.' in n}

        def at(name):
            i = by[name]
            e = p.exports[i - 1]
            return i, intro_chain.legacy_props.props_start(p.data, e, p.names) - e['off']
        change(g, p, w, at)
        out = Path(src).with_name('%s_%s.upk' % (Path(src).stem, name))
        g.write(str(out))
        return out

    def relinked(self, g, p, at, name, links):
        """Op `name`'s outputs {index: [(op, input index)]} made those links, in the grower `g`."""
        nodes = intro_chain.Nodes.__new__(intro_chain.Nodes)
        nodes.p, nodes.g, nodes.t = p, g, intro_chain.Tags(g)
        i, start = at(name)
        data = bytearray(g.export_data(i))
        for k, targets in links.items():
            data = nodes.links_of(data, start, k, targets)
        g.relocate(i, bytes(data))

    def bounded(self, fn, seconds=20):
        """fn() run with a time limit: its value, or the exception it raised (a call still running fails the test)."""
        got = {}

        def run():
            try:
                got['value'] = fn()
            except Exception as error:          # (handed back to the test)
                got['error'] = error
        t = threading.Thread(target=run, daemon=True)
        t.start()
        t.join(seconds)
        self.assertFalse(t.is_alive(), 'still running after %d seconds' % seconds)
        return got.get('error', got.get('value'))

    def test_a_one_landing_map(self):
        report, q, dst = self.make('URB_Bar', 'X_Test', chain=self.Z, flight='07')
        found = kismet_links.intro_chains(str(dst))
        self.assertEqual(list(found), ['X_Test'])
        c = found['X_Test']
        # XCOM's Get Extraction Volume into an object variable, its place read, X, Y and Z told against each zone's box
        # in turn (F-356)
        by = {n.split('.')[-1]: i for n, i in q.by_name.items()}
        self.assertEqual((q.cls(by[c['head']]), q.cls(by[c['volume']]), q.cls(by[c['read']])),
                         ('SeqAct_GetExtractionVolume', 'SeqVar_Object', 'SeqAct_GetLocationAndRotation'))
        self.assertEqual(self.zones(c), [(self.BOX_B, [100.0, 200.0, 0.0], 16384, 'CIN_PlayDS_05'),
                                         (self.BOX_C, [-700.0, 2000.0, 4.0], 0, 'CIN_PlayDS_07')])
        # its one variable link as the class's defaults have it, written; its class imported from XComGame, once
        links = q.structs(q.own(by[c['head']], 'VariableLinks'))
        self.assertEqual([str(r[('PropertyName', 0)]['value']) for r in links], ['ExtractionVolume'])
        self.assertIn(b'ExtractionVolume\x00', bytes(links[0][('LinkDesc', 0)]['value']))
        imported = [im for im in q.imports if im['name'] == 'SeqAct_GetExtractionVolume' and im['cls'] == 'Class']
        self.assertEqual(len(imported), 1)
        self.assertEqual(q.imports[-imported[0]['outer'] - 1]['name'], 'XComGame')
        # no zone held: the case's own Set Location (the Skyranger place, its flight)
        anchors = kismet_links.intro_anchors(str(dst))['X_Test']
        self.assertEqual([(a['action'], a['flight']) for a in anchors], [(c['fallback'], 'CIN_PlayDS_07')])
        self.assertEqual(c['fallback'], report['chain'][0]['fallback'])
        # what was added: an object, a vector and three floats, the three Get nodes, and eight nodes a zone (six
        # compares, its Set Location and its remote event), each under Main_Sequence and listed in it
        p = intro_copy.lighting.Package(INTRO)
        self.assertEqual(len(q.exports), len(p.exports) + 8 + 8 * 2)
        seq = next(i for n, i in q.by_name.items() if n.endswith('.Main_Sequence') and q.cls(i) == 'Sequence')
        raw = q.own(seq, 'SequenceObjects')
        listed = set(struct.unpack_from('<%di' % struct.unpack_from('<i', raw)[0], raw, 4))
        new = set(range(len(p.exports) + 1, len(q.exports) + 1))
        self.assertLessEqual(new, listed)
        self.assertEqual({q.own(i, 'ParentSequence') for i in new}, {seq})
        self.assertEqual(sorted(q.cls(i) for i in new).count('SeqCond_CompareFloat'), 12)
        # the vector's saved place is far off any map, so no volume read falls through
        vector = next(i for i in new if q.cls(i) == 'SeqVar_Vector')
        self.assertEqual([float(v) for v in q.own(vector, 'VectValue')], list(intro_chain.NOWHERE))
        # every other map's case is as it was
        self.assertNotIn('URB_Bar', found)
        self.assertEqual(kismet_links.intro_anchors(str(dst))['CsmallScout_Farm'],
                         kismet_links.intro_anchors(str(INTRO))['CsmallScout_Farm'])

    def test_a_three_landing_map(self):
        report, q, dst = self.make('CsmallScout_Farm', 'X_Test', chain=self.Z[1:])
        c = kismet_links.intro_chains(str(dst))['X_Test']
        by = {n.split('.')[-1]: i for n, i in q.by_name.items()}
        # no zone held: the Compare Int of the group, its three places as they were
        self.assertEqual(q.cls(by[c['fallback']]), 'SeqCond_CompareInt')
        self.assertEqual(sorted(a['group'] for a in kismet_links.intro_anchors(str(dst))['X_Test']), [0, 1, 2])
        # a zone with no flight of its own plays the map's landing 1's (group 0's: the Farm's 02)
        self.assertEqual(self.zones(c), [(self.BOX_C, [-700.0, 2000.0, 4.0], 0, 'CIN_PlayDS_02')])

    def test_the_end_puts_a_kept_ship_at_the_skyranger_place(self):
        report, q, dst = self.make('URB_Bar', 'X_Test', chain=self.Z[:1], end=([9.0, 8.0, 7.0], 100), unload=False)
        e = report['end']
        self.assertEqual((e['after'], e['cut']), ('SeqAct_ModifyProperty_2', 'SeqAct_MultiLevelStreaming_1'))
        self.assertEqual(intro_chain.copy_end(dst), dict(location=[9.0, 8.0, 7.0], yaw=100))
        by = {n.split('.')[-1]: i for n, i in q.by_name.items()}
        self.assertEqual(q.own(by[e['setLocation']], 'RotationValue')[1], 100)
        # no chain, no end: the flight lands at the place already
        report, q, dst = self.make('URB_Bar', 'X_Test', end=([9.0, 8.0, 7.0], 100))
        self.assertNotIn('end', report)
        self.assertIsNone(intro_chain.copy_end(dst))
        # and the copy's chain read back as write_chain takes it
        report, q, dst = self.make('URB_Bar', 'X_Test', chain=self.Z, flight='07')
        self.assertEqual(intro_chain.copy_chain(dst, 'X_Test'),
                         [dict(box=z['box'], location=z['location'], yaw=z['yaw'], event='CIN_PlayDS_%s' % (z.get('flight') or '07'))
                          for z in self.Z])

    def test_a_copy_that_reads_back_otherwise_is_not_kept(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        with mock.patch.object(kismet_links, 'intro_chains', return_value={}):
            with self.assertRaises(ValueError):
                intro_copy.make(INTRO, d / 'CIN_DropshipIntros_X_Test.upk', 'URB_Bar', 'X_Test', chain=self.Z)
        self.assertFalse((d / 'CIN_DropshipIntros_X_Test.upk').exists())

    def test_the_command_line(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / 'chain.json').write_text(json.dumps(self.Z), encoding='utf-8')
        # (a place west of the origin, as the Build gives it: one word)
        code = intro_copy.main([str(INTRO), str(d / 'CIN_DropshipIntros_X_Test.upk'), 'URB_Bar', 'X_Test', '--keep-ship',
                                '--place=-517,3815,-4.6,16384', '--chain', str(d / 'chain.json'), '--end=-517,3815,-4.6,16384',
                                '--report', str(d / 'r.json')])
        self.assertEqual(code, 0)
        r = json.loads((d / 'r.json').read_text(encoding='utf-8'))
        self.assertEqual((len(r['chain'][0]['zones']), r['end']['location'], r['end']['yaw']), (2, [-517.0, 3815.0, -4.6], 16384))
        self.assertEqual([round(v, 3) for v in r['placed'][0]['new']['location']], [-517.0, 3815.0, -4.6])

    def test_a_packs_copy_gives_each_map_its_chain_and_end(self):
        ra, _, a = self.make('URB_Bar', 'URB_Bar_A', chain=self.Z[:1], flight='05', unload=False, end=([9.0, 8.0, 7.0], 100))
        rb, _, b = self.make('URB_Bar', 'URB_Bar_B', chain=self.Z[1:], flight='06')
        event = rb['flights'][0]['event']
        maps = [dict(base='URB_Bar', variant='URB_Bar_A', places={}, flights=intro_copy.flight_names(a, [event]), unload=False,
                     chain=intro_chain.copy_chain(a, 'URB_Bar_A'), end=intro_chain.copy_end(a)),
                dict(base='URB_Bar', variant='URB_Bar_B', places={}, flights=intro_copy.flight_names(b, [event]),
                     chain=intro_chain.copy_chain(b, 'URB_Bar_B'), end=intro_chain.copy_end(b))]
        with tempfile.TemporaryDirectory() as d:
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0001.upk', maps)
            self.assertEqual(([c['variant'] for c in out['cases']], out['left']), (['URB_Bar_A', 'URB_Bar_B'], []))
            self.assertEqual([c['variant'] for c in out['chains']], ['URB_Bar_A', 'URB_Bar_B'])
            found = kismet_links.intro_chains(out['copy'])
            self.assertEqual(self.zones(found['URB_Bar_A']), [(self.BOX_B, [100.0, 200.0, 0.0], 16384, 'CIN_PlayDS_05')])
            self.assertEqual(self.zones(found['URB_Bar_B']), [(self.BOX_C, [-700.0, 2000.0, 4.0], 0, 'CIN_PlayDS_06')])
            # B's flight differs from A's: its chain falls through to a Set Location of its own, playing its flight
            anchors = kismet_links.intro_anchors(out['copy'])
            self.assertEqual([(a['action'], a['flight']) for a in anchors['URB_Bar_B']], [(found['URB_Bar_B']['fallback'], 'CIN_PlayDS_06')])
            self.assertNotEqual(found['URB_Bar_A']['fallback'], found['URB_Bar_B']['fallback'])
            # A's end puts its ship at its place; B's unloads the intro
            self.assertEqual([c['variant'] for c in out['ends']['cases']], ['URB_Bar_A', 'URB_Bar_B'])
            self.assertEqual(out['ends']['cases'][1]['to'], 'SeqAct_MultiLevelStreaming_1')
            self.assertEqual(out['made'], 8 + 8 + 8 + 8 + 2 + 1 + 1)   # (two heads, a zone each, B's branch, the switch, A's end)
            # (the Codex review) the switch of ends is no landing: A's end's Set Location was read as a second landing of A's
            self.assertEqual([x['action'] for x in anchors['URB_Bar_A']], [found['URB_Bar_A']['fallback']])
            # the switch of ends read back output by output: A's output and B's swapped is refused (the Codex review)
            p = intro_copy.lighting.Package(INTRO)
            self.assertTrue(intro_copy.check_pack_copy(Path(out['copy']), p, out))

            def swapped(g, q, w, at):
                i, start = at(out['ends']['switch'])
                data = bytes(g.export_data(i))
                self.relinked(g, q, at, out['ends']['switch'], {0: intro_chain.output_targets(w, data, start, 1),
                                                                1: intro_chain.output_targets(w, data, start, 0)})
            with self.assertRaises(ValueError):
                intro_copy.check_pack_copy(self.tampered(out['copy'], swapped), p, out)

    def test_a_case_whose_place_saves_no_location_or_no_turn(self):
        # (the Codex review, 6 December 2026) Street Hurricane Terror's case saves no LocationValue (F-106; stage 1 adds
        # one to the copy), Marshlands' group 0 no RotationValue: the Build failed with "saves no place to clone". Each
        # zone's clone writes both, with the pitch and roll its template saves, else none
        p = intro_copy.lighting.Package(INTRO)
        by = {n.split('.')[-1]: i for n, i in p.by_name.items() if '.Main_Sequence.' in n}
        self.assertIsNone(p.own(by['SeqAct_SetLocation_34'], 'LocationValue'))
        self.assertIsNone(p.own(by['SeqAct_SetLocation_132'], 'RotationValue'))
        for base, kw in (('URB_StreetHurricane_Terror', dict(place=([1000.0, -2000.0, 4.0], 8192))),
                         ('URB_StreetHurricane_Terror', {}), ('CSmallScout_Marshlands', {})):
            with self.subTest(base=base, placed='place' in kw):
                report, q, dst = self.make(base, 'X_Test', chain=self.Z, end=([9.0, 8.0, 7.0], 100), unload=False, **kw)
                c = kismet_links.intro_chains(str(dst))['X_Test']
                self.assertEqual([z[:3] for z in self.zones(c)], [(self.BOX_B, [100.0, 200.0, 0.0], 16384),
                                                                   (self.BOX_C, [-700.0, 2000.0, 4.0], 0)])
                self.assertEqual(c['zones'][0]['flight'], 'CIN_PlayDS_05')
                self.assertEqual(intro_chain.copy_end(dst), dict(location=[9.0, 8.0, 7.0], yaw=100))
        # (Marshlands' group 0 saves no turn: its clones none but the yaw)
        self.assertEqual([z['rotation'] for z in c['zones']], [[0, 16384, 0], [0, 0, 0]])

    def test_a_yaw_past_a_turn_in_the_chain_and_the_end(self):
        # (the Codex review) a saved hand yaw any number of turns round (2147483648 is none) went into a zone's clone or
        # the end raw, past what the package's signed numbers hold: each is written as its turn, as stage 1 writes it
        zones = [dict(self.Z[0], yaw=2147483648 + 16384), dict(self.Z[1], yaw=-49152)]
        report, q, dst = self.make('URB_Bar', 'X_Test', chain=zones, end=([9.0, 8.0, 7.0], 2147483648 + 100), unload=False)
        self.assertEqual([z['rotation'][1] for z in kismet_links.intro_chains(str(dst))['X_Test']['zones']], [16384, 16384])
        self.assertEqual([z['yaw'] for z in report['chain'][0]['zones']], [16384, 16384])
        self.assertEqual((report['end']['yaw'], intro_chain.copy_end(dst)['yaw']), (100, 100))
        # and a pack's switch of ends, a kept ship's Set Location
        maps = [dict(base='URB_Bar', variant='URB_Bar_A', unload=False, end=dict(location=[9.0, 8.0, 7.0], yaw=2147483648 + 100)),
                dict(base='URB_Bar', variant='URB_Bar_B')]
        with tempfile.TemporaryDirectory() as d:
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0001.upk', maps)
            q = intro_copy.lighting.Package(out['copy'])
            by = {n.split('.')[-1]: i for n, i in q.by_name.items() if '.Main_Sequence.' in n}
            sl = out['ends']['cases'][0]['to']
            self.assertEqual((q.cls(by[sl]), q.own(by[sl], 'RotationValue')[1], out['ends']['cases'][0]['yaw']),
                             ('SeqAct_SetLocation', 100, 100))

    def test_a_packs_map_that_keeps_the_intros_own_flight(self):
        # (the Codex review) the first of two maps of one base plays flight 05, the second the intro's own: the second's
        # branch took its remote event's flight from the copy, where the first's was written already, and played 05
        stock = kismet_links.intro_anchors(str(INTRO))
        for base in ('URB_Bar', 'CsmallScout_Farm'):
            with self.subTest(base=base):
                report, _, a = self.make(base, 'X_A', flight='05')
                events = [r['event'] for r in report['flights']]
                maps = [dict(base=base, variant='X_A', flights=intro_copy.flight_names(a, events)), dict(base=base, variant='X_B')]
                with tempfile.TemporaryDirectory() as d:
                    out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0001.upk', maps)
                    self.assertEqual([o['variant'] for o in out['own']], ['X_B'])
                    found = kismet_links.intro_anchors(out['copy'])
                self.assertEqual({x['flight'] for x in found['X_A']}, {'CIN_PlayDS_05'})
                self.assertEqual(sorted((x['group'] or 0, x['flight']) for x in found['X_B']),
                                 sorted((x['group'] or 0, x['flight']) for x in stock[base]))
                self.assertNotIn('CIN_PlayDS_05', {x['flight'] for x in stock[base]})

    def test_the_ends_place_is_told_within_a_hundredth(self):
        # (the Codex review) 100.015 is saved as 100.01499938964844: rounded to hundredths the two differed, and a good
        # copy was thrown away
        report, q, dst = self.make('URB_Bar', 'X_Test', chain=self.Z[:1], end=([100.015, 8.0, 7.0], 100), unload=False)
        self.assertTrue(intro_chain.check_copy(dst, 'X_Test', report['chain'], report['end']))
        for wrong in (dict(location=[100.03, 8.0, 7.0]), dict(yaw=101)):
            with self.subTest(**wrong), self.assertRaises(ValueError):
                intro_chain.check_copy(dst, 'X_Test', report['chain'], dict(report['end'], **wrong))

    def test_a_read_of_another_vector_is_refused(self):
        # (the Codex review) Get Vector Components' Input Vector is the vector Get Location and Rotation writes: one
        # cleared, or one of another variable, read back as the same chain
        report, q, dst = self.make('URB_Bar', 'X_Test', chain=self.Z[:1])
        c = kismet_links.intro_chains(str(dst))['X_Test']
        by = {n.split('.')[-1]: i for n, i in q.by_name.items() if '.Main_Sequence.' in n}
        comps = next(n for n, i in by.items() if q.cls(i) == 'SeqAct_GetVectorComponents')

        def unlinked(to):
            def change(g, p, w, at):
                i, start = at(comps)
                data = bytearray(g.export_data(i))
                links, size = intro_chain.array_at(w, data, start, 'VariableLinks')
                a, b = intro_chain.elements(w, data, links, size)[0]
                v = next(v for prop, _, _, v, _ in w.walk(bytes(data), a, b) if prop == 'LinkedVariables[0]')
                self.assertEqual(struct.unpack_from('<i', data, v + 4)[0], by[c['vector']])
                struct.pack_into('<i', data, v + 4, to)
                g.relocate(i, bytes(data))
            return change
        for to in (0, by[c['x']]):
            with self.subTest(to=to):
                bad = self.tampered(dst, unlinked(to), 'To%d' % to)
                with self.assertRaises(ValueError):
                    kismet_links.intro_chains(str(bad))
                with self.assertRaises(ValueError):
                    intro_chain.check_copy(bad, 'X_Test', report['chain'])

    def test_a_chain_that_loops_back_is_refused_not_walked_for_ever(self):
        # (the Codex review) a zone's misses that lead back to its first compare: both walkers went round for ever
        report, q, dst = self.make('URB_Bar', 'X_Test', chain=self.Z[:1])
        compares = report['chain'][0]['zones'][0]['compares']
        by = {n.split('.')[-1]: i for n, i in q.by_name.items() if '.Main_Sequence.' in n}

        def looped(g, p, w, at):
            for k, name in enumerate(compares):
                miss = intro_chain.OUTPUTS.index('A < B' if k % 2 == 0 else 'A > B')
                self.relinked(g, p, at, name, {miss: [(by[compares[0]], 0)]})
        bad = self.tampered(dst, looped)
        self.assertIsInstance(self.bounded(lambda: kismet_links.intro_chains(str(bad))), ValueError)
        got = self.bounded(lambda: kismet_links.intro_anchors(str(bad)))
        self.assertIsInstance(got, dict)
        self.assertNotIn('X_Test', got)
        self.assertEqual(got['CsmallScout_Farm'], kismet_links.intro_anchors(str(INTRO))['CsmallScout_Farm'])


@unittest.skipUnless(FASTROPE and FASTROPE.exists(), NO_FASTROPE)
class FastropeEnd(unittest.TestCase):
    def test_the_fast_rope_intros_end_names_its_copy(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        dst = Path(d) / 'CIN_FastropeIntros_URB_PoliceStation_X.upk'
        report = intro_copy.make(FASTROPE, dst, 'URB_PoliceStation', 'URB_PoliceStation_X')
        self.assertEqual({r['kind']: r['new'] for r in report['levels']}, dict(unload=dst.stem, visibility=dst.stem))



if __name__ == '__main__':
    unittest.main()
