"""The measured three-layer permutation and the separation of its editable references and Build pins."""
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fixtures  # noqa: E402,F401
import custom_materials  # noqa: E402
import paint_tiles  # noqa: E402
import surface_paint as paint  # noqa: E402


def tiled(sources):
    shape = dict(free=1, shape='patch', x0=0, y0=0, x1=768, y1=768, z0=-2, z1=4,
                 look=dict(mesh=paint.ROCK_MESH, material=paint.ROCK, measure=1))
    op = dict(op='fill', layer='leaves', clip=dict(bounds=[0, 0, 768, 768]))
    shape['surfacePaint'] = paint.record([op], paint.ROCK, sources=sources)
    return dict(generated=dict(kind='ground', version=3, ground=shape))


class TiledPaint(unittest.TestCase):
    def test_exact_recipes_and_sources(self):
        for sources in ({}, dict(earth=dict(asset='sand', revision=1))):
            piece = tiled(sources)
            generated = piece['generated']
            record = generated['ground']['surfacePaint']
            paint.validate(record, generated)
            self.assertEqual(paint.sample(record, 20, 24)['green'], 255)
            self.assertEqual(custom_materials.wanted([piece]), bool(sources))
            palette = record['surfaces'][0]['palette']
            for change in (dict(recipe=dict(id='env-forest-ground', version=True)),
                           dict(layers=palette['layers'][::-1]), dict(mode='native')):
                record['surfaces'][0]['palette'] = dict(palette, **change)
                with self.assertRaises(ValueError):
                    paint.validate(record, generated)
        for ref in (None, dict(game='Foo.Bar'), dict(file='x.png'), dict(asset='sand', revision=0),
                    dict(asset='sand', revision=1, export=9), dict(asset='../sand', revision=1)):
            with self.assertRaises(ValueError):
                tiled(dict(grass=ref))

    def test_custom_bindings_take_both_normals_and_share_by_content(self):
        sources = {k: dict(asset=k, revision=1) for k in ('earth', 'grass', 'leaves')}
        piece = tiled(sources)
        custom = custom_materials.CustomMaterials(None)
        with self.assertRaisesRegex(ValueError, 'capture'):
            custom.rows(None, None, 10, 20, [piece])
        custom.assets = Mock()
        custom.assets.material.side_effect = lambda aid: dict(record={}, files={}, digest=aid)
        pins = {k: dict(v, digest=k) for k, v in sources.items()}
        twin = tiled(sources)
        for item in (piece, twin):
            item['generated']['ground']['paintMaterials'] = pins
        custom.texture = Mock(side_effect=lambda g, group, net, aid, role, t: (net + 10, 1))
        with (patch('material_source.find', return_value=2), patch('paint_tiles.check_material'),
              patch('material_pictures.textures', return_value=dict(Diffuse={}, Normal={})),
              patch('custom_materials.material_make_name'), patch('paint_tiles.instance_data', return_value=b'') as data,
              patch('material_recipe.write', return_value=60)):
            self.assertEqual(custom.rows(None, None, 10, 20, [piece, twin]), 6)
        self.assertEqual(custom.texture.call_count, 5)
        data.assert_called_once()
        self.assertEqual(data.call_args.args[-1], dict(Dirt=30, Dirt_Normal=31, Grass=32, Leaves=33, Leaves_Normal=34))
        self.assertEqual(piece['materialSlots'], twin['materialSlots'])
        self.assertEqual(piece['materialSlots'][0]['slot'], 1)
        self.assertEqual(custom.report()['shared']['instances'], 1)

    def test_instance_checks_both_sets_of_texture_bindings(self):
        p = Mock()
        paths = {20: paint.ROCK, 21: paint_tiles.PHYS, 22: paint_tiles.ROOT}
        paths.update(enumerate(paint_tiles.COMPILED))
        p.name.side_effect = paths.get
        p.cls.return_value = 'MaterialInstanceConstant'
        p.own.side_effect = lambda mat, field: {'Parent': 22, 'PhysMaterial': 21}[field]
        base = struct.pack('<4I', *[int(paint_tiles.BASE_ID[j:j+8], 16) for j in range(0, 32, 8)])
        with (patch('material_programs.shader_key', return_value=('instance', base, [('Rock_DifNrm', False, False)], 20)),
              patch('material_facts.parameters', return_value=dict(textures=paint_tiles.TEXTURES)),
              patch('materials.resource_textures', return_value=list(range(7))) as refs):
            paint_tiles.check_material(p, 20)
            refs.return_value = list(range(6))
            with self.assertRaisesRegex(ValueError, 'compiled'):
                paint_tiles.check_material(p, 20)
