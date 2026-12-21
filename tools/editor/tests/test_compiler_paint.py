"""A saved paint record belongs to one copy. Both Builds consume the same lowered ground numbers."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import compiler  # noqa: E402
from asset_pins import Pins  # noqa: E402
from editor_fixtures import codes, document, made, refused, scene  # noqa: E402
import frac_walls  # noqa: E402
import ground  # noqa: E402
import looks  # noqa: E402
import native_copy  # noqa: E402
import surface_paint  # noqa: E402


def patch(serial=1):
    numbers = dict(shape='patch', free=1, x0=0, y0=0, x1=768, y1=768, z0=-2, z1=4,
                   look=dict(mesh=surface_paint.MESH, material=surface_paint.MATERIAL, measure=1),
                   mapping=dict(surfaces=dict(top=dict(mode='size', u=256, v=256, world=True))))
    generated = dict(kind='ground', version=5, ground=numbers)
    return made(generated, name='XComLevelActor_1', serial=serial, at=(120.125 + 768 * (serial - 1), 1100, 0))


def painted():
    stroke = dict(op='paint', layer='earth', shape='ellipse', size=[192, 192], turn=0, strength=1, hardness=0.5,
                  seed=42, paths=[[[0, 0], [384, 600], [768, 768]]], clip=dict(bounds=[0, 0, 768, 768]))
    return dict(patch(), surfacePaint=surface_paint.record([stroke]))


def compile_patches(pieces, version=25):
    donor = scene()
    donor['objects'][0]['materials'] = [surface_paint.MATERIAL]
    donor['meshes']['m']['name'] = surface_paint.MESH
    return compiler.compile_project(document(added=pieces, schemaVersion=version), donor)


class CompilePaint(unittest.TestCase):
    def test_tiled_palette_uses_one_capture_and_refuses_a_missing_source(self):
        piece = painted()
        piece['generated']['ground']['look'] = dict(mesh=surface_paint.ROCK_MESH, material=surface_paint.ROCK, measure=1)
        source = dict(asset='sand', revision=2)
        piece['surfacePaint'] = surface_paint.record(piece['surfacePaint']['surfaces'][0]['strokes'],
            material=surface_paint.ROCK, sources=dict(earth=source))
        donor = scene()
        donor['objects'][0]['materials'] = [surface_paint.ROCK]
        donor['meshes']['m']['name'] = surface_paint.ROCK_MESH
        doc = document(added=[piece], schemaVersion=26)
        spec, report = compiler.compile_project(doc, donor)
        self.assertFalse(spec)
        error, = report['errors']
        self.assertEqual(error['code'], 'surface-paint')
        self.assertIn('sand', error['message'])
        self.assertFalse(report['leftOut'])
        pins = Pins(None)
        pins.rows = [dict(kind='material', id='sand', state='ok', revision=3, digest='ab' * 32)]
        pins.material = Mock(return_value=dict(record={}, digest='ab' * 32))
        spec, report = compiler.compile_project(doc, donor, assets=pins)
        self.assertTrue(report['ok'], refused(report))
        lowered, = compiler.native_split(compiler.stream_only(spec))[1]['copies']
        numbers = lowered['generated']['ground']
        self.assertEqual(numbers['paintMaterials'], dict(earth=dict(asset='sand', revision=3, digest='ab' * 32)))
        self.assertEqual(numbers['surfacePaint'], piece['surfacePaint'])
        self.assertNotIn('paintMaterials', piece['generated']['ground'])

    def test_native_copy_keeps_every_control_on_only_the_painted_patch(self):
        pieces = [painted(), patch(2)]
        original = copy.deepcopy(pieces)
        spec, report = compile_patches(pieces)
        self.assertTrue(report['ok'], refused(report))
        self.assertFalse(refused(report))
        self.assertEqual(pieces, original)
        _, native = compiler.native_split(compiler.stream_only(spec))
        for bake in (False, True):
            with self.subTest(bake=bake):
                edit = native_copy.edit_state(Path('input.upk'), Path('out'), 'Test', json.loads(json.dumps(native)),
                                              bake=bake)
                self.assertTrue(edit.has_edit())
                painted_copy, other = edit.copies
                self.assertNotIn('surfacePaint', painted_copy)
                self.assertNotIn('surfacePaint', other['generated']['ground'])
                self.assertNotIn('materialSlots', painted_copy)
                request = painted_copy['generated']
                self.assertEqual(request['version'], 3)
                self.assertEqual(request['ground']['mappingOrigin']['top'], [120.125, 1100])
                self.assertEqual(request['ground']['surfacePaint'], original[0]['surfacePaint'])
                outputs = [ground.build(frac_walls.check(looks.resolved(c['generated']))['ground'])
                           for c in edit.copies]
                self.assertEqual(outputs[0]['solids'], outputs[1]['solids'])
                self.assertEqual(outputs[0]['mesh']['kdop'], outputs[1]['mesh']['kdop'])
                self.assertEqual([o['counts']['vertices'] for o in outputs], [561, 20])
                self.assertEqual([o['mesh']['lods'][0]['colours'][0][2] for o in outputs], [0, 255])

    def test_legacy_plain_records_keep_their_build(self):
        def request(version):
            spec, report = compile_patches([patch()], version)
            self.assertFalse(refused(report))
            return compiler.native_split(compiler.stream_only(spec))[1]['copies']
        self.assertEqual(request(24), request(25))

    def test_unsupported_inputs_refuse_the_build_without_mutating_the_source(self):
        moved = painted()
        moved['generated']['ground']['surfacePaint'] = moved.pop('surfacePaint')
        changed = painted()
        changed['generated']['ground']['materials'] = dict(top=dict(material=dict(game='Pkg.Other')))
        for piece, schema in [(painted(), 24), (moved, 25), (changed, 25), (dict(painted(), surfacePaint=None), 25)]:
            before = copy.deepcopy(piece)
            with self.subTest(version=schema, bad=piece):
                spec, report = compile_patches([piece], schema)
                self.assertFalse(spec)
                self.assertIn('surface-paint', codes(report))
                self.assertEqual(piece, before)

    def test_a_draw_limit_keeps_the_document_recoverable_and_never_drops_the_floor(self):
        piece = painted()
        piece['surfacePaint']['surfaces'][0]['strokes'][0]['size'] = [0.01, 0.01]
        surface_paint.validate_document(document(added=[piece], schemaVersion=25))
        spec, report = compile_patches([piece, patch(2)])
        self.assertFalse(spec)
        error, = report['errors']
        self.assertEqual(error['code'], 'surface-paint')
        self.assertIn('vertices', error['message'])
        self.assertIn('added[0]', error['message'])
        self.assertFalse(report['leftOut'])
