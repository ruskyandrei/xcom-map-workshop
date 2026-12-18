"""The control a model's material is made from, found on an install (material_control.py): on a made-up install whose
URB_Bar holds the instance, its parent and its textures, each part taken away in turn names what is missing; and on
the configured game install, when there is one, the control and its shaders found."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import fixtures  # noqa: E402,F401
import material_control  # noqa: E402
import paths  # noqa: E402
paths.use('viewer', 'upk', 'lab')
import settings  # noqa: E402
from shared_fixtures import made_up_package  # noqa: E402

PROPS = ('Parent', 'ObjectProperty', 'TextureParameterValues', 'ScalarParameterValues', 'ArrayProperty',
         'ParameterName', 'NameProperty', 'ParameterValue', 'FloatProperty', 'ExpressionGUID', 'StructProperty',
         'Guid', 'PhysMaterial', 'bHasStaticPermutationResource', 'BoolProperty', 'TextureFileCacheName', 'Format',
         'ByteProperty', 'EPixelFormat', 'PF_DXT1', 'Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc', 'EmsValue')


def names_of(objects):
    """The name table made_up_package writes for `objects`, with PROPS after it."""
    names = ['None', 'Core', 'Engine', 'Package', 'Class']
    for n in list(dict.fromkeys(c for c, _, _, _ in objects)) + [o for _, o, _, _ in objects] + list(PROPS):
        if n not in names:
            names.append(n)
    return {n: i for i, n in enumerate(names)}


class Tags:
    def __init__(self, index):
        self.i = index

    def tag(self, name, kind, value, sub=None):
        size = 0 if kind == 'BoolProperty' else len(value)
        return struct.pack('<6i', self.i[name], 0, self.i[kind], 0, size, 0) + (
            struct.pack('<2i', self.i[sub], 0) if sub else b'') + value

    def name(self, n):
        return struct.pack('<2i', self.i[n], 0)

    def none(self):
        return self.name('None')

    def body(self, *tags):
        return struct.pack('<i', 0) + b''.join(tags) + self.none()

    def parameter(self, name, value, kind):
        return (self.tag('ParameterName', 'NameProperty', self.name(name))
                + self.tag('ParameterValue', kind, value)
                + self.tag('ExpressionGUID', 'StructProperty', bytes(16), 'Guid') + self.none())

    def array(self, name, rows):
        return self.tag(name, 'ArrayProperty', struct.pack('<i', len(rows)) + b''.join(rows))


ROLES = {'Diffuse': 'ArcadeMachine_DIF', 'Normal': 'ArcadeMachine_NRM', 'Spc_Ems_Mpc_Opc': 'ArcadeMachine_SPC'}


def bar(drop=(), permutation=False, parent=True, material='ArcadeMachine'):
    """A made-up URB_Bar: the master under GEN_MaterialParents.Master_Materials, the instance under
    ArcadeMachine.Materials, its three textures under ArcadeMachine.Textures and its physical material. `drop`: the
    texture parameters it leaves out."""
    shape = [('Package', 'GEN_MaterialParents', 0), ('Package', 'Master_Materials', 1), ('Material', 'PROP_Objects', 2),
             ('Package', 'ArcadeMachine', 0), ('Package', 'Materials', 4),
             ('MaterialInstanceConstant', material, 5), ('Package', 'Textures', 4)]
    shape += [('Texture2D', t, 7) for t in ROLES.values()]
    shape += [('Package', 'PhysicalMaterials', 0), ('PhysicalMaterial', 'PM_Metal', 11)]
    if not parent:
        shape[2] = ('Package', 'Nothing', 2)
    index = names_of([(c, o, w, b'') for c, o, w in shape])
    t = Tags(index)
    textures = [t.parameter(role, struct.pack('<i', 8 + k), 'ObjectProperty')
                for k, role in enumerate(ROLES) if role not in drop]
    mic = [t.tag('Parent', 'ObjectProperty', struct.pack('<i', 3 if parent else 0)),
           t.array('TextureParameterValues', textures),
           t.array('ScalarParameterValues', [t.parameter('EmsValue', struct.pack('<f', 3.0), 'FloatProperty')]),
           t.tag('PhysMaterial', 'ObjectProperty', struct.pack('<i', 12))]
    if permutation:
        mic.append(t.tag('bHasStaticPermutationResource', 'BoolProperty', b'\x01'))
    texture = t.body(t.tag('Format', 'ByteProperty', t.name('PF_DXT1'), 'EPixelFormat'),
                     t.tag('TextureFileCacheName', 'NameProperty', t.name('Textures')))
    bodies = {'MaterialInstanceConstant': t.body(*mic), 'Texture2D': texture}
    objects = [(c, o, w, bodies.get(c, t.body())) for c, o, w in shape]
    return made_up_package(objects, extra_names=PROPS)[0]


def script(held=True):
    """A made-up XComGame.upk, holding PhysicalMaterials.PM_Metal or not."""
    shape = [('Package', 'PhysicalMaterials', 0), ('PhysicalMaterial', 'PM_Metal' if held else 'PM_Wood', 1)]
    t = Tags(names_of([(c, o, w, b'') for c, o, w in shape]))
    return made_up_package([(c, o, w, t.body()) for c, o, w in shape], extra_names=PROPS)[0]


class MadeUpInstall(unittest.TestCase):
    def install(self, cache=True, held=True, listed=True, **kw):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        game = Path(folder.name)
        cooked = settings.game_cooked(game)
        cooked.mkdir(parents=True)
        (cooked / 'URB_Bar.upk').write_bytes(bar(**kw))
        (cooked / 'XComGame.upk').write_bytes(script(held))
        if cache:
            (cooked / 'Textures.tfc').write_bytes(b'')
        shared = dict(donors=[('URB_Bar', 'base', cooked / 'URB_Bar.upk')] if listed else [], caches=cooked)
        return game, shared

    def missing(self, code, **kw):
        game, shared = self.install(**kw)
        with self.assertRaises(material_control.Missing) as raised:
            material_control.resolve(game, shared)
        self.assertEqual(raised.exception.code, code)
        self.assertTrue(raised.exception.fix)
        return raised.exception

    def test_the_instance_its_parent_textures_inputs_and_dependencies(self):
        game, shared = self.install()
        found = material_control.resolve(game, shared)
        self.assertEqual((found['material'], found['master'], found['map']),
                         (material_control.MATERIAL, material_control.MASTER, 'URB_Bar'))
        self.assertEqual({k: v['texture'] for k, v in found['textures'].items()},
                         {k: 'ArcadeMachine.Textures.' + v for k, v in ROLES.items()})
        self.assertEqual({v['cache'] for v in found['textures'].values()}, {'Textures'})
        self.assertEqual(found['scalars'], {'EmsValue': 3.0})
        self.assertEqual(found['phys'], 'PhysicalMaterials.PM_Metal')
        self.assertEqual((found['kind'], len(found['digest']), found['shaderMap']), ('ew', 64, None))

    def test_a_map_the_install_lacks(self):
        error = self.missing('map-missing', listed=False)
        self.assertIn('URB_Bar', error.missing)
        self.assertIn('Verify', error.fix)

    def test_a_map_without_the_instance(self):
        self.assertIn(material_control.MATERIAL, self.missing('base-missing', material='Other').missing)

    def test_an_instance_with_a_permutation_of_its_own_is_not_the_games_own(self):
        self.assertIn('permutation', self.missing('base-changed', permutation=True).missing)

    def test_an_instance_without_one_of_its_textures(self):
        self.assertIn('Normal', self.missing('base-changed', drop=('Normal',)).missing)

    def test_a_map_without_the_parent(self):
        self.assertIn(material_control.MASTER, self.missing('parent-missing', parent=False).missing)

    def test_a_texture_cache_the_install_lacks(self):
        self.assertIn('Textures.tfc', self.missing('texture-missing', cache=False).missing)

    def test_a_physical_material_no_package_loaded_first_holds(self):
        self.assertIn('PM_Metal', self.missing('startup-missing', held=False).missing)


GAME, WHY = settings.game_install(settings.load_settings()) if settings.settings_path().is_file() else (None, 'no settings')


@unittest.skipUnless(GAME is not None, 'no game install: %s' % WHY)
class TheInstall(unittest.TestCase):
    def test_the_control_and_its_shaders_on_the_configured_install(self):
        found = material_control.resolve(GAME, shaders=True)
        self.assertEqual(set(found['textures']), set(material_control.TEXTURES))
        self.assertIsNotNone(found['shaderMap'])
        self.assertEqual(found['phys'], 'PhysicalMaterials.PM_Metal')


if __name__ == '__main__':
    unittest.main()
