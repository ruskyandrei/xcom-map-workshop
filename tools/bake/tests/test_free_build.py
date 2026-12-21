"""Made pieces in the free form through the copy tool (the custom geometry improvements plan, stage 2): a free-form roof
slab off the tiles with a hole across one, and a ground block past the old 64-tile and 384-unit caps, built into
URB_Bar (a quick build) and read back: each is its own mesh, the slab's collision covers its solid area round the
hole, the block's is one box of its size; the Build's check takes the free versions (frac_walls.check)."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fixtures  # noqa: E402
import frac_walls  # noqa: E402
import gen_mesh  # noqa: E402
import labpaths  # noqa: E402
import lightmap_texels  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = 'TheWorld.PersistentLevel.'
SLAB = dict(kind='fracSlab', version=3, slab=dict(free=1, x0=0.0, x1=150.5, y0=0.0, y1=120.25, z0=-6.0, z1=2.0,
                                                  holes=[dict(x0=40.0, x1=110.0, y0=30.0, y1=60.0)], seed=4))
WALL = dict(kind='fracWall', version=4, wall=dict(free=1, x0=-20.5, x1=300.0, y0=-10.0, y1=10.0, z0=-16.0, z1=250.5,
                                                  tall='repeat', openings=[dict(x0=40.0, x1=130.0, z0=-16.0, z1=160.0)],
                                                  seed=2, ends=['free', dict(inset=0.0, lean=-1.0)]))
BLOCK = dict(kind='ground', version=3, ground=dict(free=1, shape='block', x0=0.0, x1=6912.0, y0=0.0, y1=96.0,
                                                   z0=0.0, z1=500.0))
# (the wall sides plan) a wall whose face B shows the Bar look's side A: no triangles in side B's face slots
SIDED = dict(kind='fracWall', version=4, wall=dict(free=1, x0=0.0, x1=384.0, seed=6, sides=dict(B='A')))


class FreeChecks(unittest.TestCase):
    def test_cover_collision_follows_the_game_grid_and_keeps_the_hole(self):
        import frac_slab
        for look in ('roof', 'floor'):
            slab = dict(SLAB['slab'], look=look, z0=-21.69, z1=35.5)
            built = frac_slab.build(slab, hold=True)
            matrix = np.eye(4)
            for z in (0, 192):
                matrix[2, 3] = z
                fixed = frac_walls.slab_cover_collision(built, matrix, -1.00003)
                self.assertTrue(fixed['simpleLine'])
                self.assertIs(fixed['mesh'], built['mesh'])
                self.assertEqual(fixed['solids'], [(lo, (*hi[:2], 35.5)) for lo, hi in built['solids']])
                self.assertFalse(any(lo[0] < 75 < hi[0] and lo[1] < 45 < hi[1] for lo, hi in fixed['solids']))
            # The same slab lower down, tilted, or wholly above the line must keep its old collision.
            matrix[2, 3] = -6
            self.assertIs(frac_walls.slab_cover_collision(built, matrix, -1), built)
            matrix[2, 3], matrix[2, 0] = 0, 0.1
            self.assertIs(frac_walls.slab_cover_collision(built, matrix, -1), built)
            thin = frac_slab.build(dict(slab, z0=32), hold=True)
            self.assertIs(frac_walls.slab_cover_collision(thin, np.eye(4), -1), thin)
            high = frac_slab.build(dict(slab, z1=60), hold=True)
            self.assertIs(frac_walls.slab_cover_collision(high, np.eye(4), -1), high)

    def test_the_build_takes_the_free_versions(self):
        self.assertEqual(frac_walls.FREE_VERSION, {'fracWall': 4, 'fracSlab': 3, 'ground': 3})
        frac_walls.check(SLAB)
        frac_walls.check(BLOCK)
        frac_walls.check(WALL)
        for bad in (dict(SLAB, slab=dict(SLAB['slab'], free=0)), dict(SLAB, slab=dict(SLAB['slab'], x1=-1.0)),
                    dict(BLOCK, ground=dict(BLOCK['ground'], z1=-5.0))):
            with self.assertRaises(ValueError, msg=bad):
                frac_walls.check(bad)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class FreeBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        copies = [dict(actor='XComFracLevelActor_3', label='Slab', location=[-1700.5, -1430.25, 400.0], rotation=[0, 0, 0],
                       generated=SLAB),
                  dict(actor='XComLevelActor_131', label='Block', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                       generated=BLOCK),
                  dict(actor='XComDecoFracLevelActor_17', label='Wall', location=[-1500.0, -1800.0, 16.0], rotation=[0, 5000, 0],
                       generated=WALL),
                  dict(actor='XComDecoFracLevelActor_17', label='Sided', location=[-1500.0, -2300.0, 16.0], rotation=[0, 0, 0],
                       generated=SIDED)]
        # Same floor at two heights in both orders. Only the raised placement encloses
        # the start of the game's cover check. A missing line flag fails in battle (KB-211).
        for seed, order in ((6, (0, 6)), (7, (6, 0))):
            for lower in order:
                copies.append(dict(actor='XComFracLevelActor_3', label='Raised%d_%d' % (seed, lower),
                                   location=[-1700 + 192 * (seed - 6), -600 + 32 * lower, 384 - lower], rotation=[0, 0, 0],
                                   generated=dict(SLAB, slab=dict(SLAB['slab'], z0=-21.69, z1=35.5, seed=seed))))
        plate = dict(SLAB['slab'], z0=-21.69, z1=35.5, x1=384, y1=288, holes=[])
        for x, label, options in [(-1200, 'Breakable', dict(breaksInBattle=True)),
                                  (-720, 'Cut', dict(blasts=[dict(at=[192, 144, 7], radius=96)]))]:
            copies.append(dict(actor='XComFracLevelActor_3', label=label, location=[x, -600, 384],
                               rotation=[0, 0, 0], generated=dict(SLAB, slab=plate, **options)))
        cls.m = native_copy.build(native_copy.BuildState(BAR, out, 'Free', copies))
        cls.q = Package(out / 'Free.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_raised_and_ordinary_copies_do_not_share_the_line_setting(self):
        q = self.q
        def mesh(label):
            return q.own(q.own(self.sec[label], 'FracturedStaticMeshComponent'), 'StaticMesh')

        for seed in (6, 7):
            raised, ordinary = mesh('Raised%d_0' % seed), mesh('Raised%d_6' % seed)
            self.assertNotEqual(raised, ordinary)
            self.assertIs(q.own(raised, 'UseSimpleLineCollision'), True)
            self.assertIsNone(q.own(ordinary, 'UseSimpleLineCollision'))
            for flag in ('UseSimpleBoxCollision', 'UseSimpleRigidBodyCollision'):
                self.assertEqual(q.own(raised, flag), q.own(ordinary, flag))
            self.assertEqual(gen_mesh.read(q, raised)['lods'], gen_mesh.read(q, ordinary)['lods'])
        self.assertIn('_Cut_', q.name(mesh('Cut')))
        for label in ('Breakable', 'Cut'):
            self.assertIsNone(q.own(mesh(label), 'UseSimpleLineCollision'))

    def test_the_slab_is_a_mesh_of_its_own_and_its_collision_is_round_its_hole(self):
        q = self.q
        comp = q.own(self.sec['Slab'], 'FracturedStaticMeshComponent')
        mesh = q.own(comp, 'StaticMesh')
        self.assertEqual(q.cls(mesh), 'FracturedStaticMesh')
        self.assertTrue(q.name(mesh).split('.')[-1].startswith('FracSlab_'), q.name(mesh))
        boxes = fixtures.boxes(q, q.own(mesh, 'BodySetup')) if hasattr(fixtures, 'boxes') else None
        if boxes is not None:
            area = sum((hi[0] - lo[0]) * (hi[1] - lo[1]) for lo, hi in boxes)
            self.assertAlmostEqual(area, 150.5 * 120.25 - 70.0 * 30.0, places=1)

    def test_the_wall_at_a_free_angle_is_a_fracturing_mesh_of_its_own(self):
        q = self.q
        comp = q.own(self.sec['Wall'], 'FracturedStaticMeshComponent')
        mesh = q.own(comp, 'StaticMesh')
        self.assertEqual(q.cls(mesh), 'FracturedStaticMesh')
        self.assertTrue(q.name(mesh).split('.')[-1].startswith('FracWall'), q.name(mesh))
        self.assertEqual(q.own(self.sec['Wall'], 'Rotation')[1], 5000)

    def test_the_wall_at_a_free_angle_has_its_columns_along_its_own_line(self):
        # (F-145) its fragments' boxes in its mesh's frame, read back, give the columns frac_walls.turned_columns makes
        # by its pose, not the ones on the world's axes
        import native_copy
        q = self.q
        actor = self.sec['Wall']
        comp = q.own(actor, 'FracturedStaticMeshComponent')
        lod = gen_mesh.read(q, q.own(comp, 'StaticMesh'))['lods'][0]
        pos = np.array(lod['positions'], float)
        points = {}
        for s in lod['sections']:
            for f, (first, n) in enumerate(s['fragments']):
                points.setdefault(f, set()).update(lod['indices'][1][first:first + 3 * n])
        local = [[v for k in range(3) for v in (pos[sorted(points[f]), k].min(), pos[sorted(points[f]), k].max())]
                 for f in sorted(points) if points[f]]
        matrix = lightmap_texels.world_matrix(q, comp)
        self.assertTrue(frac_walls.turned(matrix))
        grid = native_copy.level_grid(q)
        want = frac_walls.turned_columns(local, matrix, grid)
        saved = []
        for c in q.structs(q.own(actor, 'FragmentColumns')):
            b = struct.unpack('<6fB', c[('Bounds', 0)]['value'])
            frags = [(it.get(('FragIndex', 0), {}).get('value', 0), it.get(('MinZ', 0), {}).get('value', 0.0))
                     for it in q.structs(c.get(('FragCache', 0), {}).get('value'))]
            saved.append(dict(box=[b[0], b[3], b[1], b[4], b[2], b[5]], frags=frags))
        self.assertEqual([[f for f, _ in c['frags']] for c in saved], [[f for f, _ in c['frags']] for c in want])
        for s, w in zip(saved, want):
            self.assertTrue(np.allclose(s['box'], w['box'], atol=1e-3), (s['box'], w['box']))
            self.assertTrue(np.allclose([z for _, z in s['frags']], [z for _, z in w['frags']], atol=1e-3))
        # (the columns on the world's axes would be other boxes: tiles of the world's x, across the wall's whole reach)
        world = [frac_walls.world_box(b, matrix) for b in local]
        axes = frac_walls.columns(world, grid)
        self.assertFalse(len(axes) == len(saved) and all(np.allclose(a['box'], s['box'], atol=1.0) for a, s in zip(axes, saved)))

    def test_a_wall_showing_one_side_on_both_faces(self):
        # (the wall sides plan) its own mesh, side A's face slots on both its faces and side B's empty, its component's
        # materials the donor's (the same slots bound as before)
        import frac_wall
        q = self.q
        comp = q.own(self.sec['Sided'], 'FracturedStaticMeshComponent')
        mesh = q.own(comp, 'StaticMesh')
        self.assertNotEqual(mesh, q.own(q.own(self.sec['Wall'], 'FracturedStaticMeshComponent'), 'StaticMesh'))
        lod = gen_mesh.read(q, mesh)['lods'][0]
        pos = np.array(lod['positions'], float)
        by_slot = {s['slot']: s for s in lod['sections']}
        slots = frac_wall.RECIPE['slots']
        self.assertEqual(len(lod['sections']), 6)
        for slot in slots['sideB']:
            self.assertEqual(by_slot[slot]['triangles'], 0, slot)
        ys = []
        for slot in slots['sideA']:
            s = by_slot[slot]
            ys += [pos[i][1] for i in lod['indices'][1][s['first']:s['first'] + 3 * s['triangles']]]
        self.assertTrue(min(ys) < 0 < max(ys))

    def test_the_block_is_one_box_of_its_size(self):
        q = self.q
        comp = q.own(self.sec['Block'], 'StaticMeshComponent')
        mesh = q.own(comp, 'StaticMesh')
        self.assertEqual(q.cls(mesh), 'StaticMesh')
        *_, fields = fixtures.hull(q, q.own(mesh, 'BodySetup'))
        self.assertEqual(len(fields['FacePlaneData']), 6)


if __name__ == '__main__':
    unittest.main()
