"""Fracturing walls made from numbers in the variant map (frac_walls.py; custom geometry plan, section 0, stage F3).

The columns rule and the request's checks on their own; then, with the configured install (tools/viewer/settings.py),
the proof of concept's build on the bar (no bake): three copies of URB_BarIntWallB_FRACTURED on the pavement, the
reference ('relit', its mesh the donor's), the twin (the donor's size) and the custom wall (four tiles with a doorway),
read back with a fresh reader: the new meshes written whole under XComMapEdGeo, each component's numbers as the
game's walls save them (F0), one painted colour for each new vertex, the columns by F0's rule, the tiles seeded over
the wall's own box."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
import fixtures  # noqa: E402
import frac_wall  # noqa: E402
import frac_walls  # noqa: E402
import gen_mesh  # noqa: E402
import labpaths  # noqa: E402
import lightmap_texels  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
POLICE, NO_POLICE = labpaths.install_map('URB_PoliceStation')
DEMOLITION, NO_DEMOLITION = labpaths.install_map('URB_Demolition_EWI')
ALLEY, NO_ALLEY = labpaths.install_map('URB_CommercialAlley')
ROADHOUSE, NO_ROADHOUSE = labpaths.install_map('CSmallScout_Roadhouse')
RESTAURANT, NO_RESTAURANT = labpaths.install_map('URB_CommercialRestaurant')
PL = 'TheWorld.PersistentLevel.'
DONOR = 'XComDecoFracLevelActor_17'
DOOR = dict(x0=96.0, x1=192.0, z0=-16.0, z1=160.0)
COPIES = [
    dict(actor=DONOR, location=[-1344.0, -192.0, 16.0], rotation=[0, 0, 0], label='Reference',
         generated=dict(kind='relit', version=1)),
    dict(actor=DONOR, location=[-576.0, -192.0, 16.0], rotation=[0, 0, 0], label='Twin',
         generated=dict(kind='fracWall', version=1, wall=dict(x0=-384.0, x1=192.0, openings=[], seed=1))),
    dict(actor=DONOR, location=[-192.0, -192.0, 16.0], rotation=[0, 0, 0], label='Custom',
         generated=dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=384.0, openings=[DOOR], seed=2))),
]


def overlap(a, b):
    return all(min(a[2 * k + 1], b[2 * k + 1]) - max(a[2 * k], b[2 * k]) > 0 for k in range(3))


def stage(src, out, edit):
    """transplant.stage_edit with the game's schema (fixtures.copies_build's `stage`)."""
    import transplant
    sys.path.insert(0, str(TOOLS / 'editor'))
    import schema as schema_module
    return transplant.stage_edit(src, out, edit, schema=schema_module.Schema(schema_module.build(BAR.parent)))


# The builds the classes share (fixtures.SharedBuild): each class's tests read one edit, its copies told apart by
# where they stand in the build (fixtures.CopiesPart). The edits of one build stand apart: none joins, stacks on or
# seeds the tiles of another, none lists a map's piece that another reads, so each edit's records are the ones it gets
# built alone (bar the new exports' indices). Two builds of the Bar, not one: Broken's pieces stand where MadeSlabs'
# do and its far roof seeds tiles the reference wall seeds; MadeWallInBuilding's walls seed tiles the joined walls
# seed and list the Bar's wall 16, whose columns JoinedMadeWalls reads. MadeSlabs reads the made cursors of the whole
# map, so bar_1 carries no other slab. The classes that keep a build of their own: the one made wall with a door
# (DoorInMadeWall) and the one group with a made wall (GroupWithMadeWall), each alone and both where the reference
# wall stands; the Bar's own pieces broken in place (MapBroken) and its refusals; a baked build (BakedLayout); ground
# on two other maps (GroundOnBackdrop) and the relight's GroundShapes; a made wall in a look of the roadhouse, whose
# donor brings another map's staged donors to the Bar (DonorWithUnsavedBounds).
BUILDS = fixtures.ModuleBuilds(
    bar_1=lambda: ({Built.EDIT: [dict(c) for c in COPIES], JoinedMadeWalls.EDIT: JoinedMadeWalls.copies(),
                    MadeSlabs.EDIT: MadeSlabs.copies()}, fixtures.copies_build(BAR, 'FracShared'), fixtures.CopiesPart),
    bar_2=lambda: ({Broken.EDIT: Broken.copies(), MadeWallInBuilding.EDIT: MadeWallInBuilding.copies()},
                   fixtures.copies_build(BAR, 'FracShared2'), fixtures.CopiesPart),
    station=lambda: ({StagedDonor.EDIT: StagedDonor.copies(), StagedDoorInMadeWall.EDIT: StagedDoorInMadeWall.copies()},
                     fixtures.copies_build(POLICE, 'FracStaged', stage=stage), fixtures.CopiesPart),
    alley=lambda: ({GroundOnStaticMeshActor.EDIT: GroundOnStaticMeshActor.copies(),
                    GroundOnStaticMeshActor.FLAGS_EDIT: GroundOnStaticMeshActor.copies(flags=dict(walking=False, cover=False))},
                   fixtures.copies_build(ALLEY, 'GroundShared'), fixtures.CopiesPart),
    roadhouse=lambda: ({DonorWithUnsavedBounds.EDIT: DonorWithUnsavedBounds.copies()},
                       fixtures.copies_build(BAR, 'FracRoadhouse', stage=stage), fixtures.CopiesPart))


def tearDownModule():
    BUILDS.close()


class SharedPart(fixtures.SharedPart):
    """A class whose tests read the edit EDIT of the shared build BUILD of BUILDS (fixtures.CopiesPart)."""
    BUILDS = BUILDS


class PaintQueries(unittest.TestCase):
    def test_wood_keeps_damage_channels_and_another_slots_paint(self):
        from types import SimpleNamespace

        def texture(name):
            return [{('ParameterName', 0): dict(value=name), ('ParameterValue', 0): dict(value=7)}]

        p = SimpleNamespace(effective=lambda comp, key: [1, 2], refs=lambda raw: raw, structs=lambda raw: raw,
                            own=lambda mat, key: texture('Diffuse_Mod' if mat == 1 else 'Diffuse_Base'),
                            name=lambda tex: 'TexLibrary_Floor.Textures.WoodFloorA_Charred_DIF')
        lod = dict(sections=[dict(first=0, slot=1, triangles=1), dict(first=3, slot=0, triangles=1)],
                   indices=(2, [3, 4, 5, 0, 1, 2]))
        boards, other = bytes.fromhex('08112233'), bytes.fromhex('fe557799')
        colours = [boards] * 3 + [other] * 3
        frac_walls.clean_wood(colours, frac_walls.wood_vertices(p, 3, lod))
        self.assertEqual(colours, [bytes.fromhex('0811ff33')] * 3 + [other] * 3)

    @unittest.skipUnless(RESTAURANT.exists(), NO_RESTAURANT)
    def test_restaurant_wood_slabs_keep_the_preview_boards_in_the_written_map(self):
        import looks
        names = ('BalconyLow', 'BalconyHigh', 'Roof384Deck')
        copies = []
        for i, name in enumerate(names):
            mesh = 'URB_CommercialRestaurant_FRAC.Meshes.URBComRest%s_FRACTURED' % name
            entry = looks.entry('slab', mesh)
            slab = dict(free=1, x0=0, y0=0, x1=768, y1=768, z0=-8, z1=0, seed=1, look=dict(mesh=mesh, measure=1))
            copies.append(dict(actor=entry['actor'], label=name, location=[-960 + i * 960, 0, 592], rotation=[0, 0, 0],
                               generated=dict(kind='fracSlab', version=3, slab=slab)))
        with tempfile.TemporaryDirectory() as folder:
            made = fixtures.copies_build(RESTAURANT, 'WoodSlabs')(Path(folder), {'wood': copies})
            q = made['q']
            rows = made['manifest']['nativeCopies']['copies']
            self.assertEqual([c['label'] for c in rows], list(names))
            for copy, row in zip(copies, rows):
                with self.subTest(look=copy['label']):
                    old = q.own(q.by_name[PL + copy['actor']], 'FracturedStaticMeshComponent')
                    donor = frac_walls.donor_paint(q, old, gen_mesh.read(q, q.own(old, 'StaticMesh')))
                    comp = q.own(row['export'], 'FracturedStaticMeshComponent')
                    mesh = gen_mesh.read(q, q.own(comp, 'StaticMesh'))
                    transferred = frac_walls.painted(donor, dict(mesh=mesh))
                    saved = frac_walls.donor_paint(q, comp, mesh)
                    slot = 4 if row['label'] == 'Roof384Deck' else 0
                    wood = np.flatnonzero(saved['slots'] == slot)
                    self.assertLess(min(transferred[k][2] for k in wood), 255)
                    self.assertEqual({mesh['lods'][0]['colours'][k][2] for k in wood}, {255})
                    for k in wood:
                        blue, green, _, alpha = transferred[k]
                        transferred[k] = bytes((blue, green, 255, alpha))
                    self.assertEqual(saved['colours'], transferred)

    def test_match_each_slot_and_keep_the_first_donor_in_a_tie(self):
        import numpy as np
        rng = np.random.default_rng(1709)
        source = rng.integers(-20, 21, size=(750, 3)).astype(float)
        source[:3] = [[1., 0., 0.], [-1., 0., 0.], [1., 0., 0.]]
        slots = np.arange(len(source)) % 2
        slots[:3] = 0
        pos = rng.integers(-25, 26, size=(600, 3)).astype(float)
        pos[:2] = [[0., 0., 0.], [1., 0., 0.]]
        targets = np.arange(len(pos)) % 3
        targets[:2] = 0
        out = [None] * len(pos)
        frac_walls._nearest(dict(positions=source, slots=slots, colours=list(range(len(slots)))),
                            pos, targets, np.arange(len(pos)), out, None, None, None)
        expected = []
        for point, slot in zip(pos, targets):
            ids = np.flatnonzero(slots == slot) if slot < 2 else np.arange(len(source))
            expected.append(ids[np.argmin(((source[ids] - point) ** 2).sum(1))])
        self.assertEqual(out, expected)
        self.assertEqual(out[:2], [0, 0])


class ShellMeshes(unittest.TestCase):
    def test_share_the_mesh_only_on_the_same_template_with_the_same_numbers(self):
        from unittest.mock import patch
        a, b = {'n': 1}, {'n': 2}
        def item(shell, donor):
            return (dict(resolved=dict(shell=shell)), 1, donor, 'donor%d' % donor, None, 'mesh')

        built = [item(a, 4), item(b, 4), item(dict(a), 4), item(a, 5)]
        with patch.object(frac_walls, '_shell_meshes', return_value=['first', 'second', 'other']) as assemble:
            frac_walls._assemble_shells(built)
        assemble.assert_called_once_with([(a, 'donor4'), (b, 'donor4'), (a, 'donor5')])
        self.assertEqual([row[4] for row in built], ['first', 'second', 'first', 'other'])
        self.assertIsNot(built[0][0], built[2][0])


class Columns(unittest.TestCase):
    GRID = dict(tx=-1.0, ty=-1.0, tz=-1.0)

    def test_a_column_for_each_tile_and_storey_listing_the_fragments_over_it(self):
        # four fragments a tile wide each, the first two a storey tall, the others two storeys
        boxes = [[96.0 * k - 1, 96.0 * k + 95, -12.0, 12.0, -1.0, 191.0 if k < 2 else 383.0] for k in range(4)]
        cols = frac_walls.columns(boxes, self.GRID)
        self.assertEqual(len(cols), 6)
        for c in cols:
            listed = [f for f, _ in c['frags']]
            self.assertEqual(listed, [f for f, b in enumerate(boxes) if overlap(b, c['box'])])
            self.assertEqual([z for _, z in c['frags']], sorted(z for _, z in c['frags']))
            self.assertAlmostEqual(c['box'][5] - c['box'][4], frac_walls.STOREY)
            self.assertEqual(c['box'][2:4], [-12.0, 12.0])
        # cut to the wall's ends: the last column stops at the last fragment's end
        self.assertAlmostEqual(max(c['box'][1] for c in cols), boxes[-1][1])

    def test_a_walls_posts_are_listed_in_no_column(self):
        # (the holding floors plan, Part D) the fragments held (a made wall's posts: here the first, over the first tile
        # edge, and the last two, past the last one) in none; a column that would list nothing else is none (the
        # stretches past those edges, each two storeys); the columns keep their boxes along the wall
        boxes = [[-9.0, 23.0, -12.0, 12.0, -1.0, 383.0]] + [[96.0 * k - 1 + 24, 96.0 * k + 95, -12.0, 12.0, -1.0, 383.0]
                                                            for k in range(4)]
        boxes += [[383.0, 391.0, -12.0, 12.0, -1.0, 191.0], [383.0, 391.0, -12.0, 12.0, 191.0, 383.0]]
        every = frac_walls.columns(boxes, self.GRID)
        cols = frac_walls.columns(boxes, self.GRID, held={0, 5, 6})
        self.assertEqual(len(cols), len(every) - 4)
        self.assertFalse({0, 5, 6} & {f for c in cols for f, _ in c['frags']})
        self.assertEqual({f for c in cols for f, _ in c['frags']}, {1, 2, 3, 4})
        self.assertEqual([c['box'][:2] for c in cols], [c['box'][:2] for c in every if c['box'][0] >= -1.0 and c['box'][1] <= 383.0])
        # a wall turned off the quarter turns the same, in its own frame
        turn = np.array([[0.8, -0.6, 0.0, 0.0], [0.6, 0.8, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]])
        local = [[b[0], b[1], -12.0, 12.0, b[4], b[5]] for b in boxes]
        cols = frac_walls.turned_columns(local, turn, self.GRID, held={0, 5, 6})
        self.assertEqual({f for c in cols for f, _ in c['frags']}, {1, 2, 3, 4})

    def test_a_wall_along_y_is_cut_along_y(self):
        boxes = [[-8.0, 8.0, 96.0 * k - 1, 96.0 * k + 95, -1.0, 191.0] for k in range(3)]
        cols = frac_walls.columns(boxes, self.GRID)
        self.assertEqual(len(cols), 3)
        self.assertTrue(all(c['box'][:2] == [-8.0, 8.0] for c in cols))

    def test_requests_are_checked(self):
        ok = dict(kind='fracWall', version=1, wall=dict(x0=0, x1=96, openings=[]))
        self.assertIs(frac_walls.check(ok), ok)
        self.assertEqual(frac_walls.check(dict(kind='relit', version=1))['kind'], 'relit')
        for bad in (None, dict(kind='wall'), dict(kind='fracWall', version=3, wall=ok['wall']),
                    dict(kind='fracWall', version=1, wall=dict(x0=0, x1=12)),
                    dict(kind='fracWall', version=1, wall=dict(x0=0, x1=39)),
                    dict(kind='fracWall', version=1, wall=dict(x0=0, x1=96, openings=[dict(x0=90, x1=120, z0=0, z1=10)]))):
            with self.assertRaises(ValueError):
                frac_walls.check(bad)

    def test_a_walls_local_box_is_its_solid_and_the_recipes_section(self):
        self.assertEqual(frac_walls.local_box(dict(x0=0.0, x1=384.0)), [8.0, 376.0, -12.0, 12.0, -16.0, 384.0])

    def test_the_compiler_knows_the_same_inset_and_shortest_wall(self):
        sys.path.insert(0, str(TOOLS / 'editor'))
        import compiler
        self.assertEqual(compiler.FRAC_WALL_END_INSET, frac_wall.RECIPE['endInset'])
        self.assertEqual(compiler.FRAC_WALL_MIN_LENGTH, frac_walls.MIN_LENGTH)


class MadeUpObjects:
    """What the LOD 0 readers ask of a package (frac_walls.lod0's `objects`): Enemy Within's licensee, objects 0 to 7."""
    header = dict(lic=64)

    def name(self, ref):
        from package import FormatError
        if not 0 <= ref <= 7:
            raise FormatError('Invalid object reference %d' % ref)
        return ref


def made_up_component(lods=1, shadow_maps=1):
    """(a mesh component's bytes, where its native data starts, the places of LOD 0's parts): 12 bytes standing for its
    tagged properties, then `lods` (the count saved) and one LOD record: shadow map 5 (the count saved `shadow_maps`),
    a texture lightmap of one light (textures 2, 3, 4), two painted colours, no positions; then EW's two empty mesh-swap
    LOD records and their two meshes (none)."""
    at = 12
    b = bytes(at) + struct.pack('<i', lods)
    where = dict(shadows=len(b))
    b += struct.pack('<2i', shadow_maps, 5) + struct.pack('<i', 0) + struct.pack('<2i', 2, 1) + bytes(16)
    where['slots'] = [(len(b) + 16 * k, len(b) + 16 * k + 4) for k in range(3)]
    b += b''.join(struct.pack('<i3f', ref, 1.0, 1.0, 1.0) for ref in (2, 3, 4))
    where['scale'], where['bias'], where['flag'] = len(b), len(b) + 8, len(b) + 16
    b += struct.pack('<4f', 0.25, 0.5, 0.125, 0.75) + b'\1' + struct.pack('<2I', 4, 2) + struct.pack('<2i', 4, 2) + bytes(8)
    where['end'] = len(b)
    b += struct.pack('<i', 0)
    empty = struct.pack('<3i', 0, 0, 0) + b'\0' + struct.pack('<i', 0)
    return b + empty + empty + struct.pack('<2i', 0, 0), at, where


class LodReaders(unittest.TestCase):
    """(follow-up 3.11) The made pieces' readers of a component's LOD 0 (the painted colours' place, the lightmap's
    places, a shadow map added) take their places from native_fields' one reader, which holds each count to the bytes:
    what does not read is a ValueError, not bytes read on past the record."""

    def test_tagged_edits_stop_at_the_native_payload_and_use_grown_names(self):
        from types import SimpleNamespace
        import model_breaks
        import native_copy
        names = ['None', 'ArrayProperty', 'EditorPaintedVisibleFragments', 'DestroyedChunks']
        g = SimpleNamespace(names=names, name=names.index)
        walker = native_copy.Walker(SimpleNamespace(names=['None']), g)
        data, at, _ = made_up_component()
        empty = bytes(4)
        painted = frac_walls.painted_arrays(g, walker, data, 4, empty, empty)
        raw = [frac_walls._tag(g, name, 'ArrayProperty', 4) + empty for name in names[2:]]
        self.assertEqual(painted, model_breaks._add_raw(walker, g, data, 4, raw))
        self.assertEqual(painted[native_copy.props_end(walker, painted, 4):], data[at:])
        self.assertEqual(frac_walls.painted_arrays(g, walker, painted, 4), data)
        with self.assertRaisesRegex(ValueError, '^no closing None$'):
            model_breaks._add_raw(walker, g, data[:at - 1], 4, raw)

    def test_the_places_are_the_records(self):
        data, at, where = made_up_component()
        objects = MadeUpObjects()
        self.assertEqual(frac_walls._lod_colours(data, at, objects), (where['flag'], where['end']))
        self.assertEqual(frac_walls.lightmap_offsets(data, at, objects),
                         dict(slots=where['slots'], scale=where['scale'], bias=where['bias']))
        out = frac_walls.set_shadow_refs(data, at, objects, add=6)
        self.assertEqual(frac_walls.lod0(out, at, objects)['shadowMaps']['refs'], [5, 6])
        self.assertEqual(out[where['shadows'] + 12:], data[where['shadows'] + 8:])
        # (follow-up 2.2) the donor's map taken out, the piece's own added in its place; or none left at all
        out = frac_walls.set_shadow_refs(data, at, objects, drop=[5], add=6)
        self.assertEqual(frac_walls.lod0(out, at, objects)['shadowMaps']['refs'], [6])
        self.assertEqual(out[where['shadows'] + 8:], data[where['shadows'] + 8:])
        out = frac_walls.set_shadow_refs(data, at, objects, drop=[5])
        self.assertEqual(frac_walls.lod0(out, at, objects)['shadowMaps']['refs'], [])
        self.assertEqual(out[where['shadows'] + 4:], data[where['shadows'] + 8:])
        self.assertEqual(frac_walls.set_shadow_refs(data, at, objects), data)

    def test_a_component_that_does_not_read_is_refused_by_each_reader(self):
        objects = MadeUpObjects()
        cases = {'no LOD record': made_up_component(lods=0),
                 'a LOD count past its end': made_up_component(lods=3),
                 'a shadow map count past its end': made_up_component(shadow_maps=1000)}
        readers = {'the painted colours': lambda data, at: frac_walls._lod_colours(data, at, objects),
                   'the lightmap': lambda data, at: frac_walls.lightmap_offsets(data, at, objects),
                   'a shadow map added': lambda data, at: frac_walls.set_shadow_refs(data, at, objects, add=6)}
        for case, (data, at, _) in cases.items():
            for reader, read in readers.items():
                with self.subTest(case=case, reader=reader):
                    with self.assertRaises(ValueError):
                        read(data, at)
        # and a shadow map that is no object of the package
        data, at, _ = made_up_component()
        with self.assertRaises(ValueError):
            frac_walls.set_shadow_refs(data, at, objects, add=99)


@unittest.skipUnless(BAR.exists(), NO_BAR)
class Built(SharedPart, unittest.TestCase):
    BUILD = 'bar_1'
    EDIT = 'three copies of the inside wall on the pavement: the reference (relit), the twin and the custom wall'

    @classmethod
    def setUpClass(cls):
        from package import Package
        super().setUpClass()
        cls.p = Package(BAR)

    @staticmethod
    def made(part):
        return [w for w in part.m['nativeCopies']['generatedWalls'] if w['kind'] == 'fracWall']

    def test_the_manifest_names_each_wall(self):
        with self.part() as part:
            nc = part.m['nativeCopies']
            self.assertEqual([(w['kind'], w['label']) for w in nc['generatedWalls']],
                             [('relit', 'Reference'), ('fracWall', 'Twin'), ('fracWall', 'Custom')])
            twin, custom = self.made(part)
            self.assertEqual((twin['fragments'], twin['solids'], custom['fragments'], custom['solids']), (30, 1, 27, 3))
            self.assertTrue(twin['painted'] and custom['painted'])
            self.assertEqual([c.get('generated') for c in nc['copies']], ['relit', 'fracWall', 'fracWall'])

    def test_the_reference_keeps_the_donors_mesh(self):
        with self.part() as part:
            q = part.q
            actor = q.by_name[PL + part.m['nativeCopies']['generatedWalls'][0]['copy']]
            comp = q.own(actor, 'FracturedStaticMeshComponent')
            self.assertEqual(q.name(q.own(comp, 'StaticMesh')), frac_wall.RECIPE['donor'])

    def test_placed_brick_chunks_belong_to_the_made_wall_and_its_fragments(self):
        import audit_world_geometry as audit
        import wall_debris
        with self.part() as part:
            q = part.q
            index = next(i for i in range(1, len(q.exports) + 1) if q.cls(i) == 'XComDestructionInstData')
            r = q.native(index)
            deco, piles, old = wall_debris.tables(q.data[r.pos:r.end], 0)
            self.assertGreater(len(old), 0)
            for made in self.made(part):
                actor = q.by_name[PL + made['copy']]
                for table, key in ((deco, 'brickChunks'), (piles, 'rubblePiles')):
                    found = [c for a, c in struct.iter_unpack('<ii', table) if a == actor]
                    self.assertEqual(len(found), 1, (made['copy'], key))
                    component, = found
                    self.assertEqual(q.own(component, 'm_DecoFracParent'), actor)
                    self.assertEqual(q.own(component, 'm_FracturedStaticMeshComponent'), q.own(actor, 'FracturedStaticMeshComponent'))
                    bits, placed = audit._bitfield(q, component), audit.instances(q, component)
                    self.assertEqual(len(placed), made[key])
                    self.assertEqual(len(bits), len(placed))
                    limit = made['fragments'] if key == 'brickChunks' else made['columns']
                    self.assertTrue(all(0 <= v < limit for v in bits))
                    for point in placed:
                        x, y, z, _ = lightmap_texels.world_matrix(q, component) @ point['matrix'][12:]
                        self.assertAlmostEqual(y, -192, delta=10)
                        self.assertGreater(z, -1)
                        self.assertLess(z, 410)

    def test_the_new_meshes_are_written_whole_under_our_package(self):
        with self.part() as part:
            q = part.q
            for w in self.made(part):
                mesh = q.by_name[w['mesh']]
                self.assertEqual(q.cls(mesh), 'FracturedStaticMesh')
                self.assertTrue(w['mesh'].startswith(frac_walls.PACKAGE + '.FracWall_'))
                m = gen_mesh.read(q, mesh)
                e = q.exports[mesh - 1]
                self.assertEqual(gen_mesh.write(m, m['at']), bytes(q.data[m['at']:e['off'] + e['size']]))
                self.assertEqual(q.cls(m['bodySetup']), 'RB_BodySetup')
                self.assertEqual(len(m['fractured']['fragments']), w['fragments'])

    def test_each_component_saves_its_numbers_as_the_games_walls_do(self):
        with self.part() as part:
            q = part.q
            for w in self.made(part):
                actor = q.by_name[PL + w['copy']]
                comp = q.own(actor, 'FracturedStaticMeshComponent')
                mesh = q.own(comp, 'StaticMesh')
                self.assertEqual(q.name(mesh), w['mesh'])
                m = gen_mesh.read(q, mesh)
                lod = m['lods'][0]
                self.assertEqual(q.own(comp, 'NumResourceIndices'), len(lod['indices'][1]))
                world = lightmap_texels.world_matrix(q, comp)
                pos = np.array(lod['positions'], float)
                z = (np.c_[pos, np.ones(len(pos))] @ world.T)[:, 2]
                self.assertAlmostEqual(q.own(comp, 'FragmentBoundsMinZ'), z.min(), 3)
                self.assertAlmostEqual(q.own(comp, 'FragmentBoundsMaxZ'), z.max(), 3)
                # one painted colour for each new vertex
                flag, _ = frac_walls._lod_colours(q.data, q.properties(comp)[1], q)
                self.assertEqual(q.data[flag], 1)
                self.assertEqual(struct.unpack_from('<2I', q.data, flag + 1), (4, len(pos)))

    def test_quick_light_skips_removed_sources_before_the_level_list_changes(self):
        import native_copy
        with self.part() as part:
            first = self.made(part)[0]['light']['piece']
        source = first.split('.')[-2]
        actor = native_copy.hidden_actor(self.p, source)
        with tempfile.TemporaryDirectory() as root:
            # An original moved away is hidden in exactly the same way as a delete.
            state = native_copy.BuildState(BAR, Path(root), 'LightExclusion', [dict(COPIES[1])],
                                           hides=[dict(name=source)])
            out = native_copy.build(state)
            wall, = out['nativeCopies']['generatedWalls']
            self.assertEqual(wall['light']['kind'], 'even')
            self.assertNotEqual(wall['light']['piece'].split('.')[-2], source)
            self.assertEqual(out['nativeCopies']['hidden'][0]['export'], actor)
        # Empty neighbourhoods keep the donor. No selection can leak from a cached search.
        box = [-960, -384, -200, -184, 0, 208]
        light = frac_walls.even_light(self.p, box)
        self.assertIsNotNone(light)
        self.assertIsNone(frac_walls.even_light(self.p, box, skip=native_copy.level_actors(self.p)))
        self.assertEqual(frac_walls.even_light(self.p, box)['piece'], light['piece'])

    def test_a_build_without_baking_gives_each_wall_one_even_light_from_a_piece_near_it(self):
        # (M2, D9) every vertex at one texel (a coordinate scale of 0) of a lit piece of the map near the wall
        with self.part() as part:
            q = part.q
            for w in self.made(part):
                self.assertEqual(w['light']['kind'], 'even')
                comp = q.own(q.by_name[PL + w['copy']], 'FracturedStaticMeshComponent')
                lm = frac_walls.lightmap_offsets(q.data, q.properties(comp)[1], q)
                self.assertEqual(struct.unpack_from('<2f', q.data, lm['scale']), (0.0, 0.0))
                bias = struct.unpack_from('<2f', q.data, lm['bias'])
                self.assertTrue(all(0.0 < b < 1.0 for b in bias))
                for tex, _ in lm['slots'][:2]:
                    index = struct.unpack_from('<i', q.data, tex)[0]
                    self.assertEqual(q.cls(index), 'LightMapTexture2D')
                self.assertGreater(w['light']['light'], 0.0)
                self.assertIn(w['light']['piece'], q.by_name)

    def test_without_baking_the_dominant_light_is_the_even_light_pieces(self):
        # (M2 item 2) the shadow map of the piece the even light comes from, at a texel of its rectangle; or, where it
        # has none, the light listed irrelevant
        import shadowmaps
        with self.part() as part:
            q = part.q
            moon = frac_walls.dominant_shadow(q)['guid']
            for w in self.made(part):
                comp = q.own(q.by_name[PL + w['copy']], 'FracturedStaticMeshComponent')
                maps = shadowmaps.shadow_maps(q, comp)
                listed = q.own(comp, 'IrrelevantLights', b'')
                piece = q.by_name[w['light']['piece']]
                theirs = [sm for sm in shadowmaps.shadow_maps(q, piece) if sm['guid'] == moon.hex()]
                if theirs:
                    self.assertEqual(len(maps), 1)
                    self.assertEqual((maps[0]['guid'], maps[0]['texture'], maps[0]['scale']),
                                     (moon.hex(), theirs[0]['texture'], [0.0, 0.0]))
                    self.assertEqual(q.exports[maps[0]['export'] - 1]['outer'], comp)
                    self.assertNotIn(moon, listed)
                    self.assertFalse(w['shadowMap']['irrelevant'])
                else:
                    self.assertEqual(maps, [])
                    self.assertIn(moon, listed)
                    self.assertTrue(w['shadowMap']['irrelevant'])

    def test_a_baked_build_gives_each_wall_its_own_rectangle_of_its_size(self):
        # (M2; smaller built maps plan, F-151) set_light on the donor's own record: its slots pointed at textures of
        # the wall's own (own_light's) and the rectangle the wall's mesh asks for one texel in from their corner (the
        # source map's record: no build)
        p = self.p
        comp = p.own(p.by_name[PL + DONOR], 'FracturedStaticMeshComponent')
        e = p.exports[comp - 1]
        data = bytes(p.data[e['off']:e['off'] + e['size']])
        at = p.properties(comp)[1] - e['off']
        self.assertEqual(frac_walls.atlas_size(p, comp), (1024, 1024))
        for rect, size in (((80, 208), (128, 256)), ((900, 200), (1024, 256))):
            out = frac_walls.set_light(data, at, dict(kind='rect', rect=rect, textures=[7, 8, 0], size=size), p)
            self.assertEqual(len(out), len(data))
            lm = frac_walls.lightmap_offsets(out, at, p)
            self.assertEqual([struct.unpack_from('<i', out, t)[0] for t, _ in lm['slots'][:2]], [7, 8])
            self.assertEqual(struct.unpack_from('<2f', out, lm['scale']), (rect[0] / size[0], rect[1] / size[1]))
            self.assertEqual(struct.unpack_from('<2f', out, lm['bias']), (1 / size[0], 1 / size[1]))

    def test_the_columns_list_the_fragments_over_them(self):
        with self.part() as part:
            q = part.q
            for w in self.made(part):
                actor = q.by_name[PL + w['copy']]
                comp = q.own(actor, 'FracturedStaticMeshComponent')
                m = gen_mesh.read(q, q.own(comp, 'StaticMesh'))
                world = lightmap_texels.world_matrix(q, comp)
                lod = m['lods'][0]
                pos = np.array(lod['positions'], float)
                wpos = (np.c_[pos, np.ones(len(pos))] @ world.T)[:, :3]
                idx = lod['indices'][1]
                points = {}
                for s in lod['sections']:
                    for f, (first, n) in enumerate(s['fragments']):
                        points.setdefault(f, set()).update(idx[first:first + 3 * n])
                fbox = {f: [v for k in range(3) for v in (wpos[sorted(vs), k].min(), wpos[sorted(vs), k].max())]
                        for f, vs in points.items() if vs}
                cols = q.structs(q.own(actor, 'FragmentColumns'))
                self.assertEqual(len(cols), w['columns'])
                for c in cols:
                    b = struct.unpack('<6fB', c[('Bounds', 0)]['value'])
                    box = [b[0], b[3], b[1], b[4], b[2], b[5]]
                    saved = [(it.get(('FragIndex', 0), {}).get('value', 0), it.get(('MinZ', 0), {}).get('value', 0.0))
                             for it in q.structs(c.get(('FragCache', 0), {}).get('value'))]
                    self.assertEqual({f for f, _ in saved}, {f for f, fb in fbox.items() if overlap(fb, box)})
                    self.assertEqual([z for _, z in saved], sorted(z for _, z in saved))
                    for f, z in saved:
                        self.assertAlmostEqual(z, fbox[f][4], 3)
                    self.assertEqual(q.structs(c.get(('DestructibleCache', 0), {}).get('value')), [])

    def test_the_tiles_are_seeded_over_each_walls_own_box(self):
        with self.part() as part:
            # (the manifest lists the copies in the order asked)
            copies = dict(zip((c['label'] for c in COPIES), part.m['nativeCopies']['copies']))
            ref, twin, custom = (copies[k]['tiles']['tiles'] for k in ('Reference', 'Twin', 'Custom'))
            self.assertEqual(twin[0] - ref[0], 8)               # the twin is the reference's box, eight tiles east
            self.assertEqual(twin[1] - twin[0], ref[1] - ref[0])
            self.assertLess(custom[1] - custom[0], twin[1] - twin[0])   # the custom wall is shorter than the donor


@unittest.skipUnless(BAR.exists() and POLICE.exists(), NO_POLICE)
class BakedLayout(unittest.TestCase):
    """(M2) A baked Build's made walls before the relight fills them (it is left out here): each wall's lightmap its
    own rectangle of its cloned atlas, the wall's size at the donor's density, and a shadow map of the moon of its own
    (a cloned ShadowMap2D and texture, the same rectangle), the moon off its IrrelevantLights; a 2-tile and a 16-tile
    wall on the Bar. Beside them a block made on the Bar's asphalt (XComLevelActor_131, outdoors: its own shadow map of
    the moon, laid out for the asphalt plane, is neither cloned nor listed; follow-up 2.2)."""
    WALLS = [dict(actor=DONOR, location=[-576.0, -192.0, 16.0], rotation=[0, 0, 0], label='Two',
                  generated=dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=192.0, openings=[], seed=1))),
             dict(actor=DONOR, location=[-1536.0, 384.0, 16.0], rotation=[0, 0, 0], label='Sixteen',
                  generated=dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=1536.0, openings=[], seed=2))),
             dict(actor='XComLevelActor_131', location=[-1728.0, -1440.0, 0.0], rotation=[0, 0, 0], label='Block',
                  generated=dict(kind='ground', version=1,
                                 ground=dict(shape='block', x0=0.0, x1=192.0, y0=0.0, y1=96.0, height=64.0)))]

    @classmethod
    def setUpClass(cls):
        from unittest import mock
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)

        def no_relight(cmd, check):
            (out / 'Baked.fixture.json').write_text('{}', encoding='utf-8')
        with mock.patch.object(native_copy.subprocess, 'run', no_relight):
            cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'Baked', [dict(c) for c in cls.WALLS], bake=True,
                                                             cache='Baked_Lighting'))
        cls.q = Package(out / 'grown' / BAR.name)
        made = cls.m['nativeCopies']['generatedWalls']
        cls.walls = [w for w in made if w['kind'] == 'fracWall']
        (cls.block,) = [w for w in made if w['kind'] == 'ground']

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_each_wall_has_a_lightmap_rectangle_of_its_size_in_its_own_atlas(self):
        import lightmap_fields
        import lightmap_textures
        p = __import__('package').Package(BAR)
        donor = lightmap_fields.component_fields(p, p.own(p.by_name[PL + DONOR], 'FracturedStaticMeshComponent'))
        donor_slots = {s['index'] for s in donor['lods'][0]['lightmap']['slots']}
        q = self.q
        rects = []
        for w in self.walls:
            comp = q.own(q.by_name[PL + w['copy']], 'FracturedStaticMeshComponent')
            lm = lightmap_fields.component_fields(q, comp)['lods'][0]['lightmap']
            rw, rh = w['lightmapRect']
            self.assertEqual(w['light'], dict(kind='rect', rect=w['lightmapRect']))
            # (F-151) textures of its own, the rectangle's size with a texel's ring, a power of two each way, inside
            # the map whole; the rectangle one texel in from their corner
            size = (lightmap_textures.power_of_two(rw + 2, 4), lightmap_textures.power_of_two(rh + 2, 4))
            for s in lm['slots'][:2]:
                self.assertEqual((q.own(s['index'], 'SizeX'), q.own(s['index'], 'SizeY')), size)
                self.assertIs(q.effective(s['index'], 'NeverStream'), True)
                self.assertTrue(all(m['inline'] for m in lightmap_fields.texture_fields(q, s['index'])['mips']))
            self.assertEqual(lm['coordinateScale'], [rw / size[0], rh / size[1]])
            self.assertEqual(lm['coordinateBias'], [1 / size[0], 1 / size[1]])
            self.assertFalse({s['index'] for s in lm['slots'] if s['index'] > 0} & donor_slots)
            rects.append(rw * rh)
        # sixteen tiles of wall take about eight times the texels of two (the ends and trims are the same)
        self.assertGreater(rects[1], 5 * rects[0])

    def test_each_wall_has_a_shadow_map_of_the_moon_of_its_own(self):
        import shadowmaps
        q = self.q
        moon = frac_walls.dominant_shadow(q)['guid']
        textures = set()
        for w in self.walls:
            comp = q.own(q.by_name[PL + w['copy']], 'FracturedStaticMeshComponent')
            maps = shadowmaps.shadow_maps(q, comp)
            self.assertEqual(len(maps), 1)
            sm = maps[0]
            self.assertEqual(sm['guid'], moon.hex())
            self.assertFalse(sm['factor'])
            self.assertEqual(q.exports[sm['export'] - 1]['outer'], comp)
            self.assertEqual(q.cls(sm['texture']), 'ShadowMapTexture2D')
            size = (q.own(sm['texture'], 'SizeX'), q.own(sm['texture'], 'SizeY'))
            rw, rh = w['lightmapRect']
            # (F-151) a texture of its own, the rectangle's size with its ring
            self.assertEqual(size, frac_walls.own_shadow_size(w['lightmapRect']))
            self.assertEqual(sm['scale'], [rw / size[0], rh / size[1]])
            self.assertEqual(sm['bias'], [1 / size[0], 1 / size[1]])
            textures.add(sm['texture'])
            self.assertTrue(w['shadowMap']['own'])
            # the donor lists the moon irrelevant (an inside wall): the made wall doesn't
            self.assertNotIn(moon, q.own(comp, 'IrrelevantLights', b''))
            # the relight finds it: a receiver of the moon
            self.assertIn(comp, [ci for _, ci, _, _ in shadowmaps.dominant_receivers(q, shadowmaps.dominant_lights(q))])
        self.assertEqual(len(textures), 2)

    def test_a_block_on_an_outdoor_donor_lists_its_own_shadow_map_of_the_moon_alone(self):
        # (follow-up 2.2) the asphalt plane lists a shadow map of the moon laid out for its own mesh: the copy clones
        # neither it nor its texture, and the block lists its own map alone
        import shadowmaps
        from package import Package
        p, q, b = Package(BAR), self.q, self.block
        moon = frac_walls.dominant_shadow(q)['guid'].hex()
        donor_maps = [sm for sm in shadowmaps.shadow_maps(p, p.own(p.by_name[PL + 'XComLevelActor_131'], 'StaticMeshComponent'))
                      if sm['guid'] == moon]
        self.assertEqual(len(donor_maps), 1)
        comp = q.own(q.by_name[PL + b['copy']], 'StaticMeshComponent')
        (sm,) = shadowmaps.shadow_maps(q, comp)
        self.assertEqual((sm['guid'], sm['factor'], q.exports[sm['export'] - 1]['outer']), (moon, False, comp))
        size = (q.own(sm['texture'], 'SizeX'), q.own(sm['texture'], 'SizeY'))
        rw, rh = b['lightmapRect']
        self.assertEqual(size, frac_walls.own_shadow_size(b['lightmapRect']))
        self.assertEqual((sm['scale'], sm['bias']), ([rw / size[0], rh / size[1]], [1 / size[0], 1 / size[1]]))
        self.assertTrue(b['shadowMap']['own'])
        self.assertEqual(b['shadowMap']['donorMapsLeftOut'], [donor_maps[0]['path'].split('.')[-1]])
        # no clone of the donor's map (no other shadow map under the block's component) nor of its texture
        self.assertEqual([i for i in range(1, len(q.exports) + 1)
                          if q.cls(i) == 'ShadowMap2D' and q.exports[i - 1]['outer'] == comp], [sm['export']])
        (copy,) = [c for c in self.m['nativeCopies']['copies'] if c['label'] == 'Block']
        self.assertNotIn(donor_maps[0]['path'], copy['exports'])
        self.assertNotIn(p.name(donor_maps[0]['texture']), copy['textures'])
        self.assertIn(comp, [ci for _, ci, _, _ in shadowmaps.dominant_receivers(q, shadowmaps.dominant_lights(q))])
        # the walls, on an inside donor that lists no map of the moon, leave none out
        self.assertTrue(all('donorMapsLeftOut' not in w['shadowMap'] for w in self.walls))


class DoorInMadeWall(unittest.TestCase):
    """(M3 item 4) A door standing in a made wall's doorway is listed in the wall's columns, so the two break together:
    URB_Bar's door 7 and its frame (XComInteractiveLevelActor_7, XComDestructibleActor_65, listed in the inner wall
    XComDecoFracLevelActor_16's columns where they stand) copied into the doorway of a made wall on the pavement (a
    half turn, as the wall's yaw is the door's wall's turned), as one door: frac_columns.edit_columns lists them where
    their original's listing lands, now in the made wall's columns."""
    DOOR = ['XComInteractiveLevelActor_7', 'XComDestructibleActor_65']
    WALL = dict(actor=DONOR, location=[-1728.0, -192.0, 16.0], rotation=[0, 0, 0], label='Made',
                generated=dict(kind='fracWall', version=1, wall=dict(
                    x0=0.0, x1=384.0, openings=[dict(x0=96.0, x1=192.0, z0=-16.0, z1=160.0)], seed=5)))

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        copies = [dict(cls.WALL)]
        for n in cls.DOOR:
            # the doorway's tile centre (x -1584) and the wall's line; the door's yaw a half turn from its own
            copies.append(dict(actor=n, location=[-1584.0, -192.0, 16.0], rotation=[0, 0, 0],
                               assembly='add:XComInteractiveLevelActor_7_copy', family='door'))
        cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'FracDoor', copies))
        cls.q = Package(out / 'FracDoor.upk')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_door_and_its_frame_are_in_the_made_walls_columns_at_its_doorway(self):
        q = self.q
        nc = self.m['nativeCopies']
        sec = {c['actor']: c for c in nc['copies']}
        wall = sec[DONOR]['export']
        doors = [sec[n]['export'] for n in self.DOOR]
        cols = []
        for c in q.structs(q.own(wall, 'FragmentColumns')):
            b = struct.unpack('<6f', c[('Bounds', 0)]['value'][:24])
            names = [e[('DestructibleActor', 0)]['value'] for e in q.structs(c.get(('DestructibleCache', 0), {}).get('value'))]
            cols.append(([b[0], b[3]], names))
        for d in doors:
            at = [x for x, names in cols if d in names]
            # in the columns round the doorway (its tile and the tiles beside it, both storeys), each once
            self.assertGreaterEqual(len(at), 4, q.name(d))
            self.assertTrue(all(-1728 - 1 <= x[0] and x[1] <= -1440 + 1 for x in at), at)
            self.assertTrue(all(names.count(d) <= 1 for _, names in cols))


class GroupWithMadeWall(unittest.TestCase):
    """(M3 item 4, F-101's limit) A group that breaks together with a made wall: its prop (a copy of URB_Bar's
    XComDestructibleActor_4, standing against the wall's face) and a map's own prop left in place are listed in the
    wall's columns they stand by (frac_walls.group_columns), and a group of one prop with a wall links no children."""
    PROP = 'XComDestructibleActor_4'

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        p = Package(BAR)
        cls.prop_box = native_copy.piece_box(p, p.by_name[PL + cls.PROP], [-1490.0, -170.0, 16.0], [0, 0, 0])
        copies = [dict(actor=DONOR, location=[-1728.0, -192.0, 16.0], rotation=[0, 0, 0], label='Made', wallGroup=1,
                       generated=dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=384.0, openings=[], seed=7))),
                  dict(actor=cls.PROP, location=[-1490.0, -170.0, 16.0], rotation=[0, 0, 0], label='Prop', breakGroup=1)]
        cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'FracGroup', copies))
        cls.q = Package(out / 'FracGroup.upk')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_prop_is_listed_in_the_columns_it_stands_by(self):
        q = self.q
        nc = self.m['nativeCopies']
        sec = {c['label']: c for c in nc['copies']}
        wall, prop = sec['Made']['export'], sec['Prop']['export']
        at = []
        for c in q.structs(q.own(wall, 'FragmentColumns')):
            b = struct.unpack('<6f', c[('Bounds', 0)]['value'][:24])
            names = [e[('DestructibleActor', 0)]['value'] for e in q.structs(c.get(('DestructibleCache', 0), {}).get('value'))]
            if prop in names:
                at.append([b[0], b[3], b[2], b[5]])
        self.assertTrue(at)
        box = self.prop_box
        for x0, x1, z0, z1 in at:
            # each column it is in meets its box grown by 24
            self.assertTrue(x0 < box[1] + 24 and x1 > box[0] - 24 and z0 < box[5] + 24 and z1 > box[4] - 24, (at, box))
        self.assertEqual([len(d['columns']) for d in nc['groupListings']], [len(at)])


