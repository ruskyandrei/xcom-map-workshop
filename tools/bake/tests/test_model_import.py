"""A model made outside the game (the proof of concept of EXP-146): a .glb read as triangles in the game's frame
(model_file.py), a made shape's 'mesh' part made of it (made_shell_mesh.py) and its textures' data (material_make.py).
The model here is written by the test: a box of twelve triangles under a node that moves and turns it, with one
material of four small pictures."""
import io
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fixtures  # noqa: E402,F401
import dxt1  # noqa: E402
import made_shell  # noqa: E402
import made_shell_mesh  # noqa: E402
import material_make  # noqa: E402
import model_file  # noqa: E402

LOOK = dict(mesh='Pkg.Meshes.Donor', material='Pkg.Materials.Base')


def png(rgb, size=8):
    from PIL import Image
    out = io.BytesIO()
    Image.new('RGB', (size, size), rgb).save(out, 'PNG')
    return out.getvalue()


def box_glb(size=(2.0, 1.0, 4.0), move=(0.0, 0.0, 0.0), pictures=True):
    """A .glb of a box of `size` metres (x, y up, z), its low corner at the node's origin, under a node moved by
    `move`: six faces of two triangles, each face an island of its own in the texture, normals out."""
    sx, sy, sz = size
    faces = [((0, 0, 0), (0, sy, 0), (sx, sy, 0), (sx, 0, 0), (0, 0, -1)),
             ((0, 0, sz), (sx, 0, sz), (sx, sy, sz), (0, sy, sz), (0, 0, 1)),
             ((0, 0, 0), (sx, 0, 0), (sx, 0, sz), (0, 0, sz), (0, -1, 0)),
             ((0, sy, 0), (0, sy, sz), (sx, sy, sz), (sx, sy, 0), (0, 1, 0)),
             ((0, 0, 0), (0, 0, sz), (0, sy, sz), (0, sy, 0), (-1, 0, 0)),
             ((sx, 0, 0), (sx, sy, 0), (sx, sy, sz), (sx, 0, sz), (1, 0, 0))]
    pos, nrm, uv, idx = [], [], [], []
    for k, (a, b, c, d, n) in enumerate(faces):
        base = len(pos)
        pos += [a, b, c, d]
        nrm += [n] * 4
        u0, v0 = (k % 3) / 3 + 0.02, (k // 3) / 2 + 0.02
        uv += [(u0, v0), (u0 + 0.28, v0), (u0 + 0.28, v0 + 0.4), (u0, v0 + 0.4)]
        idx += [base, base + 1, base + 2, base, base + 2, base + 3]
    chunks = [np.array(pos, '<f4').tobytes(), np.array(nrm, '<f4').tobytes(), np.array(uv, '<f4').tobytes(),
              np.array(idx, '<u2').tobytes()]
    images = [png((200, 100, 50)), png((128, 128, 255)), png((0, 128, 0)), png((0, 255, 255))] if pictures else []
    views, at, binary = [], 0, b''
    for raw in chunks + images:
        views.append(dict(buffer=0, byteOffset=at, byteLength=len(raw)))
        binary += raw + bytes(-len(raw) % 4)
        at = len(binary)
    low = [min(p[k] for p in pos) for k in range(3)]
    high = [max(p[k] for p in pos) for k in range(3)]
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])],
               nodes=[dict(name='Box', mesh=0, translation=list(move))],
               meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])],
               accessors=[dict(bufferView=0, componentType=5126, count=24, type='VEC3', min=low, max=high),
                          dict(bufferView=1, componentType=5126, count=24, type='VEC3'),
                          dict(bufferView=2, componentType=5126, count=24, type='VEC2'),
                          dict(bufferView=3, componentType=5123, count=36, type='SCALAR')],
               bufferViews=views, buffers=[dict(byteLength=len(binary))])
    material = dict(name='Baked', pbrMetallicRoughness=dict())
    if pictures:
        doc['images'] = [dict(bufferView=4 + k, mimeType='image/png', name=n)
                         for k, n in enumerate(('base', 'normal', 'mr', 'glow'))]
        doc['textures'] = [dict(source=k) for k in range(4)]
        material = dict(name='Baked', normalTexture=dict(index=1), emissiveTexture=dict(index=3),
                        emissiveFactor=[1, 1, 1],
                        pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)))
    doc['materials'] = [material]
    text = json.dumps(doc).encode()
    text += b' ' * (-len(text) % 4)
    body = struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(binary), b'BIN\x00') + binary
    return b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body


