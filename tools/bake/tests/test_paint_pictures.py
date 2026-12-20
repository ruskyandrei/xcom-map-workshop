"""Resolve game brush layers from their holder and mip cache, including independent blend inputs."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fixtures import material_map  # noqa: E402
import paint_pictures as pictures  # noqa: E402
import material_index  # noqa: E402
import material_rows  # noqa: E402
import settings  # noqa: E402
import surface_paint  # noqa: E402


def entry(path, **slots):
    return dict(path=path, holders=[dict(package='Holder')],
                textures=[dict(parameter=key, path='Kit.' + name, format='PF_DXT1', digest=name)
                          for key, name in slots.items()])


class PaintPictures(unittest.TestCase):
    def test_cards_keep_extra_diffuse_inputs_without_repeating_a_primary_or_a_mask(self):
        brick = entry('Kit.Bricks', Diffuse_Base='Red', Normal_Base='Red_NRM',
                      Diffuse_Mod='Yellow', Normal_Mod='Yellow_NRM', Mask='Dirt_Mask')
        trim = entry('Kit.Trim', Diffuse='White', Diffuse_Mod='Red')
        rock = entry('Kit.Other', Diffuse='White', Diffuse_Mod='Yellow')
        self.assertEqual(pictures.swatch(brick), 'Red')
        self.assertTrue(pictures.offered(brick))
        self.assertFalse(pictures.offered(entry('Kit.Mask', Mask='Dirt_Mask', Normal='Noise_NRM')))
        self.assertEqual(pictures.extra_pictures(dict(materials=[brick, trim, rock])), [
            dict(path='Kit.Yellow', name='Yellow', swatch='Yellow', source='Holder', material='Kit.Bricks')])
        self.assertEqual(pictures._normal({'Normal_Base': 'red', 'Normal_Mod': 'yellow'}, 'Diffuse_Mod'), 'yellow')
        self.assertIsNone(pictures._normal({'Normal_Base': 'red'}, 'Diffuse_Mod'))
        self.assertIsNone(pictures._normal({'Normal': 'GEN_MaterialParents.Textures.NormalDev'}, 'Diffuse'))

    def test_native_forest_uses_the_unpainted_top_and_offers_its_other_inputs(self):
        forest = entry(surface_paint.MATERIAL, Botom_Diffuse='Dirt_DIFF', Mid_Diffuse='Grass_DIFF',
                       Top_Diffuse='Leaves_DIFF', Botom_Normal='Dirt_NORM')
        self.assertEqual(pictures.swatch(forest), 'Grass_DIFF')
        self.assertEqual([r['path'] for r in pictures.extra_pictures(dict(materials=[forest]))],
                         ['Kit.Dirt_DIFF', 'Kit.Leaves_DIFF'])

    def test_compiled_colour_can_supply_a_picture_without_adding_a_named_shader_parameter(self):
        layer = entry('Kit.Snow')
        layer.update(chain=['Kit.Snow', 'Kit.Master'], parameters=dict(textures={}))
        source = dict(package='Holder', sha256='abc',
                      materials={'Kit.Master': dict(compiled=['Kit.Snow_NRM', 'Kit.Snow_DIFF'])},
                      textures={k: dict(cls='Texture2D', format='PF_DXT1') for k in ('Kit.Snow_NRM', 'Kit.Snow_DIFF')})
        textures = {}
        layer['textures'] = material_rows.texture_rows(layer, source, lambda row, name: 'digest', textures)
        self.assertEqual(pictures.swatch(layer), 'digest')
        self.assertEqual(textures['digest']['path'], 'Kit.Snow_DIFF')
        self.assertEqual(layer['parameters']['textures'], {})
        source['materials']['Kit.Master']['compiled'] = ['Kit.Snow_NRM']
        layer['textures'] = material_rows.texture_rows(layer, source, lambda row, name: 'digest', textures)
        self.assertFalse(pictures.offered(layer))

    def test_indexed_and_unindexed_materials_read_actual_mips_and_invalidate_on_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / 'game'
            cooked = settings.game_cooked(game)
            cooked.mkdir(parents=True)
            file = cooked / 'Holder.upk'
            data, tfc = material_map()
            file.write_bytes(data)
            external = cooked / 'Textures.tfc'
            external.write_bytes(tfc)
            cache = Path(tmp) / 'cache'
            opts = dict(cache=cache)
            with mock.patch.object(material_index, 'donor_list', return_value=[('Holder', 'base', file, False)]):
                # A cold index still lets an exchanged document resolve a material.
                first = pictures.load(game, 'Kit.Wall', **opts)
                self.assertEqual(first['Diffuse'].shape, (8, 8, 3))
                self.assertGreater(first['Diffuse'].std(), 0)
                np.testing.assert_array_equal(first['Normal'], [[[.5, .5, 1.]]])
                self.assertIsNone(pictures.phys(game, 'Kit.Wall', **opts))
                index = material_index.index_path(cache)
                index.parent.mkdir(parents=True)
                index.write_text(json.dumps(dict(version=material_index.MATERIAL_INDEX_VERSION,
                                                materials=[entry('Kit.Wall', Diffuse='Wall_DIF')])), encoding='utf-8')
                before = pictures.stamp(game, 'Kit.Wall', **opts)
                hash(before)
                json.dumps(before)
                self.assertIs(first['Diffuse'], pictures.load(game, 'Kit.Wall', **opts)['Diffuse'])
                stamp = external.stat().st_mtime_ns + 2_000_000_000
                external.write_bytes(bytes(len(tfc)))
                os.utime(external, ns=(stamp, stamp))
                self.assertNotEqual(before, pictures.stamp(game, 'Kit.Wall', **opts))
                self.assertTrue(np.all(pictures.load(game, 'Kit.Wall', **opts)['Diffuse'] == 0))
                with self.assertRaisesRegex(ValueError, 'No game picture'):
                    pictures.load(game, 'Kit.Unknown', **opts)


GAME, WHY = settings.game_install(settings.load_settings()) if settings.settings_path().is_file() else (None, 'no settings')


@unittest.skipUnless(GAME is not None, 'no game install: %s' % WHY)
class PaintInstalledPictures(unittest.TestCase):
    def test_road_and_wood_have_distinct_colour_and_physical_materials(self):
        path = 'Asphault.Materials.AsphaltA'
        asphalt = pictures.load(GAME, path)
        self.assertEqual(pictures.phys(GAME, path), 'PhysicalMaterials.PM_AsphaltTarRoof')
        self.assertGreater(asphalt['Normal'].shape[0], 1)
        wood_path = 'TexLibrary_Floor.Materials.FloorWood_ADark'
        wood = pictures.load(GAME, wood_path)
        self.assertEqual(pictures.phys(GAME, wood_path), 'PhysicalMaterials.PM_Wood')
        for layer in (wood, asphalt):
            self.assertGreater(layer['Diffuse'].shape[0], 64)
            self.assertGreater(layer['Diffuse'].std(), 0)
        self.assertFalse(np.allclose(wood['Diffuse'].mean(axis=(0, 1)), asphalt['Diffuse'].mean(axis=(0, 1))))