@unittest.skipUnless(BAR.exists(), NO_BAR)
class HoldingSlabMovedWithItsNeighbour(unittest.TestCase):
    """(The holding floors plan, B1; review of the holding floors branch, finding 1) A made slab that holds, made on a
    copy of URB_Bar's roof XComFracLevelActor_3 moved 960 along x, and a copy of the facade under it
    (XComDecoFracLevelActor_10, whose columns list the roof's) moved by the same 960: the facade's copy keeps its
    links to the moved roof (frac_columns.move_columns' partners), but the slab has no columns, so no piece of the
    built map keeps a FracActorCache entry naming it."""
    DX = 960.0

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        copies = [dict(actor='XComDecoFracLevelActor_10', label='Facade', location=[-1056.0 + cls.DX, 672.0, 16.0],
                       rotation=[0, 32768, 0]),
                  dict(actor='XComFracLevelActor_3', label='Roof', location=[-1056.0 + cls.DX, 576.0, 400.0],
                       rotation=[0, 0, 0], generated=dict(kind='fracSlab', version=1, slab=dict(
                           x0=0.0, x1=384.0, y0=0.0, y1=288.0, seed=4)))]
        cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'FracHeldNeighbour', copies, bake=False))
        cls.q = Package(out / 'FracHeldNeighbour.upk')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_no_piece_lists_the_holding_slab(self):
        q = self.q
        sec = {c['label']: c['export'] for c in self.m['nativeCopies']['copies']}
        roof, facade = sec['Roof'], sec['Facade']
        self.assertTrue({r['label']: r for r in self.m['nativeCopies']['generatedWalls']}['Roof'].get('holds'))
        self.assertEqual(list(q.structs(q.own(roof, 'FragmentColumns'))), [])
        named = []
        for i in range(1, len(q.exports) + 1):
            if q.cls(i) not in ('XComFracLevelActor', 'XComDecoFracLevelActor') or not q.own(i, 'FragmentColumns'):
                continue
            for k, c in enumerate(q.structs(q.own(i, 'FragmentColumns'))):
                entries = q.structs(c.get(('FracActorCache', 0), {}).get('value'))
                named += [(q.name(i), k) for e in entries if e[('FracActor', 0)]['value'] == roof]
        self.assertEqual(named, [])
        # (the facade's copy keeps its columns: only its entries naming the slab went)
        self.assertTrue(list(q.structs(q.own(facade, 'FragmentColumns'))))


