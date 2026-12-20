"""The generated preview and the native writer must agree on the same authored top."""
import json
from pathlib import Path
import struct
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import generated  # noqa: E402
import gen_mesh  # noqa: E402
import ground  # noqa: E402
import looks  # noqa: E402


def numbers():
    piece = json.loads((HERE / 'surface_paint_cases.json').read_bytes())['piece']
    return dict(piece['generated']['ground'], surfacePaint=piece['surfacePaint'])


def preview_mesh(glb, slot=0):
    """Decode a GLB slot's vertex streams without going back through the writer."""
    size = struct.unpack_from('<I', glb, 12)[0]
    doc = json.loads(glb[20:20 + size])
    data = glb[28 + size:]
    primitive, = [p for p in doc['meshes'][0]['primitives'] if p['extras']['materialSlot'] == slot]

    def read(index):
        accessor = doc['accessors'][index]
        view = doc['bufferViews'][accessor['bufferView']]
        width = {'VEC3': 3, 'VEC4': 4, 'VEC2': 2, 'SCALAR': 1}[accessor['type']]
        offset = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
        dtype = {5126: '<f4', 5125: '<u4'}[accessor['componentType']]
        return np.frombuffer(data, dtype=dtype, offset=offset, count=width * accessor['count']).reshape(-1, width)

    return {name: read(index) for name, index in primitive['attributes'].items()}, read(primitive['indices']).ravel()


class PaintedPreview(unittest.TestCase):
    def test_a_replaced_tiled_layer_is_only_on_the_drawn_top(self):
        import surface_paint
        shape = numbers()
        shape['look'] = dict(mesh=surface_paint.ROCK_MESH, material=surface_paint.ROCK, measure=1)
        shape['surfacePaint'] = surface_paint.record(shape['surfacePaint']['surfaces'][0]['strokes'],
            material=surface_paint.ROCK, sources=dict(grass=dict(asset='sand', revision=3)))
        glb = generated.Meshes().painted_ground(shape)
        native = ground.build(dict(shape, look=looks.resolve('ground', shape['look'])))['mesh']['lods'][0]
        self.assertEqual([s['slot'] for s in native['sections']], [0, 1])
        for slot in (0, 1):
            streams, indices = preview_mesh(glb, slot)
            section = native['sections'][slot]
            first = section['first']
            np.testing.assert_array_equal(indices, native['indices'][1][first:first + 3 * section['triangles']])
            bgra = np.rint(streams['COLOR_0'][:, [2, 1, 0, 3]] * 255).astype('uint8')
            self.assertEqual(bgra.tobytes(), b''.join(native['colours']))
            self.assertEqual(set(indices) & set(range(4, 20)), set() if slot else set(range(4, 20)))
        self.assertEqual(set(native['colours'][4:20]), {bytes.fromhex('fe2be6ff')})

    def test_all_indices_positions_colours_and_uvs_match_the_native_data(self):
        shape = numbers()
        shape['mapping'] = dict(surfaces=dict(top=dict(mode='size', u=256, v=256, world=True)))
        shape['mappingOrigin'] = dict(top=[480, -192])
        preview, indices = preview_mesh(generated.Meshes().painted_ground(shape))
        out = ground.build(dict(shape, look=looks.resolve('ground', shape['look'])))
        binary = gen_mesh.write(out['mesh'], 0)
        native = gen_mesh.read_native(binary, 0, len(binary))['lods'][0]
        np.testing.assert_array_equal(preview['POSITION'][:, [0, 2, 1]], native['positions'])
        np.testing.assert_array_equal(indices, native['indices'][1])
        for i in (0, 1):
            np.testing.assert_array_equal(preview['TEXCOORD_%d' % i].astype(np.float16),
                                          [v[2][i] for v in native['vertices']])
        bgra = np.rint(preview['COLOR_0'][:, [2, 1, 0, 3]] * 255).astype('uint8')
        self.assertEqual(bgra.tobytes(), b''.join(native['colours']))
        self.assertGreater(len(set(bgra[:, 2])), 3)
        self.assertTrue(np.all(bgra[4:20, 2] == 255))

    def test_no_stale_painted_mesh_on_replay_replacement_and_reset(self):
        view = generated.Meshes()
        shape = numbers()
        plain = json.dumps({k: v for k, v in shape.items() if k != 'surfacePaint'})
        before = view.ground(plain)
        painted = view.painted_ground(shape)
        self.assertNotEqual(before, painted)
        self.assertEqual(view.painted_ground(json.loads(json.dumps(shape, sort_keys=True))), painted)
        shape['surfacePaint']['surfaces'][0]['strokes'][1]['strength'] = 0.25
        self.assertNotEqual(view.painted_ground(shape), painted)
        self.assertEqual(view.ground(plain), before)
        shape['look']['material'] = 'EarthElevation.Materials.GroundForest_Dirt'
        with self.assertRaisesRegex(ValueError, 'GroundForest'):
            view.painted_ground(shape)
