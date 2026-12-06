"""The map's one Skyranger in the compiler (skyranger_edits.py; the Skyranger place plan, stage 1: S1, S2, S5 to S7,
S9, S10; stage 2: F1 to F3): the lane it hands the Build and the report, on the compiler tests' cleared Bar with two
landings."""
from pathlib import Path
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from compiler import compile_project  # noqa: E402
from editor_fixtures import PL, add, document, noted, refused, warned  # noqa: E402
from test_compiler import FRAME, ZONE, clear_scene, part  # noqa: E402

import skyranger_edits  # noqa: E402


def two_landings():
    """The cleared Bar with the Farm's two landings (export 22's records): Group0's frame where Bar has it, its
    Skyranger 1,290 south of it, and Group1's to the west; the intro's places for both groups."""
    s = clear_scene()

    def landing(prefab, group, frame, sky, at):
        return dict(prefab=prefab, group=group,
                    actors=[dict(role='frame', path=PL + frame, actorClass='XComLevelActor', savesRotation=True,
                                 location=[at[0], at[1], 0], rotation=[0, 0, 0])],
                    skyranger=dict(prefab=sky, actors=[dict(role='mesh', path=PL + 'Sky_' + sky, actorClass='XComLevelActor',
                                                            savesRotation=True, location=[at[0], at[1] - 1290, 0],
                                                            rotation=[0, 0, 0])]))
    s['landings'] = [landing('PrefabInstance_0', 'Group0', 'XComLevelActor_60', 'PrefabInstance_11', (720, -1680)),
                     landing('PrefabInstance_2', 'Group1', 'XComLevelActor_70', 'PrefabInstance_10', (-1200, 600))]
    s['objects'] += [part('XComLevelActor_70', at=(-1200, 600, 0), archetype=FRAME)]
    s['intro'] = dict(stream='CIN_DropshipIntros', places=[
        dict(group=1, location=[-1200, -700, 0], rotation=[0, 0, 0], action='SeqAct_SetLocation_2', event='E2', flight='06'),
        dict(group=0, location=[720, -2970, 0], rotation=[0, 0, 0], action='SeqAct_SetLocation_1', event='E1', flight='02')])
    return s


ZONES = [dict(ZONE, ew=True), dict(ZONE, id='z2', location=[-1199, 599, 64], ew=True)]
PLACE = dict(location=[1500, 600, 0], yaw=0)


def lane(spec):
    return compiler.native_split(spec)[1].get('skyranger')


def lane1(spec):
    """The lane without stage 2's chain and end (SkyrangerChain looks at those)."""
    got = lane(spec)
    return got and {k: v for k, v in got.items() if k not in ('chain', 'end')}


