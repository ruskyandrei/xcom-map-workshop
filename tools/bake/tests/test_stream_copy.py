"""A streamed patch copied for a variant without some of its actors (tools/bake/stream_copy.py, step G6), on the LWR
install's patch_bar."""
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import stream_copy  # noqa: E402
from stream_copy import lighting, native_copy, PL  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402

# XCOM_PATCH_BAR_UPK, else the LWR install's (tools/viewer/settings.py)
PATCH, NO_PATCH = labpaths.test_file('XCOM_PATCH_BAR_UPK', labpaths.lwr_cooked('patch_bar.upk'), 'patch_bar.upk')


@unittest.skipUnless(PATCH and PATCH.exists(), NO_PATCH)
class StreamCopy(unittest.TestCase):
    def test_the_bars_ladder_helpers_leave_the_copys_level_and_nothing_else_changes(self):
        p = lighting.Package(PATCH)
        before = native_copy.level_actors(p)
        helpers = [p.by_name[PL + n] for n in ('XComLadder_11', 'XComLadder_15')]
        self.assertTrue(all(h in before for h in helpers))
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'patch_bar_URB_Bar_Test_1234.upk'
            report = stream_copy.make(PATCH, dst, ['XComLadder_11', 'XComLadder_15'])
            q = lighting.Package(dst)
            after = native_copy.level_actors(q)
            self.assertEqual(len(q.exports), len(p.exports))
            self.assertEqual(len(after), len(before))
            # the helpers' slots are empty, every other slot as it was; the helpers are still exports, never spawned
            self.assertEqual(after, [0 if a in helpers else a for a in before])
            self.assertEqual([q.cls(h) for h in helpers], ['XComLadder', 'XComLadder'])
            self.assertEqual([h['name'] for h in report['hidden']], ['XComLadder_11', 'XComLadder_15'])

    def test_the_bars_hidden_cover_blocks_leave_the_copys_level_with_its_ladders_kept(self):
        # KB-39 (F-265): a project that deletes a dumpster and a van takes Long War's hidden cover blocks standing in
        # them out of its copy of patch_bar (the compiler's streamHides: cover_helpers.py); its ladders, the other
        # dumpster's block, its rebuild volumes and its script stay
        blocks = ['XComLevelActor_1'] + ['XComLevelActor_%d' % n for n in (25, 26, 40, 44, 46)]
        p = lighting.Package(PATCH)
        before = native_copy.level_actors(p)
        gone = [p.by_name[PL + n] for n in blocks]
        kept = [p.by_name[PL + n] for n in ('XComLevelActor_3', 'XComLadder_11', 'XComLadder_15')]
        self.assertTrue(all(a in before for a in gone + kept))
        self.assertEqual({p.cls(a) for a in gone}, {'XComLevelActor'})
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'patch_bar_URB_Bar_Test_1234.upk'
            report = stream_copy.make(PATCH, dst, blocks)
            q = lighting.Package(dst)
            after = native_copy.level_actors(q)
            self.assertEqual(len(q.exports), len(p.exports))
            self.assertEqual(after, [0 if a in gone else a for a in before])
            self.assertTrue(all(a in after for a in kept))
            # the rebuild volumes that rework the blocks' tiles at the battle's start are still in the level
            volumes = [a for a in before if p.cls(a) == 'XComRebuildWorldDataVolume']
            self.assertTrue(volumes and all(a in after for a in volumes))
            self.assertEqual(sorted(h['name'] for h in report['hidden']), sorted(blocks))

    def test_an_actor_the_patch_lacks_is_refused(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            stream_copy.make(PATCH, Path(d) / 'x.upk', ['XComLadder_999'])

    def test_rework_areas_placed_and_sized_read_back_as_asked(self):
        # the patch levels plan, D3: an area sized down about its centre and one moved seven tiles south (EXP-136's G5
        # pair, which the game played) read back (volume_sphere) as asked; the brush box a chooser tests scales about
        # the centre as the editor draws it; nothing else of the level changes
        p = lighting.Package(PATCH)
        sized, moved = 'XComRebuildWorldDataVolume_7', 'XComRebuildWorldDataVolume_9'
        c7, r7 = native_copy.volume_sphere(p, p.by_name[PL + sized])
        c9, r9 = native_copy.volume_sphere(p, p.by_name[PL + moved])
        areas = [dict(actor=sized, centre=list(c7), radius=190.0), dict(actor=moved, centre=[c9[0], c9[1] - 672, c9[2]], radius=r9)]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'patch_bar_URB_Bar_Test_1234.upk'
            report = stream_copy.make(PATCH, dst, [], areas=areas)
            q = lighting.Package(dst)
            self.assertEqual(native_copy.level_actors(q), native_copy.level_actors(p))
            for a in areas:
                c, r = native_copy.volume_sphere(q, q.by_name[PL + a['actor']])
                self.assertAlmostEqual(r, a['radius'], delta=1.0)
                self.assertTrue(all(abs(c[k] - a['centre'][k]) <= 1.0 for k in range(3)), (a, c))
            self.assertEqual([r['actor'] for r in report['areas']], [sized, moved])
            self.assertAlmostEqual(report['areas'][0]['readBack']['radius'], 190.0, delta=1.0)
            # the sized area's brush box: its centre's offsets times 190 / its own reach
            i = p.by_name[PL + sized]
            if not any(p.own(i, 'Rotation', [0, 0, 0])):
                k = 190.0 / r7
                lo0, hi0 = native_copy.brush_box(p, i)
                lo1, hi1 = native_copy.brush_box(q, q.by_name[PL + sized])
                for j in range(3):
                    self.assertAlmostEqual(lo1[j], c7[j] + k * (lo0[j] - c7[j]), delta=0.5)
                    self.assertAlmostEqual(hi1[j], c7[j] + k * (hi0[j] - c7[j]), delta=0.5)
            # the moved one keeps its scale: only its Location is written
            self.assertEqual(q.own(q.by_name[PL + moved], 'DrawScale3D'), p.own(p.by_name[PL + moved], 'DrawScale3D'))
            # an actor that is no rework area, and an area both placed and taken out, are refused
            with self.assertRaises(ValueError):
                stream_copy.make(PATCH, Path(d) / 'x.upk', [], areas=[dict(actor='XComLevelActor_3', centre=[0, 0, 0], radius=96)])
            with self.assertRaises(ValueError):
                stream_copy.make(PATCH, Path(d) / 'y.upk', [moved], areas=areas[1:])

    def test_a_block_and_a_ladder_moved_in_place_keep_every_reference_of_the_script(self):
        # the patch levels plan, D3 (EXP-136's G1 and G4): the dumpster block the script names moved four tiles south and
        # a hidden ladder one tile along its wall, in place: every object the script points at reads the same, and the
        # block's tiles are rebuilt where it stood and seeded where it stands (tile_boxes)
        p = lighting.Package(PATCH)
        at = {n: p.own(p.by_name[PL + n], 'Location', [0.0, 0.0, 0.0]) for n in ('XComLevelActor_3', 'XComLadder_15')}
        moves = [dict(actor='XComLevelActor_3', location=[at['XComLevelActor_3'][0], at['XComLevelActor_3'][1] - 384,
                                                          at['XComLevelActor_3'][2]], rotation=[0, 0, 0]),
                 dict(actor='XComLadder_15', location=[at['XComLadder_15'][0] + 96, at['XComLadder_15'][1], at['XComLadder_15'][2]],
                      rotation=list(p.own(p.by_name[PL + 'XComLadder_15'], 'Rotation') or [0, 0, 0]))]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'patch_bar_URB_Bar_Test_1234.upk'
            report = stream_copy.make(PATCH, dst, [], moves)
            q = lighting.Package(dst)
            self.assertEqual([q.name(i) for i in range(1, len(q.exports) + 1)], [p.name(i) for i in range(1, len(p.exports) + 1)])
            self.assertEqual(native_copy.level_actors(q), native_copy.level_actors(p))
            for m in moves:
                self.assertEqual([round(v, 3) for v in q.own(q.by_name[PL + m['actor']], 'Location')], [round(v, 3) for v in m['location']])
            named = 0
            for i in range(1, len(p.exports) + 1):
                if p.cls(i).startswith('SeqVar_Object'):
                    self.assertEqual(q.own(i, 'ObjValue'), p.own(i, 'ObjValue'))
                if p.cls(i).startswith('SeqAct'):
                    self.assertEqual(q.own(i, 'TargetActor'), p.own(i, 'TargetActor'))
                    named += p.own(i, 'TargetActor') == p.by_name[PL + 'XComLevelActor_3']
            self.assertGreaterEqual(named, 1)       # (the change that gives the dumpster its destroy event names it)
            self.assertEqual([m['actor'] for m in report['moved']], ['XComLevelActor_3', 'XComLadder_15'])
        boxes = {b['actor']: b for b in stream_copy.tile_boxes(PATCH, moves[:1])}
        b = boxes['XComLevelActor_3']
        self.assertEqual([round(b['new'][k] - b['old'][k], 2) for k in range(6)], [0, 0, -384, -384, 0, 0])

    def test_a_deleted_block_gives_its_old_tiles_to_rebuild(self):
        # the patch levels plan, D3: a hidden actor of a patch level with a mesh that touches the tiles, deleted, gives its
        # old box (the tiles rebuilt without it); a rework area deleted gives none (it has no mesh)
        p = lighting.Package(PATCH)
        i = p.by_name[PL + 'XComLevelActor_3']
        rows = stream_copy.tile_boxes(PATCH, [], [], ['XComLevelActor_3', 'XComRebuildWorldDataVolume_0'])
        self.assertEqual([(r['actor'], r['new']) for r in rows], [('XComLevelActor_3', None)])
        at = native_copy.placed_pose(p, i)
        self.assertEqual(rows[0]['old'], native_copy.piece_box(p, i, list(at[0]), list(at[1])))

    def test_the_script_cut_lands_in_one_copy_with_the_helpers_hidden_and_an_area_placed(self):
        # the patch levels plan, Part E: a level's copy takes its script's edits (--script: the fences' change cut) beside
        # the helpers the compiler hides by itself (a moved map ladder's hidden ladder, KB-39's dumpster block) and an
        # area the project sizes: every edit read back in the one copy
        import patch_script
        p = lighting.Package(PATCH)
        fences = next(c for c in patch_script.read(p, patch_script.load_actions())['changes'] if c['id'] == 'SeqAct_SetLOSBlocking_0')
        script = dict(skip=[dict(id=fences['id'], folds=[], entry=fences['entry'], next=fences['next'], ops=fences['ops'])])
        centre, radius = native_copy.volume_sphere(p, p.by_name[PL + 'XComRebuildWorldDataVolume_7'])
        areas = [dict(actor='XComRebuildWorldDataVolume_7', centre=list(centre), radius=radius / 2)]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'patch_bar_URB_Bar_Test_1234.upk'
            report = stream_copy.make(PATCH, dst, ['XComLadder_11', 'XComLevelActor_1'], areas=areas, script=script)
            q = lighting.Package(dst)
            listed = native_copy.level_actors(q)
            self.assertFalse({q.by_name[PL + 'XComLadder_11'], q.by_name[PL + 'XComLevelActor_1']} & set(listed))
            self.assertEqual(report['areas'][0]['readBack']['radius'], round(radius / 2, 3))
            self.assertEqual(sorted(report['script']['unreached']), sorted(fences['ops']))
            again = patch_script.read(q, patch_script.load_actions())
            self.assertEqual(sorted(c['id'] for c in again['changes']), ['SeqAct_AddDestructibleActorEvent_2', 'SeqAct_SetScale3D_1'])
            # the whole script off in the same way
            report = stream_copy.make(PATCH, dst, ['XComLadder_11'], script=dict(off=True, events=['Main_Sequence.SeqEvent_LevelLoaded_0']))
            self.assertEqual(report['script']['reached']['copy'], 0)


# the bomb stream LWR gives Slaughterhouse, Boulevard, Fast Food and Street Hurricane (mission types plan, Part E)
BOMB, NO_BOMB = labpaths.test_file('XCOM_BOMB_STREAM_UPK', labpaths.lwr_cooked('URB_Slaughterhouse_Stream.upk'),
                                   'URB_Slaughterhouse_Stream.upk')
# a power node's group as export 24 has it (mission_metadata.mission_objects: node:XComLevelActor_6)
NODE = ['XComLevelActor_6', 'XComInteractiveLevelActor_6', 'Emitter_0', 'Emitter_1', 'XComRebuildWorldDataVolume_7']


@unittest.skipUnless(BOMB and BOMB.exists(), NO_BOMB)
class MissionStreamMoves(unittest.TestCase):
    def test_a_power_nodes_group_moves_in_place_and_keeps_every_reference(self):
        p = lighting.Package(BOMB)
        at = {n: p.own(p.by_name[PL + n], 'Location', [0.0, 0.0, 0.0]) for n in NODE}
        turn = {n: p.own(p.by_name[PL + n], 'Rotation') or [0, 0, 0] for n in NODE}
        moves = [dict(actor=n, location=[at[n][0] + 192, at[n][1] - 96, at[n][2] + 64], rotation=list(turn[n])) for n in NODE]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_Slaughterhouse_Stream_URB_Test_1234.upk'
            report = stream_copy.make(BOMB, dst, [], moves, 'URB_StreetHurricane', 'URB_Test_1234')
            q = lighting.Package(dst)
            # the same exports under the same names; the level lists the same actors; only the group's places change
            self.assertEqual([q.name(i) for i in range(1, len(q.exports) + 1)], [p.name(i) for i in range(1, len(p.exports) + 1)])
            self.assertEqual(native_copy.level_actors(q), native_copy.level_actors(p))
            for n in NODE:
                i = q.by_name[PL + n]
                self.assertEqual([round(v, 3) for v in q.own(i, 'Location')], [round(at[n][0] + 192, 3), round(at[n][1] - 96, 3), round(at[n][2] + 64, 3)], n)
                self.assertEqual(q.own(i, 'Rotation') or [0, 0, 0], list(turn[n]), n)
            # an actor of another group stays where it was
            other = p.by_name[PL + 'XComLevelActor_8']
            self.assertEqual(q.own(other, 'Location'), p.own(other, 'Location'))
            # what points at the group's actors still does: every object property of every export reads the same
            for i in range(1, len(p.exports) + 1):
                if p.cls(i).startswith('SeqVar_Object'):
                    self.assertEqual(q.own(i, 'ObjValue'), p.own(i, 'ObjValue'))
            self.assertEqual([m['actor'] for m in report['moved']], NODE)
            self.assertEqual(report['renamed'], [])         # this stream has no switch on the map's name
        # the node's mesh touches the game's tiles: its box before and after, 192 across, 96 back and 64 up
        boxes = stream_copy.tile_boxes(BOMB, moves)
        self.assertEqual([b['actor'] for b in boxes], ['XComLevelActor_6'])
        b = boxes[0]
        self.assertEqual([round(b['new'][k] - b['old'][k], 2) for k in range(6)], [192, 192, -96, -96, 64, 64])

    def test_the_bomb_moves_with_its_helper_point_and_keeps_its_offset(self):
        # export 33 (spawns plan SP3, F-124): the bomb's group of eleven, its PointInSpace helper among them, moved three
        # tiles: the helper keeps its offset from the bomb, which Long War's bomb mutator then finds within 128 units
        import mission_metadata
        group = [o['actor'].rsplit('.', 1)[-1] for o in mission_metadata.mission_objects(lighting.Package(BOMB)) if o['group'] == 'bomb']
        self.assertEqual(len(group), 11)
        self.assertIn('PointInSpace_0', group)
        p = lighting.Package(BOMB)
        at = {n: p.own(p.by_name[PL + n], 'Location', [0.0, 0.0, 0.0]) for n in group}
        moves = [dict(actor=n, location=[at[n][0] + 288, at[n][1], at[n][2]], rotation=list(p.own(p.by_name[PL + n], 'Rotation') or [0, 0, 0]))
                 for n in group]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_Slaughterhouse_Stream_URB_Test_1234.upk'
            stream_copy.make(BOMB, dst, [], moves)
            q = lighting.Package(dst)
            bomb, helper = q.by_name[PL + 'XComLevelActor_11'], q.by_name[PL + 'PointInSpace_0']
            offset = [q.own(helper, 'Location')[k] - q.own(bomb, 'Location')[k] for k in range(3)]
            before = [at['PointInSpace_0'][k] - at['XComLevelActor_11'][k] for k in range(3)]
            self.assertEqual([round(v, 2) for v in offset], [round(v, 2) for v in before])
            self.assertLessEqual((offset[0] ** 2 + offset[1] ** 2) ** 0.5, 128)
            # the nodes' groups stay where they were
            for n in NODE:
                self.assertEqual(q.own(q.by_name[PL + n], 'Location'), p.own(p.by_name[PL + n], 'Location'), n)

    def test_an_actor_moved_and_taken_out_is_refused(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            stream_copy.make(BOMB, Path(d) / 'x.upk', ['Emitter_0'], [dict(actor='Emitter_0', location=[0, 0, 0], rotation=[0, 0, 0])])


# Police Station's data recovery stream (EXP-55): the captured encoder saves no Rotation of its own, its archetype
# (ARC_Encoder_CapturePoint) turns it a quarter, as export 24 reads it
CAPTURE, NO_CAPTURE = labpaths.test_file('XCOM_CAPTURE_STREAM_UPK', labpaths.lwr_cooked('URB_PoliceStation_CNH.upk'),
                                         'URB_PoliceStation_CNH.upk')
ENCODER = 'XComCapturePointActor_0'


@unittest.skipUnless(CAPTURE and CAPTURE.exists(), NO_CAPTURE)
class TurnedByItsArchetype(unittest.TestCase):
    def test_an_actor_turned_by_its_archetype_keeps_its_turn_and_its_old_box(self):
        p = lighting.Package(CAPTURE)
        i = p.by_name[PL + ENCODER]
        self.assertIsNone(p.own(i, 'Rotation'))
        turn = [int(v) for v in p.effective(i, 'Rotation')]
        self.assertEqual(turn, [0, -16384, 0])
        at = [float(v) for v in p.effective(i, 'Location')]
        moves = [dict(actor=ENCODER, location=[at[0] + 96, at[1] + 864, at[2]], rotation=turn)]
        with tempfile.TemporaryDirectory() as d:
            report = stream_copy.make(CAPTURE, Path(d) / 'x.upk', [], moves)
            q = lighting.Package(Path(d) / 'x.upk')
            j = q.by_name[PL + ENCODER]
            # the turn it has is its archetype's: the report says so, and the copy leaves it to the archetype
            self.assertEqual(report['moved'][0]['old'], dict(location=at, rotation=turn))
            self.assertIsNone(q.own(j, 'Rotation'))
            self.assertEqual([int(v) for v in q.effective(j, 'Rotation')], turn)
            self.assertEqual([round(v, 3) for v in q.own(j, 'Location')], [round(at[0] + 96, 3), round(at[1] + 864, 3), round(at[2], 3)])
            # a real turn is written
            report = stream_copy.make(CAPTURE, Path(d) / 'y.upk', [], [dict(moves[0], rotation=[0, 0, 0])])
            self.assertEqual(lighting.Package(Path(d) / 'y.upk').own(j, 'Rotation'), [0, 0, 0])
        # the box it leaves is the one it stands in, turned: the move shifts it and nothing else
        b = stream_copy.tile_boxes(CAPTURE, moves)
        self.assertEqual([x['actor'] for x in b], [ENCODER])
        self.assertEqual([round(b[0]['new'][k] - b[0]['old'][k], 2) for k in range(6)], [96, 96, 864, 864, 0, 0])


# a council assault's level (four pods, its talk) and the bomb's (its mission script, its tutorial's touch volumes, the
# sight point that finds the bomb), with the levels loaded with them (the fixes batch plan, C2)
ASSAULT, NO_ASSAULT = labpaths.install_map('URB_IndustrialOffice_Stream')
SLAUGHTERHOUSE, NO_SLAUGHTERHOUSE = labpaths.install_map('URB_SlaughterhouseA')


def talk_world(name, streams):
    """kismet_talk's plan of map `name` with `streams` loaded with it, from the install."""
    sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
    import kismet_talk
    import mapsini
    folders = [labpaths.lwr_cooked(), labpaths.lwr_cooked().parents[2] / 'XComGame' / 'CookedPCConsole']
    find = lambda n: next((f / (n + '.upk') for f in folders if (f / (n + '.upk')).is_file()), None)  # noqa: E731
    return kismet_talk.read_world(find(name), {s: find(s) for s in streams})[0], find, mapsini


def events_of(p):
    """{path under the level: (bEnabled, the export's bytes)} of every sequence event of package `p`."""
    out = {}
    for i in range(1, len(p.exports) + 1):
        if p.cls(i).startswith('SeqEvent'):
            e = p.exports[i - 1]
            out[p.name(i).replace(PL, '', 1)] = (p.effective(i, 'bEnabled', True), bytes(p.data[e['off']:e['off'] + e['size']]))
    return out


def check_talk_copy(test, src, plan, dst):
    """The copy of `src` with `plan`'s talk taken: its events off, its sight points and volumes out of the list, every
    other event byte for byte as it was, every other slot as it was."""
    report = stream_copy.make(src, dst, [], clear_talk=dict(events=plan['events'], sight=plan['sight'], volumes=plan['volumes']))
    p, q = lighting.Package(src), lighting.Package(dst)
    before, after = events_of(p), events_of(q)
    test.assertEqual(sorted(after), sorted(before))
    for path, (enabled, raw) in before.items():
        if path in plan['events']:
            test.assertFalse(after[path][0], path)
        else:
            test.assertEqual(after[path], (enabled, raw), path)
    gone = {p.by_name[PL + n] for n in plan['sight'] + plan['volumes']}
    test.assertEqual(native_copy.level_actors(q), [0 if a in gone else a for a in native_copy.level_actors(p)])
    test.assertEqual((report['talk']['events'], report['hidden']), (sorted(plan['events']), []))
    return report, q


@unittest.skipUnless(ASSAULT and ASSAULT.exists(), NO_ASSAULT)
class TalkCleared(unittest.TestCase):
    def test_a_council_assaults_level_loses_its_talk_and_keeps_its_pods(self):
        plan, _, _ = talk_world('URB_IndustrialOffice', ['URB_IndustrialOffice_Stream', 'URB_IndustrialOffice_CNH', 'CIN_DropshipIntros'])
        level = plan['URB_IndustrialOffice_Stream']
        self.assertEqual((len(level['events']), len(level['sight']), level['volumes']), (3, 1, []))
        with tempfile.TemporaryDirectory() as d:
            _, q = check_talk_copy(self, ASSAULT, level, Path(d) / 'URB_IndustrialOffice_Stream_URB_Test_1234.upk')
            pods = [a for a in native_copy.level_actors(q) if a > 0 and q.cls(a) == 'XComAlienPod']
            self.assertEqual(len(pods), 4)

    @unittest.skipUnless(SLAUGHTERHOUSE and SLAUGHTERHOUSE.exists(), NO_SLAUGHTERHOUSE)
    def test_the_bombs_level_keeps_its_mission_and_the_sight_point_that_finds_the_bomb(self):
        plan, _, _ = talk_world('URB_SlaughterhouseA', ['URB_Slaughterhouse_Stream', 'CIN_DropshipIntros', 'patch_slaughterhouse'])
        level = plan['URB_Slaughterhouse_Stream']
        self.assertEqual((level['sight'], level['keepSight']), ([], ['XComSquadVisiblePoint_0']))
        self.assertTrue(level['events'] and level['volumes'])
        with tempfile.TemporaryDirectory() as d:
            _, q = check_talk_copy(self, BOMB, level, Path(d) / 'URB_Slaughterhouse_Stream_URB_Test_1234.upk')
            self.assertIn(q.by_name[PL + 'XComSquadVisiblePoint_0'], native_copy.level_actors(q))
            # the bomb's handler and its found event stay
            found = [path for path, (on, _) in events_of(q).items() if on and 'RemoteEvent' in path
                     and q.own(q.by_name[PL + path], 'EventName') == 'FoundBomb']
            self.assertTrue(found)

    def test_an_event_the_level_lacks_is_refused(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            stream_copy.make(ASSAULT, Path(d) / 'x.upk', [], clear_talk=dict(events=['Main_Sequence.SeqEvent_Touch_999']))


@unittest.skipUnless(os.environ.get('XCOM_INSTALL_TESTS'), 'the checks over every map run with every suite, or with '
                     'python tools/run_tests.py bake --install')
@unittest.skipUnless(ASSAULT and ASSAULT.exists(), NO_ASSAULT)
class EveryMissionLevelsTalk(unittest.TestCase):
    def test_each_missions_level_copied_without_its_talk_reads_back_with_its_mission_untouched(self):
        sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
        import collections
        import installs
        import kismet_talk
        import maplist
        import mapsini
        records = collections.OrderedDict()
        text = installs.maps_text(labpaths.lwr_cooked().parents[2]).replace('\r\n', '\n')
        for line in maplist.records(text):
            records.setdefault(mapsini.field(line, 'Name'), set()).update(mapsini.slot_streams(line))
        done = set()
        with tempfile.TemporaryDirectory() as d:
            for name, streams in records.items():
                plan, find, _ = talk_world(name, sorted(streams | {'URB_Slaughterhouse_Stream'}))
                for level in sorted(streams):
                    if level in done or level.upper().startswith('CIN_') or mapsini.is_patch(level) or not find(level):
                        continue
                    done.add(level)
                    if not kismet_talk.clears(plan.get(level)):
                        continue
                    with self.subTest(level=level, map=name):
                        check_talk_copy(self, find(level), plan[level], Path(d) / ('%s_Test.upk' % level))
                        Path(d, '%s_Test.upk' % level).unlink()
        self.assertIn('URB_ResearchOutpost_CovExt', done)  # unquoted MapName (F-415)
        self.assertEqual(len(done), 48)


if __name__ == '__main__':
    unittest.main()


# the EXALT missions plan (Parts C and F): a covert extraction's level and a data recovery's
COVERT, NO_COVERT = labpaths.test_file('XCOM_COVERT_LEVEL_UPK', labpaths.lwr_cooked('URB_LiquorStore_CovExt.upk'),
                                       'URB_LiquorStore_CovExt.upk')
HOLD, NO_HOLD = labpaths.test_file('XCOM_CAPTURE_STREAM_UPK', labpaths.lwr_cooked('URB_PoliceStation_CNH.upk'),
                                   'URB_PoliceStation_CNH.upk')


class ExaltLevels(unittest.TestCase):
    @unittest.skipUnless(COVERT and COVERT.exists(), NO_COVERT)
    def test_an_array_given_anothers_number_and_one_added_with_its_footprint(self):
        import mission_metadata
        moves = [dict(actor='XComRadarArrayActor_2', location=[1200, 432, -32], rotation=[0, 32768, 0])]
        adds = [dict(name='XComRadarArrayActor_2_copy1', source='XComRadarArrayActor_2', location=[-336, -1200, -32],
                     rotation=[0, 0, 0], values=dict(hackedEvent='Array3Hacked', nearbyEvent='Array3Proximity'))]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_LiquorStore_CovExt_Test.upk'
            report = stream_copy.make(COVERT, dst, [], moves=moves, adds=adds,
                                      values=[dict(actor='XComRadarArrayActor_0', values=dict(hackedEvent='Array1Hacked',
                                                                                              nearbyEvent='Array1Proximity'))])
            arrays = {o['actor'].rsplit('.', 1)[-1]: (o['array'], [round(v) for v in o['location']])
                      for o in mission_metadata.mission_objects(lighting.Package(dst)) if o['kind'] == 'radar'}
        # the clone is a fifth array, listed, carrying the number it was given; the others keep theirs
        self.assertEqual(report['added'][0]['actor'], 'XComRadarArrayActor_4')
        self.assertEqual(arrays, {'XComRadarArrayActor_0': (1, [-816, 816, -32]), 'XComRadarArrayActor_1': (3, [-816, -336, -32]),
                                  'XComRadarArrayActor_2': (4, [1200, 432, -32]), 'XComRadarArrayActor_3': (1, [48, 1680, -32]),
                                  'XComRadarArrayActor_4': (3, [-336, -1200, -32])})
        # its meshes are its class's: the tiles it fills are its footprint, at both places, and where an added one stands
        boxes = stream_copy.tile_boxes(COVERT, moves, adds)
        self.assertEqual([(b['actor'], b['old'] and [round(v) for v in b['old']], [round(v) for v in b['new']]) for b in boxes],
                         [('XComRadarArrayActor_2', [1160, 1240, -88, -8, -32, 88], [1160, 1240, 392, 472, -32, 88]),
                          ('XComRadarArrayActor_2_copy1', None, [-376, -296, -1240, -1160, -32, 88])])
        # a deleted array: the tiles where it stood, and no new place; a hidden actor that fills no tile by its class, none
        boxes = stream_copy.tile_boxes(COVERT, [], [], ['XComRadarArrayActor_0', 'XComSpawnPoint_0'])
        self.assertEqual([(b['actor'], [round(v) for v in b['old']], b['new']) for b in boxes],
                         [('XComRadarArrayActor_0', [-856, -776, 776, 856, -32, 88], None)])
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            stream_copy.make(COVERT, Path(d) / 'x.upk', [], values=[dict(actor='XComRadarArrayActor_0', values=dict(turnsToCapture=2))])

    @unittest.skipUnless(HOLD and HOLD.exists(), NO_HOLD)
    def test_a_hold_area_stretched_over_its_box_with_its_values(self):
        import mission_metadata
        box = [-480, -1824, 100, 288, -1248, 300]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_PoliceStation_CNH_Test.upk'
            report = stream_copy.make(HOLD, dst, [], moves=[dict(actor='XComCapturePointVolume_1', location=[0, 0, 0],
                                                                 rotation=[0, 0, 0], box=box)],
                                      values=[dict(actor='XComCapturePointVolume_1', values=dict(turnsToCapture=5, sequence=1)),
                                              dict(actor='XComCapturePointVolume_0', values=dict(sequence=0))])
            q = lighting.Package(dst)
            holds = {o['actor'].rsplit('.', 1)[-1]: o for o in mission_metadata.mission_objects(q)
                     if o['actorClass'] == 'XComCapturePointVolume'}
            i = q.by_name[PL + 'XComCapturePointVolume_1']
            comp = q.own(i, 'BrushComponent', 0)
            # (the stretch on its brush component, its actor unscaled: F-365)
            self.assertIn(q.own(i, 'DrawScale3D'), (None, [1.0, 1.0, 1.0]))
            self.assertEqual([round(v, 4) for v in q.own(comp, 'Scale3D')], [round(v, 4) for v in report['moved'][0]['new']['scale']])
            self.assertEqual(native_copy.volume_scale(q, i), q.own(comp, 'Scale3D'))
            # the border the game draws is the box less 16 on each side
            self.assertEqual([round(v, 2) for v in game_border(q, i)], [-464, -1808, 272, -1264])
        got = holds['XComCapturePointVolume_1']
        self.assertEqual([round(v, 2) for v in got['box']['min'] + got['box']['max']], [-480, -1824, 100, 288, -1248, 300])
        self.assertEqual({k: v['value'] for k, v in got['values'].items()},
                         dict(turnsToCapture=5, sequence=1, enteredEvent='TransmitterViolated'))
        self.assertEqual(holds['XComCapturePointVolume_0']['values']['sequence']['value'], 0)
        self.assertEqual(report['moved'][0]['box'], [float(v) for v in box])
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            stream_copy.make(HOLD, Path(d) / 'x.upk', [], moves=[dict(actor='XComSpawnPoint_0', location=[0, 0, 0],
                                                                      rotation=[0, 0, 0], box=box)])


# KB-72: an added EXALT kind's donor levels (stream_edits.donors): the data recovery's (HOLD) and the covert extraction's
DONOR_COVERT, NO_DONOR_COVERT = labpaths.test_file('XCOM_COVERT_DONOR_UPK', labpaths.lwr_cooked('URB_ResearchOutpost_CovExt.upk'),
                                                   'URB_ResearchOutpost_CovExt.upk')
TAGS = ['Group0_MapWorkshopLanding', 'XComSpawnPoint_MapWorkshopLanding']


class LandingRemovals(unittest.TestCase):
    """KB-72, F-383: the variant's own landings removed by an added EXALT kind's level alone: the tags of the map's
    landings (stream_edits.landing_tag), each removed by a clone of the level's own removal of deleteme chained behind
    it as the level loads (landing_removals.py)."""

    def check(self, src):
        import landing_removals
        import patch_script
        before = landing_removals.chain_tags(lighting.Package(src))
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'Donor_Test.upk'
            report = stream_copy.make(src, dst, [], removes=TAGS)
            q = lighting.Package(dst)
            self.assertEqual(landing_removals.chain_tags(q), sorted(before + TAGS))
            rows = report['removals']['removals']
            self.assertEqual([r['tag'] for r in rows], TAGS)
            # behind the level's own removal of deleteme, one after the other, the last on to what followed it
            ops = patch_script.walk(q).ops
            template = report['removals']['template']
            self.assertEqual(str(ops[template].props['tag']['value']).lower(), 'deleteme')
            chain = [template] + [r['export'] for r in rows]
            for a, b in zip(chain, chain[1:]):
                self.assertEqual([x for _, x, _ in ops[a].outputs[0]], [b])
            self.assertEqual([x for _, x, _ in ops[rows[-1]['export']].outputs[0]], report['removals']['follows'])
            # nothing else of the level changed: its actors and the original's other removals
            self.assertEqual(report['actors'], len(native_copy.level_actors(lighting.Package(src))))

    @unittest.skipUnless(HOLD and HOLD.exists(), NO_HOLD)
    def test_the_data_recovery_donor_removes_the_landings(self):
        self.check(HOLD)

    @unittest.skipUnless(DONOR_COVERT and DONOR_COVERT.exists(), NO_DONOR_COVERT)
    def test_the_covert_extraction_donor_removes_the_landings(self):
        self.check(DONOR_COVERT)

    @unittest.skipUnless(PATCH and PATCH.exists(), NO_PATCH)
    def test_a_level_that_removes_nothing_as_it_loads_is_refused(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaisesRegex(ValueError, 'no Remove Actor of deleteme'):
            stream_copy.make(PATCH, Path(d) / 'x.upk', [], removes=TAGS)


def game_border(q, i):
    """The border the game draws round capture volume `i` of the written stream `q`, across ([x0, y0, x1, y1]), as
    XComCapturePointVolume.InitVisualizationComponent works it out (F-334, F-365): its border effect, a component of
    the actor (so placed and scaled with the actor's own DrawScale and DrawScale3D), takes the brush component's world
    bounds less 16 on each side as its size and their middle less the actor's place as its offset."""
    origin, extent = native_copy.brush_bounds(q, i)
    loc, scale = q.own(i, 'Location', [0, 0, 0]), native_copy.volume_scale(q, i)
    middle = [loc[k] + scale[k] * origin[k] for k in range(2)]
    half = [abs(scale[k]) * extent[k] - 16 for k in range(2)]
    actor = [float(v) * float(q.own(i, 'DrawScale', 1.0) or 1.0) for v in q.own(i, 'DrawScale3D', [1.0, 1.0, 1.0])]
    at = [loc[k] + actor[k] * (middle[k] - loc[k]) for k in range(2)]
    return [at[0] - actor[0] * half[0], at[1] - actor[1] * half[1], at[0] + actor[0] * half[0], at[1] + actor[1] * half[1]]


# the EXALT stages plan (Part D): a wave set's reinforcement points rewritten (wave_lists.py, stream_copy --waves), on
# the two donors (Police Station's data recovery, Research Outpost's covert extraction) and Liquor Store's walk-ins
DONOR, NO_DONOR = labpaths.install_map('URB_ResearchOutpost_CovExt')
SYSTEM = 'XComWaveSystem_0'


def alien_sets(path):
    """(the package, the wave system's export, its bytes, the m_arrAlienSets value's offset and size in them)."""
    import props
    p = lighting.Package(path)
    i = p.by_name[PL + SYSTEM]
    e = p.exports[i - 1]
    data = bytes(p.data[e['off']:e['off'] + e['size']])
    rows, _ = props.read_tags(data, props.props_start(p.data, e, p.names) - e['off'], len(data), p.names)
    v, size = next((v, size) for name, kind, _, _, v, size in rows if name == 'm_arrAlienSets' and kind == 'ArrayProperty')
    return p, i, data, v, size


def short_sets(p):
    """mission_metadata.wave_sets of `p` by (system, set): ([[points] per group] per wave, [[origins] per group] per
    wave), short names."""
    import mission_metadata
    short = lambda names: [n.rsplit('.', 1)[-1] for n in names]  # noqa: E731
    return {(s['system'], s['set']): ([[short(g['points']) for g in w['groups']] for w in s['waves']],
                                      [[short(g['origins']) for g in w['groups']] for w in s['waves']])
            for s in mission_metadata.wave_sets(p)}


class WaveLists(unittest.TestCase):
    def test_a_rewrite_with_the_same_lists_gives_the_same_bytes(self):
        import wave_lists
        levels = [(HOLD, NO_HOLD), (DONOR, NO_DONOR), (COVERT, NO_COVERT)]
        if not any(path and path.exists() for path, _ in levels):
            self.skipTest('; '.join(why for _, why in levels))
        for path, why in levels:
            with self.subTest(level=path and path.name):
                if not (path and path.exists()):
                    continue
                p, _, data, v, size = alien_sets(path)
                shape = wave_lists.read(data, p.names, v, v + size)
                lists = {(s, w, g): refs for s, waves in enumerate(shape) for w, groups in enumerate(waves)
                         for g, refs in enumerate(groups) if refs is not None}
                self.assertTrue(lists)
                self.assertEqual(wave_lists.rewrite(data, p.names, lists, v, v + size), data[v:v + size])
                # nothing asked: the same bytes too
                self.assertEqual(wave_lists.rewrite(data, p.names, {}, v, v + size), data[v:v + size])

    def test_points_are_shared_out_among_a_waves_groups_in_turn(self):
        import wave_lists
        self.assertEqual(wave_lists.share(['a', 'b', 'c', 'd', 'e'], 3), [['a', 'd'], ['b', 'e'], ['c']])
        self.assertEqual(wave_lists.share(['a'], 3), [['a'], [], []])
        self.assertEqual(wave_lists.share([], 2), [[], []])
        # set 2's first wave has two groups, its second one: each wave gets every point
        shape = [[[[1]]], [[[2], [3]], [[4]]]]
        self.assertEqual(wave_lists.stage_lists(shape, 1, [7, 8, 9]), {(1, 0, 0): [7, 9], (1, 0, 1): [8], (1, 1, 0): [7, 8, 9]})
        # the groups that send an event when they spawn are served first (F-341): one point and three groups, the third
        # sending AllWavesSpawned, goes to the third; with enough points every group gets one, as before
        self.assertEqual(wave_lists.share(['a'], 3, first=[2]), [[], [], ['a']])
        self.assertEqual(wave_lists.share(['a', 'b'], 3, first=[2, 0]), [['a'], [], ['b']])
        self.assertEqual(wave_lists.share(['a', 'b', 'c', 'd'], 3, first=[2]), [['b'], ['c'], ['a', 'd']])
        sends = [[[False]], [[False, True], [False]]]
        self.assertEqual(wave_lists.stage_lists(shape, 1, [7], sends), {(1, 0, 0): [], (1, 0, 1): [7], (1, 1, 0): [7]})

    def test_the_groups_that_send_an_event_when_they_spawn_are_read(self):
        # Police Station's data recovery (the install's level): set 1's turn-4 wave and set 2's last wave's third group
        # send AllWavesSpawned (F-341)
        import wave_lists
        if not (HOLD and HOLD.exists()):
            self.skipTest(NO_HOLD)
        p, _, data, v, size = alien_sets(HOLD)
        self.assertEqual(wave_lists.events(data, p.names, v, v + size),
                         [[[False], [True], [False]], [[False, False, False], [False, False, True]]])

    def test_a_group_that_saves_no_spawn_points_gets_a_tag_where_the_script_puts_it(self):
        # none of the game's mission levels has one (all 108 read on 5 December 2026): a made-up wave system's value
        import props
        import wave_lists
        names = ['None', 'ArrayProperty', 'IntProperty', 'StructProperty', 'Waves', 'Groups', 'SpawnPoints', 'NumAliens',
                 'SpawnMethod', 'SpawnMethodData', 'DropHeight', 'TurnAppearance']
        n = names.index

        def tag(name, kind, value, sub=None):
            head = struct.pack('<iiiiii', n(name), 0, n(kind), 0, len(value), 0)
            return head + (struct.pack('<ii', n(sub), 0) if sub else b'') + value
        none = struct.pack('<ii', 0, 0)
        method = tag('SpawnMethod', 'StructProperty', tag('DropHeight', 'IntProperty', struct.pack('<i', 192)) + none,
                     'SpawnMethodData')
        bare = tag('NumAliens', 'IntProperty', struct.pack('<i', 2)) + method + none
        listed = tag('NumAliens', 'IntProperty', struct.pack('<i', 1)) + tag('SpawnPoints', 'ArrayProperty',
                                                                             struct.pack('<ii', 1, 40)) + none
        wave = tag('TurnAppearance', 'IntProperty', struct.pack('<i', 2)) \
            + tag('Groups', 'ArrayProperty', struct.pack('<i', 2) + bare + listed) + none
        value = struct.pack('<i', 1) + tag('Waves', 'ArrayProperty', struct.pack('<i', 1) + wave) + none
        self.assertEqual(wave_lists.read(value, names), [[[None, [40]]]])
        # no point for either: the bare group stays bare, the other keeps its tag with count 0
        out = wave_lists.rewrite(value, names, wave_lists.stage_lists(wave_lists.read(value, names), 0, []))
        self.assertEqual(wave_lists.read(out, names), [[[None, []]]])
        self.assertEqual(len(out), len(value) - 4)
        # three points: the bare group's tag goes in before its SpawnMethod, each enclosing size follows
        out = wave_lists.rewrite(value, names, wave_lists.stage_lists(wave_lists.read(value, names), 0, [7, 8, 9]))
        self.assertEqual(wave_lists.read(out, names), [[[[7, 9], [8]]]])
        group = out.index(struct.pack('<ii', n('NumAliens'), 0))
        order = [row[0] for row in props.read_tags(out, group, len(out), names)[0]]
        self.assertEqual(order, ['NumAliens', 'SpawnPoints', 'SpawnMethod'])
        # a table without the name refuses rather than adds it
        with self.assertRaises(ValueError):
            wave_lists.rewrite(value, [x if x != 'SpawnPoints' else 'Other' for x in names], {(0, 0, 0): [7]})
        with self.assertRaises(ValueError):
            wave_lists.rewrite(value, names, {(0, 0, 2): [7]})      # no third group

    @unittest.skipUnless(HOLD and HOLD.exists(), NO_HOLD)
    def test_police_stations_two_stages_rewritten_and_read_back(self):
        # set 1 (turns 2, 4 and 6, one group a wave) to two points, set 2 (three groups a wave) to one: its first wave's
        # first group gets the point, its last wave's third group (the one that sends AllWavesSpawned: F-341) gets it,
        # the others none; origins, unit counts and the system's other properties stay
        before = lighting.Package(HOLD)
        old = short_sets(before)
        waves = [dict(system=SYSTEM, set=1, points=['XComSpawnPoint_Alien_12', 'XComSpawnPoint_Alien_0']),
                 dict(system=SYSTEM, set=2, points=['XComSpawnPoint_Alien_65'])]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_PoliceStation_CNH_Test.upk'
            report = stream_copy.make(HOLD, dst, [], waves=waves, base='URB_PoliceStation', variant='URB_Test_1234')
            q = lighting.Package(dst)
            got = short_sets(q)
            i = q.by_name[PL + SYSTEM]
            self.assertEqual({k: v['value'] for k, v in q.properties(i)[0].items() if k[0] != 'm_arrAlienSets'},
                             {k: v['value'] for k, v in before.properties(i)[0].items() if k[0] != 'm_arrAlienSets'})
            counts = lambda p: [[g.get(('NumAliens', 0), {}).get('value') for g in p.structs(w[('Groups', 0)]['value'])]  # noqa: E731
                                for s in p.structs(p.own(i, 'm_arrAlienSets')) for w in p.structs(s[('Waves', 0)]['value'])]
            self.assertEqual(counts(q), counts(before))
            self.assertEqual(native_copy.level_actors(q), native_copy.level_actors(before))
        two = ['XComSpawnPoint_Alien_12', 'XComSpawnPoint_Alien_0']
        self.assertEqual(got[(SYSTEM, 1)][0], [[two], [two], [two]])
        last = [['XComSpawnPoint_Alien_65'], [], []], [[], [], ['XComSpawnPoint_Alien_65']]
        self.assertEqual(got[(SYSTEM, 2)][0], list(last))
        self.assertEqual([got[k][1] for k in sorted(got)], [old[k][1] for k in sorted(old)])
        self.assertEqual(report['waves'], [dict(system=SYSTEM, set=1, points=two, waves=[[two]] * 3),
                                           dict(system=SYSTEM, set=2, points=['XComSpawnPoint_Alien_65'],
                                                waves=list(last))])
        self.assertEqual(report['renamed'], [])         # the level has no switch on the map's name

    @unittest.skipUnless(HOLD and HOLD.exists(), NO_HOLD)
    def test_the_read_back_refuses_a_reference_its_names_pass_over(self):
        # (Codex review 16) a list the Build leaves empty that holds a null reference reads by name as empty: the raw
        # references are compared too
        import wave_lists
        waves = [dict(system=SYSTEM, set=2, points=['XComSpawnPoint_Alien_65'])]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_PoliceStation_CNH_Test.upk'
            stream_copy.make(HOLD, dst, [], waves=waves, base='URB_PoliceStation', variant='URB_Test_1234')
            q = lighting.Package(dst)
        x = q.by_name[PL + 'XComSpawnPoint_Alien_65']
        row = lambda: [dict(system=SYSTEM, set=2, points=['XComSpawnPoint_Alien_65'], exports=[[[x], [], []], [[], [], [x]]])]  # noqa: E731
        stream_copy.check_waves(q, row())
        real = wave_lists.read

        def null_in_an_empty_list(*a, **k):
            shape = real(*a, **k)
            shape[1][0][1] = [0]
            return shape
        with mock.patch.object(wave_lists, 'read', null_in_an_empty_list):
            with self.assertRaises(ValueError):
                stream_copy.check_waves(q, row())

    @unittest.skipUnless(DONOR and DONOR.exists(), NO_DONOR)
    def test_an_added_drop_in_point_is_cloned_listed_and_used_by_its_set(self):
        # Research Outpost's array 4 set (set 5) given an added point and one of the level's; the other sets stay
        p = lighting.Package(DONOR)
        template = p.by_name[PL + 'XComSpawnPoint_Alien_12']
        adds = [dict(name='XComSpawnPoint_Alien_12_copy1', source='XComSpawnPoint_Alien_12', location=[96, -192, 321],
                     rotation=[0, 16384, 0])]
        waves = [dict(system=SYSTEM, set=5, points=['XComSpawnPoint_Alien_12_copy1', 'XComSpawnPoint_Alien_35'])]
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_ResearchOutpost_CovExt_Test.upk'
            report = stream_copy.make(DONOR, dst, [], adds=adds, waves=waves)
            q = lighting.Package(dst)
            added, = report['added']
            clone = added['export']
            self.assertEqual(q.cls(clone), 'XComSpawnPoint_Alien')
            self.assertIn(clone, native_copy.level_actors(q))
            self.assertEqual([round(v, 3) for v in q.own(clone, 'Location')], [96, -192, 321])
            self.assertEqual(q.own(clone, 'Rotation'), [0, 16384, 0])
            self.assertEqual(q.own(clone, 'UnitType'), p.own(template, 'UnitType'))
            got, old = short_sets(q), short_sets(p)
        name = added['actor']
        self.assertNotEqual(name, 'XComSpawnPoint_Alien_12')
        self.assertEqual(got[(SYSTEM, 5)][0], [[[name, 'XComSpawnPoint_Alien_35']]])
        self.assertEqual({k: v for k, v in got.items() if k != (SYSTEM, 5)}, {k: v for k, v in old.items() if k != (SYSTEM, 5)})
        self.assertEqual(report['waves'][0]['waves'], [[[name, 'XComSpawnPoint_Alien_35']]])
        # a drop-in point fills no tile
        self.assertEqual(stream_copy.tile_boxes(DONOR, [], adds), [])

    @unittest.skipUnless(COVERT and COVERT.exists(), NO_COVERT)
    def test_a_walk_in_sets_origins_stay_as_they_are(self):
        # Liquor Store's array 1 set walks in from two origins: given three points, its origins are kept (D10)
        old = short_sets(lighting.Package(COVERT))
        points = ['XComSpawnPoint_Alien_12', 'XComSpawnPoint_Alien_17', 'XComSpawnPoint_Alien_40']
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / 'URB_LiquorStore_CovExt_Test.upk'
            stream_copy.make(COVERT, dst, [], waves=[dict(system=SYSTEM, set=2, points=points)])
            got = short_sets(lighting.Package(dst))
        self.assertEqual(got[(SYSTEM, 2)], ([[points]], old[(SYSTEM, 2)][1]))
        self.assertEqual(len(old[(SYSTEM, 2)][1][0][0]), 2)

    @unittest.skipUnless(HOLD and HOLD.exists(), NO_HOLD)
    def test_what_is_no_reinforcement_point_or_set_is_refused(self):
        wrong = [
            [dict(system=SYSTEM, set=3, points=['XComSpawnPoint_Alien_12'])],                  # two sets only
            [dict(system=SYSTEM, set=0, points=['XComSpawnPoint_Alien_12'])],
            [dict(system=SYSTEM, set=1, points=['XComCapturePointVolume_0'])],                 # no drop-in point
            [dict(system=SYSTEM, set=1, points=['XComSpawnPoint_Alien_999'])],
            [dict(system=SYSTEM, set=1, points=['XComSpawnPoint_Alien_12', 'XComSpawnPoint_Alien_12'])],
            [dict(system='XComCapturePointVolume_0', set=1, points=['XComSpawnPoint_Alien_12'])],
            [dict(system=SYSTEM, set=1, points=['XComSpawnPoint_Alien_12'])] * 2,
        ]
        with tempfile.TemporaryDirectory() as d:
            for waves in wrong:
                with self.subTest(waves=waves), self.assertRaises(ValueError):
                    stream_copy.make(HOLD, Path(d) / 'x.upk', [], waves=waves)
            # a point taken out of the level
            with self.assertRaises(ValueError):
                stream_copy.make(HOLD, Path(d) / 'x.upk', ['XComSpawnPoint_Alien_12'],
                                 waves=[dict(system=SYSTEM, set=1, points=['XComSpawnPoint_Alien_12'])])
            # an added array is no point, and an added point takes no values
            with self.assertRaises(ValueError):
                stream_copy.make(HOLD, Path(d) / 'x.upk', [], adds=[dict(name='A', source='XComRadarArrayActor_3',
                                                                          location=[0, 0, 0], rotation=[0, 0, 0])],
                                 waves=[dict(system=SYSTEM, set=1, points=['A'])])
            with self.assertRaises(ValueError):
                stream_copy.make(HOLD, Path(d) / 'x.upk', [], adds=[dict(name='A', source='XComSpawnPoint_Alien_12',
                                                                          location=[0, 0, 0], rotation=[0, 0, 0],
                                                                          values=dict(hackedEvent='Array1Hacked'))])
