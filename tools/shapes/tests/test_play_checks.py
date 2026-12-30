"""The play checks (play_checks.py, P1, P5, P7) on made-up tiles, links and floors: a roof top reached up a face by a
typed link, a ramp, an alien's jump, tiles no one reaches, a roof on two floors' lists, a prefab turned."""
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shapes_fixtures as fx  # noqa: E402
import geometry  # noqa: E402
import check  # noqa: E402
import play_checks as pc  # noqa: E402

PLAIN, CLIMB_ONTO, CLIMB_OVER, DROP, JUMP = (), (pc.CLIMB_ONTO,), (pc.CLIMB_OVER,), (pc.DROP_DOWN,), (pc.JUMP_UP,)
GROUND = [(0, 0, 0), (1, 0, 0)]
ROOM = [(2, 0, 0), (3, 0, 0)]
ROOF = [(2, 0, 3), (3, 0, 3)]


class Tiles:
    """Just enough of play_checks.Tiles for p1_floors: floors, their floor records, which are roofs."""

    def __init__(self, tiles, roofs, open_=()):
        self.floors = {t: np.array([t[0] * 96.0 + 48, t[1] * 96.0 + 48, t[2] * 64.0]) for t in tiles}
        self.m = types.SimpleNamespace(floor={t: {'actor': 7 if t in roofs else 5} for t in tiles})
        self.roofs, self.open_ = set(roofs), list(open_)

    def on_roof(self, t):
        return t in self.roofs

    def centre(self, t):
        return self.floors[t]

    def open_tiles(self):
        return self.open_


def links_of(pairs):
    """{tile: [link]} from (a, b, types, both ways)."""
    out = {}
    for a, b, kinds, both in pairs:
        out.setdefault(a, []).append(dict(to=b, types=kinds))
        if both:
            out.setdefault(b, []).append(dict(to=a, types=kinds))
    return out


def building(up):
    """Ground, a room of two tiles through a door, a roof of two tiles reached by `up` (link pairs)."""
    return links_of([(GROUND[0], GROUND[1], PLAIN, True), (GROUND[1], ROOM[0], PLAIN, True),
                     (ROOM[0], ROOM[1], PLAIN, True), (ROOF[0], ROOF[1], PLAIN, True),
                     (ROOF[0], GROUND[1], DROP, False)] + up)


def p1(links, extra_inside=(), open_=()):
    inside = {t: 0 for t in ROOM + ROOF + list(extra_inside)}
    tiles = Tiles(GROUND + ROOM + ROOF + list(extra_inside), ROOF, open_)
    return pc.p1_floors(tiles, links, inside, GROUND, lambda actor: 'actor %s' % actor)


