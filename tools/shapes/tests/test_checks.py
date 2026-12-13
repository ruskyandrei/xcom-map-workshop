"""The shape checks (check.py, G1 to G8) on small made-up scenes: a room of six quads 480 by 480 by 240, a hole cut in
one wall, a tree beyond it, panels the drawn rule keeps or leaves out, a wall turned inside out, a beam through a
wall, faces in one plane, bad triangles, seams and facets."""
from pathlib import Path
import sys
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shapes_fixtures as fx  # noqa: E402
import geometry  # noqa: E402
import check  # noqa: E402
import sheets  # noqa: E402

BOX = [(fx.LO, fx.HI)]
HOLE = (192.0, 288.0, 48.0, 144.0)      # in wall +x: y 192 to 288, z 48 to 144
DIRECTIONS = 800


def scene_of(parts, **kw):
    return geometry.Scene.made_up(parts, **kw)


def holes(scene, boxes=BOX, seeds=None):
    return check.leaks(scene, boxes, fx.seeds() if seeds is None else seeds, directions=DIRECTIONS)['holes']


class Leaks(unittest.TestCase):
    """G1: rays from inside that leave the building's boxes with nothing met."""

    def test_a_closed_room_has_none(self):
        self.assertEqual(holes(scene_of(fx.room())), [])

    def test_a_known_hole_is_found_with_its_place_size_and_the_pieces_round_it(self):
        got = holes(scene_of(fx.room(hole=HOLE)))
        self.assertEqual(len(got), 1)
        hole = got[0]
        self.assertEqual(hole.list, check.MUST)
        self.assertIn('wall +x', hole.pieces)
        self.assertTrue(470 <= hole.place[0] <= 580, hole.place)
        self.assertTrue(150 <= hole.place[1] <= 330 and 10 <= hole.place[2] <= 190, hole.place)
        self.assertTrue(50 <= hole.size <= 400, hole.size)

    def test_a_tree_beyond_the_hole_does_not_hide_it(self):
        parts = fx.room(hole=HOLE)
        parts['tree'] = geometry.box_triangles((700, 150, 0), (760, 330, 400))
        got = holes(scene_of(parts))
        self.assertEqual(len(got), 1)
        self.assertNotIn('tree', got[0].pieces)

    def test_the_drawn_rule_decides_panel_and_hidden_shadow_caster(self):
        # a panel that casts no shadow is drawn, so it closes the hole; a hidden piece that casts a hidden shadow is
        # not, so the hole stays found
        p = fx.StandIn({
            'panel': ('XComLevelActor', {}, [('mesh', 'StaticMeshComponent', 7, {'CastShadow': False})]),
            'ghost': ('XComLevelActor', {}, [('mesh', 'StaticMeshComponent', 7,
                                              {'HiddenGame': True, 'bCastHiddenShadow': True})]),
        })
        import native_copy
        with mock.patch.object(native_copy, 'level_actors', lambda pkg: pkg.level):
            drawn = {p.name(a) for a, _, _ in geometry.drawn_components(p, p)}
        cover = fx.rect(0, 490.0, 100, 380, 0, 240, -1)        # just outside the hole, the size of the wall
        for name, found in (('panel', 0), ('ghost', 1)):
            parts = fx.room(hole=HOLE)
            if name in drawn:
                parts[name] = cover
            self.assertEqual(len(holes(scene_of(parts))), found, name)

    def test_a_declared_opening_and_a_hidden_ground_close(self):
        scene = scene_of(fx.room(hole=HOLE))
        enc = check.enclosure(scene, openings=[((470.0, 192.0, 48.0), (500.0, 288.0, 144.0))])
        self.assertEqual(holes(enc), [])
        floorless = scene_of(fx.room(skip=('floor',)))
        self.assertGreaterEqual(len(holes(floorless)), 1)
        self.assertEqual(holes(check.enclosure(floorless, ground=0.0)), [])

    def test_the_battle_camera_sees_the_floor_of_a_room_without_a_roof(self):
        floor = fx.seeds(head=0.0)
        self.assertEqual(check.camera_leaks(scene_of(fx.room()), BOX, floor), [])
        got = check.camera_leaks(scene_of(fx.room(roof=False)), BOX, floor)
        self.assertGreaterEqual(len(got), 1)
        self.assertTrue(all(f.code == 'G1' and f.list == check.MUST for f in got))

    def test_sampling_says_the_smallest_hole_it_could_not_miss(self):
        got = check.leaks(scene_of(fx.room()), BOX, fx.seeds(), directions=DIRECTIONS)
        s = got['sampling']
        self.assertEqual(s['seeds'], 25)
        self.assertGreater(s['smallestSure'], 0)
        self.assertLessEqual(s['smallestSure90'], s['smallestSure'])