class NeighbourRule(unittest.TestCase):
    """(M3 item 3) The game's rule for the neighbour lists (research/native/frac-neighbours.md): a column lists another
    piece's column when its box touches or overlaps that column's box cut to that piece's bounds grown by one."""

    def test_touching_counts_and_the_cut_is_the_other_pieces(self):
        import frac_walls
        a = [0, 96, -8, 8, 0, 192]
        self.assertTrue(frac_walls.lists_column(a, [96, 192, -8, 8, 0, 192], [None] * 6))          # touching
        self.assertFalse(frac_walls.lists_column(a, [97, 192, -8, 8, 0, 192], [None] * 6))
        # a top-storey column reaching over its piece: cut to the piece's top (100) grown by one, a column over it
        # isn't listed by it, but it lists that column (the one-way listings of F-69)
        tall = [0, 96, 8, 30, 192, 384]
        self.assertFalse(frac_walls.lists_column(tall, [0, 96, -8, 8, 0, 192], [None, None, None, None, 0, 100]))
        self.assertTrue(frac_walls.lists_column([0, 96, -8, 8, 0, 192], tall, [None] * 6))


@unittest.skipUnless(BAR.exists(), NO_BAR)
class JoinedMadeWalls(SharedPart, unittest.TestCase):
    """(M3 items 2 and 3) Made walls that meet, built in URB_Bar: an L (M1 along x, running through; M2 a quarter turn
    from its far end, butting) and a T's stem (M3) on the Bar's own inside wall XComDecoFracLevelActor_16 (along x at
    y 672). Their columns and the walls they touch list each other's by the game's rule, at the joint only. The L has
    its posts (the holding floors plan, Part D), in none of its columns."""
    MAP_WALL = 'XComDecoFracLevelActor_16'
    BUILD = 'bar_1'
    EDIT = 'an L of made walls (M1 running through, M2 butting) and a T\'s stem (M3) on the Bar\'s inside wall 16'

    @staticmethod
    def copies():
        def wall(label, at, yaw, ends=None, posts=None):
            w = dict(x0=0.0, x1=384.0, openings=[], seed=3)
            gen = dict(kind='fracWall', version=1, wall=w)
            if ends or posts:
                gen = dict(kind='fracWall', version=2, wall=dict(w, **({'ends': ends} if ends else {}),
                                                                 **({'posts': posts} if posts else {})))
            return dict(actor=DONOR, location=at, rotation=[0, yaw, 0], label=label, generated=gen)
        # (the posts at the L's corner the compiler gives them, the holding floors plan's Part D; the stem meets a wall
        # of the map's, which gives none)
        return [wall('M1', [-1536.0, 1440.0, 16.0], 0, ['free', 'through'], [[360.0, 392.0]]),
                wall('M2', [-1152.0, 1440.0, 16.0], 16384, posts=[[8.0, 24.0]]),
                wall('M3', [-1440.0, 672.0, 16.0], 16384)]

    def exports(self, part):
        export = {c['label']: c['export'] for c in part.m['nativeCopies']['copies']}
        export[self.MAP_WALL] = part.q.by_name[PL + self.MAP_WALL]
        return export

    @staticmethod
    def columns(q, i):
        out = []
        for c in q.structs(q.own(i, 'FragmentColumns')):
            b = struct.unpack('<6f', c[('Bounds', 0)]['value'][:24])
            lists = [(e[('FracActor', 0)]['value'], e.get(('ColumnIndex', 0), {'value': 0})['value'])
                     for e in q.structs(c.get(('FracActorCache', 0), {}).get('value'))]
            out.append(dict(box=[b[0], b[3], b[1], b[4], b[2], b[5]], lists=lists))
        return out

    def test_the_through_wall_reaches_the_far_face(self):
        with self.part() as part:
            sec = {r['label']: r for r in part.m['nativeCopies']['generatedWalls']}
            self.assertAlmostEqual(sec['M1']['box'][1], -1152.0 + 8.0, 3)
            self.assertAlmostEqual(sec['M2']['box'][2], 1440.0 + 8.0, 3)        # butting on M1's face

    def test_the_l_and_the_t_list_each_other_at_the_joint_only(self):
        with self.part() as part:
            q, e = part.q, self.exports(part)
            listings = {(d['wall'], d['other']) for d in part.m['nativeCopies']['neighbourListings']}
            name = lambda i: q.name(i).split('.')[-1]  # noqa: E731
            self.assertIn((name(e['M1']), name(e['M2'])), listings)
            self.assertIn((name(e['M3']), self.MAP_WALL), listings)
            for a, b in (('M1', 'M2'), ('M2', 'M1'), ('M3', self.MAP_WALL), (self.MAP_WALL, 'M3')):
                cols = self.columns(q, e[a])
                hits = [k for k, c in enumerate(cols) if any(x == e[b] for x, _ in c['lists'])]
                self.assertTrue(hits, (a, b))
                # only the columns at the joint: reaching it or within the corner square's half of it
                joint = {'M1': -1152.0, 'M2': 1440.0, 'M3': 672.0, self.MAP_WALL: -1440.0}[a]
                axis = 1 if a in ('M2', 'M3') else 0
                for k in hits:
                    box = cols[k]['box']
                    self.assertLessEqual(max(box[2 * axis] - joint, joint - box[2 * axis + 1]), 8.0, (a, b, box))
            # M2 and M3 are far apart: nothing between them
            self.assertFalse(any(x == e['M3'] for c in self.columns(q, e['M2']) for x, _ in c['lists']))

    def test_the_posts_are_held_in_no_column(self):
        # (the holding floors plan, Part D) the L's posts: their fragments saved not destroyable and in none of their
        # wall's columns, every other fragment in one
        with self.part() as part:
            q, e = part.q, self.exports(part)
            rec = {r['label']: r for r in part.m['nativeCopies']['generatedWalls']}
            for label in ('M1', 'M2'):
                comp = q.own(e[label], 'FracturedStaticMeshComponent')
                frags = gen_mesh.read(q, q.own(comp, 'StaticMesh'))['fractured']['fragments']
                held = {f for f, x in enumerate(frags) if x['destroyable'] == 0}
                self.assertTrue(held, label)
                self.assertEqual(rec[label]['posts'], len(held))
                listed = {it.get(('FragIndex', 0), {}).get('value', 0) for c in q.structs(q.own(e[label], 'FragmentColumns'))
                          for it in q.structs(c.get(('FragCache', 0), {}).get('value'))}
                self.assertFalse(held & listed, label)
                self.assertEqual(held | listed, set(range(len(frags))), label)
            self.assertNotIn('posts', rec['M3'])

    def test_every_listing_follows_the_rule(self):
        with self.part() as part:
            q, e = part.q, self.exports(part)
            cols = {n: self.columns(q, e[n]) for n in ('M1', 'M2', 'M3', self.MAP_WALL)}
            boxes = {r['label']: r['box'] for r in part.m['nativeCopies']['generatedWalls']}
            comp = q.own(e[self.MAP_WALL], 'FracturedStaticMeshComponent')
            bounds = {n: boxes[n] for n in ('M1', 'M2', 'M3')}
            bounds[self.MAP_WALL] = [None] * 4 + [q.own(comp, 'FragmentBoundsMinZ'), q.own(comp, 'FragmentBoundsMaxZ')]
            by_export = {e[n]: n for n in cols}
            for a, rows in cols.items():
                for c in rows:
                    for actor, index in c['lists']:
                        b = by_export.get(actor)
                        if b is None or (a == self.MAP_WALL and b == self.MAP_WALL):
                            continue
                        self.assertTrue(frac_walls.lists_column(c['box'], cols[b][index]['box'], bounds[b]), (a, b, index))


