"""Version 1 surface records, swept coverage and compact ground through native readback."""
import copy
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fixtures  # noqa: E402,F401
import frac_walls  # noqa: E402
import gen_mesh  # noqa: E402
import ground  # noqa: E402
import looks  # noqa: E402
import paint_mesh  # noqa: E402
import surface_paint as paint  # noqa: E402

LOOK = dict(mesh=paint.MESH, material=paint.MATERIAL, measure=1)
PATCH = dict(free=1, shape='patch', x0=0, y0=0, x1=768, y1=768, z0=-2, z1=4, look=LOOK)
GENERATED = dict(kind='ground', version=5, ground=PATCH)
RESOLVED = dict(PATCH, look=looks.resolve('ground', LOOK))
CLIP = dict(bounds=[0, 0, 768, 768])


def brush(**changes):
    op = dict(op='paint', layer='earth', shape='ellipse', size=[192, 192], turn=0, seed=42,
              paths=[[[384, 384]]], strength=1, hardness=0.5, clip=CLIP)
    op.update(changes)
    if op['op'] == 'erase':
        del op['layer']
    return op


def fill(layer='earth', clip=CLIP):
    return dict(op='fill', layer=layer, clip=clip)


def native(out):
    raw = gen_mesh.write(out['mesh'], 0)
    return gen_mesh.read_native(raw, 0, len(raw))


