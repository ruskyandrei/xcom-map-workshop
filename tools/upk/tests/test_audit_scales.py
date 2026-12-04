"""The count of scales and mirrors in the game's maps (audit_scales.py; size tool plan, stage Z0) on a made-up scene,
and its reading of a mesh's simple collision on a made-up package (no install needed)."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('upk', 'viewer')
import audit_scales as audit  # noqa: E402
from package import Package  # noqa: E402
sys.path.insert(0, str(HERE))
from upk_fixtures import made_up_package  # noqa: E402


def matrix(x=1.0, y=1.0, z=1.0):
    return [x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 10, 20, 30, 1]


def piece(n, cls, mesh, scale, m=None):
    return dict(component='TheWorld.PersistentLevel.%s_%d.StaticMeshComponent_%d' % (cls, n, n),
                actor='TheWorld.PersistentLevel.%s_%d' % (cls, n), actorClass=cls, mesh=mesh, scale=scale,
                matrix=m or matrix(*scale))


MESHES = {'1': dict(name='Kit.Crate'), '2': dict(name='Kit.Wall'), '3': dict(name='Kit.Body', kind='skeletal')}
MAP_A = dict(meshes=MESHES, objects=[
    piece(1, 'XComLevelActor', '1', [1, 1, 1]),
    piece(2, 'XComLevelActor', '1', [2, 2, 2]),
    piece(3, 'XComLevelActor', '1', [1, 1.5, 1]),
    piece(4, 'XComDestructibleActor', '1', [1.00000003, 1, 0.99999997]),     # float noise: neither scaled nor uneven
    piece(5, 'XComFracLevelActor', '2', [-1, 1, 1]),                        # a mirror alone is not a size
])
MAP_B = dict(meshes=MESHES, objects=[
    piece(6, 'XComFracLevelActor', '2', [1, 1, 1], matrix(1, -1, 1)),       # mirrored by its component
    piece(7, 'XComFracLevelActor', '2', [-1, 1, 1]),
    piece(8, 'KAsset', '3', [1, 1, 1]),
])


class Count(unittest.TestCase):
    def setUp(self):
        self.got = audit.count([('A', MAP_A), ('B', MAP_B)])

    def test_each_class_counts_its_pieces_scaled_uneven_and_mirrored(self):
        c = self.got['classes']
        self.assertEqual(c['XComLevelActor'], dict(pieces=3, scaled=2, uneven=1, mirrored=0, mirroredMaps=0))
        self.assertEqual(c['XComFracLevelActor'], dict(pieces=3, scaled=0, uneven=0, mirrored=3, mirroredMaps=2))
        self.assertEqual(c['XComDestructibleActor'], dict(pieces=1, scaled=0, uneven=0, mirrored=0, mirroredMaps=0))
        # most pieces first, then by name
        self.assertEqual(list(c), ['XComFracLevelActor', 'XComLevelActor', 'KAsset', 'XComDestructibleActor'])

    def test_the_total(self):
        self.assertEqual(self.got['total'], dict(pieces=8, scaled=2, uneven=1, mirrored=3, mirroredMaps=2))

    def test_per_mesh_map_by_map_signs_count_for_a_scale_not_for_a_size(self):
        # A's crate at three sizes; B's wall at 1 and -1 on X: two scales, one size; A's wall and B's body at one each
        self.assertEqual(self.got['perMesh'], dict(placed=4, moreThanOneScale=2, moreThanOneSize=1))

    def test_only_meshes_placed_sized_or_mirrored_are_listed_with_their_pieces(self):
        meshes = self.got['meshes']
        self.assertEqual(sorted(meshes), ['Kit.Crate', 'Kit.Wall'])
        crate = meshes['Kit.Crate']
        self.assertEqual((crate['pieces'], crate['scaled'], crate['uneven'], crate['mirrored']), (4, 2, 1, 0))
        self.assertEqual(crate['classes'], {'XComLevelActor': 3, 'XComDestructibleActor': 1})
        self.assertEqual(crate['maps'], ['A'])
        self.assertEqual(crate['scales'], [(1.0, 1.5, 1.0), (2.0, 2.0, 2.0)])
        self.assertEqual([p[1:] for p in crate['places']['A']['A']],
                         [['TheWorld.PersistentLevel.XComLevelActor_2', ['scaled'], 'XComLevelActor'],
                          ['TheWorld.PersistentLevel.XComLevelActor_3', ['scaled', 'uneven'], 'XComLevelActor']])
        wall = meshes['Kit.Wall']
        self.assertEqual((wall['mirrored'], wall['maps']), (3, ['A', 'B']))

    def test_a_piece_uneven_only_by_its_component_is_named_apart(self):
        stretched = piece(9, 'XComLevelActor', '1', [2, 2, 2], matrix(0.2, 2, 2))
        got = audit.count([('C', dict(meshes=MESHES, objects=[stretched]))])
        self.assertEqual((got['total']['uneven'], got['componentUneven']),
                         (0, [['C', 'TheWorld.PersistentLevel.XComLevelActor_9']]))
        self.assertEqual(self.got['componentUneven'], [])

    def test_a_piece_with_no_scale_saved_is_at_one(self):
        got = audit.count([('C', dict(meshes=MESHES, objects=[dict(actorClass='StaticMeshActor', mesh='1',
                                                                   matrix=matrix())]))])
        self.assertEqual(got['total'], dict(pieces=1, scaled=0, uneven=0, mirrored=0, mirroredMaps=0))


def tag(index, name, kind, value, sub=None):
    head = struct.pack('<6i', index[name], 0, index[kind], 0, 0 if kind == 'BoolProperty' else len(value), 0)
    return head + (struct.pack('<2i', index[sub], 0) if sub else b'') + value


NAMES = ('BodySetup', 'ObjectProperty', 'UseSimpleLineCollision', 'BoolProperty', 'AggGeom', 'StructProperty',
         'KAggregateGeom', 'SphereElems', 'SphylElems', 'BoxElems', 'ArrayProperty', 'Radius', 'FloatProperty',
         'bNoCollision')


class MeshCollision(unittest.TestCase):
    def package(self, line=None, no_collision=None):
        # the name table made_up_package writes: its own names, the classes and objects, then ours
        names = ['None', 'Core', 'Engine', 'Package', 'Class', 'StaticMesh', 'RB_BodySetup', 'Crate', 'Crate_Body']
        names += [n for n in NAMES if n not in names]
        index = {n: i for i, n in enumerate(names)}
        none = struct.pack('<2i', 0, 0)
        sphere = tag(index, 'Radius', 'FloatProperty', struct.pack('<f', 8.0)) + none
        geom = (tag(index, 'SphereElems', 'ArrayProperty', struct.pack('<i', 1) + sphere)
                + tag(index, 'SphylElems', 'ArrayProperty', struct.pack('<i', 2) + none + none) + none)
        mesh = struct.pack('<i', 0) + tag(index, 'BodySetup', 'ObjectProperty', struct.pack('<i', 2))
        if line is not None:
            mesh += tag(index, 'UseSimpleLineCollision', 'BoolProperty', bytes([line]))
        body = struct.pack('<i', 0) + tag(index, 'AggGeom', 'StructProperty', geom, 'KAggregateGeom')
        if no_collision is not None:
            body += tag(index, 'bNoCollision', 'BoolProperty', bytes([no_collision]))
        objects = (('StaticMesh', 'Crate', 0, mesh + none + bytes(28)),
                   ('RB_BodySetup', 'Crate_Body', 1, body + none + struct.pack('<i', 0)))
        data, _ = made_up_package(objects, extra_names=NAMES)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / 'Made.upk'
        path.write_bytes(data)
        return Package(path)

    def test_shapes_flags_and_body_setup(self):
        got = audit.mesh_collision(self.package(line=0), 1)
        self.assertEqual(got['shapes'], dict(sphere=1, box=0, capsule=2, convex=0))
        self.assertEqual(got['flags'], dict(UseSimpleLineCollision=False, UseSimpleBoxCollision=None,
                                            UseSimpleRigidBodyCollision=None))
        self.assertEqual((got['bodySetup'], got['noCollision'], got['cachedPhysData']), (True, None, 0))
        self.assertEqual(audit.shape_kinds(got), ['sphere', 'capsule', 'triangles line'])

    def test_a_body_setup_that_collides_with_nothing_counts_as_none(self):
        got = audit.mesh_collision(self.package(no_collision=1), 1)
        self.assertIs(got['noCollision'], True)
        self.assertEqual(audit.shape_kinds(got), ['sphere', 'capsule', 'none'])


FLAGS = dict.fromkeys(audit.MESH_FLAGS)


class Shapes(unittest.TestCase):
    def test_meshes_placed_unevenly_or_mirrored_with_a_sphere_or_capsule(self):
        meshes = audit.count([('A', MAP_A), ('B', MAP_B)])['meshes']
        meshes['Kit.Crate'].update(collision=dict(cls='StaticMesh', shapes=dict(sphere=1, box=0, capsule=0, convex=0),
                                                  flags=FLAGS, noCollision=None), switches=dict(component={}, actor={}))
        meshes['Kit.Wall'].update(collision=dict(cls='FracturedStaticMesh', shapes=dict(sphere=0, box=2, capsule=0,
                                                                                       convex=0),
                                                 flags=FLAGS, noCollision=None), switches=dict(component={}, actor={}))
        self.assertEqual([r['mesh'] for r in audit.round_or_capsule(meshes)], ['Kit.Crate'])
        table = audit.shape_table(meshes)
        self.assertEqual(table['scaled']['sphere'], [1, 2])
        self.assertEqual(table['mirrored']['box'], [1, 3])
        self.assertEqual(table['any']['sphere'], [1, 2])
        self.assertEqual(audit.class_shapes(meshes)['XComFracLevelActor'], {'box': 3})


if __name__ == '__main__':
    unittest.main()
