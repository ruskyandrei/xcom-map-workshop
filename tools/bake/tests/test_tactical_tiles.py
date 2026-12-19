"""Regression cases for the static preview. The game alone can confirm unit outcomes."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import paths
paths.use('shapes', 'bake', 'upk', 'viewer')
from tactical_grid import Grid
from tactical_queries import query
import tile_flank

from tactical_fixtures import crossing, grid, tile_links, tile_rule
import tile_sight


class TacticalReference(unittest.TestCase):
    def test_corner_and_crossing(self):
        m = crossing()
        t = (3, 4, 0)
        self.assertEqual(['N', 'E'], [e['name'] for e in tile_rule.TABLE if m.cover[t] & e['cover']])
        self.assertTrue(m.static[6, 4, 0] & tile_links.RAMP)
        self.assertTrue(m.cover[5, 4, 0] & tile_rule.DIAGONAL)
        self.assertEqual([9, 2, 4, 5], [l['types'][0] for row in m.floor.values()
                                       for l in row['links'] if l['types']])
        self.assertFalse(m.floor[9, 4, 0]['links'])

    def test_floor_export_keeps_its_qualified_name(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        m = grid()
        t = (1,1,0)
        actor = 'Level.Deck'
        m.p = SimpleNamespace(name=lambda i: actor)
        m.floor[t]['actor'] = 5
        g = Grid(m)
        g.world = Mock(pieces=[], overlaps=Mock(return_value=[]))
        g.rebuilt = {}
        with patch('native_copy.placed_pose', return_value=((1,2,3),(0,0,0))), \
                patch('tile_rule.direction', return_value=None):
            row = query(g,dict(op='tile', tile=t, explain=True))
        self.assertEqual((1,2,3),row['poses'][row['floorActor']]['location'])

    def test_floor_list_includes_layers_without_stops(self):
        m = crossing()
        for t in ((7,4,3),(8,4,3)):
            m.static[t] |= tile_links.OCCUPIED
        g = Grid(m)
        self.assertEqual(0, g.summary()['levels'][3])
        self.assertEqual([0,3], g.summary()['floorLevels'])
        self.assertEqual('occupied', g.level(3)[0]['status'])

    def test_window_then_wall(self):
        m = grid()
        m.static[3, 4, 0] |= 0x100
        a, b = (3, 4, 1), (4, 4, 1)
        self.assertTrue(tile_sight.sees(m.static, m.dims, a, b))
        m.static[a] = 0x100
        self.assertFalse(tile_sight.sees(m.static, m.dims, a, b))


class TacticalPairs(unittest.TestCase):
    def setUp(self):
        m = self.m = grid()
        self.b = (5, 3, 0)
        m.cover[self.b] = 1 | 4 | 64
        self.grid = Grid(m)

    def shot(self, a, **options):
        return query(self.grid, {'op':'pair', 'from':a, 'to':self.b, **options})

    def test_corner_and_unchanged_target(self):
        for a, height, face in [((4,10,0),'high','N'), ((0,4,0),'low','E'), ((2,6,0),'high','N')]:
            answer = self.shot(a, bothDirections=True)
            self.assertEqual((height, face), (answer['effectiveCover'], answer['selectedFace']))
            self.assertEqual('open', answer['reverse']['coverReason'])
            self.assertEqual(self.b, answer['to'])
        self.assertIn('pawn-offset-may-change-height', answer['uncertainties'])
        self.assertEqual('flanked', self.shot((6,2,0))['coverReason'])
        self.assertTrue(self.shot((6,2,0))['possiblePointBlank'])
        self.assertFalse(self.shot((6,1,0))['possiblePointBlank'])

    def test_only_one_lean_available(self):
        a = (9,3,0)
        self.m.cover[a] = 4 | 0x400
        self.m.static[9,3,1] = 0x80
        self.assertEqual('left', self.shot(a)['shooterLean'])
        blocked = self.shot(a, occupied=[9,4,0])
        self.assertEqual('blocked', blocked['los'])
        self.assertEqual('no-shot', blocked['effectiveCover'])
        self.assertIsNone(blocked['firingTile'])
        self.assertTrue(blocked['blocker']['leaving'])

    def test_airborne_offsets_change_the_actual_sight_and_remove_ground_cover(self):
        a = (9,3,0)
        self.m.static[9,3,1] = 0x80
        self.assertEqual('blocked', self.shot(a)['los'])
        air = self.shot(a, fromLift=2, bothDirections=True)
        self.assertEqual(('clear', (9,3,2), (9,3,3)), (air['los'], air['from'], air['origins'][0]['eye']))
        self.assertEqual(air['from'], air['reverse']['to'])
        self.assertEqual('open', air['reverse']['coverReason'])
        self.assertEqual([], air['reverse']['targetFaces'])
        both = self.shot(a, fromLift=2, toLift=1)
        self.assertEqual((5,3,1), both['to'])
        self.assertEqual('none', both['effectiveCover'])
        self.assertEqual('none', both['shooterLean'])
        self.assertEqual('blocked', self.shot(a)['los'])
        for lift in (-1, 5, 1.1, True):
            with self.assertRaises(ValueError): self.shot(a, toLift=lift)
        self.m.static[5,3,2] = tile_links.OCCUPIED
        self.assertEqual('occupied-level', self.shot(a, toLift=2)['coverReason'])

    def test_trace_keeps_fast_result(self):
        for src in [(1,1,0), (0,2,4)]:
            for dst in [(2,1,4), (0,2,0), (1,0,1)]:
                for flags in [{}, {src: 0x1f80}, {dst: 0x1f80}]:
                    self.assertEqual(tile_sight.walk(flags, src, dst), tile_sight.walk(flags, src, dst, []))

    def test_unknown_and_range(self):
        self.assertEqual('outside-range', self.shot((23,3,0))['los'])
        self.assertEqual('unknown', self.shot((3,4,0), profile='flying')['los'])

    def test_diagonal_cover_protects_only_its_facing_side(self):
        self.m.cover[self.b] = tile_rule.DIAGONAL | 1 | 0x10
        shot = self.shot((0,3,0), bothDirections=True)
        self.assertEqual(('clear', 'low', 'N'), (shot['los'], shot['effectiveCover'], shot['selectedFace']))
        self.assertEqual('open', shot['reverse']['coverReason'])
        self.assertEqual('flanked', self.shot((10,3,0))['coverReason'])
        self.assertEqual('outside-range', self.shot((23,3,0))['los'])
        self.assertEqual('open', self.shot((0,3,0), toLift=1)['coverReason'])
        self.m.cover[self.b] = tile_rule.DIAGONAL
        self.m.coverloc.pop(self.b)
        self.assertEqual('open', self.shot((0,3,0))['coverReason'])

    def test_diagonal_lean_and_target_sample_use_the_same_neighbour(self):
        # N diagonal faces -X,+Y. Its left lean crosses +Y, retaining the N-left mask.
        self.m.cover[self.b] = tile_rule.DIAGONAL | 1 | 0x100
        self.m.static[5,3,1] = 0x80
        shot = self.shot((0,3,0), bothDirections=True)
        self.assertEqual(('clear', 'high'), (shot['los'], shot['effectiveCover']))
        back = shot['reverse']
        self.assertFalse(back['standingVisible'])
        self.assertEqual(('left', (5,4,0), 0x10), (back['shooterLean'], back['firingTile'], back['origins'][1]['mask']))
        blocked = self.shot((0,3,0), bothDirections=True, occupied=[5,4,0])
        for result in (blocked, blocked['reverse']):
            self.assertEqual(('blocked', 'no-shot'), (result['los'], result['effectiveCover']))

    def test_diagonal_flank_uses_the_lateral_vector_not_the_eye_tile_step(self):
        self.m.cover[self.b] = 1
        a = (12,4,0)
        self.m.cover[a] = tile_rule.DIAGONAL | 1
        self.assertEqual('high', self.shot(a)['effectiveCover'])
        # The right lean looks from -X, but the flank point also moves 100/sqrt(2) towards -Y.
        self.m.cover[a] |= 0x1000
        shot = self.shot(a)
        self.assertEqual(('flanked', 'right', (11,4,0)), (shot['coverReason'], shot['shooterLean'], shot['firingTile']))

    def test_diagonal_faces_sharing_an_eye_tile_keep_the_first_mask(self):
        a = (5,1,0)
        self.m.cover[a] = tile_rule.DIAGONAL | 1 | 0x100 | 8 | 0x8000
        _, left_n, _, _, right_w = self.shot(a)['origins']
        self.assertEqual(left_n['eye'], right_w['eye'])
        self.assertTrue(left_n['available'])
        self.assertEqual('duplicate-source', right_w['reason'])

    def test_default_sight_along_an_open_lane(self):
        # EXP-167. At 27 metres both distances pass the outer 3D radius test,
        # but the visibility map stops before the 18th tile.
        g = Grid(grid())
        request = {'op':'pair', 'from':(17,0,0), 'to':(0,0,0)}
        near = query(g, request)
        self.assertEqual(('clear', 'open'), (near['los'], near['coverReason']))
        request['from'] = (18,0,0)
        far = query(g, request)
        self.assertLess(far['distance'], far['outerRadius'])
        self.assertEqual(('outside-range', 'no-shot'), (far['los'], far['effectiveCover']))

    def test_three_levels_clear_an_obstruction_in_both_directions(self):
        m = grid()
        m.static[3,3,1] = 0x180
        g = Grid(m)
        request = {'op':'pair', 'from':(0,3,0), 'to':(7,3,0), 'bothDirections':True}
        low = query(g, request)
        high = query(g, dict(request, fromLift=3))
        for shot in (low, low['reverse']):
            self.assertEqual(('blocked', 'no-shot'), (shot['los'], shot['effectiveCover']))
        for shot in (high, high['reverse']):
            self.assertEqual(('clear', 'open'), (shot['los'], shot['coverReason']))
            self.assertEqual(7.3, round(shot['distance'] / 96, 1))
    def test_bad_points_are_never_assumed_open(self):
        self.m.coverloc.pop(self.b)
        self.assertEqual('unknown', self.shot((4,5,0))['effectiveCover'])
        self.m.coverloc[self.b] = (0,float('nan'),0)
        with self.assertRaisesRegex(ValueError, 'Malformed'):
            Grid(self.m)

    def test_flank_tolerance_and_degenerate_points(self):
        test = lambda x,y: tile_flank.bypass((x,y),(0,0),(1,0))
        self.assertIsNone(test(4,0))
        self.assertTrue(test(4,1))
        self.assertTrue(test(55.99,1100))
        self.assertFalse(test(56,1100))
        self.assertFalse(test(55,100))


class TacticalMovement(unittest.TestCase):
    def test_move_and_dash_boundaries_in_battle(self):
        # EXP-167. A clear lane and two lanes beside it. Keep the fractional diagonal costs
        # even when the path's reported integer cost equals the dash limit.
        m = grid((22, 3, 2))
        for x in range(21):
            for y in range(3):
                links = m.floor[x,y,0]['links']
                links.append(tile_links.link((x+1,y,0), 1, []))
                if y < 2:
                    links.append(tile_links.link((x+1,y+1,0), 1.414, []))
        g = Grid(m)
        request = {'op':'range', 'from':(0,0,0), 'mobilityTiles':8.6}
        reach = query(g, request)
        self.assertEqual(reach, query(g, {'op':'range', 'from':(0,0,0), 'mobility':13}))
        bands = {row['tile']:row['band'] for row in reach['tiles']}
        for x, y, expected in [(8,0,1), (9,0,2), (17,0,2), (20,0,2), (21,0,None),
                               (8,1,1), (9,1,2), (20,2,None), (21,2,None)]:
            t = (x,y,0)
            with self.subTest(tile=t):
                self.assertEqual(expected, bands.get(t))
                route = query(g, dict(request, op='route', to=t))
                self.assertEqual(expected is not None, route['withinBudget'])

    def test_mobility_display_round_trip(self):
        from tactical_routes import mobility_from_tiles
        for raw in range(1,101):
            displayed = int(raw / 1.5 * 10) / 10
            self.assertEqual(raw, mobility_from_tiles(displayed))
        for invalid in (0, -1, 8.5, 8.66, 67, True, '8.6'):
            with self.assertRaises(ValueError): mobility_from_tiles(invalid)
        with self.assertRaises(ValueError):
            query(Grid(crossing()), {'op':'range', 'from':(3,4,0), 'mobility':13, 'mobilityTiles':8.6})

    def test_mobility_converts_truncated_lwr_dash_before_applying_link_costs(self):
        g = Grid(crossing())
        request = {'op':'range', 'from':(3,4,0), 'mobility':3}
        answer = query(g, request)
        self.assertEqual([2, 7 * 64 / 96], answer['budgets'])
        self.assertEqual([(0,1), (1,1), (3,2), (4,2)], [(v['cost'], v['band']) for v in answer['tiles']])
        route = dict(request, op='route', to=(9,4,0))
        self.assertFalse(query(g, route)['withinBudget'])
        self.assertTrue(query(g, dict(route, mobility=7))['withinBudget'])
        self.assertEqual([8, 28 * 64 / 96], query(g, dict(request, mobility=12))['budgets'])
        for value in (True, -1, 0, 3.5, 101):
            with self.assertRaises(ValueError): query(g, dict(request, mobility=value))

    def test_directed_crossing_and_occupied_door(self):
        g = Grid(crossing())
        q = {'op':'route', 'from':(3,4,0), 'via':(6,4,0), 'to':(9,4,0)}
        r = query(g, q)
        self.assertEqual([4,5], [l['cost'] for l in r['legs']])
        self.assertEqual(['KickDoor','ClimbOver','plain','ClimbLadder','plain','DropDown'],
                         [s['action'] for l in r['legs'] for s in l['steps']])
        self.assertEqual('unreachable', query(g, dict(q, occupied=[4,4,0]))['status'])
        self.assertEqual('unreachable', query(g, {**q,'from':q['to'],'to':q['from']})['status'])
        self.assertEqual('unreachable', query(g, dict(q, basis='walking'))['status'])

    def test_range_and_illegal_stop(self):
        m = crossing()
        m.static[4,4,0] &= ~0x400000
        g = Grid(m)
        r = query(g, {'op':'range', 'from':(3,4,0), 'budgets':[1,4]})
        self.assertEqual([1,2,2], [v['band'] for v in r['tiles']])
        self.assertEqual('pass-through',g.status((4,4,0)))
        self.assertEqual('invalid-stop',query(g,{'op':'route','from':(3,4,0),'via':(4,4,0),'to':(9,4,0)})['status'])
        m.floor[3,4,0]['links'][0]['cost'] = -1
        with self.assertRaises(ValueError):
            Grid(m)

    def test_shortest_weighted_route_and_suggested_stop(self):
        m = crossing()
        m.floor[3,4,0]['links'].append(tile_links.link((6,4,0), 9))
        m.cover[4,4,0] = 8
        r = query(Grid(m), {'op':'route','from':(3,4,0),'to':(9,4,0),'suggest':True})
        self.assertEqual((4,4,0),r['via'])
        self.assertEqual(9,r['cost'])


class TacticalScans(unittest.TestCase):
    def test_visible_is_the_same_query_in_both_directions(self):
        g = Grid(crossing())
        fixed = (3,4,0)
        for key in ('from','to'):
            scan = query(g, {'op':'scan',key:fixed,'only':'visible','level':0})
            for other in ((4,4,0), (5,4,0)):
                tile = next(t for t in scan['tiles'] if t['tile'] == other)
                self.assertTrue(tile['matches'])
                shot = query(g, {'op':'pair',key:fixed,('from' if key=='to' else 'to'):other})
                for name in ('los','flank','firingTile','effectiveCover'):
                    self.assertEqual(shot[name],tile[name])
        with self.assertRaisesRegex(ValueError, 'cancelled'):
            query(g, {'op':'scan','to':fixed,'only':'flanks'}, lambda: True)

    def test_cut_verified_with_and_without_parallel_exit(self):
        m = grid()
        a,b,c,d = [(i,0,0) for i in range(4)]
        def join(x,y):
            m.floor[x]['links'].append(tile_links.link(y))
            m.floor[y]['links'].append(tile_links.link(x))
        join(a,b)
        join(b,c)
        q = {'op':'scan','from':a,'only':'bottlenecks'}
        r = query(Grid(m),q)
        self.assertEqual([(b,1)], [(t['tile'],t['lost']) for t in r['tiles']])
        join(a,d)
        join(d,c)
        self.assertFalse(query(Grid(m),q)['tiles'])

    def test_exposure_distinguishes_an_open_patch_from_visibility(self):
        m = grid()
        m.cover[2,1,0] = 8
        r = query(Grid(m),{'op':'scan','from':[0,0,0],'only':'exposure'})
        self.assertTrue(r['openPatches'])
        self.assertEqual('away',next(t for t in r['tiles'] if t['tile']==(2,1,0))['band'])
