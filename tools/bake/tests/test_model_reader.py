"""The one checked reader of a model made outside the game (model_file.py; the asset library plan, 6.1 to 6.3 and 6.7):
what it reads of a .glb (the default scene from its roots, empty parents' transforms, each instance of a reused mesh,
normals by the inverse transpose, the winding under a mirror, zero-area triangles left out, the game's frame), what it
refuses and how it says so (where, the remedy, both numbers of a limit), and that a limit is met before any array is
made. Every file here is written by the test (fixtures.Glb)."""
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fixtures import Glb, box_arrays, box_model, png_bytes  # noqa: E402
import model_file  # noqa: E402

TRI = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]        # a triangle facing +z (counter-clockwise seen from +z)


def one_triangle(g=None, material=None, **transform):
    g = g or Glb()
    g.scene([g.node(g.mesh(TRI, material=material), name='Tri', **transform)])
    return g


class Refusal(unittest.TestCase):
    def refused(self, data, code, **limits):
        with self.assertRaises(model_file.ModelError) as caught:
            model_file.read(data, limits or None)
        self.assertEqual(caught.exception.code, code, caught.exception.message)
        return caught.exception


class TheContainer(Refusal):
    def test_a_file_that_is_no_glb_is_refused_with_how_to_export_one(self):
        self.assertIn('glTF Binary', str(self.refused(b'not a model, just some bytes', 'container')))
        self.assertIn('.gltf', str(self.refused(b'{"asset": {"version": "2.0"}}', 'container')))
        self.refused(b'glTF' + struct.pack('<II', 1, 12), 'version')

    def test_its_length_and_chunks_are_checked(self):
        data = box_model()
        self.refused(data[:-4], 'container')                     # cut short
        self.refused(data + b'\0\0\0\0', 'container')           # more after its end
        bad = bytearray(data)
        struct.pack_into('<I', bad, 12, len(data))                # the JSON chunk says more than the file has
        self.refused(bytes(bad), 'container')
        bad = bytearray(data)
        bad[16:20] = b'BIN\x00'                                   # the first chunk not the JSON one
        self.refused(bytes(bad), 'container')

    def test_its_json_must_read_finite_and_not_too_deep(self):
        g = one_triangle()
        self.refused(g.data(b'{"asset": '), 'json')
        self.refused(g.data(json.dumps(g.doc).replace('"generator": "test"', '"generator": NaN').encode()), 'json')
        deep = dict(g.doc, extras=json.loads('[' * 70 + ']' * 70))
        self.assertIn('nested', str(self.refused(g.data(json.dumps(deep).encode()), 'json-depth')))
        fine = dict(g.doc, extras=json.loads('[' * 60 + ']' * 60))
        model_file.read(g.data(json.dumps(fine).encode()))

    def test_references_strides_and_ranges_are_inside_the_file(self):
        def changed(edit):
            g = one_triangle()
            edit(g.doc)
            return g.data()
        self.refused(changed(lambda d: d['meshes'][0]['primitives'][0]['attributes'].update(POSITION=9)), 'reference')
        self.refused(changed(lambda d: d['bufferViews'][0].update(byteLength=4096)), 'buffer')
        self.refused(changed(lambda d: d['bufferViews'][0].update(byteStride=6)), 'buffer')
        self.refused(changed(lambda d: d['accessors'][0].update(count=4)), 'accessor')
        self.refused(changed(lambda d: d['accessors'][0].update(byteOffset=2)), 'accessor')
        self.refused(changed(lambda d: d['nodes'][0].update(mesh=3)), 'reference')

    def test_nothing_outside_the_file_is_opened(self):
        g = one_triangle()
        g.doc['buffers'][0]['uri'] = 'model.bin'
        self.assertIn('outside', str(self.refused(g.data(), 'external')))
        g = one_triangle()
        g.doc['buffers'].append(dict(uri='data:application/octet-stream;base64,AAAA', byteLength=3))
        self.refused(g.data(), 'external')
        g = one_triangle()
        g.doc['images'] = [dict(uri='../pictures/base.png')]
        self.refused(g.data(), 'external')


