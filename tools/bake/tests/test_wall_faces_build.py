"""A made wall whose face shows a side of another look, through the Build (the wall faces from any look plan, 3.2 and
3.3): staged and built into URB_Bar (a quick build) with faces from a look of another map (the ice cream shop's, whose
donor is in EWI_MeldTutorial) and of the map itself (the Bar's other inside wall): the materials brought once for two
walls, each copy's Materials its donor's followed by the face look's donor's, a donor gone from its map refused; and
the paint of such a face read from that look's donor (frac_walls.painted)."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / 'lab'))
import frac_wall  # noqa: E402
import frac_walls  # noqa: E402
import labpaths  # noqa: E402
import looks  # noqa: E402
import wall_faces  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
ICE = 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED'
BAR_A = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'


COMBO = 'TexLibraryUFO.Materials.UFOIndustrialTileCombo'
COMBO_MESH = 'UFO_SmallScout.MeshesRev.SScoutWall_Crnr'


def made_shell_request(material, map_name):
    """A made shape's request: a plate in one skin, its look `material` drawn by the small scout's corner wall, of
    `map_name` (None: no map named)."""
    look = dict(mesh=COMBO_MESH, material=material, slot=1, **({'map': map_name} if map_name else {}))
    return dict(kind='shell', version=1, shell=dict(skins=[dict(look=look, map=dict(mode='flat', repeat=256))],
                                                    parts=[dict(kind='plate', outline=[[0, 0], [96, 0], [96, 96]],
                                                                z0=0, z1=8)]))


def wall(face_mesh, side):
    """A free wall in the Bar's inside wall's look, its face B showing `side` of the look of `face_mesh`."""
    return dict(kind='fracWall', version=4, wall=dict(free=1, x0=0.0, x1=384.0, seed=6, look=dict(mesh=BAR_A, measure=1),
                                                      sides=dict(B=dict(look=dict(mesh=face_mesh, measure=1), side=side))))


class Donors(unittest.TestCase):
    def test_a_requests_face_donors_are_the_catalogues_placings(self):
        ice = looks.entry('wall', ICE)
        got = wall_faces.face_donors(wall(ICE, 'A'))
        self.assertEqual(got, [dict(face='B', mesh=ICE, map=ice['map'], actor=ice['actor'])])
        self.assertEqual(wall_faces.face_donors(dict(kind='fracSlab', slab={})), [])
        copies = [dict(actor='A', generated=wall(ICE, 'A')), dict(actor='B', generated=wall(BAR_B, 'B'))]
        self.assertEqual([d['copy'] for d in wall_faces.foreign_donors(copies, 'urb_bar')], ['A'])
        with self.assertRaises(wall_faces.FaceError):
            wall_faces.face_donors(wall('Nowhere.Meshes.NoWall', 'A'))

    def test_a_made_shapes_skins_of_another_map(self):
        import made_shell
        here = made_shell_request(COMBO, 'LSmallScout_River')
        self.assertEqual(made_shell.skin_looks(here, 'urb_bar'), [dict(map='LSmallScout_River', material=COMBO)])
        self.assertEqual(made_shell.skin_looks(here, 'LSMALLSCOUT_RIVER'), [])        # the map's own: nothing brought
        self.assertEqual(made_shell.skin_looks(wall(ICE, 'A'), 'urb_bar'), [])
        no_map = made_shell_request(COMBO, None)
        self.assertEqual(made_shell.skin_looks(no_map, 'urb_bar'), [])
        copies = [dict(actor='A', generated=here), dict(actor='B', generated=no_map), dict(actor='C', generated=wall(ICE, 'A'))]
        self.assertEqual(wall_faces.skin_donors(copies, 'URB_Bar'),
                         [dict(map='LSmallScout_River', material=COMBO, copy='A')])

    def test_the_materials_list(self):
        faces = {'B': dict(f=dict(offset=3, sections=2), materials=[7, 8, 9])}
        self.assertEqual(wall_faces.materials_list([1, 2], 3, faces), [1, 2, 1, 7, 8])
        both = {'A': dict(f=dict(offset=2, sections=2), materials=[7]), 'B': dict(f=dict(offset=2, sections=2), materials=[7])}
        self.assertEqual(wall_faces.materials_list([1, 2, 3], 2, both), [1, 2, 7, 7])


class Paint(unittest.TestCase):
    """painted on a wall whose face B shows the ice cream shop's side A: face B's slots take the face donor's paint,
    the rest the wall's own donor's; a face donor that paints none gives its recipe's colour."""

    def test_a_faces_paint_is_its_looks_donors(self):
        body, other = looks.entry('wall', BAR_A), looks.entry('wall', ICE)
        numbers = dict(wall(ICE, 'A')['wall'], look=dict(mesh=BAR_A, measure=1, recipe=body['recipe']))
        numbers['sides'] = dict(B=dict(look=dict(mesh=ICE, measure=1, recipe=other['recipe']), side='A'))
        built = frac_wall.build(numbers)
        f = built['faces']['B']
        lod = built['mesh']['lods'][0]
        slot_of = np.zeros(len(lod['positions']), int)
        for s in lod['sections']:
            for v in set(lod['indices'][1][s['first']:s['first'] + 3 * s['triangles']]):
                slot_of[v] = s['slot']

        def donor(code, slots):
            pos = [[x, y, z] for x in range(-900, 900, 40) for y in (-10.0, 10.0) for z in range(-20, 420, 20)]
            return dict(positions=np.array(pos, float), colours=[bytes([code, 0, 0, 255])] * len(pos),
                        slots=np.array([slots[k % len(slots)] for k in range(len(pos))]))
        own = donor(10, list(range(f['offset'])))
        face = donor(30, list(range(f['sections'])))
        got = frac_walls.painted(own, built, {'B': dict(f=f, paint=face)})
        theirs = slot_of >= f['offset']
        self.assertTrue(theirs.any() and (~theirs).any())
        self.assertEqual({got[k][0] for k in np.flatnonzero(theirs)}, {30})
        self.assertEqual({got[k][0] for k in np.flatnonzero(~theirs)}, {10})
        # (a face donor that paints none: its recipe's face colour; the wall's own donor painting none: the mesh's)
        got = frac_walls.painted(None, built, {'B': dict(f=dict(f, colours=dict(outside='0102037f')), paint=None)})
        self.assertEqual({got[k] for k in np.flatnonzero(theirs)}, {bytes.fromhex('0102037f')})
        self.assertEqual([got[k] for k in np.flatnonzero(~theirs)], [lod['colours'][k] for k in np.flatnonzero(~theirs)])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        import transplant
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        actor = looks.entry('wall', BAR_A)['actor']
        copies = [dict(actor=actor, label='Ice', location=[-1500.0, -2300.0, 16.0], rotation=[0, 0, 0], generated=wall(ICE, 'A')),
                  dict(actor=actor, label='Ice2', location=[-1500.0, -2700.0, 16.0], rotation=[0, 0, 0], generated=wall(ICE, 'B')),
                  dict(actor=actor, label='BarB', location=[-1500.0, -1900.0, 16.0], rotation=[0, 0, 0], generated=wall(BAR_B, 'A'))]
        cls.staged, cls.edit, cls.report = transplant.stage_edit(BAR, out / 'transplant', dict(copies=copies))
        cls.m = native_copy.build(native_copy.BuildState(cls.staged, out / 'lit', 'Faces', cls.edit['copies']))
        cls.q = Package(out / 'lit' / 'Faces.upk')
        cls.bar = Package(BAR)
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def materials(self, label):
        q = self.q
        return [q.name(r) for r in q.refs(q.own(q.own(self.sec[label], 'FracturedStaticMeshComponent'), 'Materials'))]

    def test_the_other_maps_materials_are_brought_once(self):
        ice = looks.entry('wall', ICE)
        rows = self.report['faceMaterials']
        self.assertEqual([r['map'] for r in rows], [ice['map']])
        self.assertEqual(rows[0]['actors'], [ice['actor']])
        self.assertGreater(rows[0]['materials'], 0)
        files = [c.get('faceFiles') for c in self.edit['copies']]
        self.assertEqual([sorted(f) if f else None for f in files], [[ice['map']], [ice['map']], None])

    def test_each_copys_materials_are_its_donors_then_the_face_looks(self):
        from package import Package
        ice = looks.entry('wall', ICE)
        own = [self.bar.name(r) for r in wall_faces.donor_materials(self.bar, looks.entry('wall', BAR_A)['actor'])]
        donor = Package(self.report['faceMaterials'][0]['file'])
        theirs = [donor.name(r) for r in wall_faces.donor_materials(donor, ice['actor'])]
        self.assertEqual(self.materials('Ice'), own + theirs)
        self.assertEqual(self.materials('Ice2'), own + theirs)
        bar_b = [self.bar.name(r) for r in wall_faces.donor_materials(self.bar, looks.entry('wall', BAR_B)['actor'])]
        self.assertEqual(self.materials('BarB'), own + bar_b)
        # (the mesh's sections as many: the slots the materials bind)
        import gen_mesh
        q = self.q
        mesh = q.own(q.own(self.sec['Ice'], 'FracturedStaticMeshComponent'), 'StaticMesh')
        self.assertEqual(len(gen_mesh.read(q, mesh)['lods'][0]['sections']), len(own) + len(theirs))

    def test_a_made_shapes_skin_of_another_map_is_brought(self):
        # (the small scout's hull sheet, which URB_Bar lacks: staged in from the scout's map, found there by its path)
        import transplant
        from package import Package
        self.assertFalse(frac_walls._find_material(self.bar, COMBO))
        with tempfile.TemporaryDirectory() as out:
            staged, _, report = transplant.stage_edit(BAR, Path(out), dict(copies=[
                dict(actor='Made', generated=made_shell_request(COMBO, 'LSmallScout_River'))]))
            rows = report['faceMaterials']
            self.assertEqual([(r['map'], r['skins'], r['materials']) for r in rows], [('LSmallScout_River', [COMBO], 1)])
            q = Package(staged)
            self.assertTrue(frac_walls._find_material(q, COMBO))
            self.assertEqual(frac_walls.shell_materials(q, made_shell_request(COMBO, 'LSmallScout_River')['shell']),
                             [frac_walls._find_material(q, COMBO)])
        # a material its map does not hold is refused
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(transplant.DonorError) as caught:
                transplant.stage_edit(BAR, Path(out), dict(copies=[
                    dict(actor='Made', generated=made_shell_request('Nowhere.Materials.None', 'LSmallScout_River'))]))
        self.assertEqual(caught.exception.code, 'donor-changed')

    def test_a_donor_gone_from_its_map_is_refused(self):
        import transplant
        ice = looks.entry('wall', ICE)
        with mock.patch.dict(ice, actor='XComDecoFracLevelActor_99999'), tempfile.TemporaryDirectory() as out:
            with self.assertRaises(transplant.DonorError) as caught:
                transplant.stage_edit(BAR, Path(out), dict(copies=[dict(actor='X', generated=wall(ICE, 'A'))]))
        self.assertEqual(caught.exception.code, 'donor-changed')


if __name__ == '__main__':
    unittest.main()
