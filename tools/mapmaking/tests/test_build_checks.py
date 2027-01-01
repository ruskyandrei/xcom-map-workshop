"""The checks of a built map (build_checks.py) on made-up tiles, links, buildings and pieces: each part's finding on a
broken case and none on a sound one, and the command's wiring on a scratch workspace. No game install is read."""
import contextlib
import io
import json
import random
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build_check_fixtures as fx
import build_checks as bc
from command_results import Result
import mapmaker

LADDER, DROP = bc.LADDER, bc.DROP_DOWN


class SharedRoutes(unittest.TestCase):
    def test_multiple_starts_preserve_first_predecessor_and_first_equal_distance(self):
        import play_checks_map as play
        a, b, c = (0, 0, 0), (2, 0, 0), (1, 1, 0)
        graph = {a: [(c, None)], b: [(c, LADDER)]}
        grid = SimpleNamespace(forward=graph, back=bc.reverse(graph))
        for starts in ([a, b], [b, a]):
            reached = bc.walk(graph, starts)
            self.assertEqual(reached, play.PlayMap.walk(grid, starts))
            self.assertEqual(reached[c][0], starts[0])
            for nearest in (bc.nearest, play.nearest):
                self.assertEqual(nearest(reached, [(1, 0, 2)]), (starts[0], 3))
                self.assertIsNone(nearest({}, [a]))
                self.assertIsNone(nearest(reached, []))
        self.assertEqual(bc.walk(grid.back, [c]), play.PlayMap.walk(grid, [c], backward=True))

    def test_nearest_keeps_first_tie_and_checks_holes_in_the_target_box(self):
        a, b, middle = (0, 0, 0), (2, 0, 0), (1, 0, 0)
        targets = [(9, 4, 6), (-6, 6, -1), (1, 0, 2), (7, -4, 0), (0, 8, 0)]
        for first, second in ((a, b), (b, a)):
            self.assertEqual(bc.nearest([first, second], targets), (first, 3))
            self.assertEqual(bc.nearest([first, second, middle], targets), (middle, 2))
        self.assertEqual(bc.nearest([b, a], targets + [a, b]), (b, 0))

    def test_nearest_matches_ordered_pairs_for_unsorted_multilevel_tiles(self):
        rng = random.Random(73)

        def tile():
            return rng.randint(-4, 4), rng.randint(-4, 4), rng.randint(-2, 2)

        for _ in range(160):
            reached = dict.fromkeys(tile() for _ in range(rng.randrange(20)))
            goals = [tile() for _ in range(rng.randrange(16))]
            pairs = ((t, max(abs(t[0] - x), abs(t[1] - y)) + abs(t[2] - z)) for t in reached for x, y, z in goals)
            expected = min(pairs, key=lambda pair: pair[1], default=None)
            for group in (goals, tuple(goals), set(goals), frozenset(goals)):
                self.assertEqual(bc.nearest(reached, group), expected)

    def test_nearest_preserves_single_pass_inputs(self):
        a, b = (0, 0, 0), (9, 0, 0)
        goals = [b] * 6
        # The first reached tile consumes a one-shot target iterator, even when the next tile would be closer.
        self.assertEqual(bc.nearest([a, b], iter(goals)), (a, 9))
        self.assertEqual(bc.nearest(iter([a, b]), goals), (b, 0))

    def test_nearest_does_not_scan_the_whole_room_for_every_distant_tile(self):
        reads = 0

        class Target(tuple):
            def __getitem__(self, k):
                nonlocal reads
                reads += 1
                return super().__getitem__(k)

        reached = [(x, 0, 0) for x in range(100)]
        targets = [Target((x, y, 1)) for x in range(-10, 0) for y in range(10)]
        self.assertEqual(bc.nearest(reached, targets), ((0, 0, 0), 2))
        self.assertLess(reads, len(reached) * len(targets))

    def test_partial_occupancy_is_never_a_full_tile(self):
        import play_checks_map as play
        import cover_checks
        import tile_links
        import tile_rule
        self.assertEqual(cover_checks.FLOOR, tile_rule.FLOOR)
        self.assertEqual((play.FLOOR, play.RAMP, play.VALID), (bc.FLOOR, bc.RAMP, bc.VALID))
        for owner in (bc, tile_links, tile_rule):
            self.assertEqual((owner.FLOOR, owner.RAMP, owner.OCCUPIED, owner.PARTLY), (8192, 16384, 32768, 65536))
        for mask in range(16):
            flags = mask << 13
            for owner in (bc, play, tile_links):
                self.assertEqual(owner.full(flags), mask & 12 == 4)


def codes(result, level=None):
    return [f['code'] for f in result.findings if level is None or f['level'] == level]


# a shed of 4 by 4 tiles (tiles 2 to 5 each way), two storeys: floor 0 up to 256, floor 1 from 256 to 448
SHED = fx.building('XComBuildingVolume_1', [[192, 192, 0, 576, 576, 256], [192, 192, 256, 576, 576, 448]])
INSIDE = fx.square(2, 2, 5, 5, 0)
UPSTAIRS = fx.square(2, 2, 5, 5, 4)
GROUND = [t for t in fx.square(0, 0, 9, 9, 0) if t not in INSIDE]


