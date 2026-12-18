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
import spawns  # noqa: E402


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


def landed(every, location=(720.0, -2970.0, 0.0), yaw=0):
    """The lane's `intro` (the Codex review): where the intro's ship lands, landing 1's grounded Skyranger here, and
    whether every group's flight lands there (set by hand or kept) or the first group's alone."""
    return dict(location=list(location), yaw=yaw, every=every)


def lane(spec):
    return compiler.native_split(spec)[1].get('skyranger')


def lane1(spec):
    """The lane without stage 2's chain and end (SkyrangerChain looks at those)."""
    got = lane(spec)
    return got and {k: v for k, v in got.items() if k not in ('chain', 'end')}


class SkyrangerLane(unittest.TestCase):
    def test_rope_uses_first_moved_frame_and_keeps_flight_settings_out_of_spec(self):
        scene = two_landings()
        scene['missions'] = [dict(streams=[])]
        moved = dict(ZONES[0], location=[1000.25, 900, 64], direction='east', flight='04')
        doc = document(landingZones=[moved, ZONES[1]], skyranger=dict(PLACE, flight='06', shown=True, rope=True))
        line = 'Maps=(Name="URB_Bar", StreamingMaps[0]=(MapName="CIN_DropshipIntros"))'
        with mock.patch.object(skyranger_edits.map_sources, 'records_of', return_value=[line]):
            spec, report = compile_project(doc, scene)
        self.assertTrue(report['ok'], refused(report))
        location, yaw = spawns.place(moved)['frame']
        self.assertEqual(lane1(spec), dict(shown=False, flight='rope', rope=dict(location=location, yaw=yaw),
                                         takenOut=['PrefabInstance_11', 'PrefabInstance_10']))
        self.assertEqual(lane(spec)['chain'], [dict(zone='z2', box=spawns.volume_box(ZONES[1]),
                                                   location=[-1199, 599, 0], yaw=0)])
        self.assertEqual(report['skyranger'], lane(spec))
        self.assertTrue(doc['skyranger']['shown'])
        self.assertEqual(doc['skyranger']['flight'], '06')

    def test_rope_follows_soldiers_but_identifies_the_zone_by_its_evac(self):
        base = dict(ZONES[0], location=[1500, -700, 64], kind='inside')
        inside = dict(ZONES[1], kind='inside', direction='east', flight='06')
        alt = dict(ZONE, id='alt', location=[2639, 599, 64], kind='alternate',
                   alternate=dict(location=[900, 1500, 128], direction='south'))
        doc = document(landingZones=[base, inside, alt], skyranger=dict(rope=True))
        spec, report = compile_project(doc, two_landings())
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(lane(spec)['rope'], dict(location=[1500, -988, 0], yaw=0))
        self.assertEqual(lane(spec)['chain'], [
            dict(zone='z2', box=spawns.volume_box(inside), location=[-911, 599, 0], yaw=16384),
            dict(zone='alt', box=spawns.volume_box(alt), location=[900, 1788, 64], yaw=32768)])

    def test_rope_falls_back_on_shared_or_missing_evac(self):
        base = dict(ZONES[0], location=[1500, -700, 64])
        near = dict(ZONE, id='near', location=[-1198, 599, 64])
        missing = dict(ZONE, id='missing', kind='noEvac')
        plain = dict(ZONE, id='plain', lwr=False, location=[1200, 500, 64])
        doc = document(landingZones=[base, ZONES[1], near, missing, plain], skyranger=dict(rope=True))
        spec, report = compile_project(doc, two_landings())
        self.assertTrue(report['ok'], refused(report))
        self.assertNotIn('chain', lane(spec))
        notes = [d for d in report['notes'] if d['code'] == 'zone-flight-shared']
        self.assertEqual([d['zones'][0] for d in notes], [2, 3])
        self.assertTrue(all('rope scene plays at landing 1' in d['message'] for d in notes))

    def test_rope_on_an_added_mission_inherits_a_fast_rope_template(self):
        scene = two_landings()
        scene['missions'] = [dict(streams=[])]
        moved = dict(ZONES[0], location=[1000.25, 900, 64], direction='east')
        doc = document(missions=[dict(kind='Abduction')], landingZones=[moved, ZONES[1]], skyranger=dict(rope=True))
        for stream in ('CIN_FastropeIntros', 'cin_fastropeintros_URB_Bar', 'CIN_FastropeIntros_Rope_URB_Bar'):
            line = ('Maps=(Name="URB_Bar", MissionType=eMission_TerrorSite, '
                    'StreamingMaps[0]=(MapName="%s"))' % stream)
            with self.subTest(stream=stream), mock.patch.object(skyranger_edits.map_sources, 'records_of', return_value=[line]):
                spec, report = compile_project(doc, scene)
                self.assertTrue(report['ok'], refused(report))
                self.assertEqual(lane(spec)['flight'], 'rope')
                self.assertEqual(lane(spec)['rope'], dict(location=moved['location'][:2] + [0], yaw=16384))
                self.assertEqual([row['zone'] for row in lane(spec)['chain']], ['z2'])

    def test_rope_needs_a_landing_and_a_selected_landing_intro(self):
        scene = two_landings()
        scene['missions'] = [dict(streams=[]), dict(streams=[])]
        doc = document(missions=[dict(record=1)], skyranger=dict(rope=True))
        lines = ['Maps=(Name="URB_Bar", StreamingMaps[0]=(MapName="%s"))' % stream
                 for stream in ('CIN_FastropeIntros', 'CIN_TP05A_EnteringAlienBase')]
        with mock.patch.object(skyranger_edits.map_sources, 'records_of', return_value=lines):
            _, report = compile_project(doc, scene)
        self.assertIn('rope-intro', [d['code'] for d in report['errors']])
        scene['landings'] = []
        _, report = compile_project(doc, scene)
        self.assertIn('rope-landing', [d['code'] for d in report['errors']])

    def test_hidden_by_default_every_grounded_skyranger_goes(self):
        # S10: a project that says nothing of its Skyranger hides it after the landing: both landings' grounded
        # Skyrangers are taken out, and the intro's end takes its ship away
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10'], intro=landed(False)))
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
        self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10'], intro=landed(False)))

    def test_a_grounded_skyranger_by_no_landing_goes_too(self):
        # (the Codex review) export 58's `skyrangers` lists every grounded Skyranger, one by no landing too
        # (DLC1_1_LowFriends's): hidden or kept, it is taken out with the others
        s = two_landings()
        s['skyrangers'] = [dict(prefab='PrefabInstance_10', actors=[]), dict(prefab='PrefabInstance_11', actors=[]),
                           dict(prefab='PrefabInstance_8', actors=[])]
        spec, _ = compile_project(document(landingZones=ZONES), s)
        self.assertEqual(lane(spec)['takenOut'], ['PrefabInstance_11', 'PrefabInstance_10', 'PrefabInstance_8'])
        spec, _ = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertEqual((lane(spec)['keep'], lane(spec)['takenOut']), ('PrefabInstance_11', ['PrefabInstance_10', 'PrefabInstance_8']))
        # a map whose one Skyranger is by no landing: it goes, and none is kept
        for landing in s['landings']:
            landing.pop('skyranger')
        s['skyrangers'] = [dict(prefab='PrefabInstance_8', actors=[])]
        spec, _ = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertEqual((lane(spec).get('keep'), lane(spec)['takenOut']), (None, ['PrefabInstance_8']))

    def test_kept_landing_1s_stays_and_the_others_go(self):
        # D1: one ship for the map, landing 1's; it is carried with its zone (no place of its own)
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertTrue(report['ok'], refused(report))
        # (kept, every group's flight lands at it: one ship, the Codex review)
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=['PrefabInstance_10'], keep='PrefabInstance_11', intro=landed(True)))
        self.assertEqual(report['skyranger']['keep'], 'PrefabInstance_11')
        self.assertIn("but landing 1's, which stays", next(d for d in report['notes'] if d['code'] == 'skyranger-out')['message'])
        # a map of one landing: nothing goes, the one kept
        s['landings'] = s['landings'][:1]
        spec, report = compile_project(document(landingZones=ZONES[:1], skyranger=dict(shown=True)), s)
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=[], keep='PrefabInstance_11', intro=landed(True)))
        self.assertNotIn('skyranger-out', noted(report))

    def test_a_place_set_by_hand_and_a_flight_go_to_the_build(self):
        s = two_landings()
        sky = dict(PLACE, flight='05', shown=True)
        spec, report = compile_project(document(landingZones=ZONES, skyranger=sky), s)
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=['PrefabInstance_10'], keep='PrefabInstance_11',
                                          place=dict(location=[1500, 600, 0], yaw=0), flight='05',
                                          intro=landed(True, (1500.0, 600.0, 0.0))))
        self.assertEqual(report['skyranger']['place'], dict(location=[1500, 600, 0], yaw=0, how='hand'))
        self.assertEqual((report['skyranger']['flight'], report['skyranger']['baseFlight']), ('05', '02'))
        # hidden, with a place and a flight: the intro lands there (place_all) and its end takes the ship away
        spec, _ = compile_project(document(landingZones=ZONES, skyranger=dict(PLACE, flight='05')), s)
        self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10'],
                                          place=dict(location=[1500, 600, 0], yaw=0), flight='05',
                                          intro=landed(True, (1500.0, 600.0, 0.0))))

    def test_a_record_of_another_shape_is_left_out(self):
        s = two_landings()
        for bad in (dict(location=[1, 2, 3]), dict(flight='09'), dict(shown='yes'), dict(PLACE, zone='z1')):
            with self.subTest(bad=bad):
                spec, report = compile_project(document(landingZones=ZONES, skyranger=bad), s)
                self.assertTrue(report['ok'])
                self.assertIn('skyranger-shape', [d['code'] for d in report['leftOut']])
                self.assertEqual(lane1(spec), dict(shown=False, takenOut=['PrefabInstance_11', 'PrefabInstance_10'],
                                                  intro=landed(False)))

    def test_no_grounded_skyranger(self):
        # a map whose landing has none: nothing to take out; the place is the intro's for group 0, moved as landing 1
        s = two_landings()
        for landing in s['landings']:
            landing.pop('skyranger')
        spec, report = compile_project(document(landingZones=ZONES[:1]), s)
        # (nothing but the chain's zone 1 at that place: the map's intro picks its place by the group, F-356)
        self.assertEqual(lane1(spec), dict(shown=False, takenOut=[], intro=landed(False)))
        self.assertEqual(report['skyranger']['place'], dict(location=[720.0, -2970.0, 0.0], yaw=0, how='flight'))
        # (landing 2's zone: the intro's place for group 0 carried behind it, as landing 1's grounded one would be)
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertEqual([(c['zone'], c['location']) for c in lane(spec)['chain']],
                         [('z1', [720.0, -2970.0, 0.0]), ('z2', [-1199.0, -691.0, 0.0])])
        self.assertNotIn('skyranger-out', noted(report))
        # kept on such a map there is none to keep, but the intro's ship stays: the lane says shown
        spec, report = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertEqual(lane1(spec), dict(shown=True, takenOut=[], intro=landed(True)))
        # and neither a grounded Skyranger nor a flight place: no place, no warning
        s.pop('intro')
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertNotIn('place', report['skyranger'])
        self.assertEqual(warned(report, 'skyranger') + noted(report, 'skyranger'), [])


