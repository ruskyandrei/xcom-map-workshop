"""A placed model's mesh (model_mesh.py, model_charts.py, made_model.py; the asset library plan, 6.3 and 6.4): its
tangents read from the file or derived, smooth where the surface and its texture run on and split where the
handedness flips, an asymmetric normal map against a reference with exported tangents under a mirrored node and a
mirrored placement; its corners joined only where everything the mesh keeps of them is the same (hard edges, seams
and backs apart), the indices, sections and collision triangles made together, the made shapes' own meshes as they
were; its light charts by the second texture coordinates, the first set's islands joined through shared edges, or
split, each refusal said, checked again after rounding. Every model is made in code."""
import hashlib
import math
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fixtures import Glb, box_arrays, box_model  # noqa: E402
import asset_model  # noqa: E402
import frac_slab  # noqa: E402
import gen_mesh  # noqa: E402
import made_mesh  # noqa: E402
import made_model  # noqa: E402
import made_shell  # noqa: E402
import model_charts  # noqa: E402
import model_file  # noqa: E402
import model_mesh  # noqa: E402

FLOAT = 5126


def geo_of(data, **record):
    return asset_model.geometry(dict(dict(size=1, pivot=[0, 0, 0], collision=dict(mode='none')), **record), data)


def quad(g, pos, uv, nrm=None, tangents=None, uv2=None, material=None, idx=(0, 1, 2, 0, 2, 3)):
    more = {}
    if tangents is not None:
        more['TANGENT'] = g.accessor(tangents, 'VEC4')
    if uv2 is not None:
        more['TEXCOORD_1'] = g.accessor(uv2, 'VEC2')
    return g.mesh(pos, list(idx), nrm or [(0, 0, 1)] * len(pos), uv, material, more=more)


def one(mesh_maker, **node):
    g = Glb()
    g.scene([g.node(mesh_maker(g), name='Part', **node)])
    return g.data()


QUAD = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
QUAD_UV = [(0, 1), (1, 1), (1, 0), (0, 0)]           # (u along +x, v down the picture: up the quad is v falling)


def built(geo, scale=(1, 1, 1), density=0.2, charts='auto'):
    out = made_model.build(geo, list(scale), density, 'none', None, None, None, None, charts)
    lod = out['mesh']['lods'][0]
    return out, lod


def world_normal(texel, tangent, sign, normal):
    """The world normal a game material makes of a normal-map texel (glTF's convention, -1..1) with the mesh's tangent
    frame: the green turned round as material_make writes it, the binormal sign * cross(normal, tangent)."""
    t, n = np.asarray(tangent, float), np.asarray(normal, float)
    b = sign * np.cross(n, t)
    v = texel[0] * t - texel[1] * b + texel[2] * n
    return v / np.linalg.norm(v)


def unpacked(b):
    return (np.frombuffer(b[:3], np.uint8).astype(float) - 127.5) / 127.5, 1.0 if b[3] == 0xFF else -1.0