class Places(unittest.TestCase):
    def test_a_floor_on_the_line_between_storeys_is_the_upper_ones(self):
        self.assertEqual(bc.storey_of((300, 300, 0.0), SHED), 0)
        self.assertEqual(bc.storey_of((300, 300, 256.0), SHED), 1)
        self.assertEqual(bc.storey_of((300, 300, 240.0), SHED), 1)       # (24 under a box's bottom is its storey's)
        self.assertIsNone(bc.storey_of((100, 300, 0.0), SHED))

    def test_storeys_roofs_decks_and_the_landing(self):
        roof = fx.square(2, 2, 5, 5, 7)             # 448 up: over the top floor's box, in the footprint
        deck = fx.square(7, 7, 8, 8, 2)
        t = fx.tiles(GROUND + INSIDE + UPSTAIRS + roof + deck, actors={d: 50 for d in deck})
        areas = bc.regions(t, [SHED], made={50: 'XComFracLevelActor_9 (deck)'}, landing=[(0, 0, 0)])
        got = {a['name']: (a['kind'], len(a['tiles'])) for a in areas}
        self.assertEqual(got["the map's building XComBuildingVolume_1, floor 0"], ('storey', 16))
        self.assertEqual(got["the map's building XComBuildingVolume_1, floor 1"], ('storey', 16))
        self.assertEqual(got["the map's building XComBuildingVolume_1, roof"], ('roof', 16))
        self.assertEqual(got['the deck XComFracLevelActor_9 (deck)'], ('deck', 4))
        self.assertEqual(got['the landing'], ('landing', 1))
        placed = set().union(*(a['tiles'] for a in areas if a['kind'] != 'landing'))
        self.assertEqual(set(bc.ground_starts(t, placed)), set(GROUND))

    def test_a_project_building_is_named_as_the_project_names_it(self):
        mine = [dict(id='b', name='Shed', floors=[dict(boxes=[[192, 192, 12, 576, 576, 256]]),
                                                    dict(boxes=[[192, 192, 256, 576, 576, 448]])])]
        self.assertEqual(bc.building_name(SHED, mine), "the building 'Shed'")      # (its volumes written 12 under)
        other = [dict(id='b', name='Barn', floors=[dict(boxes=[[0, 0, 0, 96, 96, 192]])])]
        self.assertEqual(bc.building_name(SHED, other), "the map's building XComBuildingVolume_1")

    def test_the_builds_buildings_by_name_and_the_bases_gone(self):
        import types
        mine = [dict(id='b', name='Shed', floors=[dict(boxes=[[192, 192, 12, 576, 576, 256]]),
                                                    dict(boxes=[[192, 192, 256, 576, 576, 448]])])]
        scene = types.SimpleNamespace(s=dict(buildings=[dict(actor='XComBuildingVolume_1'), dict(actor='XComBuildingVolume_4')]))
        built = types.SimpleNamespace(buildings=[SHED], run=types.SimpleNamespace(document=dict(buildings=mine), scene=scene))
        result = Result('check build')
        bc.report_buildings(result, built)
        self.assertEqual(result.data['buildings'], [dict(name="the building 'Shed'", volume='XComBuildingVolume_1', floors=2,
                                                         ufo=False, pieces=0, box=SHED.get('box'))])
        self.assertEqual(result.data['baseBuildingsGone'], ['XComBuildingVolume_4'])
        self.assertIn("the building 'Shed' (XComBuildingVolume_1: 2 floors, 0 pieces listed)", result.findings[0]['message'])
        self.assertIn('The base map\'s buildings it does not have: XComBuildingVolume_4', result.findings[0]['message'])


class Reach(unittest.TestCase):
    def areas(self, t, landing=None):
        areas = bc.regions(t, [SHED], landing=landing)
        placed = set().union(*(a['tiles'] for a in areas if a['kind'] != 'landing'))
        return areas, bc.ground_starts(t, placed)

    def test_a_storey_reached_by_its_door_and_a_ladder(self):
        links = fx.joined(GROUND, INSIDE, UPSTAIRS)
        fx.add(links, (3, 1, 0), (3, 2, 0))                      # the door
        fx.add(links, (6, 3, 0), (5, 3, 4), LADDER)             # the ladder up
        t = fx.tiles(GROUND + INSIDE + UPSTAIRS, rebuilt=links)
        result = Result('check build')
        got = bc.check_reach(result, t, *self.areas(t))
        self.assertEqual(codes(result), ['reached', 'reached'])
        self.assertIn('by ClimbLadder x1', result.findings[1]['message'])
        self.assertEqual([a['unreached'] for a in got['areas']], [0, 0])

    def test_a_closed_storey_and_a_roof_out_of_reach(self):
        roof = fx.square(2, 2, 5, 5, 7)
        links = fx.joined(GROUND, INSIDE, roof)
        fx.add(links, (1, 3, 0), (2, 3, 7), bc.JUMP_UP, both=False)     # an alien that jumps gets onto the roof
        t = fx.tiles(GROUND + INSIDE + roof, rebuilt=links)
        result = Result('check build')
        bc.check_reach(result, t, *self.areas(t))
        self.assertEqual(sorted(codes(result)), ['roof-unreached', 'unreached'])
        storey = next(f for f in result.findings if f['code'] == 'unreached')
        self.assertIn('16 of its 16 destinations', storey['message'])
        self.assertEqual(storey['level'], 'warning')
        roof_finding = next(f for f in result.findings if f['code'] == 'roof-unreached')
        self.assertEqual(roof_finding['level'], 'judge')
        self.assertIn('an alien that jumps reaches 16', roof_finding['message'])

    def test_a_landing_off_the_ground_and_a_drop_with_no_way_back(self):
        links = fx.joined(GROUND, INSIDE)
        fx.add(links, (3, 1, 0), (3, 2, 0), DROP, both=False)    # in by a drop, never out
        pad = [(8, 8, 3)]
        t = fx.tiles(GROUND + INSIDE + pad, rebuilt=links)
        result = Result('check build')
        bc.check_reach(result, t, *self.areas(t, landing=pad))
        self.assertIn('landing-unreached', codes(result, 'error'))
        self.assertIn('no-way-back', codes(result, 'warning'))

    def test_nothing_to_walk_from_is_a_skip(self):
        t = fx.tiles(INSIDE)
        result = Result('check build')
        bc.check_reach(result, t, *self.areas(t))
        self.assertEqual(codes(result, 'skipped'), ['no-ground'])