def inside_out(parts, name):
    parts = dict(parts)
    parts[name] = parts[name][:, ::-1].copy()
    return parts


class Backs(unittest.TestCase):
    """G2: the back of a one-sided face met first."""

    def test_a_known_back_is_found_from_inside_and_from_a_view(self):
        scene = scene_of(inside_out(fx.room(), 'wall -y'))
        got = check.leaks(scene, BOX, fx.seeds(), directions=DIRECTIONS)
        found = check.backs_from_rays(scene, got['rays'], got['seeds'])
        self.assertEqual([(f.pieces, f.list) for f in found], [(['wall -y'], check.MUST)])
        cam = sheets.Camera((240, 240, 120), (240, 0, 120), fov=60, size=(40, 30), name='inside')
        seen = check.backs(scene, [(cam, set())])
        self.assertEqual([f.pieces for f in seen], [['wall -y']])
        self.assertEqual(check.backs(scene_of(fx.room()), [(cam, set())]), [])

    def test_a_see_through_back_is_to_judge_and_a_two_sided_one_is_none(self):
        parts = inside_out(fx.room(), 'wall -y')
        scene = scene_of(parts, see_through=('wall -y',))
        got = check.leaks(scene, BOX, fx.seeds(), directions=DIRECTIONS)
        found = check.backs_from_rays(scene, got['rays'], got['seeds'])
        self.assertEqual([f.list for f in found], [check.JUDGE])
        scene = scene_of(parts, two_sided=('wall -y',))
        got = check.leaks(scene, BOX, fx.seeds(), directions=DIRECTIONS)
        self.assertEqual(check.backs_from_rays(scene, got['rays'], got['seeds']), [])

    def test_a_game_piece_s_own_back_is_to_judge(self):
        scene = scene_of(inside_out(fx.room(), 'wall -y'))
        scene.pieces[[p.name for p in scene.pieces].index('wall -y')].made = False
        got = check.leaks(scene, BOX, fx.seeds(), directions=DIRECTIONS)
        found = check.backs_from_rays(scene, got['rays'], got['seeds'])
        self.assertEqual([f.list for f in found], [check.JUDGE])
        self.assertIn("the game's own piece", found[0].what)


class OpenEdges(unittest.TestCase):
    """G3: edges one triangle alone uses, closed by nothing within two units, that a view sees."""

    def lidless(self, lid=None):
        parts = {'box': np.concatenate(list(fx.room(roof=False).values()))}
        if lid is not None:
            parts['lid'] = fx.rect(2, 240.0 + lid, -20, 500, -20, 500, -1)
        return scene_of(parts)

    def test_an_open_top_seen_is_found_with_its_length(self):
        got = check.open_edge_findings(self.lidless(), [0], [[240, 240, 1000]])
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].list, check.MUST)
        self.assertAlmostEqual(got[0].extra['length'], 4 * 480, places=3)

    def test_an_edge_a_surface_closes_within_two_units_is_not(self):
        views = [[1500, 240, 245], [240, 240, 1000]]
        self.assertEqual(check.open_edge_findings(self.lidless(lid=1.0), [0], views), [])
        self.assertEqual(len(check.open_edge_findings(self.lidless(lid=10.0), [0], views)), 1)

    def test_an_edge_no_view_sees_is_not(self):
        self.assertEqual(check.open_edge_findings(self.lidless(lid=10.0), [0], [[240, 240, 1000]]), [])

    def test_a_triangle_with_no_area_is_passed_over(self):
        # (a built map can hold one: its edges have no side to look from, and a ray with no direction is refused)
        parts = {'box': np.concatenate(list(fx.room(roof=False).values())),
                 'sliver': np.array([[[0.0, 0.0, 300.0], [100.0, 0.0, 300.0], [50.0, 0.0, 300.0]]])}
        got = check.open_edge_findings(scene_of(parts), [0, 1], [[240, 240, 1000]])
        self.assertEqual([f.list for f in got], [check.MUST])

    def test_a_game_mesh_s_open_edges_are_one_to_judge(self):
        scene = self.lidless()
        scene.pieces[0].made = False
        got = check.open_edge_findings(scene, [0], [[240, 240, 1000]])
        self.assertEqual([(f.list, f.extra['runs']) for f in got], [(check.JUDGE, 1)])