@unittest.skipUnless(BAR.exists(), NO_BAR)
class MadeWallInBuilding(SharedPart, unittest.TestCase):
    """(M3 item 7) A made wall standing in one of the map's buildings is in that building's cutaway by the game
    editor's rule for its own box: the twin of URB_Bar's inside wall at the donor's own place lands in the floors the
    Bar lists the donor in, with the same CutdownFloor; a one-storey wall there in the ground floor only."""
    BUILD = 'bar_2'
    EDIT = 'the inside wall\'s twin where the donor stands and a one-storey wall beside it, in the Bar\'s building'

    @staticmethod
    def copies():
        pose = dict(location=[-1056.0, 864.0, 16.0], rotation=[0, 49152, 0])
        return [dict(actor=DONOR, label='Twin', generated=dict(kind='fracWall', version=1,
                                                             wall=dict(x0=-384.0, x1=192.0, openings=[], seed=1)), **pose),
                dict(actor=DONOR, label='Low', location=[-1152.0, 864.0, 16.0], rotation=[0, 49152, 0],
                     generated=dict(kind='fracWall', version=1, wall=dict(x0=-384.0, x1=192.0, openings=[], seed=2,
                                                                          storeys=1)))]

    @classmethod
    def setUpClass(cls):
        from package import Package
        super().setUpClass()
        cls.p = Package(BAR)

    @staticmethod
    def listings(p, actor):
        out = {}
        level = p.by_name[PL[:-1]]
        for i in range(1, len(p.exports) + 1):
            if p.cls(i) != 'XComBuildingVolume' or p.exports[i - 1]['outer'] != level:
                continue
            for k, floor in enumerate(p.structs(p.own(i, 'Floors'))):
                for e in p.structs(floor.get(('m_aCachedActors', 0), {}).get('value')):
                    if e[('ResidentActor', 0)]['value'] == actor:
                        out.setdefault(p.name(i).split('.')[-1], []).append(
                            [k, e.get(('CutdownFloor', 0), {'value': 0})['value']])
        return out

    def test_the_twin_is_listed_where_the_donor_is(self):
        donor = self.listings(self.p, self.p.by_name[PL + DONOR])
        self.assertTrue(donor)
        with self.part() as part:
            sec = {c['label']: c['export'] for c in part.m['nativeCopies']['copies']}
            self.assertEqual(self.listings(part.q, sec['Twin']), donor)
            found = {d['wall']: d for d in part.m['nativeCopies']['madeWallFloors']}
            twin = found[part.q.name(sec['Twin']).split('.')[-1]]
            self.assertEqual({twin['building']: twin['floors']}, donor)

    def test_a_building_made_in_the_editor_takes_a_made_walls_own_box(self):
        # (the source map's record: no build)
        import buildings
        box = [0.0, 96.0, -12.0, 12.0, 0.0, 208.0]
        self.assertEqual(buildings.piece_box(self.p, dict(source=self.p.by_name[PL + DONOR], box=box), {}), box)

    def test_a_one_storey_wall_is_in_the_ground_floor_only(self):
        # its floor and its CutdownFloor (follow-up 4.1): the donor has bCutoutMask, so a wall is listed on the lowest
        # floor it reaches alone, the highest its CutdownFloor: the ground floor and 1 for a one-storey wall, whose top
        # meets the upper floor's volume, as the Bar's own three one-storey walls (0 to 214 high) are listed; the
        # twin, two storeys, has 2 (the donor's [[0, 2]])
        with self.part() as part:
            sec = {c['label']: c['export'] for c in part.m['nativeCopies']['copies']}
            low = self.listings(part.q, sec['Low'])
            self.assertEqual(list(low.values()), [[[0, 1]]])