class WhatItRefusesToGuess(Refusal):
    def test_required_extensions_it_lacks_are_named(self):
        g = one_triangle()
        g.doc['extensionsRequired'] = ['KHR_materials_volume']
        self.assertIn('KHR_materials_volume', str(self.refused(g.data(), 'extension')))
        g.doc['extensionsRequired'] = ['KHR_draco_mesh_compression']
        self.refused(g.data(), 'compressed')
        g = one_triangle()
        g.doc['meshes'][0]['primitives'][0]['extensions'] = {'KHR_draco_mesh_compression': {'bufferView': 0}}
        self.refused(g.data(), 'compressed')
        g = one_triangle()
        g.doc['extensionsRequired'] = ['KHR_materials_emissive_strength']
        model_file.read(g.data())

    def test_sparse_streams_skins_and_morph_targets_are_refused_with_the_remedy(self):
        g = one_triangle()
        g.doc['accessors'][0]['sparse'] = dict(count=1, indices={}, values={})
        self.refused(g.data(), 'sparse')
        g = one_triangle()
        g.doc['nodes'][0]['skin'] = 0
        self.assertIn('Armature', str(self.refused(g.data(), 'skin')))
        g = one_triangle()
        g.doc['meshes'][0]['primitives'][0]['attributes']['JOINTS_0'] = 0
        self.refused(g.data(), 'skin')
        g = one_triangle()
        g.doc['meshes'][0]['primitives'][0]['targets'] = [dict(POSITION=0)]
        self.assertIn('shape keys', str(self.refused(g.data(), 'morph')))

    def test_strips_and_fans_are_refused_and_points_and_lines_named(self):
        g = Glb()
        g.scene([g.node(g.mesh(TRI, mode=5))])
        self.refused(g.data(), 'mode')
        g = Glb()
        g.scene([g.node(g.mesh(TRI), name='Faces'), g.node(g.mesh(TRI, mode=1), name='Edges')])
        model = model_file.read(g.data())
        self.assertEqual(len(model['positions']), 1)
        self.assertEqual([(n['code'], n['where']) for n in model['notes']], [('not-triangles', 'node 1 "Edges" primitive 0')])

    def test_texture_transforms_and_other_uv_sets_are_refused(self):
        def textured(**info):
            g = Glb()
            t = g.picture(png_bytes())
            m = g.material('Painted', base=t)
            g.doc['materials'][m]['pbrMetallicRoughness']['baseColorTexture'].update(info)
            g.scene([g.node(g.mesh(TRI, uvs=[(0, 0), (1, 0), (0, 1)], material=m))])
            return g.data()
        model_file.read(textured())
        identity = dict(extensions={'KHR_texture_transform': dict(offset=[0, 0], scale=[1, 1])})
        model_file.read(textured(**identity))
        moved = dict(extensions={'KHR_texture_transform': dict(offset=[0.5, 0], scale=[2, 2])})
        self.assertIn('material 0 "Painted"', str(self.refused(textured(**moved), 'texture-transform')))
        self.refused(textured(texCoord=1), 'uv-binding')
        g = Glb()
        m = g.material('Painted', base=g.picture(png_bytes()))
        g.scene([g.node(g.mesh(TRI, material=m))])
        self.assertIn('Unwrap', str(self.refused(g.data(), 'uv')))

    def test_a_streams_type_counts_and_numbers_are_checked(self):
        g = Glb()
        g.scene([g.node(g.mesh([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)], indices=[0, 1, 2, 1, 2]), name='Bad')])
        self.assertIn('node 0 "Bad" primitive 0', str(self.refused(g.data(), 'triangles')))
        g = Glb()
        g.scene([g.node(g.mesh(TRI, indices=[0, 1, 7]))])
        self.refused(g.data(), 'indices')
        g = Glb()
        g.scene([g.node(g.mesh(TRI, normals=[(0, 0, 1)] * 2))])
        self.refused(g.data(), 'count')
        g = Glb()
        mesh = g.mesh(TRI)
        g.doc['accessors'][0]['type'] = 'VEC2'
        g.doc['accessors'][0]['count'] = 4
        g.scene([g.node(mesh)])
        self.refused(g.data(), 'accessor')
        g = Glb()
        g.scene([g.node(g.mesh([(0, 0, 0), (1, 0, float('inf')), (0, 1, 0)]))])
        self.refused(g.data(), 'finite')