class Tangents(unittest.TestCase):
    def frames_of(self, data, scale=(1, 1, 1)):
        geo = geo_of(data)
        p = made_model.placed(geo, list(scale))
        return p, model_mesh.frames(p)

    def test_an_asymmetric_normal_map_matches_the_exported_tangents_reference(self):
        # the reference: glTF's tangent space on the quad is T = +x, bitangent (up the picture) = +y, w = +1
        exported = [(1, 0, 0, 1)] * 4
        for texel in ((0.6, 0.0, 0.8), (0.0, 0.6, 0.8), (0.48, -0.36, 0.8)):
            want_file = np.array([texel[0], texel[1], texel[2]])          # (T, B, N are the file's x, y, z here)
            for node, mirror_x in (({}, 1), (dict(scale=[-1, 1, 1]), -1)):
                for scale in ((1, 1, 1), (-1, 1, 1)):
                    with self.subTest(texel=texel, node=node, scale=scale):
                        want = want_file * [mirror_x, 1, 1]               # (the node's mirror)
                        want = np.array([want[0], want[2], want[1]]) * [scale[0], 1, 1]     # (the frame, the placement)
                        want /= np.linalg.norm(want)
                        for tangents in (exported, None):
                            p, f = self.frames_of(one(lambda g: quad(g, QUAD, QUAD_UV, tangents=tangents), **node), scale)
                            for t in range(2):
                                for k in range(3):
                                    got = world_normal(texel, f['tangent'][t, k], f['sign'][t, k], p['normals'][t, k])
                                    self.assertTrue(np.allclose(got, want, atol=1e-6), (tangents is None, got, want))

    def test_the_files_tangents_are_read_and_turned_as_directions(self):
        p, f = self.frames_of(one(lambda g: quad(g, QUAD, QUAD_UV, tangents=[(1, 0, 0, -1)] * 4)))
        self.assertTrue(p['given']['tangents'].all())
        self.assertTrue(np.allclose(f['tangent'], [1, 0, 0]))
        self.assertTrue((f['sign'] == -1).all())                         # (the file's w, as it says)
        p, f = self.frames_of(one(lambda g: quad(g, QUAD, QUAD_UV, tangents=[(1, 0, 0, -1)] * 4)), (1, -2, 1))
        self.assertTrue((f['sign'] == 1).all())                          # (a mirroring placement turns it)

    def test_derived_tangents_are_smooth_across_a_curve_and_split_where_handedness_flips(self):
        # a strip bent in two, its normals smooth along the bend and its texture running on across it
        pos = [(0, 0, 0), (1, 0, 0), (1, 1, 0.5), (0, 1, 0.5), (1, 2, 0), (0, 2, 0)]
        nrm = [(0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1)]
        uv = [(0, 1), (1, 1), (1, 0.5), (0, 0.5), (1, 0), (0, 0)]
        data = one(lambda g: quad(g, pos, uv, nrm, idx=(0, 1, 2, 0, 2, 3, 3, 2, 4, 3, 4, 5)))
        p, f = self.frames_of(data)
        shared = f['tangent'][1, 1], f['tangent'][2, 0]          # (corner (1, 1, .5) of the first and second faces)
        self.assertTrue(np.allclose(*shared))
        # a quad whose two halves are mapped mirror-wise: the shared edge's corners keep two signs
        uv = [(0, 0), (1, 0), (0, 0), (1, 0)]
        pos = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (2, 0, 0)]
        mirrored = one(lambda g: g.mesh([(0, 0, 0), (1, 0, 0), (1, 1, 0), (2, 1, 0), (2, 0, 0)], [0, 1, 2, 1, 4, 3, 1, 3, 2],
                                         [(0, 0, 1)] * 5, [(0, 1), (1, 1), (1, 0), (0, 0), (0, 1)]))
        p, f = self.frames_of(mirrored)
        self.assertEqual(sorted({float(v) for v in f['sign'].reshape(-1)}), [-1.0, 1.0])
        out, lod = built(geo_of(mirrored))
        signs = {v[1][3] for v in lod['vertices']}
        self.assertEqual(signs, {0x00, 0xFF})
        del uv, pos