@unittest.skipUnless(BAR.exists(), NO_BAR)
class MadeSlabs(SharedPart, unittest.TestCase):
    """(M5) Slabs made from numbers in URB_Bar: a roof on a copy of the bar's roof (XComFracLevelActor_3) over a made wall, and an upper floor on a copy of the bar's upstairs strip
    (XComFracLevelActor_17, turned a half turn). The roof breaks in battle (`breaksInBattle`), the floor holds (the
    holding floors plan, B1 and B3)."""
    ROOF, FLOOR = 'XComFracLevelActor_3', 'XComFracLevelActor_17'
    BUILD = 'bar_1'
    EDIT = 'a made roof over a made wall and a made upper floor on the Bar\'s upstairs strip turned a half turn'

    @classmethod
    def copies(cls):
        return [dict(actor=cls.ROOF, label='Roof', location=[-1728.0, -1056.0, 400.0], rotation=[0, 0, 0],
                     generated=dict(kind='fracSlab', version=1, breaksInBattle=True,
                                    slab=dict(x0=0.0, x1=384.0, y0=0.0, y1=288.0, seed=4,
                                              holes=[dict(x0=96.0, x1=192.0, y0=96.0, y1=192.0)]))),
                dict(actor=cls.FLOOR, label='Floor', location=[-1056.0, -768.0, 0.0], rotation=[0, 32768, 0],
                     generated=dict(kind='fracSlab', version=1,
                                    slab=dict(x0=0.0, x1=288.0, y0=480.0, y1=672.0, seed=5, look='floor'))),
                dict(actor=DONOR, label='Under', location=[-1728.0, -960.0, 16.0], rotation=[0, 0, 0],
                     generated=dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=384.0, openings=[], seed=6)))]

    @staticmethod
    def sections(part):
        return {c['label']: c['export'] for c in part.m['nativeCopies']['copies']}

    def test_the_slabs_are_made_with_their_own_mesh_and_keep_their_floor_flags(self):
        with self.part() as part:
            q, sec = part.q, self.sections(part)
            for label in ('Roof', 'Floor'):
                actor = sec[label]
                comp = q.own(actor, 'FracturedStaticMeshComponent')
                self.assertTrue(q.name(q.own(comp, 'StaticMesh')).split('.')[-1].startswith('FracSlab_'), label)
                self.assertIsNone(q.own(comp, 'EditorPaintedVisibleFragments'))
                self.assertTrue(q.effective(actor, 'bPathColliding', False), label)
                self.assertTrue(q.effective(actor, 'bCanStepUpOn', False), label)
            rec = {r['label']: r for r in part.m['nativeCopies']['generatedWalls']}
            self.assertEqual(rec['Roof']['kind'], 'fracSlab')
            # the roof's box: x -1728 to -1344, y -1056 to -768, its plate 398 to 402
            for got, want in zip(rec['Roof']['box'], [-1728.0, -1344.0, -1056.0, -768.0, 398.0, 402.0]):
                self.assertAlmostEqual(got, want, 2)
            # the floor turned a half turn: its mesh's y 480 to 672 lies at y -1440 to -1248, its top at 194
            for got, want in zip(rec['Floor']['box'], [-1344.0, -1056.0, -1440.0, -1248.0, 192.0, 194.0]):
                self.assertAlmostEqual(got, want, 2)

    def test_a_slabs_columns_follow_the_slabs_rule(self):
        with self.part() as part:
            q = part.q
            cols = list(q.structs(q.own(self.sections(part)['Roof'], 'FragmentColumns')))
            self.assertEqual(len(cols), 5 * 4)            # 4 by 3 tiles: a column a cell, the last row and column 1 wide
            boxes = [struct.unpack('<6f', c[('Bounds', 0)]['value'][:24]) for c in cols]
            # cells from the slab's corner less one unit, cut across to the fragments they list
            self.assertAlmostEqual(min(b[0] for b in boxes), -1728.0, 2)
            self.assertAlmostEqual(min(b[1] for b in boxes), -1056.0, 2)
            self.assertAlmostEqual(max(b[3] for b in boxes), -1344.0, 2)
            self.assertAlmostEqual(min(b[2] for b in boxes), 398.0 - 1.0, 2)

    def test_the_slabs_bring_cursor_floors_breaking_under_them(self):
        # (M5b, F-128) the bar's four map-wide cursor volumes are taken out and stand again round the slabs; over the
        # floor (192 to 194) the floors break at 190 and over the roof (398 to 402) at 396, 2 under each underside
        # (EXP-80 run G), the map's floor numbers kept. The made cursors are the whole map's: no other edit of the
        # shared build makes a slab, so they are this edit's
        import shell
        with self.part() as part:
            rec = part.manifest['nativeCopies']['madeCursors']
            self.assertEqual(len(rec['hidden']), 4)
            over = [a for a in rec['added'] if a['over']]

            def bands(foot):
                return sorted((round(a['box'][2]), round(a['box'][5]), a['floor']) for a in over
                              if all(abs(a['box'][k] - v) < 0.01 for k, v in zip((0, 1, 3, 4), foot)))
            self.assertEqual(bands([-1344.0, -1440.0, -1056.0, -1248.0]),
                             [(0, 190, 1), (190, 402, 2), (402, 594, 3), (594, 768, 4)])
            self.assertEqual(bands([-1728.0, -1056.0, -1344.0, -768.0]),
                             [(0, 210, 1), (210, 396, 2), (396, 594, 3), (594, 768, 4)])
            self.assertEqual(len(over), 8)
            # what the bar's volumes covered outside the slabs stands again at the same heights and floors
            for a in rec['added']:
                if not a['over']:
                    self.assertIn((round(a['box'][2]), round(a['box'][5]), a['floor']),
                                  [(0, 210, 1), (210, 402, 2), (402, 594, 3), (594, 768, 4)])
            # read back: the clones listed, the bar's own not
            q = part.q
            live = shell.listed(q)
            listed = [i for i in shell.actors(q, 'XComCursorVolume') if i in live]
            self.assertEqual(sorted(q.name(i).split('.')[-1] for i in listed), sorted(a['copy'] for a in rec['added']))
            self.assertFalse(set(rec['hidden']) & {q.name(i).split('.')[-1] for i in listed})

    def test_a_slab_that_holds_saves_no_columns_and_no_fragment_a_blast_takes(self):
        # (the holding floors plan, B1) the floor holds: no FragmentColumns (L1), every fragment of its mesh saved not
        # destroyable (L2), a mesh of another name than the same numbers breaking would have, and its component's
        # bPreventChunkRemoval on, which its donor (the bar's upstairs strip) leaves off
        import frac_slab
        with self.part() as part:
            q, sec = part.q, self.sections(part)
            actor = sec['Floor']
            self.assertEqual(list(q.structs(q.own(actor, 'FragmentColumns'))), [])
            comp = q.own(actor, 'FracturedStaticMeshComponent')
            self.assertIs(q.own(comp, 'bPreventChunkRemoval'), True)
            mesh = q.own(comp, 'StaticMesh')
            frags = gen_mesh.read(q, mesh)['fractured']['fragments']
            self.assertTrue(frags and all(f['destroyable'] == 0 for f in frags))
            slab = self.copies()[1]['generated']['slab']
            self.assertEqual(q.name(mesh).split('.')[-1], frac_slab.mesh_name(slab, hold=True))
            self.assertNotEqual(frac_slab.mesh_name(slab, hold=True), frac_slab.mesh_name(slab))
            rec = {r['label']: r for r in part.m['nativeCopies']['generatedWalls']}
            self.assertTrue(rec['Floor'].get('holds'))
            self.assertEqual(rec['Floor']['columns'], 0)
            # nothing lists it, and it lists nothing
            name = lambda i: q.name(i).split('.')[-1]  # noqa: E731
            self.assertFalse([d for d in part.m['nativeCopies']['neighbourListings'] if name(actor) in (d['wall'], d['other'])])

    def test_a_slab_that_breaks_in_battle_keeps_its_columns_and_lets_its_fragments_go(self):
        # (B3) the roof breaks in battle: its fragments destroyable, its columns, its donor's bPreventChunkRemoval
        # (the bar's roof keeps its fragments) saved off
        with self.part() as part:
            q, sec = part.q, self.sections(part)
            comp = q.own(sec['Roof'], 'FracturedStaticMeshComponent')
            self.assertIs(q.own(comp, 'bPreventChunkRemoval'), False)
            frags = gen_mesh.read(q, q.own(comp, 'StaticMesh'))['fractured']['fragments']
            self.assertTrue(frags and all(f['destroyable'] == 1 for f in frags))
            rec = {r['label']: r for r in part.m['nativeCopies']['generatedWalls']}
            self.assertTrue(rec['Roof'].get('chunksLet'))
            self.assertNotIn('holds', rec['Roof'])

    def test_the_wall_under_the_roof_and_the_roof_list_each_other(self):
        with self.part() as part:
            sec = self.sections(part)
            listings = {(d['wall'], d['other']) for d in part.m['nativeCopies']['neighbourListings']}
            name = lambda i: part.q.name(i).split('.')[-1]  # noqa: E731
            self.assertTrue((name(sec['Roof']), name(sec['Under'])) in listings
                            or (name(sec['Under']), name(sec['Roof'])) in listings, listings)