class TheScene(Refusal):
    def test_the_default_scene_is_drawn_from_its_roots(self):
        g = Glb()
        a, b = g.node(g.mesh(TRI), name='Shown'), g.node(g.mesh(TRI), name='Other scene')
        g.scene([b], default=False)
        g.scene([a])
        self.assertEqual(model_file.read(g.data())['parts'], ['Shown'])

    def test_several_scenes_and_no_default_is_refused_with_a_way_out(self):
        g = Glb()
        g.scene([g.node(g.mesh(TRI))], default=False)
        g.scene([g.node(g.mesh(TRI))], default=False)
        self.assertIn('Export the one scene', str(self.refused(g.data(), 'scene')))
        g = Glb()
        g.scene([g.node(g.mesh(TRI), name='Sole')], default=False)
        self.assertEqual(model_file.read(g.data())['parts'], ['Sole'])

    def test_a_file_naming_no_scene_draws_each_node_once(self):
        g = Glb()
        child = g.node(g.mesh(TRI), name='Child')
        g.node(children=[child], name='Parent', translation=[5, 0, 0])
        model = model_file.read(g.data())
        self.assertEqual(model['parts'], ['Child'])          # (read once, under its parent: not as a root too)
        self.assertAlmostEqual(float(model['positions'][:, :, 0].min()), 5.0)
        self.assertEqual([n['code'] for n in model['notes']], ['no-scene'])

    def test_the_nodes_are_a_forest(self):
        g = Glb()
        mesh = g.mesh(TRI)
        a = g.node(mesh)
        g.node(children=[a])
        g.node(children=[a])
        g.scene([1, 2])
        self.refused(g.data(), 'node')                       # a node with two parents
        g = Glb()
        g.doc['nodes'] = [dict(children=[1]), dict(children=[0], mesh=g.mesh(TRI))]
        g.doc['scenes'], g.doc['scene'] = [dict(nodes=[])], 0
        self.refused(g.data(), 'cycle')
        g = Glb()
        child = g.node(g.mesh(TRI))
        g.scene([g.node(children=[child]), child])
        self.refused(g.data(), 'scene')                      # a root that is a child

    def test_empty_parents_transforms_and_each_instance_of_a_reused_mesh(self):
        g = Glb()
        mesh = g.mesh(TRI)
        left = g.node(mesh, name='Left', translation=[-3, 0, 0])
        right = g.node(mesh, name='Right', translation=[3, 0, 0])
        group = g.node(children=[left, right], name='Group', translation=[0, 10, 0])
        g.scene([g.node(children=[group], name='Root', scale=[2, 2, 2])])
        model = model_file.read(g.data())
        self.assertEqual(model['parts'], ['Left', 'Right'])
        self.assertEqual([i['mesh'] for i in model['instances']], [0, 0])
        np.testing.assert_allclose(model['positions'][0][0], [-6, 20, 0])
        np.testing.assert_allclose(model['positions'][1][0], [6, 20, 0])

    def test_a_mirrored_node_keeps_its_faces_front_and_normals_turn_by_the_inverse_transpose(self):
        pos, nrm, uv, idx = box_arrays((1.0, 1.0, 1.0))
        g = Glb()
        g.scene([g.node(g.mesh(pos, idx, nrm, uv), name='Mirror', scale=[-1, 1, 1]),
                 g.node(g.mesh(pos, idx, nrm, uv), name='Stretched', scale=[4, 1, 1], translation=[3, 0, 0])])
        model = model_file.read(g.data())
        self.assertEqual([i['mirrored'] for i in model['instances']], [True, False])
        p, n = model['positions'], model['normals']
        cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        self.assertTrue(np.all(np.einsum('ij,ij->i', cross, n[:, 0]) > 0))     # (front, as the normal says)
        for part in (0, 1):
            centre = p[model['part'] == part].reshape(-1, 3).mean(0)
            mid = p[model['part'] == part].mean(1)
            self.assertTrue(np.all(np.einsum('ij,ij->i', n[model['part'] == part][:, 0], mid - centre) > 0))
        np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1.0)
        # the stretched box's sloping normals stay square to its faces (the inverse transpose, not the matrix)
        top = n[(model['part'] == 1) & np.isclose(n[:, 0, 1], 1.0)]
        self.assertTrue(len(top))

    def test_transforms_must_be_finite_and_draw_something(self):
        self.refused(one_triangle(scale=[1, 0, 1]).data(), 'transform')
        self.assertIn('Apply', str(self.refused(one_triangle(scale=[0, 0, 0]).data(), 'transform')))
        g = one_triangle(matrix=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
        model_file.read(g.data())
        g.doc['nodes'][0]['translation'] = [1, 0, 0]
        self.refused(g.data(), 'transform')                  # (a matrix and a translation)
        self.refused(one_triangle(rotation=[0, 0, 0, 0]).data(), 'transform')


class Geometry(Refusal):
    def test_zero_area_triangles_are_left_out_and_counted(self):
        g = Glb()
        corners = TRI + [(0, 0, 0), (1, 0, 0), (2, 0, 0)] + [(0, 0, 0), (0, 0, 0), (0, 1, 0)]
        g.scene([g.node(g.mesh(corners))])
        model = model_file.read(g.data())
        self.assertEqual((len(model['positions']), model['dropped']), (1, 2))
        self.assertIn('2 triangles of no area', model['notes'][0]['message'])
        g = Glb()
        g.scene([g.node(g.mesh([(0, 0, 0), (1, 0, 0), (2, 0, 0)]))])
        self.assertIn('with any area', str(self.refused(g.data(), 'no-triangles')))
        g = Glb()
        g.scene([g.node(name='Nothing')])
        self.refused(g.data(), 'no-triangles')

    def test_a_mesh_with_no_normals_takes_its_faces(self):
        model = model_file.read(one_triangle().data())
        np.testing.assert_allclose(model['normals'][0], [[0, 0, 1]] * 3)

    def test_the_games_frame_turns_the_axes_and_keeps_the_front(self):
        model = model_file.read(box_model(translation=[1.0, 0.0, 0.0]))
        game = model_file.to_game(model, size=0.5)
        flat = game['positions'].reshape(-1, 3)
        # the box is 2 wide (x), 1 high (y), 4 deep (z), moved 1 along x: in the game x 64..128, y 0..128, z 0..32
        np.testing.assert_allclose([flat.min(0), flat.max(0)], [[32, 0, 0], [96, 128, 32]])
        p, n = game['positions'], game['normals']
        cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        self.assertTrue(np.all(np.einsum('ij,ij->i', cross, n[:, 0]) > 0))
        self.assertEqual(game['uvs'].shape, (12, 3, 2))

    def test_pictures_are_read_from_the_file_with_their_sides(self):
        model = model_file.read(box_model())
        self.assertEqual([(i['name'], i['mime'], i['width']) for i in model['images']],
                         [('base', 'image/png', 8), ('normal', 'image/png', 8), ('mr', 'image/png', 8), ('glow', 'image/png', 8)])
        self.assertEqual(sorted(model['materials'][0]['images']), ['baseColor', 'emissive', 'metallicRoughness', 'normal'])
        model_file.verify_pictures(model)
        model['images'][0]['data'] = model['images'][0]['data'][:40]
        with self.assertRaises(model_file.ModelError) as caught:
            model_file.verify_pictures(model)
        self.assertEqual(caught.exception.where, 'picture 0 "base"')
        g = one_triangle()
        g.picture(b'\x89PNG\r\n\x1a\n' + b'garbage' * 4)
        self.refused(g.data(), 'image')
        g = one_triangle()
        g.picture(b'GIF89a' + bytes(20), mime='image/gif')
        self.refused(g.data(), 'image')


def grid_mesh(g, triangles):
    """A mesh of `triangles` triangles (a strip of quads in the xz plane), indexed."""
    quads = (triangles + 1) // 2
    xs = np.arange(quads + 1, dtype=np.float32)
    pos = np.stack([np.repeat(xs, 2), np.zeros(2 * len(xs)), np.tile([0.0, 1.0], len(xs))], 1)
    idx = []
    for q in range(quads):
        a, b, c, d = 2 * q, 2 * q + 1, 2 * q + 2, 2 * q + 3
        idx += [a, c, b, b, c, d]
    return g.mesh(pos, idx[:triangles * 3])


class Limits(Refusal):
    """Each limit at its value and one over, the refusal giving both numbers and a remedy, met before any array is
    made."""

    def no_arrays(self):
        return mock.patch.object(model_file._File, 'accessor', side_effect=AssertionError('an array was made'))

    def test_triangles_after_every_instance_is_counted(self):
        g = Glb()
        half = grid_mesh(g, model_file.TRIANGLES // 2)
        nodes = [g.node(half, name='A'), g.node(half, name='B')]
        g.scene(nodes)
        self.assertEqual(len(model_file.read(g.data())['positions']), model_file.TRIANGLES)
        g.doc['scenes'][0]['nodes'].append(g.node(g.mesh(TRI), name='One more'))
        with self.no_arrays():
            error = self.refused(g.data(), 'limit-triangles')
        self.assertEqual((error.numbers['limit'], error.numbers['found']), (250_000, 250_001))
        self.assertIn('250001', str(error))
        self.assertIn('250000', str(error))
        self.assertIn('Decimate', error.remedy)

    def test_material_slots(self):
        def slotted(n):
            g = Glb()
            nodes = []
            for k in range(n):
                m = g.material('M%d' % k)
                nodes.append(g.node(g.mesh(TRI, material=m), translation=[k, 0, 0]))
            g.scene(nodes)
            return g.data()
        self.assertEqual(len(model_file.read(slotted(16))['slots']), 16)
        with self.no_arrays():
            error = self.refused(slotted(17), 'limit-slots')
        self.assertEqual((error.numbers['limit'], error.numbers['found']), (16, 17))
        self.assertIn('Join materials', error.remedy)

    def test_a_pictures_side(self):
        def pictured(width):
            g = one_triangle()
            g.picture(png_bytes(size=(width, 1)), name='wide')
            return g.data()
        self.assertEqual(model_file.read(pictured(4096))['images'][0]['width'], 4096)
        error = self.refused(pictured(4097), 'limit-picture')
        self.assertEqual((error.numbers['limit'], error.numbers['found'], error.where), (4096, 4097, 'picture 0 "wide"'))
        self.assertIn('4097 by 1', str(error))

    def test_the_files_bytes(self):
        data = box_model()
        model_file.read(data, dict(bytes=len(data)))
        error = self.refused(data, 'limit-bytes', bytes=len(data) - 1)
        self.assertEqual((error.numbers['limit'], error.numbers['found']), (len(data) - 1, len(data)))
        # the real limit, on a file one byte over it: refused from its size before it is read
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'large.glb'
            with open(path, 'wb') as f:
                f.truncate(model_file.FILE_BYTES + 1)
            with mock.patch.object(Path, 'read_bytes', side_effect=AssertionError('read')):
                error = self.refused(path, 'limit-bytes')
            self.assertEqual((error.numbers['limit'], error.numbers['found']), (256 << 20, (256 << 20) + 1))

    def test_the_readers_own_memory_is_bounded_before_reading(self):
        data = box_model()
        with mock.patch.object(model_file, 'WORK_BYTES', 1000), self.no_arrays():
            self.refused(data, 'work')
        g = one_triangle()
        g.doc['accessors'][0].pop('bufferView')
        g.doc['accessors'][0]['count'] = model_file.MAX_ACCESSOR + 3
        with self.no_arrays():
            self.refused(g.data(), 'accessor')          # (an accessor with no buffer would be made of zeros)


if __name__ == '__main__':
    unittest.main()
