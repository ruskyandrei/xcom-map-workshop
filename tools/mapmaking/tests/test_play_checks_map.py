"""The play checks of a built map (play_checks_map.py): for each assertion an intent can make (rooms, doors, routes,
sight pairs, clearances) and for the landing, one sound case and one broken one, on made-up builds whose tiles and
links the game's own tile build and link step work out; the intent's form; then the readers on a real map of the
install, and a whole run on a real quick build, each skipping when the install (or the longer checks) are not there.
"""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

import checks_fixtures as fx
from command_results import Result
import play_checks_map as pm

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'tools' / 'lab'))
import labpaths  # noqa: E402

TRAINYARD, NO_TRAINYARD = labpaths.install_map('URB_Trainyard')
LONGER = os.environ.get('XCOM_PRE_RELEASE_TESTS')


def shed(closed=False, crates=True, wide=False):
    """A yard of 16 by 16 tiles: made ground, a shed of four walls round tiles 8 to 11 with a door in its south wall at
    tile 9 (also 10 when `wide`, none when `closed`), a crate 130 high at (4, 12), one 60 high at (4, 13).
    (PlayMap with no drawn geometry, the build)."""
    b = fx.Build(dims=(16, 16, 2))
    b.ground()
    t = fx.TILE
    if closed:
        b.wall(8 * t, 8 * t, 12 * t, 8 * t, name='South wall')
    else:
        b.wall(8 * t, 8 * t, 9 * t, 8 * t, name='South wall')
        b.wall((11 if wide else 10) * t, 8 * t, 12 * t, 8 * t, name='South wall')
    b.wall(8 * t, 12 * t, 12 * t, 12 * t, name='North wall')
    b.wall(8 * t, 8 * t, 8 * t, 12 * t, name='West wall')
    b.wall(12 * t, 8 * t, 12 * t, 12 * t, name='East wall')
    if crates:
        b.box('Tall crate', 'XComDestructibleActor', [4 * t + 3, 12 * t + 3, 3], [5 * t - 3, 13 * t - 3, 130])
        b.box('Low crate', 'XComDestructibleActor', [4 * t + 3, 13 * t + 3, 3], [5 * t - 3, 14 * t - 3, 60])
    return b


def play_of(b, drawn=None):
    loaded = b.bake()
    names = {pc.actor: pc.name for pc in loaded.world.pieces}
    return pm.PlayMap(fx.tiles_map(loaded), loaded.world, None, (lambda: drawn) if drawn is not None else None, names)


