"""A material instance written from names and values (material_recipe.py; the asset library plan, 8.3, F-432): its
data laid out as the game's instances are (the arrays, their elements and the GUIDs), a parameter its master lacks
refused, and, on the install's URB_Bar, the control reproduced byte for byte from its master's facts and its values,
each base's master read, and the export made with the flags a game instance has."""
import struct
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import labpaths  # noqa: E402
import material_bases  # noqa: E402
import material_make  # noqa: E402
import material_recipe  # noqa: E402
import props as legacy_props  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')


class Names:
    def __init__(self):
        self.names = ['None']

    def name(self, text):
        if text not in self.names:
            self.names.append(text)
        return self.names.index(text)


FACTS = dict(path='Masters.PROP_Test', lighting=bytes(range(16)), textures=2, phys=0, parameters=dict(
    Diffuse=dict(kind='texture', guid=b'\x01' * 16), Normal=dict(kind='texture', guid=b'\x02' * 16),
    EmsValue=dict(kind='scalar', guid=b'\x03' * 16), SpcColor_SpcGloss=dict(kind='vector', guid=b'\x04' * 16)))


class Layout(unittest.TestCase):
    def rows(self, g, data):
        rows, after = legacy_props.read_tags(data, 4, len(data), g.names)
        self.assertEqual(after, len(data))
        return [(name, kind, subtype, data[at:at + size]) for name, kind, subtype, _slot, at, size in rows]

    def test_an_instance_is_its_arrays_its_parent_and_its_guids_in_the_games_order(self):
        g = Names()
        data = material_recipe.instance_data(g, 9, 4321, FACTS, dict(
            scalars={'EmsValue': 2.5}, textures={'Diffuse': 11, 'Normal': -3},
            vectors={'SpcColor_SpcGloss': [0.25, 0.25, 0.25, 10.0]}), 'XMW_x_M0', phys=-7)
        self.assertEqual(struct.unpack_from('<i', data, 0)[0], 9)
        rows = self.rows(g, data)
        self.assertEqual([r[0] for r in rows], ['ScalarParameterValues', 'TextureParameterValues',
                                                'VectorParameterValues', 'PhysMaterial', 'Parent',
                                                'ReferencedTextureGuids', 'ParentLightingGuid', 'LightingGuid'])
        by = {r[0]: r for r in rows}
        self.assertEqual(struct.unpack('<i', by['Parent'][3])[0], 4321)
        self.assertEqual(struct.unpack('<i', by['PhysMaterial'][3])[0], -7)
        self.assertEqual(by['ReferencedTextureGuids'][3], struct.pack('<i', 2) + bytes(32))
        self.assertEqual(by['ParentLightingGuid'][3], FACTS['lighting'])
        self.assertEqual(by['LightingGuid'][3], material_make.lighting_guid('XMW_x_M0'))
        # (each element: its name, its value and its expression's GUID, closed by None)
        tex = by['TextureParameterValues'][3]
        self.assertEqual(struct.unpack_from('<i', tex, 0)[0], 2)
        elements, at = [], 4
        for _ in range(2):
            rows, at = legacy_props.read_tags(tex, at, len(tex), g.names)
            elements.append({name: tex[a:a + s] for name, _k, _s, _sl, a, s in rows})
        self.assertEqual(at, len(tex))
        self.assertEqual([g.names[struct.unpack_from('<i', e['ParameterName'])[0]] for e in elements],
                         ['Diffuse', 'Normal'])
        self.assertEqual([struct.unpack('<i', e['ParameterValue'])[0] for e in elements], [11, -3])
        self.assertEqual([e['ExpressionGUID'] for e in elements], [b'\x01' * 16, b'\x02' * 16])
        vec = by['VectorParameterValues'][3]
        rows, _ = legacy_props.read_tags(vec, 4, len(vec), g.names)
        value = next(vec[a:a + s] for name, _k, _s, _sl, a, s in rows if name == 'ParameterValue')
        self.assertEqual(list(struct.unpack('<4f', value)), [0.25, 0.25, 0.25, 10.0])

    def test_no_phys_material_leaves_the_masters_and_an_empty_array_is_not_written(self):
        g = Names()
        data = material_recipe.instance_data(g, 1, 5, FACTS, dict(textures={'Diffuse': 2}), 's')
        self.assertEqual([r[0] for r in self.rows(g, data)], ['TextureParameterValues', 'Parent',
                                                               'ReferencedTextureGuids', 'ParentLightingGuid',
                                                               'LightingGuid'])

    def test_a_parameter_the_master_lacks_or_of_another_kind_is_refused(self):
        for values in (dict(scalars={'Opacity': 0.5}), dict(scalars={'Diffuse': 1.0})):
            with self.assertRaises(ValueError) as refused:
                material_recipe.instance_data(Names(), 1, 5, FACTS, values, 's')
            self.assertIn('PROP_Test', str(refused.exception))

    def test_a_numbered_name_is_its_stem_and_number(self):
        g = Names()
        self.assertEqual(material_recipe._fname(g, 'Scorch Distance'), struct.pack('<ii', g.name('Scorch Distance'), 0))
        self.assertEqual(material_recipe._fname(g, 'Tex_2'), struct.pack('<ii', g.name('Tex'), 3))
        self.assertEqual(material_recipe._fname(g, 'Tex_02'), struct.pack('<ii', g.name('Tex_02'), 0))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class OnTheInstall(unittest.TestCase):
    """The install's URB_Bar, read only: the control is the copy route's instance, and the recipe makes it again."""

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        from package_grow import Grower
        cls.p = Package(str(BAR))
        cls.g = Grower(BAR)
        cls.walker = native_copy.Walker(cls.p, cls.g)
        cls.control = cls.p.by_name[material_bases.CONTROL]

    def test_the_recipe_makes_the_control_byte_for_byte(self):
        p, g = self.p, self.g
        data, rows = material_make.control_rows(g, p, self.control, self.walker)
        tex = {role: struct.unpack_from('<i', data, rows['textures'][role])[0] for role in material_make.ROLES}
        ems = struct.unpack_from('<f', data, rows['ems'])[0]
        copy = material_make.instance_data(g, p, self.control, self.walker, tex, 77, 'XMW_test_M0', ems)
        facts = material_recipe.master_facts(p, p.by_name[material_bases.master('PROP_Objects')])
        self.assertEqual(p.own(self.control, 'Parent'), p.by_name[material_bases.master('PROP_Objects')])
        recipe = material_recipe.instance_data(g, 77, p.own(self.control, 'Parent'), facts, dict(
            scalars={'EmsValue': ems}, textures={r: tex[r] for r in ('Diffuse', 'Spc_Ems_Mpc_Opc', 'Normal')}),
            'XMW_test_M0', material_recipe.phys_import(g, material_bases.PM_METAL))
        self.assertEqual(recipe, copy)
        # (its expression GUIDs are its master's)
        for prop in ('ScalarParameterValues', 'TextureParameterValues'):
            for row in p.structs(p.own(self.control, prop)):
                self.assertEqual(row[('ExpressionGUID', 0)]['value'],
                                 facts['parameters'][row[('ParameterName', 0)]['value']]['guid'])

    def test_every_base_master_is_read_with_the_parameters_its_table_sets(self):
        for base, b in material_bases.BASES.items():
            facts = material_recipe.master_facts(self.p, self.p.by_name[material_bases.master(base)])
            self.assertEqual(len(facts['lighting']), 16)
            for name, _role in b['textures']:
                self.assertEqual(facts['parameters'][name]['kind'], 'texture', (base, name))
            for name in b.get('scalars', ()):
                self.assertEqual(facts['parameters'][name]['kind'], 'scalar', (base, name))
            for name in b.get('vectors', ()):
                self.assertEqual(facts['parameters'][name]['kind'], 'vector', (base, name))
        glass = material_recipe.master_facts(self.p, self.p.by_name[material_bases.master('PROP_Glass')])
        self.assertEqual(self.p.name(glass['phys']), 'PhysicalMaterials.PM_Glass')

    def test_its_export_has_a_game_instances_entry(self):
        from package_grow import Grower
        g = Grower(BAR)
        control = g.entries[self.control - 1]
        outer = control.get('<i', 8)
        index = material_recipe.write(g, outer, 'XMW_test_M0', g.export_data(self.control))
        made = g.entries[index - 1]
        # (class, super, outer, archetype, object flags, export flags, net counts, GUID, package flags: the control's)
        for at, fmt in ((0, '<i'), (4, '<i'), (8, '<i'), (20, '<i'), (24, '<Q'), (40, '<I'), (44, '<I')):
            self.assertEqual(made.get(fmt, at), control.get(fmt, at), at)
        self.assertEqual(bytes(made.data[48:]), bytes(control.data[48:]))
        tex = g.entries[material_make.control_texture(g, self.p, self.control, self.walker) - 1]
        t = g.entries[material_recipe.write_texture(g, outer, 'XMW_test_DIF', b'\0' * 8) - 1]
        for at, fmt in ((0, '<i'), (20, '<i'), (24, '<Q'), (40, '<I'), (44, '<I')):
            self.assertEqual(t.get(fmt, at), tex.get(fmt, at), at)


if __name__ == '__main__':
    unittest.main()
