"""The ground role's play checks (ground_checks.py) on made-up tiles and links: a made ground read from its numbers
(tops, landings, a ramp, its foot), P8 levels (a tile with no floor, a floor inside the shape under its top), P9 ways
up (a ClimbOnto link up a face with the ramp taken out: must be none with a ramp, to judge without one) and P12 a
foot standing over the ground. P10 and P11 read collision and drawn triangles: the specimens' quick test runs them."""
from pathlib import Path
import sys
import types
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import check  # noqa: E402
import ground_checks as gc  # noqa: E402
import land  # noqa: E402
import play_checks as pc  # noqa: E402

ROCK = land.skin('RockPlateaus.Materials.RockPlateaus_Ground', 'RockPlateaus.Meshes.RockPlateau_Piece10')
SQUARE = [[0, 0], [384, 0], [384, 384], [0, 384]]
MADE, BASE = 7, 5


class Tiles:
    """Just enough of play_checks.Tiles: floors {tile: loc}, their records (actor) and flags, a world that meets
    nothing."""

    def __init__(self, floors, flags=None):
        self.floors = {t: np.array([96.0 * t[0] + 48, 96.0 * t[1] + 48, z]) for t, (z, _) in floors.items()}
        flags = flags or {}
        self.m = types.SimpleNamespace(corner=(0.0, 0.0, 0.0), floor={t: dict(actor=a) for t, (_, a) in floors.items()},
                                       flag=lambda t: flags.get(t, gc.FLOOR))

    def centre(self, t):
        return self.floors[t]

    def world(self):
        return types.SimpleNamespace(trace=lambda a, b, kind=None: None)


def square_ground(levels=1, base=0.0, ramp=None):
    m = land.plateau(SQUARE, levels, base=base, skins=(0, 0))
    parts = m.parts + (ramp.parts if ramp else [])
    g = gc.Ground('Rise', land.record([ROCK], parts), (0.0, 0.0, 0.0), (0, 0, 0))
    g.actor, g.piece = {MADE}, [0]
    return g


def floors_round(top_z=64.0, missing=(), inside=()):
    """The square's 16 tiles on its top, the ground round it at level 0."""
    out = {}
    for i in range(-2, 6):
        for j in range(-2, 6):
            if 0 <= i < 4 and 0 <= j < 4:
                if (i, j) not in missing:
                    out[(i, j, round(top_z / 64))] = (top_z, MADE)
                if (i, j) in inside:
                    out[(i, j, 0)] = (61.0, MADE)       # (the floor search started inside its solid)
            else:
                out[(i, j, 0)] = (0.0, BASE)
    return out


def plain_links(tiles):
    """Plain links between level-0 neighbours and between the top's neighbours."""
    links = {}
    for t in tiles.floors:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (t[0] + dx, t[1] + dy, t[2])
            if n in tiles.floors:
                links.setdefault(t, []).append(dict(to=n, types=()))
    return links


class Reading(unittest.TestCase):
    def test_a_made_ground_is_read_from_its_numbers(self):
        ramp = land.ramp_along([[-400, 192], [-40, 192]], end=64, landings=[(0, 60)], skins=(0, 0))
        g = square_ground(ramp=ramp)
        kinds = sorted(t['kind'] for t in g.tops)
        self.assertIn('top', kinds)
        self.assertIn('landing', kinds)
        top = next(t for t in g.tops if t['kind'] == 'top')
        self.assertAlmostEqual(top['z'], 64.0)
        self.assertEqual(len(g.ramps), 1)
        self.assertAlmostEqual(g.ramps[0]['width'], 2.0)
        self.assertAlmostEqual(g.ramps[0]['grade'], ramp.grade, delta=0.2)
        # its foot from its numbers, at its base
        self.assertTrue(g.feet and all(abs(q[2]) < 1e-6 for q in g.feet[0]))
        self.assertTrue(g.footprint)


class Found(unittest.TestCase):
    def test_each_placed_copy_is_found_where_it_stands(self):
        # one made ground placed twice draws one mesh with two actors, the copy at x 1000 first in the map: each
        # record takes the actor at its own place, not both the first
        import json
        import tempfile
        import geometry
        numbers = land.record([ROCK], land.plateau(SQUARE, 1, skins=(0, 0)).parts)
        name = geometry.shell_mesh_names(numbers)[0]
        generated = dict(kind='shell', version=1, shell=numbers)
        doc = dict(added=[dict(label='Near', location=[0, 0, 0], generated=generated),
                          dict(label='Far', location=[1000, 0, 0], generated=generated)])
        pieces = [geometry.Piece('far', 11, 'XComLevelActor', [geometry.MADE_PACKAGE + name]),
                  geometry.Piece('near', 12, 'XComLevelActor', [geometry.MADE_PACKAGE + name])]
        where = {11: [1000.0, 0.0, 0.0], 12: [0.0, 0.0, 0.0]}
        package = types.SimpleNamespace(effective=lambda a, key, default=None: where[a] if key == 'Location' else default)
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'project.json'
            source.write_text(json.dumps(doc), encoding='utf-8')
            target = types.SimpleNamespace(source=dict(source=str(source)), shift=None, p=package,
                                           scene=types.SimpleNamespace(pieces=pieces))
            found = gc.grounds(target)
        self.assertEqual([(g.label, g.piece, g.actor) for g in found], [('Near', [1], {12}), ('Far', [0], {11})])


