"""Materials made from the user's pictures written by the Build (custom_materials.py, frac_walls.add_walls and
named_slots, model_writer, transplant.stage_edit; the asset library plan, 8.3; stage L4a). On the install's URB_Bar,
a quick build of two made walls whose faces name one material from pictures and a model whose slot is bound to it,
read back slot by slot: one instance and its three textures written once in the made pieces' Materials group, an
instance of PROP_Objects' master written from names and values (its textures the material's, EmsValue 0, its
physical material its surface's), the textures the material's sizes, rectangles kept, DXT1, each mip a whole block
chain; the faces' destroyed entries empty (a broken wall keeps it, F-590), the donor's other slots as they were; the
model's slot the same instance. A build naming none is byte for byte the build given no assets. And on another map,
the master and the physical material named for the staging to bring."""
import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / 'lab'))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import custom_materials  # noqa: E402
import labpaths  # noqa: E402
import looks  # noqa: E402
import shared_fixtures as sf  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
CROWN = 'ComKit_Meshes.Walls_ExtCROWN.Wall_ExtCROWN_384A_FRACTURED'


def wall(seed):
    return dict(kind='fracWall', version=4, wall=dict(free=1, x0=0.0, x1=384.0, seed=seed, look=dict(mesh=CROWN, measure=1)))


