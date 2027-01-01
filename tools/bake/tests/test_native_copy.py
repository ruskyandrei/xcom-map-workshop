"""A copy of a placed piece as new exports of the map (native_copy.py, baker step L4), on the bar."""
import contextlib
import io
import os
from pathlib import Path
import struct
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import native_copy  # noqa: E402
import lighting_records as lighting  # noqa: E402
import lightmap_fields  # noqa: E402
import package_grow  # noqa: E402
import piece_flags  # noqa: E402   (on the path native_copy gives)
import relight  # noqa: E402
import seed_map  # noqa: E402
import shadowmaps  # noqa: E402
import world_links  # noqa: E402
import decomp  # noqa: E402   (on the path native_copy gives)

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import fixtures  # noqa: E402

class OriginalLadders(unittest.TestCase):
    def test_stacked_climbs_share_one_priority_and_keep_unrelated_order(self):
        import ladder_rebuild as lr
        foot, middle, top = (0, 0, 0), (1, 0, 3), (2, 0, 6)
        climbs = {a: dict(foot=f, top=t, stored=(True, True)) for a, f, t in
                  [(1, foot, middle), (2, middle, top), (3, foot, middle)]}
        order = {foot: 0, top: 1, middle: 2}
        self.assertEqual(lr.priorities(climbs, order, {1, 3}), [top, middle])
        self.assertEqual(lr.priorities(climbs, {top: 0, middle: 1, foot: 2}, {1, 2, 3}), [])
        self.assertEqual(lr.priorities(climbs, order, {2}), [])

    def test_top_only_never_widens_the_queue_and_missing_stored_links_need_a_foot(self):
        import ladder_rebuild as lr
        foot, top = (4, 3, 0), (4, 4, 3)
        row = dict(top=top, foot=foot, stored=(True, True))
        self.assertEqual(lr.after(row, {top: 0}), (True, False))
        self.assertEqual(lr.priorities({8: row}, {top: 0}, {8}), [])
        row['stored'] = (False, False)
        self.assertEqual(lr.after(row, {}), (False, False))
        self.assertEqual(lr.after(row, {foot: 0}), (True, True))
        self.assertEqual(lr.priorities({8: row}, {foot: 0, top: 1}, {8}), [top])


# URB_Bar as shipped: XCOM_BAR_UPK, else the LWR install's (tools/viewer/settings.py); without it the tests skip
BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
# a map with no trigger volume at all (F-59), from the LWR install
POLICE, NO_POLICE = labpaths.test_file('XCOM_POLICE_UPK', labpaths.lwr_cooked('URB_PoliceStation.upk'),
                                       'URB_PoliceStation.upk')
# a map whose first fallback volumes (camera blocking volumes) have no brush (F-67), from the LWR install
DEMOLITION, NO_DEMOLITION = labpaths.test_file('XCOM_DEMOLITION_UPK', labpaths.lwr_cooked('URB_Demolition_EWI.upk'),
                                               'URB_Demolition_EWI.upk')
# a map whose only plain volume with a brush of the fallback classes is its lightmass importance volume (F-77)
INTRO, NO_INTRO = labpaths.install_map('Act1_IntroLevel')
# a map with diagonal cover: the crashed small scout's eight slanted corners (F-149)
FARM, NO_FARM = labpaths.install_map('CsmallScout_Farm')
# the blank map, lit by one baked (not dominant) directional light (EXP-79 run D)
BLANK, NO_BLANK = labpaths.test_file('XCOM_BLANK_UPK', labpaths.lwr_cooked('CB2_MP_Blank.upk'), 'CB2_MP_Blank.upk')
PL = native_copy.PL


def relight_args(cmd):
    """The relight's command line `cmd` (relight_command's) parsed as relight.py parses it, its @FILE read: while the
    file is there."""
    return relight.arguments().parse_args([str(c) for c in cmd[4:]])


DEMO, NO_DEMO = labpaths.install_map('DEMO_SonOfFacemelt')


OUTSKIRTS, NO_OUTSKIRTS = labpaths.install_map('LAbductor_FarmOutskirts')


class ComponentImports(unittest.TestCase):
    @staticmethod
    def reader(*names):
        # Nested XComGame and a non-package of the right name don't qualify.
        return types.SimpleNamespace(exports=[dict(outer=1), dict(outer=0)] + [dict(outer=0) for _ in names],
                                     cls=lambda i: 'StaticMeshActor' if i == 2 else 'Package',
                                     name=mock.Mock(side_effect=lambda i: 'XComGame' if i <= 2 else names[i - 3]))

    def test_ground_and_volumes_share_one_scan_per_reader_and_prefer_even_late_imports(self):
        import frac_walls
        g = mock.Mock(entries=[mock.Mock(), mock.Mock()])
        g.find_import.return_value = None
        g.add_import.side_effect = range(-1, -13, -1)
        p = self.reader('Other', 'XComGame')
        self.assertEqual(native_copy.component_imports(g, p, 'Volume', 'BrushComponent'), (-1, -3))
        frac_walls.retype_ground_copy(g, p, 2, 1, 2)
        self.assertEqual(p.name.call_count, 2)
        self.assertEqual(g.add_import.call_args_list, [
            mock.call('Core', 'Class', 4, 'Volume'), mock.call('XComGame', 'Volume', 4, 'Default__Volume'),
            mock.call('Engine', 'BrushComponent', -2, 'BrushComponent0'),
            mock.call('Core', 'Class', 4, 'XComLevelActor'),
            mock.call('XComGame', 'XComLevelActor', 4, 'Default__XComLevelActor'),
            mock.call('Engine', 'StaticMeshComponent', -5, 'StaticMeshComponent0')])
        g.entries[0].put.assert_called_once_with('<i', 0, -4)
        g.entries[1].put.assert_called_once_with('<i', 20, -6)
        native_copy.component_imports(g, self.reader('XComGame'), 'Volume', 'BrushComponent')
        self.assertEqual(g.add_import.call_args_list[-3].args[2], 3)
        g.find_import.return_value = -20
        native_copy.component_imports(g, p, 'Volume', 'BrushComponent')
        self.assertEqual(g.add_import.call_args_list[-3].args[2], -20)
        self.assertEqual(g.find_import.call_args_list, 4 * [mock.call('Package', 'XComGame', 0)])

    def test_missing_or_ambiguous_export_cannot_supply_a_class(self):
        g = mock.Mock()
        g.find_import.return_value = None
        for p in (self.reader('Other'), self.reader('XComGame', 'XComGame')):
            with self.assertRaisesRegex(ValueError, 'no XComGame package to import the volume class from'):
                native_copy.component_imports(g, p, 'Volume', 'BrushComponent', 'the volume class')
        g.add_import.assert_not_called()


@unittest.skipUnless(OUTSKIRTS and OUTSKIRTS.exists() and BAR and BAR.exists(), NO_OUTSKIRTS)
class FillsTiles(unittest.TestCase):
    """KB-43: the tile build's occupancy counts a piece by its walking whatever its collision. LAbductor_FarmOutskirts's
    corn (XComLevelActor_419: bCollideActors and CollideActors off, walking on, a BodySetup) touches the tiles, so its
    copy seeds them and its delete rebuilds them; asked to stop blocking walking, or a sky dome (walking off), not.
    tile_world counts the corn for occupancy only: the world traces meet none of it."""

    def test_the_corn_fills_its_tiles_and_a_sky_dome_none(self):
        import piece_flags
        import tile_world
        farm, bar = lighting.Package(OUTSKIRTS), lighting.Package(BAR)
        corn = farm.by_name[PL + 'XComLevelActor_419']
        self.assertFalse(native_copy.collides(farm, corn))
        self.assertTrue(piece_flags.fills_tiles(farm, corn))
        self.assertTrue(native_copy.touches_tiles(farm, corn))
        self.assertFalse(native_copy.touches_tiles(farm, corn, walking=False))
        dome = bar.by_name[PL + 'XComLevelActor_63']
        self.assertFalse(native_copy.touches_tiles(bar, dome))
        self.assertTrue(native_copy.touches_tiles(bar, bar.by_name[PL + 'XComLevelActor_10']))
        (piece,) = tile_world.World(farm, include=lambda a: a == corn).pieces
        self.assertTrue(piece.occupancy)
        self.assertEqual((piece.box_solids, piece.line_solids, piece.engine_box), ([], [], []))


class StreamTileEdits(unittest.TestCase):
    def test_an_added_array_seeds_its_new_place_and_a_deleted_one_rebuilds_its_old_place_only(self):
        # the EXALT missions plan, Part F (stream_copy.tile_boxes): an added array has no old box, a deleted one no new box;
        # a moved one both. Each end with a box gets its rebuild; an end with none is left (it crashed the Build before)
        old_box, new_box = [0, 80, 0, 80, -32, 88], [960, 1040, 0, 80, -32, 88]
        hid, added = [], []
        hide = lambda g, p, box: (hid.append(box), dict(tiles=[0, 0, 0, 0, 0, 1], volume=dict(export=10 + len(hid))))[1]  # noqa: E731
        add = lambda g, p, box: (added.append(box), dict(tiles=[10, 10, 0, 0, 0, 1], seeded=2, volume=dict(export=20 + len(added))))[1]  # noqa: E731
        tiles = [dict(stream='L', actor='XComRadarArrayActor_3_copy1', old=None, new=new_box),
                 dict(stream='L', actor='XComRadarArrayActor_0', old=old_box, new=None),
                 dict(stream='L', actor='XComRadarArrayActor_2', old=old_box, new=new_box)]
        with mock.patch.object(native_copy, 'hide_tiles', hide), mock.patch.object(native_copy, 'add_tiles_box', add):
            record, volumes = native_copy.stream_tile_edits(None, None, tiles)
        self.assertEqual((hid, added), ([old_box, old_box], [new_box, new_box]))
        self.assertEqual([(r['actor'], r['old'], r['new'], r['seeded']) for r in record],
                         [('XComRadarArrayActor_3_copy1', None, [10, 10, 0, 0, 0, 1], 2),
                          ('XComRadarArrayActor_0', [0, 0, 0, 0, 0, 1], None, 0),
                          ('XComRadarArrayActor_2', [0, 0, 0, 0, 0, 1], [10, 10, 0, 0, 0, 1], 2)])
        self.assertEqual(volumes, [21, 11, 12, 22])
        self.assertEqual(native_copy.stream_tile_edits(None, None, ()), ([], []))


@unittest.skipUnless(DEMO and DEMO.exists(), NO_DEMO)
class NothingToRelight(unittest.TestCase):
    def test_a_landing_moved_with_no_piece_that_has_a_mesh_starts_no_relight(self):
        # KB-2's guard: DEMO_SonOfFacemelt's landing has no drop zone frame and no grounded Skyranger, so moved it gives
        # the relight nothing to relight, which refused ('--receivers-near needs an edit'); the variant is the edited
        # map with its own lighting, and the records say so
        import scene_metadata
        import spawns
        p = lighting.Package(DEMO)
        landing = scene_metadata.landing_metadata(p)[0]
        self.assertFalse({a['role'] for a in landing['actors']} & {'frame'})
        self.assertIsNone(landing['skyranger'])
        own = spawns.fit_zone(landing['actors'], native_copy.level_grid(p)['oz'])
        moved = dict(own, id='moved', ew=True, location=[own['location'][0] + 384] + own['location'][1:])
        started = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(native_copy.subprocess, 'run',
                                                                   lambda *a, **k: started.append(a)):
            m = native_copy.build(native_copy.BuildState(DEMO, d, 'DemoLz', [], bake=True, cache='DemoLz_Lighting',
                                                         landing_zones=dict(zones=[moved], own=[0], ownLandings=1)))
            rec = __import__('json').loads((Path(d) / 'DemoLz.relight.json').read_text(encoding='utf-8'))
            self.assertTrue((Path(d) / 'DemoLz.upk').is_file())
            q = lighting.Package(Path(d) / 'DemoLz.upk')
            moved_actors = [a for move in m['nativeCopies']['landings'] for a in move['actors'] if not a.get('skipped')]
            self.assertTrue(moved_actors)
            for a in moved_actors:
                self.assertFalse(native_copy.has_mesh(q, q.by_name[a['path']]), a['path'])
        self.assertEqual(started, [])
        self.assertEqual((m['lightingUnchanged'], m['cache']), (True, None))
        self.assertEqual((rec['lightingUnchanged'], rec['components'], rec['cache']), (True, [], None))
        self.assertIn('nothing the relight models', rec['nothing'])

    def test_what_gives_the_relight_an_edit(self):
        base = ['map.upk', 'out', 'V', '--cache', 'V_Lighting', '--receivers-near', '600']
        self.assertFalse(relight.edit_given(relight.arguments().parse_args(base)))
        for more in (['--remove-caster', 'A'], ['--remove-light', 'L'], ['--native-copy', 'A=B'], ['--foreign-copy', 'A=B'],
                     ['--fresh-copy', 'A'], ['--moved-in-place', 'A=0,0,0,0,0,0'], ['--edit-spec', 's.json'],
                     ['--light-edits', 'e.json'], ['--sun-turned'], ['--component', 'C']):
            self.assertTrue(relight.edit_given(relight.arguments().parse_args(base + more)), more)


class FloorMembershipCases(unittest.TestCase):
    """A copy's building-floor listings: floor_at and copy_floors pass the cases the editor's view (floors.js
    floorAt and copyFloors) passes too (private/plans/done/floor-brush-plan.md, 3.8)."""
    cases = __import__('json').loads((HERE / 'floor_membership_cases.json').read_text(encoding='utf-8'))

    def test_floor_at(self):
        for c in self.cases['floorAt']:
            buildings = {i: (None, None, [dict(volumes=f) for f in floors]) for i, floors in enumerate(c['buildings'])}
            at = native_copy.floor_at(buildings, c['box'])
            self.assertEqual(list(at) if at else None, c['at'], c['case'])

    def test_copy_floors(self):
        for c in self.cases['copyFloors']:
            got = native_copy.copy_floors([tuple(x) for x in c['listings']], tuple(c['here']) if c['here'] else None,
                                          tuple(c['there']) if c['there'] else None, lambda b: c['floors'][b])
            self.assertEqual([[b, f, cut] for _, b, f, cut in got], c['expect'], c['case'])
            self.assertEqual([n for n, *_ in got], list(range(len(got))), c['case'])


