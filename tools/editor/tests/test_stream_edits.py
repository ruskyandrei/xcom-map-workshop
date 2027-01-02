"""The stream family (stream_edits.py, the EXALT missions plan, Parts B, C and F) on the compiler's mission scene: a hold
area's box and values, an array's number, an array deleted below what a covert extraction needs, an array added, and
the hold area's checks reading its box as the project leaves it; a mission level's own landing moved as a landing
zone, the evac following the landing the mission uses, and the warning for a mission that lands where no zone says. And
the EXALT stages plan's: each EXALT mission held to its minimum (error mission-exalt-needs), reinforcement points added
to a stage, an added mission's unplaced donor parts out of its copy, and the stages' lists the Build writes anew
(streamWaves)."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from compiler import compile_project, native_split, stream_only  # noqa: E402
from editor_fixtures import PL, MissionScenes, add, codes, document, noted, part, target  # noqa: E402
import spawns  # noqa: E402
import council_pairs  # noqa: E402


def stream(actor, package='URB_Bar_CNH'):
    return dict(package=package, level='stream', actor=PL + actor)


def warned(report, prefix=''):
    return sorted(d['code'] for d in report['warnings'] if d['code'].startswith(prefix))


def covert(s, at):
    """The mission scene's level as a covert extraction's: four arrays numbered by their events and a wave set for each,
    and an evac trigger volume."""
    s = copy.deepcopy(s)
    s['missions'][1].update(type='CovertOpsExtraction', kind='CovertOpsExtraction', label='Covert extraction')
    level = s['streams']['URB_Bar_CNH']
    objects = [o for o in level['missionObjects'] if o['kind'] != 'radar']
    for n in range(1, 5):
        objects.append(dict(actor=PL + 'XComRadarArrayActor_%d' % n, actorClass='XComRadarArrayActor', kind='radar',
                            location=at(5 * n, 30), rotation=[0, 0, 0], archetype=None, tag=None, unitType=None, box=None,
                            referencedBy=[], group=None, role=None, array=n,
                            values=dict(hackedEvent=dict(value='Array%dHacked' % n, **{'from': 'saved'}))))
    t = at(40, 5, 0.0)
    objects.append(dict(actor=PL + 'TriggerVolume_0', actorClass='TriggerVolume', kind='trigger', location=t, rotation=[0, 0, 0],
                        archetype=None, tag=None, unitType=None, referencedBy=[], group='evac', role='trigger',
                        box=dict(min=[t[0] - 200, t[1] - 200, 0], max=[t[0] + 200, t[1] + 200, 192])))
    level['missionObjects'] = objects
    level['waveSets'] = [dict(system='XComWaveSystem_0', set=1, event='StartWaveSpawner', disable=None, waves=[], points=0)] + [
        dict(system='XComWaveSystem_0', set=n + 1, event='SpawnArray%dReinforcements' % n, disable=None, waves=[], points=0)
        for n in range(1, 5)]
    return s


class StreamEdits(unittest.TestCase, MissionScenes):
    def setUp(self):
        self.s, self.at = self.mission_scene()
        self.doc = lambda overrides=(), added=(): document(list(overrides), list(added), missions=[dict(record=1)])

    def test_hold_touches_the_floor_at_its_height(self):
        x, y, _ = self.at(40, 10)
        area = dict(target=stream('XComCapturePointVolume_0'), box=[x-40, y-40, 512, x+40, y+40, 704])

        def check(added, warns):
            _, report = compile_project(self.doc([area], added), self.s)
            self.assertTrue(report['ok'], report['errors'])
            self.assertEqual('mission-capture' in warned(report), warns, (added, report['warnings']))

        def plate(z, kind='floor'):
            return dict(id='0c0ffee0-0000-4000-8000-000000000001', actor=PL + 'Cover_1', template=dict(kind='cover', version=1),
                        cover=dict(type=kind, size=[96, 96], **({} if kind == 'floor' else dict(heights=[-12, 96]))),
                        location=[x-48, y-48, z], rotation=[0, 0, 0])

        check([], True)
        check([plate(512, 'high')], True)
        for z, warns in ((512, False), (385, False), (384, True), (703, False), (704, True)):
            self.s['tactical']['floorTiles'] = []
            check([plate(z)], warns)
            self.s['tactical']['floorTiles'] = [dict(tile=[40, 10, z // 64], location=[x, y, z])]
            check([], warns)
        self.s['tactical']['floorTiles'] = [dict(tile=[40, 10, 6])]
        check([], False)  # a legacy row could be anywhere in its level

    def test_a_hold_area_sized_by_its_box(self):
        c = self.at(10, 10, 0.0)
        box = [c[0] - 140, c[1] - 90, 0, c[0] + 140, c[1] + 90, 160]
        spec, report = compile_project(self.doc([dict(target=stream('XComCapturePointVolume_0'), box=box)]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        moves = native_split(stream_only(spec))[1]['streamMoves']['URB_Bar_CNH']
        self.assertEqual(moves[0]['box'], [float(v) for v in box])
        self.assertEqual(moves[0]['location'], [c[0], c[1], 80.0])      # its box's middle
        self.assertNotIn('mission-group-split', warned(report))      # sized round its actor, never split from it
        # a box that is no box, an evac trigger volume, a piece with no box
        for bad, code in ((dict(target=stream('XComCapturePointVolume_0'), box=[0, 0, 0, 0, 10, 10]), 'malformed'),
                          (dict(target=stream('XComCapturePointVolume_0'), box=[1, 2, 3]), 'malformed'),
                          (dict(target=stream('XComSpawnPoint_0'), box=box), 'malformed')):
            _, report = compile_project(self.doc([bad]), self.s)
            self.assertEqual(codes(report), [code], bad)

    def test_a_hold_area_sized_off_every_floor_tile_or_away_from_its_actor(self):
        # the box over no floor tile: no soldier can stand in it; the actor it captures outside its box
        s = copy.deepcopy(self.s)
        level = s['streams']['URB_Bar_CNH']['missionObjects']
        c = self.at(10, 10, 0.0)
        level.append(dict(actor=PL + 'XComCapturePointActor_0', actorClass='XComCapturePointActor', kind='capturePoint',
                          location=c, rotation=[0, 0, 0], archetype=None, tag=None, unitType=None, box=None, referencedBy=[],
                          group='capture:XComCapturePointVolume_0', role='captured'))
        s['tactical']['floorTiles'] = [f for f in s['tactical']['floorTiles'] if f['tile'][0] < 30]
        far = self.at(40, 10, 0.0)
        box = [far[0] - 90, far[1] - 90, 0, far[0] + 90, far[1] + 90, 160]
        _, report = compile_project(self.doc([dict(target=stream('XComCapturePointVolume_0'), box=box)]), s)
        self.assertIn('mission-capture', warned(report))
        self.assertIn('mission-capture-outside', warned(report))
        # sized round its actor over floor: neither
        box = [c[0] - 150, c[1] - 90, 0, c[0] + 150, c[1] + 90, 160]
        _, report = compile_project(self.doc([dict(target=stream('XComCapturePointVolume_0'), box=box)]), s)
        self.assertEqual(warned(report, 'mission-capture'), [])
        # past the floor's last column by less than a unit's radius (14) from its middle: a unit there touches it, so
        # the game counts it (F-362); by 15, not
        edge = self.at(29, 10, 0.0)
        for gap, warns in ((14, False), (15, True)):
            box = [edge[0] + gap, edge[1] - 90, 0, edge[0] + gap + 180, edge[1] + 90, 160]
            _, report = compile_project(self.doc([dict(target=stream('XComCapturePointVolume_0'), box=box)]), s)
            self.assertEqual('mission-capture' in warned(report), warns, gap)

    def test_a_hold_areas_values(self):
        rec = dict(target=stream('XComCapturePointVolume_0'), values=dict(turnsToCapture=4, sequence=1))
        spec, report = compile_project(self.doc([rec]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertEqual(native['streamValues'], {'URB_Bar_CNH': [dict(actor='XComCapturePointVolume_0',
                                                                      values=dict(sequence=1, turnsToCapture=4))]})
        self.assertNotIn('streamMoves', native)     # values alone move nothing
        # a changed order is written, with a warning: the script ties its events to each area (F-339, EXP-125)
        self.assertEqual(len(warned(report, 'mission-hold-order')), 1)
        _, report = compile_project(self.doc([dict(rec, values=dict(turnsToCapture=4))]), self.s)
        self.assertEqual(warned(report, 'mission-hold-order'), [])
        for values in (dict(turnsToCapture=0), dict(turnsToCapture=10), dict(sequence=2), dict(turnsToCapture=True),
                       dict(other=1), {}):
            _, report = compile_project(self.doc([dict(target=stream('XComCapturePointVolume_0'), values=values)]), self.s)
            self.assertEqual(codes(report), ['malformed'], values)

    def test_a_covert_arrays_number_and_its_deletes(self):
        s = covert(self.s, self.at)
        rec = dict(target=stream('XComRadarArrayActor_2'), values=dict(array=4))
        spec, report = compile_project(self.doc([rec]), s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(native_split(stream_only(spec))[1]['streamValues']['URB_Bar_CNH'],
                         [dict(actor='XComRadarArrayActor_2', values=dict(hackedEvent='Array4Hacked', nearbyEvent='Array4Proximity'))])
        _, report = compile_project(self.doc([dict(target=stream('XComRadarArrayActor_2'), values=dict(array=5))]), s)
        self.assertEqual(codes(report), ['malformed'])
        # a data recovery's array has no number to give
        _, report = compile_project(self.doc([dict(target=stream('XComRadarArrayActor_0'), values=dict(array=1))]), self.s)
        self.assertEqual(codes(report), ['malformed'])
        # two of the four deleted: two left, and Long War switches three on (A-R3): the Build refuses (the EXALT stages
        # plan, D3); one deleted, three left
        gone = [dict(target=stream('XComRadarArrayActor_%d' % n), deleted=True) for n in (1, 2, 3)]
        _, report = compile_project(self.doc(gone[:2]), s)
        self.assertEqual(codes(report), ['mission-exalt-needs'])
        self.assertEqual(report['errors'][0]['part'], 'arrays')
        self.assertIn('2 radar arrays', report['errors'][0]['message'])
        _, report = compile_project(self.doc(gone[:1]), s)
        self.assertTrue(report['ok'], report['errors'])
        # an evac trigger volume follows the landing: never sized by hand
        t = self.at(40, 5, 0.0)
        _, report = compile_project(self.doc([dict(target=stream('TriggerVolume_0'), box=[t[0] - 9, t[1] - 9, 0, t[0] + 9, t[1] + 9, 9])]), s)
        self.assertEqual(codes(report), ['stream-evac'])

    def test_an_array_far_from_its_reinforcements(self):
        # D-3: array 1's set arrives at the drop-in point on tile (10, 10); the array 20.6 tiles off is the game's way
        s = covert(self.s, self.at)
        sets = s['streams']['URB_Bar_CNH']['waveSets']
        sets[1]['waves'] = [dict(turn=0, groups=[dict(points=[PL + 'XComSpawnPoint_Alien_0'], origins=[])])]
        _, report = compile_project(self.doc(), s)
        self.assertNotIn('mission-array-far', noted(report))
        far = dict(target=stream('XComRadarArrayActor_1'), location=self.at(45, 35, -32.0), rotation=[0, 0, 0])
        _, report = compile_project(self.doc([far]), s)
        note = next(d for d in report['notes'] if d['code'] == 'mission-array-far')
        self.assertEqual(note['tiles'], 43.0)
        self.assertIn("array 1's reinforcements", note['message'])
        # an added copy numbered 1, far off; array 4 renumbered 1 where it stands (25 tiles off)
        add = {'id': 'a1', 'actor': PL + 'XComRadarArrayActor_1_copy1', 'kind': 'radar', 'from': stream('XComRadarArrayActor_1'),
               'location': self.at(48, 36, -32.0), 'rotation': [0, 0, 0], 'values': {'array': 1}}
        renumbered = dict(target=stream('XComRadarArrayActor_4'), values=dict(array=1))
        _, report = compile_project(self.doc([renumbered], [add]), s)
        self.assertEqual(sorted(d['actor'] for d in report['notes'] if d['code'] == 'mission-array-far'),
                         [PL + 'XComRadarArrayActor_1_copy1', PL + 'XComRadarArrayActor_4'])
        # its set's point deleted and one added beside the far array (Codex review 15): measured to the points the set
        # has now, not to the level's own
        stage = dict(system=sets[1]['system'], set=sets[1]['set'])
        point = {'id': 'p1', 'actor': PL + 'XComSpawnPoint_Alien_0_copy1', 'kind': 'dropIn', 'from': stream('XComSpawnPoint_Alien_0'),
                 'location': self.at(44, 35, 40.0), 'rotation': [0, 0, 0], 'stage': stage}
        _, report = compile_project(self.doc([far, dict(target=stream('XComSpawnPoint_Alien_0'), deleted=True)], [point]), s)
        self.assertNotIn('mission-array-far', noted(report))

    def test_an_array_added(self):
        s = covert(self.s, self.at)
        gone = [dict(target=stream('XComRadarArrayActor_%d' % n), deleted=True) for n in (1, 2)]

        add = {'id': 'a1', 'actor': PL + 'XComRadarArrayActor_1_copy1', 'kind': 'radar', 'from': stream('XComRadarArrayActor_1'),
               'location': self.at(12, 12, -32.0), 'rotation': [0, 16384, 0], 'values': {'array': 3}}
        spec, report = compile_project(self.doc(gone, [add]), s)
        self.assertTrue(report['ok'], report['errors'])        # the copy is the third array
        native = native_split(stream_only(spec))[1]
        self.assertEqual(native['streamAdds'], {'URB_Bar_CNH': [dict(
            name='XComRadarArrayActor_1_copy1', source='XComRadarArrayActor_1', location=self.at(12, 12, -32.0),
            rotation=[0, 16384, 0], values=dict(hackedEvent='Array3Hacked', nearbyEvent='Array3Proximity'))]})
        # a copy of anything but one of a mission level's arrays
        for wrong in (dict(add, **{'from': stream('XComSpawnPoint_0')}), dict(add, **{'from': stream('XComRadarArrayActor_1', 'URB_Nowhere')}),
                      dict(add, rotation=[0, 0.5, 0])):
            _, report = compile_project(self.doc((), [wrong]), s)
            self.assertEqual(len(codes(report)), 1, wrong)       # left out, with what is wrong said
            self.assertNotIn('streamAdds', native_split(stream_only(compile_project(self.doc((), [wrong]), s)[0]))[1])


class KeptStages(unittest.TestCase, MissionScenes):
    """The EXALT stages plan on a map's own data recovery (D8): its reinforcement points serve its wave sets as the
    level has them; a point added to a stage, or one of a stage's deleted, writes that stage's lists anew; a stage left
    with none, a hold area or the operative's start deleted, is short of the minimum."""
    def setUp(self):
        self.s, self.at = self.mission_scene()
        level = self.s['streams']['URB_Bar_CNH']
        level['missionObjects'].append(dict(level['missionObjects'][2], actor=PL + 'XComSpawnPoint_Alien_1', location=self.at(12, 12)))
        group = lambda points: dict(points=[PL + p for p in points], origins=[], units=2, method='dropIn', dropHeight=768)  # noqa: E731
        level['waveSets'] = [
            dict(system='XComWaveSystem_0', set=1, event=None, disable='TransmitterCaptured', points=2,
                 waves=[dict(turn=2, groups=[group(['XComSpawnPoint_Alien_0', 'XComSpawnPoint_Alien_1'])])]),
            dict(system='XComWaveSystem_0', set=2, event='TransmitterCaptured', disable='DataRelayCaptured', points=1,
                 waves=[dict(turn=0, groups=[group(['XComSpawnPoint_Alien_1'])])])]
        self.doc = lambda overrides=(), added=(): document(list(overrides), list(added), missions=[dict(record=1)])
        self.point = lambda n, stage, **more: dict(dict(  # noqa: E731
            id='p%d' % n, actor=PL + 'XComSpawnPoint_Alien_0_copy%d' % n, kind='dropIn', **{'from': stream('XComSpawnPoint_Alien_0')},
            location=self.at(20 + n, 20, 40.0), rotation=[0, 0, 0], stage=dict(system='XComWaveSystem_0', set=stage)), **more)

    def test_as_the_level_has_them_nothing_is_written(self):
        spec, report = compile_project(self.doc(), self.s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertNotIn('streamWaves', native_split(stream_only(spec))[1])

    def test_a_point_added_to_a_stage(self):
        spec, report = compile_project(self.doc((), [self.point(1, 2)]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertEqual(native['streamAdds']['URB_Bar_CNH'], [dict(name='XComSpawnPoint_Alien_0_copy1', source='XComSpawnPoint_Alien_0',
                                                                   location=self.at(21, 20, 40.0), rotation=[0, 0, 0])])
        # (only the stage it joins is written anew: the first keeps its own lists)
        self.assertEqual(native['streamWaves'], {'URB_Bar_CNH': [dict(system='XComWaveSystem_0', set=2,
                                                                      points=['XComSpawnPoint_Alien_1', 'XComSpawnPoint_Alien_0_copy1'])]})
        self.assertEqual(next(e for e in report['entities'] if e.get('id') == 'p1')['stage'], ['XComWaveSystem_0', 2])
        # a stage its level has not, or none, or a point that copies no drop-in point
        for wrong in (self.point(1, 3), dict(self.point(1, 2), stage=None), dict(self.point(1, 2), stage=dict(system='XComWaveSystem_1', set=1)),
                      self.point(1, 2, **{'from': stream('XComRadarArrayActor_0')})):
            spec, report = compile_project(self.doc((), [wrong]), self.s)
            self.assertEqual(len(codes(report)), 1, wrong)
            self.assertNotIn('streamAdds', native_split(stream_only(spec))[1])

    def test_a_kept_stage_keeps_its_points_in_the_levels_order(self):
        # its origins are paired with its points by index (Codex review 4): a point added goes after the level's own,
        # which stay as the level lists them, not sorted
        group = self.s['streams']['URB_Bar_CNH']['waveSets'][0]['waves'][0]['groups'][0]
        group['points'] = [PL + 'XComSpawnPoint_Alien_1', PL + 'XComSpawnPoint_Alien_0']
        spec, report = compile_project(self.doc((), [self.point(1, 1)]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(native_split(stream_only(spec))[1]['streamWaves']['URB_Bar_CNH'], [dict(
            system='XComWaveSystem_0', set=1, points=['XComSpawnPoint_Alien_1', 'XComSpawnPoint_Alien_0', 'XComSpawnPoint_Alien_0_copy1'])])

    def test_a_stage_left_with_no_point(self):
        gone = dict(target=stream('XComSpawnPoint_Alien_1'), deleted=True)
        spec, report = compile_project(self.doc([gone]), self.s)
        self.assertEqual(codes(report), ['mission-exalt-needs'])
        self.assertEqual(report['errors'][0]['part'], 'stage:XComWaveSystem_0:2')
        self.assertIn('After EXALT takes hold area 1 has no reinforcement point', report['errors'][0]['message'])
        self.assertNotIn('mission-object-deleted', warned(report))      # (its stages are written anew without it)
        # one put in its place: the first stage loses it, the second gets the new one
        spec, report = compile_project(self.doc([gone], [self.point(1, 2)]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(native_split(stream_only(spec))[1]['streamWaves']['URB_Bar_CNH'], [
            dict(system='XComWaveSystem_0', set=1, points=['XComSpawnPoint_Alien_0']),
            dict(system='XComWaveSystem_0', set=2, points=['XComSpawnPoint_Alien_0_copy1'])])

    def test_a_walk_in_origin_deleted_stays_as_an_origin(self):
        # (Codex review 5) the second stage's units walk in from _2, a point of no stage's landing list, and land on _1:
        # its delete keeps it in the copy, since a hide would leave the group's origin naming an actor never spawned;
        # where it is a landing point too, the stage loses it there
        level = self.s['streams']['URB_Bar_CNH']
        level['missionObjects'].append(dict(level['missionObjects'][2], actor=PL + 'XComSpawnPoint_Alien_2', location=self.at(14, 12)))
        level['waveSets'][1]['waves'][0]['groups'][0]['origins'] = [PL + 'XComSpawnPoint_Alien_2']
        spec, report = compile_project(self.doc([dict(target=stream('XComSpawnPoint_Alien_2'), deleted=True)]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(noted(report, 'mission-origin'), ['mission-origin-kept'])
        native = native_split(stream_only(spec))[1]
        self.assertNotIn('XComSpawnPoint_Alien_2', (native.get('streamHides') or {}).get('URB_Bar_CNH', []))
        self.assertNotIn('streamWaves', native)
        # the first stage's origin and landing point at once: kept, and out of the first stage's list
        level['waveSets'][0]['waves'][0]['groups'][0]['origins'] = [PL + 'XComSpawnPoint_Alien_0']
        spec, report = compile_project(self.doc([dict(target=stream('XComSpawnPoint_Alien_0'), deleted=True)]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertNotIn('XComSpawnPoint_Alien_0', (native.get('streamHides') or {}).get('URB_Bar_CNH', []))
        self.assertEqual(native['streamWaves']['URB_Bar_CNH'], [dict(system='XComWaveSystem_0', set=1, points=['XComSpawnPoint_Alien_1'])])

    def test_a_hold_area_or_the_operatives_start_deleted(self):
        for actor, part in (('XComCapturePointVolume_0', 'hold:1'), ('XComSpawnPoint_0', 'operative')):
            _, report = compile_project(self.doc([dict(target=stream(actor), deleted=True)]), self.s)
            self.assertEqual([e.get('part') for e in report['errors'] if e['code'] == 'mission-exalt-needs'], [part], actor)
            self.assertIn('deleted', report['errors'][0]['message'])


def landing_record(prefab, zone, names):
    """A landing (export 22's or 54's record) laid out where `zone` puts it, its actors named by `names` (the frame, the
    evac volume, the player start, the point and the six soldier points, in that order)."""
    at, yaw = spawns.place(zone), spawns.yaw_of(zone['direction'])

    def actor(role, name, cls, loc, rot):
        return dict(role=role, path=PL + name, actorClass=cls, archetype=None, location=[float(v) for v in loc],
                    rotation=[0, rot, 0], tag=None, savesRotation=True)
    actors = [actor('frame', names[0], 'XComLevelActor', at['frame'][0], yaw),
              actor('volume', names[1], 'XComBuildingVolume', at['volume'][0], 0),
              actor('playerStart', names[2], 'PlayerStart', at['playerStart'][0], yaw),
              actor('point', names[3], 'PointInSpace', at['point'][0], yaw)]
    actors += [actor('soldier%d' % (n + 1), names[4 + n], 'XComSpawnPoint', loc, face) for n, (loc, face) in enumerate(at['soldiers'])]
    return dict(prefab=prefab, template='Landing', group='XComSpawnPoint', actors=actors, skyranger=None)


LEVEL_NAMES = ['XComLevelActor_5', 'XComBuildingVolume_3', 'PlayerStart_3', 'PointInSpace_6'] + [
    'XComSpawnPoint_%d' % n for n in range(19, 25)]
# the tag the map's landing gets where an EXALT kind is added (stream_edits.landing_tag: its points save none)
LANDING = 'XComSpawnPoint_MapWorkshopLanding'
MAP_NAMES = ['XComLevelActor_60', 'XComBuildingVolume_1', 'PlayerStart_0', 'PointInSpace_0'] + [
    'XComSpawnPoint_%d' % n for n in range(1, 7)]


def council_project(s, doc, base, kind):
    """Give the compiler fixture the selected stock pair and a Council record."""
    s['name'] = base
    doc['source'].update(map=base, package=base + '.upk')
    source, options = council_pairs.pair(base)
    stream, label, landing = options[kind]
    s['councilMissions'] = {kind: dict(source=source, kind=kind, type='Special', label=label,
                                      stream=stream, streams=[stream], landing=landing)}
    s['streams'][stream] = dict(kind='mission', missionObjects=[], objects=[], lights=[])
    doc['missions'].append(dict(kind=kind))
    return stream


class CouncilLandings(unittest.TestCase, MissionScenes):
    def setUp(self):
        self.s, self.at = self.mission_scene()
        zone = dict(location=self.at(5, 30, 64.0), direction='south')
        self.landing = landing_record('PrefabInstance_0', zone, MAP_NAMES)
        self.s['landings'] = [self.landing]
        self.doc = document(missions=[dict(record=0)], schemaVersion=20)

    def native(self):
        spec, report = compile_project(self.doc, self.s)
        self.assertTrue(report['ok'], report['errors'])
        return native_split(stream_only(spec))[1]

    def test_truck_stop_assault_keeps_the_only_landing_but_data_recovery_replaces_it(self):
        council_project(self.s, self.doc, 'URB_TruckStop_EWI', council_pairs.ASSAULT)
        self.landing['group'] = 'deleteme'
        for a in self.landing['actors']:
            a['tag'] = 'deleteme'
        tag = 'deleteme_MapWorkshopLanding'
        actors = sorted(PL + n for n in MAP_NAMES + ['PrefabInstance_0'])
        native = self.native()
        self.assertEqual(native['retag'], dict(actors=actors, tags=dict.fromkeys(actors, tag)))
        self.assertNotIn('streamRemoves', native)
        self.s['missions'][1]['streams'] = ['URB_TruckStop_CNH']
        self.s['streams']['URB_TruckStop_CNH'] = self.s['streams'].pop('URB_Bar_CNH')
        self.doc['missions'].append(dict(record=1))
        self.doc['exaltCleanup'] = dict(mode='keep')
        pod = PL + 'XComAlienPod_Abduction_0'
        self.s['spawns'] = [dict(actor=pod, actorClass='XComAlienPod_Abduction', kind='pod', tag='deleteme',
                                 location=self.at(10, 4), rotation=[0, 0, 0], values={})]
        native = self.native()
        self.assertIn(pod, native['retag']['cleanup']['skip'])
        self.assertEqual(native['streamRemoves'], {'URB_TruckStop_CNH': [tag]})
        self.doc['missions'] = [dict(record=0), dict(record=1)]
        native = self.native()
        self.assertNotIn(pod, native['retag']['cleanup']['skip'])
        self.assertFalse(native.get('retag', {}).get('actors'))
        self.assertNotIn('streamRemoves', native)

    def test_truck_stop_custom_assault_flight_uses_the_moved_start(self):
        council_project(self.s, self.doc, 'URB_TruckStop_EWI', council_pairs.ASSAULT)
        zone = dict(id='m', location=self.at(30, 20, 64.0), direction='east', ew=True, kind='normal')
        self.doc['landingZones'] = [zone]
        native = self.native()
        location, yaw = spawns.rope_frame(zone)
        self.assertEqual(native['councilRope']['rope']['yaw'], yaw)
        for actual, expected in zip(native['councilRope']['rope']['location'], location):
            self.assertAlmostEqual(actual, expected, places=4)
        copies = {'CIN_FastropeIntros': 'Original'}
        flight = council_pairs.flight('URB_TruckStop_EWI', council_pairs.ASSAULT, 'Site', copies, True)
        self.assertEqual(flight, 'CIN_FastropeIntros_Council_Site')
        self.assertEqual(council_pairs.flight('URB_TruckStop_EWI', council_pairs.ASSAULT, 'Site', copies), 'Original')

    def test_no_truck_stop_assault_without_a_landing(self):
        council_project(self.s, self.doc, 'URB_TruckStop_EWI', council_pairs.ASSAULT)
        self.s['landings'] = []
        spec, report = compile_project(self.doc, self.s)
        self.assertIsNone(spec)
        self.assertIn('mission-council', codes(report))

    def test_the_borrowed_level_replaces_only_unedited_base_pods(self):
        for base, kind, cls, tag in (
                ('URB_CommercialAlley_Terror', council_pairs.RESCUE, 'XComAlienPod_Terror', 'XComAlienPod_Terror'),
                ('URB_StreetHurricane', council_pairs.EXTRACTION, 'XComAlienPod_Abduction', 'XComAlienPod_Loot')):
            with self.subTest(base=base):
                self.doc['missions'] = [dict(record=0)]
                level = council_project(self.s, self.doc, base, kind)
                self.s['spawns'] = [dict(actor=PL + cls + '_' + str(i), kind='pod', actorClass=cls,
                                         listed=i != 3, tag=tag if i != 1 else 'unrelated',
                                         location=self.at(i + 1, 4), rotation=[0, 0, 0], values={}) for i in range(4)]
                self.doc['overrides'] = [dict(target=target(cls + '_2', package=base),
                                              location=self.at(7, 4), rotation=[0, 0, 0])]
                native = self.native()
                pod = 'MapWorkshopCouncilPod'
                self.assertEqual([k for k, v in native['retag']['tags'].items() if v == pod], [PL + cls + '_0'])
                self.assertEqual(native['streamRemoves'], {level: ([LANDING] if kind == council_pairs.RESCUE else []) + [pod]})
                self.assertNotIn('cleanup', native['retag'])


class LevelLanding(unittest.TestCase, MissionScenes):
    """Part B: a level's own landing as a zone (`mission`), the evac's following, G9."""
    def setUp(self):
        self.s, self.at = self.mission_scene()
        self.home = dict(location=self.at(20, 8, 64.0), direction='north')
        self.map_home = dict(location=self.at(5, 30, 64.0), direction='south')
        self.s['landings'] = [landing_record('PrefabInstance_14', self.map_home, MAP_NAMES)]
        level = self.s['streams']['URB_Bar_CNH']
        m = self.at(40, 30, 0.0)
        level['missionObjects'] += [
            dict(actor=PL + 'XComLevelActor_3', actorClass='XComLevelActor', kind='part', location=m, rotation=[0, 0, 0],
                 archetype=None, tag=None, unitType=None, box=None, referencedBy=[], group='evac', role='marker'),
            dict(actor=PL + 'PointInSpace_2', actorClass='PointInSpace', kind='part', location=[m[0], m[1], 64.0],
                 rotation=[0, 0, 0], archetype=None, tag=None, unitType=None, box=None, referencedBy=[], group='evac',
                 role='point')]
        self.doc = lambda zones, overrides=(): document(list(overrides), (), missions=[dict(record=1)], landingZones=zones)

    def with_level_landing(self):
        s = copy.deepcopy(self.s)
        level = s['streams']['URB_Bar_CNH']
        level['landings'] = [landing_record('PrefabInstance_1', self.home, LEVEL_NAMES)]
        level['missionObjects'] += [dict(actor=a['path'], actorClass=a['actorClass'], kind='soldier', location=a['location'],
                                         rotation=a['rotation'], archetype=None, tag='XComSpawnPoint', unitType=None, box=None,
                                         referencedBy=[], group=None, role=None)
                                    for a in level['landings'][0]['actors'] if a['role'].startswith('soldier')]
        return s

    def test_paired_council_rescue_zone_moves_soldiers_away_from_the_fixed_exit(self):
        s = self.with_level_landing()
        zone = dict(id='m', location=self.at(30, 20, 64.0), direction='east', mission='URB_ResearchOutpost_Rescue')
        doc = self.doc([zone])
        doc['missions'] = []
        level = council_project(s, doc, 'URB_ResearchOutpost_EWI', council_pairs.RESCUE)
        stream = s['streams'][level] = s['streams'].pop('URB_Bar_CNH')
        stream['missionObjects'] = [o for o in stream['missionObjects'] if o.get('group') != 'evac']
        stream['landings'] = [council_pairs.rescue_start(stream['landings'][0])]
        spec, report = compile_project(doc, s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertNotIn('councilLanding', native)
        self.assertEqual(sorted(x['actor'] for x in native['streamMoves'][level]), sorted(LEVEL_NAMES[3:]))

    def test_paired_council_flight_moves_without_changing_the_exalt_intro(self):
        s = self.with_level_landing()
        zone = dict(id='m', location=self.at(30, 20, 64.0), direction='east', mission='URB_ResearchOutpost_Stream')
        doc = self.doc([zone])
        doc['missions'] = []
        level = council_project(s, doc, 'URB_ResearchOutpost_EWI', council_pairs.ASSAULT)
        s['streams'][level] = s['streams'].pop('URB_Bar_CNH')
        spec, report = compile_project(doc, s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertNotIn('levelLandings', native)
        self.assertEqual(native['councilLanding']['new'][0], spawns.place(zone)['frame'][0])
        self.assertIn(level, native['streamMoves'])

    def test_a_levels_landing_moved_by_its_zone_and_the_evac_with_it(self):
        s = self.with_level_landing()
        zone = dict(id='m', location=self.at(30, 20, 64.0), direction='east', mission='URB_Bar_CNH')
        spec, report = compile_project(self.doc([zone]), s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(warned(report, 'landing'), [])
        self.assertNotIn('landingZones', spec)          # no zone of the map's: the map's landings as the map has them
        native = native_split(stream_only(spec))[1]
        moves = {m['actor']: m for m in native['streamMoves']['URB_Bar_CNH']}
        self.assertEqual(sorted(moves), sorted(LEVEL_NAMES + ['PointInSpace_2', 'XComLevelActor_3']))
        at = spawns.place(zone)
        self.assertEqual(moves['XComSpawnPoint_19']['location'], [round(v, 4) for v in at['soldiers'][0][0]])
        self.assertEqual(moves['XComLevelActor_5']['rotation'], [0, spawns.QUARTER, 0])
        # the evac turned about the landing's frame as the frame turns (north to east: a quarter)
        frame = native['levelLandings']['URB_Bar_CNH']['frame']
        self.assertEqual(native['levelLandings']['URB_Bar_CNH']['zone'], 'm')
        marker = next(o for o in s['streams']['URB_Bar_CNH']['missionObjects'] if o['actor'] == PL + 'XComLevelActor_3')
        self.assertEqual(moves['XComLevelActor_3']['location'], spawns.follow(frame, marker['location'], [0, 0, 0])[0])
        self.assertEqual(moves['XComLevelActor_3']['rotation'], [0, spawns.QUARTER, 0])
        self.assertIn('mission-evac', noted(report))
        self.assertNotIn('mission-object', warned(report))
        # the zone over no floor is said by its number, as every zone is (the Skyranger place plan, E3: a zone the
        # mission lands at is one of the numbered zones)
        bare = copy.deepcopy(s)
        bare['tactical']['floorTiles'] = [f for f in bare['tactical']['floorTiles'] if not (25 <= f['tile'][0] <= 35)]
        _, report = compile_project(self.doc([zone]), bare)
        floor = [d for d in report['warnings'] if d['code'] == 'landing-floor']
        self.assertEqual(len(floor), 1)
        self.assertTrue(floor[0]['message'].startswith('landing zone 1:'), floor[0]['message'])
        # a hand move of one of its soldier points gives way to the zone
        hand = dict(target=stream('XComSpawnPoint_19'), location=self.at(2, 2), rotation=[0, 0, 0])
        spec, report = compile_project(self.doc([zone], [hand]), s)
        self.assertIn('landing-mission', noted(report))
        moves = {m['actor']: m for m in native_split(stream_only(spec))[1]['streamMoves']['URB_Bar_CNH']}
        self.assertEqual(moves['XComSpawnPoint_19']['location'], [round(v, 4) for v in at['soldiers'][0][0]])

    def test_a_tick_on_a_zone_of_the_maps_lands_the_level_there(self):
        """The Skyranger place plan, E1 and E5: the level ticked on the zone that holds the map's landing 1 builds the same
        level landing as a zone of its own on that spot did (its moves and levelLandings), and the zone stays the map's
        (its line, its Plain EW mark). A zone saved before (`mission` one level's name) reads as that tick alone."""
        s = self.with_level_landing()
        where = dict(location=self.at(30, 20, 64.0), direction='east')
        alone = dict(id='m', mission='URB_Bar_CNH', **where)
        shared = dict(id='z', ew=True, mission=['URB_Bar_CNH'], **where)
        spec_alone, report = compile_project(self.doc([dict(id='z', ew=True, **where), alone]), s)
        self.assertTrue(report['ok'], report['errors'])
        spec_shared, report = compile_project(self.doc([shared]), s)
        self.assertTrue(report['ok'], report['errors'])
        a, b = native_split(stream_only(spec_alone))[1], native_split(stream_only(spec_shared))[1]
        # (each move names its zone)
        same = lambda moves, zone: {k: [dict(m, landing=zone) if 'landing' in m else m for m in v] for k, v in moves.items()}  # noqa: E731
        self.assertEqual(same(b['streamMoves'], 'm'), a['streamMoves'])
        self.assertEqual(b['levelLandings'], {'URB_Bar_CNH': dict(a['levelLandings']['URB_Bar_CNH'], zone='z')})
        # the zone is the map's too: its line is written and it holds the map's landing 1
        self.assertEqual([z['id'] for z in spec_shared['landingZones']['zones']], ['z'])
        self.assertEqual(spec_shared['landingZones']['own'], [0])
        self.assertEqual(spec_shared['landingZones']['zones'][0]['mission'], ['URB_Bar_CNH'])
        # the old zone of its own reads as a zone with no line and no Plain EW mark: not a zone of the map's
        self.assertEqual([z['id'] for z in spec_alone['landingZones']['zones']], ['z', 'm'])
        old = dict(spec_alone['landingZones']['zones'][1])
        self.assertEqual([round(v, 3) for v in old.pop('location')], [round(v, 3) for v in where['location']])
        self.assertEqual(old, dict(id='m', mission=['URB_Bar_CNH'], lwr=False, kind='normal', direction='east'))
        self.assertNotIn('landing-unused', warned(report))
        # a level ticked on two zones lands at the first; the second's tick is left out, the zone kept
        _, report = compile_project(self.doc([shared, dict(alone, id='m2', mission=['URB_Bar_CNH'])]), s)
        self.assertEqual(codes(report), ['landing-mission'])
        self.assertIn('as an earlier zone does', report['leftOut'][0]['message'])

    def test_a_levels_landing_left_where_it_stands(self):
        s = self.with_level_landing()
        home = dict(id='m', mission='URB_Bar_CNH', **self.home)
        spec, report = compile_project(self.doc([home]), s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertNotIn('streamMoves', native)
        self.assertEqual(native['levelLandings'], {'URB_Bar_CNH': dict(zone='m', frame=None)})
        # with zones of the map's only, the level's landing is noted as the one this mission lands at (G9's other half)
        mine = dict(id='z', ew=True, **spawns.zone_of_frame(s['landings'][0]['actors'][0]['location'], spawns.yaw_of('south')))
        spec, report = compile_project(self.doc([mine]), s)
        self.assertIn('landing-exalt', noted(report))
        self.assertNotIn('landing-exalt', warned(report))
        self.assertEqual(native_split(stream_only(spec))[1]['levelLandings'], {'URB_Bar_CNH': dict(zone=None, frame=None)})

    def test_rope_intro_notes_a_shared_mission_landing(self):
        scene = self.with_level_landing()
        scene['exporterVersion'] = 54
        doc = document(missions=[dict(record=0), dict(record=1)], skyranger=dict(rope=True))
        spec, report = compile_project(doc, scene)
        self.assertTrue(report['ok'], report['errors'])
        note, = [n for n in report['notes'] if n['code'] == 'rope-mission-landing']
        self.assertEqual(note['streams'], ['URB_Bar_CNH'])
        self.assertIn('URB_Bar_CNH', native_split(stream_only(spec))[1]['levelLandings'])

    def test_rope_intro_protects_exalt_on_exports_before_level_landings(self):
        self.s['exporterVersion'] = 52
        doc = document(missions=[dict(record=0), dict(record=1)], skyranger=dict(rope=True))
        spec, report = compile_project(doc, self.s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertIn('rope-mission-landing', noted(report))
        self.assertTrue(native_split(spec)[1]['skyranger']['keepFastRope'])
        doc['missions'] = [dict(record=0)]
        spec, report = compile_project(doc, self.s)
        self.assertNotIn('keepFastRope', native_split(spec)[1]['skyranger'])

    def test_zones_for_no_levels_landing_left_out(self):
        s = self.with_level_landing()
        zone = dict(id='m', location=self.at(30, 20, 64.0), direction='east', mission='URB_Bar_CNH')
        for zones in ([dict(zone, mission='URB_Nowhere')], [zone, dict(zone, id='m2')]):
            _, report = compile_project(self.doc(zones), s)
            self.assertEqual(codes(report), ['landing-mission'], zones)
        # a level that brings no landing (the plain scene's)
        _, report = compile_project(self.doc([zone]), self.s)
        self.assertEqual(codes(report), ['landing-mission'])

    def test_a_mission_with_no_landing_of_its_own_and_none_held(self):
        # G9: a data recovery on a map whose level brings no landing, and no zone holds the map's landing
        own = dict(spawns.zone_of_frame(self.s['landings'][0]['actors'][0]['location'], spawns.yaw_of('south')), id='z')
        _, report = compile_project(self.doc([dict(own, missionType='eMission_Abduction')]), self.s)
        g9 = next(d for d in report['warnings'] if d['code'] == 'landing-exalt')
        self.assertIn("Long War's lines are not used", g9['message'])
        _, report = compile_project(self.doc([dict(own, ew=True)]), self.s)
        self.assertNotIn('landing-exalt', warned(report))
        # the zone marked Plain EW moved: the evac follows the map's landing it holds
        moved = dict(own, ew=True, location=self.at(12, 30, 64.0), direction='west')
        spec, report = compile_project(self.doc([moved]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        moves = {m['actor']: m for m in native_split(stream_only(spec))[1]['streamMoves']['URB_Bar_CNH']}
        self.assertEqual(sorted(moves), ['PointInSpace_2', 'XComLevelActor_3'])
        self.assertNotIn('levelLandings', native_split(stream_only(spec))[1])



class AddedExalt(unittest.TestCase, MissionScenes):
    """Part E: a data recovery added to a map from Police Station's level (its donor), placed as the export carries it."""
    def setUp(self):
        self.s, self.at = self.mission_scene()
        self.s['landings'] = [landing_record('PrefabInstance_14', dict(location=self.at(5, 30, 64.0), direction='south'), MAP_NAMES)]
        far = lambda x, y, z=40.0: [x, y, z]  # noqa: E731  (Police Station's places: off this map's grid)
        obj = lambda actor, cls, kind, where, **more: dict(dict(  # noqa: E731
            actor=PL + actor, actorClass=cls, kind=kind, location=where, rotation=[0, 0, 0], archetype=None, tag=None,
            unitType=None, box=None, referencedBy=[], group=None, role=None), **more)
        home = dict(location=far(-30000, -30000, 64.0), direction='north')
        self.landing = landing_record('PrefabInstance_1', home, LEVEL_NAMES)
        area = lambda n, x, seq: obj('XComCapturePointVolume_%d' % n, 'XComCapturePointVolume', 'capturePoint', far(x, -28000, 0.0),  # noqa: E731
                                     group='capture:XComCapturePointVolume_%d' % n, role='volume',
                                     box=dict(min=[x - 300, -28300, 0], max=[x + 300, -27700, 256]),
                                     values=dict(sequence=dict(value=seq, **{'from': 'saved'})))
        group = lambda points: dict(points=[PL + p for p in points], origins=[], units=3, method='dropIn', dropHeight=768)  # noqa: E731
        self.s['donors'] = {'CaptureAndHold': dict(
            stream='URB_PoliceStation_CNH', package='URB_PoliceStation_CNH.upk', rebuildSpheres=[],
            waveSets=[dict(system='XComWaveSystem_0', set=1, event=None, disable='TransmitterCaptured', points=2,
                           waves=[dict(turn=2, groups=[group(['XComSpawnPoint_Alien_3', 'XComSpawnPoint_Alien_4'])])]),
                      dict(system='XComWaveSystem_0', set=2, event='TransmitterCaptured', disable='DataRelayCaptured', points=1,
                           waves=[dict(turn=0, groups=[group(['XComSpawnPoint_Alien_4'])])])],
            landings=[self.landing], missionObjects=[
                obj('XComSpawnPoint_7', 'XComSpawnPoint', 'operative', far(-29000, -29000), unitType=10),
                obj('XComRadarArrayActor_0', 'XComRadarArrayActor', 'radar', far(-29500, -29000)),
                obj('XComSpawnPoint_Alien_3', 'XComSpawnPoint_Alien', 'dropIn', far(-29000, -29500)),
                obj('XComSpawnPoint_Alien_4', 'XComSpawnPoint_Alien', 'dropIn', far(-29100, -29500)),
                area(1, -29000, 1), area(0, -27000, 0),
                obj('XComRebuildWorldDataVolume_1', 'XComRebuildWorldDataVolume', 'rebuild', far(-29000, -29000))])}
        self.doc = lambda zones=None, missions=None, overrides=(), added=(): document(
            list(overrides), list(added), missions=missions or [dict(record=0), dict(kind='CaptureAndHold')],
            **({'landingZones': zones} if zones is not None else {}))
        self.zone = dict(id='m', location=self.at(30, 20, 64.0), direction='east', mission='URB_PoliceStation_CNH')
        police = lambda actor: stream(actor, 'URB_PoliceStation_CNH')  # noqa: E731
        self.police = police
        c, d = self.at(10, 10, 0.0), self.at(20, 10, 0.0)
        # every part placed: both hold areas sized where they belong, the operative's start moved, a point added to
        # each stage
        self.placed = [dict(target=police('XComCapturePointVolume_0'), box=[c[0] - 336, c[1] - 288, 0, c[0] + 336, c[1] + 288, 256]),
                       dict(target=police('XComCapturePointVolume_1'), box=[d[0] - 192, d[1] - 288, 0, d[0] + 192, d[1] + 288, 256]),
                       dict(target=police('XComSpawnPoint_7'), location=self.at(12, 14), rotation=[0, 0, 0])]
        self.points = [dict(id='p%d' % n, actor=PL + 'XComSpawnPoint_Alien_3_copy%d' % n, kind='dropIn',
                            **{'from': police('XComSpawnPoint_Alien_3')}, location=self.at(25 + n, 25, 40.0), rotation=[0, 0, 0],
                            stage=dict(system='XComWaveSystem_0', set=n)) for n in (1, 2)]

    def test_low_friends_keeps_the_evac_frame_when_the_story_removes_the_starts(self):
        # The frame alone survives the stock stream's removal. The added level needs it gone too.
        landing = self.s['landings'][0]
        landing['group'] = 'deleteme'
        for actor in landing['actors']:
            actor['tag'] = 'None' if actor['role'] == 'frame' else 'deleteme'
        frame = PL + MAP_NAMES[0]
        doc = self.doc([self.zone], overrides=self.placed, added=self.points)
        for schema in (1, 26):
            with self.subTest(schema=schema):
                spec, report = compile_project(dict(doc, schemaVersion=schema), self.s)
                self.assertTrue(report['ok'], report['errors'])
                native = native_split(stream_only(spec))[1]
                tag = 'deleteme_MapWorkshopLanding'
                self.assertEqual(native['retag']['tags'], {frame: tag})
                self.assertEqual(native['streamRemoves'], {'URB_PoliceStation_CNH': [tag]})
                policy = 'keep' if schema == 1 else 'cleanup'
                self.assertEqual(native['retag'][policy]['skip'], sorted(PL + n for n in MAP_NAMES))

    def test_a_grounded_ship_can_have_different_removal_tags_from_the_soldiers(self):
        landing = self.s['landings'][0]
        ship, dust = PL + 'XComLevelActor_99', PL + 'Emitter_8'
        landing['skyranger'] = dict(prefab='PrefabInstance_16', actors=[
            dict(role='mesh', path=ship, tag='XComLevelActor', location=self.at(5, 33), rotation=[0, 0, 0]),
            dict(role='dust', path=dust, tag='Emitter', location=self.at(5, 33), rotation=[0, 0, 0])])
        for group in ('deleteme', 'EXT_deleteme'):
            with self.subTest(group=group):
                landing['group'] = group
                for actor in landing['actors']:
                    actor['tag'] = group.upper()
                landing['skyranger']['actors'][0]['tag'] = group
                spec, report = compile_project(self.doc([self.zone], overrides=self.placed, added=self.points), self.s)
                self.assertTrue(report['ok'], report['errors'])
                native = native_split(stream_only(spec))[1]
                tag = group + '_MapWorkshopLanding'
                self.assertEqual(native['retag']['tags'], {dust: tag})
                expected = [tag] if group == 'deleteme' else [group, tag]
                self.assertEqual(native['streamRemoves'], {'URB_PoliceStation_CNH': expected})

    def test_pier_rescue_keeps_the_skyranger_that_the_added_level_removes(self):
        doc = self.doc([self.zone], overrides=self.placed, added=self.points)
        level = council_project(self.s, doc, 'URB_PierA_Asian', council_pairs.RESCUE)
        ship = PL + 'XComLevelActor_99'
        self.s['landings'][0]['skyranger'] = dict(prefab='PrefabInstance_16',
                                                   actors=[dict(role='mesh', path=ship, tag='XComLevelActor',
                                                                location=self.at(5, 33), rotation=[0, 0, 0])])
        spec, report = compile_project(doc, self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertEqual(native['streamRemoves'][level], [LANDING])
        sky_tag = native['retag']['tags'][ship]
        self.assertNotEqual(sky_tag, LANDING)
        self.assertEqual(native['streamRemoves']['URB_PoliceStation_CNH'], sorted([LANDING, sky_tag]))

    def test_truck_stop_assault_and_an_added_landing(self):
        doc = self.doc([self.zone], overrides=self.placed, added=self.points)
        council_project(self.s, doc, 'URB_TruckStop_EWI', council_pairs.ASSAULT)
        pod = PL + 'XComAlienPod_Abduction_0'
        self.s['spawns'] = [dict(actor=pod, actorClass='XComAlienPod_Abduction', kind='pod', tag='deleteme',
                                 location=self.at(10, 4), rotation=[0, 0, 0], values={})]
        self.s['landings'][0]['group'] = 'deleteme'
        for a in self.s['landings'][0]['actors']:
            a['tag'] = 'deleteme'
        spec, report = compile_project(doc, self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertIn(pod, native['retag']['keep']['skip'])
        self.assertEqual(native['streamRemoves'], {'URB_PoliceStation_CNH': ['deleteme_MapWorkshopLanding']})

    def test_a_data_recovery_added_with_nothing_placed(self):
        # the EXALT stages plan, D3: the Build refuses, naming each part short of the minimum (and no warnings of
        # donor parts standing where Police Station has them: none is used there)
        spec, report = compile_project(self.doc(), self.s)
        self.assertFalse(report['ok'])
        self.assertIsNone(spec)
        self.assertEqual(sorted(e['part'] for e in report['errors'] if e['code'] == 'mission-exalt-needs'),
                         ['hold:1', 'hold:2', 'landing', 'operative', 'stage:XComWaveSystem_0:1', 'stage:XComWaveSystem_0:2'])
        self.assertEqual(codes(report), ['mission-exalt-needs'] * 6)
        self.assertEqual(warned(report, 'mission-donor'), [])
        hold2 = next(e for e in report['errors'] if e['part'] == 'hold:2')
        self.assertIn('hold area 2 is not placed', hold2['message'])        # (the second by its sequence: XComCapturePointVolume_1)
        self.assertEqual(hold2['missionKind'], 'CaptureAndHold')

    def test_a_mission_taken_off_the_list_leaves_its_parts_out(self):
        # its placed parts, added points and landing are kept in the project and left out of the Build, which builds
        # the rest (unticked in the Missions window, it comes back with them when ticked again)
        spec, report = compile_project(self.doc([self.zone], missions=[dict(record=0)], overrides=self.placed, added=self.points), self.s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertIn('stream-donor', {r['code'] for r in report['leftOut']})
        native = native_split(stream_only(spec))[1]
        for lane in ('streamAdds', 'streamMoves', 'streamWaves', 'streamHides'):
            self.assertNotIn('URB_PoliceStation_CNH', native.get(lane) or {}, lane)

    def test_exalt_cleanup_keeps_the_landing_separate(self):
        doc = self.doc([self.zone], overrides=self.placed, added=self.points)
        doc['schemaVersion'] = 20
        for choice in (None, dict(mode='keep'), dict(mode='game', actors={PL + 'Emitter_98': 'keep'})):
            spec, report = compile_project(dict(doc, exaltCleanup=choice), self.s)
            self.assertTrue(report['ok'], report['errors'])
            native = native_split(stream_only(spec))[1]
            retag = native['retag']
            self.assertNotIn('keep', retag)
            self.assertEqual(retag['actors'], sorted(PL + n for n in MAP_NAMES))
            self.assertEqual(set(retag['tags'].values()), {LANDING})
            self.assertEqual(retag['cleanup'], dict(choice or dict(mode='game'), skip=retag['actors'],
                                                     tags=['FogPod', 'deleteme']))
            self.assertNotIn('mission-donor-kept', noted(report))
        invalid = dict(doc, exaltCleanup=dict(mode='game', actors={'not-an-actor': 'remove'}))
        spec, report = compile_project(invalid, self.s)
        self.assertIsNone(spec)
        self.assertIn('exalt-cleanup', [e['code'] for e in report['errors']])

    def test_a_data_recovery_added_and_placed(self):
        spec, report = compile_project(self.doc([self.zone], overrides=self.placed, added=self.points), self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        # what is not placed goes out of its copy: the array and both of the donor's points; the rebuild volume too
        self.assertEqual(native['streamHides']['URB_PoliceStation_CNH'], ['XComRadarArrayActor_0', 'XComRebuildWorldDataVolume_1',
                                                                         'XComSpawnPoint_Alien_3', 'XComSpawnPoint_Alien_4'])
        self.assertIn('mission-exalt-unplaced', noted(report))
        # every stage written anew with the points added to it
        self.assertEqual(native['streamWaves'], {'URB_PoliceStation_CNH': [
            dict(system='XComWaveSystem_0', set=1, points=['XComSpawnPoint_Alien_3_copy1']),
            dict(system='XComWaveSystem_0', set=2, points=['XComSpawnPoint_Alien_3_copy2'])]})
        self.assertEqual([a['name'] for a in native['streamAdds']['URB_PoliceStation_CNH']],
                         ['XComSpawnPoint_Alien_3_copy1', 'XComSpawnPoint_Alien_3_copy2'])
        # the map's landing tagged for the donor's level to remove, a tag of the editor's own which the donor's copy
        # removes as it loads (KB-72), so the donor's plays there and the map's in every other mission; and the map's
        # other actors that level would remove kept (F-343), its landing left to it
        self.assertEqual(native['retag'], dict(actors=sorted(PL + n for n in MAP_NAMES),
                                               tags={PL + n: LANDING for n in MAP_NAMES},
                                               keep=dict(tags=['deleteme', 'FogPod'], tag='MapWorkshopKept',
                                                         skip=sorted(PL + n for n in MAP_NAMES))))
        self.assertEqual(native['streamRemoves'], {'URB_PoliceStation_CNH': [LANDING]})
        self.assertIn('mission-donor-landing', noted(report))
        self.assertIn('mission-donor-kept', noted(report))
        self.assertNotIn('levelLandings', native)        # (a donor's landing never moves the map's fast-rope place)
        # a donor point placed serves its own stages (XComSpawnPoint_Alien_4: both), beside those added
        moved = dict(target=self.police('XComSpawnPoint_Alien_4'), location=self.at(30, 25, 40.0), rotation=[0, 0, 0])
        spec, report = compile_project(self.doc([self.zone], overrides=self.placed + [moved], added=self.points[:1]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertEqual(native['streamWaves']['URB_PoliceStation_CNH'], [
            dict(system='XComWaveSystem_0', set=1, points=['XComSpawnPoint_Alien_4', 'XComSpawnPoint_Alien_3_copy1']),
            dict(system='XComWaveSystem_0', set=2, points=['XComSpawnPoint_Alien_4'])])
        self.assertNotIn('XComSpawnPoint_Alien_4', native['streamHides']['URB_PoliceStation_CNH'])
        # the kept data recovery's level brings no landing: it keeps the map's, which only the added kind's level
        # removes (before KB-72's fix a warning said it would have none)
        spec, report = compile_project(self.doc([self.zone], missions=[dict(record=1), dict(kind='CaptureAndHold')],
                                                overrides=self.placed, added=self.points), self.s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertNotIn('mission-donor-landing', warned(report))
        self.assertEqual(list(native_split(stream_only(spec))[1]['streamRemoves']), ['URB_PoliceStation_CNH'])

    def test_an_export_with_no_donor_for_the_kind(self):
        # an export before 55 has the bomb's donor alone: the kind can't be placed, and the map wants exporting anew
        s = copy.deepcopy(self.s)
        s['donors'] = {}
        _, report = compile_project(self.doc(), s)
        self.assertEqual(codes(report), ['export-version'])

    def test_the_donors_landing_placed_as_a_zone(self):
        zone = self.zone
        spec, report = compile_project(self.doc([zone], overrides=self.placed, added=self.points), self.s)
        self.assertTrue(report['ok'], report['errors'])
        moves = {m['actor']: m for m in native_split(stream_only(spec))[1]['streamMoves']['URB_PoliceStation_CNH']}
        self.assertEqual(sorted(moves), sorted(LEVEL_NAMES + ['XComCapturePointVolume_0', 'XComCapturePointVolume_1', 'XComSpawnPoint_7']))
        self.assertEqual(moves['XComSpawnPoint_19']['location'], [round(v, 4) for v in spawns.place(zone)['soldiers'][0][0]])
        self.assertEqual(warned(report, 'landing'), [])
        # the intro flies to the map's landing by tile (5, 30), some 27 tiles off: noted; the landing put by it, not
        self.assertGreater(next(d for d in report['notes'] if d['code'] == 'landing-exalt-intro')['tiles'], 20)
        near = dict(zone, location=self.at(7, 27, 64.0))
        _, report = compile_project(self.doc([near], overrides=self.placed, added=self.points), self.s)
        self.assertNotIn('landing-exalt-intro', noted(report))
        # with the Skyranger set by hand the intro lands there: measured from it, by the far zone not noted, by the
        # near one noted (EXP-130: stage 1's flight lands at the Skyranger)
        for where, put, far in ((zone, self.at(31, 21, 0.0), False), (near, self.at(31, 21, 0.0), True)):
            doc = self.doc([where], overrides=self.placed, added=self.points)
            doc['skyranger'] = dict(location=put, yaw=0)
            _, report = compile_project(doc, self.s)
            n = next((d for d in report['notes'] if d['code'] == 'landing-exalt-intro'), None)
            self.assertEqual(n is not None, far, where)
            if n:
                self.assertIn("lands at the Skyranger, 2", n['message'])
        # a zone where the donor's landing stands (nothing moved) is measured from its own place too (the Codex review)
        home = dict(zone, location=list(self.landing['actors'][0]['location'][:2]) + [64.0], direction='north')
        doc = self.doc([home], overrides=self.placed, added=self.points)
        doc['skyranger'] = dict(location=self.at(31, 21, 0.0), yaw=0)
        _, report = compile_project(doc, self.s)
        self.assertIn('landing-exalt-intro', noted(report))


VAPOUR = 'FX_AlienEnvironment_B.P_Alien_Vapor_Constant'


def emitter(name, at, template=VAPOUR, **extra):
    """An effect of the export (28 on) as the effects family reads one."""
    return dict(dict(kind='effect', id='effect:' + name, actor=PL + name, actorClass='Emitter', sourcePackage='URB_Bar',
                     layer='base', stream=None, location=[float(v) for v in at], rotation=[0, 0, 0], listed=True,
                     referencedBy=[], attachedTo=None, landingRole=None, carriedBy=None, floors=[], startsOn=True,
                     template=template, can=dict(move=True, copy=True, delete=True, values=False), why={}), **extra)


class LandingTag(unittest.TestCase):
    """KB-72: the tag a map's own landing gets where an EXALT kind is added (stream_edits.landing_tag)."""

    def test_a_tag_of_the_editors_own_by_the_landings_group(self):
        import stream_edits
        self.assertEqual(stream_edits.landing_tag('Group1'), 'Group1_MapWorkshopLanding')
        # (points that save no tag: the game keys them by their class's name)
        self.assertEqual(stream_edits.landing_tag(None), 'XComSpawnPoint_MapWorkshopLanding')
        # (a landing the map tags so that the game's levels remove it: they remove it as they did, KB-72)
        self.assertEqual(stream_edits.landing_tag('DeleteMe'), 'deleteme')
        self.assertEqual(stream_edits.landing_tag('EXT_deleteme'), 'EXT_deleteme')

    def test_the_game_numbers_the_landings_as_before(self):
        # F-96: the groups are the soldier points' tags sorted as text (whether the sort folds case is not read), beside
        # those a mission level brings (every level that brings a landing tags it Group0 or XComSpawnPoint); the
        # install's maps tag theirs Group0 to Group2, XComSpawnPoint, Prefab1, EXT_deleteme, nodeleteme or none
        import stream_edits
        tag = stream_edits.landing_tag
        maps = ['Group0', 'Group1', 'Group2', 'XComSpawnPoint', 'Prefab1', 'EXT_deleteme', 'nodeleteme']
        for fold in (str, str.lower):
            for a in maps:
                for b in maps:
                    self.assertEqual(fold(a) < fold(b), fold(tag(a)) < fold(tag(b)), (a, b))
                # (beside a landing a mission level brings, or one of the map's the game's levels remove)
                for level in ('Group0', 'XComSpawnPoint', 'deleteme'):
                    if a != level:
                        self.assertEqual(fold(a) < fold(level), fold(tag(a)) < fold(level), (a, level))


class CleanupNote(unittest.TestCase, MissionScenes):
    """The note (mission-cleanup) a Build whose EXALT cleanup changes tags gets: its EXALT missions take the alien vapour
    by a fog pod with it (Game rules, the default for a project of schema 20 on a map with its own EXALT records), the
    dressing stands (Keep dressing), and the project's own choices; counted as the Build decides
    (exalt_choices.choices) over the pods and vapour as the project leaves them."""
    def setUp(self):
        self.s, self.at = self.mission_scene()
        self.s['exporterVersion'] = 59
        self.pod = self.at(20, 5, 0.0)
        near = lambda dx, dz=0.0: [self.pod[0] + dx, self.pod[1], self.pod[2] + dz]  # noqa: E731
        self.s['objects'] = self.s['objects'] + [part('XComLevelActor_70', at=self.pod, tag='FogPod')]
        self.s['effects'] = [
            emitter('Emitter_71', near(100)),
            emitter('Emitter_72', near(192), template=VAPOUR + '_Unlit'),       # at the reach: follows
            emitter('Emitter_73', near(193)),                                    # past it: stays
            emitter('Emitter_74', near(50), tag='FogPod'),                       # the game takes it already
            emitter('Emitter_75', near(60), template='FX_Steam.Steam_Small'),   # no vapour
            emitter('Emitter_76', near(0, 40), carriedBy=PL + 'XComLevelActor_70')]
        self.doc = lambda overrides=(), added=(), missions=None, **more: document(
            list(overrides), list(added), missions=missions or [dict(record=0), dict(record=1)], schemaVersion=20, **more)

    def note(self, doc):
        spec, report = compile_project(doc, self.s)
        self.assertTrue(report['ok'], report['errors'])
        found = [d for d in report['notes'] if d['code'] == 'mission-cleanup']
        self.assertLessEqual(len(found), 1)
        return found[0] if found else None

    def test_an_untouched_project_says_its_vapour_follows_the_pods(self):
        n = self.note(self.doc())
        self.assertEqual((n['mode'], n['vapour'], n['kept'], n['removed']), ('game', 3, 0, 0))
        self.assertIn('EXALT cleanup (Game rules): 3 alien vapour effects within two tiles of a fog pod are tagged '
                      'FogPod, so they go with their pods in the EXALT missions', n['message'])
        self.assertIn('set In EXALT missions to Keep on it in the Effects view', n['message'])
        self.assertIn('choose Keep dressing in the EXALT view', n['message'])
        # a variant with no EXALT mission has no cleanup, and no note
        self.assertIsNone(self.note(self.doc(missions=[dict(record=0)])))

    def test_choices_and_keep_dressing(self):
        n = self.note(self.doc(exaltCleanup=dict(mode='game', actors={PL + 'Emitter_71': 'keep'})))
        self.assertEqual((n['vapour'], n['kept'], n['removed']), (2, 1, 0))
        self.assertIn('2 alien vapour effects', n['message'])
        self.assertIn("the project's own choices keep 1", n['message'])
        self.assertNotIn('remove 0', n['message'])
        # the pod kept: its vapour stays with it, and only the choice is said
        n = self.note(self.doc(exaltCleanup=dict(mode='game', actors={PL + 'XComLevelActor_70': 'keep'})))
        self.assertEqual((n['vapour'], n['kept']), (0, 1))
        self.assertNotIn('vapour', n['message'])
        n = self.note(self.doc(exaltCleanup=dict(mode='keep')))
        self.assertEqual((n['mode'], n['vapour']), ('keep', 0))
        self.assertIn('EXALT cleanup (Keep dressing): the fog pods, bodies, webbing and stains', n['message'])
        n = self.note(self.doc(exaltCleanup=dict(mode='keep', actors={PL + 'XComLevelActor_70': 'remove'})))
        self.assertEqual((n['vapour'], n['removed']), (3, 1))
        self.assertIn('within two tiles of a fog pod set to Remove are tagged FogPod', n['message'])
        self.assertNotIn('choose Keep dressing', n['message'])

    def test_choices_that_name_nothing_placed(self):
        # an actor of another export, a copy the project no longer has, the pod it deletes: the Build passes over them,
        # and the note says so apart from the choices that work
        stale = {PL + 'XComLevelActor_99': 'keep', PL + 'XComLevelActor_70_copy4': 'remove', PL + 'XComLevelActor_70': 'keep',
                 PL + 'Emitter_73': 'remove'}
        n = self.note(self.doc([dict(target=target('XComLevelActor_70'), deleted=True)],
                               exaltCleanup=dict(mode='game', actors=stale)))
        self.assertEqual((n['vapour'], n['kept'], n['removed'], n['idle']), (0, 0, 1, 3))
        self.assertIn("the project's own choices remove 1; 3 choices name no piece or effect the variant places "
                      '(XComLevelActor_70, XComLevelActor_70_copy4, XComLevelActor_99), so they change nothing', n['message'])
        n = self.note(self.doc(exaltCleanup=dict(mode='game', actors={PL + 'XComLevelActor_99': 'keep'})))
        self.assertEqual((n['kept'], n['idle']), (0, 1))
        self.assertIn('1 choice names no piece or effect the variant places (XComLevelActor_99), so it changes nothing',
                      n['message'])

    def test_the_pod_and_vapour_as_the_project_leaves_them(self):
        pod = target('XComLevelActor_70')
        # the pod deleted: its carried vapour goes with it, and no vapour is by a pod
        self.assertIsNone(self.note(self.doc([dict(target=pod, deleted=True)])))
        # moved ten tiles: only the vapour it carries follows it; a copy of Emitter_73 put by it follows too
        there = [self.pod[0] + 960, self.pod[1], self.pod[2]]
        mist = dict(id='m1', actor=PL + 'Emitter_73_copy1', kind='effect', **{'from': target('Emitter_73')},
                    location=[there[0] + 96, there[1], there[2]], rotation=[0, 0, 0])
        n = self.note(self.doc([dict(target=pod, location=there, rotation=[0, 0, 0])], [mist], nextSerial=2))
        self.assertEqual(n['vapour'], 2)
        # copied twenty tiles off: the copy is a pod, and the vapour it carries is copied with it
        copy = dict(add('XComLevelActor_70', 1, [self.pod[0] + 1920, self.pod[1], self.pod[2]]))
        self.assertEqual(self.note(self.doc(added=[copy])).get('vapour'), 4)
        # an effect of its own moved out of reach, another deleted
        moved = dict(target=target('Emitter_71'), location=[self.pod[0] + 500, self.pod[1], self.pod[2]], rotation=[0, 0, 0])
        self.assertEqual(self.note(self.doc([moved, dict(target=target('Emitter_72'), deleted=True)]))['vapour'], 1)
        # the map's effects cleared: the vapour goes with them, the carried one too (its pod stays where it is)
        self.assertIsNone(self.note(self.doc(cleared=dict(effects={}))))


if __name__ == '__main__':
    unittest.main()
