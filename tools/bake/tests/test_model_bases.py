"""The bases a model's slot is built on (material_bases.py, model_writer.py, material_recipe.py; the asset library plan,
8.3 and 8.4, stage L1d): each slot's plan from its file's alpha mode and its record's base and backs, built opaque with
a warning naming its base where that base is not offered, the bases' table in the geometry cache's key, a trial's
switch, backs drawn from behind in a part of their own; and on the install's URB_Bar a model of five slots built with
every base switched on as a trial does, read back: each instance's class, parent, physical material, texture
parameters, formats and entry, its mesh's sections and its backs."""
import os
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
import asset_model  # noqa: E402
import material_bases  # noqa: E402
import shared_fixtures as sf  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = 'TheWorld.PersistentLevel.'


class Trying:
    """Every base switched on, as a trial does, for the `with` block."""
    def __init__(self, keys=(('*',),)):
        self.keys = set(keys)

    def __enter__(self):
        self.kept = set(material_bases.TRYING)
        material_bases.TRYING.clear()
        material_bases.TRYING.update(self.keys)

    def __exit__(self, *_):
        material_bases.TRYING.clear()
        material_bases.TRYING.update(self.kept)


def record(**slots):
    """The bases model's record, its slots changed by name ({name: {field: value}})."""
    out = dict(size=1.0, pivot=[0, 0, 0], collision=dict(mode='hulls'), light=dict(density=0.2),
               slots=[dict(name=n, source=k) for k, n in enumerate(('Solid', 'Fence', 'Pane', 'Sheet', 'Lamp'))])
    for slot in out['slots']:
        slot.update(slots.get(slot['name'], {}))
    return out


class Offered:
    """OFFERED's statuses of `keys` set to 'built' (not played) for the `with` block: a base a game run has not passed."""
    def __init__(self, *keys):
        self.keys = keys

    def __enter__(self):
        self.kept = {k: material_bases.OFFERED[k] for k in self.keys}
        for k in self.keys:
            material_bases.OFFERED[k] = ('built', 'a test')

    def __exit__(self, *_):
        material_bases.OFFERED.update(self.kept)


