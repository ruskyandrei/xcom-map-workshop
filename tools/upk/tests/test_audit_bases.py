"""The asset library plan's L0 audits (audit_bases.py) on made-up records and a made-up package, no install needed:
what feeds each output of a sliced program, the survey's counts over merged packages, the copy candidates' order,
the mesh census, and a material instance's parameters read from its properties."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import paths  # noqa: E402
paths.use('upk', 'viewer')
import audit_bases as audit  # noqa: E402
from package import Package  # noqa: E402
sys.path.insert(0, str(HERE))
from upk_fixtures import made_up_package  # noqa: E402


def ins(op, d, m, *sources):
    return dict(op=op, d=d, m=m, s=[dict(r=r, w=w) for r, w in sources])


# A program in shader_slice's form: colour = Diffuse.rgb * TintColor; cut-out = Spc alpha - 1/3 (a folded literal);
# glow = Spc green * EmsValue (the second of the packed scalars) * a fixed texture's red; highlight a constant.
PROGRAM = dict(
    textures={'t0': dict(parameter='Diffuse', index=2), 't1': dict(parameter='Spc', index=1), 't2': dict(index=0)},
    constants={'k0': dict(value=[-0.333, 0, 0, 0]), 'k1': dict(value=[1, 1, 1, 1], uniform='TintColor'),
               'k2': dict(value=[0, 3, 0, 0], uniform='scalars0'), 'k3': dict(value=[0, 0, 0, 0], engine='cameraWorldPos')},
    inputs={'i0': [dict(kind='uv', channel=0, component=0), dict(kind='uv', channel=0, component=1), None, None]},
    code=[ins('texld', 'br0', 'xyz', ('i0', 'xyzw'), ('t0', 'xyzw')),
          ins('mul', 'br1', 'xyz', ('br0', 'xyzw'), ('k1', 'xyzw')),
          ins('texld', 'mr0', 'w', ('i0', 'xyzw'), ('t1', 'xyzw')),
          ins('add', 'mr1', 'x', ('mr0', 'wwww'), ('k0', 'xxxx')),
          ins('texld', 'gr0', 'y', ('i0', 'xyzw'), ('t1', 'xyzw')),
          ins('texld', 'gr1', 'x', ('i0', 'xyzw'), ('t2', 'xyzw')),
          ins('mul', 'gr2', 'x', ('gr0', 'yyyy'), ('k2', 'yyyy')),
          ins('mul', 'gr2', 'x', ('gr2', 'xxxx'), ('gr1', 'xxxx')),
          ins('add', 'gr3', 'x', ('gr2', 'xxxx'), ('k3', 'xxxx'))],
    outputs={'diffuse': dict(r='br1', m='xyz'), 'mask': dict(r='mr1', m='x'), 'glow': dict(r='gr3', m='x'),
             'specular': dict(value=[0, 0, 0])})


class Feeds(unittest.TestCase):
    def setUp(self):
        self.got = audit.feeds(PROGRAM, scalars=['FlickerRatio', 'EmsValue'], compiled=['Default_Normal'])

    def test_each_output_names_its_textures_by_parameter_and_channel(self):
        self.assertEqual(self.got['diffuse']['textures'], {'Diffuse': 'xyz'})
        self.assertEqual(self.got['mask']['textures'], {'Spc': 'w'})
        self.assertEqual(self.got['glow']['textures'], {'Spc': 'y', 'fixed:Default_Normal': 'x'})

    def test_parameters_are_uniforms_and_folded_values_are_literals(self):
        self.assertEqual(self.got['diffuse']['uniforms'], ['TintColor'])
        self.assertEqual((self.got['mask']['uniforms'], self.got['mask']['literals']), ([], 1))
        self.assertEqual(self.got['glow']['uniforms'], ['EmsValue'])       # the packed scalar by its own name
        self.assertIn('engine:cameraWorldPos', self.got['glow']['inputs'])
        self.assertEqual(self.got['diffuse']['inputs'], ['uv0'])

    def test_an_output_the_shader_gives_as_a_constant(self):
        self.assertEqual(self.got['specular'], dict(constant=[0, 0, 0]))


def material(cls, parent=None, size=500, **kw):
    return dict(cls=cls, size=size, saved=[], phys=None, refGuids=[], parent=parent, **kw)


MASTER = 'GEN_MaterialParents.Master_Materials.PROP_Objects'
SCAN_A = dict(name='MapA', role='base', bytes=100, meshes={'Kit.Crate': dict(cls='StaticMesh', triangles=12, sections=['A.M'])},
              textures={}, failed={}, components=[dict(kind='plain', mesh='Kit.Crate', materials=['A.M'])] * 2,
              materials={MASTER: material('Material', resource='0' * 32, expressions={'Diffuse': dict(
                  cls='TextureSampleParameter2D', guid=None, default=None)}),
                  'A.M': material('MaterialInstanceConstant', MASTER, 400, textures={'Diffuse': 'A.T'}),
                  'A.N': material('MaterialInstanceConstant', 'A.M', 1100, permutation=dict(base='0' * 32, switches=[])),
                  'Plain.Root': material('Material', resource='1' * 32, expressions={})})
SCAN_B = dict(name='MapB', role='stream', bytes=50, meshes={}, textures={}, failed={},
              components=[dict(kind='fracturing', mesh=None, materials=['A.M'])],
              materials={'A.M': material('MaterialInstanceConstant', MASTER, 400, textures={'Diffuse': 'A.T'})})


class Survey(unittest.TestCase):
    def setUp(self):
        self.merged = audit.merge([SCAN_B, SCAN_A])

    def test_holders_and_uses_by_component_kind(self):
        self.assertEqual(self.merged['materials']['A.M']['holders'], ['MapA', 'MapB'])
        self.assertEqual(self.merged['materials']['A.M']['variants'], 1)
        self.assertEqual(dict(self.merged['uses']['A.M']), dict(plain=2, fracturing=1))
        self.assertEqual(self.merged['maps']['MapA']['triangles'], 24)

    def test_chain_up_to_the_root(self):
        self.assertEqual(audit.chain(self.merged['materials'], 'A.N'), ['A.N', 'A.M', MASTER])

    def test_counts(self):
        s = audit.survey(self.merged)
        self.assertEqual((s['materials'], s['roots'], s['rootsWithOneMaterial'], s['rootsWithNoTextureParameter']),
                         (4, 2, 1, 1))
        self.assertEqual((s['instances'], s['ownPermutation'], s['instancesOfInstances']), (2, 1, 1))
        self.assertEqual(s['medianBytes'], dict(withoutPermutation=400, withPermutation=1100))


class CopyCandidates(unittest.TestCase):
    def test_complete_placed_and_cached_first(self):
        merged = dict(maps={'Small': dict(bytes=10), 'Big': dict(bytes=99)}, textures={
            'T.a': dict(cache='Textures', mips=dict(inlineBytes=8)), 'T.b': dict(cache=None, mips=dict(inlineBytes=900))},
            materials={})

        def row(path, textures, plain=0, own=False, permuted=False, holders=('Big',)):
            merged['materials'][path] = material('MaterialInstanceConstant', MASTER, textures=textures,
                                                 holders=list(holders))
            return dict(path=path, own=own, permuted=permuted, direct=True, map=7, plain=plain, fracturing=0,
                        depth=1, holders=len(holders))
        rows = [row('Lacks.Normal', {'Diffuse': 'T.a'}, plain=5),
                row('Inline.Texture', {'Diffuse': 'T.b', 'Normal': 'T.a'}, plain=5),
                row('Never.Placed', {'Diffuse': 'T.a', 'Normal': 'T.a'}),
                row('Best', {'Diffuse': 'T.a', 'Normal': 'T.a'}, plain=1, holders=('Big', 'Small')),
                row('Own.Permutation', {'Diffuse': 'T.a', 'Normal': 'T.a'}, plain=9, own=True, permuted=True)]
        got = audit.copy_candidates(merged, rows, {7: {'Diffuse', 'Normal'}}, 'plain', count=9)
        self.assertEqual([x['path'] for x in got['best']],
                         ['Best', 'Inline.Texture', 'Never.Placed', 'Lacks.Normal'])
        self.assertEqual(got['best'][0]['smallest'], 'Small')
        self.assertEqual(got['best'][-1]['notSet'], ['Normal'])
        self.assertEqual((got['eligible'], got['complete'], got['placed']), (4, 3, 3))
        permuted = audit.copy_candidates(merged, rows, {7: {'Diffuse', 'Normal'}}, 'plain', permuted=True)
        self.assertEqual([x['path'] for x in permuted['best']], ['Own.Permutation'])


class Census(unittest.TestCase):
    def test_sizes_percentiles_and_maps(self):
        def mesh(triangles, longest, cls='StaticMesh', convex=0):
            return dict(cls=cls, triangles=triangles, vertices=triangles, sections=['a'], lods=1, uvs=2,
                        longest=longest, lightmapResolution=32, collision=dict(sphere=0, box=1, capsule=0, convex=convex))
        merged = dict(meshes={'a': mesh(10, 50), 'b': mesh(20, 150), 'c': mesh(30, 1000, 'FracturedStaticMesh', 2),
                              'd': dict(cls='StaticMesh', error='unread')},
                      maps={'M': dict(role='base', plain=3, triangles=60, sections=3), 'S': dict(role='stream')})
        got = audit.census(merged)
        self.assertEqual((got['meshes'], got['unreadable']), (3, 1))
        self.assertEqual(got['bySize']['under a tile']['meshes'], 1)
        self.assertEqual(got['bySize']['1 to 2 tiles']['meshes'], 1)
        self.assertEqual(got['bySize']['8 tiles or more']['meshes'], 1)
        self.assertEqual(got['all']['triangles'], dict(p50=20, p90=30, p99=30, max=30))
        self.assertEqual(got['byClass']['FracturedStaticMesh']['collisionPieces']['max'], 3)
        self.assertEqual(list(got['maps']), ['M'])
        self.assertEqual(got['heaviest'][0]['mesh'], 'c')


NAMES = ('Parent', 'ObjectProperty', 'TextureParameterValues', 'ScalarParameterValues', 'VectorParameterValues',
         'ArrayProperty', 'ParameterName', 'NameProperty', 'ParameterValue', 'FloatProperty', 'StructProperty',
         'LinearColor', 'ExpressionGUID', 'Guid', 'ReferencedTextureGuids', 'Diffuse', 'EmsValue', 'TintColor')


class InstanceRecord(unittest.TestCase):
    def test_parameters_guids_and_parent_read_from_the_properties(self):
        shape = [('Material', 'Master', 0), ('Texture2D', 'Picture', 0), ('MaterialInstanceConstant', 'Inst', 0)]
        names = ['None', 'Core', 'Engine', 'Package', 'Class']
        for n in [c for c, _, _ in shape] + [o for _, o, _ in shape] + list(NAMES):
            if n not in names:
                names.append(n)
        index = {n: i for i, n in enumerate(names)}

        def tag(name, kind, value, sub=None):
            return struct.pack('<6i', index[name], 0, index[kind], 0, len(value), 0) + (
                struct.pack('<2i', index[sub], 0) if sub else b'') + value
        none = struct.pack('<2i', 0, 0)

        def param(name, kind, value, sub=None):
            return (tag('ParameterName', 'NameProperty', struct.pack('<2i', index[name], 0))
                    + tag('ParameterValue', kind, value, sub)
                    + tag('ExpressionGUID', 'StructProperty', bytes(range(16)), 'Guid') + none)
        body = struct.pack('<i', 0) + tag('Parent', 'ObjectProperty', struct.pack('<i', 1))
        body += tag('TextureParameterValues', 'ArrayProperty',
                    struct.pack('<i', 1) + param('Diffuse', 'ObjectProperty', struct.pack('<i', 2)))
        body += tag('ScalarParameterValues', 'ArrayProperty',
                    struct.pack('<i', 1) + param('EmsValue', 'FloatProperty', struct.pack('<f', 3.0)))
        body += tag('VectorParameterValues', 'ArrayProperty',
                    struct.pack('<i', 1) + param('TintColor', 'StructProperty', struct.pack('<4f', 1, 0.5, 0, 1),
                                                 'LinearColor'))
        body += tag('ReferencedTextureGuids', 'ArrayProperty', struct.pack('<i', 2) + bytes(32)) + none
        plain = struct.pack('<i', 0) + none
        data, _ = made_up_package([(c, o, w, body if c == 'MaterialInstanceConstant' else plain)
                                   for c, o, w in shape], extra_names=NAMES)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / 'Made.upk'
        path.write_bytes(data)
        p = Package(path)
        rec = audit.material_record(p, 3)
        self.assertEqual((rec['parent'], rec['parentImported']), ('Master', False))
        self.assertEqual(rec['textures'], {'Diffuse': 'Picture'})
        self.assertEqual(rec['scalars'], {'EmsValue': 3.0})
        self.assertEqual(rec['vectors'], {'TintColor': [1.0, 0.5, 0.0, 1.0]})
        self.assertEqual(rec['guids']['Diffuse'], bytes(range(16)).hex())
        self.assertEqual(rec['refGuids'], ['0' * 32] * 2)
        self.assertNotIn('permutation', rec)
        self.assertEqual(rec['saved'], ['Parent', 'TextureParameterValues', 'ScalarParameterValues',
                                        'VectorParameterValues', 'ReferencedTextureGuids'])


if __name__ == '__main__':
    unittest.main()