class Ladders(unittest.TestCase):
    FOOT, TOP = (6, 3, 0), (5, 3, 4)

    def ladder(self, stored=True, top=TOP):
        links = fx.plain_links(GROUND + UPSTAIRS)
        if stored:
            fx.add(links, self.FOOT, self.TOP, LADDER, obj=77)
        t = fx.tiles(GROUND + UPSTAIRS, rebuilt=links, stored=links)
        return t, dict(actor=77, label='the roof ladder', foot=self.FOOT, top=top, topPoint=self.TOP, height=258)

    def test_linked_and_kept_by_the_rebuild(self):
        t, ladder = self.ladder()
        for order in ({}, {self.TOP: 0, self.FOOT: 1}, {self.FOOT: 0}):
            state = bc.ladder_state(ladder, t, order)
            self.assertTrue(state['rule'])
            self.assertEqual(state['after'], dict(up=True, down=True), order)

    def test_the_way_down_lost_by_the_rebuilds_order(self):
        t, ladder = self.ladder()
        self.assertEqual(bc.ladder_state(ladder, t, {self.FOOT: 0, self.TOP: 1})['after'], dict(up=True, down=False))
        # its top rebuilt and its foot not: nothing relinks it
        self.assertEqual(bc.ladder_state(ladder, t, {self.TOP: 0})['after'], dict(up=True, down=False))
        result = Result('check build')
        bc.check_ladders(result, [ladder], t, {self.FOOT: 0, self.TOP: 1})
        self.assertEqual(codes(result, 'error'), ['ladder-lost'])
        self.assertIn('takes its top tile [5, 3, 4] after its foot [6, 3, 0]', result.findings[0]['message'])

    def test_not_stored_and_not_rebuilt(self):
        t, ladder = self.ladder(stored=False)
        result = Result('check build')
        bc.check_ladders(result, [ladder], t, {})
        self.assertEqual(codes(result, 'error'), ['ladder-lost'])
        result = Result('check build')
        bc.check_ladders(result, [ladder], t, {self.FOOT: 0})        # rebuilt at its foot: linked, but not stored
        self.assertEqual(codes(result), ['ladder-not-stored'])

    def test_no_floor_at_its_top(self):
        t, ladder = self.ladder(top=None)
        result = Result('check build')
        got = bc.check_ladders(result, [ladder, dict(actor=78, label='a ladder', at=[0, 0, 0], why='it has no mesh')], t, {})
        self.assertEqual(codes(result, 'error'), ['ladder-no-climb', 'ladder-unread'])
        self.assertIn('its top tile [5, 3, 4] has no floor', result.findings[0]['message'])
        self.assertEqual((got['ladders'], got['linked']), (2, 0))


class Destinations(unittest.TestCase):
    def test_a_storeys_floor_that_is_no_destination(self):
        t = fx.tiles(GROUND + INSIDE, flags={(3, 3, 0): fx.FLOOR, (4, 4, 0): fx.FLOOR | fx.OCCUPIED},
                     actors={(3, 3, 0): 9, (4, 4, 0): 9})
        result = Result('check build')
        got = bc.check_destinations(result, t, bc.regions(t, [SHED]), {9: 'the floor plate'})
        self.assertEqual(codes(result), ['not-destination'])
        self.assertIn('1 floor tile(s) on the floor plate', result.findings[0]['message'])
        self.assertEqual(got['notDestinations'], 1)

    def test_filled_tiles_are_counted(self):
        t = fx.tiles(GROUND + INSIDE, flags={(3, 3, 0): fx.OCCUPIED})
        result = Result('check build')
        got = bc.check_occupancy(result, t, bc.regions(t, [SHED]), {})
        self.assertEqual(codes(result), ['filled'])
        self.assertEqual(got['storeys'][0]['filled'], 1)

    def test_the_tile_plan(self):
        t = fx.tiles([(0, 0, 0), (1, 0, 0), (2, 0, 0)], flags={(1, 0, 0): fx.FLOOR, (2, 0, 0): fx.OCCUPIED}, dims=(3, 1, 1))
        self.assertEqual(bc.tile_plan(t), ['level 0', '      012', '    0 Ff.'.replace('.', 'O')])
        # (rows from j 0 down the page, as shots top draws the map)
        t = fx.tiles([(0, 0, 0), (0, 1, 0)], flags={(0, 1, 0): fx.FLOOR}, dims=(1, 2, 1))
        self.assertEqual(bc.tile_plan(t)[2:], ['    0 F', '    1 f'])


class Start(unittest.TestCase):
    def test_sound_links_find_nothing(self):
        t = fx.tiles(GROUND)
        result = Result('check build')
        got = bc.check_start(result, t, [(0, 0, 0)], live={1}, reach=set(), names={})
        self.assertEqual(result.findings, [])
        self.assertEqual((got['reachedStored'], got['reachedRebuilt'], got['cutOff']), (len(GROUND), len(GROUND), 0))

    def test_a_link_to_a_piece_out_of_the_level_and_to_no_floor(self):
        stored = fx.plain_links(GROUND)
        fx.add(stored, (0, 0, 0), (1, 0, 0), bc.KICK_DOOR, both=False, obj=99)
        fx.add(stored, (0, 1, 0), (0, 1, 5), both=False)
        t = fx.tiles(GROUND, rebuilt=fx.plain_links(GROUND), stored=stored)
        result = Result('check build')
        bc.check_start(result, t, [(0, 0, 0)], live={1}, reach=set(), names={99: 'the old door'})
        self.assertEqual(codes(result, 'error'), ['link-gone-actor'])
        self.assertIn('the old door', result.findings[0]['message'])
        self.assertEqual(codes(result, 'warning'), ['link-no-floor'])
        # where a rebuild reaches the tile, the battle works its links out again: a note
        result = Result('check build')
        bc.check_start(result, t, [(0, 0, 0)], live={1, 99}, reach=set(GROUND), names={})
        self.assertEqual((codes(result, 'error'), codes(result, 'warning')), ([], []))
        self.assertIn('link-no-floor', codes(result, 'note'))

    def test_new_floors_with_no_stored_links(self):
        yard = fx.square(0, 0, 5, 0, 0)
        stored = fx.plain_links(yard[:3])                # the last three floors were made with empty lists
        t = fx.tiles(yard, rebuilt=fx.plain_links(yard), stored=stored)
        result = Result('check build')
        got = bc.check_start(result, t, [(0, 0, 0)], live=set(), reach=set(), names={})
        self.assertEqual(sorted(codes(result, 'warning')), ['no-stored-links', 'start-cut-off'])
        self.assertEqual(got['cutOff'], 3)
        # where a rebuild volume reaches them, the battle makes their links: only the start's walk is short
        result = Result('check build')
        bc.check_start(result, t, [(0, 0, 0)], live=set(), reach=set(yard), names={})
        self.assertEqual(codes(result), ['start-cut-off'])

    def test_a_one_way_link_does_not_join_for_the_spawn_walk(self):
        yard = fx.square(0, 0, 2, 0, 0)
        stored = fx.add({}, (0, 0, 0), (1, 0, 0))
        fx.add(stored, (1, 0, 0), (2, 0, 0), both=False)
        t = fx.tiles(yard, rebuilt=fx.plain_links(yard), stored=stored)
        result = Result('check build')
        got = bc.check_start(result, t, [(0, 0, 0)], live=set(), reach=set(yard), names={})
        self.assertEqual(got['cutOff'], 1)