class Plans(unittest.TestCase):
    def rows(self, rec=None):
        return {r['name']: r for r in asset_model.geometry(rec or record(), sf.bases_model())['materials']}

    def test_what_a_files_slot_gets_by_default_now_that_exp_196_passed_its_bases(self):
        """EXP-196 played the cut-outs, the glowing base and backs: a slot gets them by itself, glass alone not (its
        base built and not passed: built opaque, saying so)."""
        with Trying(()):
            rows = self.rows(record(Sheet=dict(backs=True), Lamp=dict(base='PROP_DifEms_Nrm')))
        self.assertEqual({n: (r['built'], r['base'], r['route'], r['backs']) for n, r in rows.items()}, dict(
            Solid=('OPAQUE', 'PROP_Objects', 'copy', False), Fence=('MASK', 'PROP_DifOpc_Nrm', 'recipe', False),
            Pane=('OPAQUE', 'PROP_Objects', 'copy', False), Sheet=('OPAQUE', 'PROP_Objects', 'copy', True),
            Lamp=('OPAQUE', 'PROP_DifEms_Nrm', 'recipe', False)))
        self.assertEqual(rows['Fence']['cutoff'], 0.5)
        self.assertNotIn('slot-opaque', [n['code'] for n in rows['Fence']['notes']])
        # (backs stay off unless the record asks: a double-sided slot without `backs` is built from its front)
        with Trying(()):
            plain = self.rows(record())
        self.assertFalse(plain['Sheet']['backs'])
        self.assertTrue(plain['Sheet']['doubleSided'])

    def test_a_kind_whose_base_is_not_offered_is_built_opaque_and_says_so(self):
        """Glass, whose base EXP-196 left unclear, is the example: built opaque on PROP_Objects with a warning naming
        PROP_Glass; an opaque base, a cut-out's or backs not passed are said the same way."""
        with Trying(()):
            rows = self.rows(record(Sheet=dict(backs=True), Lamp=dict(base='PROP_DifEms_Nrm')))
        pane = next(n for n in rows['Pane']['notes'] if n['code'] == 'slot-opaque')
        self.assertIn('PROP_Glass', pane['words'])
        self.assertIn('see-through', pane['words'])
        self.assertIn('EXP-196', pane['words'])
        self.assertIn('shaded side', pane['words'])
        self.assertNotIn('not yet drawn', pane['words'])
        with Trying(()), Offered(('PROP_DifOpc_Nrm', 'cutout', 'recipe'), ('PROP_DifEms_Nrm', 'opaque', 'recipe'),
                                 ('backs',)):
            rows = self.rows(record(Sheet=dict(backs=True), Lamp=dict(base='PROP_DifEms_Nrm')))
        self.assertEqual({n: (r['built'], r['base'], r['route']) for n, r in rows.items()},
                         {n: ('OPAQUE', 'PROP_Objects', 'copy') for n in rows})
        fence = next(n for n in rows['Fence']['notes'] if n['code'] == 'slot-opaque')
        self.assertIn('PROP_DifOpc_Nrm', fence['words'])
        self.assertIn('cut at 0.5', fence['words'])
        self.assertIn('slot-backs-unavailable', [n['code'] for n in rows['Sheet']['notes']])
        self.assertIn('slot-base-unavailable', [n['code'] for n in rows['Lamp']['notes']])
        for words in [n['words'] for r in rows.values() for n in r['notes']]:
            self.assertNotIn('untried', words)

    def test_a_trial_builds_each_on_its_base(self):
        with Trying():
            rows = self.rows(record(Sheet=dict(backs=True), Lamp=dict(base='PROP_DifEms_Nrm')))
        self.assertEqual({n: (r['built'], r['base'], r['route'], r['backs']) for n, r in rows.items()}, dict(
            Solid=('OPAQUE', 'PROP_Objects', 'copy', False), Fence=('MASK', 'PROP_DifOpc_Nrm', 'recipe', False),
            Pane=('BLEND', 'PROP_Glass', 'recipe', False), Sheet=('OPAQUE', 'PROP_Objects', 'copy', True),
            Lamp=('OPAQUE', 'PROP_DifEms_Nrm', 'recipe', False)))
        self.assertEqual(rows['Fence']['cutoff'], 0.5)
        glass = next(n for n in rows['Pane']['notes'] if n['code'] == 'slot-glass')['words']
        self.assertIn('picture', glass)
        # (a base that draws another kind is said and the kind's default taken)
        with Trying():
            rows = self.rows(record(Fence=dict(base='PROP_Glass')))
        self.assertEqual(rows['Fence']['base'], 'PROP_DifOpc_Nrm')
        self.assertIn('slot-base-kind', [n['code'] for n in rows['Fence']['notes']])
        # (and PROP_Objects cuts a cut-out by its packed mask where asked)
        with Trying():
            rows = self.rows(record(Fence=dict(base='PROP_Objects')))
        self.assertEqual((rows['Fence']['built'], rows['Fence']['base']), ('MASK', 'PROP_Objects'))

    def test_backs_are_the_fronts_turned_round_in_parts_of_their_own(self):
        with Trying(()):
            geo = asset_model.geometry(record(Sheet=dict(backs=True)), sf.bases_model())
            plain = asset_model.geometry(record(), sf.bases_model())
        n = plain['triangles']
        sheet = np.flatnonzero(plain['material'] == 3)
        self.assertEqual(geo['triangles'], n + len(sheet))
        self.assertEqual(int(geo['back'].sum()), len(sheet))
        self.assertFalse(plain['back'].any())
        back = slice(n, None)
        self.assertTrue(np.allclose(geo['positions'][back], plain['positions'][sheet][:, [0, 2, 1]]))
        self.assertTrue(np.allclose(geo['normals'][back], -plain['normals'][sheet][:, [0, 2, 1]]))
        if plain.get('tangents') is not None:
            self.assertTrue(np.allclose(geo['tangents'][back][..., 3], -plain['tangents'][sheet][:, [0, 2, 1]][..., 3]))
        # (each faces away from its front: its winding's normal against its corners' normals)
        p = geo['positions'][back]
        face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        self.assertTrue((np.einsum('ij,ij->i', face, geo['normals'][back].sum(1)) > 0).all())
        self.assertEqual(geo['parts'][-1], 'Sheet (back)')
        self.assertTrue((geo['part'][back] == len(geo['parts']) - 1).all())
        # (the collision is the front's alone)
        self.assertEqual(len(geo['collision']['pieces']), len(plain['collision']['pieces']))

    def test_the_cache_follows_the_table_and_a_trial_switches_by_the_environment(self):
        with Trying(()):
            off = asset_model.entry_name('a' * 64)
        with Trying():
            on = asset_model.entry_name('a' * 64)
        self.assertNotEqual(off, on)
        kept = os.environ.get('XMW_TRY_BASES')
        try:
            os.environ['XMW_TRY_BASES'] = 'PROP_DifOpc_Nrm/cutout/recipe, backs'
            self.assertEqual(material_bases._from_environment(), {('PROP_DifOpc_Nrm', 'cutout', 'recipe'), ('backs',)})
        finally:
            if kept is None:
                os.environ.pop('XMW_TRY_BASES', None)
            else:
                os.environ['XMW_TRY_BASES'] = kept

    def test_the_records_bases_are_the_tables_slot_bases_and_an_older_record_reads(self):
        sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
        import asset_store
        self.assertEqual(set(asset_store.SLOT_BASES),
                         {b for b, v in material_bases.BASES.items() if v['use'] == 'slot'})
        with tempfile.TemporaryDirectory() as tmp:
            store = asset_store.AssetStore(Path(tmp))
            store.import_model(sf.bases_model(), name='Bases', asset_id='bases', file_name='bases.glb')
            path = store.record_path('model', 'bases')
            before = path.read_bytes()
            rec = store.load('model', 'bases')
            self.assertTrue(all(set(s) == {'name', 'source'} for s in rec['slots']))
            with Trying():
                asset_model.geometry(rec, sf.bases_model())
            self.assertEqual(path.read_bytes(), before)

    def test_the_offered_table_is_the_support_tables_rows(self):
        """material_bases.OFFERED is the support table's section on the Build's bases (its statuses and evidence's EXP)."""
        text = (HERE.parents[2] / 'research' / 'evidence' / 'asset-library-support.md').read_text(encoding='utf-8')
        section = text.split("## A model's slots on the Build's bases", 1)[1].split('\n## ', 1)[0]
        rows = {}
        for line in section.splitlines():
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if len(cells) == 6 and cells[0] not in ('Base', '---'):
                key = ('backs',) if cells[0] == 'backs' else (cells[0].strip('`'), cells[1], cells[2])
                rows[key] = 'played' if 'played**' in cells[3] else 'built' if cells[3].startswith('built') else cells[3]
        self.assertEqual(rows, {k: v[0] for k, v in material_bases.OFFERED.items()})

    def test_a_request_names_each_slots_plan_or_none(self):
        import model_writer
        rec = record()
        gen = dict(build=dict(slots=[dict(base='PROP_DifOpc_Nrm', route='recipe', built='MASK', cutoff=0.5, backs=False)]))
        self.assertEqual(model_writer.slot_plans(gen, dict(slots=rec['slots'][:1])),
                         [dict(base='PROP_DifOpc_Nrm', route='recipe', draws='cutout', cutoff=0.5, backs=False)])
        self.assertEqual(model_writer.slot_plans(dict(build={}), dict(slots=rec['slots'][:2]))[1]['route'], 'copy')
        for bad in ([dict(base='PROP_DifOpc_Nrm', route='copy', built='MASK', cutoff=0.5, backs=False)],
                    [dict(base='Nope', route='recipe', built='MASK', cutoff=0.5, backs=False)],
                    [dict(base='PROP_Glass', route='recipe', built='BLEND', cutoff=0.5, backs='yes')]):
            with self.assertRaises(ValueError):
                model_writer._check_plans(bad)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Built(unittest.TestCase):
    """The bases model built on the install's URB_Bar with every base switched on (as EXP-196's trial builds it)."""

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
        store.import_model(sf.bases_model(), name='Bases', asset_id='bases', file_name='bases.glb')
        rec = store.load('model', 'bases')
        rec['slots'][3]['backs'] = True
        rec['slots'][4]['base'] = 'PROP_DifEms_Nrm'
        store.save('model', 'bases', {k: v for k, v in rec.items() if k not in (
            'schema', 'schemaVersion', 'id', 'revision', 'savedAt', 'created', 'files')}, expected=rec['revision'])
        with Trying():
            doc = dict(added=[dict(actor=PL + 'Bases_copy1', generated=dict(kind='model', version=1,
                                                                             model=dict(asset='bases', revision=1)))])
            cls.pins = asset_pins.capture(store, doc, root / 'pins')
            cls.pins.cache = root / 'cache'
            record = cls.pins.model('bases')['record']
            cls.revision = cls.pins.row('model', 'bases')['revision']
            g = dict(kind='model', version=1, model=dict(asset='bases', revision=cls.revision))
            geo = cls.pins.geometry('bases')
            cls.geo = geo
            key = made_model.variant_key(cls.pins.row('model', 'bases')['digest'], asset_refs.scale_of(g), 'hulls', 0.2)
            box = made_model.local_box(geo, [1.0, 1.0, 1.0], 0.2, None, key)
            plans = [dict(base=r['base'], route=r['route'], built=r['built'], cutoff=r['cutoff'], backs=r['backs'])
                     for r in geo['materials']]
            g['build'] = dict(digest=cls.pins.row('model', 'bases')['digest'], cut=[0, 1], placement='Bases_copy1',
                              collides=True, roles=piece_flags.model_roles(record), box=box, slots=plans)
            copies = [dict(actor='XComLevelActor_131', label='Bases_copy1', location=[-1728.0, -1100.0, 0.0],
                           rotation=[0, 0, 0], generated=g)]
            out = cls.out = root / 'out'
            cls.m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Bases', copies, assets=root / 'pins',
                                                             asset_cache=root / 'cache'))
        cls.q = Package(out / 'Bases.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def instances(self):
        q = self.q
        comp = q.own(self.sec['Bases_copy1'], 'StaticMeshComponent')
        return [r for r in q.refs(q.effective(comp, 'Materials'))]

    def test_each_slot_is_an_instance_of_its_base_with_its_textures(self):
        q = self.q
        mats = self.instances()
        self.assertEqual(len(mats), 5)
        want = dict(Solid=('PROP_Objects', 'PhysicalMaterials.PM_Metal'),
                    Fence=('PROP_DifOpc_Nrm', 'PhysicalMaterials.PM_Metal'),
                    Pane=('PROP_Glass', None), Sheet=('PROP_Objects', 'PhysicalMaterials.PM_Metal'),
                    Lamp=('PROP_DifEms_Nrm', 'PhysicalMaterials.PM_Metal'))
        formats = {}
        for name, m in zip(('Solid', 'Fence', 'Pane', 'Sheet', 'Lamp'), mats):
            self.assertEqual(q.cls(m), 'MaterialInstanceConstant')
            base, phys = want[name]
            self.assertEqual(q.name(q.own(m, 'Parent')), material_bases.master(base), name)
            got = q.own(m, 'PhysMaterial')
            self.assertEqual(q.name(got) if got else None, phys, name)
            self.assertEqual(q.exports[m - 1]['flags'], 0x000F000500000000)
            params = {row[('ParameterName', 0)]['value']: row[('ParameterValue', 0)]['value']
                      for row in q.structs(q.own(m, 'TextureParameterValues'))}
            self.assertEqual(sorted(params), sorted(p for p, _ in material_bases.BASES[base]['textures']), name)
            for p, t in params.items():
                self.assertEqual(q.cls(t), 'Texture2D')
                self.assertTrue(q.name(t).startswith('XComMapEdGeo.Materials.XMW_bases_'), q.name(t))
                formats[(name, p)] = q.own(t, 'Format')
            self.assertFalse(q.own(m, 'bHasStaticPermutationResource'))
        self.assertEqual(formats[('Fence', 'Diffuse')], 'PF_DXT5')
        self.assertEqual(formats[('Lamp', 'Diffuse')], 'PF_DXT5')
        self.assertEqual(formats[('Solid', 'Diffuse')], 'PF_DXT1')
        self.assertEqual(formats[('Pane', 'ReflectionMap')], 'PF_DXT1')
        # (values: the glow on the lamp, a grey highlight where no packed mask carries one)
        lamp = {row[('ParameterName', 0)]['value']: row[('ParameterValue', 0)]['value']
                for row in q.structs(q.own(mats[4], 'ScalarParameterValues'))}
        self.assertEqual(lamp, dict(EmsValue=1.0))
        vec = {row[('ParameterName', 0)]['value']: row[('ParameterValue', 0)]['value']
               for row in q.structs(q.own(mats[1], 'VectorParameterValues'))}
        self.assertEqual(vec['SpcColor_SpcGloss'][3], 10.0)
        written = {i['slot']: i for i in self.m['nativeCopies']['models']['instances']}
        self.assertEqual([written[k]['route'] for k in range(5)], ['copy', 'recipe', 'recipe', 'copy', 'recipe'])

    def test_a_cut_outs_texture_keeps_its_alpha_on_its_side_of_the_threshold(self):
        import dxt5
        q = self.q
        fence = self.instances()[1]
        params = {row[('ParameterName', 0)]['value']: row[('ParameterValue', 0)]['value']
                  for row in q.structs(q.own(fence, 'TextureParameterValues'))}
        t = params['Diffuse']
        self.assertIsNone(q.own(t, 'CompressionNoAlpha'))
        r = q.native(t)
        # (the native data as material_make.texture_data writes it: the source art's empty record, the mips' count, then
        # each mip's record, its blocks and its sides)
        at = r.pos + 16
        count = struct.unpack_from('<i', r.data, at)[0]
        self.assertGreater(count, 4)
        _, n, size, _ = struct.unpack_from('<4i', r.data, at + 4)
        blocks = bytes(r.data[at + 20:at + 20 + size])
        side = q.own(t, 'SizeX')
        self.assertEqual(struct.unpack_from('<2i', r.data, at + 20 + size), (side, side))
        image = dxt5.decode_image(blocks, side, side)
        alpha = image[:, :, 3] / (255.0 if image.max() > 1.0 else 1.0)
        kept = (alpha >= material_bases.THRESHOLD).mean()
        self.assertTrue(0.2 < kept < 0.9, kept)

    def test_the_forecast_weighs_its_textures_and_instances_as_built(self):
        """The forecast (asset_weight.forecast, with every base tried as the build was) against the measured table of
        the build: the same textures (DXT5 where built so), the same instances (a recipe's its own length, the copy's
        the control's), byte for byte, and the meshes within a tenth (the backs among their triangles)."""
        sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
        import asset_weight
        import model_weight
        with Trying():
            record = self.pins.model('bases')['record']
            files = {'model.glb': bytes(self.pins.model('bases')['data'])}
            instance = self.control_data()
            table, counted = asset_weight.forecast(record, files, self.pins.row('model', 'bases')['digest'],
                                                   self.pins.cache, instance=instance)
        measured = model_weight.measure(self.out / 'Bases.upk', self.m)
        f, m = table['assets'][0], measured['assets'][0]
        for kind in ('texture', 'material'):
            self.assertEqual(sorted((e['name'].rsplit('.', 1)[-1], e['bytes']) for e in f['exports'] if e['kind'] == kind),
                             sorted((e['name'].rsplit('.', 1)[-1], e['bytes']) for e in m['exports'] if e['kind'] == kind),
                             kind)
        self.assertLess(abs(f['bytes']['mesh'] - m['bytes']['mesh']), m['bytes']['mesh'] / 10)
        self.assertEqual(counted['instances'], 5)

    def control_data(self):
        from package import Package
        p = Package(str(BAR))
        e = p.exports[p.by_name[material_bases.CONTROL] - 1]
        return bytes(p.data[e['off']:e['off'] + e['size']])

    def test_a_brought_master_is_counted_with_its_expressions_and_textures(self):
        import model_weight
        q = self.q
        glass = material_bases.master('PROP_Glass')
        names = model_weight.master_rows(q, glass)
        self.assertEqual(names[0], glass)
        self.assertIn('PhysicalMaterials.PM_Glass', names)
        self.assertTrue(any(q.cls(q.by_name[n]) == 'Texture2D' for n in names))
        self.assertTrue(any(q.cls(q.by_name[n]).startswith('MaterialExpression') for n in names))
        self.assertEqual(model_weight.master_rows(q, glass, {glass}), [])
        # (a map that held none of it: the measured table counts it with the slot's asset, once)
        table = model_weight.measure(self.out / 'Bases.upk', self.m, self.empty_source())
        brought = [e for e in table['assets'][0]['exports'] if e.get('brought')]
        self.assertIn(glass, [e['name'] for e in brought])
        self.assertEqual(len({e['name'] for e in brought}), len(brought))

    def empty_source(self):
        # (a package holding no master: a made-up one, as the shared fixtures make them)
        path = self.out / 'empty.upk'
        if not path.is_file():
            path.write_bytes(sf.made_up_package()[0])
        return path

    def test_its_mesh_has_a_section_a_slot_and_the_sheets_backs(self):
        import gen_mesh
        q = self.q
        mesh = q.own(q.own(self.sec['Bases_copy1'], 'StaticMeshComponent'), 'StaticMesh')
        lod = gen_mesh.read(q, mesh)['lods'][0]
        self.assertEqual(len(lod['sections']), 5)
        tris = [s['triangles'] for s in lod['sections']]
        self.assertEqual(tris[3], 24)       # (the sheet's twelve and their twelve backs)
        self.assertEqual(tris[0], 12)
        self.assertEqual(int(self.geo['back'].sum()), 12)


if __name__ == '__main__':
    unittest.main()
