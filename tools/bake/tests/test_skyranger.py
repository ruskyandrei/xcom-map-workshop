"""The map's one Skyranger in the Build (the Skyranger place plan, stage 1: native_spawns.py skyranger_move,
share_skyranger, taken_out; intro_copy.py place_all, set_flights, name_levels, pack_copy; kismet_links.py
intro_anchors' groups), on the configured install's maps (skipped without them)."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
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

    def test_a_packs_copy_keeps_maps_of_one_base_apart_where_flights_or_ends_differ(self):
        report, q, a = self.make('URB_Bar', 'URB_Bar_A', flight='05')
        report_b, q, b = self.make('URB_Bar', 'URB_Bar_B', flight='06')
        event = report['flights'][0]['event']
        maps = [dict(base='URB_Bar', variant='URB_Bar_A', places={}, flights=intro_copy.flight_names(a, [event])),
                dict(base='URB_Bar', variant='URB_Bar_B', places={}, flights=intro_copy.flight_names(b, [event]))]
        with tempfile.TemporaryDirectory() as d:
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0001.upk', maps)
            self.assertEqual([c['variant'] for c in out['cases']], ['URB_Bar_A'])
            self.assertIn('another flight', out['left'][0]['why'])
            self.assertEqual(out['flights'], [dict(event=event, flight='CIN_PlayDS_05', variants=['URB_Bar_A'])])
            self.assertEqual({r['new'] for r in out['levels']}, {'CIN_DropshipIntros_Pack_0001'})
            # the same flight shares the copy; a kept ship's end keeps a copy of its own
            same = [maps[0], dict(maps[1], flights=maps[0]['flights'])]
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0002.upk', same)
            self.assertEqual(len(out['cases']), 2)
            kept = [maps[0], dict(maps[0], variant='URB_Bar_C', unload=False)]
            out = intro_copy.pack_copy(INTRO, Path(d) / 'CIN_DropshipIntros_Pack_0003.upk', kept)
            self.assertEqual([c['variant'] for c in out['cases']], ['URB_Bar_A'])
            self.assertIn('stays on the map', out['left'][0]['why'])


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