class Floors(unittest.TestCase):
    """P1: floors where meant, a roof top that is one, every floor reached, with the typed link that does it."""

    def test_a_link_up_a_face_is_found_only_by_counting_typed_links(self):
        links = building([(GROUND[1], ROOF[0], CLIMB_ONTO, False)])
        plain = pc.walk(links, GROUND, (None,))
        self.assertNotIn(ROOF[0], plain)
        soldier = pc.walk(links, GROUND)
        self.assertIn(ROOF[1], soldier)
        self.assertEqual(pc.typed_on_way(soldier, ROOF[1]), (GROUND[1], ROOF[0], pc.CLIMB_ONTO))
        found, numbers = p1(links)
        roof = [f for f in found if 'roof top' in f.what]
        self.assertEqual(len(roof), 1)
        self.assertEqual(roof[0].list, check.MUST)
        self.assertIn('ClimbOnto from (1, 0, 0) to (2, 0, 3)', roof[0].what)
        self.assertEqual(roof[0].extra['link'], [[1, 0, 0], [2, 0, 3]])
        self.assertEqual((numbers['roofTiles'], numbers['reached'], numbers['notReached']), (2, 2, 0))

    def test_a_ramp_walks_onto_the_roof_and_a_jump_is_an_alien_s(self):
        ramp = building([(GROUND[1], (1, 0, 1), PLAIN, True), ((1, 0, 1), (1, 0, 2), PLAIN, True),
                         ((1, 0, 2), ROOF[0], PLAIN, True)])
        roof = [f for f in p1(ramp)[0] if 'roof top' in f.what]
        self.assertIn('a soldier walks onto it', roof[0].what)
        jump = building([(GROUND[1], ROOF[0], JUMP, False)])
        roof = [f for f in p1(jump)[0] if 'roof top' in f.what]
        self.assertIn('an alien that jumps reaches it by JumpUp', roof[0].what)
        none = building([])
        roof = [f for f in p1(none)[0] if 'roof top' in f.what]
        self.assertIn('nothing reaches it', roof[0].what)

    def test_tiles_no_one_reaches_and_tiles_reached_only_by_a_climb(self):
        links = building([])
        links.setdefault(ROOM[1], []).append(dict(to=(4, 0, 0), types=CLIMB_OVER))
        found, numbers = p1(links, extra_inside=[(4, 0, 0), (6, 0, 0)])
        lost = [f for f in found if 'no soldier reaches' in f.what]
        self.assertEqual([f.extra['first'] for f in lost], [[6, 0, 0]])
        self.assertTrue(all(f.list == check.MUST for f in lost))
        climbed = [f for f in found if 'only by a ClimbOver link' in f.what]
        self.assertEqual([f.list for f in climbed], [check.JUDGE])
        self.assertEqual(numbers['notReached'], 1)

    def test_floor_tiles_in_the_boxes_with_nothing_over_them_are_to_judge(self):
        found, _ = p1(building([]), extra_inside=[(5, 0, 0)], open_=[(5, 0, 0)])
        self.assertEqual([f.list for f in found if 'nothing of it over them' in f.what], [check.JUDGE])


class Decks(unittest.TestCase):
    """--deck: a top meant as a floor is never a roof, though nothing stands over it (a roof a ladder reaches)."""

    def test_named_decks_are_found_by_name_or_label_and_left_out_of_the_roofs(self):
        pieces = [types.SimpleNamespace(actor=10 + k, name=n, label='%s (Mesh)' % n) for k, n in
                  enumerate(['Roof', 'Wall', 'Deck'])]
        target = types.SimpleNamespace(scene=types.SimpleNamespace(pieces=pieces),
                                       floors=[dict(pieces={1}), dict(pieces={0, 2})])
        self.assertEqual(pc.deck_actors(target, ['Roof', 'Deck (Mesh)']), {10, 12})
        self.assertEqual(pc.roof_actors(target, ['Roof']), {12})
        self.assertEqual(pc.deck_actors(target), set())