class FloorLists(unittest.TestCase):
    ROOF = [190, 578, 190, 578, 254, 258]

    def check(self, members, pieces):
        result = Result('check build')
        got = bc.check_floors(result, [fx.building('XComBuildingVolume_1', [[192, 192, 0, 576, 576, 256],
                                                                              [192, 192, 256, 576, 576, 448]], members)], pieces)
        return result, got

    def test_a_sound_building(self):
        result, got = self.check([[('Wall', 1, True)], [('Roof', 0, False)]],
                                 {'Wall': fx.piece([192, 200, 192, 576, 0, 256], 'a wall', mask=True),
                                  'Roof': fx.piece(self.ROOF, 'the roof')})
        self.assertEqual(result.findings, [])
        self.assertEqual(got['listed'], 2)

    def test_a_roof_on_two_floors(self):
        result, _ = self.check([[('Roof', 0, False)], [('Roof', 0, False)]], {'Roof': fx.piece(self.ROOF, 'the roof')})
        self.assertEqual(codes(result, 'error'), ['two-floors'])
        self.assertIn('a roof that never hides', result.findings[0]['message'])
        # a deck on both, standing in the lower storey, is a warning
        result, _ = self.check([[('Deck', 0, False)], [('Deck', 0, False)]],
                               {'Deck': fx.piece([200, 500, 200, 500, 120, 124], 'the deck')})
        self.assertEqual(codes(result, 'warning'), ['two-floors'])

    def test_pieces_no_floor_lists(self):
        record = {'actor': 'TheWorld.PersistentLevel.Rug_copy1'}
        result, got = self.check([[], []], {
            'Rug': fx.piece([300, 400, 300, 400, 258, 260], 'the rug', collides=False, record=record),
            'Mat': fx.piece([300, 400, 300, 400, 0, 2], 'the mat', collides=False),        # floor 0: never hidden
            'Crate': fx.piece([300, 360, 300, 360, 258, 320], 'the crate'),
            'Lamp': fx.piece([300, 360, 300, 360, 258, 320], 'a hidden lamp', hidden=True)})
        self.assertEqual(sorted(codes(result)), ['flat-not-listed', 'not-listed'])
        rug = next(f for f in result.findings if f['code'] == 'flat-not-listed')
        self.assertIn('hidesWithFloor', rug['message'])
        self.assertEqual((got['flatNotListed'], got['notListed']), (1, 1))

    def test_a_flat_model_not_listed_is_told_its_own_argument(self):
        # (F-982) a placed model that collides with nothing is asked to hide by d.model(..., hides=True), which takes no
        # extra=; a copy by the extra= of d.piece, d.like and d.at_tile (p.copy's hides=True); a made shape by hides=True
        # in maps and prefabs, a piece of the map's own by an override
        def advice(record, label='the sign'):
            result, _ = self.check([[], []], {'Sign': fx.piece([300, 364, 300, 316, 258, 354], label, collides=False,
                                                               record=record)})
            return next(f['message'] for f in result.findings if f['code'] == 'flat-not-listed')
        words = advice({'actor': 'TheWorld.PersistentLevel.Sign_copy1', 'generated': {'kind': 'model'}})
        self.assertIn('d.model(..., hides=True)', words)
        self.assertIn('p.model(..., hides=True)', words)
        self.assertNotIn('extra=', words)
        words = advice({'actor': 'TheWorld.PersistentLevel.Rug_copy1'})
        self.assertIn("d.piece(..., extra={'hidesWithFloor': True})", words)
        self.assertIn('p.copy(..., hides=True)', words)
        words = advice({'actor': 'TheWorld.PersistentLevel.Hull_copy1', 'generated': {'kind': 'shell'}})
        self.assertIn('p.shell(..., hides=True)', words)
        self.assertIn('d.shell(..., hides=True)', words)
        words = advice({'actor': 'TheWorld.PersistentLevel.Bank_copy1', 'generated': {'kind': 'shell', 'shell': {'role': 'ground'}}})
        self.assertNotIn('hides=True', words)
        self.assertIn('ground shapes', words)
        self.assertIn('an override of it with hidesWithFloor', advice(None))

    def test_a_piece_on_a_low_floor_standing_into_the_next(self):
        result, _ = self.check([[('Tank', 0, False)], []], {'Tank': fx.piece([300, 400, 300, 400, 100, 600], 'the tank')})
        self.assertEqual(codes(result, 'judge'), ['spans-up'])
        # cut down with its floor, it is not one
        result, _ = self.check([[('Tank', 1, True)], []], {'Tank': fx.piece([300, 400, 300, 400, 100, 600], 'the tank')})
        self.assertEqual(result.findings, [])


