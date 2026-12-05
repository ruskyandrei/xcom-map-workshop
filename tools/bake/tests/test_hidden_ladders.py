"""Invisible ladders made from a recipe (hidden_ladders.py): a hidden XComLadder with its collision off on a box mesh of
its height, its LoopAnimations from its climb (a storey more over a parapet, found in the written map), its foot tile
queued and its top tile rebuilt first.

The recipe, geometry and loop checks run anywhere. The map-backed checks read the configured install
(tools/viewer/settings.py) and skip without it: URB_Bar, where ladders are built, and LWR's patch_bar.upk, whose hidden
ladders (XComLadder_11 and _15) the recipe was checked against. Nothing is read from LWR's patch to build a ladder."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
import hidden_ladders  # noqa: E402
import ladders  # noqa: E402
import lighting_records as lighting  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
import props as legacy_props  # noqa: E402

sys.path.insert(0, str(TOOLS / 'lab'))
import labpaths  # noqa: E402
from fixtures import export_bytes  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PATCH, NO_PATCH = labpaths.test_file('XCOM_PATCH_BAR_UPK', labpaths.lwr_cooked('patch_bar.upk'), 'patch_bar.upk')
# recipe version 1 as checked; a change to it is a new version
DIGEST_1 = '0d6b954b829734e994286cfc7afc7e6eb157907b5051acf99f1a75280569780a'
PL = 'TheWorld.PersistentLevel.'
# beside the bar: a drain pipe six storeys up to its roof, a lift of the same height beside it (one mesh for both),
# and a ladder that reaches no floor (no climb: made, with no tiles)
PIPE = dict(name='InvisibleLadder_1', type='pipe', location=[528.0, 0.0, 16.0], rotation=[0, 0, 0], height=384.0)
LIFT = dict(name='InvisibleLadder_2', type='lift', location=[528.0, 192.0, 16.0], rotation=[0, 0, 0], height=384.0)
LOOSE = dict(name='InvisibleLadder_3', type='ladder', location=[-2500.0, -1700.0, 16.0], rotation=[0, 16384, 0],
             height=150.0)


def props_list(p, i):
    """[(name, kind, struct or enum name, raw value)] of an export's tagged properties, in order."""
    e = p.exports[i - 1]
    b = export_bytes(p, i)
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    w = native_copy.Walker(p)
    return [(prop, kind, sub, b[v:v + size]) for prop, kind, sub, v, size in w.walk(b, start, len(b))]


def with_ends(p, ladder):
    """The ladder with its climb and ends as the game's link step finds them on the pristine map (tile_links.Map):
    the foot point's tile with floor, the top point's tile or the one under it with floor."""
    import tile_links
    m = tile_links.Map(p)
    top, foot = ladders.points(ladder['location'], ladder['rotation'], hidden_ladders.game_height(ladder['height']))
    tt, ft = m.at(top), m.at(foot)
    if not m.raw_flag(tt) & tile_links.FLOOR:
        tt = (tt[0], tt[1], tt[2] - 1)
    ok = m.raw_flag(tt) & tile_links.FLOOR and m.raw_flag(ft) & tile_links.FLOOR
    ends = dict(foot=list(ft), top=list(tt)) if ok else None
    return dict(ladder, ends=ends, climb=tt[2] - ft[2] if ok else None)