class AdjacentBuildings(unittest.TestCase):
    """Floor lists on independent buildings may share pieces and display names."""

    @staticmethod
    def target(reverse=False):
        scene = geometry.Scene.made_up(fx.room())
        for i, piece in enumerate(scene.pieces):
            piece.actor = 100 + i
        low = dict(boxes=[(fx.LO, fx.HI)], residents={100, 101, 102})
        top = dict(boxes=[(fx.HI * [0, 0, 1], fx.HI + [0, 0, 192])], residents={101})
        raised = dict(boxes=[(np.array([480., 0, 176]), np.array([960., 480, 480]))], residents={101, 102, 103})
        built = [dict(floors=[low, top]), dict(floors=[raised])]
        records = [dict(name='Hall', floors=[dict(boxes=[[*lo, *hi] for lo, hi in f['boxes']]) for f in b['floors']])
                   for b in built]
        floors = geometry.match_buildings(records[::-1] if reverse else records, built, {100+i: i for i in range(4)})
        return geometry.Target(None, scene, range(4), floors)

    def test_same_named_halls_in_either_order_keep_their_own_roof_and_shared_wall(self):
        for reverse in (False, True):
            target = self.target(reverse)
            self.assertEqual(pc.roof_actors(target), {101})
            self.assertEqual(pc.roof_actors(target, ['roof']), set())
            findings = pc.p5_lists(target.scene, target.floors, target.own)
            bad = [f for f in findings if f.list == check.MUST]
            self.assertEqual([(f.pieces, f.extra['floors']) for f in bad], [(['roof'], [1, 2] if reverse else [0, 1])])
            shared = [f for f in findings if f.pieces == ['wall -x']]
            self.assertEqual([f.list for f in shared], [check.JUDGE])
            self.assertIn('different buildings', shared[0].what)
            self.assertNotIn('upper', shared[0].what)

    def test_local_ground_shared_floor_piece_and_a_higher_open_platform(self):
        target = self.target()
        spots = {(1, 1, 3): (144., 144., 192.), (5, 1, 3): (528., 144., 192.),
                 (6, 1, 3): (624., 144., 192.), (7, 1, 4): (720., 144., 256.)}
        records = {t: dict(actor=101 if t[0] in (1, 5) else 103, loc=loc) for t, loc in spots.items()}
        grid = types.SimpleNamespace(corner=fx.LO, at=lambda point: np.floor(point/[96, 96, 64]),
                                     floor=records, flag=lambda t: pc.FLOOR)
        with patch('tile_links.Map', return_value=grid):
            tiles = pc.Tiles(target)
        tiles._ceilings = {t: None for t in spots}
        self.assertEqual([tiles.on_roof(t) for t in spots], [True, False, False, True])

    def test_the_next_building_does_not_lower_an_adjacent_rooms_ceiling(self):
        target = self.target(reverse=True)
        tile = (5, 1, 3)
        grid = types.SimpleNamespace(corner=fx.LO, at=lambda p: np.floor(p/[96, 96, 64]),
                                     floor={tile: dict(actor=103, loc=(528., 144., 192.))}, flag=lambda t: pc.FLOOR)
        with patch('tile_links.Map', return_value=grid):
            tiles = pc.Tiles(target)
        tiles._ceilings = {tile: 450.}
        room, = tiles.rooms()
        self.assertEqual((room['z0'], room['z1']), (192., 480.))

    def test_loading_a_package_without_a_project_also_keeps_halls_separate(self):
        scene = geometry.Scene.made_up(fx.room())
        scene.pieces[0].actor = 42
        volume = dict(boxes=[(fx.LO, fx.HI)], residents={42})
        buildings = [dict(name='Hall', floors=[volume]) for _ in range(2)]
        with patch('package.Package'), patch.object(geometry, 'built_package', return_value=Path('test.upk')), \
                patch.object(geometry, 'test_folder', return_value=None), patch.object(geometry, 'read_scene', return_value=scene), \
                patch.object(geometry, 'buildings', return_value=buildings):
            target = geometry.load('test.upk')
        self.assertEqual(pc.roof_actors(target), set())
        self.assertEqual(geometry.floor_stacks(target.floors), [[0], [1]])


class FloorLists(unittest.TestCase):
    """P5: a roof on two floors' lists never cuts away (F-276)."""

    def test_a_roof_on_two_floors_lists_is_found(self):
        scene = geometry.Scene.made_up(fx.room())
        roof, wall = scene.index('roof'), scene.index('wall -x')
        lower = {k for k in range(len(scene.pieces)) if k != wall}
        floors = [dict(boxes=[(fx.LO, fx.HI)], pieces=lower),
                  dict(boxes=[(np.array([0.0, 0, 240]), np.array([480.0, 480, 480]))], pieces={roof})]
        got = pc.p5_lists(scene, floors)
        two = [f for f in got if 'is on floors' in f.what]
        self.assertEqual([(f.pieces, f.list, f.extra['floors']) for f in two], [(['roof'], check.MUST, [0, 1])])
        none = [f for f in got if 'on no floor' in f.what]
        self.assertEqual([(f.pieces, f.list) for f in none], [(['wall -x'], check.JUDGE)])

    def test_a_piece_on_two_lower_floors_is_to_judge(self):
        scene = geometry.Scene.made_up(fx.room())
        everything = set(range(len(scene.pieces)))
        floors = [dict(boxes=[(fx.LO, fx.HI)], pieces=everything), dict(boxes=[], pieces={0}),
                  dict(boxes=[], pieces=set())]
        got = pc.p5_lists(scene, floors)
        self.assertEqual([(f.pieces, f.list) for f in got], [(['floor'], check.JUDGE)])