class SkyrangerLane(unittest.TestCase):
    def test_hidden_by_default_every_grounded_skyranger_goes(self):
        # S10: a project that says nothing of its Skyranger hides it after the landing: both landings' grounded
        # Skyrangers are taken out, and the intro's end takes its ship away
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10']))
        self.assertEqual({k: v for k, v in report['skyranger'].items() if k != 'chain'},
                         dict(shown=False, flight=None, baseFlight='02', takenOut=['PrefabInstance_11', 'PrefabInstance_10'],
                              place=dict(location=[720.0, -2970.0, 0.0], yaw=0, how='landing')))
        out = next(d for d in report['notes'] if d['code'] == 'skyranger-out')
        self.assertEqual(out['prefabs'], ['PrefabInstance_11', 'PrefabInstance_10'])
        self.assertIn('hidden after the landing', out['message'])
        self.assertEqual(warned(report, 'skyranger'), [])
        # the same with no landing zones at all, and with `shown: false` said
        spec, _ = compile_project(document(), s)
        self.assertEqual(lane1(spec)['takenOut'], ['PrefabInstance_11', 'PrefabInstance_10'])
        spec, _ = compile_project(document(landingZones=ZONES, skyranger=dict(shown=False)), s)
        self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10']))

    def test_kept_landing_1s_stays_and_the_others_go(self):
        # D1: one ship for the map, landing 1's; it is carried with its zone (no place of its own)
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=['PrefabInstance_10'], keep='PrefabInstance_11'))
        self.assertEqual(report['skyranger']['keep'], 'PrefabInstance_11')
        self.assertIn("but landing 1's, which stays", next(d for d in report['notes'] if d['code'] == 'skyranger-out')['message'])
        # a map of one landing: nothing goes, the one kept
        s['landings'] = s['landings'][:1]
        spec, report = compile_project(document(landingZones=ZONES[:1], skyranger=dict(shown=True)), s)
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=[], keep='PrefabInstance_11'))
        self.assertNotIn('skyranger-out', noted(report))

    def test_a_place_set_by_hand_and_a_flight_go_to_the_build(self):
        s = two_landings()
        sky = dict(PLACE, flight='05', shown=True)
        spec, report = compile_project(document(landingZones=ZONES, skyranger=sky), s)
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=['PrefabInstance_10'], keep='PrefabInstance_11',
                                          place=dict(location=[1500, 600, 0], yaw=0), flight='05'))
        self.assertEqual(report['skyranger']['place'], dict(location=[1500, 600, 0], yaw=0, how='hand'))
        self.assertEqual((report['skyranger']['flight'], report['skyranger']['baseFlight']), ('05', '02'))
        # hidden, with a place and a flight: the intro lands there (place_all) and its end takes the ship away
        spec, _ = compile_project(document(landingZones=ZONES, skyranger=dict(PLACE, flight='05')), s)
        self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10'],
                                          place=dict(location=[1500, 600, 0], yaw=0), flight='05'))

    def test_a_record_of_another_shape_is_left_out(self):
        s = two_landings()
        for bad in (dict(location=[1, 2, 3]), dict(flight='09'), dict(shown='yes'), dict(PLACE, zone='z1')):
            with self.subTest(bad=bad):
                spec, report = compile_project(document(landingZones=ZONES, skyranger=bad), s)
                self.assertTrue(report['ok'])
                self.assertIn('skyranger-shape', [d['code'] for d in report['leftOut']])
                self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10']))

    def test_no_grounded_skyranger(self):
        # a map whose landing has none: nothing to take out; the place is the intro's for group 0, moved as landing 1
        s = two_landings()
        for landing in s['landings']:
            landing.pop('skyranger')
        spec, report = compile_project(document(landingZones=ZONES[:1]), s)
        self.assertIsNone(lane(spec))
        self.assertEqual(report['skyranger']['place'], dict(location=[720.0, -2970.0, 0.0], yaw=0, how='flight'))
        # (landing 2's zone: the intro's place for group 0 carried behind it, as landing 1's grounded one would be)
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertEqual([(c['zone'], c['location']) for c in lane(spec)['chain']], [('z2', [-1199.0, -691.0, 0.0])])
        self.assertNotIn('skyranger-out', noted(report))
        # kept on such a map there is none to keep, but the intro's ship stays: the lane says shown
        spec, report = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=[]))
        # and neither a grounded Skyranger nor a flight place: no place, no warning
        s.pop('intro')
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertNotIn('place', report['skyranger'])
        self.assertEqual(warned(report, 'skyranger') + noted(report, 'skyranger'), [])