class Models(unittest.TestCase):
    """Each test with a models' folder of its own holding the model `box`."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.old = os.environ.get(made_shell_mesh.ENV)
        os.environ[made_shell_mesh.ENV] = self.folder.name
        self.addCleanup(self.restore)
        self.put('box', box_glb())

    def restore(self):
        if self.old is None:
            os.environ.pop(made_shell_mesh.ENV, None)
        else:
            os.environ[made_shell_mesh.ENV] = self.old

    def put(self, name, data):
        path = Path(self.folder.name) / name / 'model.glb'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def shell(self, **part):
        h = made_shell_mesh.file_hash(made_shell_mesh.path_of('box'))
        return dict(skins=[dict(look=LOOK)], parts=[dict(dict(kind='mesh', model='box', hash=h), **part)])


class ReadsAModel(Models):
    def test_a_box_is_twelve_triangles_six_islands_and_four_pictures(self):
        m = model_file.read(made_shell_mesh.path_of('box'))
        self.assertEqual(m['positions'].shape, (12, 3, 3))
        self.assertEqual(m['parts'], ['Box'])
        self.assertEqual(model_file.islands(m)[1], 6)
        self.assertEqual(sorted(m['materials'][0]['images']), ['baseColor', 'emissive', 'metallicRoughness', 'normal'])
        self.assertEqual(len(m['images']), 4)

    def test_a_nodes_move_is_applied(self):
        path = self.put('moved', box_glb(move=(10.0, 0.0, 0.0)))
        m = model_file.read(path)
        self.assertAlmostEqual(float(m['positions'][:, :, 0].min()), 10.0)

    def test_the_games_frame_is_z_up_and_64_units_a_metre(self):
        m = model_file.read(made_shell_mesh.path_of('box'))
        game = model_file.to_game(m)
        points, normals = game['positions'], game['normals']
        flat = points.reshape(-1, 3)
        # the file's box is 2 wide (x), 1 high (y) and 4 deep (z): in the game x 128, y 256, z 64
        np.testing.assert_allclose(flat.max(0) - flat.min(0), [128.0, 256.0, 64.0])
        up = normals[np.isclose(m['normals'][:, 0, 1], 1.0)]
        np.testing.assert_allclose(up[:, :, 2], 1.0)

    def test_a_file_that_is_no_glb_is_refused(self):
        path = self.put('bad', b'not a model')
        with self.assertRaises(model_file.ModelError):
            model_file.read(path)


class MeshPart(Models):
    def test_the_shape_is_the_models_triangles_with_a_chart_an_island(self):
        shell = self.shell()
        made_shell.check(shell)
        out = made_shell.build_all(shell)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]['counts']['triangles'], 12)
        self.assertEqual(out[0]['counts']['charts'], 6)
        box = made_shell.local_box(shell)
        np.testing.assert_allclose(box, [0, 128, 0, 256, 0, 64], atol=1e-3)

    def test_faces_look_outward_after_the_mirror(self):
        out = made_shell.build_all(self.shell())[0]
        lod = out['mesh']['lods'][0]
        pos = np.array(lod['positions'])
        centre = (pos.min(0) + pos.max(0)) / 2
        idx = np.array(lod['indices'][1]).reshape(-1, 3)
        for a, b, c in idx:
            # UE3's front faces: cross(b - a, c - a) points into the solid (made_mesh.assemble's winding)
            n = np.cross(pos[b] - pos[a], pos[c] - pos[a])
            self.assertLess(float(np.dot(n, (pos[a] + pos[b] + pos[c]) / 3 - centre)), 0.0)
        normal = np.array([[v / 127.5 - 1 for v in vert[1][:3]] for vert in lod['vertices']])
        self.assertTrue(np.all(np.einsum('ij,ij->i', normal, pos - centre) > 0))

    def test_its_scale_sizes_it(self):
        np.testing.assert_allclose(made_shell.local_box(self.shell(scale=2.0)), [0, 256, 0, 512, 0, 128], atol=1e-3)

    def test_its_collision_is_a_hull_round_each_part(self):
        solids = made_shell.solids(self.shell())
        self.assertEqual(len(solids), 1)
        lo, hi = solids[0]['ElemBox'][:2]
        np.testing.assert_allclose(lo + hi, [0, 0, 0, 128, 256, 64], atol=0.1)

    def test_another_file_than_the_one_it_was_made_with_is_refused(self):
        shell = self.shell()
        self.put('box', box_glb(size=(3.0, 1.0, 4.0)))
        with self.assertRaises(made_shell.ShellError) as caught:
            made_shell.check(shell)
        self.assertEqual(caught.exception.code, 'model')

    def test_a_model_not_in_the_folder_is_refused(self):
        shell = self.shell()
        shell['parts'][0]['model'] = 'nothing'
        with self.assertRaises(made_shell.ShellError) as caught:
            made_shell.check(shell)
        self.assertEqual(caught.exception.code, 'model')


class Names:
    """A grower's name table, as far as material_make.texture_data asks."""

    def __init__(self):
        self.names = []

    def name(self, text):
        if text not in self.names:
            self.names.append(text)
        return self.names.index(text)