class Levels(unittest.TestCase):
    def test_every_top_tile_reads_on_its_level(self):
        g = square_ground()
        found, numbers, on_tops = gc.p8_levels(Tiles(floors_round()), [g])
        self.assertEqual(found, [])
        self.assertEqual((numbers[0]['tiles'], numbers[0]['level']), (16, 16))
        self.assertEqual(len(on_tops['Rise']), 16)

    def test_a_tile_with_no_floor_and_a_floor_inside_the_shape_are_must_be_none(self):
        g = square_ground(levels=2)
        tiles = Tiles(floors_round(128.0, missing=[(1, 1)], inside=[(2, 2)]))
        found, numbers, _ = gc.p8_levels(tiles, [g])
        none_ = [f for f in found if 'reads no floor' in f.what]
        inside = [f for f in found if 'inside it' in f.what]
        self.assertEqual([f.list for f in none_], [check.MUST])
        self.assertEqual([f.list for f in inside], [check.MUST])
        self.assertIn('(2, 2) at', inside[0].what)
        self.assertEqual((numbers[0]['noFloor'], numbers[0]['inside']), (1, 1))


class WaysUp(unittest.TestCase):
    def setUp(self):
        self.tiles = Tiles(floors_round())
        self.links = plain_links(self.tiles)
        # a ClimbOnto up the square's west face, from the ground to the top
        self.links.setdefault((-1, 1, 0), []).append(dict(to=(0, 1, 1), types=(pc.CLIMB_ONTO,)))

    def test_a_ground_with_no_ramp_reached_by_a_climb_is_to_judge(self):
        g = square_ground()
        _, _, on_tops = gc.p8_levels(self.tiles, [g])
        found, numbers = gc.p9_ways(self.tiles, self.links, [g], on_tops)
        climbs = [f for f in found if 'reaches' in f.what]
        self.assertEqual({f.list for f in climbs}, {check.JUDGE})
        self.assertIn('it has no ramp', climbs[0].what)
        self.assertIn('ClimbOnto from (-1, 1, 0) to (0, 1, 1)', climbs[0].what)
        self.assertEqual(numbers[0]['upWithoutRamp'], 16)

    def test_with_a_ramp_a_climb_up_its_face_is_must_be_none_and_without_one_nothing_is_found(self):
        g = square_ground()
        # a ramp up its east side: its tiles at (4, 1) and (5, 1), linked from the ground and to the top
        g.ramps = [dict(floor=[[(384, 96), (576, 96), (576, 192), (384, 192)]], low=0.0, high=64.0, width=1.0,
                        grade=14.0)]
        tiles = Tiles({**floors_round(), (4, 1, 0): (40.0, MADE), (5, 1, 0): (20.0, MADE)},
                      {(4, 1, 0): gc.FLOOR | gc.SLOPED_BIT, (5, 1, 0): gc.FLOOR | gc.SLOPED_BIT})
        links = plain_links(tiles)
        links[(5, 1, 0)].append(dict(to=(4, 1, 0), types=()))
        links.setdefault((4, 1, 0), []).append(dict(to=(3, 1, 1), types=()))
        links.setdefault((-1, 1, 0), []).append(dict(to=(0, 1, 1), types=(pc.CLIMB_ONTO,)))
        _, _, on_tops = gc.p8_levels(tiles, [g])
        found, numbers = gc.p9_ways(tiles, links, [g], on_tops)
        climbs = [f for f in found if 'with its ramp taken out' in f.what]
        self.assertEqual({f.list for f in climbs}, {check.MUST})
        self.assertEqual(numbers[0]['notReached'], 0)
        links[(-1, 1, 0)] = [l for l in links[(-1, 1, 0)] if l['to'] != (0, 1, 1)]
        found, numbers = gc.p9_ways(tiles, links, [g], on_tops)
        self.assertEqual([f for f in found if 'reaches' in f.what], [])
        self.assertEqual((numbers[0]['notReached'], numbers[0]['upWithoutRamp']), (0, 0))


class Edges(unittest.TestCase):
    def test_a_foot_standing_over_the_ground_is_a_ledge(self):
        nothing = types.SimpleNamespace(hit=lambda o, d, far=None: dict(triangle=np.array([-1]),
                                                                        distance=np.array([0.0])))
        scene = types.SimpleNamespace(pieces=[0, 1], subset=lambda idx: types.SimpleNamespace(rays=lambda: nothing))
        target = types.SimpleNamespace(ground=0.0)
        found, numbers = gc.p12_edges(target, scene, [square_ground(base=8.0)])
        self.assertEqual([f.list for f in found], [check.MUST])
        self.assertIn('stands over the ground', found[0].what)
        self.assertEqual(numbers[0]['ledges'], numbers[0]['footSamples'])
        found, numbers = gc.p12_edges(target, scene, [square_ground(base=0.0)])
        self.assertEqual(found, [])
        self.assertGreater(numbers[0]['footSamples'], 0)


if __name__ == '__main__':
    unittest.main()
