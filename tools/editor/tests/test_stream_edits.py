"""The stream family (stream_edits.py, the EXALT missions plan, Parts C and F) on the compiler's mission scene: a hold
area's box and values, an array's number, an array deleted below what a covert extraction needs, an array added, and
the hold area's checks reading its box as the project leaves it."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from compiler import compile_project, native_split, stream_only  # noqa: E402
from editor_fixtures import PL, MissionScenes, codes, document  # noqa: E402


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

    def test_a_hold_areas_values(self):
        rec = dict(target=stream('XComCapturePointVolume_0'), values=dict(turnsToCapture=4, sequence=1))
        spec, report = compile_project(self.doc([rec]), self.s)
        self.assertTrue(report['ok'], report['errors'])
        native = native_split(stream_only(spec))[1]
        self.assertEqual(native['streamValues'], {'URB_Bar_CNH': [dict(actor='XComCapturePointVolume_0',
                                                                      values=dict(sequence=1, turnsToCapture=4))]})
        self.assertNotIn('streamMoves', native)     # values alone move nothing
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
        # three of the four deleted: one left, and a covert extraction switches none on below two (A-R3)
        gone = [dict(target=stream('XComRadarArrayActor_%d' % n), deleted=True) for n in (1, 2, 3)]
        _, report = compile_project(self.doc(gone), s)
        self.assertEqual(warned(report, 'mission-arrays'), ['mission-arrays'])
        _, report = compile_project(self.doc(gone[:2]), s)
        self.assertEqual(warned(report, 'mission-arrays'), [])
        # an evac trigger volume follows the landing: never sized by hand
        t = self.at(40, 5, 0.0)
        _, report = compile_project(self.doc([dict(target=stream('TriggerVolume_0'), box=[t[0] - 9, t[1] - 9, 0, t[0] + 9, t[1] + 9, 9])]), s)
        self.assertEqual(codes(report), ['stream-evac'])

    def test_an_array_added(self):
        s = covert(self.s, self.at)
        gone = [dict(target=stream('XComRadarArrayActor_%d' % n), deleted=True) for n in (1, 2, 3)]

        add = {'id': 'a1', 'actor': PL + 'XComRadarArrayActor_1_copy1', 'kind': 'radar', 'from': stream('XComRadarArrayActor_1'),
               'location': self.at(12, 12, -32.0), 'rotation': [0, 16384, 0], 'values': {'array': 3}}
        spec, report = compile_project(self.doc(gone, [add]), s)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(warned(report, 'mission-arrays'), [])        # the copy is the second array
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


if __name__ == '__main__':
    unittest.main()