class Textures(Models):
    def custom(self, **more):
        h = made_shell_mesh.file_hash(made_shell_mesh.path_of('box'))
        return dict(dict(model='box', hash=h, size=64), **more)

    def test_the_pictures_are_the_three_the_instance_takes(self):
        made = material_make.pictures(self.custom())
        self.assertEqual(sorted(made), sorted(material_make.ROLES))
        self.assertEqual(made['Diffuse'].shape, (64, 64, 3))
        self.assertEqual(made['Spc_Ems_Mpc_Opc'].shape, (64, 64, 3))
        # the base colour (200, 100, 50) with the glow's colour (0, 255, 255) where it is brighter
        np.testing.assert_allclose(made['Diffuse'][0, 0], [200 / 255, 1.0, 1.0], atol=0.01)
        # the normal map's green turned round: 128 -> 127
        self.assertAlmostEqual(float(made['Normal'][0, 0, 1]), 127 / 255, places=2)
        # shine from roughness (green 128) and metallic (blue 0); the glow mask its brightest channel; blue nothing
        np.testing.assert_allclose(made['Spc_Ems_Mpc_Opc'][0, 0], [(1 - 128 / 255) * 0.35, 1.0, 0.0], atol=0.01)

    def test_a_mip_chain_goes_down_to_one_texel_in_whole_blocks(self):
        mips = material_make.mip_chain(np.full((64, 64, 3), 0.5))
        self.assertEqual([m[0] for m in mips], [64, 32, 16, 8, 4, 4, 4])
        self.assertEqual([len(m[2]) for m in mips], [2048, 512, 128, 32, 8, 8, 8])
        np.testing.assert_allclose(dxt1.decode_image(mips[0][2], 64, 64), 0.5, atol=0.02)

    def test_a_textures_data_reads_back_mip_by_mip(self):
        names = Names()
        mips = material_make.mip_chain(np.full((16, 16, 3), 0.25), normal=True)
        at = 1000
        data = material_make.texture_data(names, mips, 'Normal', 7, at)
        self.assertEqual(struct.unpack_from('<i', data, 0)[0], 7)
        for wanted in ('SizeX', 'MipTailBaseIdx', 'SRGB', 'NeverStream', 'UnpackMin', 'PF_DXT1'):
            self.assertIn(wanted, names.names)
        # the native data follows the closing None: the empty source art, then each mip's record and pixels
        none = struct.pack('<ii', names.name('None'), 0)
        pos = data.index(none + struct.pack('<iii', 0, 0, 0)) + 8
        flags, count, size, offset = struct.unpack_from('<4i', data, pos)
        self.assertEqual((flags, count, size, offset), (0, 0, 0, at + pos + 16))
        pos += 16
        self.assertEqual(struct.unpack_from('<i', data, pos)[0], len(mips))
        pos += 4
        for width, height, pixels in mips:
            flags, count, size, offset = struct.unpack_from('<4i', data, pos)
            self.assertEqual((flags, count, size, offset), (0, len(pixels), len(pixels), at + pos + 16))
            self.assertEqual(data[pos + 16:pos + 16 + size], pixels)
            self.assertEqual(struct.unpack_from('<2i', data, pos + 16 + size), (width, height))
            pos += 24 + size
        self.assertEqual(len(data) - pos, 16 + 12)
        self.assertEqual(struct.unpack_from('<3i', data, pos + 16), (0, 1, 0))

    def test_a_custom_skin_is_checked_with_the_shape(self):
        shell = self.shell()
        shell['skins'][0]['custom'] = self.custom()
        made_shell.check(shell)
        shell['skins'][0]['custom'] = self.custom(size=100)
        with self.assertRaises(made_shell.ShellError):
            made_shell.check(shell)


if __name__ == '__main__':
    unittest.main()