class CommandLine(unittest.TestCase):
    """The Build runs native_copy.py with a --copies file (tools/editor/build.py): main makes the Build's state from it
    through edit_state, and each copy, the native edit's and the command line's, through copy_record, whole, a made
    wall's wallGroup included (review finding 36), and the file's other sections as they are."""
    # a copy record with every field compiler.native_split writes, and a staged one as transplant.py rewrites it
    WALL = dict(actor='XComFracLevelActor_11', location=[0, 636, 14.5], rotation=[0, 16384, 0], box=[[0, 0, 0], [1, 1, 1]],
                label='XComFracLevelActor_11_copy1', wallGroup=1, untried=True, flags={'mouse': False},
                generated={'kind': 'wall', 'version': 3}, blasts=[{'at': [1, 2, 3], 'radius': 100}], breaksFurther=True)
    PROP = dict(actor='XComDestructibleActor_4', location=[144, 660, 14.5], rotation=[0, 0, 0], label='prop', breakGroup=1,
                family='door', assembly='a1', ladder={'foot': [1, 2, 3], 'top': [1, 2, 9]}, futureField='kept')
    STAGED = dict(actor='StaticMeshActor_9', location=[1, 2, 3], yaw=8192, staged=True,
                  donor={'package': 'URB_PoliceStation', 'actor': 'StaticMeshActor_3'})
    # one copy carrying every optional field there is (compiler.native_split's, transplant.py's staged ones, the
    # command line's yaw) and one no reader knows yet, its pose and group as text and floats
    EVERY = dict(actor='XComFracLevelActor_11', location=['0', 636, 14.5], rotation=[0.0, '16384', 0], yaw=8192,
                 label='wall', box=[[0, 0, 0], [1, 1, 1]], breakGroup='3', wallGroup=2, untried=True,
                 donor={'package': 'URB_PoliceStation', 'actor': 'StaticMeshActor_3'}, staged=True,
                 flags={'mouse': False, 'floor': True}, generated={'kind': 'fracWall', 'version': 3}, durability=123,
                 blasts=[{'at': [1, 2, 3], 'radius': 100}], breaksFurther=True, family='door', assembly='a1',
                 ladder={'foot': [1, 2, 3], 'top': [1, 2, 9]}, futureField={'kept': [1]})
    # each lane of the native edit (but copies) and the state's field it goes to
    LANES = dict(breakOriginals='break_originals', breakEffects='break_effects', effectCopyGroups='effect_copy_groups',
                 hides='hides', assemblies='assemblies', lights='lights',
                 covers='covers', hiddenLadders='hidden_ladders', buildings='buildings', buildingEdits='building_edits', cleared='cleared',
                 landingZones='landing_zones', carriedEffects='carried_effects', effects='effects', sounds='sounds',
                 flares='flares', spawns='spawns', backgroundSound='background_sound', streamTiles='stream_tiles', pieceFlags='piece_flags',
                 pieceFlagLadders='flag_ladders', pieceBlasts='piece_blasts', pieceStates='piece_states', diagonalCover='diagonal_cover',
                 kismetCuts='kismet_cuts', atmosphere='atmosphere', sun='sun', floorListings='floor_listings', retag='retag',
                 skyranger='skyranger', pieceDurability='piece_durability')

    def run_main(self, doc, *more):
        got = {}

        class Stop(Exception):
            pass

        def build(st):
            got['state'] = st
            raise Stop
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'native-edit.json'
            path.write_text(__import__('json').dumps(doc), encoding='utf-8', newline='\n')
            argv, real = sys.argv, native_copy.build
            sys.argv = ['native_copy.py', 'src.upk', d, 'Variant'] + (['--copies', str(path)] if doc is not None else []) \
                + list(more)
            native_copy.build = build
            try:
                with self.assertRaises(Stop):
                    native_copy.main()
            finally:
                sys.argv, native_copy.build = argv, real
        return got['state']

    def test_new_map_does_not_clear_pieces(self):
        edit = dict(copies=[self.WALL])
        self.assertFalse(self.run_main(edit).new_map)
        state = self.run_main(edit, '--new-map')
        self.assertTrue(state.new_map)
        self.assertFalse(state.cleared)

    def test_an_edit_of_durability_alone_runs(self):
        lane = [dict(name='XComDestructibleActor_4', durability='indestructible')]
        self.assertEqual(self.run_main(dict(pieceDurability=lane)).piece_durability, lane)

    def test_an_edit_of_diagonal_marks_alone_runs(self):
        # a project whose only change is a diagonal cover mark (or a map's mark taken away): the copy tool runs for it
        # (a user's intro map build stopped with "give --copy, --copies", 23 November 2026)
        lane = dict(marks=[dict(at=[48.0, 48.0, 32.0], toward=[[1, 1]])], pageCarries=True)
        self.assertEqual(self.run_main(dict(copies=[], diagonalCover=lane)).diagonal_cover, lane)
        lane = dict(removed=[[48.0, 48.0, 32.0]])
        self.assertEqual(self.run_main(dict(copies=[], diagonalCover=lane)).diagonal_cover, lane)

    def test_copy_records_reach_build_whole(self):
        st = self.run_main(dict(copies=[self.WALL, self.PROP, self.STAGED],
                                breakOriginals=[{'name': 'XComLevelActor_2', 'group': 1}]))
        copies = st.copies
        self.assertEqual(len(copies), 3)
        for sent, received in zip((self.WALL, self.PROP, self.STAGED), copies):
            for key, value in sent.items():
                self.assertEqual(received.get(key), value, key)
        self.assertEqual(copies[0]['wallGroup'], 1)
        self.assertEqual(st.break_originals, [{'name': 'XComLevelActor_2', 'group': 1}])

    def test_the_pose_is_read_as_numbers(self):
        st = self.run_main([dict(actor='XComLevelActor_1', location=['1', 2, 3.5], rotation=['0', 16384.0, 0],
                                 breakGroup='2')])
        (c,) = st.copies
        self.assertEqual((c['location'], c['rotation'], c['breakGroup']), ([1.0, 2.0, 3.5], [0, 16384, 0], 2))
        self.assertEqual([type(v) for v in c['location'] + c['rotation']], [float] * 3 + [int] * 3)

    def test_a_copy_carrying_every_field_comes_through_whole(self):
        # finding 36's kind of loss: a field of a copy dropped between the native edit and build, by any of the ways
        # in (the record alone, the native edit as a dict or as a list of copies, main from the --copies file)
        want = dict(self.EVERY, location=[0.0, 636.0, 14.5], rotation=[0, 16384, 0], breakGroup=3)
        got = native_copy.copy_record(self.EVERY)
        self.assertEqual(got, want)
        self.assertEqual([type(v) for v in got['location'] + got['rotation'] + [got['breakGroup']]],
                         [float] * 3 + [int] * 4)
        for doc in ([self.EVERY], dict(copies=[self.EVERY])):
            with self.subTest(doc=type(doc).__name__):
                self.assertEqual(native_copy.edit_state('src.upk', 'out', 'Variant', doc).copies, [want])
                self.assertEqual(self.run_main(doc).copies, [want])
        self.assertEqual(self.EVERY['location'], ['0', 636, 14.5])     # the record given is left as it was

    def test_every_lane_reaches_its_field(self):
        # every lane the copy tool reads from the native edit is in LANES, and each reaches its field as it is
        import inspect
        import re
        read = set(re.findall(r"doc\.get\('(\w+)'\)", inspect.getsource(native_copy.edit_state))) - {'copies'}
        self.assertEqual(read, set(self.LANES) | {'starterGround'})
        doc = dict(copies=[], starterGround=dict(actors=['A', 'B']), **{lane: [{'lane': lane}] for lane in self.LANES})
        for st in (native_copy.edit_state('src.upk', 'out', 'Variant', doc), self.run_main(doc)):
            self.assertEqual(st.starter_actors, ('A', 'B'))
            for lane, name in self.LANES.items():
                self.assertEqual(getattr(st, name), [{'lane': lane}], lane)
        st = native_copy.edit_state('src.upk', 'out', 'Variant', dict(copies=[]), bake=True, cache='Variant_Lighting',
                                    tiles=False, jobs=3)
        self.assertEqual((st.bake, st.cache, st.tiles, st.jobs, st.lights, st.hides), (True, 'Variant_Lighting', False,
                                                                                      3, None, []))

    def test_a_turned_sun_alone_runs_baked_and_reaches_the_relight(self):
        # the Build's --sun-turned (the native edit's sun.directionChanged): a baked run of nothing else goes on, and
        # the relight's command line carries it (relight.py --sun-turned traces the sun's shadows for the whole map)
        st = self.run_main(dict(copies=[]), '--bake', '--cache', 'Variant_Lighting', '--sun-turned')
        self.assertTrue(st.sun_turned)
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                self.run_main(dict(copies=[]), '--sun-turned')
        self.assertFalse(self.run_main(dict(copies=[], hides=[{'name': 'X'}])).sun_turned)
        with tempfile.TemporaryDirectory() as d:
            st.p, st.sections, st.hidden, st.landing_record, st.light_state = None, [], [], None, None
            st.registration, st.copy_members, st.cleared_record = None, {}, None
            cmd = native_copy.relight_command(st, Path(d) / 'grown.upk', Path(d), 'Variant', 'Variant_Lighting', 600.0,
                                              None, None, None, None)
            self.assertTrue(relight_args(cmd).sun_turned)
            st.sun_turned = False
            self.assertFalse(relight_args(native_copy.relight_command(
                st, Path(d) / 'grown.upk', Path(d), 'Variant', 'Variant_Lighting', 600.0, None, None, None, None)).sun_turned)

    def test_the_relights_per_piece_arguments_go_in_a_file(self):
        # KB-30 (F-235): every copy was an argument of the relight's command line, which Windows holds to 32,767
        # characters (a project that moved two buildings whole, 589 copies, stopped); in a file the line stays short
        n, gone = 5000, 3000
        sections = ([dict(copy='TheWorld.PersistentLevel.XComLevelActor_%d' % (9000 + k), actor='XComLevelActor_%d' % k)
                     for k in range(n - 400)]
                    + [dict(copy='TheWorld.PersistentLevel.XComDestructibleActor_%d' % (9000 + k),
                            actor='XComDestructibleActor_%d' % k, staged=True) for k in range(300)]
                    + [dict(copy='TheWorld.PersistentLevel.XComFracLevelActor_%d' % (9000 + k), actor='-', generated=True)
                       for k in range(100)]
                    # (a copy of a prop built broken, the broken props plan: lit from nothing, as a made wall is)
                    + [dict(copy='TheWorld.PersistentLevel.XComDestructibleActor_9900', actor='XComDestructibleActor_1',
                            state='destroyed')])
        hidden = [dict(name='XComLevelActor_%d' % k, export=k + 1) for k in range(gone)]
        landing = [dict(actors=[dict(path='TheWorld.PersistentLevel.XComLevelActor_138', old=([1.5, -2.0, 3.0], [0, 16384, 0]),
                                     new=([0, 0, 0], [0, 0, 0]))])]
        lights = ['PointLight_%d' % k for k in range(150)]
        # (a prop built broken where it stands keeps its bake, its old mesh's shadow swapped for its new one's; a material
        # look swaps no mesh)
        states = dict(pieces=[dict(label='XComDestructibleActor_103', mesh='Kit.Meshes.Window_DAMAGE',
                                   wholeMesh='Kit.Meshes.Window'), dict(label='XComDestructibleActor_7', look='material')])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(native_copy, 'sky_dome', lambda p, i: False), \
                mock.patch.object(native_copy, 'has_mesh', lambda p, i: True), \
                mock.patch.object(native_copy, 'cleared_lights', lambda st: lights):
            st = native_copy.BuildState('src.upk', d, 'Variant', [], bake=True, sun_turned=True)
            st.p = types.SimpleNamespace(by_name={'TheWorld.PersistentLevel.XComLevelActor_138': 7})
            st.sections, st.hidden, st.landing_record, st.state_record = sections, hidden, landing, states
            cmd = native_copy.relight_command(st, Path(d) / 'grown.upk', Path(d), 'Variant', 'Variant_Lighting', 600.0,
                                              Path(d) / 'spec.json', 4, None, None)
            self.assertNotIn('--light-edits', cmd)
            import subprocess
            self.assertLess(len(subprocess.list2cmdline(cmd)), 4000)
            self.assertIsNone(native_copy.procs.command_too_long(cmd))
            self.assertEqual([c for c in cmd if str(c).startswith('@')], ['@' + str(Path(d) / 'Variant.relight-args.txt')])
            a = relight_args(cmd)
        self.assertEqual(a.native_copy, ['XComLevelActor_%d=XComLevelActor_%d' % (9000 + k, k) for k in range(n - 400)])
        self.assertEqual(a.foreign_copy, ['XComDestructibleActor_%d=XComDestructibleActor_%d' % (9000 + k, k) for k in range(300)])
        self.assertEqual(a.fresh_copy, ['XComFracLevelActor_%d' % (9000 + k) for k in range(100)] + ['XComDestructibleActor_9900'])
        self.assertEqual(a.swapped_in_place, ['XComDestructibleActor_103=Kit.Meshes.Window'])
        self.assertEqual(a.remove_caster, [h['name'] for h in hidden])
        self.assertEqual(a.remove_light, lights)
        self.assertEqual(a.moved_in_place, ['XComLevelActor_138=1.5,-2.0,3.0,0.0,16384.0,0.0'])
        self.assertEqual((a.receivers_near, a.cache, a.jobs, a.sun_turned, a.variant), (600.0, 'Variant_Lighting', 4, True, 'Variant'))
        self.assertEqual(a.edit_spec.name, 'spec.json')

    def test_a_command_past_what_windows_starts_is_named(self):
        import procs
        self.assertIsNone(procs.command_too_long(['python', 'x' * 31000]))
        self.assertIn('33000', procs.command_too_long(['x' * 33000]) or '')

    def test_the_command_lines_copies_come_through_copy_record(self):
        st = self.run_main(None, '--copy', 'XComLevelActor_1', '1', '2', '3.5', '8192', '--actor', 'XComLevelActor_2',
                           '--at', '4', '5', '6')
        self.assertEqual(st.copies, [
            dict(actor='XComLevelActor_1', location=[1.0, 2.0, 3.5], yaw=8192, rotation=None, breakGroup=0),
            dict(actor='XComLevelActor_2', location=[4.0, 5.0, 6.0], yaw=None, rotation=None, breakGroup=0)])
        # after the native edit's copies, in the order given
        st = self.run_main([dict(actor='XComLevelActor_3', location=[0, 0, 0])], '--copy', 'XComLevelActor_1', '1', '2', '3')
        self.assertEqual([c['actor'] for c in st.copies], ['XComLevelActor_3', 'XComLevelActor_1'])