def pipe(lo, hi):
    """Drawn geometry: a box's two faces' triangles across lo..hi (a pipe standing where it should not)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return [[[x0, y0, z0], [x1, y1, z0], [x1, y1, z1]], [[x0, y0, z0], [x1, y1, z1], [x0, y0, z1]]]


def scene_with_pipe(lo, hi):
    import geometry
    s = geometry.Scene.made_up({'Pipe': pipe(lo, hi)})
    s.pieces[0].actor = 999
    return s


def run(play, intent, document=None):
    result = Result('check play', 'made')
    pm.check_play(result, play, document or {'landingZones': []}, fx.scene(dims=(16, 16, 2)), intent)
    return result


def codes(result, level=None):
    return [f['code'] for f in result.findings if level is None or f['level'] == level]


def first(result, code):
    return next((f['message'] for f in result.findings if f['code'] == code), None)


class TacticalAssertions(unittest.TestCase):
    def test_pairs_are_optional_and_independent_of_geometry_sight(self):
        play = play_of(shed())
        for f in play.m.floor.values():
            f['links'] = []
        entry = {'from': [2, 2, 0], 'to': [3, 2, 0], 'los': 'clear', 'effectiveCover': 'none'}
        self.assertNotIn('pairs', run(play, {}).data['coverage'])
        result = run(play, {'pairs': [entry]})
        self.assertEqual(result.data['coverage']['pairs']['checked'], 1)
        self.assertNotIn('pair', codes(result))
        self.assertIn('pair', codes(run(play, {'pairs': [dict(entry, los='blocked')]})))
        self.assertIn('pair-unresolved', codes(run(play, {'pairs': [dict(entry, to=[-1,0,0])]})))


class Rooms(unittest.TestCase):
    INTENT = {'start': [2, 2, 0], 'rooms': [{'name': 'shed', 'tiles': [8, 8, 11, 11, 0]}]}

    def test_a_room_reached_through_its_door(self):
        r = run(play_of(shed()), self.INTENT)
        self.assertEqual(codes(r, 'error'), [])
        self.assertIn('all 16 destinations reached', next(f['message'] for f in r.findings if f['code'] == 'room'))
        self.assertEqual(r.data['coverage']['rooms'], dict(declared=1, checked=1))

    def test_a_room_with_no_way_in(self):
        r = run(play_of(shed(closed=True)), self.INTENT)
        self.assertEqual(codes(r, 'error'), ['room-unreached'])
        self.assertIn('16 of its 16 destinations', first(r, 'room-unreached'))

    def test_a_room_with_no_floor_and_no_rooms_at_all(self):
        r = run(play_of(shed()), {'start': [2, 2, 0], 'rooms': [{'name': 'crate', 'tiles': [[4, 12, 0]]}]})
        self.assertEqual(codes(r, 'error'), ['room-empty'])
        r = run(play_of(shed()), {'start': [2, 2, 0]})
        self.assertIn('no-rooms', codes(r, 'skipped'))


class Doors(unittest.TestCase):
    def test_map_review_example_catches_loss_of_one_lane_in_a_reachable_room(self):
        page = Path(__file__).resolve().parents[1] / 'map-review' / 'references' / 'field-checks.md'
        example = json.loads(page.read_text(encoding='utf-8').split('```json\n', 1)[1].split('```', 1)[0])
        clear = run(play_of(shed(wide=True)), example)
        self.assertEqual(codes(clear, 'error'), [], clear.findings)
        self.assertEqual(clear.data['coverage']['doors']['declared'], 2)
        narrowed = run(play_of(shed()), example)
        # Both directions through B fail. The room and round trip through A still pass.
        self.assertCountEqual(codes(narrowed, 'error'), ['door-no-link', 'clearance-no-link'] * 2)
        self.assertIn('B approach', first(narrowed, 'clearance-no-link'))
        # A crate one step inside leaves both thresholds working. Only the clearance catches it.
        furnished, t = shed(wide=True), fx.TILE
        furnished.box('Case', 'XComDestructibleActor', [10 * t + 3, 9 * t + 3, 3], [11 * t - 3, 10 * t - 3, 130])
        blocked = run(play_of(furnished), example)
        self.assertEqual(codes(blocked, 'error'), ['clearance-not-destination'])
        self.assertIn('B approach', first(blocked, 'clearance-not-destination'))

    def test_a_door_links_both_ways(self):
        r = run(play_of(shed()), {'doors': [{'name': 'shed door', 'a': [9, 7, 0], 'b': [9, 8, 0]}]})
        self.assertEqual(codes(r, 'error'), [])

    def test_no_link_through_a_wall(self):
        r = run(play_of(shed()), {'doors': [{'name': 'not a door', 'a': [10, 7, 0], 'b': [10, 8, 0]}]})
        self.assertEqual(codes(r, 'error'), ['door-no-link', 'door-no-link'])
        self.assertIn('the walking sweep between them meets South wall', first(r, 'door-no-link'))

    def test_drawn_geometry_across_the_opening_is_to_judge(self):
        t = fx.TILE
        drawn = scene_with_pipe([9 * t + 40, 8 * t - 30, 20], [9 * t + 56, 8 * t + 30, 200])
        r = run(play_of(shed(), drawn), {'doors': [{'name': 'shed door', 'a': [9, 7, 0], 'b': [9, 8, 0]}]})
        self.assertEqual((codes(r, 'error'), codes(r, 'judge')), ([], ['door-tight']))
        self.assertIn('Pipe', first(r, 'tight') or first(r, 'door-tight'))


class Routes(unittest.TestCase):
    def test_both_ways(self):
        r = run(play_of(shed()), {'rooms': [{'name': 'shed', 'tiles': [8, 8, 11, 11, 0]}],
                                  'routes': [{'name': 'in', 'from': [2, 2, 0], 'to': 'room:shed'}]})
        notes = [f['message'] for f in r.findings if f['code'] == 'route']
        self.assertEqual(len(notes), 2)
        self.assertIn('in 8 moves', notes[0])

    def test_by_way_of_places_and_the_cover_along_the_way(self):
        # two routes between the same ends are told apart by what they pass: the straight one, and one round by the
        # crates; each says its moves and the cover of its tiles, and lists its tiles in the answer's data
        import cover_checks
        b = shed()
        loaded = b.bake()
        built = cover_checks.Built(loaded=loaded, poses={})
        play = pm.PlayMap(fx.tiles_map(loaded), loaded.world, None, None, {})
        view = built.view()
        result = Result('check play', 'made')
        intent = {'routes': [{'name': 'straight', 'from': [2, 2, 0], 'to': [2, 14, 0], 'oneWay': True},
                             {'name': 'by the crates', 'from': [2, 2, 0], 'via': [[5, 12, 0]], 'to': [2, 14, 0], 'oneWay': True}]}
        coverage = pm.check_play(result, play, {'landingZones': []}, fx.scene(dims=(16, 16, 2)), intent,
                                 cover=lambda tile: cover_checks.tile_cover(built, view, tile))
        self.assertEqual(codes(result, 'error'), [])
        straight, round_ = coverage['routes']['ways']
        self.assertEqual((straight['moves'], straight['tiles'][0], straight['tiles'][-1]), (12, [2, 2, 0], [2, 14, 0]))
        self.assertGreater(round_['moves'], straight['moves'])
        self.assertIn([5, 12, 0], round_['tiles'])
        self.assertEqual(sum(round_['cover'].values()), len(round_['tiles']))
        self.assertGreater(round_['cover']['full cover'], 0)          # (beside the tall crate)
        self.assertEqual(straight['cover']['full cover'], 0)
        notes = [f['message'] for f in result.findings if f['code'] == 'route']
        self.assertIn('by way of tile [5, 12, 0] in 15 moves; its 16 tiles: 1 full cover, 2 low cover, 13 no cover', notes[1])
        # a place it passes that can't be reached fails the route, and names the stretch
        r = run(play_of(shed(closed=True)), {'routes': [{'name': 'through', 'from': [2, 2, 0], 'via': [[9, 9, 0]], 'to': [2, 14, 0],
                                                         'oneWay': True}]})
        self.assertEqual(codes(r, 'error'), ['route-none'])
        self.assertEqual(pm.entry_problem('routes', {'from': 'landing', 'to': [1, 1, 0], 'via': 'landing'}),
                         'a route\'s via is a list of places, in the order they are passed')

    def test_each_climb_drop_and_door_is_named_by_its_tiles(self):
        # (before, a note said "by ClimbOnto x1" with no tile: which climb, of how many, could not be found)
        b = shed()
        t = fx.TILE
        b.box('Platform', 'XComDestructibleActor', [13 * t + 3, 3 * t + 3, 3], [14 * t - 3, 4 * t - 3, 64])
        r = run(play_of(b), {'routes': [{'name': 'onto', 'from': [13, 1, 0], 'to': [13, 3, 1], 'oneWay': True}]})
        self.assertEqual(codes(r, 'error'), [])
        self.assertTrue(first(r, 'route').endswith('in 2 moves, by ClimbOnto [13, 2, 0] to [13, 3, 1]'), first(r, 'route'))
        [way] = r.data['coverage']['routes']['ways']
        self.assertEqual(way['links'], [dict(kind='ClimbOnto', at=[13, 2, 0], to=[13, 3, 1])])
        # a long way's links are named up to a bound, how many more said; the data holds them all
        links = [('DropDown', (k, 0, 1), (k + 1, 0, 0)) for k in range(pm.LINKS_SAID + 2)]
        self.assertTrue(pm.links_words(links).endswith('DropDown [7, 0, 1] to [8, 0, 0], and 2 more'), pm.links_words(links))
        self.assertEqual(pm.links_words([]), '')

    def test_no_way_and_one_way(self):
        play = play_of(shed(closed=True))
        r = run(play, {'routes': [{'name': 'in', 'from': [2, 2, 0], 'to': [9, 9, 0]}]})
        self.assertEqual(codes(r, 'error'), ['route-none', 'route-none'])
        self.assertIn('tiles short', first(r, 'route-none'))
        r = run(play, {'routes': [{'name': 'across', 'from': [2, 2, 0], 'to': [6, 6, 0], 'oneWay': True}]})
        self.assertEqual(codes(r, 'error'), [])
        self.assertEqual(len([f for f in r.findings if f['code'] == 'route']), 1)

    def test_a_place_that_is_no_destination(self):
        r = run(play_of(shed()), {'routes': [{'name': 'onto', 'from': [2, 2, 0], 'to': [4, 12, 0]}]})
        self.assertEqual(codes(r, 'error'), ['route-empty'])


class Sight(unittest.TestCase):
    def test_a_tall_crate_hides_a_low_one_does_not_when_standing(self):
        play = play_of(shed())
        ok = {'sight': [{'from': [2, 12, 0], 'to': [6, 12, 0], 'sees': False},
                        {'from': [2, 13, 0], 'to': [6, 13, 0], 'sees': True},
                        {'from': [2, 13, 0], 'to': [6, 13, 0], 'sees': False, 'eye': 'crouching'}]}
        r = run(play, ok)
        self.assertEqual(codes(r, 'error'), [])
        self.assertEqual(r.data['coverage']['sight'], dict(declared=3, checked=3))
        broken = {'sight': [{'name': 'over the tall crate', 'from': [2, 12, 0], 'to': [6, 12, 0], 'sees': True}]}
        r = run(play, broken)
        self.assertEqual(codes(r, 'error'), ['sight'])
        self.assertIn('meets Tall crate', first(r, 'sight'))
        r = run(play, {'sight': [{'from': [4, 12, 0], 'to': [6, 12, 0], 'sees': True}]})
        self.assertEqual(codes(r, 'error'), ['sight-no-floor'])


class Clearances(unittest.TestCase):
    def test_a_clear_way_and_a_filled_tile(self):
        play = play_of(shed())
        r = run(play, {'clearances': [{'name': 'lane', 'tiles': [[2, 5, 0], [3, 5, 0], [4, 5, 0]]}]})
        self.assertEqual(codes(r, 'error') + codes(r, 'judge'), [])
        r = run(play, {'clearances': [{'name': 'lane', 'tiles': [[3, 12, 0], [4, 12, 0], [5, 12, 0]]}]})
        self.assertEqual(codes(r, 'error'), ['clearance-not-destination'])

    def test_a_tight_space_is_to_judge(self):
        t = fx.TILE
        drawn = scene_with_pipe([3 * t + 30, 5 * t, 20], [3 * t + 40, 6 * t, 200])
        r = run(play_of(shed(), drawn), {'clearances': [{'name': 'lane', 'tiles': [[2, 5, 0], [3, 5, 0], [4, 5, 0]]}]})
        self.assertEqual((codes(r, 'error'), codes(r, 'judge')), ([], ['tight']))
        self.assertIn('Pipe', first(r, 'tight') or first(r, 'door-tight'))

    def test_no_link_between_neighbours(self):
        r = run(play_of(shed()), {'clearances': [{'name': 'through the wall', 'tiles': [[10, 7, 0], [10, 8, 0]]}]})
        self.assertEqual(codes(r, 'error'), ['clearance-no-link', 'clearance-no-link'])


class Landing(unittest.TestCase):
    def zone(self, x, y):
        return {'landingZones': [{'id': 'start-1', 'location': [x, y, 64.0], 'direction': 'east', 'kind': 'normal', 'ew': True}]}

    def test_the_squad_stands_on_floor_and_reaches_the_map(self):
        r = run(play_of(shed(closed=True, crates=False)), None, self.zone(1200, 400))
        self.assertEqual(codes(r, 'error'), [])
        land = r.data['coverage']['landing']
        self.assertEqual((land['spots'], land['onFloor']), (6, 6))
        self.assertEqual(land['unreached'], 16)             # the closed shed's floor
        self.assertEqual(codes(r, 'judge'), ['unreached'])
        self.assertIn('no-intent', codes(r, 'skipped'))

    def test_an_intact_map_inherits_its_original_landing(self):
        from unittest.mock import patch
        only = self.zone(1200, 400)['landingZones'][0]
        with patch('spawns.own_landings', return_value=[dict(zone=only)]):
            result = run(play_of(shed()), None, dict(mode='edit'))
            self.assertEqual(result.data['coverage']['landing']['onFloor'], 6)

    def test_a_second_landing_cannot_hide_a_sealed_half(self):
        b = fx.Build(dims=(16, 16, 2))
        b.ground()
        b.wall(768, 0, 768, 1536, name='Divider')
        graph = play_of(b)
        zones = self.zone(720, 624)
        zones['landingZones'].append(dict(self.zone(1440, 624)['landingZones'][0], id='start-2', ew=False))
        room = dict(name='exit', tiles=[12, 10, 13, 11, 0])
        route = {'from': 'landing', 'to': 'room:exit'}
        intent = dict(rooms=[room], routes=[route])
        result = run(graph, intent, zones)
        self.assertIn('room-unreached', codes(result, 'error'))
        self.assertIn('route-none', codes(result, 'error'))
        land = result.data['coverage']['landing']
        self.assertEqual([z['reached'] for z in land['byZone']], [128, 128])
        self.assertEqual(land['reached'], 0)
        room['from'] = route['from'] = 'landing:2'
        self.assertFalse(codes(run(graph, intent, zones), 'error'))
        route['from'] = 'landing:3'
        self.assertIn('route-place', codes(run(graph, intent, zones), 'error'))

    def test_a_landing_off_the_floor(self):
        r = run(play_of(shed()), None, self.zone(4000, 400))
        self.assertEqual(set(codes(r, 'error')), {'landing-no-floor'})

    def test_routes_from_the_landing(self):
        intent = {'rooms': [{'name': 'shed', 'tiles': [8, 8, 11, 11, 0]}]}       # (the start: the landing)
        r = run(play_of(shed()), intent, self.zone(1200, 400))
        self.assertEqual(codes(r, 'error'), [])
        self.assertIn('from the landing', next(f['message'] for f in r.findings if f['code'] == 'room'))
        r = run(play_of(shed()), intent)
        self.assertIn('room-no-start', codes(r, 'skipped'))


class Intent(unittest.TestCase):
    def test_its_form(self):
        found, start, bad, unknown = pm.read_intent({
            'start': [1, 1, 0], 'spawns': [], 'rooms': [{'name': 'a', 'tiles': [0, 0, 2, 2, 0]}, {'tiles': [0, 0, 1, 1, 0]}],
            'doors': [{'a': [0, 0, 0]}], 'sight': [{'from': [0, 0, 0], 'to': [1, 1, 0], 'sees': 'yes'}],
            'routes': {'from': 'landing'}, 'clearances': [{'tiles': [[0, 0, 0]]}]})
        self.assertEqual((start, unknown), ([1, 1, 0], ['spawns']))
        self.assertEqual(sorted(found), ['clearances', 'rooms'])
        self.assertEqual(sorted(kind for kind, _, _ in bad), ['doors', 'rooms', 'routes', 'sight'])

    def test_what_it_cannot_check_is_said(self):
        r = run(play_of(shed()), {'spawns': [], 'doors': [{'name': 'half', 'a': [9, 7, 0]}]})
        self.assertEqual(codes(r, 'error'), ['intent-bad'])
        self.assertIn('intent-unknown', codes(r, 'skipped'))
        self.assertEqual(r.outcome(), 'failed')

    def test_tiles_and_places(self):
        self.assertEqual(pm.tile_set([1, 1, 2, 2, 0]), [(1, 1, 0), (1, 2, 0), (2, 1, 0), (2, 2, 0)])
        self.assertEqual(pm.tile_set([[1, 1, 0], [3, 3, 1]]), [(1, 1, 0), (3, 3, 1)])
        self.assertIsNone(pm.tile_set([1, 1, 0]))
        places = pm.Places(play_of(shed()), None, None, [])
        with self.assertRaises(ValueError):
            places.tiles('room:none')
        with self.assertRaises(ValueError):
            places.tiles('landing')
        self.assertEqual(places.tiles({'tiles': [1, 1, 1, 2, 0]})[0], [(1, 1, 0), (1, 2, 0)])

    def test_boxed_triangles(self):
        tris = np.array(pipe([0, 0, 0], [10, 0, 10]))
        self.assertTrue(pm.boxed(tris, np.array([-1, -1, -1.0]), np.array([5, 1, 5.0])).any())
        self.assertFalse(pm.boxed(tris, np.array([20, -1, -1.0]), np.array([30, 1, 5.0])).any())
        self.assertFalse(pm.boxed(tris, np.array([0, 2, 0.0]), np.array([10, 4, 10.0])).any())


@unittest.skipUnless(TRAINYARD and TRAINYARD.exists(), NO_TRAINYARD)
class RealMap(unittest.TestCase):
    """The readers on a map of the install as a built map: its tiles, links with its ladders, drawn geometry, cover."""

    @classmethod
    def setUpClass(cls):
        import cover_checks
        import tile_links
        cls.built = cover_checks.Built(TRAINYARD)

        def drawn():
            import geometry
            return geometry.read_scene(cls.built.p)
        cls.play = pm.PlayMap(tile_links.Map(cls.built.p), cls.built.world, cls.built.p, drawn)

    def test_links_ladders_and_reach(self):
        play = self.play
        self.assertGreater(len(play.stops), 1000)
        self.assertEqual(play.notes, [])
        ladders = [k for out in play.forward.values() for _, k in out if k == 4]
        self.assertGreater(len(ladders), 0)
        start = min(t for t in play.stops if t[2] == 0)
        reached = play.walk([start])
        self.assertGreater(len(reached), len(play.stops) // 2)
        self.assertGreater(len(play.walk([start], backward=True)), len(play.stops) // 2)

    def test_cover_and_geometry(self):
        import cover_checks
        plan = cover_checks.cover_plan(self.built, [0], (10, 10, 20, 20))[0]
        self.assertEqual(len(plan), 121)
        self.assertTrue(set(plan.values()) <= set('.lH#'))
        t = next(t for t in sorted(self.play.stops) if t[2] == 0)
        self.assertIsInstance(self.play.in_the_way(t), list)
        self.assertTrue(cover_checks.why_tile(self.built, t)[0].startswith('tile '))


@unittest.skipUnless(LONGER, 'the whole run on a real quick build (a workspace, an export, a page, a build: minutes) is '
                     'a pre-release check: run_tests.py --pre-release sets XCOM_PRE_RELEASE_TESTS')
@unittest.skipUnless(TRAINYARD and TRAINYARD.exists(), NO_TRAINYARD)
class RealBuild(unittest.TestCase):
    """A yard made in a scratch workspace, built quick and checked by every command, and broken on purpose."""

    GENERATOR = '''
TILE = 96


def generate(ctx):
    d = ctx.doc
    ground = ctx.sources.look('ground', 'Concrete A')
    brick = ctx.sources.look('wall', 'Core 256 Facade')
    d.ground(ground, 'patch', d.x(0), d.y(0), d.z(0), d.dimensions[0] * TILE, d.dimensions[1] * TILE)
    crate = ctx.sources.actor('URB_Trainyard', 'XComDestructibleActor_198')
    d.at_tile(crate, 20, 20, tag='crate')
    blocked = d.at_tile(crate, 18, 25, tag='crate')
    d.cover('low', d.x(18), d.y(25), d.z(0), TILE, TILE, [0, 64], on=blocked, tag='crate block')
    door = [dict(x0=2 * TILE, x1=3 * TILE, z0=0, z1=200)]
    d.wall(brick, d.x(28), d.y(15), 0, 0, 6 * TILE, openings=door, tag='shed wall')
    d.wall(brick, d.x(34), d.y(15), 0, 90, 5 * TILE, tag='shed wall')
    d.wall(brick, d.x(34), d.y(20), 0, 180, 6 * TILE, tag='shed wall')
    d.wall(brick, d.x(28), d.y(20), 0, 270, 5 * TILE, tag='shed wall')
    BROKEN
    ctx.intent(rooms=[dict(name='shed', tiles=[28, 15, 33, 19, 0])],
               doors=[dict(name='shed door', a=[30, 14, 0], b=[30, 15, 0])])
'''

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='mm-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.ws = self.root / 'ws'
        self.mapmaker = [sys.executable, '-B', str(REPO / 'tools' / 'mapmaking' / 'mapmaker.py')]

    def mm(self, *argv, ok=(0, 1)):
        done = subprocess.run(self.mapmaker + list(argv) + ['--workspace', str(self.ws), '--json'], capture_output=True,
                              text=True, encoding='utf-8', errors='replace', timeout=3600)
        self.assertIn(done.returncode, ok, done.stdout[-2000:] + done.stderr[-2000:])
        return json.loads(done.stdout)

    def test_a_yard_checked_and_broken(self):
        self.mm('init', str(self.ws), ok=(0,))
        self.addCleanup(lambda: subprocess.run(self.mapmaker + ['server', 'stop', '--workspace', str(self.ws)], capture_output=True))
        self.mm('server', 'start', ok=(0,))
        self.mm('prepare', 'URB_Trainyard', '--no-library', ok=(0,))
        self.mm('new', 'URB_Trainyard', 'Check Yard', '--key', 'yard', ok=(0,))
        gen = self.ws / 'maps' / 'yard' / 'generator.py'
        gen.write_text(self.GENERATOR.replace('BROKEN', 'pass'), encoding='utf-8', newline='\n')
        self.mm('generate', 'yard', ok=(0,))
        self.assertEqual(self.mm('check', 'project', 'yard')['status'], 'ok')
        self.mm('build', 'yard', '--quick', ok=(0,))
        cover = self.mm('check', 'cover', 'yard')
        self.assertEqual((cover['status'], cover['data']['coverage']['rule']['judged']), ('ok', 2))
        play = self.mm('check', 'play', 'yard')
        self.assertEqual(play['status'], 'ok', play['findings'])
        self.assertEqual(play['data']['coverage']['rooms'], dict(declared=1, checked=1))
        self.assertEqual(self.mm('cover', 'map', 'yard', '--level', '0')['status'], 'ok')
        preview = self.mm('tactical', 'summary', 'yard', ok=(0,))['data']
        self.assertTrue(preview['current'])
        self.assertEqual('quick', preview['source']['mode'])
        shot = self.mm('tactical', 'pair', 'yard', '--from', '6','5','0', '--to', '4','5','0',
                       '--both-directions', ok=(0,))['data']['result']
        self.assertEqual('clear', shot['los'])
        self.assertEqual('clear', shot['reverse']['los'])
        broken = ("d.at_tile(crate, 20, 20, tag='second crate')\n"
                  "    d.at_tile(crate, 30, 14, tag='crate in the door')\n"
                  "    d.cover('low', d.x(24) + 20, d.y(25), d.z(0), TILE, TILE, [0, 64], on=d.at_tile(crate, 24, 25))\n"
                  "    d.at_tile(crate, 26, 26, z=d.z(0) + 80, tag='floating crate')")
        gen.write_text(self.GENERATOR.replace('BROKEN', broken), encoding='utf-8', newline='\n')
        self.mm('generate', 'yard', ok=(0,))
        project = self.mm('check', 'project', 'yard')
        found = {f['code'] for f in project['findings'] if f['level'] == 'error'}
        self.assertEqual(found, {'overlap', 'door-blocked', 'block-off-grid', 'floats'})
        self.mm('build', 'yard', '--quick', ok=(0,))
        play = self.mm('check', 'play', 'yard')
        self.assertIn('door-no-link', {f['code'] for f in play['findings']})


if __name__ == '__main__':
    unittest.main()