class Recipe(unittest.TestCase):
    def test_versions_and_digest(self):
        self.assertEqual(sorted(hidden_ladders.RECIPES), [1])
        self.assertEqual(hidden_ladders.recipe_digest(1), DIGEST_1)
        for bad in (0, 2, True, '1', None):
            with self.assertRaises(ValueError):
                hidden_ladders.recipe(bad)

    def test_types_are_the_games_three(self):
        """XGAction_ClimbLadder.ChooseAnims reads eType: Ladder (the class default, saved by none), Pipe, AirLift."""
        self.assertEqual(hidden_ladders.recipe(1)['types'],
                         dict(ladder=None, pipe='eLadderType_Pipe', lift='eLadderType_AirLift'))

    def test_the_mesh_stands_on_its_place_up_to_30_over_its_height(self):
        for h in (64, 192, 300, 384, 640):
            lo, hi = hidden_ladders.mesh_box(h)
            self.assertEqual(lo[2], 0.0)
            self.assertEqual(hi[2], h + 30)
            self.assertGreater(lo[0], 0)        # ahead of the actor, as a real ladder's rails
            # GetHeight: the bounds grown by 1 each way against the place: 32 over the height
            self.assertEqual(hidden_ladders.game_height(h), h + 32)
        self.assertEqual(hidden_ladders.mesh_name(384), 'Ladder_414')
        self.assertEqual(hidden_ladders.mesh_name(300.5), 'Ladder_330p5')
        # to a thousandth, the record's precision: two heights a few thousandths apart are two meshes
        self.assertEqual(hidden_ladders.mesh_name(1000.001), 'Ladder_1030p001')
        self.assertNotEqual(hidden_ladders.mesh_name(1000.001), hidden_ladders.mesh_name(1000.004))

    def test_a_one_storey_climb_is_taken_as_going_up(self):
        """The climb goes up when its start, the ladder's place + 40, is under its middle, GetHeight / 2
        (XComLadder.IsAtBottom; research/native/ladder-links.md, "The climb itself", answer 4): over 80 for any path."""
        for h in (64, 128, 192, 640):
            self.assertLess(40, hidden_ladders.game_height(h) / 2)

    def test_the_top_point_stands_in_the_top_tile_or_the_one_over_it(self):
        """Wherever the floors stand in their tiles, the top point (place + GetHeight + 8) of a path of whole storeys
        lies in the top floor's tile or the one over it, from where the game links the floor under it."""
        for offset in range(0, 64, 3):          # the foot floor's height in its tile
            for n in (1, 2, 3, 6, 10):
                top = offset + hidden_ladders.game_height(64 * n) + 8
                self.assertIn(int(top // 64), (n, n + 1), (offset, n))

    def test_loops_by_the_sized_ladders_rule(self):
        """A half loop a storey, three storeys of get-on and get-off (the census rule); between storeys the one
        nearer the climb, else the nearer; never under 0 (native_copy.loops_by_storeys, the sized ladders' too)."""
        # with no climb, by its height; with one, by its climb alone, a storey more over a parapet
        cases = [(192, None, False, 0), (256, None, False, 1), (384, None, False, 3), (576, None, False, 6),
                 (640, None, False, 7), (64, None, False, 0), (128, None, False, 0), (300, None, False, 2),
                 (288, None, False, 1), (300, 4, False, 1), (300, 5, False, 2), (384, 6, False, 3), (384, 5, False, 2),
                 (448, 6, False, 3), (384, 6, True, 4), (448, 6, True, 4), (64, 1, False, 0), (64, 1, True, 0),
                 (192, 3, True, 1)]
        for h, climb, parapet, want in cases:
            with self.subTest(h=h, climb=climb, parapet=parapet):
                self.assertEqual(hidden_ladders.loops(h, climb, parapet), want)

    def test_the_parapet_lines(self):
        """The game's lines at the top (DoClimbOverCheck): 32 over the top floor, along the facing from the place,
        -16 to 48 going up and 76 to 12 going down."""
        up, down = hidden_ladders.parapet_lines([100.0, 200.0, 16.0], [0, 16384, 0], 400.0)
        near = lambda a, b: all(abs(x - y) < 1e-9 for x, y in zip(a, b))       # noqa: E731
        self.assertTrue(near(up[0], (100.0, 184.0, 432.0)) and near(up[1], (100.0, 248.0, 432.0)))
        self.assertTrue(near(down[0], (100.0, 276.0, 432.0)) and near(down[1], (100.0, 212.0, 432.0)))

    def test_a_malformed_record_is_refused(self):
        for bad in (dict(PIPE, type='rope'), dict(PIPE, height=0), dict(PIPE, height=-64), dict(PIPE, height='64'),
                    dict(PIPE, height=True), dict(PIPE, version=3)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    hidden_ladders.check(bad)

    def test_the_foot_tiles_box_is_inside_the_tile(self):
        grid = dict(tx=-1000.0, ty=-2000.0, tz=-1.0)
        b = hidden_ladders.tile_box([3, 4, 2], grid)
        self.assertEqual(b, [-711.0, -617.0, -1615.0, -1521.0, 128.0, 190.0])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class BuiltInTheMap(unittest.TestCase):
    """Three ladders built in URB_Bar read back: their actors and mesh, the level's list, their climbs."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name) / 'ladders.upk'
        p = lighting.Package(BAR)
        cls.input = [with_ends(p, l) for l in (PIPE, LIFT, LOOSE)]
        g = package_grow.Grower(str(BAR))
        cls.actors, cls.firsts, cls.climbs, cls.records = hidden_ladders.add_ladders(g, p, cls.input)
        cls.level = native_copy.add_to_level(g, p, cls.firsts + cls.actors)
        g.write(str(out))
        cls.p, cls.q = p, lighting.Package(out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_fixture_climbs_as_planned(self):
        pipe, lift, loose = self.input
        self.assertEqual(pipe['ends'], dict(foot=[34, 20, 0], top=[35, 20, 6]))
        self.assertEqual(pipe['climb'], 6)
        self.assertIsNotNone(lift['ends'])
        self.assertIsNone(loose['ends'])

    def test_it_reads_back(self):
        hidden_ladders.read_back(self.q, self.records)
        r = self.records[0]
        self.assertEqual((r['loops'], r['gameHeight'], r['type']), (3, 416.0, 'pipe'))
        # a record that does not match the map is an error
        for bad in (dict(r, loops=2), dict(r, type='ladder'), dict(r, gameHeight=415.0)):
            with self.subTest(bad={k: bad[k] for k in ('loops', 'type', 'gameHeight')}):
                with self.assertRaises(ValueError):
                    hidden_ladders.read_back(self.q, [bad])

    def test_the_actor_is_a_hidden_ladder_with_its_collision_off(self):
        q = self.q
        for r, l in zip(self.records, self.input):
            with self.subTest(r['name']):
                a = r['actor']
                self.assertEqual(q.cls(a), 'XComLadder')
                self.assertEqual(q.exports[a - 1]['outer'], q.by_name['TheWorld.PersistentLevel'])
                self.assertEqual(q.exports[a - 1]['arch'], 0)
                self.assertTrue(q.own(a, 'bHidden'))
                self.assertIs(q.own(a, 'bCollideActors'), False)
                self.assertTrue(q.own(a, 'bIgnoreForCover'))
                self.assertEqual(q.own(a, 'Tag'), 'XComLadder')
                self.assertEqual(q.own(a, 'Location'), l['location'])
                self.assertEqual(q.own(a, 'Rotation'), l['rotation'] if any(l['rotation']) else None)
                comp = r['component']
                self.assertEqual(q.own(a, 'StaticMeshComponent'), comp)
                self.assertEqual(q.own(a, 'StaticMesh'), comp)
                self.assertEqual(q.own(a, 'CollisionComponent'), comp)
                self.assertIs(q.own(comp, 'CollideActors'), False)
                self.assertIs(q.own(comp, 'BlockRigidBody'), False)
                self.assertEqual(q.name(q.exports[comp - 1]['arch']), 'XComGame.Default__XComLadder.StaticMeshComponent0')
                self.assertEqual(lighting.component_record(q, comp)['unparsedSubclassBytes'], 0)
                # no scale anywhere (F-322, F-319): the height is the mesh's
                for export, prop in ((a, 'DrawScale3D'), (a, 'DrawScale'), (comp, 'Scale3D'), (comp, 'Scale')):
                    self.assertIsNone(q.own(export, prop), prop)
        types = [q.own(r['actor'], 'eType') for r in self.records]
        self.assertEqual(types, ['eLadderType_Pipe', 'eLadderType_AirLift', None])
        # saved at 0 too, so the parapet pass sets it in place
        self.assertEqual([q.own(r['actor'], 'LoopAnimations') for r in self.records], [3, 3, 0])

    def test_one_box_mesh_a_height_with_no_body_setup(self):
        q = self.q
        pipe, lift, loose = self.records
        self.assertEqual(pipe['mesh'], lift['mesh'])
        self.assertNotEqual(pipe['mesh'], loose['mesh'])
        for r, h in ((pipe, 384.0), (loose, 150.0)):
            m = r['mesh']
            self.assertEqual(q.cls(m), 'StaticMesh')
            self.assertEqual(q.name(m), 'XComMapEdLadder.' + hidden_ladders.mesh_name(h))
            self.assertIsNone(q.own(m, 'BodySetup'))
            bounds = list(q.native(m).unpack('7f'))
            self.assertEqual(q.native(m).unpack('7fi')[7], 0)       # no BodySetup in its native data either
            self.assertAlmostEqual(ladders.height(bounds), h + 32, places=4)
        package = q.exports[pipe['mesh'] - 1]['outer']
        self.assertEqual(q.name(package), 'XComMapEdLadder')

    def test_the_climbs_tiles_and_rebuild_order(self):
        q = self.q
        listed = set(native_copy.level_actors(q))
        pipe, lift, loose = self.records
        self.assertEqual([c['actor'] for c in self.climbs], [pipe['name'], lift['name']])
        for r in (pipe, lift):
            self.assertIn(r['actor'], listed)
            self.assertIn(r['tiles']['volume']['export'], listed)
            self.assertIn(r['topVolume']['export'], listed)
        # the loose one is made, with no tiles of its own
        self.assertIn(loose['actor'], listed)
        self.assertIsNone(loose['tiles'])
        self.assertIsNone(loose['topVolume'])
        order = native_copy.ladder_order(q, [dict(c, copy=q.name(c['export'])) for c in self.climbs])
        for o in order:
            self.assertIsNotNone(o['footPlace'])
            self.assertLess(o['topPlace'], o['footPlace'])

    def test_the_predictor_finds_both_links(self):
        """The bake's predictor (tile_links, the game's 0x777580) reads a ladder's height off its built mesh: height
        + 32, the compiler's number; its up and down links join the planned tiles."""
        import tile_links
        import tile_world
        q = self.q
        ours = {r['actor'] for r in self.records}
        m = tile_links.Map(q)
        world = tile_world.World(q, include=lambda a: a in ours)
        pr = tile_links.Predictor(m, world, q)
        for r in self.records:
            _, h = pr.ladder_frame(r['actor'])
            self.assertAlmostEqual(h, r['gameHeight'], places=3)
        # links among the ladders of the level: ours, and the bar's own
        lists = {}
        pr.ladders(lists)
        for r in self.records[:2]:
            foot, top = tuple(r['ends']['foot']), tuple(r['ends']['top'])
            up = [x for x in lists.get(m.wrapped(foot), []) if x['obj'] == r['actor']]
            down = [x for x in lists.get(m.wrapped(top), []) if x['obj'] == r['actor']]
            self.assertEqual([x['to'] for x in up], [top])
            self.assertEqual([x['to'] for x in down], [foot])
        self.assertFalse([x for v in lists.values() for x in v if x['obj'] == self.records[2]['actor']])

    def test_no_trace_meets_it(self):
        """Cover, height, pathing, sight, the engine's line checks and the occupancy step pass it by: its collision is
        off and its mesh has no BodySetup (tile_world, research/native/cover-build.md section 4)."""
        import tile_world
        q = self.q
        ours = {r['actor'] for r in self.records}
        world = tile_world.World(q, include=lambda a: a in ours)
        for r in self.records:
            x, y, z = r['location']
            with self.subTest(r['name']):
                # across its mesh (32 ahead of its place, x 16 to 48 along its facing: its yaw is 0 or a quarter)
                yaw = r['rotation'][1]
                ax = (32.0, 0.0) if yaw == 0 else (0.0, 32.0)
                side = (0.0, 200.0) if yaw == 0 else (200.0, 0.0)
                for h in (40.0, 100.0, r['height'] / 2):
                    a = (x + ax[0] - side[0], y + ax[1] - side[1], z + h)
                    b = (x + ax[0] + side[0], y + ax[1] + side[1], z + h)
                    for kind in ('cover', 'height', 'pathing', 'sight', 'engine'):
                        self.assertIsNone(world.trace(a, b, kind=kind), kind)
                        self.assertIsNone(world.trace(a, b, (20.0, 20.0, 20.0), kind=kind), kind)
                    centre = (x + ax[0], y + ax[1], z + h)
                    self.assertEqual(world.overlaps(centre, (20.0, 20.0, 20.0), 'occupancy'), [])
                    self.assertEqual(world.overlaps(centre, (20.0, 20.0, 20.0), 'engine'), [])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class OverAParapet(unittest.TestCase):
    """A path up the bar's wall where its own ladder climbs, to the roof behind its parapet, and the pipe of
    BuiltInTheMap, whose roof edge has none: the game's line at the top found in the written map
    (hidden_ladders.parapets), and the loops set again where it meets the parapet (native_copy.ladder_parapets)."""

    @classmethod
    def setUpClass(cls):
        from types import SimpleNamespace
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / 'parapet.upk'
        p = lighting.Package(BAR)
        wall = dict(name='InvisibleLadder_4', type='ladder', location=[432.0, 1296.0, 16.0], rotation=[0, -16384, 0],
                    height=384.0)
        # a lift up the same wall a tile east: its ride has no get-off over a parapet, so its loops stay
        lift = dict(wall, name='InvisibleLadder_5', type='lift', location=[528.0, 1296.0, 16.0])
        cls.input = [with_ends(p, l) for l in (wall, PIPE, lift)]
        g = package_grow.Grower(str(BAR))
        actors, firsts, climbs, records = hidden_ladders.add_ladders(g, p, cls.input)
        native_copy.add_to_level(g, p, firsts + actors)
        g.write(str(cls.out))
        cls.written = [r['loops'] for r in records]
        st = SimpleNamespace(p=p, ladder_records=records, made=[], ladders=climbs)
        cls.record = native_copy.ladder_parapets(st, cls.out)
        cls.records, cls.q = records, lighting.Package(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_wall_climbs_six_storeys_to_the_roof_behind_the_parapet(self):
        self.assertEqual(self.input[0]['ends'], dict(foot=[33, 33, 0], top=[33, 32, 6]))
        wall, pipe, lift = self.record
        # both lines meet the bar's roof edge, as at the bar's own ladder (4 loops for its 6 storeys)
        self.assertEqual((wall['up'], wall['down']), ('XComFracLevelActor_19', 'XComFracLevelActor_19'))
        self.assertEqual((pipe['up'], pipe['down']), (None, None))
        self.assertEqual(self.written, [3, 3, 3])
        self.assertEqual((wall['loops'], wall['was'], pipe['loops']), (4, 3, 3))
        self.assertNotIn('was', pipe)
        self.assertTrue(lift['up'] and lift['lift'])
        self.assertEqual(lift['loops'], 3)
        self.assertNotIn('was', lift)
        # each entry names its ladder's export and its name (two copies of one donor would share an actor)
        self.assertEqual([r['export'] for r in self.record], [r['actor'] for r in self.records])
        self.assertEqual([r['copy'] for r in self.record], ['InvisibleLadder_4', 'InvisibleLadder_1', 'InvisibleLadder_5'])

    def test_the_loops_are_set_in_the_map_and_read_back(self):
        q = self.q
        self.assertEqual([q.own(r['actor'], 'LoopAnimations') for r in self.records], [4, 3, 3])
        self.assertEqual([r['loops'] for r in self.records], [4, 3, 3])
        hidden_ladders.read_back(q, self.records)
        # the rest of the map as it was written: the ladders' other properties, the level's list
        listed = set(native_copy.level_actors(q))
        self.assertTrue({r['actor'] for r in self.records} <= listed)
        self.assertEqual(q.own(self.records[1]['actor'], 'eType'), 'eLadderType_Pipe')


@unittest.skipUnless(BAR and BAR.exists() and PATCH and PATCH.exists(), NO_PATCH if BAR and BAR.exists() else NO_BAR)
class MatchesLwrHelpers(unittest.TestCase):
    """The recipe against LWR's own hidden ladders (patch_bar's XComLadder_11, at no turn, and _15, turned), the
    reference it was checked against: the same class, archetypes, export flags, preambles and properties in their
    order, but for what an invisible ladder saves more (its type, its collision off) or the class default leaves out
    (no loops, no turn)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name) / 'lwr.upk'
        p = lighting.Package(BAR)
        # a ladder of the helpers' type (the default) and loop count, turned as _15 is
        cls.ladder = dict(name='InvisibleLadder_9', type='ladder', location=[528.0, 0.0, 16.0], rotation=[0, -16384, 0],
                          height=448.0, climb=7, ends=None)
        g = package_grow.Grower(str(BAR))
        _, _, _, cls.records = hidden_ladders.add_ladders(g, p, [cls.ladder])
        native_copy.add_to_level(g, p, [cls.records[0]['actor']])
        g.write(str(out))
        cls.q2, cls.q = lighting.Package(out), lighting.Package(PATCH)
        cls.ref = cls.q.by_name[PL + 'XComLadder_15']

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_helpers_are_what_the_recipe_was_checked_against(self):
        q = self.q
        self.assertTrue(q.own(self.ref, 'bHidden'))
        self.assertEqual(q.own(self.ref, 'LoopAnimations'), 4)
        self.assertEqual(self.records[0]['loops'], 4)

    def test_the_built_actor_saves_what_the_helpers_save(self):
        q, q2, r = self.q, self.q2, self.records[0]
        extra = {'actor': ('eType', 'bCollideActors'), 'component': ('CollideActors', 'BlockRigidBody')}
        pairs = (('actor', r['actor'], self.ref), ('component', r['component'], q.own(self.ref, 'StaticMeshComponent')))
        for part, ours, ref in pairs:
            with self.subTest(part):
                self.assertEqual(q2.cls(ours), q.cls(ref))
                oa, ra = q2.exports[ours - 1]['arch'], q.exports[ref - 1]['arch']
                self.assertEqual(q2.name(oa) if oa else None, q.name(ra) if ra else None)
                self.assertEqual(q2.exports[ours - 1]['flags'], q.exports[ref - 1]['flags'])
                mine = [x for x in props_list(q2, ours) if x[0].split('[')[0] not in extra[part]]
                theirs = props_list(q, ref)
                self.assertEqual([x[:3] for x in mine], [x[:3] for x in theirs])
                refs = ('StaticMeshComponent[0]', 'CollisionComponent[0]', 'StaticMesh[0]', 'Location[0]')
                for (name, kind, sub, a), (_, _, _, b) in zip(mine, theirs):
                    if name in refs or kind in ('NameProperty', 'ByteProperty', 'StructProperty'):
                        continue
                    self.assertEqual(a, b, name)
                e, re_ = q2.exports[ours - 1], q.exports[ref - 1]
                start = legacy_props.props_start(q2.data, e, q2.names) - e['off']
                rstart = legacy_props.props_start(q.data, re_, q.names) - re_['off']
                self.assertEqual(start, rstart)
                b2, rb = export_bytes(q2, ours), export_bytes(q, ref)
                tail, rtail = b2[q2.properties(ours)[1] - e['off']:], rb[q.properties(ref)[1] - re_['off']:]
                if part == 'component':
                    # the patch (licensee 0) ends after the LODData; EW's maps save their mesh-swap LOD records after
                    # it, as the cover blocks' components (F-79)
                    self.assertEqual(tail[:len(rtail)], rtail)
                else:
                    self.assertEqual(tail, rtail)
                if start == 26:
                    self.assertEqual(b2[8:12], rb[8:12])
                    self.assertEqual(b2[14:22], rb[14:22])
        # the parts the helpers save as structs and names, by value
        for prop in ('Tag', 'Rotation'):
            self.assertEqual(q2.own(r['actor'], prop), q.own(self.ref, prop), prop)
        self.assertEqual(len(q2.own(r['actor'], 'VisibilityBlockingData')),
                         len(q.own(self.ref, 'VisibilityBlockingData')))


if __name__ == '__main__':
    unittest.main()