def prefab():
    return dict(floor=dict(tiles=[4, 2]), pieces=[
        dict(location=[10.0, 20.0, 0.0], rotation=[0, 0, 0]),
        dict(location=[0.0, 0.0, 0.0], template=dict(kind='cover'), cover=dict(size=[288, 96])),
        dict(location=[48.0, 48.0, 100.0], rotation=[0, 0, 0], template=dict(kind='point', version=1)),
    ], buildings=[dict(floors=[dict(boxes=[[0, 0, 0, 384, 192, 256]])])])


class FourTurns(unittest.TestCase):
    """P7: a prefab turned, and the reports at its turns compared."""

    def test_a_quarter_turn_moves_pieces_cover_and_boxes(self):
        turned = pc.turned_prefab(prefab(), 1)
        self.assertEqual(turned['floor']['tiles'], [2, 4])
        self.assertEqual(turned['pieces'][0]['location'][:2], [172.0, 10.0])
        self.assertEqual(turned['pieces'][0]['rotation'][1], 16384)
        self.assertEqual(turned['pieces'][1]['location'][:2], [96.0, 0.0])
        self.assertEqual(turned['pieces'][1]['cover']['size'], [96, 288])
        self.assertEqual(turned['buildings'][0]['floors'][0]['boxes'], [[0, 0, 0, 192, 384, 256]])
        # a point light moves but keeps no turn (the Build writes it unturned)
        self.assertEqual((turned['pieces'][2]['location'][:2], turned['pieces'][2]['rotation']), ([144.0, 48.0], [0, 0, 0]))

    def test_an_older_cover_record_of_whole_tiles_turns_as_one_of_units(self):
        # {width (x), length (y), type, height} in tiles, which the prefab reader still takes: turned as size [288, 96]
        doc = prefab()
        doc['pieces'][1]['cover'] = dict(type='low', width=3, length=1, height=2)
        turned = pc.turned_prefab(doc, 1)
        self.assertEqual(turned['pieces'][1]['location'][:2], [96.0, 0.0])
        self.assertEqual(turned['pieces'][1]['cover'], dict(type='low', width=1, length=3, height=2))
        self.assertEqual(pc.turned_prefab(doc, 2)['pieces'][1]['cover'], doc['pieces'][1]['cover'])
        for _ in range(3):
            turned = pc.turned_prefab(turned, 1)
        self.assertEqual(turned, doc)

    def test_four_quarter_turns_come_back(self):
        doc = prefab()
        turned = doc
        for _ in range(4):
            turned = pc.turned_prefab(turned, 1)
        self.assertEqual(turned, doc)
        self.assertEqual(pc.turned_prefab(doc, 4), doc)

    def test_reports_that_differ_at_the_turns_are_found(self):
        def rep(g1, floors):
            return dict(mustBeNone=[dict(code='G1', list=check.MUST)] * g1, toJudge=[],
                        numbers=dict(pieces=10, P1=dict(floorTiles=floors)))
        self.assertEqual(pc.compare_turns([rep(1, 20)] * 4), [])
        got = pc.compare_turns([rep(1, 20), rep(1, 20), rep(2, 20), rep(1, 19)])
        self.assertEqual(sorted(f.extra['check'] for f in got), ['G1', 'P1'])
        self.assertTrue(all(f.code == 'P7' and f.list == check.MUST for f in got))


if __name__ == '__main__':
    unittest.main()