class SurfaceReader(unittest.TestCase):
    def test_the_donor_binding_is_checked_again_after_staging(self):
        p = Mock()
        p.name.side_effect = {1: paint.MESH, 2: paint.MATERIAL, 3: paint.ROOT, 4: 'Other.Holder'}.get
        p.cls.return_value = 'MaterialInstanceConstant'
        p.effective.return_value = b'Materials'
        p.refs.return_value = [2]
        p.own.return_value = 3
        base = struct.pack('<4I', *(int(paint.BASE_ID[i:i + 8], 16) for i in range(0, 32, 8)))
        with patch('material_programs.shader_key', return_value=('root', base, [], 3)) as shader, \
                patch('material_facts.parameters', return_value=dict(textures=paint.TEXTURES)) as parameters:
            frac_walls.check_ground_paint(p, 10, 1, {})
            for mesh, extra in [(4, {}), (1, dict(materialSlots=[dict(slot=0)]))]:
                with self.assertRaisesRegex(ValueError, 'original'):
                    frac_walls.check_ground_paint(p, 10, mesh, extra)
            for refs in ([], [0], [4], [4, 2]):
                p.refs.return_value = refs
                with self.assertRaisesRegex(ValueError, 'slot 0'):
                    frac_walls.check_ground_paint(p, 10, 1, {})
            p.refs.return_value = [2]
            parameters.return_value = dict(textures=dict(paint.TEXTURES, Mid_Diffuse='Other.Picture'))
            with self.assertRaisesRegex(ValueError, 'textures'):
                frac_walls.check_ground_paint(p, 10, 1, {})
            for wrong in [('instance', base, [], 3), ('root', bytes(16), [], 3), ('root', base, ['on'], 3)]:
                shader.return_value = wrong
                with self.assertRaisesRegex(ValueError, 'shader'):
                    frac_walls.check_ground_paint(p, 10, 1, {})

    def test_native_palette_only_on_the_verified_free_patch(self):
        record = paint.record([brush()])
        self.assertEqual(paint.check_target(GENERATED), [0, 0, 768, 768])
        paint.validate(record, GENERATED)
        paint.validate(record, dict(GENERATED, version=3, ground=RESOLVED))
        for bad in [dict(GENERATED, kind='fracSlab'), dict(GENERATED, version=4), None]:
            with self.subTest(target=bad), self.assertRaises(ValueError):
                paint.validate(record, bad)
        stale = dict(RESOLVED['look'], recipe=dict(RESOLVED['look']['recipe'], slot=1))
        stale_uv = dict(RESOLVED['look'], recipe=dict(RESOLVED['look']['recipe'], uv={}))
        for change in [dict(shape='block'), dict(shape='ramp'), dict(free=True), dict(plain=True), dict(look='earth'),
                       dict(look=dict(LOOK, measure=True)), dict(look=dict(LOOK, mesh='Pkg.Other')),
                       dict(look=stale), dict(look=stale_uv),
                       dict(look=dict(LOOK, material='EarthElevation.Materials.GroundForest_Dirt')),
                       dict(x0=float('inf')), dict(y1=-1), dict(materials={'top': {'material': {'game': 'Pkg.Other'}}})]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                paint.validate(record, dict(GENERATED, ground=dict(PATCH, **change)))

    def test_palette_details_are_pinned_and_not_shared(self):
        s = brush()
        first, second = paint.record([s]), paint.record([s])
        top = first['surfaces'][0]
        top['palette']['layers'][0]['slot'] = 'Bottom_Diffuse'
        top['strokes'][0]['paths'][0][0][0] = 9
        self.assertEqual(second['surfaces'][0]['strokes'][0]['paths'][0][0][0], 384)
        paint.validate(second, GENERATED)
        for bad in [first, dict(second, version=True), dict(second, extra=1), dict(second, surfaces=[]),
                    dict(second, surfaces=second['surfaces'] * 2), paint.record([]), None]:
            with self.subTest(value=bad), self.assertRaises(ValueError):
                paint.validate(bad, GENERATED)
        second['surfaces'][0]['palette']['recipe']['version'] = True
        with self.assertRaises(ValueError):
            paint.validate(second, GENERATED)

    def test_malformed_strokes_are_rejected_at_the_source_and_lowered_boundary(self):
        for bad in [dict(fill(), paths=[]), dict(brush(op='erase'), layer='grass'), brush(strength=float('nan')),
                    brush(hardness=True), brush(hardness=-0.1), brush(size=[0, 2]), brush(turn=float('inf')),
                    brush(turn=10 ** 309), brush(seed=-1), brush(seed=2 ** 32), brush(seed=0.5), brush(shape='rectangle'),
                    brush(paths=[]), brush(paths=[[]]), brush(paths=[[[False, 2]]]), brush(paths=[[[1, 2, 3]]]),
                    brush(paths=[[[float('nan'), 0]]]), brush(clip=dict(bounds=[0, 1, 0, 10])),
                    brush(layer='leaves'), brush(extra=True), dict(op='reset'), None]:
            data = paint.record([brush(), bad])
            with self.subTest(stroke=bad):
                with self.assertRaisesRegex(ValueError, 'stroke 2'):
                    paint.validate(data, GENERATED)
                with self.assertRaisesRegex(ValueError, 'stroke 2'):
                    ground.check_free(dict(RESOLVED, surfacePaint=data))

    def test_document_owner_and_location(self):
        record = paint.record([fill()])
        piece = dict(generated=GENERATED, surfacePaint=record, components=['Mesh'])
        paint.validate_document(dict(added=[piece], overrides=[]))
        paint.validate_document(dict(pieces=[piece]))
        for doc in [dict(overrides=[piece]), dict(surfacePaint=record), dict(added=[dict(piece, template={})]),
                    dict(pieces=[dict(piece, kind='effect')]), dict(pieces=[dict(piece, surfacePaint=None)]),
                    dict(pieces=[dict(piece, components=[''])]), dict(added=[dict(piece, components=['A', 'B'])]),
                    dict(added=[dict(generated=dict(GENERATED, surfacePaint=record))]),
                    dict(added=[dict(generated=dict(GENERATED, ground=dict(PATCH, surfacePaint=record)))]),
                    dict(added=[dict(piece, generated=dict(GENERATED, version=3))])]:
            with self.subTest(doc=doc), self.assertRaisesRegex(ValueError, 'surfacePaint'):
                paint.validate_document(doc)

    def test_document_limits_are_aggregate_and_inclusive(self):
        piece = dict(generated=GENERATED, surfacePaint=paint.record([brush(), fill()]), components=['Mesh'])
        doc = dict(added=[piece, copy.deepcopy(piece)])
        size = 2 * len(json.dumps(piece['surfacePaint'], separators=(',', ':')).encode('utf-8'))
        for key, limit in [('MAX_BYTES', size), ('MAX_POINTS', 2), ('MAX_STROKES', 4)]:
            with self.subTest(key=key):
                with patch.object(paint, key, limit):
                    paint.validate_document(doc)
                with patch.object(paint, key, limit - 1), self.assertRaises(ValueError):
                    paint.validate_document(doc)


