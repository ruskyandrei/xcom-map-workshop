"""A whole tree for the viewport, without changing the mesh used for editing and builds."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import baked_light  # noqa: E402
from export import Exporter  # noqa: E402
from mesh import glb_bytes, read_mesh, tree_preview  # noqa: E402
from package import FormatError, Package, Reader  # noqa: E402


def level(materials, height, width, foot=0):
    """One triangle per material, with a position, tangent and UV stream."""
    sections = b''.join(struct.pack('<10iB', mat, 0, 0, 1, 3*i, 1, 0, 2, i, 0, 0)
                        for i, mat in enumerate(materials))
    triangles = (0, 1, 2) * len(materials)
    return (bytes(16) + struct.pack('<i', len(materials)) + sections
            + struct.pack('<4I9f', 12, 3, 12, 3, 0, 0, foot, width, 0, height, -width, 0, height)
            + struct.pack('<6I', 1, 12, 3, 0, 12, 3) + bytes(36)
            + struct.pack('<5I', 0, 0, 3, 2, len(triangles))
            + struct.pack('<%dH' % len(triangles), *triangles))


class Fixture:
    def __init__(self, height=200, width=30, foot=0, materials=(4,)):
        self.names = {1: 'Tree_A.Meshes.pineTree', 2: 'Tree_A.Materials.MINST_TreeABark',
                      3: 'Tree_A.Materials.TreeBark_Fade_MI', 4: 'Tree_A.Materials.pineLOD1_MI'}
        first = bytes(56) + struct.pack('<7i', 0, 0, 18, 0, 0, 0, 2) + level((2, 3), 100, 10)
        tails = struct.pack('<2i2H2i', 2, 2, 2, 0, 2, 0)
        self.data = first + tails + level(materials, height, width, foot)
        self.end = len(self.data)

    def name(self, i):
        return self.names[i]

    def native(self, i):
        return Reader(self.data, end=self.end)


class TreeMesh(unittest.TestCase):
    def test_full_tree_replaces_both_sections_only_in_the_preview(self):
        p = Fixture()
        trunk = read_mesh(p, 1)
        original = glb_bytes(trunk)
        tree = tree_preview(p, 1, trunk)
        self.assertEqual(tree, tree_preview(p, 1))
        self.assertEqual(tree['bounds'][:6], [0, 0, 100, 30, 0, 100])
        self.assertEqual([s['material'] for s in tree['sections']], [4])
        self.assertEqual([s['material'] for s in trunk['sections']], [2, 3])
        self.assertNotEqual(glb_bytes(tree), original)
        self.assertEqual(glb_bytes(trunk), original)
        self.assertEqual(trunk, read_mesh(p, 1))

    def test_a_light_only_export_skips_other_meshes_without_reading_their_geometry(self):
        p = Fixture()
        p.names[1] = 'Tree_A.Meshes.SwampTree_LOD1'
        p.end = 0
        self.assertIsNone(tree_preview(p, 1))

    def test_unsupported_layouts_and_unrelated_materials_are_ignored(self):
        for p in (Fixture(height=90), Fixture(width=9), Fixture(foot=20), Fixture(materials=(4, 3))):
            self.assertIsNone(tree_preview(p, 1, read_mesh(p, 1)))
        for index, name in ((1, 'Other.Meshes.pineTree'), (3, 'Other.Materials.Bark'), (4, 'Other.Materials.Leaves')):
            p = Fixture()
            p.names[index] = name
            self.assertIsNone(tree_preview(p, 1, read_mesh(p, 1)))

    def test_a_truncated_tail_or_second_lod_stays_inside_the_export(self):
        p = Fixture()
        pos = read_mesh(p, 1)['lod0End']
        for end in (pos + 1, pos + 14, len(p.data) - 1):
            p.end = end
            trunk = read_mesh(p, 1)
            with self.assertRaises(FormatError):
                tree_preview(p, 1, trunk)


class InstalledTrees(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path, why = labpaths.install_map('LAbductor_FarmOutskirts')
        if not path or not path.exists():
            raise unittest.SkipTest(why)
        cls.p = Package(path)

    def test_component_carries_both_meshes_and_the_full_trees_light(self):
        p = self.p
        actor = p.by_name['TheWorld.PersistentLevel.XComDestructibleActor_158']
        ci = next(i for i in p.children[actor] if p.cls(i) == 'StaticMeshComponent')
        mi = p.effective(ci, 'StaticMesh')
        with tempfile.TemporaryDirectory() as folder:
            exporter = Exporter(p, Path(folder), lightmaps=True)
            obj = exporter.component(actor, ci)
            tree = obj['tree']
            self.assertEqual(exporter.meshes[obj['mesh']]['triangles'], 524)
            self.assertEqual(exporter.meshes[tree['mesh']]['triangles'], 1102)
            self.assertEqual(len(obj['materials']), 2)
            self.assertEqual([exporter.materials[m]['name'] for m in tree['materials']], ['Tree_A.Materials.pineLOD1_MI'])
            for key in (obj['mesh'], tree['mesh']):
                self.assertTrue((Path(folder) / exporter.meshes[key]['url']).is_file())
            self.assertIsNone(exporter.tree_for(mi, [p.by_name['Tree_A.Materials.MINST_TreeABark']]))
            guid = baked_light.dominant_guid(p)
            for record, read in [('lightmap', lambda n: baked_light.lightmap(p, ci, mi, n)),
                                 ('sunShadow', lambda n: baked_light.sun_shadow(p, ci, guid, n))]:
                self.assertEqual(obj[record]['uvBias'], read(1)['uvBias'])
                self.assertNotEqual(obj[record]['uvBias'], read(0)['uvBias'])
                self.assertIsNone(read(99))

    def test_complete_trees_and_intentional_exceptions(self):
        p = self.p
        for name, material, triangles in (('pineTree', 'pineLOD1_MI', 1102), ('gnarlyTree', 'gnarlyTreeLOD1', 1572)):
            with self.subTest(tree=name):
                i = p.by_name['Tree_A.Meshes.' + name]
                trunk = read_mesh(p, i)
                whole = tree_preview(p, i, trunk)
                self.assertLess(max(trunk['positions'][1::3]), 630)
                self.assertGreater(max(whole['positions'][1::3]), 1200)
                self.assertEqual(len(whole['indices']), 3 * triangles)
                self.assertEqual(len(whole['uvs']), 2)
                self.assertEqual(len(whole['colors']), len(whole['positions']) // 3 * 4)
                self.assertEqual([p.name(s['material']) for s in whole['sections']], ['Tree_A.Materials.' + material])
        for name in ('Tree_A.Meshes.Tree_Damage', 'Tree_A.Meshes.Tree_Destro', 'Tree_A.Meshes.pine_Periphery',
                     'treeCover.Mesh.treeCoverSplitTree02', 'TreeDeco.Meshes.TreesFallenA'):
            with self.subTest(unchanged=name):
                i = p.by_name[name]
                self.assertIsNone(tree_preview(p, i, read_mesh(p, i)))


if __name__ == '__main__':
    unittest.main()