class CopyNames(unittest.TestCase):
    def setUp(self):
        self.p = SimpleNamespace(name=lambda a: bc.P + 'Built_%d' % a, cls=lambda a: 'XComLevelActor')
        self.pose = dict(location=[300, 300, 200], rotation=[0, 0, 0])
        self.panel = dict(actor=bc.P + 'Panel', **self.pose, **{'from': dict(actor=bc.P + 'Original')})
        self.deck = dict(self.panel, actor=bc.P + 'Deck')
        self.effect = dict(actor=bc.P + 'Glow', kind='effect', **self.pose)

    def resolve(self, added, mapping=None, actors=(1,), base=()):
        pieces = bc.project_checks.Pieces(dict(added=added))
        pieces.base = list(base)
        manifest = {} if mapping is None else {'builtActors': mapping}
        with patch('native_copy.placed_pose', return_value=([300, 300, 200], [0, 0, 0])):
            return {a: item['label'] for a, item in bc.record_names(self.p, actors, pieces, manifest).items()}

    def test_split_copies_and_moved_originals_are_identified_by_full_path(self):
        original = dict(actor=bc.P + 'Original', label='original wall', kind='base', record=None)
        mapping = {self.deck['actor']: [self.p.name(1), self.p.name(2), self.p.name(4)],
                   original['actor']: self.p.name(3)}
        self.assertEqual(self.resolve([self.effect, self.panel, self.deck], mapping, (1, 2, 3), [original, original]),
                         {1: 'Deck', 2: 'Deck', 3: "the map's Original"})
        self.assertEqual(self.resolve([], mapping, (3,), [original]), {3: 'original wall'})

    def test_conflicts_or_missing_sources_do_not_borrow_a_neighbours_name(self):
        self.assertEqual(self.resolve([self.panel, self.deck], {self.panel['actor']: self.p.name(1),
                                                               self.deck['actor']: self.p.name(1)}), {})
        self.assertEqual(self.resolve([self.panel], {bc.P + 'Missing': self.p.name(1)}), {})
        self.assertEqual(self.resolve([self.panel], {self.panel['actor']: 'OtherLevel.Built_1'}), {})

    def test_older_builds_need_a_unique_compatible_pose_both_ways(self):
        turned = dict(self.deck, rotation=[0, 16384, 0])
        ladder = dict(self.pose, actor=bc.P + 'Ladder', template=dict(kind='ladder'))
        self.assertEqual(self.resolve([self.panel, self.deck, self.effect]), {})
        self.assertEqual(self.resolve([self.panel, ladder, self.effect, turned]), {1: 'Panel'})
        self.assertEqual(self.resolve([self.panel], actors=(1, 2)), {})
        self.assertEqual(self.resolve([turned]), {})
        self.assertEqual(self.resolve([self.panel], base=[dict(actor=self.p.name(1))]), {})
        floor = dict(self.pose, actor=bc.P + 'Floor', template=dict(kind='cover'), cover=dict(type='floor', size=[96, 96]))
        self.assertEqual(self.resolve([floor, ladder], {}), {1: 'Floor'})
        self.p.cls = lambda a: 'XComLadder'
        self.assertEqual(self.resolve([floor, ladder], {}), {1: 'Ladder'})