class SurfaceEvaluation(unittest.TestCase):
    def test_repeated_samples_and_retracing_do_not_accumulate_strength(self):
        sparse = brush(strength=0.5, paths=[[[0, 100], [768, 100]]])
        dense = brush(strength=0.5, paths=[[[x, 100] for x in range(0, 769, 24)] + [[768, 100], [0, 100]]])
        for op in (sparse, dense):
            record = paint.record([op])
            self.assertEqual(paint.red(record, 337.125, 100), 128)
            self.assertEqual(paint.red(record, 337.125, 172), 191)
            self.assertEqual(paint.red(record, 337.125, 196), 255)
            self.assertEqual(paint.red(paint.record([op, op]), 337.125, 100), 64)

    def test_fill_then_erase_targets_the_original_before_quantization(self):
        record = paint.record([brush(), fill(), brush(op='erase', strength=0.25),
                               brush(layer='grass', strength=0.5)])
        self.assertEqual(paint.weights(record, 384, 384), dict(earth=0.375, grass=0.5, original=0.125))
        self.assertEqual(paint.red(record, 384, 384, original=80), 138)
        self.assertEqual(paint.red(record, 0, 0), 0)
        self.assertEqual(paint.red(record, -0.01, 1, original=80), 80)
        self.assertEqual(paint.red(paint.record([fill(), brush(op='erase')]), 384, 384, original=80), 80)

    def test_rotated_ellipse_and_disconnected_paths(self):
        record = paint.record([brush(turn=90, size=[200, 80], hardness=1, paths=[[[100, 100]], [[500, 100]]])])
        self.assertEqual(paint.red(record, 100, 190), 0)
        self.assertEqual(paint.red(record, 145, 100), 255)
        self.assertEqual(paint.red(record, 300, 100), 255)
        self.assertEqual(paint.red(record, 500, 100), 0)
        outside = brush(paths=[[[-4, 400]]])
        self.assertEqual(paint.red(paint.record([outside]), 0, 400), 0)
        self.assertEqual(paint.affected(outside, CLIP['bounds']), [0, 304, 92, 496])