class SkyrangerChain(unittest.TestCase):
    """Stage 2 (F1 to F3; F-356): the zones Long War lands at by a line with an evac, each with the box round the
    volume the mutator spawns for its line (written half a unit higher), where its flight lands (the Skyranger place
    for zone 1, else the game's own layout behind it: landing 1's grounded Skyranger carried) and its own flight; the
    Skyranger place at the intro's end while it is kept."""
    # z1 (719, -1681, 64) facing north holds landing 1: its line's volume at (719, -1728, 96.5), its flight the
    # Skyranger place (landing 1's grounded Skyranger), the case's own flight
    Z1 = dict(zone='z1', box=[717.0, 721.0, -1730.0, -1726.0, 96.25, 96.75], location=[720.0, -2970.0, 0.0], yaw=0)
    # z2's frame (-1199, 599, 0) facing north: its line's volume at (-1199, 552, 96.5); landing 1's Skyranger, 1,290
    # south of its frame, 1,290 south of z2's
    Z2 = dict(zone='z2', box=[-1201.0, -1197.0, 550.0, 554.0, 96.25, 96.75], location=[-1199.0, -691.0, 0.0], yaw=0)

    def test_every_zone_long_war_lands_at_by_its_line(self):
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES), s)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(lane(spec)['chain'], [self.Z1, self.Z2])
        self.assertEqual(report['skyranger']['chain'], [self.Z1, self.Z2])
        self.assertNotIn('end', lane(spec))                  # (hidden: the ship leaves with the intro, wherever it landed)
        # a zone's own flight goes with it; zone 1's lands at the Skyranger with the Skyranger's
        zones = [dict(ZONES[0], flight='03'), dict(ZONES[1], flight='05')]
        spec, _ = compile_project(document(landingZones=zones), s)
        self.assertEqual(lane(spec)['chain'], [self.Z1, dict(self.Z2, flight='05')])
        # one zone: zone 1's alone, for this map's intro picks its place by the group, which a Long War campaign
        # takes from the map's play count
        spec, report = compile_project(document(landingZones=ZONES[:1]), s)
        self.assertEqual(lane(spec)['chain'], [self.Z1])
        # with no zones of the project's: the map's own lines, as written, and no chain
        spec, report = compile_project(document(), s)
        self.assertNotIn('chain', lane(spec) or {})

    def test_zone_1_on_a_map_whose_intro_has_one_place(self):
        # the case leads straight to its place, where what falls through lands: no entry for zone 1, the others kept
        s = two_landings()
        s['intro']['places'] = [dict(s['intro']['places'][1], group=None)]
        spec, _ = compile_project(document(landingZones=ZONES), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z2'])
        spec, report = compile_project(document(landingZones=ZONES[:1]), s)
        self.assertNotIn('chain', lane(spec))
        self.assertNotIn('chain', report['skyranger'])

    def test_zone_1_wherever_it_is_in_the_list(self):
        s = two_landings()
        first = dict(ZONE, id='lwr', location=[-1199, 599, 64])           # Long War's line alone, listed first
        spec, report = compile_project(document(landingZones=[first, dict(ZONE, id='z1', ew=True)]), s)
        chain = {c['zone']: c for c in lane(spec)['chain']}
        self.assertEqual(list(chain), ['lwr', 'z1'])
        self.assertEqual(chain['z1']['location'], [720.0, -2970.0, 0.0])
        self.assertEqual(chain['lwr']['location'], [-1199.0, -691.0, 0.0])

    def test_only_zones_long_war_lands_at_by_a_line_with_an_evac(self):
        s = two_landings()
        z3 = dict(ZONE, id='z3', location=[2639, 599, 64])
        for zone, there in ((dict(z3, lwr=False), False), (dict(z3, lwr=False, mission=['DLC1_1_LowFriends']), False),
                            (dict(z3, kind='default'), False), (dict(z3, kind='noEvac'), False),
                            (dict(z3, kind='inside'), True), (dict(z3, mission=['DLC1_1_LowFriends']), True),
                            # (kept for an EXALT kind alone: Long War's mutator does not run there, F-336; the Codex review)
                            (dict(z3, missionType='eMission_CovertOpsExtraction'), False),
                            (dict(z3, missionType='eMission_Abduction'), True)):
            spec, report = compile_project(document(landingZones=ZONES + [zone]), s)
            self.assertEqual('z3' in [c['zone'] for c in lane(spec)['chain']], there, zone)
        # plain EW's mark alone: no line, no entry (plain EW's group picks its place, as stage 1 has it)
        spec, _ = compile_project(document(landingZones=[ZONES[0], dict(ZONES[1], lwr=False)]), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z1'])

    def test_a_zone_whose_box_holds_a_volume_plain_ew_plays_is_left_out(self):
        # landing 2's own volume where the map has it, (-1199, 552, 96): a Long War zone half a unit under z2 has its
        # line's volume there, which the intro could not tell from plain EW's
        s = two_landings()
        s['landings'][1]['actors'].append(dict(role='volume', path=PL + 'XComBuildingVolume_9', actorClass='XComBuildingVolume',
                                               savesRotation=True, location=[-1199.0, 552.0, 96.0], rotation=[0, 0, 0]))
        low = dict(ZONE, id='z3', location=[-1199, 599, 63.5])
        spec, report = compile_project(document(landingZones=ZONES + [low]), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z1', 'z2'])
        note = next(d for d in report['notes'] if d['code'] == 'zone-flight-plain-ew')
        self.assertEqual(note['zones'], [3])
        self.assertIn("landing 2's does under plain EW", note['message'])
        self.assertNotIn('zone-flight-plain-ew', warned(report))

    def test_zones_whose_volumes_stand_together_are_left_out(self):
        # (the Codex review) a zone 24 units east of z2, facing as it does: Long War's volume for either would stand in
        # the other's box if the box were half a tile across; two units across, both are told apart
        s = two_landings()
        near = dict(ZONE, id='z3', location=[-1175, 599, 64])
        spec, report = compile_project(document(landingZones=ZONES + [dict(near, flight='08')]), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z1', 'z2', 'z3'])
        self.assertFalse([d for d in report['notes'] if d['code'] == 'zone-flight-shared'])
        # one unit apart: the intro can't tell them, and both are left out, noted
        close = dict(ZONE, id='z3', location=[-1198, 599, 64])
        spec, report = compile_project(document(landingZones=ZONES + [dict(close, flight='08')]), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z1'])
        notes = [d for d in report['notes'] if d['code'] == 'zone-flight-shared']
        self.assertEqual(sorted(d['zones'][0] for d in notes), [2, 3])
        self.assertIn("stands where zone 3's does", notes[0]['message'])

    def test_a_volume_plain_ew_keeps_where_no_zone_holds_a_landing(self):
        # (the Codex review) every zone kept for a mission and none marked Plain EW: the map keeps both its landings
        # where it has them, and a Long War zone whose box holds landing 2's own volume is left out
        s = two_landings()
        s['landings'][1]['actors'].append(dict(role='volume', path=PL + 'XComBuildingVolume_9', actorClass='XComBuildingVolume',
                                               savesRotation=True, location=[-1199.0, 552.0, 96.0], rotation=[0, 0, 0]))
        zones = [dict(ZONE, missionType='eMission_Abduction'), dict(ZONE, id='z3', location=[-1199, 599, 63.5],
                                                                    missionType='eMission_TerrorSite')]
        spec, report = compile_project(document(landingZones=zones), s)
        self.assertNotIn('z3', [c['zone'] for c in (lane(spec) or {}).get('chain') or []])
        note = next(d for d in report['notes'] if d['code'] == 'zone-flight-plain-ew')
        self.assertEqual(note['zones'], [2])

    def test_a_malformed_zone_leaves_the_others_chain(self):
        # (the Codex review) a zone whose id is a list is left out by the landing zones family; the chain goes on
        s = two_landings()
        for bad in ({'id': []}, {'id': {}}, dict(ZONE, id=['z9'])):
            spec, report = compile_project(document(landingZones=ZONES + [bad]), s)
            self.assertEqual(lane(spec)['chain'], [self.Z1, self.Z2], bad)

    def test_an_alternate_zones_flight_lands_where_its_squad_stands(self):
        # (the Codex review) Long War puts an alternate zone's squad at its own place (AltSpawnLoc), the evac at the
        # zone's: the ship lands behind the squad
        s = two_landings()
        alt = dict(ZONE, id='z3', location=[2639, 599, 64], kind='alternate',
                   alternate=dict(location=[-1199, 599, 64], direction='north'))
        spec, _ = compile_project(document(landingZones=ZONES[:1] + [alt]), s)
        entry = next(c for c in lane(spec)['chain'] if c['zone'] == 'z3')
        self.assertEqual(entry['location'], self.Z2['location'])             # behind z2's frame, where the squad is
        self.assertEqual(entry['box'], spawns.volume_box(alt))               # told by the evac's volume, at the zone's

    def test_kept_the_ship_ends_at_the_skyranger_place(self):
        s = two_landings()
        spec, report = compile_project(document(landingZones=ZONES, skyranger=dict(shown=True)), s)
        self.assertEqual(lane(spec)['end'], dict(location=[720.0, -2970.0, 0.0], yaw=0))
        self.assertEqual(report['skyranger']['end'], dict(location=[720.0, -2970.0, 0.0], yaw=0))
        spec, _ = compile_project(document(landingZones=ZONES, skyranger=dict(PLACE, yaw=16384, shown=True)), s)
        self.assertEqual(lane(spec)['end'], dict(location=[1500, 600, 0], yaw=16384))
        # one zone, kept: its flight lands at the place already, and no end is written
        spec, _ = compile_project(document(landingZones=ZONES[:1], skyranger=dict(shown=True)), s)
        self.assertEqual([c['zone'] for c in lane(spec)['chain']], ['z1'])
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
        # kept on a map with no grounded Skyranger the ship that stays is the intro's, in no tile the Build makes: the
        # tiles are a note (the Codex review)
        for landing in s['landings']:
            landing.pop('skyranger')
        _, report = compile_project(document(landingZones=ZONES, skyranger=dict(PLACE, shown=True)), s)
        self.assertNotIn('skyranger-tiles', warned(report))
        tiles = next(d for d in report['notes'] if d['code'] == 'skyranger-tiles')
        self.assertIn("the intro's, which is in no tile the Build makes", tiles['message'])

    def test_tiles_of_floor_the_project_adds_count_too(self):
        # (the Codex review) a kept Skyranger over floor added to a cleared map: its tiles are warned of as the map's
        s = two_landings()
        with mock.patch.object(type(compiler.Compiler(document(), s).floor_edits), 'floor_now', return_value=set()), \
                mock.patch.object(type(compiler.Compiler(document(), s).floor_edits), 'added_floors',
                                  return_value=({(t[0], t[1], 0) for t in [(x, y) for x in range(-100, 100) for y in range(-100, 100)]}, {})):
            _, report = compile_project(document(landingZones=ZONES, skyranger=dict(PLACE, shown=True)), s)
        self.assertGreater(next(d for d in report['warnings'] if d['code'] == 'skyranger-tiles')['tiles'], 100)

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
        # a cut of the cameras between two points: the ship flies none of the way between (the Codex review)
        with mock.patch.object(skyranger_edits, 'load_flights', return_value={'04': dict(id='04', path=path, breaks=[1])}):
            _, report = compile_project(document(added=[crate], landingZones=ZONES, skyranger=dict(PLACE, flight='04')), s)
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