class Joining(unittest.TestCase):
    def test_a_box_keeps_its_hard_edges_and_a_flat_quad_shares_its_corners(self):
        out, lod = built(geo_of(box_model(pictures=False)))
        self.assertEqual((out['counts']['corners'], out['counts']['vertices']), (36, 24))
        out, lod = built(geo_of(one(lambda g: quad(g, QUAD, QUAD_UV))))
        self.assertEqual(out['counts']['vertices'], 4)

    def test_a_back_drawn_twice_and_a_texture_seam_stay_apart(self):
        def two_sided(g):
            back = [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]
            return g.mesh(QUAD + back, [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7], [(0, 0, 1)] * 4 + [(0, 0, -1)] * 4,
                          QUAD_UV + [(1, 1), (1, 0), (0, 0), (0, 1)])
        out, lod = built(geo_of(one(two_sided)))
        self.assertEqual(out['counts']['vertices'], 8)

        def seam(g):         # (two quads meeting along x = 1, their texture cut there)
            pos = QUAD + [(1, 0, 0), (2, 0, 0), (2, 1, 0), (1, 1, 0)]
            return g.mesh(pos, [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7], [(0, 0, 1)] * 8,
                          [(0, 1), (0.4, 1), (0.4, 0), (0, 0), (0.6, 1), (1, 1), (1, 0), (0.6, 0)])
        out, lod = built(geo_of(one(seam)))
        self.assertEqual(out['counts']['vertices'], 8)

    def test_indices_sections_and_collision_triangles_are_the_placed_triangles(self):
        g = Glb()
        m1, m2 = g.material('A'), g.material('B')
        pos, nrm, uv, idx = box_arrays((1, 1, 1))
        g.scene([g.node(g.mesh(pos, idx[:18], nrm, uv, m1), name='Top'),
                 g.node(g.mesh(pos, idx[18:], nrm, uv, m2), name='Bottom')])
        geo = geo_of(g.data())
        out, lod = built(geo, (1, -1, 1))
        p = made_model.placed(geo, [1, -1, 1])
        indices = lod['indices'][1]
        self.assertEqual([s['triangles'] for s in lod['sections']], [6, 6])
        for s in lod['sections']:
            mine = indices[s['first']:s['first'] + 3 * s['triangles']]          # (first: an index's place, as made_mesh's)
            self.assertEqual((min(mine), max(mine)), (s['minVertex'], s['maxVertex']))
        self.assertEqual(lod['sections'][1]['minVertex'], lod['sections'][0]['maxVertex'] + 1)   # (no corner in two)
        written = sorted(tuple(sorted(tuple(round(v, 4) for v in lod['positions'][i]) for i in indices[3 * t:3 * t + 3]))
                         for t in range(len(indices) // 3))
        placed = sorted(tuple(sorted(tuple(round(float(v), 4) for v in c) for c in tri)) for tri in p['positions'])
        self.assertEqual(written, placed)
        kdop = out['mesh']['kdop']
        triangles = kdop['triangles'] if isinstance(kdop, dict) and 'triangles' in kdop else None
        if triangles is not None:
            self.assertEqual(sorted(tuple(t[:3]) for t in triangles), sorted(tuple(indices[3 * t:3 * t + 3])
                                                                          for t in range(len(indices) // 3)))
        # (the front faces: each written triangle's winding against its corners' normals, UE3's rule)
        for t in range(len(indices) // 3):
            a, b, c = (np.array(lod['positions'][i]) for i in indices[3 * t:3 * t + 3])
            n = sum(unpacked(lod['vertices'][i][1])[0] for i in indices[3 * t:3 * t + 3])
            self.assertLess(float(np.dot(np.cross(b - a, c - a), n)), 0)

    def test_a_layouts_count_is_what_the_mesh_writes_or_more(self):
        geo = geo_of(box_model(pictures=False))
        lay = made_model.layout(geo, [1, 1, 1], 0.2)
        out, lod = built(geo)
        self.assertGreaterEqual(lay['counts']['vertices'], out['counts']['vertices'])
        self.assertEqual(lay['counts']['corners'], 36)

    def test_the_made_shapes_own_meshes_are_as_they_were(self):
        # (made_mesh.assemble is not the models' any more: its output for a made shape's faces stays byte for byte)
        faces = made_mesh.Faces()
        faces.chart('a', 2.0, 1.0)
        faces.add([(0, 0, 0), (96, 0, 0), (96, 0, 64), (0, 0, 64)], (0, -1, 0), 0, 0, [(0, 0), (1, 0), (1, 1), (0, 1)],
                  'a', [(0, 0), (2, 0), (2, 1), (0, 1)])
        faces.add([(0, 0, 64), (96, 0, 64), (96, 32, 64)], (0, 0, 1), 1, 0, [(0, 0), (1, 0), (1, 1)], 'a',
                  [(0, 0), (1, 0), (1, 1)], normals=[(0, 0, 1), (0, 0.6, 0.8), (0, 0, 1)])
        template = frac_slab.two_channels(made_shell.default_template())
        out = made_mesh.assemble(faces, [dict(centre=(0, 0, 0), neighbours=[], dims=[])], template, made_shell.RECIPE,
                                 b'\x01' * 16, slots=2, what='a test')
        digest = hashlib.sha256(gen_mesh.write(dict(out['mesh'], bodySetup=0), 0)).hexdigest()
        self.assertEqual(digest, MADE_DIGEST)


MADE_DIGEST = 'c3d8895e3b538157cd654965a7d716d73ac24a20f468934b65e806e46e35db8e'   # (made_mesh as on main: unchanged by L1c)


class Charts(unittest.TestCase):
    def test_the_second_texture_coordinates_serve_where_they_are_whole(self):
        data = one(lambda g: quad(g, QUAD, QUAD_UV, uv2=[(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]))
        lay = made_model.layout(geo_of(data), [1, 1, 1], 0.2)
        self.assertEqual((lay['charts']['method'], lay['charts']['count']), ('second', 1))
        # (one mesh instanced twice: its second coordinates overlap across the two, each a part of its own: they serve)
        g = Glb()
        mesh = quad(g, QUAD, QUAD_UV, uv2=[(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)])
        g.scene([g.node(mesh, name='A'), g.node(mesh, name='B', translation=[3, 0, 0])])
        lay = made_model.layout(geo_of(g.data()), [1, 1, 1], 0.2)
        self.assertEqual((lay['charts']['method'], lay['charts']['count']), ('second', 2))
        out, _ = built(geo_of(g.data()))
        self.assertEqual(out['charts']['method'], 'second')

    def test_second_coordinates_that_overlap_or_are_partial_are_said_and_the_first_set_serves(self):
        stacked = one(lambda g: quad(g, QUAD, QUAD_UV, uv2=[(0, 0), (1, 0), (1, 1), (1, 1)]))
        lay = made_model.layout(geo_of(stacked), [1, 1, 1], 0.2)
        self.assertEqual(lay['charts']['method'], 'first')
        self.assertIn('no area', lay['charts']['tried'][0][1])
        overlapping = one(lambda g: quad(g, QUAD, QUAD_UV, uv2=[(0, 0), (1, 0), (1, 1), (0.2, 0.9)], idx=(0, 1, 2, 0, 1, 3)))
        lay = made_model.layout(geo_of(overlapping), [1, 1, 1], 0.2, None, 'second')
        self.assertEqual(lay['charts']['method'], 'first')
        self.assertIn('light-charts-fallback', [n['code'] for n in lay['charts']['notes']])
        g = Glb()
        g.scene([g.node(quad(g, QUAD, QUAD_UV, uv2=[(0, 0), (1, 0), (1, 1), (0, 1)]), name='A'),
                 g.node(quad(g, QUAD, QUAD_UV), name='B', translation=[3, 0, 0])])
        lay = made_model.layout(geo_of(g.data()), [1, 1, 1], 0.2)
        self.assertEqual(lay['charts']['method'], 'first')
        self.assertIn('2 of its 4 triangles', lay['charts']['tried'][0][1])

    def test_islands_join_only_through_a_shared_edge(self):
        # two triangles touching at one corner, at one texture coordinate there: two islands (the proof's one)
        pos = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)]
        uv = [(0.5, 0.5), (1, 0.5), (0.5, 0), (0, 0.5), (0.5, 1)]
        data = one(lambda g: g.mesh(pos, [0, 1, 2, 0, 3, 4], [(0, 0, 1)] * 5, uv))
        model = model_file.read(data)
        self.assertEqual(model_file.islands(model)[1], 1)
        island, count = model_charts.edge_islands(model['positions'], model['uvs'], model['part'])
        self.assertEqual(count, 2)
        lay = made_model.layout(geo_of(box_model(pictures=False)), [1, 1, 1], 0.2)
        self.assertEqual((lay['charts']['method'], lay['charts']['count']), ('first', 6))

    def test_tiled_stacked_mirrored_and_missing_texture_coordinates(self):
        tiled = one(lambda g: quad(g, QUAD, [(0, 3), (3, 3), (3, 0), (0, 0)]))
        lay = made_model.layout(geo_of(tiled), [1, 1, 1], 0.2)
        self.assertEqual((lay['charts']['method'], lay['charts']['split']), ('first', 0))
        # (two halves joined along their middle and mapped onto one half of the picture, mirror-wise: one island over
        # itself, split)
        mirrored = one(lambda g: g.mesh([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (2, 0, 0), (2, 1, 0)],
                                        [0, 1, 2, 0, 2, 3, 1, 4, 5, 1, 5, 2], [(0, 0, 1)] * 6,
                                        [(0, 1), (1, 1), (1, 0), (0, 0), (0, 1), (0, 0)]))
        lay = made_model.layout(geo_of(mirrored), [1, 1, 1], 0.2)
        self.assertEqual((lay['charts']['method'], lay['charts']['split']), ('first', 1))
        self.assertIn('light-charts-split', [n['code'] for n in lay['charts']['notes']])
        out, _ = built(geo_of(mirrored))
        self.assertEqual(out['counts']['triangles'], 4)
        g = Glb()
        pos, nrm, _, idx = box_arrays((1, 1, 1))
        g.scene([g.node(g.mesh(pos, idx, nrm), name='Bare')])
        lay = made_model.layout(geo_of(g.data()), [1, 1, 1], 0.2)
        self.assertEqual((lay['charts']['method'], lay['charts']['count']), ('first', 6))
        self.assertEqual(lay['charts']['split'], 1)                 # (its one island of no area, split by direction)
        lay = made_model.layout(geo_of(box_model(pictures=False)), [1, 1, 1], 0.2, None, 'split')
        self.assertEqual((lay['charts']['method'], lay['charts']['count']), ('split', 6))

    def test_the_packed_coordinates_are_read_again_after_rounding(self):
        tri = np.array([[[0.1, 0.1], [0.4, 0.1], [0.1, 0.4]], [[0.6, 0.6], [0.9, 0.6], [0.6, 0.9]]])
        self.assertEqual(model_charts.check(tri, (64, 64)), ([], 0))
        over = np.array([tri[0], tri[0] + 0.05])
        self.assertEqual([q['code'] for q in model_charts.check(over, (64, 64))[0]], ['overlap'])
        self.assertEqual([q['code'] for q in model_charts.check(tri + 0.2, (64, 64))[0]], ['outside'])
        lost = tri.copy()
        lost[1, 0, 0] = np.nan
        self.assertEqual([q['code'] for q in model_charts.check(lost, (64, 64))[0]], ['lost'])
        # (a sliver of some area rounded to none is counted, not refused: it is lit along its line)
        sliver = np.array([[[0.5, 0.5], [0.9, 0.5], [0.7, 0.5 + 1e-7]]])
        self.assertEqual(model_charts.check(sliver, (1022, 1022)), ([], 1))
        # (touching along an edge is no overlap)
        self.assertFalse(model_charts.overlapping(np.array([[[0, 0], [4, 0], [0, 4]], [[4, 0], [4, 4], [0, 4]]]),
                                                  0.05).any())

    def test_a_face_too_large_for_the_lightmap_is_named_with_what_to_do(self):
        big = one(lambda g: quad(g, [(0, 0, 0), (100, 0, 0), (100, 100, 0), (0, 100, 0)], QUAD_UV))
        with self.assertRaises(made_model.ModelBuildError) as refused:
            made_model.layout(geo_of(big), [1, 1, 1], 1.0)
        self.assertEqual(refused.exception.code, 'model-lightmap')
        self.assertIn('cut that face', str(refused.exception))


if __name__ == '__main__':
    unittest.main()