class PaintedPatch(unittest.TestCase):
    def test_readback_retains_original_collision_sides_and_protected_channels(self):
        data = paint.record([brush(paths=[[[0, 0], [768, 768]]])])
        base = ground.build(RESOLVED)
        out = ground.build(dict(RESOLVED, surfacePaint=data))
        old, new = native(base), native(out)
        self.assertEqual(new['bounds'], old['bounds'])
        self.assertEqual(new['kdop'], old['kdop'])
        self.assertEqual(new['bodySetup'], old['bodySetup'])
        for key in ('solids', 'lightmapRect', 'fragments'):
            self.assertEqual(out[key], base[key])
        self.assertEqual(paint_mesh.forecast(data, GENERATED), dict(vertices=561, triangles=1032))
        lod = new['lods'][0]
        self.assertEqual(lod['vertexCount'], 561)
        self.assertEqual(out['counts']['vertices'], 561)
        self.assertEqual(lod['sections'][0]['triangles'], 1032)
        self.assertEqual(lod['sections'][0]['maxVertex'], 560)
        self.assertEqual(set(lod['indices'][1]), set(range(561)))
        for key in ('positions', 'vertices', 'colours'):
            self.assertEqual(lod[key][4:20], old['lods'][0][key][4:20])
        self.assertEqual(lod['indices'][1][-24:], old['lods'][0]['indices'][1][-24:])
        for (x, y, z), (_, n, _), colour in zip(lod['positions'], lod['vertices'], lod['colours']):
            if n[2] == 255:
                self.assertEqual(z, 4)
                self.assertEqual(colour, bytes((0, 0, paint.red(data, x, y), 0)))
        self.assertGreater(len(set(lod['colours'])), 2)
        indices = lod['indices'][1][:-24]
        for i in range(0, len(indices), 3):
            a, b, c = (lod['positions'][k] for k in indices[i:i + 3])
            self.assertLess((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), 0)

    def test_fractional_brush_and_mapping_interpolate_both_uv_channels(self):
        data = paint.record([brush(size=[106.5, 101], turn=19.5, paths=[[[32.25, 65.5]]])])
        shape = dict(RESOLVED, x0=-12.75, y0=-20, mapping=dict(surfaces=dict(top=dict(mode='size', u=240, v=320,
                                                                                   turn=-25))))
        lod = native(ground.build(dict(shape, surfacePaint=data)))['lods'][0]
        original = ground.build(shape)['mesh']['lods'][0]
        self.assertGreater(len(lod['positions']), 20)
        self.assertLess(len(lod['positions']), 561)
        for i, (x, y, z) in enumerate(lod['positions'][20:], 20):
            self.assertEqual(lod['vertices'][i][:2], original['vertices'][0][:2])
            a = (x - shape['x0']) / (shape['x1'] - shape['x0'])
            b = (y - shape['y0']) / (shape['y1'] - shape['y0'])
            for channel in range(2):
                for axis in range(2):
                    u, v, w = (original['vertices'][corner][2][channel][axis] for corner in (0, 1, 3))
                    half = struct.pack('<e', u + a * (v - u) + b * (w - u))
                    self.assertEqual(lod['vertices'][i][2][channel][axis], struct.unpack('<e', half)[0])

    def test_saved_clip_draws_a_hard_boundary_after_growing_the_patch(self):
        data = paint.record([fill()])
        grown = dict(RESOLVED, x0=-96, y1=864, surfacePaint=data)
        out = ground.build(grown)
        lod = native(out)['lods'][0]
        inds = lod['indices'][1][:-24]
        self.assertEqual(out['counts']['vertices'], 32)
        for i in range(0, len(inds), 3):
            tri = inds[i:i + 3]
            x, y = (sum(lod['positions'][k][a] for k in tri) / 3 for a in (0, 1))
            self.assertEqual({lod['colours'][k][2] for k in tri}, {0 if x > 0 and y < 768 else 255})
        self.assertEqual(ground.build(dict(RESOLVED, surfacePaint=data))['counts']['vertices'], 20)

    def test_aligned_hard_dab_has_a_clean_sample_before_empty_space(self):
        data = paint.record([brush(hardness=1)])
        lod = native(ground.build(dict(RESOLVED, surfacePaint=data)))['lods'][0]
        for x, red in [(240, 255), (288, 0), (480, 0), (528, 255)]:
            index = lod['positions'].index((x, 384, 4))
            self.assertEqual(lod['colours'][index][2], red)

    def test_identity_ignores_paint_key_order_and_includes_the_strokes(self):
        data = paint.record([brush()])
        shape = dict(RESOLVED, surfacePaint=data)
        reordered = dict(RESOLVED, surfacePaint=json.loads(json.dumps(data, sort_keys=True)))
        self.assertEqual(ground.mesh_name(shape), ground.mesh_name(reordered))
        self.assertEqual(ground.build(shape), ground.build(reordered))
        self.assertNotEqual(ground.mesh_name(shape), ground.mesh_name(RESOLVED))
        different = dict(RESOLVED, surfacePaint=paint.record([brush(strength=0.25)]))
        self.assertNotEqual(ground.mesh_name(shape), ground.mesh_name(different))
        self.assertNotEqual(ground.build(shape)['mesh']['tail']['guid'], ground.build(different)['mesh']['tail']['guid'])

    def test_large_work_or_ambiguous_geometry_fails_before_drawing(self):
        huge = brush(size=[0.01, 0.01], paths=[[[0, 0], [768, 768]]])
        near = fill(clip=dict(bounds=[0, 0, 768 - 1e-7, 768]))
        long_path = brush(paths=[[[0, 0], [768, 768]] * 4000])
        for op, error in [(huge, 'vertices'), (long_path, 'evaluations'), (near, 'precision')]:
            data = paint.record([op])
            with self.subTest(reason=error), patch.object(ground.made_mesh, 'assemble', side_effect=AssertionError):
                with self.assertRaisesRegex(ValueError, error):
                    paint_mesh.forecast(data, GENERATED)
                with self.assertRaisesRegex(ValueError, error):
                    ground.build(dict(RESOLVED, surfacePaint=data))