@unittest.skipUnless(DEMOLITION and DEMOLITION.exists(), NO_DEMOLITION)
class RebuildTemplateBrush(unittest.TestCase):
    def test_a_volume_with_no_brush_is_passed_over(self):
        # URB_Demolition_EWI's GameCameraBlockingVolume_0 and _1 are plain volumes with no brush model: the template is
        # its first cursor volume, and a rebuild volume cloned from it has the box asked for
        p = lighting.Package(DEMOLITION)
        self.assertEqual(p.own(p.by_name[PL + 'GameCameraBlockingVolume_0'], 'Brush', 0), 0)
        template = native_copy.rebuild_template(p)
        self.assertEqual(template, 'XComCursorVolume_0')
        g = package_grow.Grower(str(DEMOLITION))
        box = [0.0, 192.0, 0.0, 96.0, -200.0, 64.0]
        vol = native_copy.add_rebuild_volume(g, p, box)
        native_copy.add_to_level(g, p, [vol['export']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_Demolition_EWI.upk'
            g.write(str(out))
            q = lighting.Package(out)
            self.assertEqual(q.cls(vol['export']), 'XComRebuildWorldDataVolume')
            lo, hi = native_copy.brush_box(q, vol['export'])
            self.assertTrue(np.allclose([c for pair in zip(lo, hi) for c in pair], box, atol=0.01))


@unittest.skipUnless(INTRO and INTRO.exists(), NO_INTRO)
class RebuildTemplateIntro(unittest.TestCase):
    def test_the_intro_map_clones_its_lightmass_importance_volume(self):
        # Act1_IntroLevel has no trigger, no-spawn or cursor volume, and its camera blocking volumes have no brush
        p = lighting.Package(INTRO)
        self.assertEqual(native_copy.rebuild_template(p), 'LightmassImportanceVolume_1')
        g = package_grow.Grower(str(INTRO))
        box = [-800.0, -608.0, 600.0, 696.0, -8.0, 256.0]
        vol = native_copy.add_rebuild_volume(g, p, box)
        native_copy.add_to_level(g, p, [vol['export']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'Act1_IntroLevel.upk'
            g.write(str(out))
            q = lighting.Package(out)
            self.assertEqual(q.cls(vol['export']), 'XComRebuildWorldDataVolume')
            lo, hi = native_copy.brush_box(q, vol['export'])
            self.assertTrue(np.allclose([c for pair in zip(lo, hi) for c in pair], box, atol=0.01))


@unittest.skipUnless(FARM and FARM.exists(), NO_FARM)
class DiagonalCoverKept(unittest.TestCase):
    """A rebuild volume near a tile with diagonal cover (CsmallScout_Farm's scout has eight, at its slanted corners):
    a tile the battle rebuilds loses that cover for good, so a volume whose reach would take one its box is not there
    for is made as several that take none (F-149)."""
    @classmethod
    def setUpClass(cls):
        cls.p = lighting.Package(FARM)
        cls.grid = native_copy.level_grid(cls.p)
        cls.diagonal = native_copy.diagonal_tiles(cls.p)
        _, cls.blob, _, cls.where = native_copy.static_flags(cls.p)

    def box(self, tiles):
        x0, x1, y0, y1, _, z1 = seed_map.world_of(tiles, self.grid)
        return [x0, x1, y0, y1, self.grid['oz'] - seed_map.REBUILD_PAD, z1]

    def queued(self, tile):
        value, present = struct.unpack_from('<IB', self.blob, self.where[tile])
        return present and value & 0xFFF

    def written(self, *tile_boxes):
        g = package_grow.Grower(str(FARM))
        vols = [native_copy.add_rebuild_volume(g, self.p, self.box(t)) for t in tile_boxes]
        native_copy.add_to_level(g, self.p, [v['export'] for v in vols])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / Path(FARM).name
            g.write(str(out))
            q = lighting.Package(out)
            listed = [a for a in native_copy.level_actors(q) if a > 0 and q.cls(a) == 'XComRebuildWorldDataVolume']
            return vols, listed, native_copy.rebuild_order(q)

    def test_the_farms_diagonal_tiles(self):
        self.assertEqual(sorted(self.diagonal), [(39, 12, 0), (39, 20, 0), (41, 10, 0), (41, 22, 0), (49, 10, 0),
                                                 (49, 22, 0), (51, 12, 0), (51, 20, 0)])

    def test_a_volume_beside_one_is_made_as_several_that_leave_it(self):
        # tiles 36..38 by 10..14, seven levels: the one volume's sphere (the template's flat brush stretched seven
        # levels up, F-150) would reach 36 tiles from its centre, over all eight
        tiles = (36, 38, 10, 14, 0, 6)
        (vol,), listed, order = self.written(tiles)
        self.assertEqual(vol['fitted']['spared'], [list(t) for t in sorted(self.diagonal)])
        self.assertEqual(listed, vol['fitted']['volumes'])
        self.assertEqual(listed[0], vol['export'])
        self.assertGreater(len(listed), 1)
        self.assertNotIn('diagonalRebuilt', vol)
        self.assertEqual({(x, y, z + n) for x, y, z in self.diagonal for n in range(3)} & set(order), set())
        need = [(x, y, z) for x in range(36, 39) for y in range(10, 15) for z in range(7)]
        self.assertEqual([t for t in need if self.queued(t) and t not in order], [])

    def test_a_volume_over_one_takes_it_and_says_so(self):
        # the box holds (39, 12, 0): something on it or next to it changed, so it is rebuilt; the others are left
        (vol,), listed, order = self.written((38, 40, 11, 13, 0, 3))
        self.assertEqual(vol['diagonalRebuilt'], [[39, 12, 0]])
        self.assertIn((39, 12, 0), order)
        self.assertEqual({t for t in self.diagonal if t in order}, {(39, 12, 0)})
        self.assertEqual(vol['fitted']['spared'], [list(t) for t in sorted(self.diagonal) if t != (39, 12, 0)])

    def test_a_volume_far_from_them_is_one_as_before(self):
        # (its sphere reaches 21 tiles from its centre: short of the scout)
        (vol,), listed, order = self.written((2, 5, 2, 5, 0, 3))
        self.assertNotIn('fitted', vol)
        self.assertEqual(listed, [vol['export']])

    def test_a_volumes_record_gives_the_radius_the_game_reads(self):
        # the farm's template brush is a slab 2016 by 2016 by 192: a volume's sphere is the slab's own (1428.8) times
        # the volume's largest scale, not its box's diagonal (F-150; the ladder build's volumes, read off its save)
        g = package_grow.Grower(str(FARM))
        box = self.box((2, 5, 2, 5, 0, 3))        # four levels up from the bottom: 272 high
        vol = native_copy.add_rebuild_volume(g, self.p, box)
        self.assertNotIn('fitted', vol)
        native_copy.add_to_level(g, self.p, [vol['export']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / Path(FARM).name
            g.write(str(out))
            q = lighting.Package(out)
            centre, radius = native_copy.volume_sphere(q, vol['export'])
        self.assertAlmostEqual(radius, vol['rebuildExtent'], places=2)
        self.assertAlmostEqual(radius, 1428.76 * ((box[5] - box[4]) / 2) / 96.0, delta=0.5)
        self.assertGreater(radius, 2000.0)         # 21 tiles, where the box's own diagonal is 309

    def test_a_tile_volume_takes_one_tile_on_a_flat_template(self):
        g = package_grow.Grower(str(FARM))
        vol = native_copy.tile_volume(g, self.p, [12, 22, 5])
        native_copy.add_to_level(g, self.p, [vol['export']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / Path(FARM).name
            g.write(str(out))
            q = lighting.Package(out)
            centre, radius = native_copy.volume_sphere(q, vol['export'])
        self.assertAlmostEqual(radius, 24.0, places=3)
        self.assertAlmostEqual(vol['rebuildExtent'], 24.0, places=3)
        grid = self.grid
        self.assertEqual([int((centre[k] - grid[('tx', 'ty', 'tz')[k]]) // (96, 96, 64)[k]) for k in range(3)], [12, 22, 5])

    def test_two_volumes_keep_their_order(self):
        # each fitted volume's others follow it in the level's list, so the volumes stay in the order they were given
        vols, listed, _ = self.written((36, 38, 10, 14, 0, 6), (2, 5, 2, 5, 0, 3))
        self.assertEqual(listed, vols[0]['fitted']['volumes'] + [vols[1]['export']])

    def built(self, variant, copies=(), hides=(), covers=(), diagonal=None):
        """A Build of the farm: (its manifest's nativeCopies, the rebuild order, {tile: (static, cover)} of its
        container), the map read back. `diagonal`: the native edit's diagonalCover (the project's marks)."""
        import world_grid
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(FARM, d, variant, list(copies), hides=list(hides),
                                                         covers=list(covers), diagonal_cover=diagonal))
            q = lighting.Package(Path(d) / f'{variant}.upk')
            stores = world_grid.decode(world_grid.container_of(q)[1])['stores']
            tiles = {t: (struct.unpack('<I', stores[0][t][0])[0],
                         struct.unpack('<I', stores[1][t][0])[0] if t in stores[1] and stores[1][t][1] else 0)
                     for t in stores[0]}
            return m['nativeCopies'], native_copy.rebuild_order(q), tiles

    def test_a_copy_next_to_one_keeps_it_and_a_copy_on_one_writes_it_whole(self):
        # a wooden barrel copied beside the scout's corner (39, 12, 0), its tiles 37 to 38 by 11 to 13: the corner is
        # in its box but not under it, so it stays out of the rebuild and the Build writes what the barrel can change
        # of it (diagonal_keep); one copied onto the corner (49, 22, 0) stays out too, and the Build writes it whole
        barrel = 'XComDestructibleActor_265'
        copies = [dict(actor=barrel, location=[1190.0, -2353.0, -117.0], rotation=[0, 0, 0], label='beside'),
                  dict(actor=barrel, location=[2255.0, -1393.0, -117.0], rotation=[0, 0, 0], label='on')]
        nc, order, tiles = self.built('Farm_Diagonal', copies)
        beside, on = nc['copies']
        self.assertEqual(beside['tiles']['volume'].get('diagonalWritten'), [[39, 12, 0]])
        self.assertNotIn('diagonalRebuilt', beside['tiles']['volume'])
        self.assertNotIn('diagonalRebuilt', on['tiles']['volume'])
        self.assertEqual(on['tiles']['volume']['diagonalWhole'], [[49, 22, 0]])
        written = {tuple(r['tile']): r for r in nc['diagonalCover']['written']}
        # (51, 20, 0) is in the ring of the copy on (49, 22, 0), not under it: written too
        self.assertEqual(set(written), {(39, 12, 0), (51, 20, 0)})
        whole = {tuple(r['tile']): r for r in nc['diagonalCover']['whole']}
        self.assertEqual(set(whole), {(49, 22, 0)})
        # every diagonal tile is left out of the rebuild
        self.assertEqual({t for t in self.diagonal if t in order}, set())
        # the written tile keeps its diagonal cover toward the wall (E, the diagonal (-s, -s)) in the package
        static, cover = tiles[(39, 12, 0)]
        self.assertTrue(cover & 0x10000 and cover & 0x4, '%06x' % cover)
        self.assertEqual('%06x' % cover, written[(39, 12, 0)]['cover'])
        # the barrel fills the corner: fully occupied, no floor, the seed's flag alone, as a full build would make it
        static, cover = tiles[(49, 22, 0)]
        self.assertEqual(cover, 0x10000)
        self.assertEqual(static & 0x1E000, 0x8000, '%07x' % static)
        self.assertEqual(whole[(49, 22, 0)]['links'], 0)          # (its floor record kept, with no links)

    def test_a_copied_corner_carries_its_diagonal_cover(self):
        # the scout's hull chunk XComLevelActor_3 (its slanted wall makes the seeded corners (39, 12, 0) and
        # (41, 10, 0)) copied onto open ground six tiles on in x and thirty in y: the seeds move with it, so the
        # Build writes the corners it makes there, (45, 42, 0) and (47, 40, 0), with diagonal cover, its rebuild
        # volume made as several that leave them; the wall's inner face, which the designers left unmarked at the
        # scout, gets none (diagonal cover plan, 5.4)
        copies = [dict(actor='XComLevelActor_3', location=[2448.0, 912.0, -128.0], rotation=[0, -16384, 0])]
        nc, order, tiles = self.built('Farm_Corner', copies)
        whole = {tuple(r['tile']): r for r in nc['diagonalCover']['whole']}
        self.assertEqual({t: r.get('newCorner') for t, r in whole.items()},
                         {(45, 42, 0): 'carried', (47, 40, 0): 'carried'})
        for t in whole:
            self.assertNotIn(t, order)
            static, cover = tiles[t]
            self.assertTrue(cover & 0x10000 and cover & 0x4, '%s %06x' % (t, cover))     # east, as at the scout
        self.assertEqual(tiles[(45, 41, 0)][1] & 0x10000, 0)
        self.assertTrue(nc['diagonalCover']['refitted'])
        # the rest of the copy's tiles are still rebuilt
        x0, x1, y0, y1, z0, z1 = nc['copies'][0]['tiles']['tiles']
        box = [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]
        self.assertTrue([t for t in box if t in order])
        # the scout's own corners are left as they are
        self.assertEqual({t for t in self.diagonal if t in order}, set())

    # a high cover block 272 by 24, turned 45 degrees on open ground, centred on (46, 40, 0): the tiles beside its
    # faces, (45, 40, 0) and (46, 41, 0) on one side and (46, 39, 0) and (47, 40, 0) on the other, are slanted corners
    BLOCK = dict(name='CoverBlock_copy1', kind='high', location=[1879.3, 230.3, -128.0], rotation=[0, 8192, 0],
                 size=[272.0, 24.0], heights=[-12.0, 96.0], box=[1862.3, 2071.6, 230.3, 439.6, -140.0, -32.0])
    CORNERS = ((45, 40, 0), (46, 39, 0), (46, 41, 0), (47, 40, 0))

    def at(self, tile):
        """A tile's middle in the world, as a project's diagonal cover names a tile."""
        g = self.grid
        return [g['tx'] + 96.0 * (tile[0] + 0.5), g['ty'] + 96.0 * (tile[1] + 0.5), g['tz'] + 64.0 * (tile[2] + 0.5)]

    def test_a_turned_cover_block_gives_no_diagonal_cover_by_itself(self):
        # the Build finds no corner by itself (KB-20: its finder took door openings for corners): the block's corners
        # get what the straight rule gives them, which at 45 degrees is nothing
        nc, order, tiles = self.built('Farm_Block', covers=[self.BLOCK])
        self.assertFalse((nc.get('diagonalCover') or {}).get('whole'))
        for t in self.CORNERS:
            self.assertEqual(tiles[t][1] & 0x1000F, 0, '%s %06x' % (t, tiles[t][1]))

    def test_a_mark_at_a_turned_cover_block_is_written_with_its_corner(self):
        # the project marks (45, 40, 0) toward the block (the diagonal (s, -s), S): written whole with high diagonal
        # cover there, the rebuild kept off it
        nc, order, tiles = self.built('Farm_Mark', covers=[self.BLOCK],
                                      diagonal=dict(marks=[dict(at=self.at((45, 40, 0)), toward=[[1, -1]])]))
        whole = {tuple(r['tile']): r for r in nc['diagonalCover']['whole']}
        self.assertEqual(set(whole), {(45, 40, 0)})
        r = whole[(45, 40, 0)]
        self.assertEqual(r['mark'], [[1, -1]])
        self.assertNotIn('noWall', r)
        self.assertNotIn((45, 40, 0), order)
        cover = tiles[(45, 40, 0)][1]
        self.assertEqual(cover & 0x100FF, 0x10002, '%06x' % cover)           # diagonal, S, high
        self.assertEqual('%06x' % cover, r['cover'])
        # the other corners, unmarked, have none
        for t in self.CORNERS[1:]:
            self.assertEqual(tiles[t][1] & 0x10000, 0)

    def test_two_corners_one_with_no_wall(self):
        # (45, 40, 0) marked toward the block and away from it (the diagonal (-s, s), N, where nothing stands): the
        # corner with no wall is written as marked (high, no step-outs, no climbing) and named in the record
        nc, order, tiles = self.built('Farm_TwoCorners', covers=[self.BLOCK],
                                      diagonal=dict(marks=[dict(at=self.at((45, 40, 0)), toward=[[1, -1], [-1, 1]])]))
        (r,) = nc['diagonalCover']['whole']
        self.assertEqual(r['noWall'], [[-1, 1]])
        cover = tiles[(45, 40, 0)][1]
        self.assertEqual(cover & 0x100FF, 0x10003, '%06x' % cover)           # diagonal, N and S, both high
        self.assertEqual(cover & 0x1100, 0, '%06x' % cover)                  # no step-out toward the empty corner
        self.assertEqual(cover & (0x20000 | 0x200000), 0, '%06x' % cover)    # nor a climb

    def test_marks_set_half_are_written_half(self):
        # (45, 40, 0) marked toward the block (its wall high cover) and toward the empty corner, both half (Cover:
        # Half): each corner's low bit set, whatever the wall's height, and no climb from the wall's
        nc, order, tiles = self.built('Farm_Half', covers=[self.BLOCK],
                                      diagonal=dict(marks=[dict(at=self.at((45, 40, 0)), toward=[[1, -1], [-1, 1]],
                                                                low=[[1, -1], [-1, 1]])]))
        (r,) = nc['diagonalCover']['whole']
        self.assertEqual((r['half'], r['noWall']), ([[-1, 1], [1, -1]], [[-1, 1]]))
        cover = tiles[(45, 40, 0)][1]
        self.assertEqual(cover & 0x100FF, 0x10033, '%06x' % cover)           # diagonal, N and S, both low

    def test_the_lane_packs_each_half_corner_as_its_low_bit(self):
        at = self.at
        edit = native_copy.diagonal_edit(self.p, dict(marks=[
            dict(at=at((45, 40, 0)), toward=[[1, -1], [-1, 1]], low=[[1, -1]]),
            dict(at=at((46, 40, 0)), toward=[[1, 1]], low=[[-1, -1]]),          # (not its corner: no low bit)
            dict(at=at((47, 40, 0)), toward=[[-1, -1]])]))
        self.assertEqual(edit['marks'], {(45, 40, 0): 0x23, (46, 40, 0): 0x8, (47, 40, 0): 0x4})

    def test_a_removed_mark_loses_its_diagonal_cover(self):
        # the project takes the scout's corner (39, 12, 0) away, and changes nothing else: the tile is written whole
        # by the straight rule (as the game's build makes it without its seed: no cover at a wall at 45 degrees)
        nc, order, tiles = self.built('Farm_Removed', diagonal=dict(removed=[self.at((39, 12, 0))]))
        (r,) = nc['diagonalCover']['whole']
        self.assertEqual((tuple(r['tile']), r.get('removed')), ((39, 12, 0), True))
        self.assertEqual(tiles[(39, 12, 0)][1] & 0x1000F, 0, '%06x' % tiles[(39, 12, 0)][1])
        # the other corners keep theirs
        for t in self.diagonal - {(39, 12, 0)}:
            self.assertTrue(tiles[t][1] & 0x10000, t)

    def test_a_map_mark_turned(self):
        # the scout's corner (39, 12, 0) gives cover toward its wall (E, the diagonal (-s, -s)): marked toward that
        # wall and the corner across the tile (W, (s, s), open ground), it gets both, the second as marked
        nc, order, tiles = self.built('Farm_Turned', diagonal=dict(marks=[dict(at=self.at((39, 12, 0)),
                                                                              toward=[[-1, -1], [1, 1]])]))
        (r,) = nc['diagonalCover']['whole']
        self.assertEqual((tuple(r['tile']), r['mark'], r['noWall']), ((39, 12, 0), [[-1, -1], [1, 1]], [[1, 1]]))
        cover = tiles[(39, 12, 0)][1]
        self.assertEqual(cover & 0x1000F, 0x1000C, '%06x' % cover)
        self.assertNotIn((39, 12, 0), order)

    def test_the_page_carries_the_marks(self):
        # a project whose page worked out the marks its pieces carry (pageCarries): the Build carries none of its own,
        # and writes the page's marks where the copy's corners are, as the view shows them
        copies = [dict(actor='XComLevelActor_3', location=[2448.0, 912.0, -128.0], rotation=[0, -16384, 0])]
        nc, order, tiles = self.built('Farm_PageNone', copies, diagonal=dict(pageCarries=True))
        self.assertFalse([r for r in (nc.get('diagonalCover') or {}).get('whole', []) if r.get('newCorner')])
        marks = [dict(at=self.at(t), toward=[[-1, -1]]) for t in ((45, 42, 0), (47, 40, 0))]
        nc, order, tiles = self.built('Farm_PageMarks', copies, diagonal=dict(marks=marks, pageCarries=True))
        whole = {tuple(r['tile']): r for r in nc['diagonalCover']['whole']}
        self.assertEqual({t: (r.get('mark'), r.get('noWall'), r.get('newCorner')) for t, r in whole.items()},
                         {(45, 42, 0): ([[-1, -1]], None, None), (47, 40, 0): ([[-1, -1]], None, None)})
        for t in whole:
            self.assertNotIn(t, order)
            self.assertTrue(tiles[t][1] & 0x10000 and tiles[t][1] & 0x4, '%s %06x' % (t, tiles[t][1]))

    def test_a_removed_mark_is_not_carried(self):
        # the hull chunk copied as in test_a_copied_corner_carries_its_diagonal_cover, with one of its two seeded
        # corners taken away by the project: the copy carries the other alone
        copies = [dict(actor='XComLevelActor_3', location=[2448.0, 912.0, -128.0], rotation=[0, -16384, 0])]
        nc, order, tiles = self.built('Farm_CornerRemoved', copies,
                                      diagonal=dict(removed=[self.at((39, 12, 0))]))
        carried = [tuple(r['tile']) for r in nc['diagonalCover']['whole'] if r.get('newCorner') == 'carried']
        self.assertEqual(len(carried), 1, nc['diagonalCover']['whole'])

    def test_hiding_a_corners_walls_leaves_the_seeds_flag(self):
        # the scout's hull chunk XComLevelActor_3 and the inner layer behind it (XComLevelActor_11) hidden: the
        # corners (39, 12, 0) and (41, 10, 0) they made are written whole as a full build with their seeds would
        # make them: open ground, the diagonal flag and no cover
        nc, order, tiles = self.built('Farm_NoCorner', hides=[dict(name='XComLevelActor_3'),
                                                               dict(name='XComLevelActor_11')])
        whole = {tuple(r['tile']): r for r in nc['diagonalCover']['whole']}
        self.assertEqual(set(whole), {(39, 12, 0), (41, 10, 0)})
        for t in whole:
            self.assertNotIn(t, order)
            static, cover = tiles[t]
            self.assertEqual(cover, 0x10000)
            self.assertEqual(static & 0x1E000, 0x2000, '%07x' % static)       # a floor, nothing in the tile
            self.assertGreater(whole[t]['links'], whole[t]['before']['links'])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class NoDiagonalCover(unittest.TestCase):
    def test_a_map_without_diagonal_cover_fits_nothing(self):
        p = lighting.Package(BAR)
        self.assertEqual(native_copy.diagonal_tiles(p), frozenset())
        self.assertIsNone(native_copy.rebuild_spares(p, [0.0, 960.0, 0.0, 960.0, -8.0, 640.0], 800.0))


@unittest.skipUnless(INTRO and INTRO.exists(), NO_INTRO)
class WalkableScenery(unittest.TestCase):
    def test_a_copy_of_a_backdrop_ground_plane_in_the_grid_is_floor(self):
        # Act1_IntroLevel's XComLevelActor_13, a ground plane of its backdrop past the play area, saves its collision
        # off (F-100). Its copy in the play area, a storey up, gets it on, and tiles (a copy at the ground seeds none:
        # the ground level is re-checked by the map's own rebuild volumes, or the grown grid's); a copy outside the
        # grid keeps it off
        name = 'XComLevelActor_13'
        copies = [dict(actor=name, location=[-2000.0, -500.0, 192.0], rotation=[0, 0, 0], label='in'),
                  dict(actor=name, location=[9000.0, -500.0, 0.0], rotation=[0, 0, 0], label='out')]
        p = lighting.Package(INTRO)
        self.assertIs(p.effective(p.by_name[PL + name], 'bCollideActors'), False)
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(INTRO, d, 'IntroScenery', copies))
            inside, outside = m['nativeCopies']['copies']
            q = lighting.Package(Path(d) / 'IntroScenery.upk')
            self.assertIn('walkable', inside)
            self.assertIsNotNone(inside['tiles'])
            self.assertNotIn('walkable', outside)
            self.assertIsNone(outside['tiles'])
            for section, on in ((inside, True), (outside, False)):
                actor = section['export']
                self.assertEqual(q.effective(actor, 'bCollideActors', True), on)
                self.assertEqual(q.effective(actor, 'bPathColliding', True), on)
                self.assertEqual(native_copy.collides(q, actor), on)
            # the original stays as the map has it
            self.assertIs(q.effective(q.by_name[PL + name], 'bCollideActors'), False)

    def test_a_moved_body_is_floor_until_its_floor_is_off(self):
        # F-289: XComLevelActor_439, a body on the street (GermChryssalidVicGore, 31.6 high), collides with nothing; a
        # report moved it with its walking, cover, sight and mouse off, and units stood on it (the editor said its
        # Floor was off). The editor now shows its Floor on there; turned off, the copy keeps no collision
        name = 'XComLevelActor_439'
        quiet = dict(walking=False, cover=False, sight=False, mouse=False)
        copies = [dict(actor=name, location=[-2276.27, 100.0, 19.0], rotation=[0, 0, 0], label='quiet', flags=quiet),
                  dict(actor=name, location=[-2084.27, 100.0, 19.0], rotation=[0, 0, 0], label='no floor',
                       flags=dict(quiet, floor=False))]
        p = lighting.Package(INTRO)
        actor = p.by_name[PL + name]
        self.assertIs(native_copy.collides(p, actor), False)
        box = native_copy.piece_box(p, actor, copies[0]['location'], [0, 0, 0])
        self.assertTrue(piece_flags.low_scenery(p.cls(actor), False, box))
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(INTRO, d, 'IntroBody', copies))
            floor, scenery = m['nativeCopies']['copies']
            q = lighting.Package(Path(d) / 'IntroBody.upk')
            self.assertIn('walkable', floor)
            self.assertNotIn('walkable', scenery)
            self.assertTrue(native_copy.collides(q, floor['export']))
            self.assertIs(q.effective(floor['export'], 'bPathColliding', True), True)
            self.assertFalse(native_copy.collides(q, scenery['export']))
            self.assertIs(q.effective(scenery['export'], 'bPathColliding', True), False)


@unittest.skipUnless(POLICE and POLICE.exists(), NO_POLICE)
class RebuildTemplate(unittest.TestCase):
    """The police station: rebuild volumes on a map without a trigger volume, and two copies made in one build the
    class shares (fixtures.SharedBuild), each test reading its own part (part): a door copied onto the station's
    outer wall and the car copied a few tiles on, which touch different pieces and lists."""
    DOOR = 'door 0 and its frame (XComDestructibleActor_42) copied into door 95\'s doorway on the back wall'
    CAR = 'car 1071 and its glass (XComFracLevelActor_198) copied three tiles on'

    @classmethod
    def setUpClass(cls):
        p = lighting.Package(POLICE)
        folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.shared = fixtures.SharedBuild(folder / 'build', {cls.DOOR: cls.door_copied(p), cls.CAR: cls.car_copied(p)},
                                          fixtures.native_build(POLICE, 'URB_PoliceShared'), fixtures.NativePart)
        cls.addClassCleanup(delattr, cls, 'shared')     # the map read back goes with its folder, not held to the end

    def part(self, name):
        """This test's part of the shared build that carries the edit `name` (fixtures.SharedBuild.part)."""
        return self.shared.part(self, name)

    @staticmethod
    def door_copied(p):
        # Police Station's floor volumes end on the back wall's line (x -384), so a door there has its centre on their
        # face: door 0 copied into door 95's doorway joins floor 0 of the station (the volumes it overlaps most)
        copies = []
        for n in ('XComDestructibleActor_42', 'XComInteractiveLevelActor_0'):
            i = p.by_name[PL + n]
            loc = list(p.own(i, 'Location'))
            copies.append(dict(actor=n, location=[loc[0] - 1056, loc[1] + 2400, loc[2]], rotation=[0, 16384, 0],
                               assembly='add:XComInteractiveLevelActor_0_copy2', family='door'))
        return dict(copies=copies)

    @staticmethod
    def car_copied(p):
        # Police Station's car 1071: its glass's columns also name XComDestructibleActor_1070, outside the car
        copies = []
        for n in ('XComDestructibleActor_1071', 'XComFracLevelActor_198'):
            i = p.by_name[PL + n]
            loc = list(p.own(i, 'Location'))
            copies.append(dict(actor=n, location=[loc[0], loc[1] + 288, loc[2]], rotation=list(p.own(i, 'Rotation', [0, 0, 0])),
                               assembly='add:XComDestructibleActor_1071_copy1', family='car'))
        return dict(copies=copies)

    def test_priority_tile_volumes_precede_existing_rebuilds(self):
        with tempfile.TemporaryDirectory() as d:
            first, second = Path(d) / 'first.upk', Path(d) / 'second.upk'
            p = lighting.Package(POLICE)
            g = package_grow.Grower(str(POLICE))
            existing = native_copy.tile_volume(g, p, [1, 1, 0])['export']
            native_copy.add_to_level(g, p, [existing])
            g.write(str(first))
            p = lighting.Package(first)
            g = package_grow.Grower(str(first))
            priority = native_copy.tile_volume(g, p, [2, 2, 1])['export']
            native_copy.add_to_level(g, p, [], before_rebuild=[priority])
            g.write(str(second))
            q = lighting.Package(second)
            order = native_copy.level_actors(q)
            volumes = [i for i in order if i > 0 and q.cls(i) == 'XComRebuildWorldDataVolume']
            self.assertEqual(volumes[0], priority)
            self.assertIn(existing, volumes[1:])
            self.assertEqual([i for i in order if i != priority], native_copy.level_actors(p))

    def test_a_map_without_a_trigger_volume_clones_another_plain_volume(self):
        p = lighting.Package(POLICE)
        self.assertNotIn(PL + native_copy.REBUILD_TEMPLATE, p.by_name)
        template = native_copy.rebuild_template(p)
        self.assertEqual(template, 'XComNoSpawnVolume_11')
        g = package_grow.Grower(str(POLICE))
        box = [0.0, 192.0, 0.0, 96.0, -8.0, 256.0]
        vol = native_copy.add_rebuild_volume(g, p, box)
        self.assertEqual(vol['template'], template)
        native_copy.add_to_level(g, p, [vol['export']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_PoliceStation.upk'
            g.write(str(out))
            q = lighting.Package(out)
            v = vol['export']
            self.assertEqual(q.cls(v), 'XComRebuildWorldDataVolume')
            lo, hi = native_copy.brush_box(q, v)
            self.assertTrue(np.allclose([c for pair in zip(lo, hi) for c in pair], box, atol=0.01))


    def test_a_door_copy_on_its_buildings_outer_wall_joins_that_floor(self):
        with self.part(self.DOOR) as part:
            self.assertEqual(part.nc['floorCaches'],
                             [dict(copy=c['actor'], building='XComBuildingVolume_2', floor=0) for c in part.edit['copies']])

    def test_a_car_copys_glass_drops_column_entries_of_other_pieces(self):
        # the copy's columns keep the body's entry (pointing at the body's copy) and drop that one (plan 7.2)
        with self.part(self.CAR) as part:
            sec = {c['actor']: c for c in part.nc['copies']}
            self.assertGreater(sec['XComFracLevelActor_198']['columns']['dropped'], 0)
            q = part.q
            glass = sec['XComFracLevelActor_198']['export']
            named = {e[('DestructibleActor', 0)]['value'] for c in q.structs(q.own(glass, 'FragmentColumns'))
                     for e in q.structs(c.get(('DestructibleCache', 0), {}).get('value'))}
            self.assertEqual(named, {sec['XComDestructibleActor_1071']['export']})


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class NativeCopy(unittest.TestCase):
    """Copies, moves and deletes on the bar. Most tests' edits are made in three builds the class shares
    (fixtures.SharedBuild), each test reading back its own part (part): two native_copy builds, and one Grower for the
    tests of the copy's own steps. A test shares a build when its edit touches actors no other edit of that build
    touches and changes nothing another reads back (a moved piece's tiles, a deleted piece's links, a piece's
    columns): each shared edit's records are the ones it gets built alone. A test keeps a build of its own when it
    reads a count of the whole map, when its edit meets another test's, or when its build is the one that makes its
    kind of edit alone (a copy, a move, a delete), so that a fault that shows only when an edit is alone is still
    caught."""
    # the shared builds' edits, by the names failures show
    LADDER_PLAIN = 'XComLadder_3 moved two tiles along its wall, with no climb record'
    CAR_TURNED = 'the police car (body 64, light bar 143, glass 45) copied a quarter turn round'
    DOOR_MOVED = 'door 6 and its frame moved a tile along the inner wall, door 7 and its frame deleted'
    CORPSE = 'KAsset_0 copied to a pose off the grid, KAsset_1 deleted'
    VAN_COPIED = 'the delivery van (cab 527 and its six parts) copied a quarter turn round'
    STRIP_UP = 'the upstairs floor strip (XComFracLevelActor_17) copied 2 tiles north and 3 levels up'
    # the shared Grower's
    PROP_TURNED = 'XComDestructibleActor_100 cloned where it stands at a full rotation'
    MESHLESS_TURNED = 'XComLevelActor_5 cloned at a full rotation'
    CAR_ABOUT_CORNER = 'the police car cloned a quarter turn about a tile corner and moved 30 tiles'

    @classmethod
    def setUpClass(cls):
        cls.p = p = lighting.Package(BAR)
        folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        # two native_copy builds, not one: the van's copy seeds tiles the car's seeds too, and so do the ladder's and
        # the strip's, and the second to seed them would find them seeded (its tiles record's counts not its own)
        builds = [fixtures.SharedBuild(folder / 'build', {
            # first: its copy's rebuild volume is then the first of the level's list, as when it is built alone
            cls.LADDER_PLAIN: dict(copies=[cls.LADDER], hides=[dict(name='XComLadder_3')]),
            cls.CAR_TURNED: cls.car_turned(),
            cls.DOOR_MOVED: cls.door_moved(p),
            cls.CORPSE: cls.corpse(p)}, fixtures.native_build(BAR, 'URB_BarShared'), fixtures.NativePart),
            fixtures.SharedBuild(folder / 'build2', {
                cls.VAN_COPIED: cls.van_copied(),
                cls.STRIP_UP: cls.strip(p, 192.0)}, fixtures.native_build(BAR, 'URB_BarShared2'), fixtures.NativePart),
            fixtures.SharedBuild(folder / 'grown', dict(
                {edit: cls.full_rotation(name, where, rotation) for edit, name, where, rotation, _ in cls.FULL_ROTATIONS},
                **{cls.CAR_ABOUT_CORNER: cls.car_about_corner}), cls.grow, lambda name, edit, made: (made[0][name], made[1]))]
        cls.shared = {name: build for build in builds for name in build.edits}
        cls.addClassCleanup(delattr, cls, 'shared')     # the maps read back go with their folder, not held to the end

    def part(self, name):
        """This test's part of the shared build that carries the edit `name` (fixtures.SharedBuild.part)."""
        return self.shared[name].part(self, name)

    @staticmethod
    def grow(folder, edits):
        """The shared Grower's make (fixtures.SharedBuild): each edit, a function of the Grower and the source map
        returning what its test reads and the actors it adds, made in one Grower of the bar; their actors added to
        the level together; the map written and read again. Returns ({name: what its test reads}, the written map)."""
        p = lighting.Package(BAR)
        g = package_grow.Grower(str(BAR))
        got, actors = {}, []
        for name, edit in edits.items():
            got[name], added = edit(g, p)
            actors += added
        native_copy.add_to_level(g, p, actors)
        folder.mkdir(parents=True)
        out = folder / 'URB_BarNative.upk'
        g.write(str(out))
        return got, lighting.Package(out)

    def test_no_tile_names_an_actor_taken_out_of_the_level(self):
        """(F-156) The game frees an actor that is not in the level's list once the map has loaded, and a tile that
        named one made saving the battle crash. In the shared builds (a ladder moved, a door and a prop deleted, a van
        and a strip copied) no floor tile, link or interact point names one; the build records what it cleared."""
        import world_grid
        builds = {id(b): b for b in self.shared.values()}.values()
        native = [b.made for b in builds if b.made is not None and 'nativeCopies' in b.made[0]]
        self.assertEqual(len(native), 2)
        cleared = []
        for manifest, q in native:
            with self.subTest(map=q.path.name):
                gone = native_copy.taken_out(q)
                self.assertTrue(gone)
                wd = world_links.parse_container(world_grid.container_of(q)[1])
                for t in wd['floor'].values():
                    v = t['value']
                    self.assertFalse({v['actor'], v['volume'], *(l['obj'] for l in v['links'])} & gone, t['tile'])
                for c in wd['stores'][world_grid.INTERACT_STORE]['chunks']:
                    for t in c['tiles']:
                        self.assertFalse({pt['actor'] for pt in t['value']} & gone, t['tile'])
                cleared.append(manifest['nativeCopies'].get('tilesForgot'))
        # the first deletes door 7 and its frame and hides the ladder's original: their tiles named them
        self.assertTrue(cleared[0], cleared)

    def test_the_shared_builds_maps_read_back_as_a_whole_decode_reads_them(self):
        # the growing writer's check (follow-ups item 1.1) decodes only the blocks a write made and takes the rest
        # from the source's image: on the three maps the class wrote, that is the image a whole decode gives
        import package_edit
        import upkinfo
        raw = package_edit.package_bytes(str(BAR))
        src_h = upkinfo.summary(raw)
        full, _ = decomp.decompress_pkg(str(BAR))
        builds = {id(b): b for b in self.shared.values()}.values()
        written = [b.made[1].path for b in builds if b.made is not None]
        self.assertEqual(len(written), 3)
        for path in written:
            with self.subTest(map=path.name):
                b = path.read_bytes()
                h = upkinfo.summary(b)
                image, taken, decoded = decomp.decode_written(b, h, raw, src_h, full)
                self.assertEqual(image, decomp._decode(b, h))
                self.assertLess(decoded, taken // 5)

    def test_a_build_decodes_its_map_once(self):
        # the map a build writes is read back from the source's decoded blocks and kept (follow-ups item 1.1): a
        # build decodes the bar once, and neither the writer's check nor the readers after it decode the written map
        # whole (before, the check did: two decodes). It writes the map, then its tile data once more: the tiles near
        # the copy as the battle's rebuild will leave them (native_copy.rewrite_tiles, F-157)
        copy = dict(actor='XComLevelActor_37', location=[-1155.0, -1874.4, 0.0], rotation=[0, 0, 0])
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ):
            for name in (decomp.WORK_ENV, decomp.KEEP_ENV):
                os.environ.pop(name, None)
            decomp._MEMO.clear()
            before = dict(decomp.STATS)
            native_copy.build(native_copy.BuildState(BAR, d, 'URB_BarOneCopy', [copy]))
            self.assertEqual({k: decomp.STATS[k] - before[k] for k in ('decoded', 'written')},
                             dict(decoded=1, written=2))

    def test_a_sky_dome_collides_with_nothing_so_its_copy_seeds_no_tiles(self):
        # F-93: the Bar's two sky domes save no collision; its pieces collide
        p = self.p
        for name, expected in (('XComLevelActor_257', False), ('XComLevelActor_63', False),
                               ('XComLevelActor_10', True), ('XComDestructibleActor_10', True)):
            self.assertIs(native_copy.collides(p, p.by_name[PL + name]), expected, name)

    def test_the_walker_finds_a_destructibles_references(self):
        p = self.p
        ai = p.by_name[PL + 'XComDestructibleActor_294']
        e = p.exports[ai - 1]
        start = native_copy.legacy_props.props_start(p.data, e, p.names) - e['off']
        data = p.data[e['off']:e['off'] + e['size']]
        refs = {prop: struct.unpack_from('<i', data, at)[0] for prop, at in native_copy.Walker(p).refs(data, start, e['size'])}
        self.assertEqual(refs['StaticMeshComponent[0]'], p.by_name[PL + 'XComDestructibleActor_294.StaticMeshComponent_68'])
        self.assertEqual(refs['LightEnvironment[0]'],
                         p.by_name[PL + 'XComDestructibleActor_294.DynamicLightEnvironmentComponent_2248'])
        # the damage actions inside the DestroyedEvents structs are found too
        actions = [v for k, v in refs.items() if k.startswith('DestroyedEvents')]
        self.assertTrue(actions and all(p.exports[v - 1]['outer'] == ai for v in actions if v > 0))

    def test_arrays_that_hold_no_references_are_not_taken_for_them(self):
        # a van's floor volume's brush hull and its building's visibility group numbers (the inventory read them as
        # references to unrelated actors; a clone would have rewritten any that equalled a cloned index)
        p = self.p
        w = native_copy.Walker(p)
        for name in ('XComFloorVolume_0.BrushComponent_5', 'XComBuildingVolume_1'):
            i = p.by_name[PL + name]
            e = p.exports[i - 1]
            start = native_copy.legacy_props.props_start(p.data, e, p.names) - e['off']
            paths = [prop for prop, _ in w.refs(p.data[e['off']:e['off'] + e['size']], start, e['size'])]
            self.assertFalse([x for x in paths if any(n in x for n in native_copy.NOT_REFERENCES)], name)
        # the building's own references are still found
        i = p.by_name[PL + 'XComBuildingVolume_1']
        e = p.exports[i - 1]
        start = native_copy.legacy_props.props_start(p.data, e, p.names) - e['off']
        paths = [prop for prop, _ in w.refs(p.data[e['off']:e['off'] + e['size']], start, e['size'])]
        self.assertTrue(any('FloorVolumes' in x for x in paths) and any('ResidentActor' in x for x in paths))

    @staticmethod
    def car_about_corner(g, p):
        """The shared Grower's edit of the test below: the police car cloned as one assembly, a quarter turn about a
        tile corner and a move, as the compiler's grid move would make, and a rebuild volume over it."""
        names = ['XComDestructibleActor_64', 'XComFracLevelActor_45', 'XComDestructibleActor_143']
        old = {n: p.by_name[PL + n] for n in names}
        corner = (-2784.0, -1920.0)
        members = []
        for n in names:
            loc = list(p.own(old[n], 'Location'))
            rot = [int(v) for v in p.own(old[n], 'Rotation', [0, 0, 0])]
            x, y = loc[0] - corner[0], loc[1] - corner[1]
            members.append((old[n], [-y + corner[0] + 30 * 96, x + corner[1], loc[2]], [rot[0], rot[1] + 16384, rot[2]]))
        infos = native_copy.clone_assembly(g, p, members)
        tile = native_copy.add_tiles_box(g, p, native_copy.assembly_box(p, members))
        return (dict(names=names, old=old, members=members, infos=infos, tile=tile),
                [info['actor'] for info in infos] + [tile['volume']['export']])

    def test_an_assemblys_parts_are_cloned_together_and_point_at_each_others_copies(self):
        # the police car: its body names its glass as HidingPartner, the glass's fragment columns name the body and
        # the light bar; a quarter turn about a tile corner and a move, as the compiler's grid move would make (in the
        # shared Grower: car_about_corner)
        p = self.p
        with self.part(self.CAR_ABOUT_CORNER) as (made, q):
            names, old, members, infos, tile = (made[k] for k in ('names', 'old', 'members', 'infos', 'tile'))
            new = {n: info['actor'] for n, info in zip(names, infos)}
            originals = set()
            for n in names:
                originals |= set(native_copy.subtree(p, old[n]))
            qw = native_copy.Walker(q)

            def refs(i):
                e = q.exports[i - 1]
                start = native_copy.legacy_props.props_start(q.data, e, q.names) - e['off']
                data = q.data[e['off']:e['off'] + e['size']]
                return [(prop, struct.unpack_from('<i', data, at)[0]) for prop, at in qw.refs(data, start, e['size'])]
            body = dict(refs(new['XComDestructibleActor_64']))
            self.assertEqual(body['HidingPartner[0]'], new['XComFracLevelActor_45'])
            columns = [v for prop, v in refs(new['XComFracLevelActor_45']) if 'DestructibleActor' in prop]
            self.assertTrue(columns)
            self.assertEqual(set(columns), {new['XComDestructibleActor_64'], new['XComDestructibleActor_143']})
            # no clone of any member points at an original member's export; the originals keep their own links
            for info in infos:
                for clone in info['mapping'].values():
                    self.assertFalse({v for _, v in refs(clone)} & originals, q.name(clone))
            self.assertEqual(dict(refs(old['XComDestructibleActor_64']))['HidingPartner[0]'], old['XComFracLevelActor_45'])
            # each clone stands at its pose; one rebuild volume covers the whole car
            for (_, loc, rot), n in zip(members, names):
                self.assertEqual([round(v, 3) for v in q.own(new[n], 'Location')], [round(v, 3) for v in loc])
                self.assertEqual(list(q.own(new[n], 'Rotation')), rot)
            box = native_copy.assembly_box(p, members)
            lo, hi = native_copy.brush_box(q, tile['volume']['export'])
            self.assertTrue(lo[0] <= box[0] and hi[0] >= box[1] and lo[1] <= box[2] and hi[1] >= box[3])

    def test_build_makes_an_assembly_in_one_piece(self):
        # the Build's copies file: the car's three copies share an assembly; the manifest keeps the move
        p = self.p
        names = ['XComDestructibleActor_64', 'XComFracLevelActor_45', 'XComDestructibleActor_143']
        copies = []
        for n in names:
            i = p.by_name[PL + n]
            loc = list(p.own(i, 'Location'))
            copies.append(dict(actor=n, location=[loc[0], loc[1] + 288, loc[2]],
                               rotation=[int(v) for v in p.own(i, 'Rotation', [0, 0, 0])],
                               assembly='add:XComDestructibleActor_64_copy1', family='car'))
        move = dict(id='add:XComDestructibleActor_64_copy1', family='car', members=names, turns=0, translation=[0, 288, 0])
        copies.append(dict(actor='XComLevelActor_37', location=[-1155.0, -1874.4, 0.0], rotation=[0, 0, 0]))
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(BAR, d, 'URB_BarCars', copies, assemblies=[move]))
            sec = m['nativeCopies']['copies']
            self.assertEqual([c.get('assembly') for c in sec], [move['id']] * 3 + [None])
            self.assertEqual([c['tiles'] is not None for c in sec], [True, False, False, True])
            self.assertEqual(m['nativeCopies']['assemblies'], [move])
            # The assembly's broad rebuild also reaches a stock ladder. Verify the extra
            # volume separately from the four actors and two volumes belonging to the edit.
            import ladder_rebuild
            report = m['nativeCopies']['originalLadders']
            volume, = report['added']
            path = Path(d) / 'URB_BarCars.upk'
            built = lighting.Package(path)
            self.assertEqual(built.cls(volume), 'XComRebuildWorldDataVolume')
            self.assertEqual(m['nativeCopies']['level']['actorsAfter'] - m['nativeCopies']['level']['actorsBefore'], 7)
            self.assertTrue(any(r['topPlace'] == 0 and r['after']['down'] for r in report['climbs']))
            self.assertFalse(ladder_rebuild.protect(p, path, []))

    # the ladder's copy of the test below
    LADDER = dict(actor='XComLadder_3', location=[-1680.0, 528.0, 16.0], rotation=[0, 0, 0],
                  assembly='move:XComLadder_3', family='ladder')

    def test_a_ladder_copy_rebuilds_its_top_tile_first(self):
        # EXP-22 run 1's hazard case: XComLadder_3 (facing +X, no saved Rotation) moved two tiles along its wall. Its
        # copy's own volume adds the foot (11, 25, 0) before the top (12, 25, 6), X running outer and Z inner; the
        # small volume over the top tile, first in the level's list, puts the top first. The move without its climb
        # is in a shared build; with it, a build of its own (the move alone, and it counts the volumes)
        hide = [dict(name='XComLadder_3')]
        copy = self.LADDER
        with self.part(self.LADDER_PLAIN) as plain:
            order = native_copy.rebuild_order(plain.q)
            self.assertLess(order[(11, 25, 0)], order[(12, 25, 6)])
            self.assertEqual(plain.nc['ladders'], [])
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(
                BAR, d, 'URB_BarLadder', [dict(copy, ladder=dict(foot=[11, 25, 0], top=[12, 25, 6]))], hides=hide))
            [ladder] = m['nativeCopies']['ladders']
            self.assertLess(ladder['topPlace'], ladder['footPlace'])
            q = lighting.Package(Path(d) / 'URB_BarLadder.upk')
            volumes = [a for a in native_copy.level_actors(q) if a > 0 and q.cls(a) == 'XComRebuildWorldDataVolume']
            self.assertEqual(volumes[0], ladder['topVolume']['export'])
            self.assertEqual(len(volumes), 3)    # the top tile's, the copy's, the hidden original's
            self.assertEqual(q.own(ladder['export'], 'Rotation'), [0, 0, 0])
            self.assertEqual(q.own(ladder['export'], 'Location'), [-1680.0, 528.0, 16.0])
            # the top tile's volume reaches that tile alone
            c, r = native_copy.volume_sphere(q, volumes[0])
            self.assertAlmostEqual(r, 24.0, places=3)
            # a copy whose foot no volume reaches makes no climb: refused
            with self.assertRaises(ValueError):
                native_copy.ladder_order(q, [dict(copy='X', foot=[0, 0, 11], top=[12, 25, 6])])

    def test_a_ladder_copy_on_a_grown_map_rebuilds_its_top_tile_first(self):
        # a grown map has shell.py's whole-grid ground volume ahead in the level's list: it would queue the foot
        # (11, 25, 0) before the top (12, 25, 6), so the top tile's volume goes before it, as on the blank map
        import shell
        grid = native_copy.level_grid(self.p)
        copy = dict(actor='XComLadder_3', location=[-1680.0, 528.0, 16.0], rotation=[0, 0, 0],
                    assembly='move:XComLadder_3', family='ladder', ladder=dict(foot=[11, 25, 0], top=[12, 25, 6]))
        with tempfile.TemporaryDirectory() as d:
            grown = shell.equip(BAR, Path(d) / 'shell', grid=(grid['nx'] + 4, grid['ny']), ground=True)['shelled']
            m = native_copy.build(native_copy.BuildState(grown, Path(d) / 'out', 'URB_BarLadderGrown', [copy],
                                                         hides=[dict(name='XComLadder_3')]))
            [ladder] = m['nativeCopies']['ladders']
            self.assertLess(ladder['topPlace'], ladder['footPlace'])
            q = lighting.Package(Path(d) / 'out' / 'URB_BarLadderGrown.upk')
            volumes = [a for a in native_copy.level_actors(q) if a > 0 and q.cls(a) == 'XComRebuildWorldDataVolume']
            self.assertEqual(volumes[0], ladder['topVolume']['export'])

    def test_a_cloned_lamp_post_is_a_new_actor_of_the_level(self):
        p = self.p
        old = p.by_name[PL + 'XComLevelActor_37']
        g = package_grow.Grower(str(BAR))
        info = native_copy.clone_actor(g, p, old, (-1155.0, -1874.4, 0.0), (0, 16384, 0))
        native_copy.add_to_level(g, p, [info['actor']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_BarNative.upk'
            g.write(str(out))
            q = lighting.Package(out)
            new = info['actor']
            self.assertEqual(q.cls(new), 'XComLevelActor')
            self.assertTrue(q.name(new).startswith(PL + 'XComLevelActor_'))
            self.assertNotEqual(q.name(new), p.name(old))
            self.assertEqual(q.own(new, 'Location'), [-1155.0, -1874.4000244140625, 0.0])
            self.assertEqual(q.own(new, 'Rotation'), [0, 16384, 0])
            comp = q.own(new, 'StaticMeshComponent')
            self.assertEqual(comp, q.own(new, 'CollisionComponent'))
            self.assertEqual(q.exports[comp - 1]['outer'], new)
            self.assertEqual(q.own(comp, 'VisibilityId'), -1)
            self.assertEqual(q.exports[comp - 1]['arch'], p.exports[p.own(old, 'StaticMeshComponent') - 1]['arch'])
            sm = lightmap_fields.component_fields(q, comp)['lods'][0]['shadowMaps']
            self.assertEqual([q.exports[s - 1]['outer'] for s in sm], [comp])
            level = q.by_name['TheWorld.PersistentLevel']
            _, end = q.properties(level)
            owner, count = struct.unpack_from('<ii', q.data, end)
            self.assertEqual(struct.unpack_from('<i', q.data, end + 8 + 4 * (count - 1))[0], new)
            # the original stays as it was
            self.assertEqual(q.own(old, 'Location'), p.own(old, 'Location'))
            # every clone with a net index has a fresh one, from the package's count up (a clone keeping its
            # original's is a duplicate the game logs at every load)
            def net(pkg, i):
                e = pkg.exports[i - 1]
                return struct.unpack_from('<i', pkg.data, e['off'] + native_copy.net_index_offset(pkg, i))[0]
            count = p.header['gens'][0][2]
            fresh = sorted(net(q, n) for o, n in info['mapping'].items() if net(p, o) > 0)
            self.assertEqual(fresh, list(range(count, count + len(fresh))))
            self.assertEqual(q.header['gens'][0][2], count + len(fresh))

    # the pieces of the test below, each cloned in the shared Grower (full_rotation): its edit's name, the piece, its
    # place (None: where it stands), its rotation, and whether its mesh is this map's
    FULL_ROTATIONS = ((PROP_TURNED, 'XComDestructibleActor_100', None, (1024, 8192, -2048), True),
                      (MESHLESS_TURNED, 'XComLevelActor_5', (64.0, -32.0, 8.0), (0, -16384, 0), False))

    @staticmethod
    def full_rotation(name, where, rotation):
        """A shared Grower's edit of the test below: the piece `name` cloned at `where` (None: where it stands) and
        `rotation`."""
        def edit(g, p):
            old = p.by_name[PL + name]
            info = native_copy.clone_actor(g, p, old, where or p.own(old, 'Location'), rotation)
            return info, [info['actor']]
        return edit

    def test_a_piece_at_the_default_pose_takes_a_full_rotation(self):
        # a piece standing at rotation 0 saves no Rotation (XComLevelActor_5 no Location either): the copy's are added
        p = self.p
        for edit, name, where, rotation, has_mesh in self.FULL_ROTATIONS:
            old = p.by_name[PL + name]
            self.assertIsNone(p.own(old, 'Rotation', None))
            where = where or p.own(old, 'Location')
            with self.part(edit) as (info, q):
                new = info['actor']
                self.assertEqual(q.own(new, 'Rotation'), list(rotation))
                self.assertEqual(q.own(new, 'Location'), [float(np.float32(v)) for v in where])
                self.assertEqual(q.own(new, 'StaticMeshComponent'), info['mapping'][p.own(old, 'StaticMeshComponent')])
                self.assertIsNone(q.own(old, 'Rotation', None))
                if not has_mesh:
                    continue        # its mesh is another package's
                # the copy's box follows the full rotation
                box = native_copy.piece_box(q, new, where, rotation)
                self.assertEqual(box, native_copy.piece_box(p, old, where, rotation))
                self.assertNotEqual(box, native_copy.piece_box(p, old, where, (0, 0, 0)))

    def test_copies_link_the_parts_copied_with_them_and_their_break_groups(self):
        p = self.p
        w = native_copy.Walker(p)
        g = package_grow.Grower(str(BAR))

        def own(name):
            i = p.by_name[PL + name]
            return i, list(p.own(i, 'Location')), [int(v) for v in p.own(i, 'Rotation', [0, 0, 0])]
        table, table_at, table_rot = own('XComDestructibleActor_491')     # a pool table: it lists its top as a child
        top, top_at, top_rot = own('XComDestructibleActor_45')
        e = p.exports[table - 1]
        start = native_copy.legacy_props.props_start(p.data, e, p.names) - e['off']
        self.assertEqual(native_copy.object_array(w, p.data[e['off']:e['off'] + e['size']], start, 'AffectedChildren'),
                         [top])
        shift = [400.0, 0.0, 0.0]
        jobs = [('XComDestructibleActor_491', [a + b for a, b in zip(table_at, shift)], table_rot, 0),
                ('XComDestructibleActor_45', [a + b for a, b in zip(top_at, shift)], top_rot, 0),
                ('XComDestructibleActor_491', [a + b for a, b in zip(table_at, (0.0, 900.0, 0.0))], table_rot, 0),
                ('XComDestructibleActor_29', [-1200.0, -1008.0, 0.0], [0, 0, 0], 1),
                ('XComDestructibleActor_13', [-1872.0, -1008.0, 0.0], [0, 0, 0], 1)]
        made = []
        for name, where, rot, group in jobs:
            info = native_copy.clone_actor(g, p, p.by_name[PL + name], where, rot)
            made.append(dict(actor=name, location=where, rotation=rot, info=info, breakGroup=group))
        dumpster = p.by_name[PL + 'XComDestructibleActor_61']
        groups, notes = native_copy.link_children(g, p, made, [dict(name='XComDestructibleActor_61', group=1)])
        native_copy.add_to_level(g, p, [m['info']['actor'] for m in made])
        new = [m['info']['actor'] for m in made]
        self.assertEqual(groups, {1: [new[3], new[4], dumpster]})
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_BarNative.upk'
            g.write(str(out))
            q = lighting.Package(out)
            qw = native_copy.Walker(q)

            def children(i):
                e = q.exports[i - 1]
                start = native_copy.legacy_props.props_start(q.data, e, q.names) - e['off']
                return native_copy.object_array(qw, q.data[e['off']:e['off'] + e['size']], start, 'AffectedChildren')
            # the table moved with its top lists the top's copy; the table copied alone lists nothing of the original's
            self.assertEqual(children(new[0]), [new[1]])
            self.assertEqual(children(new[2]), [])
            self.assertEqual(notes[new[2]], [dict(child='XComDestructibleActor_45', copy=None)])
            self.assertEqual(children(table), [top])                 # the original keeps its own
            # the group: each member lists the others (the keg keeps its original's empty slots)
            self.assertEqual(children(new[3]), [new[4], dumpster])
            self.assertEqual([c for c in children(new[4]) if c], [new[3], dumpster])
            self.assertEqual(children(dumpster)[-2:], [new[3], new[4]])

    def test_a_door_leafs_box_comes_from_its_skeletal_mesh(self):
        # G4: the leaf draws a skeletal mesh and saves an unused StaticMeshComponent (no mesh): its box is the skeletal
        # mesh's in its reference pose, closed in its doorway; it has no lighting textures
        p = self.p
        leaf = p.by_name[PL + 'XComInteractiveLevelActor_6']
        box = native_copy.piece_box(p, leaf, p.own(leaf, 'Location'), p.own(leaf, 'Rotation', [0, 0, 0]))
        self.assertEqual([round(v) for v in box], [-858, -774, 662, 682, 18, 171])
        self.assertTrue(native_copy.has_mesh(p, leaf))
        self.assertEqual(native_copy.lighting_textures(p, native_copy.subtree(p, leaf)), [])

    @staticmethod
    def door_moved(p):
        """The shared build's edit of the test below."""
        names = ['XComDestructibleActor_60', 'XComInteractiveLevelActor_6']
        copies = []
        for n in names:
            i = p.by_name[PL + n]
            loc = list(p.own(i, 'Location'))
            copies.append(dict(actor=n, location=[loc[0] + 96, loc[1], loc[2]], rotation=[0, 0, 0],
                               assembly='move:XComInteractiveLevelActor_6', family='door'))
        return dict(copies=copies,
                    hides=[dict(name=n) for n in names + ['XComDestructibleActor_65', 'XComInteractiveLevelActor_7']])

    def test_a_door_copy_joins_its_walls_columns_and_its_floors_cutaway(self):
        # G8 and G7, on the bar's inner wall (XComDecoFracLevelActor_16): door 6 moved one tile along it, door 7
        # deleted. The copies are listed in the wall's columns as the original was, a tile along (the frame's MinZ
        # kept), and in floor 0's cutaway of the bar; the hidden doors leave every column (in a shared build: no other
        # edit of that build is listed in, or lists, the inner wall's columns)
        p = self.p
        with self.part(self.DOOR_MOVED) as part:
            names, hides = [c['actor'] for c in part.edit['copies']], part.edit['hides']
            nc = part.nc
            new = {c['actor']: c['export'] for c in nc['copies']}
            self.assertEqual(nc['columns']['XComDecoFracLevelActor_16']['dropped'], 36)
            self.assertEqual(len(nc['columns']['XComDecoFracLevelActor_16']['added']), 16)
            self.assertEqual(nc['floorCaches'], [dict(copy=n, building='XComBuildingVolume_0', floor=0) for n in names])
            q = part.q
            level = q.by_name['TheWorld.PersistentLevel']
            listed = {}
            for i in range(1, len(q.exports) + 1):
                if q.cls(i) in native_copy.FRACTURING and q.exports[i - 1]['outer'] == level:
                    for c in q.structs(q.own(i, 'FragmentColumns')):
                        for e in q.structs(c.get(('DestructibleCache', 0), {}).get('value')):
                            listed.setdefault(e[('DestructibleActor', 0)]['value'], []).append(
                                (q.name(i).split('.')[-1], e.get(('MinZ', 0), {}).get('value')))
            for h in hides:
                self.assertNotIn(p.by_name[PL + h['name']], listed)
            self.assertEqual(set(listed[new['XComDestructibleActor_60']]), {('XComDecoFracLevelActor_16', 15.0)})
            self.assertEqual(len(listed[new['XComInteractiveLevelActor_6']]), 8)
            cached = {}
            for i, name in enumerate(q.paths, 1):
                if q.cls(i) == 'XComBuildingVolume' and q.exports[i - 1]['outer'] == level:
                    for k, row in enumerate(q.structs(q.own(i, 'Floors'))):
                        for e in q.structs(row.get(('m_aCachedActors', 0), {}).get('value')):
                            cached.setdefault(e[('ResidentActor', 0)]['value'], []).append((name.split('.')[-1], k))
            for n in names:
                self.assertEqual(cached[new[n]], [('XComBuildingVolume_0', 0)])

    @staticmethod
    def van_copied():
        """The shared build's edit of the test below: the compiler's poses."""
        poses = {'XComDestructibleActor_104': ([-1247.21, -957.18, 0.0], [0, 49152, 0]),
                 'XComDestructibleActor_524': ([-1247.21, -957.18, 0.0], [0, 16384, 0]),
                 'XComDestructibleActor_525': ([-1247.21, -955.18, 0.0], [0, 16384, 0]),
                 'XComDestructibleActor_527': ([-1247.21, -957.18, 0.0], [0, 16384, 0]),
                 'XComFracLevelActor_16': ([-1247.21, -955.18, 0.0], [0, 16384, 0]),
                 'XComLevelActor_217': ([-1247.21, -955.18, 0.0], [0, 16384, 0]),
                 'XComLevelActor_226': ([-1247.21, -957.18, 0.0], [0, 16384, 0])}
        return dict(copies=[dict(actor=n, location=at, rotation=rot, assembly='add:XComDestructibleActor_527_copy4',
                                 family='van') for n, (at, rot) in poses.items()])

    def test_a_van_copy_takes_its_building_and_floor_volumes_along(self):
        # plan section 7.6, EXP-24 run 3's delivery van (cab 527) copied a quarter turn round (the compiler's poses):
        # its building and two floor volumes are cloned and turned with it; the copied building lists the parts'
        # copies (the cab with its CutdownFloor) and drops the three pieces under the original van; its floor volumes
        # and roof group point at the clones; its visibility groups are emptied (in a shared build: no other edit of
        # that build stands in the van's building)
        p = self.p
        with self.part(self.VAN_COPIED) as part:
            (van,) = part.nc['vans']
            self.assertEqual(van['building']['original'], 'XComBuildingVolume_3')
            self.assertEqual(sorted(van['dropped']), ['XComLevelActor_151', 'XComLevelActor_205', 'XComLevelActor_274'])
            self.assertEqual(van['outside'], [])
            self.assertEqual(sorted(f['original'] for f in van['floorVolumes']), ['XComFloorVolume_2', 'XComFloorVolume_3'])
            self.assertEqual(part.nc['floorCaches'], [])
            q = part.q
            sec = {c['actor']: c['export'] for c in part.nc['copies']}
            b = van['building']['export']
            # the building turned about the cab as the van turns: (-619, -481) is 50 east of the cab's (-669, -481)
            self.assertEqual(q.own(b, 'Rotation'), [0, 16384, 0])
            for x, y in zip(q.own(b, 'Location'), [-1247.21, -907.18, 364.0]):
                self.assertAlmostEqual(x, y, delta=0.5)
            floors = q.structs(q.own(b, 'Floors'))
            listed = [[(e[('ResidentActor', 0)]['value'], e.get(('CutdownFloor', 0), {}).get('value')) for e in
                       q.structs(f[('m_aCachedActors', 0)]['value'])] for f in floors]
            self.assertEqual(sorted(listed[0]), sorted([(sec['XComDestructibleActor_527'], 1)] + [
                (sec[n], None) for n in ('XComDestructibleActor_524', 'XComDestructibleActor_104',
                                         'XComDestructibleActor_525', 'XComLevelActor_217')]))
            self.assertEqual(listed[1], [(sec['XComLevelActor_226'], None)])
            volumes = {f['original']: f['export'] for f in van['floorVolumes']}
            self.assertEqual([q.refs(f[('FloorVolumes', 0)]['value']) for f in floors],
                             [[volumes['XComFloorVolume_3']], [volumes['XComFloorVolume_2']]])
            for v in volumes.values():
                self.assertEqual(q.own(v, 'Rotation'), [0, 16384, 0])
            groups = q.structs(q.own(b, 'ExternalMeshGroups'))
            self.assertEqual(q.refs(groups[0][('m_aActors', 0)]['value']), [sec['XComLevelActor_226']])
            self.assertEqual(struct.unpack_from('<i', q.own(b, 'VisGroupIdxToHideWhenOccluding'))[0], 0)
            # the clones are in the level's actor list; the original's building keeps its lists
            level = q.by_name['TheWorld.PersistentLevel']
            e = q.exports[level - 1]
            _, end = q.properties(level)
            count = struct.unpack_from('<i', q.data, end + 4)[0]
            actors = set(struct.unpack_from(f'<{count}i', q.data, end + 8))
            self.assertTrue({b, *volumes.values()} <= actors)
            self.assertEqual(q.own(q.by_name[PL + 'XComBuildingVolume_3'], 'Floors'),
                             p.own(p.by_name[PL + 'XComBuildingVolume_3'], 'Floors'))

    def test_a_deleted_vans_building_leaves_the_level_with_it(self):
        # the moving van (cab 101, 14 parts) deleted: its building and floor volumes leave the level's actor list too
        names = ['XComDestructibleActor_101', 'XComDestructibleActor_165', 'XComDestructibleActor_17',
                 'XComDestructibleActor_180', 'XComDestructibleActor_188', 'XComDestructibleActor_190',
                 'XComDestructibleActor_194', 'XComDestructibleActor_195', 'XComDestructibleActor_28',
                 'XComDestructibleActor_47', 'XComDestructibleActor_59', 'XComFracLevelActor_15', 'XComLevelActor_1',
                 'XComLevelActor_7']
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(BAR, d, 'URB_BarNoVan', [],
                                                         hides=[dict(name=n) for n in names]))
            self.assertEqual(m['nativeCopies']['hiddenBuildings'],
                             [dict(building='XComBuildingVolume_1', volumes=['XComFloorVolume_0', 'XComFloorVolume_1'])])
            q = lighting.Package(Path(d) / 'URB_BarNoVan.upk')
            level = q.by_name['TheWorld.PersistentLevel']
            _, end = q.properties(level)
            count = struct.unpack_from('<i', q.data, end + 4)[0]
            actors = set(struct.unpack_from(f'<{count}i', q.data, end + 8))
            for n in ('XComBuildingVolume_1', 'XComFloorVolume_0', 'XComFloorVolume_1', 'XComBuildingVolume_3'):
                self.assertEqual(q.by_name[PL + n] in actors, n == 'XComBuildingVolume_3', n)

    # the police car's copy of the test below: the compiler's poses
    CAR_POSES = {'XComDestructibleActor_64': [-1341.8371, -856.3627, 0.0],
                 'XComDestructibleActor_143': [-1341.9375, -857.7891, 0.0],
                 'XComFracLevelActor_45': [-1341.7027, -854.3664, 0.0]}

    @classmethod
    def car_turned(cls):
        """The shared build's edit of the test below."""
        return dict(copies=[dict(actor=n, location=at, rotation=[0, 15656, 0],
                                 assembly='add:XComDestructibleActor_64_copy1', family='car')
                            for n, at in cls.CAR_POSES.items()])

    def test_a_car_copys_glass_columns_turn_and_move_with_it(self):
        # G8's glass half, EXP-24 run 1's police car: body 64, light bar 143 and glass 45 copied a quarter turn round
        # (the compiler's poses). Each of the copy's columns is the original's box carried by the move, and names the
        # body's and the light bar's copies with the original's MinZ (in a shared build)
        p = self.p
        poses = self.CAR_POSES
        with self.part(self.CAR_TURNED) as part:
            sec = {c['actor']: c for c in part.nc['copies']}
            self.assertEqual(sec['XComFracLevelActor_45']['columns'], dict(columns=6, dropped=0))
            q = part.q
            old = p.by_name[PL + 'XComFracLevelActor_45']
            before = (p.own(old, 'Location'), p.own(old, 'Rotation'))
            after = (poses['XComFracLevelActor_45'], [0, 15656, 0])
            originals = p.structs(p.own(old, 'FragmentColumns'))
            moved = q.structs(q.own(sec['XComFracLevelActor_45']['export'], 'FragmentColumns'))
            self.assertEqual(len(moved), len(originals))
            for a, b in zip(originals, moved):
                va, vb = (struct.unpack('<6f', c[('Bounds', 0)]['value'][:24]) for c in (a, b))
                want = native_copy.moved_box([va[0], va[3], va[1], va[4], va[2], va[5]], before, after)
                for x, y in zip(want, [vb[0], vb[3], vb[1], vb[4], vb[2], vb[5]]):
                    self.assertAlmostEqual(x, y, delta=0.01)
                got = [(e[('DestructibleActor', 0)]['value'], e[('MinZ', 0)]['value'])
                       for e in q.structs(b[('DestructibleCache', 0)]['value'])]
                self.assertEqual([v for v, _ in got], [sec['XComDestructibleActor_64']['export'],
                                                       sec['XComDestructibleActor_143']['export']])

    # ---- fracturing pieces of their own (walls, storey floors) and physics props, built since 9 November 2026
    @staticmethod
    def wall_columns(pkg, index):
        """A fracturing piece's columns in a written package: [(box [x0, x1, y0, y1, z0, z1], the actors its
        DestructibleCache names, the (actor, column) pairs its FracActorCache names)]."""
        out = []
        for c in pkg.structs(pkg.own(index, 'FragmentColumns')):
            v = struct.unpack('<6f', c[('Bounds', 0)]['value'][:24])
            out.append(([v[0], v[3], v[1], v[4], v[2], v[5]],
                        [e[('DestructibleActor', 0)]['value'] for e in pkg.structs(c.get(('DestructibleCache', 0), {}).get('value'))],
                        [(e[('FracActor', 0)]['value'], e.get(('ColumnIndex', 0), {}).get('value', 0))
                         for e in pkg.structs(c.get(('FracActorCache', 0), {}).get('value'))]))
        return out

    @staticmethod
    def level_actors(pkg):
        _, end = pkg.properties(pkg.by_name['TheWorld.PersistentLevel'])
        return set(struct.unpack_from(f"<{struct.unpack_from('<i', pkg.data, end + 4)[0]}i", pkg.data, end + 8))

    def moved_south(self, names, tiles=9, **extra):
        p = self.p
        out = []
        for n in names:
            i = p.by_name[PL + n]
            loc = list(p.own(i, 'Location'))
            out.append(dict(actor=n, location=[loc[0], loc[1] - 96.0 * tiles, loc[2]],
                            rotation=list(p.own(i, 'Rotation', [0, 0, 0])), **extra))
        return out

    def test_a_wall_copy_takes_its_columns_and_the_doors_copied_with_it(self):
        # The bar's inner wall (XComDecoFracLevelActor_16, 33 columns) copied 9 tiles south with door 6 and its frame,
        # by one move: each column's box is carried, the copy lists the door's copies where the wall listed the door,
        # every other piece the wall listed (door 7, the pictures, the shelves) and every neighbouring wall's column
        # is dropped, and the door's copies are listed once (the columns' own listing, not again by edit_columns)
        p = self.p
        wall, door = 'XComDecoFracLevelActor_16', ['XComDestructibleActor_60', 'XComInteractiveLevelActor_6']
        copies = self.moved_south([wall]) + self.moved_south(door, assembly='add:XComInteractiveLevelActor_6_copy2',
                                                              family='door')
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(BAR, d, 'URB_BarWall', copies))
            nc = m['nativeCopies']
            sec = {c['actor']: c for c in nc['copies']}
            old = p.by_name[PL + wall]
            originals = self.wall_columns(p, old)
            listed = sum(a in [p.by_name[PL + n] for n in door] for _, names, _ in originals for a in names)
            everything = sum(len(names) for _, names, _ in originals)
            beside = sum(len(near) for *_, near in originals)
            self.assertGreater(listed, 0)
            self.assertGreater(beside, 0)
            self.assertEqual(sec[wall]['columns'], dict(columns=33, dropped=everything - listed, carried=listed,
                                                        neighbours=dict(kept=0, dropped=beside)))
            self.assertNotIn('assembly', sec[wall])
            q = lighting.Package(Path(d) / 'URB_BarWall.upk')
            new = sec[wall]['export']
            self.assertEqual(q.cls(new), 'XComDecoFracLevelActor')
            self.assertIn(new, self.level_actors(q))
            before = (p.own(old, 'Location'), p.own(old, 'Rotation'))
            after = (sec[wall]['location'], sec[wall]['rotation'])
            moved = self.wall_columns(q, new)
            self.assertEqual(len(moved), 33)
            copy_of = {p.by_name[PL + n]: sec[n]['export'] for n in door}
            for (box, names, _), (new_box, new_names, near) in zip(originals, moved):
                for x, y in zip(native_copy.moved_box(box, before, after), new_box):
                    self.assertAlmostEqual(x, y, delta=0.01)
                self.assertEqual(new_names, [copy_of[a] for a in names if a in copy_of])
                self.assertEqual(near, [])
            # the original wall is as it was, and no column of the map names the copies but the wall copy's
            self.assertEqual(self.wall_columns(q, old), originals)
            self.assertEqual(nc['columns'], {})
            # the wall's copy has its own component (and no lighting textures of its own in an unbaked build)
            comp = q.own(new, 'FracturedStaticMeshComponent', 0)
            self.assertEqual(q.exports[comp - 1]['outer'], new)
            self.assertEqual(q.own(comp, 'VisibilityId', 0), -1)
            self.assertEqual(q.own(comp, 'EditorPaintedVisibleFragments'), p.own(p.own(old, 'FracturedStaticMeshComponent', 0),
                                                                                  'EditorPaintedVisibleFragments'))

    def test_a_hidden_wall_leaves_its_neighbours_columns_and_a_door_copy_joins_a_walls_copy(self):
        # The inner cross wall (XComDecoFracLevelActor_17) deleted: the walls and the roof slab beside it stop listing
        # its columns. The inner wall copied 9 tiles south on its own, and door 7 (with its frame) copied into that
        # copy's other doorway, 7 tiles east and 9 south (another move than the wall's): the door's copies join the
        # wall copy's columns there (edit_columns), as a door moved along a wall of the map joins that wall's
        p = self.p
        wall, gone, door = 'XComDecoFracLevelActor_16', 'XComDecoFracLevelActor_17', ['XComDestructibleActor_65', 'XComInteractiveLevelActor_7']
        copies = self.moved_south([wall])
        for c in self.moved_south(door, assembly='add:XComInteractiveLevelActor_7_copy2', family='door'):
            copies.append(dict(c, location=[c['location'][0] + 96.0 * 7, c['location'][1], c['location'][2]]))
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(BAR, d, 'URB_BarWalls', copies, hides=[dict(name=gone)]))
            nc = m['nativeCopies']
            sec = {c['actor']: c for c in nc['copies']}
            q = lighting.Package(Path(d) / 'URB_BarWalls.upk')
            actors = self.level_actors(q)
            hidden = p.by_name[PL + gone]
            self.assertNotIn(hidden, actors)
            level = q.by_name['TheWorld.PersistentLevel']
            listing = 0
            for i in range(1, len(p.exports) + 1):
                if p.cls(i) in native_copy.FRACTURING and p.exports[i - 1]['outer'] == p.by_name['TheWorld.PersistentLevel']:
                    listing += sum(a == hidden for *_, near in self.wall_columns(p, i) for a, _ in near)
            self.assertGreater(listing, 0)
            dropped = 0
            for i in actors:
                if i > 0 and q.cls(i) in native_copy.FRACTURING and q.exports[i - 1]['outer'] == level:
                    for _, names, near in self.wall_columns(q, i):
                        # nothing in the level lists a piece out of it
                        self.assertTrue(all(a in actors for a in names), q.name(i))
                        self.assertTrue(all(a in actors for a, _ in near), q.name(i))
            for name, change in nc['columns'].items():
                dropped += change.get('neighboursDropped', 0)
            # the wall's own copy dropped its listing of the hidden wall's columns with the rest (move_columns)
            copy_listing = sum(a == hidden for *_, near in self.wall_columns(p, p.by_name[PL + wall]) for a, _ in near)
            self.assertEqual(dropped, listing)
            self.assertGreater(copy_listing, 0)
            self.assertEqual(sec[wall]['columns']['neighbours']['kept'], 0)
            # the door's copies in the wall copy's columns, and in no column of the map's own walls
            key = '%s copy %d' % (wall, sec[wall]['export'])
            self.assertEqual(sorted({a['copy'] for a in nc['columns'][key]['added']}), sorted(door))
            new = self.wall_columns(q, sec[wall]['export'])
            for n in door:
                self.assertGreaterEqual(sum(sec[n]['export'] in names for _, names, _ in new), 5, n)
                self.assertTrue(all(names.count(sec[n]['export']) <= 1 for _, names, _ in new))
            self.assertEqual(sum(sec[n]['export'] in names for n in door
                                 for _, names, _ in self.wall_columns(q, q.by_name[PL + wall])), 0)

    @staticmethod
    def strip(p, dz):
        """The edit of the test below: the upstairs floor strip copied 2 tiles north and `dz` up, turned round."""
        loc = list(p.own(p.by_name[PL + 'XComFracLevelActor_17'], 'Location'))
        return dict(copies=[dict(actor='XComFracLevelActor_17', rotation=[0, 32768, 0],
                                 location=[loc[0], loc[1] + 192.0, loc[2] + dz])])

    def test_a_storey_floor_copy_moved_up_takes_its_fragment_heights_along(self):
        # The upstairs floor strip (XComFracLevelActor_17: fragments saved at world z 208..210) copied 2 tiles north
        # and 3 levels up: its component's FragmentBoundsMinZ and MaxZ, its columns' boxes and its fragments' MinZ all
        # rise by 192. Copied at its own height (EXP-28 run 1), they stay as they are. Moved up, it is in the class's
        # shared build; at its own height, a build of its own (a copy alone)
        p = self.p
        old = p.by_name[PL + 'XComFracLevelActor_17']
        comp = p.own(old, 'FracturedStaticMeshComponent', 0)
        self.assertEqual((p.own(comp, 'FragmentBoundsMinZ'), p.own(comp, 'FragmentBoundsMaxZ')), (208.0, 210.0))

        def check(sec, q, dz):
            new = q.own(sec['export'], 'FracturedStaticMeshComponent', 0)
            self.assertEqual((q.own(new, 'FragmentBoundsMinZ'), q.own(new, 'FragmentBoundsMaxZ')), (208.0 + dz, 210.0 + dz))
            # the original's are untouched
            self.assertEqual((q.own(comp, 'FragmentBoundsMinZ'), q.own(comp, 'FragmentBoundsMaxZ')), (208.0, 210.0))
            for (box, *_), (moved, *_) in zip(self.wall_columns(p, old), self.wall_columns(q, sec['export'])):
                self.assertAlmostEqual(moved[4], box[4] + dz, delta=0.01)
                self.assertAlmostEqual(moved[5], box[5] + dz, delta=0.01)
                self.assertAlmostEqual(moved[2], box[2] + 192.0, delta=0.01)
        with self.part(self.STRIP_UP) as part:
            (sec,) = part.nc['copies']
            check(sec, part.q, 192.0)
        with self.subTest(dz=0.0), tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(BAR, d, 'URB_BarStrip', **self.strip(p, 0.0)))
            check(m['nativeCopies']['copies'][0], lighting.Package(Path(d) / 'URB_BarStrip.upk'), 0.0)

    @staticmethod
    def corpse(p):
        """The shared build's edit of the test below."""
        loc = list(p.own(p.by_name[PL + 'KAsset_0'], 'Location'))
        return dict(copies=[dict(actor='KAsset_0', location=[loc[0] + 187.5, loc[1] + 20.0, loc[2]], rotation=[0, 5000, 0])],
                    hides=[dict(name='KAsset_1')])

    def test_a_physics_prop_is_cloned_with_its_skeletal_mesh(self):
        # A corpse (KAsset_0: a skeletal mesh with a physics asset, lit live) copied to a pose off the grid, and
        # KAsset_1 deleted: the copy is a KAsset of the level with its own components, and no lighting textures (in a
        # shared build)
        p = self.p
        old = p.by_name[PL + 'KAsset_0']
        with self.part(self.CORPSE) as part:
            copies = part.edit['copies']
            (sec,) = part.nc['copies']
            self.assertEqual((len(sec['exports']), sec['textures']), (3, {}))
            self.assertIsNotNone(sec['tiles'])
            q = part.q
            new = sec['export']
            actors = self.level_actors(q)
            self.assertEqual(q.cls(new), 'KAsset')
            self.assertIn(new, actors)
            self.assertNotIn(p.by_name[PL + 'KAsset_1'], actors)
            self.assertTrue(np.allclose(q.own(new, 'Location'), copies[0]['location'], atol=1e-3))
            self.assertEqual(list(q.own(new, 'Rotation')), [0, 5000, 0])
            mesh = q.own(new, 'SkeletalMeshComponent', 0)
            self.assertEqual((q.cls(mesh), q.exports[mesh - 1]['outer']), ('SkeletalMeshComponent', new))
            self.assertEqual(q.own(new, 'CollisionComponent', 0), mesh)
            old_mesh = p.own(old, 'SkeletalMeshComponent', 0)
            # the same skeletal mesh and physics asset, and a light environment of its own
            for name in ('SkeletalMesh', 'PhysicsAsset'):
                self.assertEqual(q.name(q.own(mesh, name, 0)), p.name(p.own(old_mesh, name, 0)))
            env = q.own(mesh, 'LightEnvironment', 0)
            self.assertEqual(q.exports[env - 1]['outer'], new)
            self.assertNotEqual(env, p.own(old_mesh, 'LightEnvironment', 0))
            self.assertEqual(q.own(new, 'Tag'), p.own(old, 'Tag'))

    def test_hidden_pieces_leave_the_levels_list_and_their_parents_and_get_a_rebuild(self):
        p = self.p
        g = package_grow.Grower(str(BAR))
        top, table = p.by_name[PL + 'XComDestructibleActor_45'], p.by_name[PL + 'XComDestructibleActor_491']
        dumpster = p.by_name[PL + 'XComDestructibleActor_61']
        hidden, volumes = native_copy.hide_pieces(g, p, [dict(name='XComDestructibleActor_45'),
                                                         dict(name='XComDestructibleActor_61',
                                                              box=[-2740, -2640, -1390, -1290, 0, 120])])
        level = native_copy.add_to_level(g, p, volumes)
        self.assertEqual([h['name'] for h in hidden], ['XComDestructibleActor_45', 'XComDestructibleActor_61'])
        self.assertEqual(hidden[0]['unlinkedFrom'], ['XComDestructibleActor_491'])    # the table listed its top
        self.assertEqual(hidden[1]['box'], [-2740.0, -2640.0, -1390.0, -1290.0, 0.0, 120.0])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_BarHidden.upk'
            g.write(str(out))
            q = lighting.Package(out)
            lv = q.by_name['TheWorld.PersistentLevel']
            _, end = q.properties(lv)
            owner, count = struct.unpack_from('<ii', q.data, end)
            actors = list(struct.unpack_from(f'<{count}i', q.data, end + 8))
            self.assertEqual(count, level['actorsAfter'])
            self.assertNotIn(top, actors)
            self.assertNotIn(dumpster, actors)
            self.assertIn(table, actors)
            self.assertEqual(actors[-2:], volumes)
            self.assertEqual(actors.count(0) - 2, [*struct.unpack_from(f'<{level["actorsBefore"]}i', p.data,
                                                                         p.properties(lv)[1] + 8)].count(0))
            # the exports stay (building caches list the table's top), dormant
            self.assertEqual(q.cls(top), 'XComDestructibleActor')
            e = q.exports[table - 1]
            start = native_copy.legacy_props.props_start(q.data, e, q.names) - e['off']
            self.assertEqual(native_copy.object_array(native_copy.Walker(q), q.data[e['off']:e['off'] + e['size']],
                                                      start, 'AffectedChildren'), [])
            for v in volumes:
                self.assertEqual(q.cls(v), 'XComRebuildWorldDataVolume')

    def test_a_flat_piece_at_the_grids_bottom_gets_a_rebuild(self):
        # (EXP-78) a ground plane at the grid's bottom reaches no level from 1 up: it still gets a rebuild volume over
        # its tiles and the ring round them, reaching down to the grid's bottom
        p = self.p
        g = package_grow.Grower(str(BAR))
        grid = native_copy.level_grid(p)
        flat = [-1536.0, -1152.0, -960.0, -672.0, grid['oz'], grid['oz']]
        hidden, volumes = native_copy.hide_pieces(g, p, [dict(name='XComDestructibleActor_61', box=flat)])
        self.assertEqual(hidden[0]['tiles'][4:], [1, 1])
        self.assertEqual(volumes, [hidden[0]['volume']['export']])

    def test_a_hidden_piece_that_collides_with_nothing_gets_no_rebuild(self):
        # (F-201, the time of day's sky, T-S6) Bar's sky dome, 127,000 units across, collides with nothing: taken out, it
        # gets no rebuild volume over the whole grid and names no change; a piece that collides still gets its own
        p = self.p
        g = package_grow.Grower(str(BAR))
        dome = p.by_name[PL + 'XComLevelActor_257']
        self.assertFalse(native_copy.collides(p, dome))
        hidden, volumes = native_copy.hide_pieces(g, p, [dict(name='XComLevelActor_257'), dict(name='XComDestructibleActor_45')])
        self.assertEqual((hidden[0]['tiles'], hidden[0]['volume'], hidden[0]['collides']), (None, None, False))
        self.assertGreater(hidden[0]['box'][1] - hidden[0]['box'][0], 100000)
        self.assertEqual(volumes, [hidden[1]['volume']['export']])
        self.assertNotIn('collides', hidden[1])
        self.assertEqual(len(getattr(g, 'change_boxes', [])), 1)     # (the destructible's alone)
        # (a cleared map's hides get no volume of their own, and no mark either)
        hidden, _ = native_copy.hide_pieces(package_grow.Grower(str(BAR)), p, [dict(name='XComLevelActor_257')], volumes=False)
        self.assertNotIn('collides', hidden[0])

    def test_a_hidden_sky_dome_is_no_edit_of_the_relight(self):
        # (T-S6) Bar's dome turned over under the map casts in the bake's model, and its box holds the whole map: taken
        # out for the project's sky, the relight is not told, so it relights nothing for it; a destructible taken out is
        p = self.p
        under, upper = p.by_name[PL + 'XComLevelActor_63'], p.by_name[PL + 'XComLevelActor_257']
        self.assertTrue(native_copy.sky_dome(p, under) and native_copy.sky_dome(p, upper))
        self.assertFalse(native_copy.sky_dome(p, p.by_name[PL + 'XComDestructibleActor_45']))
        hidden = [dict(name=n, export=p.by_name[PL + n]) for n in ('XComLevelActor_63', 'XComLevelActor_257', 'XComDestructibleActor_45')]
        with tempfile.TemporaryDirectory() as d:
            st = native_copy.BuildState(BAR, d, 'URB_Bar_Sky', [], bake=True)
            st.p, st.hidden = p, hidden
            cmd = native_copy.relight_command(st, Path(d) / 'grown.upk', Path(d), 'URB_Bar_Sky', 'URB_Bar_Sky_Lighting', 600.0,
                                              None, None, None, None)
            self.assertNotIn('--light-edits', cmd)
            removed = relight_args(cmd).remove_caster
        self.assertEqual(removed, ['XComDestructibleActor_45'])

    def test_pieces_outside_the_maps_tiles_are_hidden_and_copied_without_a_rebuild(self):
        # the tutorial map's backdrop pieces stand two tiles past its level volume: a delete of one stopped the build
        p = self.p
        g = package_grow.Grower(str(BAR))
        outside = [-1200.0, -1100.0, -2400.0, -2300.0, 0.0, 120.0]        # the grid starts at y -1920
        dumpster = p.by_name[PL + 'XComDestructibleActor_61']
        hidden, volumes = native_copy.hide_pieces(g, p, [dict(name='XComDestructibleActor_61', box=outside),
                                                         dict(name='XComDestructibleActor_45')])
        self.assertEqual((hidden[0]['tiles'], hidden[0]['volume']), (None, None))
        self.assertEqual(volumes, [hidden[1]['volume']['export']])
        edits = len(g.edits)
        self.assertIsNone(native_copy.add_tiles_box(g, p, outside))
        self.assertEqual(len(g.edits), edits)                              # no seeds
        native_copy.add_to_level(g, p, volumes)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_BarOutside.upk'
            g.write(str(out))
            q = lighting.Package(out)
            _, end = q.properties(q.by_name['TheWorld.PersistentLevel'])
            count = struct.unpack_from('<i', q.data, end + 4)[0]
            actors = list(struct.unpack_from(f'<{count}i', q.data, end + 8))
            self.assertNotIn(dumpster, actors)                             # hidden all the same
            self.assertEqual(actors[-1:], volumes)

    def test_a_copys_tiles_are_seeded_and_a_rebuild_volume_covers_them(self):
        p = self.p
        old = p.by_name[PL + 'XComLevelActor_37']
        where, rotation = (-1155.0, -1874.4, 0.0), p.own(old, 'Rotation', [0, 0, 0])
        grid = native_copy.level_grid(p)
        self.assertEqual((round(grid['ox']), grid['oy'], grid['oz'], grid['nx'], grid['ny'], grid['nz']),
                         (-2784, -1920.0, 0.0, 52, 39, 12))
        g = package_grow.Grower(str(BAR))
        info = native_copy.clone_actor(g, p, old, where, rotation)
        tiles = native_copy.add_tiles_box(g, p, native_copy.piece_box(p, old, where, rotation))
        # the post crosses tiles 16-17 x 0-1 up to level 6; with a ring around and a level above, nothing was marked
        self.assertEqual(tiles['tiles'], [15, 18, 0, 2, 1, 7])
        self.assertEqual((tiles['seeded'], tiles['alreadyMarked']), (84, 0))
        vol = tiles['volume']
        native_copy.add_to_level(g, p, [info['actor'], vol['export']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_Bar.upk'
            g.write(str(out))
            q = lighting.Package(out)
            v = vol['export']
            # no archetype, as the game's own rebuild volumes (the class default object stands in)
            self.assertEqual((q.cls(v), q.exports[v - 1]['arch']), ('XComRebuildWorldDataVolume', 0))
            self.assertEqual(q.own(v, 'Tag'), 'XComRebuildWorldDataVolume')
            comp = q.own(v, 'BrushComponent')
            self.assertEqual(q.own(v, 'CollisionComponent'), comp)
            self.assertEqual((q.exports[comp - 1]['outer'], q.name(q.exports[comp - 1]['arch'])),
                             (v, 'XComGame.Default__XComRebuildWorldDataVolume.BrushComponent0'))
            self.assertEqual(q.own(v, 'Brush'), p.own(p.by_name[PL + native_copy.REBUILD_TEMPLATE], 'Brush'))
            # its box is the seeded tiles' (plus the plan's few units), so the rebuild reaches every seeded tile
            lo, hi = native_copy.brush_box(q, v)
            box = [c for pair in zip(lo, hi) for c in pair]
            self.assertTrue(np.allclose(box, vol['bounds'], atol=0.01))
            self.assertTrue(np.allclose(box, seed_map.world_of(tiles['tiles'], grid)[:4] + (-8.0, box[5]),
                                        atol=0.01))
            # the seeds read back; the template is untouched
            e = [i for i in range(1, len(q.exports) + 1) if q.cls(i) == 'XComWorldDataContainer'][0]
            blob = q.data[q.exports[e - 1]['off']:q.exports[e - 1]['off'] + q.exports[e - 1]['size']]
            _, at, _ = world_links.static_tiles(blob)
            self.assertTrue(all(struct.unpack_from('<I', blob, at[tuple(t)])[0] & 0xFFF == native_copy.SEED
                                for t in tiles['seededTiles']))
            template = q.by_name[PL + native_copy.REBUILD_TEMPLATE]
            self.assertEqual((q.cls(template), q.own(template, 'Location')),
                             ('TriggerVolume', p.own(template, 'Location')))
            level = q.by_name['TheWorld.PersistentLevel']
            _, end = q.properties(level)
            count = struct.unpack_from('<i', q.data, end + 4)[0]
            self.assertEqual(struct.unpack_from('<2i', q.data, end + 8 + 4 * (count - 2)), (info['actor'], v))

    def test_a_copys_extra_lights_come_from_the_lights_after_the_edit(self):
        # editor lights plan 4.3, step 3: with light edits, a copy's lightmap may list only lights that exist after
        # the edit, as they are after it: a deleted light drops out, a light moved to the copy's place joins
        import native_lights
        p = self.p
        old = p.by_name[PL + 'XComLevelActor_37']
        comp = p.own(old, 'StaticMeshComponent')
        where, rotation = (-1155.0, -1874.4, 0.0), p.own(old, 'Rotation', [0, 0, 0])
        reg = native_lights.source_registry(p)
        base = native_copy.extra_lights(p, comp, where, rotation, lights=list(reg.values()))
        self.assertEqual(base, native_copy.extra_lights(p, comp, where, rotation))       # the default: the source's
        p0 = reg['PointLight_0']
        state = native_lights.prepare(p, dict(
            deletes=[dict(name='SpotLight_17')],
            changes=[dict(name='PointLight_0', location=[where[0] + 50, where[1], 200.0], rotation=[0, 0, 0], set={},
                          before=dict(p0['raw']))]))
        after = native_copy.extra_lights(p, comp, where, rotation, lights=list(state['after'].values()))
        names = {x['light'].split('.')[-2]: x for x in after}
        self.assertNotIn('SpotLight_17', names)
        self.assertTrue(names['PointLight_0']['kept'])
        self.assertEqual(names['PointLight_0']['guid'], p0['guids']['LightmapGuid'])
        self.assertNotIn('PointLight_0', {x['light'].split('.')[-2] for x in base})

    def test_a_copy_with_its_own_lighting_reads_cloned_textures_and_lists_the_lights_of_its_place(self):
        p = self.p
        old = p.by_name[PL + 'XComLevelActor_37']
        comp = p.own(old, 'StaticMeshComponent')
        where, rotation = (-1155.0, -1874.4, 0.0), p.own(old, 'Rotation', [0, 0, 0])
        # midway to the next lamp post, its spotlight reaches the copy; the original's lightmap lists only its own
        extra = native_copy.extra_lights(p, comp, where, rotation)
        kept = [x['light'].split('.')[-2] for x in extra if x['kept']]
        self.assertIn('SpotLight_17', kept)
        self.assertNotIn('SpotLight_53', [x['light'].split('.')[-2] for x in extra])
        g = package_grow.Grower(str(BAR))
        info = native_copy.clone_actor(g, p, old, where, rotation, own_lighting=True,
                                       extra_guids={comp: [x['guid'] for x in extra if x['kept']]})
        native_copy.add_to_level(g, p, [info['actor']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_Bar.upk'
            g.write(str(out))
            # the grown map reads the original's texture caches where they are, through tfc-folder.txt
            lighting.link_caches(d, BAR.parent)
            self.assertEqual(lighting.cache_file(d, 'Lighting'), BAR.parent.resolve() / 'Lighting.tfc')
            q = lighting.Package(out)
            new_comp = info['mapping'][comp]
            a = lightmap_fields.component_fields(p, comp)['lods'][0]
            b = lightmap_fields.component_fields(q, new_comp)['lods'][0]
            # the lightmap: textures of its own the size of what it reads of the original's atlas (F-151), the
            # same texels there, the original's lights and then the added ones
            from lightmap_texels import rect_bounds
            import lightmap_textures
            for sa, sb in zip(a['lightmap']['slots'][:2], b['lightmap']['slots'][:2]):
                self.assertEqual(sb['index'], info['textures'][sa['index']])
                self.assertEqual(q.cls(sb['index']), p.cls(sa['index']))
                ta, tb = (lightmap_fields.texture_fields(x, s['index']) for x, s in ((p, sa), (q, sb)))
                (W, H), (w, h) = ((t['mips'][0]['width'], t['mips'][0]['height']) for t in (ta, tb))
                self.assertLess(w * h, W * H)
                self.assertEqual(info['boxes'][sa['index']][2:], (w, h))
                # inside the map whole: every mip inline, NeverStream, no cache name
                self.assertIsNone(tb['cache'])
                self.assertIs(q.effective(sb['index'], 'NeverStream'), True)
                self.assertTrue(all(m['inline'] and not m['flags'] for m in tb['mips']))
                self.assertEqual(sb['scale'], sa['scale'])
                ra = rect_bounds(a['lightmap'], W, H)
                rb = rect_bounds(b['lightmap'], w, h)
                x0, y0 = info['boxes'][sa['index']][:2]
                self.assertEqual(rb, (ra[0] - x0, ra[1] - y0, ra[2] - x0, ra[3] - y0))
                # the rectangle with its ring, texel for texel the original's bake
                ring = (max(0, ra[0] - 1), max(0, ra[1] - 1), min(W, ra[2] + 1), min(H, ra[3] + 1))
                np.testing.assert_array_equal(
                    lightmap_textures.top_mip_rect(q, sb['index'], ring[0] - x0, ring[1] - y0, ring[2] - x0, ring[3] - y0),
                    lightmap_textures.top_mip_rect(p, sa['index'], *ring))
            ga = lighting.component_record(p, comp)['lods'][0]['lightmap']['lightGuids']
            gb = lighting.component_record(q, new_comp)['lods'][0]['lightmap']['lightGuids']
            self.assertEqual(gb[:len(ga)], ga)
            self.assertEqual(len(gb), len(ga) + len(kept))
            added = {l['component'].split('.')[-2] for l in relight.component_lights(q, gb)}
            self.assertEqual(added, {'SpotLight_53', *kept})
            # the moon's shadow map: the copy's own ShadowMap2D reading a texture of its own of the box it reads, the
            # same field there
            sm_a, sm_b = shadowmaps.shadow_maps(p, comp), shadowmaps.shadow_maps(q, new_comp)
            self.assertEqual([s['texture'] for s in sm_b], [info['textures'][s['texture']] for s in sm_a])
            self.assertEqual([s['guid'] for s in sm_b], [s['guid'] for s in sm_a])
            for sa, sb in zip(sm_a, sm_b):
                (top_a, ta), (top_b, tb) = shadowmaps.texture_top(p, sa['texture']), shadowmaps.texture_top(q, sb['texture'])
                W, H, w, h = top_a.shape[1], top_a.shape[0], top_b.shape[1], top_b.shape[0]
                self.assertLess(w * h, W * H)
                ra = rect_bounds(dict(coordinateScale=sa['scale'], coordinateBias=sa['bias']), W, H)
                rb = rect_bounds(dict(coordinateScale=sb['scale'], coordinateBias=sb['bias']), w, h)
                x0, y0 = info['boxes'][sa['texture']][:2]
                self.assertEqual(rb, (ra[0] - x0, ra[1] - y0, ra[2] - x0, ra[3] - y0))
                np.testing.assert_array_equal(top_b[rb[1]:rb[3], rb[0]:rb[2]], top_a[ra[1]:ra[3], ra[0]:ra[2]])
            # the original still reads the original textures
            self.assertEqual(lightmap_fields.component_fields(q, comp)['lods'][0]['lightmap']['slots'][0]['index'],
                             a['lightmap']['slots'][0]['index'])

            # the relight: the scene before the edit leaves the copy out; the copy goes from the source's light where
            # it stands (its own spotlight) to its own where it stands (both spotlights, each 620 units away)
            copy = q.name(info['actor']).split('.')[-1]
            before = relight.Scene(q, samples=8, bounce_rays=0, emissive=False, remove_casters=[copy])
            after = relight.Scene(q, samples=8, bounce_rays=0, emissive=False)
            self.assertEqual(after.counts['casters'], before.counts['casters'] + 1)
            copies = relight.copy_components(q, [(copy, 'XComLevelActor_37')])
            self.assertEqual(copies, {q.name(new_comp): p.name(comp)})
            r = relight.relight_component(q, q.name(new_comp), before, after=after, source=p.name(comp))
            rep = r['report']
            self.assertEqual(rep['copyOf'], p.name(comp))
            self.assertEqual((rep['lights']['source'], rep['lights']['added']),
                             (1, ['TheWorld.PersistentLevel.SpotLight_17.SpotLightComponent_90']))
            self.assertGreater(rep['delta']['texelsChanged'], rep['texels']['covered'] // 3)
            # the lamp head's underside, beside its own light where the source stands, is far darker at the copy
            b, a2 = r['before'].sum(2), r['after'].sum(2)
            top = r['covered'] & (b >= np.percentile(b[r['covered']], 99))
            self.assertLess(float(np.median(a2[top] / b[top])), 0.7)
            # its moon shadow map from the source's place to its own
            sm = shadowmaps.shadow_maps(q, new_comp)[0]
            moon = shadowmaps.dominant_lights(q)[sm['guid']]
            got = shadowmaps.relight_shadow_map(q, new_comp, sm, moon, before.occluder, after.occluder,
                                                before.level_scale, source=(comp, shadowmaps.shadow_maps(q, comp)[0]))
            self.assertIsNotNone(got)
            self.assertEqual(got['report']['copyOf'], p.name(comp))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class CopyBuriedWhereItsSourceStands(unittest.TestCase):
    """(F-158) A copy of a ground slab moved 480 units east: the part of it buried where the source stands (under
    what stands on the slab there, black in the source's bake) lies in the open at the copy, and takes our light there.
    It used to keep the source's black bake, and a copied floor showed the footprint of what stood on its source."""

    def test_the_part_buried_only_where_the_source_stands_is_lit_where_the_copy_stands(self):
        p = lighting.Package(BAR)
        old = p.by_name[PL + 'XComLevelActor_131']
        comp = p.own(old, 'StaticMeshComponent')
        loc = p.own(old, 'Location', [0.0, 0.0, 0.0])
        where, rotation = (loc[0] + 480.0, loc[1], loc[2] + 2.0), p.own(old, 'Rotation', [0, 0, 0])
        g = package_grow.Grower(str(BAR))
        info = native_copy.clone_actor(g, p, old, where, rotation, own_lighting=True)
        native_copy.add_to_level(g, p, [info['actor']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'URB_Bar.upk'
            g.write(str(out))
            lighting.link_caches(d, BAR.parent)
            q = lighting.Package(out)
            copy = q.name(info['actor']).split('.')[-1]
            before = relight.Scene(q, samples=8, bounce_rays=0, emissive=False, remove_casters=[copy])
            after = relight.Scene(q, samples=8, bounce_rays=0, emissive=False)
            path = q.name(info['mapping'][comp])
            work = relight.prepare_component(q, path, before, after=after, source=p.name(comp))
            r = relight.assemble_component(q, work, relight.compute_component(work, before, after), before, after)
            # nearly all of the slab's buried texels open up (3 are buried where the copy stands)
            self.assertGreater(r['report']['texels']['opened'], 1500)
            geo = work['geo']
            x0, y0 = geo['rect'][:2]
            iy, ix = geo['py'] - y0, geo['px'] - x0
            src, now = r['before'].sum(2)[iy, ix], r['after'].sum(2)[iy, ix]
            opened = work['opened']
            # black in the source's bake, lit about as the open slab round them where the copy stands
            self.assertLess(float(np.median(src[opened])), 0.05 * float(np.median(src[~opened])))
            self.assertGreater(float(np.median(now[opened])), 0.5 * float(np.median(now[~opened])))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class MadeShadowMaps(unittest.TestCase):
    """(follow-up 2.2) The donor's shadow maps a copy made from numbers does not clone: the moon's on the component that
    gets the made mesh, for a donor outdoors; none for an inside wall, which lists the moon irrelevant; none where the
    map names no dominant light."""

    def test_foreign_copy_keeps_the_spot_shadow_factor_separate_from_the_moon(self):
        p = lighting.Package(BAR)
        actor = p.by_name[PL + 'XComLevelActor_238']
        ci = p.by_name[PL + 'XComLevelActor_238.StaticMeshComponent_414']
        spot = p.own(p.own(p.by_name[PL + 'SpotLightToggleable_2'], 'LightComponent'), 'LightGuid')
        moon = native_copy.dominant_guid(p)
        maps = {s['guid']: s for s in shadowmaps.shadow_maps(p, ci)}
        self.assertIsNone(p.own(maps[spot.hex()]['export'], 'bIsShadowFactorTexture'))
        self.assertTrue(maps[spot.hex()]['factor'])
        self.assertFalse(maps[moon.hex()]['factor'])
        dest = bytes(range(16))
        self.assertEqual(native_copy.made_shadow_maps(p, [ci], fresh=[ci], guid=dest), {maps[moon.hex()]['export']})
        g = package_grow.Grower(str(BAR))
        copy, = native_copy.clone_assembly(g, p, [(actor, *native_copy.placed_pose(p, actor))],
                                           fresh=[ci], shadow_guid=dest)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'SpotAndMoon.upk'
            g.write(str(path))
            q = lighting.Package(path)
            got = shadowmaps.shadow_maps(q, copy['mapping'][ci])
            self.assertCountEqual([(s['guid'], s['factor']) for s in got], [(spot.hex(), True), (dest.hex(), False)])

    def test_the_moons_map_of_the_component_that_gets_the_made_mesh(self):
        import frac_walls
        p = lighting.Package(BAR)
        moon = native_copy.dominant_guid(p)
        asphalt = p.by_name[PL + 'XComLevelActor_131']
        comp = frac_walls.made_component(p, asphalt, dict(kind='ground'))
        self.assertEqual(comp, p.own(asphalt, 'StaticMeshComponent'))
        (sm,) = shadowmaps.shadow_maps(p, comp)
        self.assertEqual(native_copy.made_shadow_maps(p, [comp], guid=moon), {sm['export']})
        self.assertEqual(native_copy.made_shadow_maps(p, [comp]), set())
        inside = p.by_name[PL + 'XComDecoFracLevelActor_17']
        wall = frac_walls.made_component(p, inside, dict(kind='fracWall'))
        self.assertEqual(wall, p.own(inside, 'FracturedStaticMeshComponent'))
        self.assertEqual(native_copy.made_shadow_maps(p, [wall], guid=moon), set())
        # a copy that keeps its donor's mesh, or no request, has no made component
        self.assertIsNone(frac_walls.made_component(p, asphalt, dict(kind='relit')))
        self.assertIsNone(frac_walls.made_component(p, asphalt, None))


class BulkOffsets(unittest.TestCase):
    """An inline bulk record's payload offset follows its export to a new place (no game data)."""
    OFF = 1000          # where the export lies in the source

    def export(self, payload=b'\x07' * 8, at=20, flags=0, offset=None):
        """An export's bytes with one bulk record at `at`: flags, element count, bytes, offset in file, payload."""
        meta = self.OFF + at
        record = struct.pack('<4i', flags, len(payload), len(payload), meta + 16 if offset is None else offset)
        return bytearray(bytes(at) + record + (b'' if flags & 1 else payload) + bytes(12)), meta

    def test_the_offset_moves_with_the_export(self):
        data, meta = self.export()
        native_copy.move_bulk_offsets(None, data, [meta], self.OFF, 5000)
        self.assertEqual(struct.unpack_from('<4i', data, 20), (0, 8, 8, 5000 + 20 + 16))

    def test_bytes_put_in_before_a_record_move_it_and_those_after_it_dont(self):
        data, meta = self.export()
        data[4:4] = bytes(16)
        data[len(data) - 4:len(data) - 4] = bytes(16)
        native_copy.move_bulk_offsets(None, data, [meta], self.OFF, 5000, [(4, 16), (48, 16)])
        self.assertEqual(struct.unpack_from('<4i', data, 36), (0, 8, 8, 5000 + 36 + 16))

    def test_an_empty_record_moves_too_and_one_stored_elsewhere_stays(self):
        data, meta = self.export(payload=b'')
        native_copy.move_bulk_offsets(None, data, [meta], self.OFF, 5000)
        self.assertEqual(struct.unpack_from('<4i', data, 20), (0, 0, 0, 5000 + 36))
        data, meta = self.export(flags=1, offset=123456)
        native_copy.move_bulk_offsets(None, data, [meta], self.OFF, 5000)
        self.assertEqual(struct.unpack_from('<4i', data, 20)[3], 123456)

    def test_a_record_that_points_elsewhere_is_refused(self):
        data, meta = self.export(offset=77)
        with self.assertRaisesRegex(ValueError, 'points to 77'):
            native_copy.move_bulk_offsets(None, data, [meta], self.OFF, 5000)


# a map with a piece lit per vertex (T-26): CLrgScout_Stonewall's vine, from the LWR install
STONEWALL, NO_STONEWALL = labpaths.test_file('XCOM_STONEWALL_UPK', labpaths.lwr_cooked('CLrgScout_Stonewall.upk'),
                                             'CLrgScout_Stonewall.upk')


@unittest.skipUnless(STONEWALL and STONEWALL.exists(), NO_STONEWALL)
class VertexLit(unittest.TestCase):
    VINE = 'XComDestructibleActor_124'

    @classmethod
    def setUpClass(cls):
        cls.p = lighting.Package(STONEWALL)

    def vertex_lightmap(self, pkg, comp):
        """(owner, [(flags, count, bytes, offset - record's own place, payload)]) of the component's vertex lightmap."""
        found = native_copy.vertex_lightmaps(pkg, comp)
        self.assertEqual(len(found), 1)
        records = []
        for meta in found[0]['bulkOffsets']:
            flags, count, nbytes, offset = struct.unpack_from('<4i', pkg.data, meta)
            records.append((flags, count, nbytes, offset - meta, bytes(pkg.data[meta + 16:meta + 16 + nbytes])))
        return found[0]['owner'], records

    def test_the_vine_is_lit_per_vertex_and_has_no_lighting_textures(self):
        p = self.p
        actor = p.by_name[PL + self.VINE]
        comp = p.own(actor, 'StaticMeshComponent')
        owner, records = self.vertex_lightmap(p, comp)
        self.assertEqual(owner, comp)
        self.assertEqual([r[3] for r in records], [16, 16])
        self.assertGreater(records[0][2], 0)
        self.assertEqual(native_copy.lighting_textures(p, native_copy.subtree(p, actor)), [])

    def test_a_copy_of_the_vine_owns_its_vertex_lightmap_where_it_lies(self):
        # the build's copy (unbaked, as a quick build makes it): a new actor of the level whose mesh component owns
        # its lightmap, the samples the original's, their bulk records pointing at the copy's own bytes
        p = self.p
        actor = p.by_name[PL + self.VINE]
        comp = p.own(actor, 'StaticMeshComponent')
        loc = list(p.own(actor, 'Location'))
        copies = [dict(actor=self.VINE, location=[loc[0], loc[1] - 192.0, loc[2]])]
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(STONEWALL, d, 'StonewallVine', copies))
            sec = m['nativeCopies']['copies'][0]
            self.assertEqual(sec['textures'], {})
            self.assertIn([p.name(comp), 'LightMap.Owner'], [list(x) for x in sec['remapped']])
            q = lighting.Package(Path(d) / 'StonewallVine.upk')
            new = sec['export']
            new_comp = q.own(new, 'StaticMeshComponent')
            self.assertEqual(q.exports[new_comp - 1]['outer'], new)
            self.assertIn(new, NativeCopy.level_actors(q))
            owner, records = self.vertex_lightmap(q, new_comp)
            self.assertEqual(owner, new_comp)
            self.assertEqual(records, self.vertex_lightmap(p, comp)[1])
            # the copy's data lies after the original package, and its records point there
            self.assertGreater(q.exports[new_comp - 1]['off'], len(p.data))
            # the original keeps its own
            self.assertEqual(self.vertex_lightmap(q, comp), self.vertex_lightmap(p, comp))
            # it casts its shadow from its new place: the original's triangles, two tiles along
            import shadows
            self.assertTrue(shadows.is_caster(q, new_comp))
            tris = shadows.caster_triangles(q, [new_comp])[0]
            self.assertTrue(np.allclose(tris, shadows.caster_triangles(p, [comp])[0] + [0.0, -192.0, 0.0], atol=0.01))

    def test_a_clone_given_new_data_afterwards_is_caught(self):
        # the check after the write: a clone relocated after it was made leaves its bulk offsets behind
        p = self.p
        actor = p.by_name[PL + self.VINE]
        g = package_grow.Grower(str(STONEWALL))
        info = native_copy.clone_actor(g, p, actor, (0.0, 0.0, 0.0), (0, 0, 0))
        new_comp = info['mapping'][p.own(actor, 'StaticMeshComponent')]
        g.relocate(new_comp, g.export_data(new_comp))
        native_copy.add_to_level(g, p, [info['actor']])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'Stonewall.upk'
            g.write(str(out))
            with self.assertRaisesRegex(ValueError, 'bulk record'):
                native_copy.check_vertex_lightmaps(lighting.Package(out), info['mapping'])


@unittest.skipUnless(BLANK and BLANK.exists(), NO_BLANK)
class BakedDirectionalLight(unittest.TestCase):
    """(EXP-79 run D) The blank map's only light is a baked DirectionalLight, which its own pieces' lightmaps list. A
    piece of another map, or a ground shape made from one, brought onto it is given that light, as the point and spot
    lights of a game map are: without it the relight gave it bounce light alone and it was drawn black."""

    def test_a_piece_of_another_map_is_given_the_maps_directional_light(self):
        import native_lights
        p = lighting.Package(BLANK)
        light = [i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'DirectionalLightComponent'
                 and p.name(i).startswith(PL)]
        self.assertEqual(len(light), 1)
        # a ground plane of the map's own, treated as a piece of another map (its list taken as none of this map's)
        plane = next(i for i in range(1, len(p.exports) + 1) if p.cls(i) == 'StaticMeshComponent'
                     and p.name(i).startswith(PL + 'XComLevelActor_')
                     and lighting.component_record(p, i)['lods'][0]['lightmap'].get('type') == 2)
        extra = native_copy.extra_lights(p, plane, [0.0, 0.0, 4.0], [0, 0, 0], fresh=True,
                                         lights=list(native_lights.source_registry(p).values()))
        (found,) = [x for x in extra if x['light'] == p.name(light[0])]
        self.assertTrue(found['kept'])
        field = native_copy.guid_field(p, list(native_lights.source_registry(p).values()))
        self.assertEqual(found['guid'], bytes(p.effective(light[0], field)))
        # its own list holds the light already: nothing is added
        self.assertEqual([x for x in native_copy.extra_lights(p, plane, [0.0, 0.0, 4.0], [0, 0, 0])
                          if x['light'] == p.name(light[0])], [])

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_a_dominant_light_is_not_listed(self):
        # URB_Bar's moon is a dominant light: it lights by shadow maps, never a lightmap's list
        p = lighting.Package(BAR)
        old = p.by_name[PL + 'XComLevelActor_37']
        comp = p.own(old, 'StaticMeshComponent')
        extra = native_copy.extra_lights(p, comp, (-1155.0, -1874.4, 0.0), p.own(old, 'Rotation', [0, 0, 0]), fresh=True)
        self.assertFalse([x for x in extra if 'Directional' in x['light']])


# a map with two pieces whose mesh covers no texel of their lightmap: its flood lights (F-292)
PIER_ASIAN, NO_PIER_ASIAN = labpaths.install_map('Act2_Pier_Asian')


@unittest.skipUnless(PIER_ASIAN and PIER_ASIAN.exists(), NO_PIER_ASIAN)
class CoversNoTexel(unittest.TestCase):
    """(F-292) Act2_Pier_Asian's two flood lights (FloodLightA) each read a rectangle of 2 by 2 texels of their
    lightmap whose centres the lamp's UVs miss. A baked Build that copied one, into that map or another, stopped in
    extra_lights; the copy gets no light, and the relight leaves it as it was baked."""

    def test_a_copy_whose_mesh_covers_no_texel_gets_no_light(self):
        import lightmap_texels
        import native_lights
        p = lighting.Package(PIER_ASIAN)
        lights = list(native_lights.source_registry(p).values())
        for name in ('XComLevelActor_143', 'XComLevelActor_434'):
            actor = p.by_name[PL + name]
            (comp,) = [ci for ci in native_copy.subtree(p, actor) if native_copy.static_mesh(p, ci) > 0]
            lm = lightmap_fields.component_fields(p, comp)['lods'][0]['lightmap']
            top = lightmap_fields.texture_fields(p, lm['slots'][1]['index'])['mips'][0]
            geo = lightmap_texels.rasterise(lightmap_texels.component_mesh(p, comp),
                                            lightmap_texels.world_matrix(p, comp), lm, [top['width'], top['height']])
            # (the relight's test: relight.prepare_component leaves such a piece out, relight.Excluded)
            self.assertEqual(len(geo['world']), 0)
            # a copy beside it, of this map's piece and as a piece brought from another map
            where = [float(v) + d for v, d in zip(p.own(actor, 'Location'), (96.0, 0.0, 0.0))]
            rotation = p.own(actor, 'Rotation', [0, 0, 0])
            for fresh in (False, True):
                self.assertEqual(native_copy.extra_lights(p, comp, where, rotation, lights=lights, fresh=fresh), [])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class PlacedByTheirArchetypes(unittest.TestCase):
    """(F-317) 92 of URB_Bar's level actors save no Rotation of their own, their archetype turning them: the stool
    XComDestructibleActor_100, the sedans' glass XComFracLevelActor_42 and _50, the street lights StaticMeshActor_11,
    _35 and _37, emitters, the landing's soldier points. The export places them through the archetype, and so does
    the Build (native_copy.placed_pose): a moved one's hide box, its columns carried from where it stands, and the
    copy that keeps its turn and its tiles. Before, the Build read them unturned."""
    TURNED = {'XComDestructibleActor_100': -24576, 'XComFracLevelActor_42': -16384, 'XComFracLevelActor_50': -16384,
              'StaticMeshActor_11': -16384, 'StaticMeshActor_35': -16384, 'StaticMeshActor_37': -16384}
    OWN = ('XComFracLevelActor_45', 'XComLevelActor_37')       # pieces that save their own turn

    @staticmethod
    def columns(pkg, index):
        """A fracturing piece's columns' Bounds boxes [x0, x1, y0, y1, z0, z1] in package `pkg`."""
        out = []
        for c in pkg.structs(pkg.own(index, 'FragmentColumns')):
            v = struct.unpack('<6f', c[('Bounds', 0)]['value'][:24])
            out.append([v[0], v[3], v[1], v[4], v[2], v[5]])
        return out

    def test_the_reader_gives_the_exports_pose(self):
        import export
        import scene_metadata
        p = lighting.Package(BAR)
        with tempfile.TemporaryDirectory() as d:
            exporter = export.Exporter(p, Path(d))
            for name in list(self.TURNED) + list(self.OWN):
                i = p.by_name[PL + name]
                comp = next(c for c in p.children[i] if native_copy.static_mesh(p, c) > 0)
                rec = exporter.component(i, comp)
                with self.subTest(piece=name):
                    pose = native_copy.placed_pose(p, i)
                    self.assertEqual(pose, ([float(v) for v in rec['location']], [int(v) for v in rec['rotation']]))
                    if name in self.TURNED:
                        self.assertIsNone(p.own(i, 'Rotation'))
                        self.assertEqual(pose[1], [0, self.TURNED[name], 0])
                    else:
                        self.assertEqual(pose[1], [int(v) for v in p.own(i, 'Rotation')])
        # the landing's soldier points and player start (export 22) the same way
        landing = scene_metadata.landing_metadata(p)[0]
        for a in landing['actors']:
            if a['role'] == 'playerStart' or a['role'].startswith('soldier'):
                with self.subTest(landing=a['role']):
                    self.assertFalse(a['savesRotation'])
                    self.assertEqual(native_copy.placed_pose(p, p.by_name[a['path']]), (a['location'], a['rotation']))
                    self.assertNotEqual(a['rotation'], [0, 0, 0])
        # the glass's box where the map places it, by its sedan
        glass = p.by_name[PL + 'XComFracLevelActor_42']
        self.assertEqual([round(v) for v in native_copy.piece_box(p, glass, *native_copy.placed_pose(p, glass))],
                         [19, 257, -692, -477, 67, 104])

    def test_moved_pieces_leave_and_take_the_places_their_archetypes_give(self):
        # Both sedans' glass moved, hidden with no box given: XComFracLevelActor_42 two tiles east as the compiler
        # writes a move (its turn as the export has it), XComFracLevelActor_50 two tiles north as the command line's
        # --copy does (no turn given: its original's kept). Each hide's box, each copy's turn, tiles and columns stand
        # where the piece stands, the move carrying them and no turn
        p = lighting.Package(BAR)
        shift = {'XComFracLevelActor_42': [192.0, 0.0, 0.0], 'XComFracLevelActor_50': [0.0, 192.0, 0.0]}
        placed = {}
        for name in shift:
            i = p.by_name[PL + name]
            self.assertIsNone(p.own(i, 'Rotation'))
            placed[name] = ([float(v) for v in p.effective(i, 'Location')], [int(v) for v in p.effective(i, 'Rotation')])
        copies = [dict(actor='XComFracLevelActor_42', label='move:XComFracLevelActor_42', rotation=[0, -16384, 0],
                       location=[a + b for a, b in zip(placed['XComFracLevelActor_42'][0], shift['XComFracLevelActor_42'])]),
                  dict(actor='XComFracLevelActor_50', label='move:XComFracLevelActor_50',
                       location=[a + b for a, b in zip(placed['XComFracLevelActor_50'][0], shift['XComFracLevelActor_50'])])]
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(BAR, d, 'URB_BarArchetypes', copies,
                                                         hides=[dict(name=n) for n in shift]))
            q = lighting.Package(Path(d) / 'URB_BarArchetypes.upk')
            nc = m['nativeCopies']
            sec = {c['actor']: c for c in nc['copies']}
            hidden = {h['name']: h for h in nc['hidden']}
            for c in copies:
                name, step = c['actor'], shift[c['actor']]
                i = p.by_name[PL + name]
                box = native_copy.piece_box(p, i, *placed[name])
                moved = [v + step[k // 2] for k, v in enumerate(box)]
                with self.subTest(piece=name):
                    # the hide: the box it stands in, its tiles rebuilt there
                    self.assertTrue(np.allclose(hidden[name]['box'], box, atol=0.01), (hidden[name]['box'], box))
                    self.assertIsNotNone(hidden[name]['volume'])
                    # the copy: its original's turn written, read back where it was put
                    new = sec[name]['export']
                    self.assertEqual(sec[name]['rotation'], [0, -16384, 0])
                    self.assertEqual(q.own(new, 'Rotation'), [0, -16384, 0])
                    self.assertTrue(np.allclose(native_copy.placed_pose(q, new)[0], c['location'], atol=1e-3))
                    # its tiles seeded under the box it stands in now
                    self.assertTrue(np.allclose(sec[name]['tiles']['box'], moved, atol=0.01), (sec[name]['tiles']['box'], moved))
                    # its columns carried by the move alone
                    before, after = self.columns(p, i), self.columns(q, new)
                    self.assertEqual(len(after), len(before))
                    self.assertGreater(len(after), 0)
                    for a, b in zip(before, after):
                        self.assertTrue(np.allclose(b, [v + step[k // 2] for k, v in enumerate(a)], atol=0.01), (a, b))


if __name__ == '__main__':
    unittest.main()