class SkyrangerChain(unittest.TestCase):
    """Stage 2 (F1 to F3): the zones the intro's flight lands behind, each with the box its squad is told by, its
    flight place (the game's own layout behind it: landing 1's grounded Skyranger carried) and its own flight; the
    Skyranger place at the intro's end while it is kept."""
    # z2's frame (-1199, 599, 0) facing north: landing 1's Skyranger, 1,290 south of its frame, 1,290 south of z2's;
    # its squad's points 192 either side and 192 to 480 ahead, grown by a tile
    Z2 = dict(zone='z2', box=[-1487.0, -911.0, 695.0, 1175.0], location=[-1199.0, -691.0, 0.0], yaw=0)

    def test_every_zone_but_landing_1s_lands_the_flight_behind_it(self):
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(lane(spec)['chain'], [self.Z2])
        self.assertEqual(report['skyranger']['chain'], [self.Z2])
        self.assertNotIn('end', lane(spec))                  # (hidden: the ship leaves with the intro, wherever it landed)
        # a zone's own flight goes with it
        zones = [ZONES[0], dict(ZONES[1], flight='05')]
        spec, _ = compile_project(document(landingZones=zones), s)
        self.assertEqual(lane(spec)['chain'], [dict(self.Z2, flight='05')])
        # one zone: none
        spec, report = compile_project(document(landingZones=ZONES[:1]), s)
        self.assertNotIn('chain', lane(spec))
        self.assertNotIn('chain', report['skyranger'])

    def test_the_zone_of_landing_1_is_left_out_wherever_it_is_in_the_list(self):
        s = two_landings()
        first = dict(ZONE, id='lwr', location=[-1199, 599, 64])           # Long War's line alone, listed first
        spec, report = compile_project(document(landingZones=[first, dict(ZONE, id='z1', ew=True)]), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['lwr'])

    def test_zones_no_squad_lands_at_are_left_out(self):
        s = two_landings()
        nowhere = dict(ZONE, id='z3', location=[2639, 599, 64], lwr=False)
        spec, report = compile_project(document(landingZones=ZONES + [nowhere]), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z2'])
        # (a mission's landing ticked on it: its squad lands there)
        spec, report = compile_project(document(landingZones=ZONES + [dict(nowhere, mission=['DLC1_1_LowFriends'])]), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z2', 'z3'])

    def test_kept_the_ship_ends_at_the_skyranger_place(self):
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertEqual(lane(spec)['end'], dict(location=[720.0, -2970.0, 0.0], yaw=0))
        self.assertEqual(report['skyranger']['end'], dict(location=[720.0, -2970.0, 0.0], yaw=0))
        spec, _ = compile_project(document(landingZones=ZONES, skyranger=dict(PLACE, yaw=16384, shown=True)), s)
        self.assertEqual(lane(spec)['end'], dict(location=[1500, 600, 0], yaw=16384))
        # one zone, kept: the flight lands at the place already, and no end is written
        spec, _ = compile_project(document(landingZones=ZONES[:1], skyranger=dict(shown=True)), s)
        self.assertNotIn('end', lane(spec))

    def test_a_flight_place_in_pieces_is_a_note(self):
        s = two_landings()
        crate = add('XComLevelActor_2', 1, (-1199, -691, 0))
        _, report = compile_project(document(added=[crate], landingZones=ZONES), s)
        blocked = next(d for d in report['notes'] if d['code'] == 'zone-flight-blocked')
        self.assertEqual((blocked['zones'], blocked['pieces']), ([2], ['XComLevelActor_2_copy1']))
        self.assertIn('landing zone 2', blocked['message'])
        self.assertNotIn('zone-flight-blocked', warned(report))


class SkyrangerChecks(unittest.TestCase):
    """S5: warnings for a Skyranger kept on the map (pieces in its box, floor tiles under it), notes for a hidden one,
    and the flight's path through pieces (a note, hidden only)."""

    def test_pieces_in_its_box_and_tiles_under_it(self):
        s = two_landings()
        crate = add('XComLevelActor_2', 1, (1500, 1000, 0))
        spec, report = compile_project(document(added=[crate], landingZones=ZONES, skyranger=dict(PLACE, shown=True)), s)
        self.assertTrue(report['ok'], refused(report))
        blocked = next(d for d in report['warnings'] if d['code'] == 'skyranger-blocked')
        self.assertEqual(blocked['pieces'], ['XComLevelActor_2_copy1'])
        tiles = next(d for d in report['warnings'] if d['code'] == 'skyranger-tiles')
        self.assertGreater(tiles['tiles'], 100)
        self.assertIn("soldiers can't stand there", tiles['message'])
        # hidden: the same two are notes, and neither is a warning
        _, report = compile_project(document(added=[crate], landingZones=ZONES, skyranger=PLACE), s)
        self.assertEqual(warned(report, 'skyranger'), [])
        self.assertEqual(noted(report, 'skyranger-b') + noted(report, 'skyranger-t'), ['skyranger-blocked', 'skyranger-tiles'])
        # a piece clear of its box: no word of it
        clear = add('XComLevelActor_2', 1, (1500, 2400, 0))
        _, report = compile_project(document(added=[clear], landingZones=ZONES, skyranger=dict(PLACE, shown=True)), s)
        self.assertNotIn('skyranger-blocked', warned(report))

    def test_the_flights_path_through_a_piece_is_a_note_while_hidden(self):
        s = two_landings()
        path = [[-3000, 400, 50], [0, 0, 0]]               # in the place's frame: in from the west, a little north
        crate = add('XComLevelActor_2', 1, (-900, 920, 0))  # a fifth of the way in: (-2400, 320, 40) from the place
        with mock.patch.object(skyranger_edits, 'load_flights', return_value={'04': dict(id='04', path=path)}):
            _, report = compile_project(document(added=[crate], landingZones=ZONES, skyranger=dict(PLACE, flight='04')), s)
            flight = next(d for d in report['notes'] if d['code'] == 'skyranger-flight')
            self.assertEqual(flight['pieces'], ['XComLevelActor_2_copy1'])
            self.assertNotIn('skyranger-blocked', noted(report))
            # turned a quarter, the path comes in from the south and misses it
            _, report = compile_project(document(added=[crate], landingZones=ZONES,
                                                 skyranger=dict(PLACE, yaw=16384, flight='04')), s)
            self.assertNotIn('skyranger-flight', noted(report))
            # kept on the map the flight is not looked at (the ship that stays is what is seen)
            _, report = compile_project(document(added=[crate], landingZones=ZONES,
                                                 skyranger=dict(PLACE, flight='04', shown=True)), s)
            self.assertNotIn('skyranger-flight', noted(report) + warned(report))
            # no flight picked: the map's own for group 0 ('02'), which the file lacks here
            _, report = compile_project(document(added=[crate], landingZones=ZONES, skyranger=PLACE), s)
            self.assertNotIn('skyranger-flight', noted(report))

    def test_the_flights_file(self):
        flights = skyranger_edits.load_flights()
        self.assertEqual(sorted(k for k in flights if k.isdigit()), ['01', '02', '03', '04', '05', '06', '07', '08'])
        for f in flights.values():
            self.assertGreaterEqual(len(f['path']), 2, f['id'])
            self.assertTrue(all(len(p) == 3 for p in f['path']), f['id'])
        self.assertEqual(skyranger_edits.load_flights(HERE / 'no-such-file.json'), {})


if __name__ == '__main__':
    unittest.main()