@unittest.skipUnless(DEMOLITION.exists(), NO_DEMOLITION)
class GroundOnBackdrop(unittest.TestCase):
    """(EXP-79 run D) A block made on URB_Demolition_EWI's grass plane (XComLevelActor_13), which saves its collision,
    its cover and bWorldGeometry off: the game walked a soldier into a block made from it and never put the cursor on
    its top. The copy collides, takes cover and is world geometry."""
    DONOR = 'XComLevelActor_13'

    def test_the_block_is_world_geometry_and_collides(self):
        import native_copy
        from package import Package
        p = Package(DEMOLITION)
        donor = p.by_name[PL + self.DONOR]
        self.assertIs(p.effective(donor, 'bWorldGeometry', None), False)
        with tempfile.TemporaryDirectory() as d:
            m = native_copy.build(native_copy.BuildState(DEMOLITION, Path(d), 'GroundOnBackdrop', [dict(
                actor=self.DONOR, label='Block', location=list(p.own(donor, 'Location', [0.0, 0.0, 0.0])),
                rotation=[0, 0, 0], generated=dict(kind='ground', version=1, ground=dict(
                    shape='block', x0=0.0, x1=192.0, y0=0.0, y1=192.0, height=64.0)))], bake=False))
            q = Package(Path(d) / 'GroundOnBackdrop.upk')
            (actor,) = [c['export'] for c in m['nativeCopies']['copies'] if c['label'] == 'Block']
            for name, want in (('bWorldGeometry', True), ('bCollideActors', True), ('bPathColliding', True),
                               ('bIgnoreForCover', False), ('bCanClimbOnto', True)):
                self.assertIs(q.effective(actor, name, None), want, name)
            comp = q.own(actor, 'StaticMeshComponent')
            self.assertIs(q.effective(comp, 'CollideActors', None), True)
            self.assertIs(q.effective(comp, 'BlockRigidBody', None), True)


@unittest.skipUnless(ALLEY.exists(), NO_ALLEY)
class GroundOnStaticMeshActor(SharedPart, unittest.TestCase):
    """(EXP-79 run D) A block made on URB_CommercialAlley's asphalt (StaticMeshActor_50), which saves bCanStepUpOn and
    its collision off: no soldier climbed onto a block made from it. The copy is an XComLevelActor (F-130) that can be
    stepped up on. Its two blocks (one with flags) are one shared build: both stand where the donor does, outside the
    map's grid, where neither seeds a tile."""
    DONOR = 'StaticMeshActor_50'
    BUILD = 'alley'
    EDIT = 'a block made on the alley\'s asphalt where it stands'
    FLAGS_EDIT = 'a block made on the alley\'s asphalt where it stands, walking and cover off'

    @classmethod
    def copies(cls, **flags):
        from package import Package
        p = Package(ALLEY)
        donor = p.by_name[PL + cls.DONOR]
        return [dict(actor=cls.DONOR, label='Block', location=list(p.own(donor, 'Location', [0.0, 0.0, 0.0])),
                     rotation=[0, 0, 0], generated=dict(kind='ground', version=1, ground=dict(
                         shape='block', x0=0.0, x1=192.0, y0=0.0, y1=192.0, height=64.0)), **flags)]

    def test_the_block_can_be_stepped_up_on(self):
        from package import Package
        p = Package(ALLEY)
        donor = p.by_name[PL + self.DONOR]
        self.assertIs(p.effective(donor, 'bCanStepUpOn', None), False)
        with self.part() as part:
            q = part.q
            (actor,) = [c['export'] for c in part.m['nativeCopies']['copies'] if c['label'] == 'Block']
            self.assertEqual(q.cls(actor), 'XComLevelActor')
            self.assertIs(q.effective(actor, 'bCanStepUpOn', None), True)
            self.assertIs(q.effective(actor, 'bCollideActors', None), True)

    def test_its_flags_are_a_level_pieces(self):
        # (19 November 2026) walking and cover off on such a block: planned on the level piece it is made
        # (piece_flags.made_settings), written on its clone before frac_walls retypes it, read back as written
        import piece_flags
        with self.part(self.FLAGS_EDIT) as part:
            (rec,) = part.m['nativeCopies']['pieceFlags']['onCopies']
            self.assertEqual((rec['actorClass'], rec['applied'], rec.get('unsupported'), rec.get('refused')),
                             ('XComLevelActor', dict(walking=False, cover=False), None, None))
            self.assertEqual((rec['before']['walking'], rec['after']['walking'], rec['after']['cover'], rec['after']['floor']),
                             ('on', 'off', 'off', 'on'))
            r = piece_flags.resolve(part.q, rec['export'])
            self.assertEqual((r['cls'], r['raw']['bAlwaysConsiderForCover'], r['raw']['bIgnoreForCover'], r['raw']['bPathColliding']),
                             ('XComLevelActor', False, True, True))


