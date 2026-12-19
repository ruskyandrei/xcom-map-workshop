"""A placed model written by the Build (model_writer.py, material_make.py, frac_walls.add_walls, native_copy.py; the
asset library plan, 7.2 and 8.3): its textures as the game's of their role (F-433), mips to one texel through the
threaded encoder and kept in the cache, and, on the install's URB_Bar, two equal placements sharing their mesh and
textures, a mirrored one its own mesh at actor scale one, its slots' instances in the made pieces' Materials group,
simple collision, its flags a structure's and every copy in the level's actor list. The proof's texture tests
(test_model_import.py's Textures) are these now; its 'custom' skin is refused."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import labpaths  # noqa: E402
import material_make  # noqa: E402
import model_file  # noqa: E402
import shared_fixtures as sf  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = 'TheWorld.PersistentLevel.'


class Names:
    """A grower's name table, enough for texture_data."""
    def __init__(self):
        self.names = []

    def name(self, text):
        if text not in self.names:
            self.names.append(text)
        return self.names.index(text)


def props(g, data):
    """(name, value) of a texture's tagged properties as texture_data wrote them, and where they end."""
    at, out = 4, []
    while True:
        name, _, kind, _, size, index = struct.unpack_from('<iiiiii', data, at)
        at += 24
        if g.names[name] == 'None':
            return out, at - 16
        if g.names[kind] == 'ByteProperty':
            value = g.names[struct.unpack_from('<iiii', data, at)[2]]
            at += 16
        elif g.names[kind] == 'BoolProperty':
            value = bool(data[at])
            at += 1
        elif g.names[kind] == 'FloatProperty':
            value = struct.unpack_from('<f', data, at)[0]
            at += 4
        else:
            value = struct.unpack_from('<i', data, at)[0]
            at += size
        out.append((g.names[name], value))