def two_rooms(beam=True):
    a = fx.room(skip=('wall +x',))
    b = fx.room(lo=np.array([480.0, 0, 0]), hi=np.array([960.0, 480, 240]), skip=('wall -x',))
    parts = {k + ' A': v for k, v in a.items()}
    parts.update({k + ' B': v for k, v in b.items()})
    parts['wall mid'] = fx.rect(0, 480.0, 0, 480, 0, 240, 1)
    if beam:
        parts['beam'] = geometry.box_triangles((380, 200, 60), (880, 280, 140))
    return scene_of(parts, two_sided=('wall mid',))


def two_regions():
    rooms = [dict(name='room A', tiles=[(x, y, 0) for x in range(5) for y in range(5)], z0=0.0, z1=240.0),
             dict(name='room B', tiles=[(x, y, 0) for x in range(5, 10) for y in range(5)], z0=0.0, z1=240.0)]
    return check.room_regions(rooms, (0.0, 0.0))


class ThroughWalls(unittest.TestCase):
    """G5: a piece whose most part is in one room showing deep inside another."""

    def rays(self, scene):
        seeds = np.concatenate([fx.seeds(), fx.seeds() + [480, 0, 0]])
        got = check.leaks(scene, [(fx.LO, np.array([960.0, 480, 240]))], seeds, directions=DIRECTIONS)
        got['rays']['seeds'] = got['seeds']
        return got['rays'], np.repeat([0, 1], 25)

    def test_a_beam_through_a_wall_is_found_in_the_room_it_pokes_into(self):
        scene = two_rooms()
        regions = two_regions()
        homes = check.piece_homes(scene, regions)
        beam = scene.index('beam')
        self.assertEqual(homes[beam], 1)
        rays, seed_room = self.rays(scene)
        got = check.through_walls(scene, regions, rays, seed_room, homes)
        self.assertEqual(len(got), 1)
        f = got[0]
        self.assertEqual((f.pieces, f.list, f.extra['room']), (['beam'], check.MUST, 'room A'))
        self.assertAlmostEqual(f.extra['depth'], 100.0, delta=6.0)

    def test_a_piece_standing_between_a_room_s_own_tiles_is_to_judge(self):
        scene = two_rooms()
        regions = two_regions()
        regions[0]['partitions'] = {scene.index('beam'): 3}
        rays, seed_room = self.rays(scene)
        got = check.through_walls(scene, regions, rays, seed_room)
        self.assertEqual([f.list for f in got], [check.JUDGE])
        self.assertIn('a wall within the room', got[0].what)

    def test_rooms_with_nothing_through_their_walls_have_none(self):
        scene = two_rooms(beam=False)
        regions = two_regions()
        rays, seed_room = self.rays(scene)
        self.assertEqual(check.through_walls(scene, regions, rays, seed_room), [])