@unittest.skipUnless(BAR.exists(), NO_BAR)
class GroundShapes(unittest.TestCase):
    """(M6) Ground shapes made from numbers in URB_Bar, baked: a block and a ramp on copies of the bar's asphalt plane
    (XComLevelActor_131, an XComLevelActor whose component has its archetype's mesh and saves none)."""
    DONOR = 'XComLevelActor_131'
    SMALL_ATLAS = 'StaticMeshActor_117'

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        copies = [dict(actor=cls.DONOR, label='Block', location=[-1728.0, -1440.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='ground', version=1,
                                      ground=dict(shape='block', x0=0.0, x1=192.0, y0=0.0, y1=96.0, height=64.0))),
                  dict(actor=cls.DONOR, label='Ramp', location=[-1440.0, -1440.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='ground', version=1,
                                      ground=dict(shape='ramp', x0=0.0, x1=288.0, y0=0.0, y1=96.0, height=64.0))),
                  # the plain asphalt look's donor: a street block beyond the play area, whose atlas (32 texels) is
                  # smaller than a block's rectangle at the recipe's density
                  dict(actor=cls.SMALL_ATLAS, label='Plain', location=[-1152.0, -1440.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='ground', version=1,
                                      ground=dict(shape='block', x0=0.0, x1=96.0, y0=0.0, y1=96.0, height=96.0,
                                                  look='plain-asphalt'))),
                  # (M6 item 6) a rock, its collision its own hull
                  dict(actor=cls.DONOR, label='Rock', location=[-960.0, -1440.0, 0.0], rotation=[0, 0, 0],
                       generated=dict(kind='ground', version=1,
                                      ground=dict(shape='rock', x0=0.0, x1=192.0, y0=0.0, y1=96.0, height=96.0, seed=7)))]
        cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'Ground', copies, bake=True,
                                                         cache='Ground_Lighting'))
        cls.p = Package(BAR)
        cls.q = Package(out / 'Ground.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_each_is_a_plain_mesh_of_its_own_with_one_collision_element(self):
        q = self.q
        for label, prefix in (('Block', 'Ground_block_2x1_'), ('Ramp', 'Ground_ramp_3x1_')):
            comp = q.own(self.sec[label], 'StaticMeshComponent')
            mesh = q.own(comp, 'StaticMesh')
            self.assertEqual(q.cls(mesh), 'StaticMesh')
            self.assertTrue(q.name(mesh).split('.')[-1].startswith(prefix), q.name(mesh))
            # one convex element (fixtures.hull reads it): a box's six planes, a ramp's wedge's five
            *_, fields = fixtures.hull(q, q.own(mesh, 'BodySetup'))
            self.assertEqual(len(fields['FacePlaneData']), 6 if label == 'Block' else 5)
            # the donor's material stays bound by the component
            self.assertEqual(q.effective(comp, 'Materials', None), self.p.effective(self.p.own(self.p.by_name[PL + self.DONOR],
                                                                                              'StaticMeshComponent'), 'Materials', None))

    def relit(self):
        import json
        return json.loads((Path(self.tmp.name) / 'Ground.relight.json').read_text(encoding='utf-8'))

    def test_each_lists_its_own_shadow_map_of_the_moon_alone_which_the_relight_fills(self):
        # (follow-ups 2.2, 4.6b) both donors stand outdoors and list a shadow map of the moon laid out for their own
        # mesh, which the copy leaves out: each shape lists its own map alone, its lightmap rectangle's size one texel
        # in from the corner of a texture of its own of that size (F-151), and the relight traces that one from nothing
        # (--fresh-copy), and no other
        import shadowmaps
        q = self.q
        moon = frac_walls.dominant_shadow(q)['guid'].hex()
        traced = {}
        for s in self.relit()['shadowMaps']:
            traced.setdefault(s['component'], []).append(s)
        for r in self.m['nativeCopies']['generatedWalls']:
            with self.subTest(r['label']):
                comp = q.own(self.sec[r['label']], 'StaticMeshComponent')
                (sm,) = shadowmaps.shadow_maps(q, comp)
                self.assertEqual((sm['guid'], sm['factor'], q.exports[sm['export'] - 1]['outer']), (moon, False, comp))
                w, h = q.own(sm['texture'], 'SizeX'), q.own(sm['texture'], 'SizeY')
                rw, rh = r['lightmapRect']
                self.assertEqual((w, h), frac_walls.own_shadow_size(r['lightmapRect']))
                self.assertEqual((sm['scale'], sm['bias']), ([rw / w, rh / h], [1 / w, 1 / h]))
                self.assertEqual(len(r['shadowMap']['donorMapsLeftOut']), 1)
                (s,) = traced[q.name(comp)]
                self.assertEqual((s['shadowMap'], s.get('fresh'), s['rect']), (sm['path'], True, [1, 1, rw + 1, rh + 1]))
                self.assertGreater(s['texelsWritten'], 0)

    def test_the_relight_writes_each_shapes_lightmap_into_textures_of_its_own(self):
        # (4.6b: --fresh-copy's writer; F-151) each shape's two lightmap textures are its own, of its rectangle's size
        # with a texel's ring, every mip inside the map; the relight lit the shape from nothing over its lightmap
        # rectangle and wrote both images there, in place (no texture cache)
        import json
        import re
        import lightmap_fields
        import lightmap_textures
        p, q = self.p, self.q
        relit = {c['component']: c for c in self.relit()['components']}
        edits = [e['what'] for e in json.loads((Path(self.tmp.name) / 'Ground.fixture.json').read_text(encoding='utf-8'))['edits']]
        for r in self.m['nativeCopies']['generatedWalls']:
            with self.subTest(r['label']):
                comp = q.own(self.sec[r['label']], 'StaticMeshComponent')
                lm = lightmap_fields.component_fields(q, comp)['lods'][0]['lightmap']
                donor = lightmap_fields.component_fields(p, p.own(r['original'], 'StaticMeshComponent'))['lods'][0]['lightmap']
                c = relit[q.name(comp)]
                x0, y0, x1, y1 = c['rect']
                self.assertEqual((c['fresh'], [x1 - x0, y1 - y0]), (True, list(r['lightmapRect'])))
                self.assertGreater(c['texels']['ours'], 0)
                for k in (0, 1):
                    mine, theirs = lm['slots'][k]['index'], donor['slots'][k]['index']
                    self.assertNotEqual(q.name(mine), p.name(theirs))
                    t = lightmap_fields.texture_fields(q, mine)
                    rw, rh = r['lightmapRect']
                    self.assertEqual((t['mips'][0]['width'], t['mips'][0]['height']),
                                     (lightmap_textures.power_of_two(rw + 2, 4), lightmap_textures.power_of_two(rh + 2, 4)))
                    self.assertTrue(t['cache'] is None and all(m['inline'] for m in t['mips']), t['cache'])
                    name = q.name(mine).split('.')[-1]
                    wrote = [e for e in edits if re.match(r'image %s slot %d \(%s\): \d+ texels in \[%d, %d\) x \[%d, %d\)$'
                                                         % (re.escape(q.name(comp)), k, re.escape(name), x0, x1, y0, y1), e)]
                    self.assertEqual(len(wrote), 1, [e for e in edits if name in e])

    def test_its_box_light_and_shadow(self):
        rec = {r['label']: r for r in self.m['nativeCopies']['generatedWalls']}
        self.assertEqual(rec['Block']['kind'], 'ground')
        self.assertEqual([round(v, 2) for v in rec['Block']['box']], [-1728.0, -1536.0, -1440.0, -1344.0, 0.0, 64.0])
        self.assertEqual([round(v, 2) for v in rec['Ramp']['box']], [-1440.0, -1152.0, -1440.0, -1344.0, 0.0, 64.0])
        for r in rec.values():
            self.assertEqual(r['light']['kind'], 'rect')
            self.assertTrue(r['shadowMap']['own'])
            self.assertEqual(r['columns'], 0)

    def test_a_rock_collides_as_its_hull(self):
        import ground
        q = self.q
        mesh = q.own(q.own(self.sec['Rock'], 'StaticMeshComponent'), 'StaticMesh')
        self.assertTrue(q.name(mesh).split('.')[-1].startswith('Ground_rock_2x1_'), q.name(mesh))
        *_, fields = fixtures.hull(q, q.own(mesh, 'BodySetup'))
        rock = dict(shape='rock', x0=0.0, x1=192.0, y0=0.0, y1=96.0, height=96.0, seed=7)
        self.assertEqual(len(fields['FacePlaneData']), len(ground.corners_and_faces(rock)[1]))
        rec = {r['label']: r for r in self.m['nativeCopies']['generatedWalls']}
        lo, hi = rec['Rock']['box'][0::2], rec['Rock']['box'][1::2]
        self.assertTrue(lo[0] >= -960.0 and hi[0] <= -768.0 and lo[1] >= -1440.0 and hi[1] <= -1344.0, rec['Rock']['box'])
        self.assertAlmostEqual(hi[2], 96.0, 2)

    def test_its_lightmap_rectangle_fits_its_atlas(self):
        # a rectangle bigger than the donor's atlas is scaled down to fit (the relight skipped it before)
        rec = {r['label']: r for r in self.m['nativeCopies']['generatedWalls']}
        comp = self.q.own(self.sec['Plain'], 'StaticMeshComponent')
        aw, ah = frac_walls.atlas_size(self.q, comp)
        w, h = rec['Plain']['light']['rect']
        self.assertLessEqual(w, aw)
        self.assertLessEqual(h, ah)
        self.assertEqual(tuple(rec['Plain']['lightmapRect']), (w, h))
        self.assertEqual(frac_walls.fit_rect((16, 56), (32, 32)), (9, 32))
        self.assertEqual(frac_walls.fit_rect((16, 24), (32, 32)), (16, 24))

    def test_it_collides_whatever_its_donor_saves(self):
        # (many ground donors are backdrop planes saved with their collision off: native_copy.ground_collision)
        q = self.q
        for label in ('Block', 'Ramp'):
            actor = self.sec[label]
            self.assertIs(q.effective(actor, 'bCollideActors', None), True)
            self.assertIs(q.effective(actor, 'bPathColliding', None), True)
            comp = q.own(actor, 'StaticMeshComponent')
            self.assertIs(q.effective(comp, 'CollideActors', None), True)
            self.assertIs(q.effective(comp, 'BlockRigidBody', None), True)

    def test_its_vertices_take_the_donors_main_painted_colour(self):
        import gen_mesh
        q = self.q
        mesh = q.own(q.own(self.sec['Block'], 'StaticMeshComponent'), 'StaticMesh')
        colours = {bytes(c) for c in gen_mesh.read(q, mesh)['lods'][0]['colours']}
        self.assertEqual(colours, {bytes.fromhex('ecf4f8f6')})      # the asphalt's main painted colour (ground_measure's too)


class StagedDoorInMadeWall(SharedPart, unittest.TestCase):
    """(M3 item 4) A door of another map in a made wall's doorway: URB_Bar's door 7 and its frame brought to
    URB_PoliceStation with the wall's donor (transplant.stage_edit), nothing there listing them, are listed by
    frac_walls.door_columns in the made wall's columns within a tile of the door, on every storey."""
    DOOR = ['XComInteractiveLevelActor_7', 'XComDestructibleActor_65']
    BUILD = 'station'
    EDIT = 'the Bar\'s door 7 and its frame staged in a made wall\'s doorway on the police station'

    @classmethod
    def copies(cls):
        import transplant
        donor = dict(package='URB_Bar', sha256=transplant.sha256(BAR))
        copies = [dict(actor=DONOR, donor=donor, location=[0.0, 0.0, 16.0], rotation=[0, 0, 0], label='Made',
                       generated=dict(kind='fracWall', version=1, wall=dict(
                           x0=0.0, x1=384.0, openings=[dict(x0=96.0, x1=192.0, z0=-16.0, z1=160.0)], seed=6)))]
        for n in cls.DOOR:
            copies.append(dict(actor=n, donor=donor, location=[144.0, 0.0, 16.0], rotation=[0, 0, 0],
                               assembly='add:XComInteractiveLevelActor_7_copy', family='door'))
        return copies

    def test_the_door_and_its_frame_are_listed_by_the_doorway(self):
        with self.part() as part:
            q = part.q
            nc = part.m['nativeCopies']
            wall = next(c['export'] for c in nc['copies'] if c.get('generated') == 'fracWall')
            doors = [c['export'] for c in nc['copies'] if c.get('family') == 'door' or c['actor'] in self.DOOR]
            self.assertEqual(len(doors), 2, nc['copies'])
            listed, near = {}, []
            for c in q.structs(q.own(wall, 'FragmentColumns')):
                b = struct.unpack('<6f', c[('Bounds', 0)]['value'][:24])
                box = (round(b[0]), round(b[3]), round(b[2]), round(b[5]))
                if b[0] < 287:
                    near.append(box)            # the doorway's tile (96 to 192) and one tile each side
                for e in q.structs(c.get(('DestructibleCache', 0), {}).get('value')):
                    listed.setdefault(e[('DestructibleActor', 0)]['value'], []).append(box)
            # every storey of the station's grid the wall reaches (three: it stands 400 tall)
            self.assertEqual(len(near), 9)
            for d in doors:
                self.assertEqual(sorted(listed.get(d, [])), sorted(near), q.name(d))
            self.assertEqual(sorted(len(d['columns']) for d in nc.get('doorListings', [])), [9, 9])


class StagedDonor(SharedPart, unittest.TestCase):
    """A made wall on a map without the Bar's wall (custom geometry plan, M1 item 1): the donor brought from URB_Bar
    as any piece of another map is (transplant.stage_edit), then the copy made from numbers through the staged actor:
    the custom wall, and a second one along y (a quarter turn from the donor's yaw, its columns along y), on
    URB_PoliceStation, eight tiles north of the made wall StagedDoorInMadeWall's door stands in (the build both
    share)."""
    WALLS = [dict(location=[0.0, 768.0, 16.0], rotation=[0, 0, 0], label='Along x',
                  generated=COPIES[2]['generated']),
             dict(location=[384.0, 768.0, 16.0], rotation=[0, 16384, 0], label='Along y',
                  generated=dict(kind='fracWall', version=1, wall=dict(x0=0.0, x1=288.0, openings=[
                      dict(x0=96.0, x1=192.0, z0=72.0, z1=168.0)], seed=3)))]
    BUILD = 'station'
    EDIT = 'two made walls on the police station from the Bar\'s staged donor, along x and along y'

    @classmethod
    def copies(cls):
        import transplant
        return [dict(w, actor=DONOR, donor=dict(package='URB_Bar', sha256=transplant.sha256(BAR))) for w in cls.WALLS]

    def test_the_donor_is_staged_and_both_walls_are_made_from_numbers(self):
        with self.part() as part:
            self.assertEqual(part.report['donors'][0]['map'], 'URB_Bar')
            self.assertTrue(all(c['staged'] for c in part.copies))
            walls = part.m['nativeCopies']['generatedWalls']
            self.assertEqual([(w['kind'], w['label']) for w in walls], [('fracWall', 'Along x'), ('fracWall', 'Along y')])
            for w in walls:
                mesh = part.q.by_name[w['mesh']]
                self.assertEqual(part.q.cls(mesh), 'FracturedStaticMesh')
                self.assertTrue(w['painted'])

    def test_each_wall_stands_where_it_was_put_with_its_columns_along_it(self):
        with self.part() as part:
            q = part.q
            for w, spec in zip(part.m['nativeCopies']['generatedWalls'], self.WALLS):
                actor = q.by_name[PL + w['copy']]
                self.assertEqual([round(v, 1) for v in q.own(actor, 'Location')], spec['location'])
                box = w['box']
                along = 0 if spec['rotation'][1] == 0 else 1
                length = spec['generated']['wall']['x1']
                # the solid, 8 in from each tile edge, along the wall's axis from its start
                self.assertAlmostEqual(box[2 * along], spec['location'][along] + 8, 3)
                self.assertAlmostEqual(box[2 * along + 1], spec['location'][along] + length - 8, 3)
                cols = q.structs(q.own(actor, 'FragmentColumns'))
                self.assertEqual(len(cols), w['columns'])
                for c in cols:
                    b = struct.unpack('<6fB', c[('Bounds', 0)]['value'])
                    lo, hi = (b[0], b[1]), (b[3], b[4])
                    self.assertLessEqual(hi[along] - lo[along], frac_walls.TILE + 1e-3)     # a tile along the wall
                    self.assertLess(hi[1 - along] - lo[1 - along], 30)                   # the wall's thickness across


@unittest.skipUnless(BAR.exists() and ROADHOUSE and ROADHOUSE.exists(), NO_ROADHOUSE)
class DonorWithUnsavedBounds(SharedPart, unittest.TestCase):
    """KB-42: a made wall in the look RH Wall Store Interior A, whose donor (CSmallScout_Roadhouse's
    XComFracLevelActor_5) saves no FragmentBoundsMinZ (its default, 0, stands), staged on URB_Bar: the made wall's
    bounds and index count are written, the missing one where the donor saves none."""
    DONOR = 'XComFracLevelActor_5'
    MESH = 'BLDG_RoadHouse.Meshes.RHWallStoreInteriorA_FRACTURED'
    WALL = dict(x0=0.0, x1=384.0, openings=[dict(x0=96.0, x1=192.0, z0=-16.0, z1=160.0)], seed=7)
    BUILD = 'roadhouse'
    EDIT = 'a made wall on the Bar in a look of the roadhouse whose donor saves no FragmentBoundsMinZ'

    @classmethod
    def copies(cls):
        import looks
        import transplant
        from package import Package
        generated = looks.resolved(dict(kind='fracWall', version=3, wall=dict(cls.WALL, look=dict(mesh=cls.MESH, measure=1))),
                                   package=Package(ROADHOUSE), actor=cls.DONOR)
        return [dict(actor=cls.DONOR, donor=dict(package='CSmallScout_Roadhouse', sha256=transplant.sha256(ROADHOUSE)),
                     location=[-1344.0, -192.0, 16.0], rotation=[0, 0, 0], label='Store wall', generated=generated)]

    def test_the_wall_is_made_and_saves_its_own_bounds(self):
        with self.part() as part:
            q = part.q
            donor = lighting_package(ROADHOUSE)
            comp = next(k for k in donor.children[donor.by_name[PL + self.DONOR]]
                        if donor.cls(k) == 'FracturedStaticMeshComponent')
            self.assertIsNone(donor.own(comp, 'FragmentBoundsMinZ'))
            wall = part.m['nativeCopies']['generatedWalls'][0]
            actor = q.by_name[PL + wall['copy']]
            made = next(k for k in q.children[actor] if q.cls(k) == 'FracturedStaticMeshComponent')
            mesh = gen_mesh.read(q, q.own(made, 'StaticMesh'))
            self.assertEqual(q.name(q.own(made, 'StaticMesh')), wall['mesh'])
            self.assertEqual(q.own(made, 'NumResourceIndices'), len(mesh['lods'][0]['indices'][1]))
            low, high = q.own(made, 'FragmentBoundsMinZ'), q.own(made, 'FragmentBoundsMaxZ')
            self.assertIsNotNone(low)
            # the made mesh's lowest and highest points in the world, its location 16 over the level's bottom
            z = [v[2] + 16.0 for v in mesh['lods'][0]['positions']]
            self.assertAlmostEqual(low, min(z), 2)
            self.assertAlmostEqual(high, max(z), 2)


def lighting_package(path):
    import lighting_records
    return lighting_records.Package(path)


@unittest.skipUnless(BAR.exists(), NO_BAR)
class Broken(SharedPart, unittest.TestCase):
    """(custom geometry editing plan, B5) A made wall and roof built broken by their blasts in URB_Bar: their components
    save EditorPaintedVisibleFragments (one int a fragment, 0 for those the blasts knock out) and DestroyedChunks (the
    hidden fragments' boxes), as the game's maps save painted-out pieces; a whole copy of the bar's roof, which saves
    its own array (all 81 shown), saves neither (the donor's say nothing of the made mesh's). The broken roof, whose
    donor keeps its fragments, stays whole in battle with its hole cut into its mesh (F-139); one asked to break
    further lets them go (F-138)."""
    ROOF = 'XComFracLevelActor_3'
    WALL = dict(x0=0.0, x1=384.0, openings=[], seed=6)
    SLAB = dict(x0=0.0, x1=384.0, y0=0.0, y1=288.0, seed=4, holes=[])
    BLAST = [dict(at=[192.0, 12.0, 100.0], radius=96.0)]
    ROOF_BLAST = [dict(at=[192.0, 144.0, 0.0], radius=96.0)]
    BUILD = 'bar_2'
    EDIT = 'a made wall and roof broken by their blasts, a whole made roof and a broken one asked to break further'

    @classmethod
    def copies(cls):
        return [dict(actor=DONOR, label='Wall', location=[-1728.0, -960.0, 16.0], rotation=[0, 0, 0],
                     generated=dict(kind='fracWall', version=1, wall=cls.WALL, blasts=cls.BLAST)),
                dict(actor=cls.ROOF, label='Roof', location=[-1728.0, -1056.0, 400.0], rotation=[0, 0, 0],
                     generated=dict(kind='fracSlab', version=1, slab=cls.SLAB, blasts=cls.ROOF_BLAST)),
                dict(actor=cls.ROOF, label='Whole', location=[-1344.0, -1056.0, 400.0], rotation=[0, 0, 0],
                     generated=dict(kind='fracSlab', version=1, slab=dict(cls.SLAB, seed=5))),
                dict(actor=cls.ROOF, label='Further', location=[-1344.0, -672.0, 400.0], rotation=[0, 0, 0],
                     generated=dict(kind='fracSlab', version=1, slab=cls.SLAB, blasts=cls.ROOF_BLAST, breaksFurther=True))]

    @staticmethod
    def read(part):
        """The written map, the copies' exports by label and their made pieces' records by label."""
        nc = part.m['nativeCopies']
        return (part.q, {c['label']: c['export'] for c in nc['copies']},
                {r['label']: r for r in nc['generatedWalls']})

    @staticmethod
    def arrays(q, actor):
        comp = q.own(actor, 'FracturedStaticMeshComponent')
        return q.own(comp, 'EditorPaintedVisibleFragments'), q.own(comp, 'DestroyedChunks')

    def test_the_broken_pieces_save_their_painted_fragments(self):
        import made_blasts
        with self.part() as part:
            q, sec, rec = self.read(part)
            for label, built, blasts in (('Wall', frac_wall.build(self.WALL), self.BLAST),
                                         ('Roof', __import__('frac_slab').build(self.SLAB), self.ROOF_BLAST)):
                visible, chunks = self.arrays(q, sec[label])
                n = rec[label]['fragments']
                count, *values = struct.unpack('<%di' % (n + 1), visible)
                gone = [k for k, v in enumerate(values) if v == 0]
                self.assertEqual(count, n, label)
                self.assertEqual(gone, made_blasts.hidden(built, blasts), label)
                self.assertEqual(rec[label]['broken'], len(gone))
                self.assertTrue(0 < len(gone) < n, label)
                self.assertEqual(struct.unpack_from('<i', chunks)[0], len(gone))
                self.assertEqual(len(chunks), 4 + 25 * len(gone))
                for k, i in enumerate(gone):
                    box = struct.unpack_from('<6f', chunks, 4 + 25 * k)
                    want = built['fragments'][i]['box']
                    for got, w in zip((box[0], box[3], box[1], box[4], box[2], box[5]), want):
                        self.assertAlmostEqual(got, w, places=2)

    def test_a_whole_copy_saves_neither(self):
        with self.part() as part:
            q, sec, rec = self.read(part)
            self.assertEqual(self.arrays(q, sec['Whole']), (None, None))
            self.assertFalse(rec['Whole'].get('broken'))

    def test_a_broken_roof_asked_to_break_further_lets_its_fragments_go(self):
        # (F-138) the bar's roof keeps its fragments (bPreventChunkRemoval): the copy asked to break further saves it
        # off; the whole one keeps the donor's; the wall's donor has no such setting
        with self.part() as part:
            q, sec, rec = self.read(part)
            comp = lambda label: q.own(sec[label], 'FracturedStaticMeshComponent')  # noqa: E731
            self.assertIs(q.own(comp('Further'), 'bPreventChunkRemoval'), False)
            self.assertTrue(rec['Further'].get('chunksLet'))
            self.assertFalse(rec['Further'].get('keptWhole'))
            self.assertIs(q.own(comp('Whole'), 'bPreventChunkRemoval'), True)
            self.assertFalse(rec['Whole'].get('chunksLet') or rec['Whole'].get('keptWhole'))
            self.assertIsNone(q.own(comp('Wall'), 'bPreventChunkRemoval'))
            self.assertFalse(rec['Wall'].get('chunksLet') or rec['Wall'].get('keptWhole'))

    def test_a_broken_roof_stays_whole_with_its_hole_in_its_mesh(self):
        # (F-139) the broken roof keeps the setting and draws a mesh of its own without the fragments knocked out; the
        # one that breaks further draws the mesh as made, all its fragments in it
        import made_blasts
        with self.part() as part:
            q, sec, recs = self.read(part)
            comp = q.own(sec['Roof'], 'FracturedStaticMeshComponent')
            self.assertIs(q.own(comp, 'bPreventChunkRemoval'), True)
            rec = recs['Roof']
            self.assertTrue(rec.get('keptWhole'))
            self.assertFalse(rec.get('chunksLet'))
            self.assertIn('_Cut_', rec['meshName'])
            built = __import__('frac_slab').build(self.SLAB)
            gone = made_blasts.hidden(built, self.ROOF_BLAST)
            mesh = gen_mesh.read(q, q.own(comp, 'StaticMesh'))
            lod = mesh['lods'][0]
            for s in lod['sections']:
                self.assertFalse(any(s['fragments'][i][1] for i in gone))
            whole = built['mesh']['lods'][0]
            dropped = sum(s['fragments'][i][1] for s in whole['sections'] for i in gone)
            self.assertEqual(len(lod['indices'][1]), len(whole['indices'][1]) - 3 * dropped)
            self.assertEqual(q.own(comp, 'NumResourceIndices'), len(lod['indices'][1]))
            self.assertEqual(rec['triangles'], len(lod['indices'][1]) // 3)
            further = gen_mesh.read(q, q.own(q.own(sec['Further'], 'FracturedStaticMeshComponent'), 'StaticMesh'))
            self.assertEqual(len(further['lods'][0]['indices'][1]), len(whole['indices'][1]))

    def test_the_export_reads_the_mask(self):
        # the viewer's export (export.py component) draws a component with the array saved: its count the mesh's
        with self.part() as part:
            q, sec, _ = self.read(part)
            comp = q.own(sec['Wall'], 'FracturedStaticMeshComponent')
            mesh = gen_mesh.read(q, q.own(comp, 'StaticMesh'))
            visible = q.effective(comp, 'EditorPaintedVisibleFragments')
            self.assertEqual(struct.unpack_from('<i', visible)[0], len(mesh['fractured']['fragments']))
            self.assertEqual(len(visible), 4 + 4 * len(mesh['fractured']['fragments']))


class MapBroken(unittest.TestCase):
    """(custom geometry editing plan, E6) URB_Bar's XComFracLevelActor_5 (which paints one of its 29 fragments out)
    broken by a blast where it stands and on a moved copy: each component saves the fragments the blast reaches
    painted out with that one, and DestroyedChunks the hidden fragments' bounds; the piece's tiles are rebuilt; a
    piece that doesn't break, or that the map hasn't, is an error. The bar's roof, which keeps its fragments, broken
    where it stands and on a copy, stays whole in battle drawing one copy of its mesh with the hole cut in (F-139);
    its upper floor XComFracLevelActor_7, asked to break further, lets its fragments go (F-138)."""
    ROOF = 'XComFracLevelActor_5'

    @classmethod
    def setUpClass(cls):
        import made_blasts
        import native_copy
        from package import Package
        p = Package(BAR)
        roof = p.by_name[native_copy.PL + cls.ROOF]
        comp = p.own(roof, 'FracturedStaticMeshComponent')
        mesh = gen_mesh.read(p, p.effective(comp, 'StaticMesh'))
        cls.frags = mesh['fractured']['fragments']
        shown = made_blasts.shown_of(p.effective(comp, 'EditorPaintedVisibleFragments'), len(cls.frags))
        cls.before = {i for i, s in enumerate(shown) if not s}
        centres = made_blasts.fragment_centres(mesh['lods'][0], len(cls.frags))
        # a blast on the middle of the first fragment the map shows
        first = next(i for i, s in enumerate(shown) if s and centres[i] is not None)
        cls.blasts = [dict(at=[round(v, 3) for v in centres[first]], radius=64.0)]
        cls.knocked = set(made_blasts.hidden_at(centres, cls.blasts)) - cls.before
        cls.want = sorted(cls.before | cls.knocked)
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        # (and the bar's roof, which keeps its fragments, broken where it stands and on a copy: F-139; its upper floor
        # asked to break further: F-138)
        cls.roof3_blasts = [dict(at=[0.0, 0.0, 0.0], radius=200.0)]
        copies = [dict(actor=cls.ROOF, label='Moved', location=[-1344.0, -1056.0, 400.0], rotation=[0, 0, 0],
                       blasts=cls.blasts),
                  dict(actor='XComFracLevelActor_3', label='Roof3Copy', location=[-1056.0, -576.0, 400.0],
                       rotation=[0, 0, 0], blasts=cls.roof3_blasts)]
        cls.m = native_copy.build(native_copy.BuildState(
            BAR, out, 'FracMapBroken', copies,
            piece_blasts=[dict(name=cls.ROOF, blasts=cls.blasts),
                          dict(name='XComFracLevelActor_3', blasts=cls.roof3_blasts),
                          dict(name='XComFracLevelActor_7', blasts=cls.roof3_blasts, breaksFurther=True)]))
        cls.q = Package(out / 'FracMapBroken.upk')
        cls.copy = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}
        cls.moved = cls.copy['Moved']
        cls.roof = cls.q.by_name[native_copy.PL + cls.ROOF]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, actor):
        q = self.q
        comp = q.own(actor, 'FracturedStaticMeshComponent')
        visible, chunks = q.own(comp, 'EditorPaintedVisibleFragments'), q.own(comp, 'DestroyedChunks')
        n = len(self.frags)
        count, *values = struct.unpack('<%di' % (n + 1), visible)
        self.assertEqual(count, n)
        self.assertEqual([k for k, v in enumerate(values) if v == 0], self.want)
        self.assertEqual(struct.unpack_from('<i', chunks)[0], len(self.want))
        self.assertEqual(len(chunks), 4 + 25 * len(self.want))
        for k, i in enumerate(self.want):
            got = struct.unpack_from('<6f', chunks, 4 + 25 * k)
            b = self.frags[i]['bounds']
            for j in range(3):
                self.assertAlmostEqual(got[j], b[j] - b[j + 3], places=2)
                self.assertAlmostEqual(got[j + 3], b[j] + b[j + 3], places=2)

    def test_the_blast_knocks_out_fragments_the_map_shows(self):
        self.assertEqual(len(self.before), 1)
        self.assertTrue(self.knocked)

    def test_the_roof_is_broken_where_it_stands(self):
        self.check(self.roof)
        rec = self.m['nativeCopies']['pieceBlasts']
        piece, roof3, floor7 = rec['inPlace']
        self.assertEqual((piece['label'], piece['knocked'], piece['hidden']), (self.ROOF, len(self.knocked), len(self.want)))
        self.assertTrue(rec['tiles'])
        # XComFracLevelActor_5 has no such setting: as it was, drawing its own mesh
        q = self.q
        comp = q.own(self.roof, 'FracturedStaticMeshComponent')
        self.assertFalse(piece.get('chunksLet') or piece.get('keptWhole'))
        self.assertIsNone(q.own(comp, 'bPreventChunkRemoval'))
        self.assertEqual(q.name(q.own(comp, 'StaticMesh')), 'CommercialColumn.Meshes.CommercialColumn_384Corner_FRACTURED')
        # the bar's upper floor keeps its fragments and is asked to break further: it lets them go (F-138)
        import native_copy
        self.assertEqual(floor7['label'], 'XComFracLevelActor_7')
        self.assertTrue(floor7['knocked'] > 0 and floor7.get('chunksLet') and not floor7.get('keptWhole'))
        self.assertIs(q.own(q.own(q.by_name[native_copy.PL + 'XComFracLevelActor_7'], 'FracturedStaticMeshComponent'),
                            'bPreventChunkRemoval'), False)

    def test_the_bars_roof_stays_whole_with_its_hole_in_a_copy_of_its_mesh(self):
        # (F-139) the bar's roof broken where it stands and on its copy: the setting kept, both drawing one mesh of the
        # cut package, the bar's roof mesh without the fragments out (the same vertices)
        import made_blasts
        import native_copy
        from package import Package
        q = self.q
        rec = self.m['nativeCopies']['pieceBlasts']
        roof3 = rec['inPlace'][1]
        (copy3,) = [r for r in rec['onCopies'] if r['label'] == 'Roof3Copy']
        self.assertEqual(roof3['label'], 'XComFracLevelActor_3')
        self.assertTrue(roof3['knocked'] > 0 and roof3.get('keptWhole') and not roof3.get('chunksLet'))
        self.assertEqual(copy3.get('keptWhole'), roof3['keptWhole'])
        comps = [q.own(q.by_name[native_copy.PL + 'XComFracLevelActor_3'], 'FracturedStaticMeshComponent'),
                 q.own(self.copy['Roof3Copy'], 'FracturedStaticMeshComponent')]
        for comp in comps:
            self.assertIs(q.own(comp, 'bPreventChunkRemoval'), True)
        mesh_index = q.own(comps[0], 'StaticMesh')
        self.assertEqual(q.own(comps[1], 'StaticMesh'), mesh_index)
        self.assertEqual(q.name(mesh_index), 'XComMapEdCut.' + roof3['keptWhole'])
        self.assertEqual(q.cls(mesh_index), 'FracturedStaticMesh')
        cut = gen_mesh.read(q, mesh_index)
        p = Package(BAR)
        bar = gen_mesh.read(p, p.effective(p.own(p.by_name[native_copy.PL + 'XComFracLevelActor_3'], 'FracturedStaticMeshComponent'),
                                           'StaticMesh'))
        frags = bar['fractured']['fragments']
        gone = made_blasts.hidden_at(made_blasts.fragment_centres(bar['lods'][0], len(frags)), self.roof3_blasts)
        self.assertEqual(len(gone), roof3['hidden'])
        self.assertEqual(cut['lods'][0]['positions'], bar['lods'][0]['positions'])
        for s in cut['lods'][0]['sections']:
            self.assertFalse(any(s['fragments'][i][1] for i in gone))
        dropped = sum(s['fragments'][i][1] for s in bar['lods'][0]['sections'] for i in gone)
        self.assertEqual(len(cut['lods'][0]['indices'][1]), len(bar['lods'][0]['indices'][1]) - 3 * dropped)
        for comp in comps:
            self.assertEqual(q.own(comp, 'NumResourceIndices'), len(cut['lods'][0]['indices'][1]))
        # its own body setup, a copy of the bar mesh's, under it
        body = q.own(mesh_index, 'BodySetup')
        self.assertTrue(body > 0 and body != p.own(p.effective(p.own(p.by_name[native_copy.PL + 'XComFracLevelActor_3'],
                                                                         'FracturedStaticMeshComponent'), 'StaticMesh'), 'BodySetup'))
        self.assertEqual(cut['bodySetup'], body)
        self.assertEqual(q.exports[body - 1]['outer'], mesh_index)
        self.assertEqual(q.cls(body), 'RB_BodySetup')

    def test_the_moved_copy_is_broken(self):
        self.check(self.moved)
        piece = next(r for r in self.m['nativeCopies']['pieceBlasts']['onCopies'] if r['label'] == 'Moved')
        self.assertEqual((piece['label'], piece['knocked']), ('Moved', len(self.knocked)))

    def test_a_piece_that_does_not_break_is_an_error(self):
        import native_copy
        from package import Package
        p = Package(BAR)
        plain = next(p.name(i).split('.')[-1] for i in range(1, len(p.exports) + 1)
                     if p.cls(i) == 'StaticMeshActor' and p.name(i).startswith(native_copy.PL))
        with tempfile.TemporaryDirectory() as tmp:
            for name in (plain, 'XComFracLevelActor_99999'):
                with self.assertRaises(ValueError, msg=name):
                    native_copy.build(native_copy.BuildState(BAR, Path(tmp), 'FracMapBad', [],
                                                             piece_blasts=[dict(name=name, blasts=self.blasts)]))


if __name__ == '__main__':
    unittest.main()