class Textures(unittest.TestCase):
    def setUp(self):
        self.model = model_file.read(sf.box_model())

    def test_a_slots_three_textures_by_role(self):
        t = material_make.slot_textures(self.model, 0)
        self.assertEqual(sorted(t), sorted(material_make.ROLES))
        self.assertEqual({r: v['side'] for r, v in t.items()}, dict(Diffuse=64, Normal=64, Spc_Ems_Mpc_Opc=64))
        normal = t['Normal']['make']()
        self.assertTrue(np.allclose(np.linalg.norm(normal * 2 - 1, axis=2), 1.0))
        # (no material: white, flat, dull, and no glow)
        none = material_make.slot_textures(self.model, None)
        self.assertTrue(np.allclose(none['Diffuse']['make'](), 1.0))
        self.assertTrue(np.allclose(none['Spc_Ems_Mpc_Opc']['make']()[:, :, 1], 0.0))
        self.assertNotEqual(none['Diffuse']['key'], t['Diffuse']['key'])

    def test_a_mask_is_stored_srgb_so_the_shader_reads_what_was_painted(self):
        value = np.full((4, 4, 3), 0.5)
        stored = material_make.levels('Spc_Ems_Mpc_Opc', value)[0]
        self.assertAlmostEqual(float(stored[0, 0, 0]), 0.7354, places=3)
        self.assertAlmostEqual(float(material_make.to_linear(stored)[0, 0, 0]), 0.5, places=6)
        # (colour halves in linear light: black and white average to linear grey, stored as its sRGB code)
        chequer = np.zeros((2, 2, 3))
        chequer[0, 0] = chequer[1, 1] = 1.0
        self.assertAlmostEqual(float(material_make.levels('Diffuse', chequer)[1][0, 0, 0]), 0.7354, places=3)

    def test_a_mip_chain_goes_down_to_one_texel_in_whole_blocks(self):
        mips = material_make.encode('Diffuse', np.full((64, 64, 3), 0.5))
        self.assertEqual([m[0] for m in mips], [64, 32, 16, 8, 4, 4, 4])
        self.assertEqual([len(m[2]) for m in mips], [8 * 256, 8 * 64, 8 * 16, 8 * 4, 8, 8, 8])

    def test_mips_are_kept_in_the_cache_by_their_key(self):
        with tempfile.TemporaryDirectory() as cache:
            calls = []

            def make():
                calls.append(1)
                return np.full((16, 16, 3), 0.25)
            a = material_make.encoded(cache, 'Normal', 'k' * 64, make)
            b = material_make.encoded(cache, 'Normal', 'k' * 64, make)
            self.assertEqual(a, b)
            self.assertEqual(len(calls), 1)
            self.assertTrue((Path(cache) / 'materials' / 'custom' / ('k' * 64) / 'mips').is_file())

    def test_each_role_saves_the_games_properties(self):
        g = Names()
        mips = material_make.encode('Normal', np.full((8, 8, 3), 0.5))
        found, end = props(g, material_make.texture_data(g, mips, 'Normal', 7, 1000))
        d = dict(found)
        self.assertIs(d['SRGB'], False)
        self.assertEqual(d['CompressionSettings'], 'TC_Normalmap')
        self.assertEqual(d['LODGroup'], 'TEXTUREGROUP_WorldNormalMap')
        self.assertEqual([v for k, v in found if k == 'UnpackMin'], [-1.0, -1.0, -1.0])
        self.assertIs(d['NeverStream'], True)
        for role in ('Diffuse', 'Spc_Ems_Mpc_Opc'):
            d = dict(props(g, material_make.texture_data(g, mips, role, 7, 1000))[0])
            # (sRGB, TC_Default and the World group are the class's defaults, which the game's own leave unsaved)
            self.assertNotIn('SRGB', d)
            self.assertNotIn('CompressionSettings', d)
            self.assertNotIn('LODGroup', d)

    def test_a_textures_data_reads_back_mip_by_mip(self):
        g = Names()
        mips = material_make.encode('Diffuse', np.full((8, 8, 3), 0.5))
        data = material_make.texture_data(g, mips, 'Diffuse', 3, 5000)
        _, at = props(g, data)
        at += 16          # (the source art: an empty bulk record)
        count = struct.unpack_from('<i', data, at)[0]
        self.assertEqual(count, len(mips))
        at += 4
        for width, height, pixels in mips:
            _, size, _, offset = struct.unpack_from('<iiii', data, at)
            self.assertEqual(offset, 5000 + at + 16)
            self.assertEqual(data[at + 16:at + 16 + size], pixels)
            at += 16 + size
            self.assertEqual(struct.unpack_from('<ii', data, at), (width, height))
            at += 8

    def test_a_custom_skin_of_the_proof_is_refused(self):
        import made_shell
        with self.assertRaises(made_shell.ShellError):
            made_shell.check_skin(dict(look=dict(mesh='m', material='x'), map=dict(repeat=128), custom=dict(model='a')), 0)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ModelBuild(unittest.TestCase):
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
        root = Path(cls.tmp.name)
        store = AssetStore(root / 'assets')
        store.import_model(sf.box_model(size=(2.0, 1.0, 4.0)), name='Crate', asset_id='crate', file_name='crate.glb')
        # (a second asset of the same name and a changed slot: its names its own)
        g2 = sf.Glb()
        textures = [g2.picture(sf.png_bytes(c), n) for c, n in (((20, 200, 50), 'base'), ((128, 128, 255), 'normal'))]
        mat = g2.material('Baked', base=textures[0], normal=textures[1])
        pos, nrm, uv, idx = sf.box_arrays((1.0, 1.0, 1.0))
        g2.scene([g2.node(g2.mesh(pos, idx, nrm, uv, mat), name='Box')])
        store.import_model(g2.data(), name='Crate', asset_id='crate-2', file_name='crate.glb')
        placements = [('Crate_copy1', 'crate', None, [-1728.0, -1100.0, 0.0]), ('Crate_copy2', 'crate', None, [-1728.0, -900.0, 0.0]),
                      ('Crate_copy3', 'crate', [-1, 1.25, 1], [-1728.0, -700.0, 0.0]),
                      ('Other_copy4', 'crate-2', None, [-1728.0, -500.0, 0.0])]
        doc = dict(added=[dict(actor=PL + n, generated=dict(kind='model', version=1, model=dict(asset=a, revision=1),
                                                             **({'scale': s} if s else {})))
                          for n, a, s, _ in placements])
        cls.pins = asset_pins.capture(store, doc, root / 'pins')
        cls.pins.cache = root / 'cache'
        copies = []
        for n, a, s, at in placements:
            record = cls.pins.model(a)['record']
            g = dict(kind='model', version=1, model=dict(asset=a, revision=1), **({'scale': s} if s else {}))
            scale = asset_refs.scale_of(g)
            geo = cls.pins.geometry(a)
            key = made_model.variant_key(cls.pins.row('model', a)['digest'], scale, 'hulls', 0.2)
            box = made_model.local_box(geo, scale, 0.2, None, key)
            g['build'] = dict(digest=cls.pins.row('model', a)['digest'], cut=[0, 1], placement=n, collides=True,
                              roles=piece_flags.model_roles(record), box=box)
            copies.append(dict(actor='XComLevelActor_131', label=n, location=at, rotation=[0, 0, 0], generated=g))
        # (a placement large enough to be cut into meshes, each its own copy, as the compiler makes them: F-580)
        big = [15, 15, 15]
        digest = cls.pins.row('model', 'crate')['digest']
        key = made_model.variant_key(digest, big, 'hulls', 0.2)
        lay = made_model.layout(cls.pins.geometry('crate'), big, 0.2, key)
        cls.cuts = len(lay['cuts'])
        for k in range(cls.cuts):
            lo, hi = lay['boxes'][k]
            g = dict(kind='model', version=1, model=dict(asset='crate', revision=1), scale=big)
            g['build'] = dict(digest=digest, cut=[k, cls.cuts], placement='Big', collides=True,
                              roles=piece_flags.model_roles(cls.pins.model('crate')['record']),
                              box=[float(v) for j in range(3) for v in (lo[j], hi[j])])
            copies.append(dict(actor='XComLevelActor_131', label='Big_part%d' % (k + 1), location=[-2400.0, -300.0, 0.0],
                               rotation=[0, 0, 0], generated=g))
        out = root / 'out'
        cls.m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Models', copies, assets=root / 'pins',
                                                         asset_cache=root / 'cache'))
        cls.q = Package(out / 'Models.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}
        cls.rec = {r['label']: r for r in cls.m['nativeCopies']['generatedWalls']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def mesh(self, label):
        q = self.q
        return q.own(q.own(self.sec[label], 'StaticMeshComponent'), 'StaticMesh')

    def test_equal_placements_share_a_mesh_and_a_mirrored_one_has_its_own(self):
        q = self.q
        self.assertEqual(self.mesh('Crate_copy1'), self.mesh('Crate_copy2'))
        self.assertNotEqual(self.mesh('Crate_copy1'), self.mesh('Crate_copy3'))
        self.assertTrue(q.name(self.mesh('Crate_copy1')).startswith('XComMapEdGeo.Model_crate_'), q.name(self.mesh('Crate_copy1')))
        # (engine scale one on the actor and its component: the placement's scale is in the mesh, F-319)
        for label in ('Crate_copy3', 'Crate_copy1'):
            a = self.sec[label]
            self.assertEqual(list(q.effective(a, 'DrawScale3D', [1.0, 1.0, 1.0])), [1.0, 1.0, 1.0])
            self.assertEqual(float(q.effective(a, 'DrawScale', 1.0)), 1.0)

    def test_its_materials_and_textures_are_written_once_in_the_group(self):
        q = self.q
        comp = q.own(self.sec['Crate_copy1'], 'StaticMeshComponent')
        mats = [q.name(r) for r in q.refs(q.effective(comp, 'Materials'))]
        self.assertEqual(len(mats), 1)
        self.assertTrue(mats[0].startswith('XComMapEdGeo.Materials.XMW_crate_'), mats)
        other = q.refs(q.effective(q.own(self.sec['Crate_copy3'], 'StaticMeshComponent'), 'Materials'))
        self.assertEqual([q.name(r) for r in other], mats)
        written = self.m['nativeCopies']['models']
        self.assertEqual(len(written['instances']), 2)
        names = [t['name'].lower() for t in written['textures']]
        self.assertEqual(len(names), len(set(names)))
        # (two assets of one name: their instances and textures their own, by their ids and contents)
        self.assertEqual(len({i['name'] for i in written['instances']}), 2)
        tex = {t['role']: q.by_name['XComMapEdGeo.Materials.' + t['name']] for t in written['textures'] if t['asset'] == 'crate'}
        self.assertIs(q.own(tex['Normal'], 'SRGB'), False)
        self.assertEqual(q.own(tex['Normal'], 'LODGroup'), 'TEXTUREGROUP_WorldNormalMap')
        self.assertIsNone(q.own(tex['Spc_Ems_Mpc_Opc'], 'SRGB'))
        self.assertEqual(q.cls(q.by_name['XComMapEdGeo.Materials']), 'Package')

    def test_a_section_a_slot_simple_collision_and_a_structures_flags(self):
        import gen_mesh
        q = self.q
        lod = gen_mesh.read(q, self.mesh('Crate_copy1'))['lods'][0]
        self.assertEqual(len(lod['sections']), 1)
        for name in ('UseSimpleLineCollision', 'UseSimpleBoxCollision', 'UseSimpleRigidBodyCollision'):
            self.assertIs(q.own(self.mesh('Crate_copy1'), name), True, name)
        rec = self.rec['Crate_copy1']
        self.assertEqual((rec['kind'], rec['asset'], rec['placement'], rec['cut'], rec['sections']),
                         ('model', 'crate', 'Crate_copy1', [0, 1], 1))
        self.assertEqual(rec['solids'], 1)
        flags = {f['label']: f for f in self.m['nativeCopies'].get('pieceFlags', {}).get('onCopies', [])}
        after = flags['Crate_copy1']['after']
        self.assertEqual({k: after[k] for k in ('walking', 'cover', 'sight', 'floor')},
                         dict(walking='on', cover='on', sight='on', floor='off'))
        self.assertEqual(q.cls(self.sec['Crate_copy1']), 'XComLevelActor')

    def test_each_copys_record_names_its_meshs_light_layout(self):
        """Stage L3a: the copy tool's record of a model copy carries its mesh's light key, layout digest, rectangle and
        triangles (made_model.build's `light`), which the manifest's modelLight takes; two equal placements share them,
        a mirrored and larger one has its own; the rectangle is the copy's lightmap's."""
        a, b, c = (self.rec['Crate_copy%d' % k]['layout'] for k in (1, 2, 3))
        self.assertEqual(a, b)
        self.assertNotEqual(a['key'], c['key'])
        self.assertNotEqual(a['layout'], c['layout'])
        for label in ('Crate_copy1', 'Crate_copy3'):
            self.assertEqual(self.rec[label]['layout']['rect'], self.rec[label]['lightmapRect'])
            self.assertEqual(self.rec[label]['layout']['triangles'], 12)
            self.assertEqual(len(self.rec[label]['layout']['layout']), 64)

    def test_every_cut_carries_its_solids_and_collides_as_the_first(self):
        """F-580: a model cut into meshes, each its own actor: every solid in exactly one mesh's body setup, each
        mesh's bounds holding its solids, and every cut's actor, component and mesh set to collide as the first's (its
        own component its collision component)."""
        import tile_world
        q = self.q
        self.assertGreater(self.cuts, 1)
        labels = ['Big_part%d' % (k + 1) for k in range(self.cuts)]
        solids = 0
        seen = []
        for label in labels:
            a = self.sec[label]
            comp = q.own(a, 'StaticMeshComponent')
            mesh = q.own(comp, 'StaticMesh')
            mc = tile_world.MeshCollision(q, mesh)
            solids += len(mc.solids)
            bounds = __import__('gen_mesh').read(q, mesh)['bounds']
            for verts, _, _, _ in mc.solids:
                for p in verts:
                    self.assertTrue(all(abs(p[k] - bounds[k]) <= bounds[3 + k] + 0.01 for k in range(3)), (label, p))
            seen.append(dict(actor=(q.own(a, 'bCollideActors'), q.own(a, 'CollisionComponent') == comp,
                                    q.cls(a), q.own(a, 'bPathColliding')),
                             component=(q.own(comp, 'CollideActors'), q.own(comp, 'BlockRigidBody'),
                                        q.exports[comp - 1]['arch']),
                             mesh=tuple(q.own(mesh, k) for k in ('UseSimpleLineCollision', 'UseSimpleBoxCollision',
                                                                  'UseSimpleRigidBodyCollision'))))
        self.assertEqual(solids, 1)         # (the crate's one hull, given to one cut)
        self.assertTrue(all(s == seen[0] for s in seen), seen)
        self.assertEqual(seen[0]['actor'][:2], (True, True))
        self.assertEqual(seen[0]['mesh'], (True, True, True))

    def test_every_copy_is_in_the_levels_actor_list(self):
        import native_copy
        listed = set(native_copy.level_actors(self.q))
        for label, export in self.sec.items():
            self.assertIn(export, listed, label)


class ShadowMapWeight(unittest.TestCase):
    """KB-114 (F-577, F-695): a placement's shadow map is in its component's detail levels' light data, not a
    ShadowMaps property; the measured weight counts it, and its texture where it is the placement's own.

    EXP-192's two placements, read back from its played package: each a ShadowMap2D of 193 bytes and its own
    ShadowMapTexture2D of 256 by 1,024 (G8, kept whole) of 350,053 bytes, which the game listed at 341 KB. Measured
    again with them, that build's memory is 5,782,127 bytes (5,081,635 before) against the 5,744,640 the two placements
    add in the game: the game's count 0.65 % under the manifest, where it was 13 % over it. A quick build's placement keeps its
    donor's shadow map, whose 1,024 by 1,024 texture 86 of the map's pieces share: only the 193 bytes are its own."""

    class Q:
        def __init__(self, exports):
            self.exports = [dict(size=0) for _ in range(max(exports) + 1)]
            self.kinds = exports

        def cls(self, i):
            return self.kinds.get(i, ('None', None))[0]

        def own(self, i, key, default=None):
            return self.kinds.get(i, (None, None))[1] if key == 'Texture' else default

        def effective(self, i, key, default=None):
            return default

        def name(self, i):
            return 'E%d' % i

    def lods(self, shadow):
        return dict(lods=[dict(lightmap=dict(slots=[dict(index=2), dict(index=3), dict(index=0)]), shadowMaps=shadow)])

    def test_its_shadow_map_and_own_texture_are_light(self):
        from unittest import mock
        import lightmap_fields
        import model_weight
        # (5 the component; 2, 3 its lightmap's textures; 10 its shadow map, 11 its own texture; 12 another piece's
        # shadow map, 13 the texture it shares with 14's)
        q = self.Q({2: ('LightMapTexture2D', None), 3: ('LightMapTexture2D', None), 10: ('ShadowMap2D', 11),
                    11: ('ShadowMapTexture2D', None), 12: ('ShadowMap2D', 13), 14: ('ShadowMap2D', 13),
                    13: ('ShadowMapTexture2D', None)})
        with mock.patch.object(lightmap_fields, 'component_fields', return_value=self.lods([10])):
            self.assertEqual(model_weight.own_light(q, 5), ['E2', 'E3', 'E10', 'E11'])
        with mock.patch.object(lightmap_fields, 'component_fields', return_value=self.lods([12])):
            self.assertEqual(model_weight.own_light(q, 5), ['E2', 'E3', 'E12'])
        self.assertGreaterEqual(model_weight.WEIGHT_VERSION, 2)


def noise_png(seed, side=512):
    """A picture of noise (it compresses as a real texture's would, not as one colour's)."""
    import io
    from PIL import Image
    rng = np.random.default_rng(seed)
    out = io.BytesIO()
    Image.fromarray(rng.integers(0, 255, (side, side, 3), dtype=np.uint8), 'RGB').save(out, 'PNG')
    return out.getvalue()


def model_copies(pins, placements, plain=False):
    """The copy tool's copies of `placements` ([(label, asset, scale, at)]) as the compiler makes them (with `plain`,
    the same donor copied as it is: the build without its assets)."""
    import asset_refs
    import made_model
    import piece_flags
    out = []
    for n, a, s, at in placements:
        c = dict(actor='XComLevelActor_131', label=n, location=at, rotation=[0, 0, 0])
        if not plain:
            record = pins.model(a)['record']
            g = dict(kind='model', version=1, model=dict(asset=a, revision=1), **({'scale': s} if s else {}))
            scale = asset_refs.scale_of(g)
            digest = pins.row('model', a)['digest']
            key = made_model.variant_key(digest, scale, 'hulls', 0.2)
            g['build'] = dict(digest=digest, cut=[0, 1], placement=n, collides=True, roles=piece_flags.model_roles(record),
                              box=made_model.local_box(pins.geometry(a), scale, 0.2, None, key))
            c['generated'] = g
        out.append(c)
    return out


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Weight(unittest.TestCase):
    """The weight table's disk figure against what the model really adds to the compressed map (the plan's 10.8)."""

    def test_the_disk_figure_is_what_the_file_grows_by_within_a_tenth(self):
        import asset_pins
        import model_weight
        import native_copy
        import package_edit
        from asset_store import AssetStore
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            g = sf.Glb()
            pics = [g.picture(noise_png(k), n) for k, n in enumerate(('base', 'normal', 'mr'))]
            mat = g.material('Noise', base=pics[0], normal=pics[1], mr=pics[2])
            pos, nrm, uv, idx = sf.box_arrays((2.0, 1.0, 4.0))
            g.scene([g.node(g.mesh(pos, idx, nrm, uv, mat), name='Box')])
            store = AssetStore(root / 'assets')
            store.import_model(g.data(), name='Noise', asset_id='noise', file_name='noise.glb')
            placements = [('Noise_copy1', 'noise', None, [-1728.0, -1100.0, 0.0]),
                          ('Noise_copy2', 'noise', [-1, 1, 1], [-1728.0, -800.0, 0.0])]
            doc = dict(added=[dict(generated=dict(kind='model', version=1, model=dict(asset='noise', revision=1)))])
            pins = asset_pins.capture(store, doc, root / 'pins')
            pins.cache = root / 'cache'
            sizes, fixtures = {}, {}
            for name, plain in (('With', False), ('Without', True)):
                out = root / name
                m = native_copy.build(native_copy.BuildState(str(BAR), out, name, model_copies(pins, placements, plain),
                                                             assets=root / 'pins', asset_cache=root / 'cache'))
                package_edit.compress_package(out / ('%s.upk' % name), out / ('%s.small.upk' % name))
                sizes[name] = (out / ('%s.small.upk' % name)).stat().st_size
                fixtures[name] = m
            table = model_weight.measure(root / 'With' / 'With.small.upk', fixtures['With'])
            grew = sizes['With'] - sizes['Without']
            self.assertGreater(grew, 300000)
            self.assertLess(abs(table['disk'] - grew), grew / 10, (table['disk'], grew))
            a = table['assets'][0]
            self.assertEqual(a['id'], 'noise')
            # (two meshes, a scale each; three textures and one instance, written once)
            self.assertEqual(sum(1 for e in a['exports'] if e['kind'] == 'mesh' and not e.get('collision')), 2)
            self.assertEqual(sum(1 for e in a['exports'] if e['kind'] == 'texture'), 3)
            self.assertEqual(sum(1 for e in a['exports'] if e['kind'] == 'material'), 1)
            self.assertGreater(a['memory'], a['bytes']['texture'])
            self.assertIn('assets weigh', model_weight.line(table))


if __name__ == '__main__':
    unittest.main()