class Flicker(unittest.TestCase):
    """G6: faces of two pieces in one plane over one another."""

    def test_faces_in_one_plane_overlapping_are_found_and_two_units_apart_are_not(self):
        a = fx.rect(2, 0.0, 0, 200, 0, 200, 1)
        got = check.flicker(scene_of({'a': a, 'b': fx.rect(2, 0.2, 100, 300, 100, 300, 1)}), [0, 1])
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].extra['area'], 100 * 100, delta=1.0)
        self.assertEqual(sorted(got[0].pieces), ['a', 'b'])
        self.assertEqual(check.flicker(scene_of({'a': a, 'b': fx.rect(2, 2.0, 100, 300, 100, 300, 1)}), [0, 1]), [])

    def test_one_game_piece_s_two_materials_in_one_plane_are_to_judge_and_two_pieces_are_not(self):
        scene = scene_of({'a': np.concatenate([fx.rect(2, 0.0, 0, 200, 0, 200, 1), fx.rect(2, 0.1, 50, 150, 50, 150, 1)])})
        scene.material[:] = 1
        scene.material[len(scene.material) // 2:] = 2
        scene.pieces[0].made = False
        got = check.flicker(scene, [0])
        self.assertEqual([f.list for f in got], [check.JUDGE])
        two = scene_of({'a': fx.rect(2, 0.0, 0, 200, 0, 200, 1), 'b': fx.rect(2, 0.2, 100, 300, 100, 300, 1)})
        two.pieces[0].made = two.pieces[1].made = False
        self.assertEqual([f.list for f in check.flicker(two, [0, 1])], [check.MUST])

    def test_a_large_face_over_small_ones_is_found(self):
        # A large face and a small face take different paths through the spatial search.
        big = fx.rect(2, 0.0, -2000, 2000, -2000, 2000, 1)
        small = fx.rect(2, 0.1, 0, 20, 0, 20, 1)
        got = check.flicker(scene_of({'big': big, 'small': small}), [0, 1])
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].extra['area'], 400.0, delta=0.5)

    def test_flicker_batches_match_the_box_pairs_with_sparse_triangle_numbers(self):
        rng = np.random.default_rng(371)
        lo = rng.integers(-20, 20, size=(271, 3))
        hi = lo + rng.integers(0, 7, size=lo.shape)
        hi[::5, 1] += 80
        ids = rng.permutation(3 * len(lo))[:len(lo)]
        # Include broad faces meeting at their last cell and a final, partly filled group.
        lo[-2:], hi[-2:] = [[40, 40, 40], [120, 40, 40]], [[120, 40, 40], [200, 40, 40]]
        overlaps = ((lo[:, None] <= hi) & (hi[:, None] >= lo)).all(axis=2)
        expected = {tuple(sorted((ids[i], ids[j]))) for i, j in np.argwhere(np.triu(overlaps, 1))}
        actual = {tuple(sorted((i, j))) for a, b in check._flicker_batches(ids, lo, hi)
                  for i in a for j in b if i != j}
        self.assertEqual(actual, expected)

    def test_flicker_splits_dense_cells_and_broad_faces_without_losing_the_last_group(self):
        ids = np.arange(1050)
        lo = np.zeros((len(ids), 3), np.int64)
        hi = lo.copy()
        hi[-1, 0] = 100
        batches = list(check._flicker_batches(ids, lo, hi))
        self.assertTrue(all(len(a) <= 256 and len(b) <= 1024 for a, b in batches))
        rows = [i for i in (0, 256, 512, 768, 1024, 1049) for _ in range(2)]
        self.assertEqual([a[0] for a, _ in batches], rows)
        for row in ids:
            found = np.concatenate([b for a, b in batches if row in a])
            np.testing.assert_array_equal(found, ids[:-1])


class BadTriangles(unittest.TestCase):
    """G8: zero areas, slivers and a made piece's faces crossing each other."""

    def test_zero_areas_slivers_and_crossings(self):
        flat = np.array([[[0, 0, 0], [10, 0, 0], [20, 0, 0]],
                         [[0, 0, 0], [100, 0, 0], [50, 0.2, 0]]], float)
        crossing = np.array([[[0, 0, 0], [10, 0, 0], [0, 10, 0]],
                             [[2, 2, -5], [2, 2, 5], [8, -3, 0]]], float)
        scene = scene_of({'flat': flat, 'crossing': crossing, 'good': fx.rect(2, 0.0, 0, 50, 0, 50, 1)})
        got = check.bad_triangles(scene, range(3))
        by = {(f.pieces[0], 'pairs' in f.extra): f for f in got}
        self.assertEqual(sorted(by), [('crossing', True), ('flat', False)])
        self.assertEqual((by['flat', False].extra['zero'], by['flat', False].extra['slivers']), (1, 1))
        self.assertEqual(by['crossing', True].extra['pairs'], 1)
        self.assertEqual(by['flat', False].list, check.MUST)
        # (the two crossing triangles share no corner: two surfaces not joined, parts meeting, to judge)
        self.assertEqual(by['crossing', True].list, check.JUDGE)

    def test_a_joined_surface_folding_over_itself_is_must_be_none(self):
        # a chain of four triangles, each sharing an edge with the next, the last passing through the first
        fold = np.array([[[0, 0, 0], [10, 0, 0], [0, 10, 0]],
                         [[10, 0, 0], [0, 10, 0], [5, 5, 10]],
                         [[0, 10, 0], [5, 5, 10], [3, 3, -10]],
                         [[5, 5, 10], [3, 3, -10], [6, 1, 0.5]]], float)
        got = [f for f in check.bad_triangles(scene_of({'fold': fold}), [0]) if 'pairs' in f.extra]
        self.assertEqual([(f.list, f.extra['pairs']) for f in got], [(check.MUST, 1)])
        self.assertIn('folds over itself', got[0].what)

    def test_a_game_piece_s_are_to_judge_and_not_crossed(self):
        flat = np.array([[[0, 0, 0], [10, 0, 0], [20, 0, 0]]], float)
        scene = scene_of({'game': flat})
        scene.pieces[0].made = False
        got = check.bad_triangles(scene, [0])
        self.assertEqual([f.list for f in got], [check.JUDGE])