class Command(fx.Computer):
    def test_shared_pivots_in_quick_baked_and_legacy_floor_reports(self):
        # Thirteen copies share their pose with a panel, particle effect or other generator.
        # The command must join by actor path even when the project records are in a different order.
        ws = self.workspace()
        paths = {i: bc.P + 'Built_%d' % i for i in range(1, 14)}
        names = {i: 'Generator_copy%d' % i for i in paths}
        added = [dict(actor=bc.P + 'Glow', location=[300, 300, 192], kind='effect')]
        for name in names.values():
            added.append(dict(actor=bc.P + name, location=[300, 300, 192], rotation=[0, 0, 0],
                              **{'from': dict(actor=bc.P + 'Original')}))
        run = SimpleNamespace(document=dict(added=added), scene=None, sources=None, tags=None, upk=ws.root / 'map.upk',
                              run=SimpleNamespace(name='test', folder=ws.root), label=lambda result: None,
                              finish=lambda result, *args: result)
        members = [(bc.project_checks.short(path), 0, False) for path in paths.values()]
        storeys = [f['volumes'][0]['box'] for f in SHED['floors']]
        building = fx.building(SHED['name'], storeys, [members, members])
        package = SimpleNamespace(name=paths.get, by_name={v: k for k, v in paths.items()}, cls=lambda a: 'XComLevelActor',
                                  own=lambda i, k, d: d)
        m = SimpleNamespace(dims=(12, 12, 6), corner=fx.CORNER, static={}, floor={})
        mapping = {bc.P + names[i]: path for i, path in paths.items()}
        with patch.object(bc.project_checks, 'BuiltRun', side_effect=lambda *a: contextlib.nullcontext(run)), \
                patch('cover_checks.Built', return_value=SimpleNamespace(p=package, world=None)), \
                patch('tile_links.Map', return_value=m), patch('play_checks_map.PlayMap', return_value=SimpleNamespace(notes=[], links={})), \
                patch('play_checks_map.landing_tiles', return_value=[]), patch('buildings.survey', return_value=[building]), \
                patch('native_copy.level_actors', return_value=list(paths)), patch('native_copy.rebuild_order', return_value={}), \
                patch('native_copy.placed_pose', return_value=([300, 300, 192], [0, 0, 0])), \
                patch('native_copy.piece_box', return_value=[200, 500, 200, 500, 190, 194]), \
                patch('buildings.main_mesh', return_value=None), patch('native_copy.collides', return_value=True):
            for quick, mapped in [(True, True), (False, True), (True, False)]:
                run.manifest = dict(quick=quick)
                if mapped:
                    run.manifest['builtActors'] = mapping
                added.reverse()
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = mapmaker.main(['check', 'build', 'yard', '--only', 'floors', '--workspace', str(ws.root), '--json'])
                answer = json.loads(stdout.getvalue())
                self.assertEqual(code, 0, answer)
                findings = {r['actor']: r['message'] for r in answer['findings'] if r['code'] == 'two-floors'}
                self.assertEqual(set(findings), {a for a, _, _ in members})
                for i, name in names.items():
                    actor = bc.project_checks.short(paths[i])
                    self.assertIn((name if mapped else "the build's " + actor) + ' is on floors', findings[actor])
            run.manifest = dict(builtActors=mapping)
            self.assertEqual(bc.BuiltMap(run, rename={names[1]: 'Cabin'}).names[1], "the prefab's Cabin")

    def test_ufo_flags_and_commander_markers_come_from_the_build(self):
        ws = self.workspace()
        project = dict(buildings=[dict(name='Shed', kind='building', floors=[dict(boxes=[SHED['box']])])])
        run = SimpleNamespace(document=project, scene=None, upk=ws.root / 'Scout.upk',
                              run=SimpleNamespace(name='test', folder=ws.root),
                              label=lambda result: None, finish=lambda result, *args: result)
        ship = fx.building('XComBuildingVolume_0', [[672, 192, 0, 960, 576, 448]])
        ship['flags'] = dict(IsUfo=True)
        shed = dict(SHED, flags=dict(IsUfo=True))
        pods = {1: dict(bCommanderPod=True, Location=[300, 300, 8]),
                2: dict(bCommanderPod=True, Location=[800, 300, 8]),
                3: dict(bCommanderPod=True, Location=[0, 0, 8], bUse=False),
                4: dict(Location=[0, 0, 8])}
        package = SimpleNamespace(cls=lambda i: 'XComAlienPod', name=lambda i: 'XComAlienPod_%d' % i,
                                  effective=lambda i, k, default=None: pods[i].get(k, default))
        built = SimpleNamespace(run=run, p=package, tiles=fx.tiles(GROUND), notes=[], buildings=[ship, shed],
                                areas=[], starts=GROUND[:1], landing=[], live=set(pods), names={}, order={}, reach=set())

        def check():
            stdout = io.StringIO()
            with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                    patch.object(bc, 'BuiltMap', return_value=built), contextlib.redirect_stdout(stdout):
                self.assertEqual(mapmaker.main(['check', 'build', 'yard', '--only', 'start',
                                                '--workspace', str(ws.root), '--json']), 0)
            answer = json.loads(stdout.getvalue())
            return answer['data'], [r['code'] for r in answer['findings'] if r['level'] == 'warning']

        data, warnings = check()
        self.assertEqual([r['ufo'] for r in data['buildings']], [True, True])
        self.assertIn('building-ufo', warnings)
        self.assertEqual(data['commanderPods'][0]['volumes'], [SHED['name']])
        shed['flags']['IsUfo'] = False
        data, warnings = check()
        self.assertEqual([r['ufo'] for r in data['buildings']], [True, False])
        self.assertEqual(warnings, ['commander-outside-ufo'])
        self.assertEqual([r['volumes'] for r in data['commanderPods']], [[], [ship['name']]])
        pods[1]['Location'] = [704, 288, 8]
        self.assertEqual(check()[1], [])

    def test_startup_count_is_the_distinct_queue_even_when_more_tiles_are_in_reach(self):
        ws = self.workspace()
        run = SimpleNamespace(document={}, scene=None, upk=ws.root / 'Terrain.upk',
                              run=SimpleNamespace(name='test', folder=ws.root),
                              label=lambda result: None, finish=lambda result, *args: result)
        tiles = fx.tiles(GROUND)
        built = SimpleNamespace(run=run, tiles=tiles, notes=[], buildings=[], areas=[], starts=GROUND[:1],
                                landing=[], live={1}, names={}, order={t: i for i, t in enumerate(GROUND[:8])},
                                reach=set(GROUND))
        stdout = io.StringIO()
        with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                patch.object(bc, 'BuiltMap', return_value=built), contextlib.redirect_stdout(stdout):
            code = mapmaker.main(['check', 'build', 'yard', '--only', 'start', '--workspace', str(ws.root), '--json'])
        answer = json.loads(stdout.getvalue())
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['coverage']['tiles']['rebuildQueued'], 8)
        border = answer['data']['coverage']['tiles']['border']
        self.assertEqual(border['perLayer'], 44)
        self.assertEqual(border['keptByLayer'], [0] * 6)
        self.assertEqual(border['interior'], 0)
        self.assertIn('8 startup tiles', answer['summary'])

    def test_tactical_prefab_translation_leaves_vectors_alone(self):
        from tactical_commands import local_result
        r = local_result(dict(tile=[7,9,3], normal=[0,0,1], firingTile=[8,9,3],
                              location=[350,260,100], via=[9,9,3], links=[dict(action='plain', via=[[360,260,90]])]),
                         [7,8], [300,240,60])
        self.assertEqual([0,1,3], r['tile'])
        self.assertEqual([0,0,1], r['normal'])
        self.assertEqual([1,1,3], r['firingTile'])
        self.assertEqual([2,1,3], r['via'])
        self.assertEqual([50,20,40], r['location'])
        self.assertEqual([[60,20,30]], r['links'][0]['via'])

    def test_tactical_tile_uses_verified_workspace_build(self):
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Terrain.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)
        stdout = io.StringIO()
        with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                patch('tactical_commands.Grid.read') as read, contextlib.redirect_stdout(stdout):
            read.return_value.stops = {(3, 4, 0)}
            read.return_value.tile.return_value = dict(status='stop')
            code = mapmaker.main(['tactical', 'tile', 'yard', '3', '4', '0', '--workspace', str(ws.root), '--json'])
        self.assertEqual(code, 0, stdout.getvalue())
        self.assertEqual('stop', json.loads(stdout.getvalue())['data']['result']['status'])
        read.return_value.tile.assert_called_with((3, 4, 0), False)

    def test_tactical_summary_ignores_floor_flags_in_chunk_padding(self):
        from tactical_grid import Grid
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Terrain.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)
        # As on Temple Ship, the final two-level chunk extends one level above the grid.
        tiles = fx.tiles([(1, 1, 2)], dims=(3, 3, 3), flags={(1, 1, 3): fx.STOP})
        m = SimpleNamespace(dims=tiles.dims, corner=tiles.corner, static=tiles.flags, floor=tiles.floors,
                            cover={}, coverloc={})
        stdout = io.StringIO()
        with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                patch('package.Package'), patch('tile_links.Map', return_value=m), contextlib.redirect_stdout(stdout):
            code = mapmaker.main(['tactical', 'summary', 'yard', '--workspace', str(ws.root), '--json'])
        self.assertEqual(0, code, stdout.getvalue())
        summary = json.loads(stdout.getvalue())['data']['result']
        self.assertEqual((1, [0, 0, 1], [2]), (summary['floors'], summary['levels'], summary['floorLevels']))
        self.assertEqual('outside-grid', Grid(m).status((1, 1, 3)))
        m.static[0, 1, 2] = fx.STOP
        with self.assertRaisesRegex(ValueError, 'Missing floor record'):
            Grid(m)

    def test_tactical_pair_both_directions(self):
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Terrain.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)
        stdout = io.StringIO()
        with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                patch('tactical_commands.Grid.read') as read, contextlib.redirect_stdout(stdout):
            read.return_value.stops = {(3, 4, 0), (4, 4, 0)}
            read.return_value.row.return_value = dict(faces=[])
            code = mapmaker.main(['tactical', 'pair', 'yard', '--from', '3', '4', '0', '--to', '4', '4', '0',
                                  '--both-directions', '--occupied', '4', '4', '0', '--workspace', str(ws.root), '--json'])
        self.assertEqual(code, 0, stdout.getvalue())
        answer = json.loads(stdout.getvalue())['data']['result']
        self.assertEqual('no-shot', answer['effectiveCover'])
        self.assertEqual(answer['to'], answer['reverse']['from'])

    def test_tactical_pair_diagonal_cover(self):
        from tactical_grid import Grid
        import tile_rule
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Terrain.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)
        target = (5,3,0)
        tiles = fx.tiles([(x,3,0) for x in range(6)])
        grid = Grid(SimpleNamespace(dims=tiles.dims, corner=tiles.corner, static=tiles.flags, floor=tiles.floors,
                                    cover={target: tile_rule.DIAGONAL | 1}, coverloc={target: tiles.point(target)}))
        stdout = io.StringIO()
        with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                patch.object(Grid, 'read', return_value=grid), contextlib.redirect_stdout(stdout):
            code = mapmaker.main(['tactical', 'pair', 'yard', '--from', '0', '3', '0', '--to', '5', '3', '0',
                                  '--both-directions', '--workspace', str(ws.root), '--json'])
        self.assertEqual(code, 0, stdout.getvalue())
        shot = json.loads(stdout.getvalue())['data']['result']
        self.assertEqual(('clear', 'high', 'open'), (shot['los'], shot['effectiveCover'], shot['reverse']['coverReason']))

    def test_tactical_height_and_mobility_options(self):
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Terrain.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)
        def ask(command, *extra):
            stdout = io.StringIO()
            with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                    patch('tactical_commands.Grid.read') as read, contextlib.redirect_stdout(stdout):
                grid = read.return_value
                grid.dims = (10,10,6)
                grid.stops = {(3,4,0), (4,4,0)}
                grid.links = grid.flags = grid.cover = grid.locations = {}
                grid.point.side_effect = lambda t: (96*t[0], 96*t[1], 64*t[2])
                grid.status.return_value = 'no-floor'
                code = mapmaker.main(['tactical', command, 'yard', '--from', '3', '4', '0', *extra,
                                      '--workspace', str(ws.root), '--json'])
            self.assertEqual(code, 0, stdout.getvalue())
            return json.loads(stdout.getvalue())['data']['result']
        pair = ask('pair', '--to','4','4','0', '--from-lift','2', '--to-lift','1', '--both-directions')
        self.assertEqual('clear', pair['los'])
        self.assertEqual([3,4,2], pair['from'])
        self.assertEqual([4,4,1], pair['reverse']['from'])
        self.assertEqual([8, 28*64/96], ask('range', '--mobility','12')['budgets'])
        self.assertEqual(ask('range', '--mobility','13'), ask('range', '--mobility-tiles','8.6'))

    def test_tactical_range_and_route(self):
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Terrain.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)
        for op, options in [('scan',['--only','bottlenecks']), ('route',['--to','4','4','0']), ('range',['--budgets','1','2'])]:
            stdout = io.StringIO()
            with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                    patch('tactical_commands.Grid.read') as read, contextlib.redirect_stdout(stdout):
                grid = read.return_value
                grid.stops = {(3, 4, 0), (4, 4, 0)}
                grid.row.return_value = dict(faces=[])
                grid.links = {(3,4,0):[dict(to=(4,4,0),cost=1,action='plain')]}
                code = mapmaker.main(['tactical', op, 'yard', '--from', '3', '4', '0',
                                      '--workspace', str(ws.root), '--json', *options])
            self.assertEqual(code, 0, stdout.getvalue())
            reply = json.loads(stdout.getvalue())
            self.assertEqual(len(reply['data']['result']['tiles']), 0 if op == 'scan' else 2)
            self.assertIn({'range':'2 stops within','route':'cost 1.00','scan':'0 matches'}[op], reply['summary'])

    def test_tactical_movement_over_two_reopened_tiles(self):
        import tile_links
        from tactical_grid import Grid
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Yard.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)
        # The old car took the last three tiles. Only the last one is still occupied.
        tiles = fx.tiles([(0,y,0) for y in range(3)], stored={}, flags={(0,3,0):fx.OCCUPIED}, dims=(1,4,2))
        m = tile_links.Map.__new__(tile_links.Map)
        m.dims, m.corner, m.static, m.floor = tiles.dims, tiles.corner, tiles.flags, tiles.floors
        m.cover, m.coverloc, m.p = {}, {}, None
        grid = Grid(m)
        grid.world = SimpleNamespace()

        def ask(op, *options):
            stdout = io.StringIO()
            with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                    patch.object(Grid, 'read', return_value=grid), patch('native_copy.level_actors', return_value=[]), \
                    contextlib.redirect_stdout(stdout):
                code = mapmaker.main(['tactical', op, 'yard', '--from', '0', '0', '0', *options,
                                      '--workspace', str(ws.root), '--json'])
            self.assertEqual(code, 0, stdout.getvalue())
            return json.loads(stdout.getvalue())['data']['result']

        reach = ask('range', '--basis', 'predicted')
        self.assertEqual([(0,1), (1,1), (2,1)], [(r['cost'], r['band']) for r in reach['tiles']])
        route = ask('route', '--to', '0', '2', '0', '--basis', 'predicted')
        self.assertEqual([[0,0,0], [0,1,0], [0,2,0]], route['tiles'])
        self.assertEqual('unreachable', ask('route', '--to', '0', '2', '0', '--basis', 'stored')['status'])

    def test_tactical_ladder_replaces_first_drop_and_keeps_the_other_side(self):
        import numpy as np
        import play_checks
        import play_checks_map
        import tile_links
        from tactical_grid import Grid

        # A ladder now reaches a platform whose stored links still drop off both sides.
        foot, top, other = (0, 1, 0), (1, 1, 3), (2, 1, 0)
        tiles = fx.tiles([foot, top, other], stored={top: [fx.link(foot, DROP), fx.link(other, DROP)]})
        m = tile_links.Map.__new__(tile_links.Map)
        m.dims, m.corner, m.static, m.floor = tiles.dims, tiles.corner, tiles.flags, tiles.floors
        m.cover, m.coverloc, m.p = {}, {}, SimpleNamespace(cls=lambda actor: 'XComLadder')
        frame = np.eye(4)
        frame[:3, 3] = tiles.point(foot)
        grid = Grid(m)
        grid.world = SimpleNamespace()
        ws = self.workspace()
        run = SimpleNamespace(upk=ws.root / 'Yard.upk', label=lambda result: None,
                              manifest=dict(variant='Yard', buildId='A', files={}), finish=lambda result: result)

        def descent(*basis):
            stdout = io.StringIO()
            with patch.object(bc.project_checks, 'BuiltRun', return_value=contextlib.nullcontext(run)), \
                    patch.object(Grid, 'read', return_value=grid), contextlib.redirect_stdout(stdout):
                code = mapmaker.main(['tactical', 'route', 'yard', '--from', *map(str, top), '--to', *map(str, foot),
                                      *basis, '--workspace', str(ws.root), '--json'])
            self.assertEqual(code, 0, stdout.getvalue())
            return json.loads(stdout.getvalue())['data']['result']['legs'][0]['steps'][0]['action']

        with patch('native_copy.level_actors', return_value=[1]), \
                patch.object(tile_links.Predictor, 'ladder_frame', return_value=(frame, 192)):
            self.assertEqual('ClimbLadder', descent('--basis', 'predicted'))
            self.assertEqual('DropDown', descent())
            self.assertEqual('DropDown', descent('--basis', 'stored'))
            self.assertEqual([(other, 'DropDown'), (foot, 'ClimbLadder')],
                             [(e['to'], e['action']) for e in grid.predicted()[top]])
            play = play_checks_map.PlayMap(m, grid.world, m.p)
            self.assertEqual([(other, DROP), (foot, LADDER)], play.forward[top])
            self.assertEqual([LADDER], play.linked(foot, top))
            window = play_checks.Tiles.__new__(play_checks.Tiles)
            window.m, window.floors, window._world, window._links = m, {top: tiles.point(top)}, grid.world, None
            window.target = SimpleNamespace(p=m.p, notes=[])
            self.assertEqual({top}, set(window.links()))
            self.assertEqual(play.forward[top], [(e['to'], play_checks.kind_of(e)) for e in window.links()[top]])

    def test_a_map_with_no_build_is_unavailable(self):
        ws = self.workspace()
        (ws.maps / 'yard').mkdir(parents=True)
        (ws.maps / 'yard' / 'map.json').write_text('{"key": "yard", "id": "p1"}', encoding='utf-8')
        self.assertEqual(mapmaker.main(['check', 'build', 'yard', '--workspace', str(ws.root), '--json']), 4)

    def test_a_key_or_a_prefab(self):
        ws = self.workspace()
        self.assertEqual(mapmaker.main(['check', 'build', '--workspace', str(ws.root)]), 2)
        self.assertEqual(mapmaker.main(['check', 'build', 'yard', '--prefab', 'Shed', '--workspace', str(ws.root)]), 2)
        self.assertNotEqual(mapmaker.main(['check', 'build', '--prefab', 'Shed', '--workspace', str(ws.root)]), 0)

    def test_its_help_names_every_part(self):
        parser = mapmaker.parser()
        help_text = parser._subparsers._group_actions[0].choices['check']._subparsers._group_actions[0].choices['build'].format_help()
        self.assertIn('rebuildQueued', help_text)
        self.assertIn('coverage.tiles.border', help_text)
        self.assertIn('data.buildings[].ufo', help_text)
        self.assertIn('commander-outside-ufo', help_text)
        self.assertIn('builtActors', help_text)
        for part in bc.PARTS:
            self.assertIn(part, help_text)


if __name__ == '__main__':
    unittest.main()
