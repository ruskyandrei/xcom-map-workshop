"""The tiles near a Build's changes written as the battle's rebuild will leave them (start_tiles.py, F-157), on the bar:
the game places the terror civilians on the stored cover points before that rebuild runs."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import native_copy  # noqa: E402
import lighting_records as lighting  # noqa: E402
import start_tiles  # noqa: E402
import tile_links  # noqa: E402
import world_grid  # noqa: E402
import world_links  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import fixtures  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
POLICE, NO_POLICE = labpaths.install_map('URB_PoliceStation')
INTRO, NO_INTRO = labpaths.install_map('Act1_IntroLevel')
STRIP = 'XComFracLevelActor_17'     # the upstairs floor strip: ten floor tiles on level 3, each with a cover point
DUMPSTER = 'XComDestructibleActor_61'
OPEN = (32, 4, 0)                   # a tile of open street: floor, no cover, nothing blocking two tiles round it
FLOOR = 0x2000


def stores(p):
    return world_grid.decode(world_grid.container_of(p)[1])['stores']


def value(store, t, fmt='<I'):
    v = store.get(t)
    return struct.unpack_from(fmt, v[0], 0) if v and v[1] else None


class StarterSteps(unittest.TestCase):
    def setUp(self):
        from types import SimpleNamespace
        self.left, self.hole, self.right = tiles = [(x, 1, 0) for x in range(3)]
        self.m = tile_links.Map.__new__(tile_links.Map)
        self.m.dims = (3, 2, 2)
        self.m.static = {t: FLOOR | start_tiles.tile_build.VALID for t in tiles}
        self.m.floor = {t: dict(actor=1, loc=t, normal=(0, 0, 1), ramp=0, volume=4, links=[]) for t in tiles}
        self.m.cover = {}
        self.samples = {self.left: [tile_links.link(self.hole)],
                        self.hole: [tile_links.link(self.left), tile_links.link(self.right)],
                        self.right: [tile_links.link(self.hole, types=(4, 7))]}
        self.predict = SimpleNamespace(tile=self.samples.get)

    def plan(self, protected=()):
        import starter_routes
        return starter_routes.steps(self.m, self.predict, {self.hole}, set(self.m.floor), set(protected))

    def test_only_mutual_steps_touching_the_hole_with_no_replacement(self):
        special = tile_links.link(self.right, types=(5, 7))
        self.m.floor[self.left]['links'].append(special)
        plan = self.plan()
        self.assertEqual(set(plan), {self.left, self.hole})
        self.assertEqual(plan[self.left]['floor']['links'], [special, tile_links.link(self.hole)])
        self.assertEqual(plan[self.hole]['floor']['links'], [tile_links.link(self.left)])
        for t, row in plan.items():
            self.assertTrue(row['linksOnly'])
            self.m.floor[t] = row['floor']
        self.assertFalse(self.plan())

    def test_diagonal_occupied_missing_and_raised_tiles(self):
        self.assertFalse(self.plan([self.left]))
        self.m.static[self.left] |= tile_links.OCCUPIED
        self.assertFalse(self.plan())
        self.m.static[self.left] &= ~tile_links.OCCUPIED
        self.m.floor[self.left]['loc'] = (0, 1, 8)
        self.assertFalse(self.plan())
        self.m.floor.pop(self.left)
        self.assertFalse(self.plan())
        start_tiles.clear_phantom_floors(self.m)
        self.assertFalse(self.m.flag(self.left) & FLOOR)


class Around(unittest.TestCase):
    def test_a_tile_round_a_change_reaches_one_each_way_a_level_under_and_two_over(self):
        out = start_tiles.around({(5, 5, 3)}, (10, 10, 12))
        self.assertEqual(len(out), 3 * 3 * 4)
        self.assertEqual({t[2] for t in out}, {2, 3, 4, 5})

    def test_the_grids_edges_clip_it(self):
        self.assertEqual(start_tiles.around({(0, 0, 0)}, (10, 10, 12)), {(x, y, z) for x in (0, 1) for y in (0, 1)
                                                                        for z in (0, 1, 2)})


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class StartTiles(unittest.TestCase):
    """One build of the bar: the upstairs floor strip deleted, the dumpster copied onto open street."""

    @classmethod
    def setUpClass(cls):
        cls.p = p = lighting.Package(BAR)
        grid = native_copy.level_grid(p)
        cls.at = [grid['ox'] + 96.0 * (OPEN[0] + 0.5), grid['oy'] + 96.0 * (OPEN[1] + 0.5), 0.0]
        folder = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        edit = dict(hides=[dict(name=STRIP)], copies=[dict(actor=DUMPSTER, location=cls.at, rotation=[0, 0, 0])])
        cls.manifest, cls.q = fixtures.native_build(BAR, 'URB_BarStart')(folder, {'strip and dumpster': edit})
        cls.before, cls.after = stores(p), stores(cls.q)
        strip = p.by_name[native_copy.PL + STRIP]
        cls.strip_tiles = sorted(t for t, (raw, present) in cls.before[2].items()
                                 if present and world_links.parse_element('floor', raw, 0)[0]['actor'] == strip)

    def test_clear_revisits_existing_cover_even_without_a_deleted_floor(self):
        import diagonal_keep
        from unittest.mock import patch
        ld = diagonal_keep.Loaded(self.p)
        tile = next(t for t, word in ld.cover.items() if word and t in ld.floors)
        with patch.object(native_copy, 'rebuild_order', return_value={tile: 1}), \
                patch.object(native_copy, 'taken_out', return_value=set()), \
                patch.object(start_tiles, 'plan', return_value={}) as planned:
            start_tiles.apply(self.p, [], loaded=ld)
            start_tiles.apply(self.p, [], new_map=True, loaded=ld)
            planned.assert_not_called()
            start_tiles.apply(self.p, [], pieces_cleared=True, loaded=ld)
            planned.assert_called_once_with(ld, {tile})

    def test_rebuild_uses_the_same_geometry_after_an_unchanged_diagonal_pass(self):
        import diagonal_keep
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / BAR.name
            path.write_bytes(BAR.read_bytes())
            _, loaded = diagonal_keep.write(path, (), for_rebuild=True)
            with patch.object(diagonal_keep.tile_world, 'World', side_effect=AssertionError('world loaded twice')):
                self.assertEqual(start_tiles.apply(loaded.p, [], loaded=loaded), (None, {}))

    def test_a_deleted_upstairs_floor_leaves_no_floor_or_cover_point_to_start_on(self):
        # (F-157) before: the strip's tiles kept their floors and cover points in the built map until the battle's
        # rebuild, and the game had placed the terror civilians on those by then
        self.assertEqual(len(self.strip_tiles), 10)
        self.assertTrue(all(value(self.before[1], t) for t in self.strip_tiles))
        queued = native_copy.rebuild_order(self.q)
        for t in self.strip_tiles:
            with self.subTest(tile=t):
                static = value(self.after[0], t)[0]
                self.assertFalse(static & FLOOR)
                self.assertIsNone(value(self.after[2], t, '<3f'))     # no floor element
                self.assertIsNone(value(self.after[1], t))            # no cover point
                self.assertIsNone(value(self.after[3], t, '<3f'))
                self.assertTrue(static & start_tiles.SEED)            # and the battle's rebuild still works it out
                self.assertIn(t, queued)

    def test_a_copy_gives_the_tiles_beside_it_their_cover_points_from_the_start(self):
        beside = [(OPEN[0] + dx, OPEN[1] + dy, 0) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))]
        self.assertFalse(any(value(self.before[1], t) for t in beside))
        made = [t for t in beside if value(self.after[1], t)]
        self.assertTrue(made, 'no tile beside the copy has a cover point')
        for t in made:
            self.assertIsNotNone(value(self.after[3], t, '<3f'), t)
            self.assertTrue(value(self.after[0], t)[0] & FLOOR, t)

    def test_tiles_far_from_the_changes_keep_their_bytes(self):
        changed = set(self.strip_tiles) | {OPEN}
        far = [t for t in self.before[0] if min(max(abs(t[0] - c[0]), abs(t[1] - c[1])) for c in changed) > 4]
        self.assertGreater(len(far), 10000)
        for k in range(4):
            differ = [t for t in far if self.before[k].get(t) != self.after[k].get(t)]
            self.assertEqual(differ, [], 'store %d' % k)

    def test_the_record_says_what_was_written(self):
        rec = self.manifest['nativeCopies']['startTiles']
        self.assertGreater(rec['written'], 0)
        self.assertGreaterEqual(rec['floorsTaken'], 10)
        self.assertGreaterEqual(rec['coverTaken'], 10)
        self.assertGreaterEqual(rec['coverMade'], 1)
        self.assertGreater(rec['considered'], rec['written'])
        self.assertNotIn('linksMade', rec)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ClearedGround(unittest.TestCase):
    """LWR checks a route to the landing before the battle has rebuilt any of the made ground."""

    def test_clear_rechecks_cover_beside_a_deleted_prop_on_retained_ground(self):
        grid = native_copy.level_grid(lighting.Package(BAR))
        cleared = dict(grid=[grid[k] for k in ('nx', 'ny', 'nz')], parts={'pieces': {}})
        with tempfile.TemporaryDirectory() as d:
            state = native_copy.BuildState(BAR, d, 'MissingProp', [], hides=[dict(name=DUMPSTER)], cleared=cleared)
            record = native_copy.build(state)
            after = stores(lighting.Package(Path(d) / 'MissingProp.upk'))
        before = stores(lighting.Package(BAR))
        box = record['nativeCopies']['hidden'][0]['box']
        near = native_copy.changed_tiles([box], grid)
        around = start_tiles.around(near, [grid[k] for k in ('nx', 'ny', 'nz')])
        changed = [t for t in around if value(before[1], t) and value(before[1], t) != value(after[1], t)
                   and value(before[2], t) and value(after[2], t)]
        self.assertTrue(changed, 'The old prop still gives cover on the retained ground.')

    def test_a_flat_top_on_a_level_line_has_its_floor_and_links_at_load(self):
        self.check_deck(192.0, plate=True)

    def test_a_new_deck_has_its_walk_links_at_load(self):
        self.check_deck(208.0)

    def check_deck(self, height, plate=False):
        grid = native_copy.level_grid(lighting.Package(BAR))
        x, y, _ = OPEN
        at = [grid['ox'] + 96 * (x - 1), grid['oy'] + 96 * (y - 1), grid['oz'] + height]
        patch = dict(kind='ground', version=1, ground=dict(shape='patch', x0=0.0, x1=288.0, y0=0.0, y1=288.0))
        if plate:
            p = lighting.Package(BAR)
            comp = p.own(p.by_name['TheWorld.PersistentLevel.XComLevelActor_131'], 'StaticMeshComponent')
            material = p.name(p.refs(p.effective(comp, 'Materials'))[0])
            skin = dict(look=dict(mesh='x', material=material), map=dict(mode='box', repeat=256))
            top = dict(kind='plate', outline=[[0, 0], [288, 0], [288, 288], [0, 288]], z0=-64, z1=0, faces=['top'])
            patch = dict(kind='shell', version=1, shell=dict(role='ground', skins=[skin], parts=[top]))
        copies = [dict(actor='XComLevelActor_131', label='Deck', location=at, rotation=[0, 0, 0], generated=patch)]
        cleared = dict(grid=[grid[k] for k in ('nx', 'ny', 'nz')], parts={'pieces': {}})
        with tempfile.TemporaryDirectory() as d:
            record = native_copy.build(native_copy.BuildState(BAR, d, 'StartDeck', copies, cleared=cleared))
            m = tile_links.Map(lighting.Package(Path(d) / 'StartDeck.upk'))
        centre = (x, y, 3)
        deck = {(x + i, y + j, 3) for i in range(-1, 2) for j in range(-1, 2)}
        self.assertTrue(all(m.flag(t) & FLOOR for t in deck))
        links = [r for r in m.floor[centre]['links'] if not r['types']]
        self.assertEqual({r['to'] for r in links}, deck - {centre})
        self.assertEqual(len(links), 8)
        for r in links:
            t = r['to']
            self.assertAlmostEqual(r['cost'], 1.414 if t[0] != x and t[1] != y else 1.0, places=3)
            self.assertTrue(any(a['to'] == centre for a in m.floor[t]['links']))
        self.assertGreaterEqual(record['nativeCopies']['startTiles']['linksMade'], 40)

    def test_new_links_see_a_floor_taken_out_and_preserve_a_neighbours_baked_links(self):
        import diagonal_keep
        ld = diagonal_keep.Loaded(lighting.Package(BAR))
        x, y, z = OPEN
        removed, kept = (x + 1, y, z), (x - 1, y, z)
        patch = {t: dict(static=ld.flags[t], floor=dict(ld.floors[t]['record']), cover=0, location=None)
                 for t in (OPEN, kept)}
        patch[OPEN]['floor']['links'] = []
        patch[removed] = dict(static=start_tiles.SEED, floor=None, cover=0, location=None)
        original = list(patch[kept]['floor']['links'])
        self.assertTrue(original)
        start_tiles.link_new_floors(ld, patch)
        moves = {a['to'] for a in patch[OPEN]['floor']['links']}
        self.assertNotIn(removed, moves)
        self.assertIn(kept, moves)
        self.assertEqual(patch[kept]['floor']['links'], original)

    def test_a_kept_floor_relinks_only_its_step_to_a_changed_level(self):
        import diagonal_keep
        ld = diagonal_keep.Loaded(lighting.Package(BAR))
        x, y, z = OPEN
        old, new = (x + 1, y, z), (x + 1, y, z + 1)
        original = ld.floors[OPEN]['record']['links']
        self.assertIn(old, {a['to'] for a in original})
        moved = dict(ld.floors[old]['record'], links=[])
        # Cross a storey index by a short step, with the old tile no longer a floor.
        moved['loc'] = (*moved['loc'][:2], moved['loc'][2] + 6)
        patch = {old: dict(static=start_tiles.SEED, floor=None, cover=0, location=None),
                 new: dict(static=FLOOR, floor=moved, cover=0, location=None)}
        start_tiles.link_new_floors(ld, patch)
        self.assertIn(OPEN, {a['to'] for a in moved['links']})
        repaired = patch[OPEN]['floor']['links']
        self.assertIn(new, {a['to'] for a in repaired})
        self.assertNotIn(old, {a['to'] for a in repaired})
        self.assertEqual([world_links.encode_link(a) for a in repaired if a['to'] != new],
                         [world_links.encode_link(a) for a in original if a['to'] != old])
        self.assertEqual(patch[OPEN]['static'], ld.flags[OPEN])

    def test_a_floor_flag_without_a_record_is_not_a_destination(self):
        import diagonal_keep
        ld = diagonal_keep.Loaded(lighting.Package(BAR))
        x, y, z = OPEN
        missing = {(x + 1, y, z), (x - 1, y + 1, z), (x, y - 1, z + 1)}
        patch = {t: dict(static=FLOOR, floor=None, cover=0, location=None) for t in missing}
        floor = dict(ld.floors[OPEN]['record'], links=[])
        patch[OPEN] = dict(static=ld.flags[OPEN], floor=floor, cover=0, location=None)
        start_tiles.link_new_floors(ld, patch)
        moves = {a['to'] for a in floor['links']}
        self.assertTrue(moves.isdisjoint(missing))
        self.assertIn((x + 1, y + 1, z), moves)
        self.assertTrue(all(patch[t]['static'] == FLOOR for t in missing))


@unittest.skipUnless(POLICE and POLICE.exists(), NO_POLICE)
class PoliceStationRoad(unittest.TestCase):
    """KNOWN-BUGS.md KB-71 (F-382): the eight road tiles round URB_PoliceStation's flipped sedan, where a Build that
    deleted patch_policestation's low block over it took their cover off. The start tiles' passes over them give the
    bake's cover, so none is written: the road's tile centres stand inside its collision box, and the cover step's
    floor under its location meets it at the line's start."""
    ROAD = [(31, 6, 0), (32, 6, 0), (33, 6, 0), (34, 6, 0), (33, 9, 0), (34, 9, 0), (35, 7, 0), (35, 8, 0)]
    SEDAN = [(x, y, 0) for x in range(31, 35) for y in (7, 8)]

    @classmethod
    def setUpClass(cls):
        import diagonal_keep
        cls.ld = diagonal_keep.Loaded(lighting.Package(POLICE))

    def test_the_road_round_the_sedan_keeps_its_cover(self):
        planned = start_tiles.plan(self.ld, set(self.ROAD + self.SEDAN))
        for t in self.ROAD:
            with self.subTest(tile=t):
                self.assertTrue(self.ld.cover.get(t))          # low cover toward the sedan, as baked
                self.assertNotIn(t, planned, planned.get(t))