class Seams(unittest.TestCase):
    """G4: two pieces' seam: a crack along their edges, one entering the other, a step."""

    def test_a_crack_between_two_plates_is_found_and_touching_plates_are_not(self):
        left = fx.rect(2, 0.0, 0, 200, 0, 200, 1)
        got, counted = check.seams(scene_of({'left': left, 'right': fx.rect(2, 0.0, 204, 400, 0, 200, 1)}), [0, 1])
        self.assertEqual(counted, 1)
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].extra['gap'], 4.0, delta=0.05)
        self.assertGreaterEqual(got[0].extra['along'], 190.0)
        got, counted = check.seams(scene_of({'left': left, 'right': fx.rect(2, 0.0, 200, 400, 0, 200, 1)}), [0, 1])
        self.assertEqual((counted, got), (1, []))

    def test_two_things_near_at_a_point_are_no_crack(self):
        plate = fx.rect(2, 0.0, 0, 200, 0, 200, 1)
        post = geometry.box_triangles((96, 204, 0), (100, 208, 100))
        got, _ = check.seams(scene_of({'plate': plate, 'post': post}), [0, 1])
        self.assertEqual(got, [])


class Facets(unittest.TestCase):
    """G7: faces of a smooth run turning more than twelve degrees; arcs and outlines."""

    def bent(self, smooth):
        tris = np.array([[[0, 0, 0], [0, 10, 0], [-10, 5, 0]],
                         [[0, 10, 0], [0, 0, 0], [10, 5, -5.7735]]], float)
        n1 = np.array([0, 0, 1.0])
        n2 = np.array([0.5, 0, 0.8660254])
        mid = (n1 + n2) / np.linalg.norm(n1 + n2)
        shared = mid if smooth else None
        normals = np.array([[shared if smooth else n1, shared if smooth else n1, n1],
                            [shared if smooth else n2, shared if smooth else n2, n2]])
        return geometry.Scene(tris, [0, 0], [geometry.Piece('bent', made=True)], corner_normal=normals)

    def test_a_smooth_run_turning_thirty_degrees_is_found_and_a_hard_edge_is_not(self):
        got = check.facets(self.bent(True), [0])
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].extra['most'], 30.0, delta=0.1)
        self.assertEqual(check.facets(self.bent(False), [0]), [])

    def test_chord_error_arcs_and_kinks(self):
        self.assertAlmostEqual(check.chord_error(100.0, 10.0), 100 * (1 - np.cos(np.radians(5))))
        got = check.arc_findings([dict(name='arch', radius=200.0, steps=[20.0, 20.0], smooth=True),
                                  dict(name='fine', radius=200.0, steps=[5.0], smooth=True)])
        self.assertEqual([f.pieces[0] for f in got], ['arch', 'arch'])
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertEqual([i for i, _ in check.kinks(square, closed=True)], [0, 1, 2, 3])
        self.assertEqual(check.kinks(square, declared=(0, 1, 2, 3), closed=True), [])
        self.assertEqual(check.kinks([(0, 0), (10, 0), (20, 1)]), [])


