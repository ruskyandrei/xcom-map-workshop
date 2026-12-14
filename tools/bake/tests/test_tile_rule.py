"""The game's cover rule and the diagonal cover finder against a map's pieces (tile_world.py, tile_rule.py; diagonal
cover plan, stage C1; findings register F-153). The finder is research/evidence/diagonal-finder.py's (the Build no
longer asks it: KB-20); its tests stay, for the record it made.

The sweeps and the rule are checked on pieces made here; the rule's answer on CsmallScout_Farm's eight marked tiles
against the map's bake reads the install and skips without it."""
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import tile_rule  # noqa: E402
import tile_world  # noqa: E402

FARM, NO_FARM = labpaths.install_map('CsmallScout_Farm')
S = math.sqrt(0.5)


def _finder_module():
    """research/evidence/diagonal-finder.py, the finder's home (KB-20)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('diagonal_finder', HERE.parents[2] / 'research' / 'evidence'
                                                  / 'diagonal-finder.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FINDER = _finder_module()


def box(lo, hi):
    """A box's corners."""
    return [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def turned_box(centre, half, yaw):
    """A box turned `yaw` radians about z."""
    c, s = math.cos(yaw), math.sin(yaw)
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                x, y = sx * half[0], sy * half[1]
                out.append([centre[0] + c * x - s * y, centre[1] + s * x + c * y, centre[2] + sz * half[2]])
    return out


class Sweeps(unittest.TestCase):
    def setUp(self):
        self.world = tile_world.World.empty()
        self.cube = self.world.add(tile_world.solid_piece('cube', 'XComLevelActor', [(box((100, -50, 0), (200, 50, 100)),
                                                                                       None, None)]))

    def test_a_box_sweep_meets_a_face_at_its_box_distance(self):
        h = self.world.trace((0, 0, 50), (300, 0, 50), (1, 1, 8))
        self.assertAlmostEqual(h['time'] * 300, 99.0, places=6)          # the box's centre 1 short of the face
        self.assertTrue(np.allclose(h['normal'], (-1, 0, 0)))
        self.assertFalse(h['inside'])

    def test_a_line_meets_the_face_itself(self):
        h = self.world.trace((0, 0, 50), (300, 0, 50))
        self.assertAlmostEqual(h['time'] * 300, 100.0, places=6)

    def test_a_box_sweep_passing_a_corner_by_less_than_its_size_meets_it(self):
        # passing 0.5 off the cube's lower y face with a box 1 wide each way: met; 1.5 off: not
        h = self.world.trace((0, -50.5, 50), (300, -50.5, 50), (1, 1, 8))
        self.assertIsNotNone(h)
        self.assertIsNone(self.world.trace((0, -51.5, 50), (300, -51.5, 50), (1, 1, 8)))

    def test_a_sweep_starting_inside_hits_at_time_zero(self):
        h = self.world.trace((150, 0, 50), (300, 0, 50), (1, 1, 8))
        self.assertEqual(h['time'], 0.0)
        self.assertTrue(h['inside'])

    def test_a_turned_box_gives_its_turned_face(self):
        w = tile_world.World.empty()
        w.add(tile_world.solid_piece('wall', 'XComLevelActor', [(turned_box((100, 100, 50), (60, 8, 50), -math.pi / 4),
                                                                   None, None)]))
        h = w.trace((0, 0, 50), (200, 200, 50), (1, 1, 8))
        self.assertAlmostEqual(abs(float(h['normal'] @ np.array([S, S, 0]))), 1.0, places=6)

    def test_kinds_filter_pieces(self):
        ignored = self.world.add(tile_world.solid_piece('ignored', 'XComLevelActor',
                                                        [(box((40, -50, 0), (60, 50, 100)), None, None)],
                                                        flags=dict(bIgnoreForCover=True)))
        self.assertEqual(self.world.trace((0, 0, 50), (300, 0, 50), (1, 1, 8))['piece'].name, 'cube')
        self.assertIs(self.world.trace((0, 0, 50), (300, 0, 50), (1, 1, 8), kind='engine')['piece'], ignored)
        plain = tile_world.solid_piece('plain', 'StaticMeshActor', [(box((20, -50, 0), (30, 50, 100)), None, None)])
        self.world.add(plain)
        self.assertEqual(self.world.trace((0, 0, 50), (300, 0, 50), (1, 1, 8))['piece'].name, 'cube')
        self.assertIs(self.world.trace((0, 0, 50), (300, 0, 50), kind='engine')['piece'], plain)

    def test_a_still_box_overlaps(self):
        self.assertEqual([pc.name for pc, _ in self.world.overlaps((150, 0, 50), (48, 48, 32), 'occupancy')], ['cube'])
        self.assertEqual(self.world.overlaps((0, 0, 50), (48, 48, 32), 'occupancy'), [])

    def test_projections_are_per_transformed_element_and_match_fresh_axes(self):
        verts = np.array(turned_box((156, 3, 81), (60, 40, 30), .33))
        for scale in (1., -1.5):
            hull = verts * [scale, .5, 2.]
            hull[:, 2] += hull[:, 0] / 3
            el = tile_world.solid_piece('ramp', 'XComLevelActor', [(hull, None, None)]).box_solids[0]
            mid = hull.mean(0)
            with patch.object(tile_world, '_axes', wraps=tile_world._axes) as axes:
                for box_query in (True, False, True, False):
                    prepared = el.projection(box_query)
                    self.assertIs(prepared, el.projection(box_query))
                self.assertEqual(axes.call_count, 2)
            for start in (mid, hull[0], mid + (200, 0, 0), mid - (0, 80, 0)):
                for end in (start, mid, mid + (0, 0, 100)):
                    for wide in (True, False):
                        ext = np.array((1., 1., .5)) if wide else np.zeros(3)
                        fresh = tile_world._axes(el, wide)
                        prepared, bounds = el.projection(wide)
                        self.assertEqual(tile_world._sat(el.verts, prepared, start, end - start, ext, bounds),
                                         tile_world._sat(el.verts, fresh, start, end - start, ext))

    def test_paired_sweeps_keep_both_channels_and_stable_order(self):
        w = tile_world.World.empty()
        for name, x, flags in [('path', 10, dict(bBlockUnitVisibility=False)),
                               ('sight', 45, dict(bAlwaysConsiderForCover=False)),
                               ('both', 95, {}), ('tied', 95, {})]:
            # Further solid first. The nearest contact for each piece still decides.
            w.add(tile_world.solid_piece(name, 'XComLevelActor',
                                         [(box((i, -9, 0), (i + 8, 9, 260)), None, None) for i in (x + 170, x)],
                                         flags=flags))
        ext = (1., 1., .5)
        for ignore in [None] + w.pieces:
            for x0, x1 in [(0, 35), (35, 66), (0, 300), (300, 0), (66, 94)]:
                start, end = np.array([x0, 0., 145.]), np.array([x1, 0., 145.])
                path = [h for h in w.trace_all(start, end, ext, 'pathing') if h['piece'] is not ignore]
                sight = w.trace(start, end, ext, 'sight', ignore=ignore)
                actual, blocked = w.blocking_hits(start, end, ext, ignore)
                self.assertEqual(blocked, sight is not None)
                self.assertEqual([h['piece'] for h in actual], [h['piece'] for h in path])
                for got, expected in zip(actual, path):
                    np.testing.assert_array_equal(got['location'], expected['location'])

    def test_vertical_filter_includes_touching_bounds_once_in_cell_order(self):
        w = tile_world.World.empty()
        for z in (-60, 0, 60, 120):
            w.add(tile_world.solid_piece(str(z), 'XComLevelActor',
                                         [(box((-200, -200, z), (200, 200, z+60)), None, None)]))
        hits = w.near(np.array([-128., -128., 60.]), np.array([128., 128., 60.]))
        self.assertEqual([el.piece.name for el in hits], ['0', '60'])

    def test_blocking_looks_past_a_ramp_for_the_second_piece(self):
        import tile_build
        w = tile_world.World.empty()

        def add(x):
            return w.add(tile_world.solid_piece(str(x), 'XComLevelActor',
                                                [(box((x, 44, 0), (x + 5, 52, 64)), None, None)],
                                                flags=dict(bBlockUnitVisibility=False)))

        ramp = add(103)
        t = (1, 0, 0)
        view = tile_rule.Tiles((0, 0, 0), (2, 1, 1), {t: tile_rule.RAMP}, {t: dict(actor=ramp)})
        self.assertEqual(tile_build.blocking(w, view, (0, 0, 0)), 0)
        add(122)
        self.assertEqual(tile_build.blocking(w, view, (0, 0, 0)), 0x4)

    def test_a_line_starting_inside_a_box_element_passes_through_it_unless_asked(self):
        # (F-152, F-382) a KBoxElem: the floor search's lines pass through one they start in, the cover step's floor
        # under its location meets it at once; a convex element is met at once either way
        w = tile_world.World.empty()
        slab = w.add(tile_world.solid_piece('slab', 'XComLevelActor', [(box((-100, -100, -21), (100, 100, 0)), None, None)]))
        slab.line_solids[0].box = True
        self.assertIsNone(w.trace((0, 0, -17), (0, 0, -53), kind='engine'))
        h = w.trace((0, 0, -17), (0, 0, -53), kind='engine', inside_box=True)
        self.assertIs(h['piece'], slab)
        self.assertEqual(h['time'], 0.0)
        self.assertTrue(h['inside'])
        slab.line_solids[0].box = False
        self.assertEqual(w.trace((0, 0, -17), (0, 0, -53), kind='engine')['time'], 0.0)


def mesh_piece(name, tris):
    """A piece met by its triangles (a mesh with no simple collision): `tris` (t by 3 by 3), each one's corners
    clockwise seen from its front, as the game's meshes have them."""
    piece = tile_world.solid_piece(name, 'XComDestructibleActor', [])
    el = tile_world.Triangles(np.asarray(tris, float), piece)
    for part in (piece.box_solids, piece.line_solids, piece.engine_box, piece.engine_line, piece.occupancy):
        part.append(el)
    piece.bounds.append((el.lo, el.hi))
    return piece


class GroupedTiles(unittest.TestCase):
    def test_both_passes_match_the_ordered_queries(self):
        import tile_batch
        import tile_build
        scene = tile_world.World.empty()
        def solid(name, points, **flags):
            return scene.add(tile_world.solid_piece(name, 'XComLevelActor', [(points, None, None)], flags=flags))

        solid('slab', box((-200, -120, -32), (770, 690, 14)))
        solid('wall', turned_box((410, 168, 70), (94, 12, 90), 0.7), bBlockUnitVisibility=False)
        solid('same height', box((0, 0, -28), (270, 260, 14)))
        solid('inside', box((10, 450, 12), (330, 680, 195)), bCanStepUpOn=False)
        solid('fence', box((500, 100, 33), (575, 287, 175)), bAlwaysConsiderForCover=False)
        slope = np.asarray(box((18, 36, 0), (165, 166, 15)), float)
        slope[:, 2] += slope[:, 0] * .35
        solid('slope', slope)
        scene.add(mesh_piece('triangle', [[[392, 170, 34], [421, 350, 34], [589, 201, 34]]]))
        scene.blocking_volumes = [(np.array([100, 0, 0]), np.array([210, 84, 133]))]
        dims = (8, 7, 4)
        order = [(x, y, z) for z in range(4) for y in range(7) for x in range(8)]
        a, b = [tile_rule.Tiles((0., 0., 0.), dims, {}, {}) for _ in range(2)]
        occupied = tile_batch.occupancy(scene, a, order)
        floors = tile_batch.floors(scene, a, order)
        for i, tile in enumerate(order):
            tile_build.first_pass(scene, a, tile)
            tile_build.first_pass(scene, b, tile, occupied[i], floors[i])
        self.assertEqual(a.flags, b.flags)
        self.assertEqual(a.floor, b.floor)
        for tile in a.floor:
            self.assertEqual(np.asarray(a.floor[tile]['normal']).tobytes(),
                             np.asarray(b.floor[tile]['normal']).tobytes(), tile)
        swept = tile_batch.blocking(scene, b, order)
        self.assertIn(None, swept)
        for tile, hits in zip(order, swept):
            near = bool(a.flag(tile) & tile_build.NEAR)
            tile_build.second_pass(scene, a, tile, near)
            tile_build.second_pass(scene, b, tile, near, hits)
            self.assertEqual(a.flag(tile), b.flag(tile), tile)

    def test_start_inside_a_convex_piece_preserves_the_signed_zero_normal(self):
        import tile_batch
        import tile_build
        scene = tile_world.World.empty()
        scene.add(tile_world.solid_piece('deep', 'XComLevelActor', [(box((0, 0, 0), (96, 96, 111)), None, None)]))
        view = tile_rule.Tiles((0., 0., 0.), (1, 1, 1), {}, {})
        tile = (0, 0, 0)
        ordered = tile_build.find_floor(scene, view.position(tile))
        batched, = tile_batch.floors(scene, view, [tile])
        self.assertEqual(ordered['normal'].tobytes(), batched['normal'].tobytes())

    def test_sweep_times_match_scalar_including_touching_faces(self):
        import tile_batch
        rng = np.random.default_rng(149)
        ext = np.array([1., 1., .5])
        for yaw in (0., .7):
            pc = tile_world.solid_piece('wall', 'XComLevelActor',
                                        [(turned_box((3., 2., 4.), (7., 16., 2.), yaw), None, None)])
            el = pc.box_solids[0]
            starts = rng.integers(-25, 26, (800, 3)).astype(float)
            moves = np.vstack([np.eye(3), -np.eye(3)])[rng.integers(6, size=len(starts))] * 96
            want = [got[0] if (got := tile_world._sweep(el, s, m, ext)) else np.inf for s, m in zip(starts, moves)]
            np.testing.assert_array_equal(tile_batch._times(el, starts, moves, ext), want)


class TriangleSweeps(unittest.TestCase):
    """A box against a mesh's triangles (F-288): met from either side, its normal the way the contact came; a line
    from the front only, its normal the triangle's."""
    FRONT = [[100, -50, 0], [100, 50, 0], [100, 0, 100]]          # its front toward -x
    BACK = [[100, 50, 0], [100, -50, 0], [100, 0, 100]]           # the same one wound the other way

    def world(self, tri):
        w = tile_world.World.empty()
        w.add(mesh_piece('mesh', [tri]))
        return w

    def test_triangle_bounds_and_projections_are_shared_across_queries(self):
        w = self.world(self.FRONT)
        el = w.pieces[0].box_solids[0]
        start, end = (0, 0, 50), (300, 0, 50)
        with patch.object(tile_world, '_bounds', wraps=tile_world._bounds) as compute:
            for _ in range(3):
                self.assertTrue(w.overlaps((100, 0, 50), (1, 1, 8), 'occupancy'))
                self.assertIsNotNone(w.trace(start, end, (1, 1, 8)))
                self.assertIsNotNone(w.trace(start, end))
            self.assertEqual(compute.call_count, 2)
        np.testing.assert_array_equal(el.lower, el.tri.min(1))
        np.testing.assert_array_equal(el.upper, el.tri.max(1))

    def test_a_triangles_front_is_where_its_corners_run_clockwise(self):
        piece = mesh_piece('mesh', [self.FRONT])
        self.assertTrue(np.allclose(piece.box_solids[0].normal[0], (-1, 0, 0)))

    def test_a_box_meets_a_triangle_from_either_side(self):
        for tri in (self.FRONT, self.BACK):
            with self.subTest(tri=tri):
                h = self.world(tri).trace((0, 0, 50), (300, 0, 50), (1, 1, 8))
                self.assertAlmostEqual(h['time'] * 300, 99.0, places=6)
                self.assertTrue(np.allclose(h['normal'], (-1, 0, 0)))

    def test_a_line_meets_a_triangle_from_its_front_only(self):
        self.assertAlmostEqual(self.world(self.FRONT).trace((0, 0, 50), (300, 0, 50))['time'] * 300, 100.0, places=6)
        self.assertIsNone(self.world(self.BACK).trace((0, 0, 50), (300, 0, 50)))

    def test_a_boxs_normal_is_the_way_its_contact_came(self):
        # a strand lying almost flat, its near edge across the sweep: the box's face meets that edge, so the normal is
        # straight back along the sweep, not the strand's own (which faces up)
        strand = [[100, -10, 50], [100, 10, 50], [140, 0, 53]]
        piece = mesh_piece('strand', [strand])
        self.assertGreater(abs(float(piece.box_solids[0].normal[0][2])), 0.99)
        w = tile_world.World.empty()
        w.add(piece)
        h = w.trace((0, 0, 50), (300, 0, 50), (1, 1, 8))
        self.assertAlmostEqual(h['time'] * 300, 99.0, places=6)
        self.assertTrue(np.allclose(h['normal'], (-1, 0, 0)))


class Corner(unittest.TestCase):
    """A floor of one piece and a wall turned 45 degrees across the corner of tile (1, 1, 0)."""

    def setUp(self):
        self.world = tile_world.World.empty()
        self.floor = self.world.add(tile_world.solid_piece('floor', 'XComLevelActor',
                                                           [(box((-500, -500, -20), (500, 500, 0)), None, None)]))
        # the tile's position (144, 144, 32): a wall 192 long, 16 thick, 150 high, its face 50 from the position
        # along the north-east diagonal
        face = np.array([144, 144]) + 50 * np.array([S, S])
        centre = face + 8 * np.array([S, S])
        self.wall = self.world.add(tile_world.solid_piece('wall', 'XComLevelActor',
                                                          [(turned_box((centre[0], centre[1], 75), (8, 96, 75), math.pi / 4),
                                                            None, None)]))
        dims = (4, 4, 2)
        flags = {(x, y, z): 0 for x in range(4) for y in range(4) for z in range(2)}
        floor = {}
        for x in range(4):
            for y in range(4):
                flags[(x, y, 0)] = tile_rule.FLOOR | 0x20 | 0x20000
                floor[(x, y, 0)] = dict(loc=(96 * x + 48, 96 * y + 48, 0.0), actor=1)
        flags[(1, 1, 0)] |= tile_rule.OCCUPIED | tile_rule.PARTLY
        self.tiles = tile_rule.Tiles((0, 0, 0), dims, flags, floor)

    def test_the_diagonal_gives_high_cover_with_its_location_40_back(self):
        r = tile_rule.cover(self.world, self.tiles, (1, 1, 0), True)
        self.assertEqual(r['flags'] & 0xFF, 0x8)            # W: (s, s), high
        self.assertTrue(r['flags'] & tile_rule.DIAGONAL)
        want = np.array([144, 144]) + (50 - 1 * math.sqrt(2) - 40) * np.array([S, S])
        self.assertTrue(np.allclose(r['location'][:2], want, atol=1e-6), r['location'])
        self.assertEqual(r['location'][2], 0.0)

    def test_the_straight_rule_gives_none_and_the_finder_takes_it(self):
        r = FINDER.finder(self.world, self.tiles, (1, 1, 0))
        self.assertTrue(r['diagonal'])
        self.assertEqual(r['straight'] & 0xF, 0)
        self.assertTrue(r['partly'])
        self.assertGreaterEqual(r['facing'], FINDER.SQUARE)

    def test_the_finder_leaves_a_tile_the_wall_does_not_cross(self):
        self.tiles.flags[(1, 1, 0)] &= ~(tile_rule.OCCUPIED | tile_rule.PARTLY)
        self.assertFalse(FINDER.finder(self.world, self.tiles, (1, 1, 0))['diagonal'])

    def test_the_finder_leaves_a_wall_off_the_diagonal(self):
        self.world = tile_world.World.empty()
        self.world.add(self.floor)
        face = np.array([144, 144]) + 50 * np.array([S, S])
        self.world.add(tile_world.solid_piece('wall', 'XComLevelActor', [(turned_box(
            (face[0] + 6, face[1] + 6, 75), (8, 96, 75), math.pi / 4 + math.radians(10)), None, None)]))
        r = FINDER.finder(self.world, self.tiles, (1, 1, 0))
        self.assertFalse(r['diagonal'])
        self.assertLess(r['facing'], FINDER.SQUARE)

    def test_a_low_wall_gives_low_cover_and_the_finder_leaves_it(self):
        self.world = tile_world.World.empty()
        self.world.add(self.floor)
        face = np.array([144, 144]) + 50 * np.array([S, S])
        centre = face + 8 * np.array([S, S])
        self.world.add(tile_world.solid_piece('low', 'XComLevelActor', [(turned_box((centre[0], centre[1], 35),
                                                                                    (8, 96, 35), math.pi / 4), None, None)]))
        r = FINDER.finder(self.world, self.tiles, (1, 1, 0))
        self.assertEqual(r['cover']['flags'] & 0xFF, 0x88)  # W, low
        self.assertFalse(r['diagonal'])

    def test_the_visiting_order_decides_a_neighbours_floor(self):
        # a tile not visited yet keeps the floor its first pass found (its record), a visited one its last flags
        self.tiles.flags[(2, 1, 0)] &= ~tile_rule.FLOOR
        self.assertTrue(self.tiles.floor_when((2, 1, 0), (1, 1, 0)))
        self.assertFalse(self.tiles.floor_when((2, 1, 0), (3, 1, 0)))


class FloorUnderTheLocation(unittest.TestCase):
    """Step 6, the floor under the cover location, on a road whose tile centres stand inside its collision box (one
    box element 21 deep, the tiles' centres 17 under its top), as on URB_PoliceStation (F-382, KNOWN-BUGS.md KB-71):
    the line down from the tile's centre height starts inside the road and meets it at once, so a car north of the
    tile gives low cover there, its location at the tile's centre height as the game stores it. A line that passed
    through the road found no floor, and the tile no cover."""

    def setUp(self):
        self.world = tile_world.World.empty()
        road = self.world.add(tile_world.solid_piece('road', 'XComLevelActor', [(box((-500, -500, -21), (500, 500, 0)),
                                                                                 None, None)]))
        road.line_solids[0].box = True          # (one element in every list: a KBoxElem, as the road's)
        self.world.add(tile_world.solid_piece('car', 'XComDestructibleActor', [(box((48, 220, 1), (240, 300, 85)), None,
                                                                                None)], force=2))
        flags, floor = {}, {}
        for x in range(4):
            for y in range(4):
                flags[(x, y, 0)] = tile_rule.FLOOR | 0x20 | 0x20000
                floor[(x, y, 0)] = dict(loc=(96 * x + 48, 96 * y + 48, 0.0), actor=1)
                flags[(x, y, 1)] = 0x20000
        flags[(1, 2, 0)] = tile_rule.OCCUPIED | 0x20000         # the car's tile: the north is tried
        del floor[(1, 2, 0)]
        self.tiles = tile_rule.Tiles((0, 0, -49), (4, 4, 2), flags, floor)

    def test_the_road_under_the_location_is_met_at_the_lines_start(self):
        r = tile_rule.cover(self.world, self.tiles, (1, 1, 0), False)
        self.assertEqual(r['flags'] & 0xFF, 0x11)           # N, low
        self.assertEqual(r['parts']['N']['point'][2], -17.0)
        self.assertEqual(r['location'][2], -17.0)

    def test_a_line_passing_through_the_road_found_no_floor(self):
        notes = {}
        old, tile_rule.FLOOR_UNDER_BOX = tile_rule.FLOOR_UNDER_BOX, False
        try:
            r = tile_rule.cover(self.world, self.tiles, (1, 1, 0), False, notes=notes)
        finally:
            tile_rule.FLOOR_UNDER_BOX = old
        self.assertEqual(r['flags'], 0)
        self.assertEqual(notes['N'], 'no floor under the location')


def baked(pieces, dims=(8, 8, 3)):
    """(world, tiles) of made-up pieces [(name, cls, lo, hi)], the tiles worked out by the tile build's two passes in
    its order, as the Build's are (each tile's cover result kept in `tiles.cover`)."""
    import tile_build
    world = tile_world.World.empty()
    for name, cls, lo, hi in pieces:
        world.add(tile_world.solid_piece(name, cls, [(box(lo, hi), None, None)]))
    tiles = tile_rule.Tiles((0, 0, 0), dims, {}, {})
    order = sorted(((i, j, k) for i in range(dims[0]) for j in range(dims[1]) for k in range(dims[2])),
                   key=lambda t: (t[2], t[1], t[0]))
    for t in order:
        tile_build.first_pass(world, tiles, t)
    near = {t: bool(tiles.flag(t) & tile_build.NEAR) for t in order}
    tiles.cover = {}
    for t in order:
        r = tile_build.second_pass(world, tiles, t, near[t])
        if r:
            tiles.cover[t] = r['flags']
    return world, tiles


class StepOuts(unittest.TestCase):
    """Step 11's two sides, each with what decided it (tile_rule.step_out's notes), on a soldier at tile (3, 3, 0)
    covered toward +Y (N) by a wall along the tile line y 384, its left side +X and its right -X; asking for the notes
    changes no result."""

    GROUND = ('ground', 'XComLevelActor', (0, 0, -20), (768, 768, 0))

    def wall(self, x0=276, x1=406.5):
        return ('front wall', 'XComLevelActor', (x0, 376, 0), (x1, 392, 200))

    def sides(self, *pieces, ground=True):
        world, tiles = baked(([self.GROUND] if ground else []) + list(pieces))
        sides = {}
        r = tile_rule.direction(world, tiles, (3, 3, 0), 0, False, [], sides)
        self.assertIsNotNone(r)
        self.same_answers(world, tiles)
        return world, tiles, r, sides

    def same_answers(self, world, tiles):
        """Every direction of every floor tile gives the same with the notes asked for as without, and as the Build
        stored it."""
        for t in sorted(tiles.floor):
            if not tile_rule.candidate(tiles, t):
                continue
            for i in range(4):
                plain, noted, sides = [], [], {}
                a = tile_rule.direction(world, tiles, t, i, False, plain)
                b = tile_rule.direction(world, tiles, t, i, False, noted, sides)
                self.assertEqual((a, plain), (b, noted), (t, i))
                if a is not None:
                    for side, _, key in tile_rule.SIDES:
                        self.assertEqual(bool(a['flags'] & tile_rule.TABLE[i][key]), sides[side]['reason'] == tile_rule.CLEAR, (t, i, side))
            self.assertEqual(tile_rule.cover(world, tiles, t, False)['flags'], tiles.cover.get(t, 0) or 0, t)

    def test_a_corner_catching_the_forward_probe_and_a_clear_side(self):
        world, tiles, r, sides = self.sides(self.wall())
        self.assertEqual(r['flags'], 0x1001)                # N, full, its right step-out only
        left, right = sides['left'], sides['right']
        self.assertEqual((left['reason'], left['failed'], right['reason']), (tile_rule.FORWARD, [tile_rule.FORWARD], tile_rule.CLEAR))
        self.assertEqual(left['side'], (1.0, 0.0, 0.0))
        self.assertEqual(left['probe']['start'], (404.0, 335.0, 96.0))
        self.assertEqual((left['forward']['piece'].name, left['forward']['at'][:2], left['forward']['normal']),
                         ('front wall', (404.0, 376.0), (0.0, -1.0, 0.0)))
        self.assertEqual((left['ground']['z'], left['holder'], left['holderFloor'], left['difference']), (0.0, (4, 3, 0), True, 0.0))
        self.assertIsNone(right['forward'])
        # where the probe clears: 71 (the corner at 406.5 still meets it at 70), measured only
        q, zq = np.array(r['point'][:2] + (0.0,)), r['point'][2]
        d, side = np.array([0.0, 1.0, 0.0]), np.array([1.0, 0.0, 0.0])
        self.assertEqual(tile_rule.clears_at(world, q, zq, d, side), 71)
        self.assertIsNone(tile_rule.clears_at(world, q, zq, d, side, last=70))
        # the joint brought back past the probe: the lean is the game's
        world, tiles, r, sides = self.sides(self.wall(x1=403.5))
        self.assertEqual((r['flags'], sides['left']['reason']), (0x1101, tile_rule.CLEAR))

    def test_a_lateral_obstruction(self):
        world, tiles, r, sides = self.sides(self.wall(x1=380), ('post', 'XComLevelActor', (380, 320, 0), (390, 350, 200)))
        left = sides['left']
        self.assertEqual((left['reason'], [h['up'] for h in left['lateral']]), (tile_rule.LATERAL, [96.0, 60.0]))
        self.assertEqual((left['lateral'][0]['piece'].name, left['lateral'][0]['distance']), ('post', 44.0))
        self.assertEqual(left['failed'], [tile_rule.LATERAL])       # (the probe at 404, past the post, is clear)

    def test_missing_ground_and_a_ground_too_high(self):
        # no ground under the probe: the yard's ground ends at x 400
        _, _, r, sides = self.sides(self.wall(x1=380), ('ground', 'XComLevelActor', (0, 0, -20), (400, 768, 0)), ground=False)
        self.assertEqual((sides['left']['reason'], sides['left']['ground']), (tile_rule.NO_GROUND, None))
        self.assertEqual(sides['right']['reason'], tile_rule.CLEAR)
        # a step 30 up under the probe
        _, _, r, sides = self.sides(self.wall(x1=380), ('step', 'XComLevelActor', (384, 288, 0), (480, 384, 30)))
        left = sides['left']
        self.assertEqual((left['reason'], left['ground']['z'], left['difference']), (tile_rule.HEIGHT, 30.0, 30.0))

    def test_a_floor_the_visiting_order_rejects(self):
        # a beam fills the tile over (2, 3, 0), which the build visits before (3, 3, 0): its floor is gone when the
        # soldier's tile is worked out, so the right side, whose ground lies there, has none
        _, tiles, r, sides = self.sides(self.wall(x0=290, x1=380), ('beam', 'XComLevelActor', (192, 288, 130), (288, 384, 150)))
        self.assertFalse(tiles.flag((2, 3, 0)) & tile_rule.FLOOR)
        right = sides['right']
        self.assertEqual((right['reason'], right['holder'], right['holderFloor']), (tile_rule.ORDER, (2, 3, 0), False))
        self.assertEqual(sides['left']['reason'], tile_rule.CLEAR)


@unittest.skipUnless(FARM and FARM.exists(), NO_FARM)
class FarmMarks(unittest.TestCase):
    """CsmallScout_Farm's eight marked tiles (the scout's slanted corners): the rule gives each its baked cover bit
    for bit, step-outs included, and its cover location to 0.15 unit; the finder takes all eight and leaves a
    bulldozer's corner the designers did not mark."""

    @classmethod
    def setUpClass(cls):
        import lighting_records as lighting
        cls.p = lighting.Package(FARM)
        cls.tiles, cls.cover, cls.locs = FINDER.inputs(cls.p)
        cls.world = tile_world.World(cls.p)
        cls.marked = sorted(t for t, v in cls.cover.items() if v & tile_rule.DIAGONAL)

    def test_the_marked_tiles(self):
        self.assertEqual(self.marked, [(39, 12, 0), (39, 20, 0), (41, 10, 0), (41, 22, 0), (49, 10, 0), (49, 22, 0),
                                       (51, 12, 0), (51, 20, 0)])

    def test_the_rule_gives_the_baked_cover(self):
        for t in self.marked:
            with self.subTest(tile=t):
                r = tile_rule.cover(self.world, self.tiles, t, True)
                self.assertEqual('%06x' % r['flags'], '%06x' % self.cover[t])
                self.assertLessEqual(max(abs(r['location'][k] - self.locs[t][k]) for k in range(3)), 0.15)

    def test_the_finder_takes_the_marks_and_leaves_a_bulldozers_corner(self):
        for t in self.marked:
            with self.subTest(tile=t):
                self.assertTrue(FINDER.finder(self.world, self.tiles, t)['diagonal'])
        r = FINDER.finder(self.world, self.tiles, (49, 29, 0))
        self.assertTrue(r['cover']['flags'] & 0xF)       # a diagonal passes there
        self.assertFalse(r['diagonal'])


@unittest.skipUnless(FARM and FARM.exists(), NO_FARM)
class FarmBales(unittest.TestCase):
    """CsmallScout_Farm's hay bales collide by their triangles (no simple collision). The straight rule gives the
    tiles beside them the bake's cover bit for bit: low cover, both step-outs and the climb onto the bale (F-288:
    it gave them none)."""

    @classmethod
    def setUpClass(cls):
        import lighting_records as lighting
        cls.p = lighting.Package(FARM)
        cls.tiles, cls.cover, cls.locs = FINDER.inputs(cls.p)
        cls.world = tile_world.World(cls.p)

    def test_the_bales_are_met_by_their_triangles(self):
        bales = [pc for pc in self.world.pieces if any(isinstance(el, tile_world.Triangles) for el in pc.box_solids)]
        self.assertGreater(len(bales), 80)

    def test_the_rule_gives_the_baked_cover_beside_a_bale(self):
        for t, baked in (((20, 20, 2), 0x108888), ((16, 9, 2), 0x84444), ((15, 15, 2), 0x42022),
                         ((12, 10, 2), 0x4822a)):
            with self.subTest(tile=t):
                self.assertEqual(self.cover[t], baked)
                r = tile_rule.cover(self.world, self.tiles, t, False)
                self.assertEqual('%06x' % r['flags'], '%06x' % baked)
                self.assertLessEqual(max(abs(r['location'][k] - self.locs[t][k]) for k in range(3)), 0.15)


class ClearedDiagonal(unittest.TestCase):
    def test_mark_uses_new_headroom_after_clearing_pieces(self):
        from unittest.mock import patch
        import diagonal_keep
        import tile_build
        ld = diagonal_keep.Loaded.__new__(diagonal_keep.Loaded)
        ld.p, ld.corner, ld.dims = None, (0, 0, 0), (5, 5, 3)
        t, above, top = (2, 2, 0), (2, 2, 1), (2, 2, 2)
        ld.flags = {above: tile_build.OCCUPIED, top: tile_rule.FLOOR}
        ld.cover, ld.location, ld.interact, ld.floors = {}, {}, {}, {}
        ld.world = tile_world.World.empty()
        ld.world.add(tile_world.solid_piece('ground', 'XComLevelActor',
                                            [(box((0, 0, -24), (480, 480, 0)), None, None)]))

        def plan(cleared, rebuilt=()):
            with patch('native_copy.level_actors', return_value=[]):
                return diagonal_keep.plan_whole(ld, {t}, {t}, set(rebuilt), {t: 1}, pieces_cleared=cleared)

        self.assertTrue(plan(False)[t]['noFloor'])
        written = plan(True)
        self.assertTrue(written[t]['static'] & tile_rule.FLOOR)
        self.assertEqual(written[t]['cover'] & 0x100ff, tile_rule.DIAGONAL | 1)
        self.assertFalse(written[above]['static'] & tile_build.OCCUPIED)
        self.assertFalse(written[top]['static'] & tile_rule.FLOOR)
        self.assertEqual(set(plan(True, [top])), {t, above})
        ld.world.add(tile_world.solid_piece('ceiling', 'XComLevelActor',
                                            [(box((192, 192, 70), (288, 288, 126)), None, None)]))
        self.assertTrue(plan(True)[t]['noFloor'])


@unittest.skipUnless(FARM and FARM.exists(), NO_FARM)
class FarmWholeTiles(unittest.TestCase):
    """The Build's whole-tile writer (diagonal_keep.plan_whole) on CsmallScout_Farm as it is: each marked tile, and a
    few open and occupied ones, written whole come back as the bake has them, static and cover flags, cover location,
    floor and links (research/evidence/whole-tile-check.py does every map's)."""

    @classmethod
    def setUpClass(cls):
        import diagonal_keep
        import lighting_records as lighting
        cls.keep = diagonal_keep
        cls.ld = diagonal_keep.Loaded(lighting.Package(FARM))
        cls.marked = {t for t, v in cls.ld.cover.items() if v & tile_rule.DIAGONAL}

    def test_tiles_written_whole_are_the_bakes(self):
        ld = self.ld
        for t in sorted(self.marked) + [(45, 42, 0), (40, 11, 0), (44, 14, 0)]:
            with self.subTest(tile=t):
                r = self.keep.plan_whole(ld, {t}, self.marked, set())[t]
                rec = ld.floors[t]['record']
                self.assertEqual('%07x' % r['static'], '%07x' % ld.flags[t])
                self.assertEqual('%06x' % r['cover'], '%06x' % ld.cover.get(t, 0))
                if t in ld.location:
                    self.assertLessEqual(max(abs(r['location'][k] - ld.location[t][k]) for k in range(3)), 0.15)
                self.assertLessEqual(max(abs(r['floor']['loc'][k] - rec['loc'][k]) for k in range(3)), 0.1)
                self.assertEqual([(tuple(l['to']), list(l['types']), l['obj']) for l in r['floor']['links']],
                                 [(tuple(l['to']), list(l['types']), l['obj']) for l in rec['links']])


if __name__ == '__main__':
    unittest.main()