@unittest.skipUnless(INTRO and INTRO.exists(), NO_INTRO)
class IntroSkyDome(unittest.TestCase):
    """KNOWN-BUGS.md KB-73 (F-384): Act1_IntroLevel's sky dome keeps Blocks walking on, and its one collision element
    holds every tile of the map; the game's bake gives the tiles under it their floors all the same, so the occupancy
    step leaves the sky's backdrop out, and the start tiles' passes keep the floors the bake has."""

    @classmethod
    def setUpClass(cls):
        import diagonal_keep
        cls.ld = diagonal_keep.Loaded(lighting.Package(INTRO))

    def test_the_dome_fills_no_tile(self):
        sky = [pc for pc in self.ld.world.pieces if pc.sky]
        self.assertIn('XComLevelActor_127', [pc.name for pc in sky])
        self.assertTrue(all(not pc.occupancy for pc in sky))

    def test_the_floors_round_a_change_stay_floors(self):
        import diagonal_keep
        floors = [t for t in sorted(self.ld.flags, key=diagonal_keep._order) if self.ld.flags[t] & FLOOR][::25][:40]
        planned = start_tiles.plan(self.ld, set(floors))
        lost = [t for t in floors if t in planned and not planned[t]['static'] & FLOOR]
        self.assertEqual(lost, [])


if __name__ == '__main__':
    unittest.main()