class OnlyOne(unittest.TestCase):
    """A check named alone (--only) does all of itself: it is given what other checks would have made for it."""

    def run_only(self, only):
        """check.run on the room with only `only`, everything but the G checks stood in for: (the rays P4 was given
        from inside, the codes the P, T and F parts were asked for, the report's objections)."""
        import types
        import belong
        import ground_checks
        import play_checks
        import texture_checks
        scene = scene_of(fx.room())
        target = types.SimpleNamespace(scene=scene, own=list(range(len(scene.pieces))), ground=None, region=BOX[0],
                                       shift=None, boxes=BOX, in_map=False, floors=[], name='room', source=None,
                                       notes=[], p=None)
        tiles = types.SimpleNamespace(seeds=lambda head: (fx.seeds(), [None] * len(fx.seeds())), rooms=lambda: [],
                                      corner=(0.0, 0.0, 0.0), floor_points=lambda: [],
                                      room_of=lambda *a: np.zeros(len(fx.seeds()), np.int64))
        rays, asked = [], set()

        def part(codes):
            def run(*args):
                asked.update(c for c in codes if args[-1](c))
                return [], {}
            return run
        # (the G checks but G1's rays stood in for: they have tests of their own)
        g_checks = {name: (lambda *a, **k: []) for name in (
            'camera_leaks', 'backs', 'backs_from_rays', 'open_edge_findings', 'through_walls', 'seen_from_outside',
            'flicker', 'bad_triangles', 'facets')}
        g_checks.update(piece_homes=lambda *a, **k: {}, seams=lambda *a, **k: ([], 0))
        with mock.patch.object(play_checks, 'Tiles', lambda target, decks=(): tiles), \
                mock.patch.multiple(check, views_for=lambda *a, **k: ([], []), **g_checks), \
                mock.patch.object(play_checks, 'run', part(('P1', 'P2', 'P3', 'P4', 'P5', 'P6'))), \
                mock.patch.object(ground_checks, 'run', part(ground_checks.CODES)), \
                mock.patch.object(texture_checks, 'run', part(texture_checks.CODES)), \
                mock.patch.object(belong, 'run', part(belong.CODES)), \
                mock.patch.object(play_checks, 'p4_faces', lambda t, enc, got, seeds: rays.append(got) or []):
            opts = dict(only=only, directions=60)
            findings, numbers = check.run(target, opts)
            rep = check.report(target, findings, numbers, opts)
        return rays, asked, rep['objections']

    def test_p4_alone_makes_the_rays_from_inside_it_needs(self):
        rays, asked, _ = self.run_only(['P4'])
        self.assertEqual(len(rays), 1)
        self.assertEqual(rays[0]['piece'].shape, (len(fx.seeds()), 60))
        self.assertEqual(asked, {'P4'})
        # (and with G1 it is given the same rays, once)
        rays, _, _ = self.run_only(['G1', 'P4'])
        self.assertEqual(len(rays), 1)

    def test_f4_alone_runs_the_checks_its_objections_are_tied_to(self):
        _, asked, objections = self.run_only(['F4'])
        tied = {c for o in objections for c in o['checks']}
        self.assertTrue({'P1', 'T1', 'T2', 'T5', 'L1', 'L2', 'F1', 'F5', 'F6'} <= asked, asked)
        self.assertTrue(asked <= tied | {'F4'}, asked - tied)
        self.assertTrue(all(o['ran'] for o in objections), [o['what'] for o in objections if not o['ran']])


class Report(unittest.TestCase):
    def test_a_report_has_both_lists_and_a_table(self):
        f1 = check.Finding('G1', check.MUST, 'a leak', place=(1, 2, 3), pieces=['wall'], size=10.0)
        f2 = check.Finding('G4', check.JUDGE, 'a seam | here', pieces=['a', 'b'])

        class T:
            name, source, shift, notes = 'test', None, None, []
        rep = check.report(T, [f1, f2], dict(pieces=2), {})
        self.assertEqual((len(rep['mustBeNone']), len(rep['toJudge'])), (1, 1))
        text = check.markdown(rep)
        self.assertIn('| G1 | leak | 1 | 0 |', text)
        self.assertIn('a seam / here', text)

    def test_an_objection_whose_checks_were_skipped_has_not_run(self):
        # (a quick build's L1 and L2, F1 with no family: their objections say not run, not none found)
        class T:
            name, source, shift, notes = 'test', None, None, []
        skipped = dict(L1=dict(skipped='a quick build'), L2=dict(skipped='a quick build'),
                       F1=dict(skipped='no family'))
        rep = check.report(T, [], skipped, {})
        not_run = sorted(o['what'] for o in rep['objections'] if not o['ran'])
        self.assertEqual(not_run, ['a flat plate standing in for a roof',
                                   'a made shape blurred or blotched in its light (EXP-111, F-310)'])
        self.assertIn('not run | not run', check.markdown(rep))
        import belong
        import types
        target = types.SimpleNamespace(scene=scene_of(fx.room()), own=[])
        self.assertIn('skipped', belong.run(target, {}, lambda c: c == 'F1')[1]['F1'])


if __name__ == '__main__':
    unittest.main()
