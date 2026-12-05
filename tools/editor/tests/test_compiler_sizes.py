"""The compiler and a piece sized or mirrored (`sizeBy`, research/editor-contracts.md section 19; the size tool plan,
stage Z1): a changed original sized alone or with a pose, and an added copy sized, build as copies carrying their
multiplier on the native edit's copies lane; their boxes, the lights they own and the moves of an assembly take the
size; a size that is no size, or on a record of a kind that takes none, is refused by a code."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from compiler import compile_project, native_split, world_box  # noqa: E402
from editor_fixtures import (PL, add, assembly_scene, codes, document, noted, part, refused, scene,  # noqa: E402
                             target, warned)
from export_math import multiply, transform  # noqa: E402
from light_edits import moved_light_pose  # noqa: E402

# the small scene's mesh 'm': its bounds' middle (0, 0, 50), half sizes (48, 48, 50)
SIZE = [2.0, 1.0, 0.5]


def native_copies(spec):
    return native_split(spec)[1]['copies']


def corners_box(m, lo=(-48, -48, 0), hi=(48, 48, 100)):
    """The world box of mesh 'm' under the 4 x 4 matrix `m`, from its eight corners."""
    pts = [[sum(m[i][k] * v[k] for k in range(3)) + m[i][3] for i in range(3)]
           for v in ([x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2]))]
    return [f(p[k] for p in pts) for k in range(3) for f in (min, max)]


class SizedOriginals(unittest.TestCase):
    def test_a_size_alone_builds_a_copy_where_the_map_has_the_piece(self):
        spec, report = compile_project(document([dict(target=target('XComLevelActor_2'), sizeBy=SIZE)],
                                                schemaVersion=14), scene())
        self.assertTrue(report['ok'], refused(report))
        (copy,) = native_copies(spec)
        self.assertEqual((copy['actor'], copy['location'], copy['rotation'], copy['sizeBy']),
                         ('XComLevelActor_2', [96.0, 0.0, 0.0], [0, 0, 0], SIZE))
        # its box is the mesh's at twice the length, half the height, where it stands
        self.assertEqual(copy['box'], [0.0, 192.0, -48.0, 48.0, 0.0, 50.0])
        self.assertEqual([h['name'] for h in native_split(spec)[1]['hides']], ['XComLevelActor_2'])
        (entity,) = report['entities']
        self.assertEqual((entity['kind'], entity['sizeBy']), ('move', SIZE))

    def test_one_each_way_is_no_size(self):
        spec, report = compile_project(document([dict(target=target('XComLevelActor_2'), sizeBy=[1, 1, 1])],
                                                schemaVersion=14), scene())
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(noted(report), ['unchanged'])
        self.assertIn('own pose and size', report['notes'][0]['message'])
        self.assertIsNone(spec['objects'] and native_copies(spec) or None)

    def test_a_size_with_a_pose_and_a_mirror(self):
        # turned a quarter and mirrored along its own X: the box is the mirrored mesh's, turned onto Y
        spec, report = compile_project(document([dict(target=target('XComLevelActor_2'), location=[96, 96, 0],
                                                      rotation=[0, 16384, 0], sizeBy=[-1, 1, 1])], schemaVersion=14),
                                       scene())
        self.assertTrue(report['ok'], refused(report))
        (copy,) = native_copies(spec)
        self.assertEqual(copy['sizeBy'], [-1.0, 1.0, 1.0])
        self.assertEqual(copy['box'], corners_box(transform([96, 96, 0], [0, 16384, 0], [-1, 1, 1])))

    def test_a_pre_scaled_donor_with_an_offset_component(self):
        # the donor stands at its own scale 2 by 2 by 1 and its component 16 up: each component lands at
        # T · R · diag(scale · sizeBy) · its own transform, so the offset stretches with the actor's Z
        s = scene()
        offset = next(o for o in s['objects'] if o['actor'] == PL + 'XComLevelActor_5')
        offset['scale'] = [2.0, 2.0, 1.0]
        spec, report = compile_project(document([dict(target=target('XComLevelActor_5'), sizeBy=[1.5, 1, 2])],
                                                schemaVersion=14), s)
        self.assertTrue(report['ok'], refused(report))
        (copy,) = native_copies(spec)
        m = multiply(transform([192, 0, 0], [0, 0, 0], [3.0, 2.0, 2.0]), transform([0, 0, 16], [0, 0, 0], [1, 1, 1]))
        self.assertEqual(copy['box'], [round(v, 3) for v in corners_box(m)])
        self.assertEqual(copy['box'][4:], [32.0, 232.0])
        self.assertEqual(world_box(offset, s['meshes'], [192, 0, 0], [0, 0, 0], size=[1.5, 1, 2]), corners_box(m))

    def test_an_untouched_sibling_sharing_its_mesh_stays(self):
        # XComLevelActor_1 and _2 draw the same mesh: sizing _2 builds nothing for _1
        spec, report = compile_project(document([dict(target=target('XComLevelActor_2'), sizeBy=SIZE)],
                                                schemaVersion=14), scene())
        self.assertEqual([c['actor'] for c in native_copies(spec)], ['XComLevelActor_2'])
        self.assertNotIn('XComLevelActor_1', [h['name'] for h in native_split(spec)[1]['hides']])
        self.assertEqual([e.get('target') for e in report['entities']], [PL + 'XComLevelActor_2'])

    def test_a_size_with_flags_state_or_the_floor_listing_rides_on_the_copy(self):
        spec, report = compile_project(document([dict(target=target('XComLevelActor_2'), sizeBy=SIZE,
                                                      hidesWithFloor=True)], schemaVersion=14), scene())
        self.assertTrue(report['ok'], refused(report))
        (copy,) = native_copies(spec)
        self.assertEqual((copy['sizeBy'], copy.get('hidesWithFloor')), (SIZE, True))
        self.assertNotIn('floorListings', native_split(spec)[1])

    def test_a_deleted_piece_builds_no_size(self):
        spec, report = compile_project(document([dict(target=target('XComLevelActor_2'), deleted=True, sizeBy=SIZE)],
                                                schemaVersion=14), scene())
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(noted(report, 'size'), ['size-deleted'])
        self.assertEqual(native_copies(spec), [])


class SizedCopies(unittest.TestCase):
    def test_an_added_copy_carries_its_size(self):
        rec = dict(add('XComLevelActor_1', 4, (480, 0, 0), (0, 16384, 0)), sizeBy=[1, 3, 1])
        spec, report = compile_project(document(added=[rec], schemaVersion=14), scene())
        self.assertTrue(report['ok'], refused(report))
        (copy,) = native_copies(spec)
        self.assertEqual((copy['sizeBy'], copy['label']), ([1.0, 3.0, 1.0], 'XComLevelActor_1_copy4'))
        # three times as wide along its own Y, which the quarter turn lays along the world's X
        self.assertEqual(copy['box'], [336.0, 624.0, -48.0, 48.0, 0.0, 100.0])
        (entity,) = report['entities']
        self.assertEqual((entity['kind'], entity['sizeBy']), ('add', [1.0, 3.0, 1.0]))

    def test_a_mirrored_copy_of_a_destructible(self):
        rec = dict(add('XComDestructibleActor_4', 2, (0, 192, 0)), sizeBy=[1, -1, 1])
        spec, report = compile_project(document(added=[rec], schemaVersion=14), scene())
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(native_copies(spec)[0]['sizeBy'], [1.0, -1.0, 1.0])
        self.assertEqual(native_copies(spec)[0]['box'], [-48.0, 48.0, 144.0, 240.0, 0.0, 100.0])


class CoverGap(unittest.TestCase):
    """A sized piece that gives cover, its face ending more than 32 and less than 56 units into a tile: the game fills
    that tile and the tile beyond finds no cover (compiler.cover_gaps; the size tool plan's Z0 run)."""
    # a destructible that collides and gives cover, on a tile's middle (the grid's corner -2784, -1920): its box at
    # scale 1 is x 96 to 192, y 0 to 96, 100 high, on the tile lines
    AT = (-2783.9998 + 96 * 30 + 48, 48, 0)

    def scene(self):
        s = scene()
        s['objects'].append(part('XComDestructibleActor_9', cls='XComDestructibleActor', at=self.AT,
                                 pieceFlags=dict(collides=True, roles=dict(cover='on'))))
        s['objects'].append(part('XComLevelActor_10', at=self.AT, pieceFlags=dict(collides=True, roles=dict(cover='off'))))
        return s

    def gaps(self, size, name='XComDestructibleActor_9', copy=False, flags=None):
        rec = dict(add(name, 5, self.AT), sizeBy=size) if copy else dict(target=target(name), sizeBy=size)
        if flags is not None:
            rec['flags'] = flags
        _, report = compile_project(document(*(([], [rec]) if copy else ([rec], [])), schemaVersion=14), self.scene())
        self.assertTrue(report['ok'], refused(report))
        return [w for w in report['warnings'] if w['code'] == 'cover-gap']

    def test_twice_as_long_ends_half_a_tile_in_on_both_ends(self):
        (w,) = self.gaps([2, 1, 1])
        self.assertEqual(w['sides'], ['-X', '+X'])
        self.assertIn('48 units into the tile past its -X side', w['message'])
        (w,) = self.gaps([2, 1, 1], copy=True)
        self.assertEqual(w['sides'], ['-X', '+X'])

    def test_sizes_that_keep_cover_or_change_no_extent_say_nothing(self):
        for size in ([1.5, 1, 1], [-1, 1, 1], [2, 1, 0.3]):      # 24 in (a tile filled up to its middle's edge, cover kept);
            with self.subTest(size=size):                        # a mirror; too low for the height cover is looked at
                self.assertEqual(self.gaps(size), [])
        self.assertEqual(self.gaps([2, 1, 1], 'XComLevelActor_10'), [], 'a piece that gives no cover')

    def test_the_cover_after_the_projects_flags_decides(self):
        """A flags edit's Cover, not the donor's: turned off, no warning; turned on, a piece that gave none warns."""
        for copy in (False, True):
            with self.subTest(copy=copy):
                self.assertEqual(self.gaps([2, 1, 1], copy=copy, flags=dict(cover=False)), [])
                (w,) = self.gaps([2, 1, 1], 'XComLevelActor_10', copy=copy, flags=dict(cover=True))
                self.assertEqual(w['sides'], ['-X', '+X'])

    def test_the_rule(self):
        o = [-2784.0, -1920.0]
        self.assertEqual(compiler.cover_gaps([48, 240, 0, 96, 0, 100], o), [('-X', 48), ('+X', 48)])
        self.assertEqual(compiler.cover_gaps([72, 216, 0, 96, 0, 100], o), [])
        self.assertEqual(compiler.cover_gaps([60, 228, 0, 96, 0, 100], o), [('-X', 36), ('+X', 36)])
        self.assertEqual(compiler.cover_gaps([40, 60, 0, 96, 0, 100], o), [], "in no tile's band")
        # EXP-118: a wall 80 thick across a tile line, 42 and 38 into the tiles each side: both; one 30 into its tile
        # on its -X side: not filled, so that side keeps cover (the game gave high cover there)
        self.assertEqual(compiler.cover_gaps([1110, 1190, -1732, -868, 14, 80], o), [('-X', 42), ('+X', 38)])
        self.assertEqual(compiler.cover_gaps([1410, 1490, -1588, -1012, 14, 113], o), [('+X', 50), ('-Y', 52), ('+Y', 44)])
        self.assertEqual(compiler.cover_gaps([60, 61, 0, 96, 0, 100], o), [], 'thinner than 4 units')
        self.assertEqual(compiler.cover_gaps([48, 240, 0, 96, 400, 500], o, 0.0), [('-X', 48), ('+X', 48)], 'on its own level')


class Refused(unittest.TestCase):
    def test_a_size_that_is_no_size_is_refused(self):
        for size in ([1, 0, 1], [1, 1], 'big', [1, 'x', 1], [1, float('inf'), 1], [True, 1, 1], None, [0.0000001, 2, 1]):
            with self.subTest(size=size):
                _, report = compile_project(document([dict(target=target('XComLevelActor_2'), sizeBy=size)],
                                                     schemaVersion=14), scene())
                self.assertTrue(report['ok'])
                self.assertEqual(codes(report), ['size'])
                _, report = compile_project(document(added=[dict(add('XComLevelActor_1', 4, (480, 0, 0)),
                                                                 sizeBy=size)], schemaVersion=14), scene())
                self.assertEqual(codes(report), ['size'])

    def test_a_size_on_a_kind_that_takes_none_is_refused(self):
        s = scene()
        s['lights'] = [dict(id='light:PointLight_40', actor=PL + 'PointLight_40', component=PL + 'PointLight_40.C',
                            actorClass='PointLight', sourcePackage='URB_Bar', layer='base', kind='point',
                            role='static', location=[0, 0, 200], rotation=[0, 0, 0], radius=512.0, brightness=1.0,
                            color=[1, 1, 1], enabled=True)]
        cover = dict(id='00000000-0000-4000-8000-000000000009', actor=PL + 'Cover_copy9',
                     template=dict(kind='cover', version=1), cover=dict(width=1, length=1, type='high', height=1),
                     location=[0, 0, 0], rotation=[0, 0, 0], sizeBy=SIZE)
        made = dict(add('XComFracLevelActor_11', 3, (0, 600, 0)), generated=dict(kind='fracWall', version=1),
                    sizeBy=SIZE)
        for what, doc in [('a light', document([dict(target=target('PointLight_40'), location=[0, 0, 300],
                                                     sizeBy=SIZE)], schemaVersion=14)),
                          ('a cover block', document(added=[cover], schemaVersion=14)),
                          ('a made piece', document(added=[made], schemaVersion=14)),
                          ('a light copy', document(added=[dict(id='00000000-0000-4000-8000-000000000008',
                                                                actor=PL + 'PointLight_40_copy8', template=dict(
                                                                    kind='spot', version=1), location=[0, 0, 0],
                                                                rotation=[0, 0, 0], sizeBy=SIZE)], schemaVersion=14)),
                          ('an effect copy', document(added=[dict(id='00000000-0000-4000-8000-000000000007',
                                                                  actor=PL + 'Emitter_copy7', kind='effect',
                                                                  location=[0, 0, 0], rotation=[0, 0, 0],
                                                                  sizeBy=SIZE)], schemaVersion=14))]:
            with self.subTest(what=what):
                spec, report = compile_project(doc, s)
                self.assertEqual(codes(report), ['size-kind'], refused(report))
                self.assertIn('keeps its own size', refused(report)[0]['message'])


class OwnedLights(unittest.TestCase):
    def light_scene(self):
        s = scene()
        s['lights'] = [dict(
            id='light:GeneratedMeshAreaLight_42', actor=PL + 'GeneratedMeshAreaLight_42',
            component=PL + 'GeneratedMeshAreaLight_42.SpotLightComponent_0', actorClass='GeneratedMeshAreaLight',
            sourcePackage='URB_Bar', layer='base', kind='spot', role='area', location=[136, 0, 60],
            rotation=[-16384, 0, 0], direction=[0, 0, -1], color=[1, 1, 1], brightness=1.0, enabled=True,
            castShadows=True, lightmapGuid='1' * 32, lightGuid='2' * 32, bakedInto=[], shadowMapped=[], channels=True,
            saved=[], referencedBy=[], radius=300.0, falloffExponent=2.0, innerConeAngle=10.0, outerConeAngle=40.0,
            emitterAttachment=dict(status='verified', reason='', owner=dict(
                target=target('XComLevelActor_2'), component=PL + 'XComLevelActor_2.StaticMeshComponent_0',
                objectId='XComLevelActor_2'), candidates=[], ownerMatrix=None, local=None, matcher=1))]
        for o in s['objects']:
            o['areaLights'] = ['light:GeneratedMeshAreaLight_42'] if o['id'] == 'XComLevelActor_2' else []
        return s

    def test_a_glowing_piece_sized_carries_its_light_to_the_sized_place(self):
        # the light 40 units ahead of the piece's place goes 80 ahead when the piece is twice as long, and points
        # down still; a mirrored copy's goes 40 behind
        spec, report = compile_project(
            document([dict(target=target('XComLevelActor_2'), sizeBy=[2, 1, 1])],
                     [dict(add('XComLevelActor_2', 5, (480, 0, 0)), sizeBy=[-1, 1, 1])], schemaVersion=14),
            self.light_scene())
        self.assertTrue(report['ok'], refused(report))
        area = {a['op']: a for a in next(o for o in spec['objects'] if o['type'] == 'lights')['area']}
        self.assertEqual(area['move']['location'], [176.0, 0.0, 60.0])
        self.assertEqual(area['copy']['location'], [440.0, 0.0, 60.0])
        for op in ('move', 'copy'):
            forward = transform([0, 0, 0], area[op]['rotation'], [1, 1, 1])
            self.assertAlmostEqual(forward[2][0], -1.0, places=6, msg=op)

    def test_a_light_mirrored_with_its_owner_points_to_the_mirrored_side(self):
        mirror = transform([0, 0, 0], [0, 0, 0], [-1, 1, 1])
        loc, rot = moved_light_pose([40, 0, 0], [0, 0, 0], mirror)       # facing +X
        self.assertEqual(loc, [-40.0, 0.0, 0.0])
        forward = [row[0] for row in transform([0, 0, 0], rot, [1, 1, 1])[:3]]
        self.assertEqual([round(v, 6) for v in forward], [-1.0, 0.0, 0.0])
        # a rigid move keeps its old answer exactly
        turn = transform([10, 0, 0], [0, 16384, 0], [1, 1, 1])
        self.assertEqual(moved_light_pose([40, 0, 0], [100, 200, 300], turn)[1], [100, 16584, 300])


class Assemblies(unittest.TestCase):
    CAR = ('XComDestructibleActor_24', 'XComFracLevelActor_25', 'XComDestructibleActor_26')

    def test_a_car_sized_whole_is_one_assembly_and_parts_sized_apart_split(self):
        s = assembly_scene()
        objs = {o['actor']: o for o in s['objects']}

        def sized(about, k):
            """Each part's record for the whole sized by k about `about`: its place k times as far from it."""
            out = []
            for name in self.CAR:
                o = objs[PL + name]
                at = [about[i] + k * (o['location'][i] - about[i]) for i in range(3)]
                out.append(dict(target=target(name), location=at, rotation=list(o['rotation']), sizeBy=[k, k, k]))
            return out
        spec, report = compile_project(document(sized(objs[PL + self.CAR[0]]['location'], 2.0), schemaVersion=14), s)
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(warned(report, 'assembly'), [])
        copies = native_copies(spec)
        self.assertEqual(sorted(c['actor'] for c in copies), sorted(self.CAR))
        self.assertEqual({c['assembly'] for c in copies}, {'move:XComDestructibleActor_24'})
        self.assertTrue(all(c['sizeBy'] == [2.0, 2.0, 2.0] for c in copies))
        # the glass sized about its own place, the body about its own: not one move, so each on its own
        recs = sized(objs[PL + self.CAR[0]]['location'], 2.0)
        recs[1]['location'] = list(objs[PL + self.CAR[1]]['location'])
        _, report = compile_project(document(recs, schemaVersion=14), s)
        self.assertEqual(warned(report, 'assembly'), ['assembly-split'])


class SchemaAndSplit(unittest.TestCase):
    def test_the_size_rides_the_copies_lane_only_where_given(self):
        spec, _ = compile_project(document([dict(target=target('XComLevelActor_2'), sizeBy=SIZE)],
                                           [add('XComLevelActor_1', 4, (480, 0, 0))], schemaVersion=14), scene())
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        self.assertEqual(copy['sizes'], [SIZE, None])
        natives = native_copies(spec)
        self.assertEqual([c.get('sizeBy') for c in natives], [SIZE, None])
        self.assertNotIn('sizeBy', natives[1])

    def test_an_older_schema_reads_as_it_is(self):
        # a field the project's schema had no word for is still read: the page refuses to save a size below 14, and
        # the compiler builds what the record says
        spec, report = compile_project(document([dict(target=target('XComLevelActor_2'), sizeBy=SIZE)]), scene())
        self.assertTrue(report['ok'], refused(report))
        self.assertEqual(native_copies(spec)[0]['sizeBy'], SIZE)
        self.assertNotIn('unknown-field', noted(report))
        self.assertGreaterEqual(compiler.SCHEMA_VERSION, 14)


if __name__ == '__main__':
    unittest.main()