class Names(unittest.TestCase):
    def test_names_are_bounded_and_name_the_content(self):
        n = custom_materials.instance_name('a-very-long-material-id-that-goes-on-and-on', 'f' * 64, 'PROP_Objects')
        self.assertTrue(n.startswith('XMW_M_a_very_long_material_id__'), n)
        self.assertTrue(n.endswith('_ffffffffffff_PO'))
        self.assertLess(len(n), 64)
        self.assertTrue(custom_materials.texture_name('dado', 'a' * 64, 'Normal').startswith('XMW_M_dado_aaaaaaaaaaaa_'))

    def test_another_map_names_the_master_and_the_physical_material_for_the_staging(self):
        rows = [dict(slot=0, material=dict(asset='m', revision=1, digest='0' * 64, use='wall', base='PROP_Objects',
                                           route='recipe', phys='PhysicalMaterials.PM_Masonry'), destroyed=None)]
        copies = [dict(actor='A', materialSlots=rows), dict(actor='B')]
        self.assertTrue(custom_materials.wanted(copies))
        self.assertFalse(custom_materials.wanted([dict(actor='B')]))
        self.assertEqual(custom_materials.donors(copies, 'URB_Gas'),
                         [dict(map='URB_Bar', material='GEN_MaterialParents.Master_Materials.PROP_Objects', copy='A')])
        self.assertEqual(custom_materials.phys_donors(copies, 'URB_Gas'),
                         [dict(path='PhysicalMaterials.PM_Masonry', map='URB_Bar')])
        self.assertEqual(custom_materials.donors(copies, 'URB_Bar'), [])
        metal = [dict(actor='A', materialSlots=[dict(rows[0], material=dict(rows[0]['material'], phys='PhysicalMaterials.PM_Metal'))])]
        self.assertEqual(custom_materials.phys_donors(metal, 'URB_Gas'), [])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import asset_pins
        import asset_refs
        import made_model
        import native_copy
        import piece_flags
        from asset_store import AssetStore
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        root = cls.root = Path(cls.tmp.name)
        store = AssetStore(root / 'assets')
        sf.save_material(store, 'limewash', 'Limewash', colour=(220, 210, 190), size=(256, 128), surface='plaster')
        store.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Crate', asset_id='crate', file_name='crate.glb')
        record = store.load('model', 'crate')
        record['slots'][0]['material'] = dict(asset='limewash', revision=1)
        store.save('model', 'crate', record, expected=1)
        doc = dict(added=[dict(generated=dict(kind='model', version=1, model=dict(asset='crate', revision=2))),
                          dict(generated=dict(kind='fracWall', version=5, wall=dict(free=1, sides=dict(A=dict(surface=dict(
                              material=dict(asset='limewash', revision=1)))))))])
        cls.pins = asset_pins.capture(store, doc, root / 'pins')
        cls.pins.cache = root / 'cache'
        m = cls.pins.material('limewash')
        cls.digest = m['digest']
        slot = dict(asset='limewash', revision=1, digest=m['digest'], use='wall', base='PROP_Objects', route='recipe',
                    phys='PhysicalMaterials.PM_Masonry')
        cls.rows = [dict(slot=k, material=dict(slot), destroyed=None) for k in (0, 1, 2, 3)]
        actor = looks.entry('wall', CROWN)['actor']
        walls = [dict(actor=actor, label='Plain', location=[-1500.0, -2300.0, 16.0], rotation=[0, 0, 0], generated=wall(6)),
                 dict(actor=actor, label='Pictured', location=[-1500.0, -2700.0, 16.0], rotation=[0, 0, 0],
                      generated=wall(7), materialSlots=[dict(r, material=dict(r['material'])) for r in cls.rows]),
                 dict(actor=actor, label='Pictured2', location=[-1500.0, -3100.0, 16.0], rotation=[0, 0, 0],
                      generated=wall(8), materialSlots=[dict(r, material=dict(r['material'])) for r in cls.rows])]
        g = dict(kind='model', version=1, model=dict(asset='crate', revision=2))
        crate = cls.pins.model('crate')
        digest = cls.pins.row('model', 'crate')['digest']
        key = made_model.variant_key(digest, asset_refs.scale_of(g), 'hulls', 0.2)
        g['build'] = dict(digest=digest, cut=[0, 1], placement='Crate_copy1', collides=True,
                          roles=piece_flags.model_roles(crate['record']),
                          box=made_model.local_box(cls.pins.geometry('crate'), asset_refs.scale_of(g), 0.2, None, key),
                          slots=[dict(base='PROP_Objects', route='recipe', built='OPAQUE', cutoff=None, backs=False,
                                      material=dict(asset='limewash', revision=1, digest=m['digest'],
                                                    phys='PhysicalMaterials.PM_Masonry'))])
        model = dict(actor='XComLevelActor_131', label='Crate_copy1', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                     generated=g)
        cls.m = native_copy.build(native_copy.BuildState(str(BAR), root / 'lit', 'Pictured', walls + [model],
                                                         assets=root / 'pins', asset_cache=root / 'cache'))
        cls.q = Package(root / 'lit' / 'Pictured.upk')
        cls.bar = Package(BAR)
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}
        cls.donor = cls.bar.own(cls.bar.by_name['TheWorld.PersistentLevel.' + actor], 'FracturedStaticMeshComponent')
        cls.walls = walls

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def lists(self, label, kind='FracturedStaticMeshComponent'):
        q = self.q
        comp = q.own(self.sec[label], kind)
        keys = ('Materials', 'DestroyedMaterials') if kind == 'FracturedStaticMeshComponent' else ('Materials',)
        return [[q.name(r) if r else None for r in q.refs(q.effective(comp, key))] for key in keys]

    def test_one_instance_and_three_textures_written_once(self):
        written = self.m['nativeCopies']['customMaterials']
        self.assertEqual(len(written['instances']), 1)
        self.assertEqual(sorted(t['role'] for t in written['textures']), ['Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc'])
        self.assertGreaterEqual(written['shared']['instances'], 2)
        i = written['instances'][0]
        self.assertEqual((i['base'], i['route'], i['phys']), ('PROP_Objects', 'recipe', 'PhysicalMaterials.PM_Masonry'))
        self.assertEqual(i['name'], custom_materials.instance_name('limewash', self.digest, 'PROP_Objects'))

    def test_the_faces_name_it_and_keep_it_when_broken(self):
        name = 'XComMapEdGeo.Materials.' + custom_materials.instance_name('limewash', self.digest, 'PROP_Objects')
        materials, destroyed = self.lists('Pictured')
        plain_materials, plain_destroyed = self.lists('Plain')
        self.assertEqual(materials[:4], [name] * 4)
        self.assertEqual(destroyed[:4], [None] * 4)
        self.assertEqual(materials[4:], plain_materials[4:])
        self.assertEqual(destroyed[4:], plain_destroyed[4:])
        self.assertEqual(self.lists('Pictured2')[0][:4], [name] * 4)

    def test_the_instance_reads_back_as_a_recipe_on_prop_objects(self):
        q = self.q
        name = 'XComMapEdGeo.Materials.' + custom_materials.instance_name('limewash', self.digest, 'PROP_Objects')
        index = q.by_name[name]
        self.assertEqual(q.cls(index), 'MaterialInstanceConstant')
        self.assertEqual(q.name(q.own(index, 'Parent')), 'GEN_MaterialParents.Master_Materials.PROP_Objects')
        self.assertEqual(q.name(q.own(index, 'PhysMaterial')), 'PhysicalMaterials.PM_Masonry')
        self.assertEqual(q.exports[index - 1]['flags'], 0x000F000500000000)
        values = lambda key: {row[('ParameterName', 0)]['value']: row[('ParameterValue', 0)]['value']  # noqa: E731
                              for row in q.structs(q.own(index, key))}
        params = values('TextureParameterValues')
        self.assertEqual(sorted(params), ['Diffuse', 'Normal', 'Spc_Ems_Mpc_Opc'])
        self.assertEqual(values('ScalarParameterValues'), dict(EmsValue=0.0))
        diffuse = params['Diffuse']
        self.assertEqual(q.cls(diffuse), 'Texture2D')
        self.assertTrue(q.name(diffuse).startswith('XComMapEdGeo.Materials.XMW_M_limewash_'))
        self.assertEqual((q.own(diffuse, 'SizeX'), q.own(diffuse, 'SizeY')), (256, 128))
        self.assertEqual(q.own(diffuse, 'Format'), 'PF_DXT1')
        normal = params['Normal']
        self.assertIs(q.own(normal, 'SRGB'), False)
        self.assertEqual(q.own(normal, 'LODGroup'), 'TEXTUREGROUP_WorldNormalMap')

    def test_the_models_bound_slot_is_the_same_instance(self):
        name = 'XComMapEdGeo.Materials.' + custom_materials.instance_name('limewash', self.digest, 'PROP_Objects')
        self.assertEqual(self.lists('Crate_copy1', 'StaticMeshComponent')[0], [name])
        self.assertEqual(self.m['nativeCopies']['models']['instances'], [])

    def test_its_weight_is_measured_once_with_the_material(self):
        import model_weight
        table = model_weight.measure(self.root / 'lit' / 'Pictured.upk', self.m)
        rows = {(a['kind'], a['id']): a for a in table['assets']}
        mat = rows[('material', 'limewash')]
        self.assertEqual(sum(1 for e in mat['exports'] if e['kind'] == 'texture'), 3)
        self.assertEqual(sum(1 for e in mat['exports'] if e['kind'] == 'material'), 1)
        # (256 by 128 colour and normal, DXT1 with their mips, and a 64 by 64 mask: about 46 KiB, and the instance)
        self.assertGreater(mat['memory'], 40000)
        self.assertLess(mat['memory'], 60000)

    def test_a_build_naming_none_is_the_build_given_no_assets(self):
        import native_copy
        plain = [dict(c) for c in self.walls[:1]]
        a = native_copy.build(native_copy.BuildState(str(BAR), self.root / 'none-a', 'None', plain))
        b = native_copy.build(native_copy.BuildState(str(BAR), self.root / 'none-b', 'None', [dict(c) for c in plain],
                                                     assets=self.root / 'pins', asset_cache=self.root / 'cache'))
        self.assertNotIn('customMaterials', a['nativeCopies'])
        self.assertNotIn('customMaterials', b['nativeCopies'])
        sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
        self.assertEqual(sha(self.root / 'none-a' / 'None.upk'), sha(self.root / 'none-b' / 'None.upk'))
        shutil.rmtree(self.root / 'none-a', ignore_errors=True)
        shutil.rmtree(self.root / 'none-b', ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
