"""Made shapes through the Build (made shells plan, 6.3 to 6.5), on donors whose own settings would mislead it: one
build of URB_Bar with shapes on a donor whose mesh has no body setup, on the colliding asphalt and on a backdrop
plane that collides with nothing and saves its bPathColliding off (XComLevelActor_237), read back with a fresh reader.
The shape's own collision, flags, floor list and cursor floors are its own, whatever its donor's. And the lookup of a
skin's material by its path (frac_walls._find_material)."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import fixtures  # noqa: E402,F401
import frac_walls  # noqa: E402
import labpaths  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = 'TheWorld.PersistentLevel.'
PLATE = dict(kind='plate', outline=[[0, 0], [192, 0], [192, 192], [0, 192]], z0=0, z1=16)
SIDEWALK = 'SidewalkAtlased.Meshes.SidewalkPltA4x2'    # XComLevelActor_120's mesh, its body setup taken away below


class FakePackage:
    """What _find_material reads of a package: by_name, imports, name, cls and path."""

    def __init__(self, path, exports, imports=()):
        self.path = path
        self.by_name = {name: k for k, (name, _) in enumerate(exports, 1)}
        self._exports, self.imports = list(exports), list(imports)

    def name(self, index):
        return self._exports[index - 1][0] if index > 0 else self.imports[-index - 1][0]

    def cls(self, index):
        return self._exports[index - 1][1] if index > 0 else self.imports[-index - 1][1]


class MaterialLookup(unittest.TestCase):
    """(review finding 19) A skin's material by its path: an exact name of another class is no material, and a path
    with a package never takes another package's material of the same name."""
    P = FakePackage('C:/maps/URB_Test.upk', [
        ('KitA.Materials.Trim', 'MaterialInstanceConstant'),
        ('KitA.Meshes.Wall', 'StaticMesh'),
        ('Materials.Floor', 'Material'),                        # the map's own, saved without its name
        ('Diner.Materials.Oven', 'MaterialInstanceConstant'),
        ('Pictures.Materials.Oven', 'MaterialInstanceConstant')],
        imports=[('EngineMaterials.DefaultMaterial', 'Material')])

    def test_an_exact_path_finds_its_material_in_any_case(self):
        self.assertEqual(frac_walls._find_material(self.P, 'KitA.Materials.Trim'), 1)
        self.assertEqual(frac_walls._find_material(self.P, 'kita.materials.TRIM'), 1)
        self.assertEqual(frac_walls._find_material(self.P, 'EngineMaterials.DefaultMaterial'), -1)

    def test_an_exact_path_of_another_class_is_no_material(self):
        self.assertEqual(frac_walls._find_material(self.P, 'KitA.Meshes.Wall'), 0)

    def test_another_packages_material_of_that_name_is_not_taken(self):
        self.assertEqual(frac_walls._find_material(self.P, 'KitB.Materials.Trim'), 0)
        self.assertEqual(frac_walls._find_material(self.P, 'Other.Materials.Floor'), 0)

    def test_the_maps_own_object_under_its_name_and_a_path_without_its_package(self):
        self.assertEqual(frac_walls._find_material(self.P, 'URB_Test.Materials.Floor'), 3)
        self.assertEqual(frac_walls._find_material(self.P, 'Materials.Trim'), 1)
        # (two packages hold one such: neither, as nothing says which)
        self.assertEqual(frac_walls._find_material(self.P, 'Materials.Oven'), 0)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ShellsOnTheirDonors(unittest.TestCase):
    """One build: each copy's label names what it shows.
    - Bare: a structure on XComLevelActor_120, whose mesh is made to have no body setup (review finding 2).
    - GroundNone: the ground role with collision mode none, on the colliding asphalt (finding 6).
    - GroundOff: the ground role with its Floor turned off, on the backdrop plane (finding 7).
    - Roof: a structure on the backdrop plane inside the Bar's building (findings 7 and 11).
    - Ghost: a structure with collision mode none on the colliding asphalt inside the Bar's building (finding 11).
    - Deck: a structure whose Floor is turned on, the only made floor of the build (finding 8), on a
      backdrop whose actor and component both exclude the floor trace."""

    @classmethod
    def setUpClass(cls):
        import gen_mesh
        import native_copy
        import native_lights
        import package_grow
        from package import Package
        import props as legacy_props
        p = Package(BAR)
        comp = p.own(p.by_name[PL + 'XComLevelActor_131'], 'StaticMeshComponent')
        asphalt = p.name(p.refs(p.effective(comp, 'Materials'))[0])

        def shell(**kw):
            return dict(kind='shell', version=1, shell=dict(dict(skins=[dict(look=dict(mesh='x', material=asphalt),
                                                                             map=dict(repeat=256))], parts=[PLATE]), **kw))
        copies = [
            dict(actor='XComLevelActor_120', label='Bare', location=[1600.0, -600.0, 0.0], generated=shell()),
            dict(actor='XComLevelActor_131', label='GroundNone', location=[600.0, -1500.0, 0.0],
                 generated=shell(role='ground', collision=dict(mode='none'))),
            dict(actor='XComLevelActor_237', label='GroundOff', location=[1200.0, -1500.0, 0.0],
                 generated=shell(role='ground'), flags=dict(floor=False)),
            dict(actor='XComLevelActor_237', label='Roof', location=[-1200.0, 500.0, 120.0], generated=shell()),
            dict(actor='XComLevelActor_131', label='Ghost', location=[-1200.0, 800.0, 120.0],
                 generated=shell(collision=dict(mode='none'))),
            dict(actor='XComLevelActor_237', label='Deck', location=[300.0, -1000.0, 300.0], generated=shell(),
                 flags=dict(floor=True))]
        for c in copies:
            c['rotation'] = [0, 0, 0]
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        # the sidewalk's mesh with no body setup, its property and its native reference both 0, in place
        g = package_grow.Grower(str(BAR))
        mesh = p.by_name[SIDEWALK]
        e = p.exports[mesh - 1]
        data = g.export_data(mesh)
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        at = native_copy.Walker(p, g).value(bytes(data), start, len(data), 'BodySetup[0]')
        g.edit(e['off'] + at, struct.pack('<i', 0))
        g.edit(e['off'] + gen_mesh.read(p, mesh)['start'] + 28, struct.pack('<i', 0))
        # The pump canopy's backdrop saved bWorldGeometry off. Exercise the mesh's gate as well.
        backdrop = p.by_name[PL + 'XComLevelActor_237']
        for index, key in ((backdrop, 'bWorldGeometry'), (p.own(backdrop, 'StaticMeshComponent'), 'BlockZeroExtent')):
            data = native_lights.set_property(native_copy.Walker(p, g), g, g.export_data(index),
                                              native_lights.props_start(p, index), key, 'BoolProperty', None, b'\x00')
            g.relocate(index, bytes(data))
        bare = out / 'bare' / 'URB_Bar.upk'
        bare.parent.mkdir()
        g.write(str(bare))
        cls.p = Package(bare)
        assert not cls.p.own(mesh, 'BodySetup') and not gen_mesh.read(cls.p, mesh)['bodySetup']
        cls.m = native_copy.build(native_copy.BuildState(str(bare), out, 'Shells', copies))
        cls.q = Package(out / 'Shells.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}
        cls.flags = {f['label']: f for f in cls.m['nativeCopies'].get('pieceFlags', {}).get('onCopies', [])}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def mesh(self, label):
        q = self.q
        return q.own(q.own(self.sec[label], 'StaticMeshComponent'), 'StaticMesh')

    def test_a_donor_mesh_with_no_body_setup_gives_a_body_setup_all_the_same(self):
        import gen_mesh
        q, mesh = self.q, self.mesh('Bare')
        body = q.own(mesh, 'BodySetup')
        self.assertEqual(gen_mesh.read(q, mesh)['bodySetup'], body)
        self.assertEqual(q.cls(body), 'RB_BodySetup')
        self.assertEqual(q.exports[body - 1]['outer'], mesh)
        self.assertEqual(q.cls(mesh), 'StaticMesh')

    def test_collision_mode_none_collides_with_nothing_whatever_its_role(self):
        q, actor = self.q, self.sec['GroundNone']
        comp = q.own(actor, 'StaticMeshComponent')
        self.assertIs(q.effective(actor, 'bCollideActors', True), False)
        self.assertIs(q.effective(comp, 'CollideActors', True), False)
        self.assertIs(q.effective(comp, 'BlockRigidBody', True), False)
        # its flags are scenery's: it blocks nothing and is no floor
        after = self.flags['GroundNone']['after']
        self.assertEqual({k: after[k] for k in ('walking', 'cover', 'sight', 'floor')},
                         dict(walking='off', cover='off', sight='off', floor='off'))
        rec = next(r for r in self.m['nativeCopies']['generatedWalls'] if r['label'] == 'GroundNone')
        self.assertEqual((rec['role'], rec['solids']), ('ground', 0))

    def test_a_ground_shapes_floor_turned_off_stays_off(self):
        # (the donor saves bPathColliding off; ground_collision writes it on for the ground role before the flags)
        q, actor = self.q, self.sec['GroundOff']
        self.assertIs(q.effective(actor, 'bPathColliding', True), False)
        self.assertEqual(self.flags['GroundOff']['after']['floor'], 'off')
        self.assertIn(['bPathColliding', False], [w[:2] for w in self.flags['GroundOff']['written']])
        # it collides all the same: the ground role's collision
        self.assertIs(q.effective(actor, 'bCollideActors', False), True)

    def test_a_structure_on_low_scenery_is_no_floor(self):
        # (the floor for low scenery, F-100, is the map's own pieces': a made shape's collision and floor are its own)
        q, actor = self.q, self.sec['Roof']
        self.assertIs(q.effective(actor, 'bPathColliding', True), False)
        self.assertEqual(self.flags['Roof']['after']['floor'], 'off')
        self.assertIs(q.effective(actor, 'bCollideActors', False), True)

    def test_floor_trace_finds_the_deck_but_the_other_copies_keep_their_flags(self):
        import numpy as np
        import tile_build
        import tile_world
        q, deck = self.q, self.sec['Deck']
        world = tile_world.World(q, include=lambda i: i == deck, scripts=BAR.parent)
        hit = tile_build.find_floor(world, np.array([396., -904., 287.]))
        self.assertIsNotNone(hit)
        self.assertEqual(hit['piece'].actor, deck)
        self.assertAlmostEqual(hit['loc'][2], 316., places=3)
        for other in (q.by_name[PL + 'XComLevelActor_237'], self.sec['Roof']):
            self.assertIs(q.own(other, 'bWorldGeometry'), False)
            self.assertIs(q.own(q.own(other, 'StaticMeshComponent'), 'BlockZeroExtent'), False)

    def test_a_structure_is_on_its_buildings_floor_list_by_its_own_collision(self):
        found = {d['wall']: d for d in self.m['nativeCopies'].get('madeWallFloors', [])}
        name = {label: self.q.name(self.sec[label]).split('.')[-1] for label in ('Roof', 'Ghost')}
        # the shape collides though its donor doesn't: listed on the ground floor it stands in
        self.assertIn(name['Roof'], found)
        self.assertEqual([k for k, _ in found[name['Roof']]['floors']], [0])
        # the shape collides with nothing though its donor does: on no list
        self.assertNotIn(name['Ghost'], found)

    def test_a_deck_alone_brings_its_cursor_floors(self):
        rec = self.m['nativeCopies'].get('madeCursors')
        self.assertTrue(rec)
        box = next(r for r in self.m['nativeCopies']['generatedWalls'] if r['label'] == 'Deck')['box']
        over = [a for a in rec['added'] if a['over']]
        self.assertTrue(over)
        for a in over:
            for k, v in zip((0, 1, 3, 4), (box[0], box[2], box[1], box[3])):
                self.assertAlmostEqual(a['box'][k], v, 2)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ShapeFloors(unittest.TestCase):
    """KB-201. Read back the Bar's edited floor lists, the original building next door and a new one."""

    @classmethod
    def setUpClass(cls):
        import buildings
        import native_copy
        from package import Package
        from test_model_floors import edit_of
        p = Package(BAR)
        before = {b['name']: b for b in buildings.survey(p)}
        comp = p.own(p.by_name[PL + 'XComLevelActor_131'], 'StaticMeshComponent')
        skin = dict(look=dict(mesh='x', material=p.name(p.refs(p.effective(comp, 'Materials'))[0])), map=dict(repeat=256))
        plate = dict(PLATE, outline=[[0, 0], [64, 0], [64, 64], [0, 64]])

        def copy(label, location, donor=131, hide=False, **fields):
            request = dict(kind='shell', version=1, shell=dict(skins=[skin], parts=[plate], **fields))
            return dict(actor='XComLevelActor_%d' % donor, label=label, location=location, rotation=[0, 0, 0],
                        generated=request, **(dict(hidesWithFloor=True) if hide else {}))

        ghost = dict(collision=dict(mode='none'))
        copies = [
            copy('Deck', [-1000, 600, 220], donor=4),
            copy('MarkedDeck', [-1000, 700, 220], donor=4, hide=True, **ghost),
            copy('FlatDeck', [-1000, 800, 220], donor=4, **ghost),
            copy('Away', [1100, 1300, 4], hide=True, **ghost),
            copy('Inside', [1500, 1300, 4], hide=True, **ghost),
            copy('Land', [1500, 1300, 4], hide=True, role='ground', **ghost),
            copy('Shed', [1500, -680, 4], hide=True, **ghost),
            copy('ShedAway', [1200, -680, 4], hide=True, **ghost)]
        shed = dict(id='b1', name='Shed', kind='building', floors=[dict(boxes=[[1400, -700, 0, 1600, -500, 192]])])
        with tempfile.TemporaryDirectory() as folder:
            result = native_copy.build(native_copy.BuildState(
                str(BAR), Path(folder), 'ShapeFloors', copies, tiles=False, buildings=[shed],
                building_edits=[edit_of(before, 'XComBuildingVolume_0')]))
            q = Package(Path(folder) / 'ShapeFloors.upk')
            cls.floors = {b['name']: b['floors'] for b in buildings.survey(q)}
            cls.names = {c['label']: q.name(c['export']).split('.')[-1] for c in result['nativeCopies']['copies']}
            cls.shed = result['nativeCopies']['buildings'][0]['copy']

    def listed(self, building, name):
        return [k for k, f in enumerate(self.floors[building]) for m in f['members'] if m['actor'] == name]

    def test_in_an_edited_building_the_shape_has_no_saved_listing_to_carry(self):
        bar = 'XComBuildingVolume_0'
        self.assertEqual(self.listed(bar, 'XComLevelActor_4'), [2])
        self.assertEqual(self.listed(bar, self.names['Deck']), [1])
        self.assertEqual(self.listed(bar, self.names['MarkedDeck']), [1])
        self.assertEqual(self.listed(bar, self.names['FlatDeck']), [])

    def test_a_forced_structure_uses_its_own_box_in_an_unchanged_building(self):
        house = 'XComBuildingVolume_8'
        self.assertEqual(self.listed(house, self.names['Inside']), [0])
        self.assertEqual(self.listed(house, self.names['Away']), [])
        self.assertEqual(self.listed(house, self.names['Land']), [])

    def test_forced_shapes_in_a_new_building_are_listed_by_their_own_box(self):
        self.assertEqual(self.listed(self.shed, self.names['Shed']), [0])
        self.assertEqual(self.listed(self.shed, self.names['ShedAway']), [])


if __name__ == '__main__':
    unittest.main()
