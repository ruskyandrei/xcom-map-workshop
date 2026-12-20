"""What the page reads of the user's assets (asset_page.py; the asset library plan, 10.7 and 8.5): the listing, a
model's page record and its files by digest, the triangles at a signed scale held to model_scale_cases.json (which the
page's web/made_models.js scaledArrays passes too: shared_cases_test.mjs), and the server's routes: reads only, the
files served from the cache by their exact form, never the assets folder.

Write the case file again (after a deliberate change of the rule) with
    python -B tools/viewer/tests/test_asset_page.py --write-cases"""
import hashlib
import json
import shutil
import struct
import sys
import tempfile
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import urlopen

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_page  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402

CASES = HERE / 'model_scale_cases.json'
SCALES = (('scale one', [1, 1, 1]), ('stretched along Y', [1, 1.25, 1]), ('mirrored on X', [-1, 1, 1]),
          ('mirrored on two axes', [-1, -1, 1]), ('mirrored on all three, shrunk', [-0.5, -2, -0.75]),
          ('flattened, mirrored up', [3, 0.5, -1]))


def case_geometry():
    """A few triangles in the game's frame (asset_model.geometry's form): a box's corner of three faces whose corner
    normals lean as a smooth surface's do, a triangle whose texture is one point (the tangent's fallback), one of no
    area (left out), on two slots."""
    tris = [
        ([[0, 0, 0], [100, 0, 0], [0, 50, 0]], [[0, 0, -1], [0.3, 0, -0.95], [0, 0.3, -0.95]], [[0, 0], [1, 0], [0, 0.5]], 0),
        ([[0, 0, 0], [0, 0, 80], [100, 0, 0]], [[0, -1, 0], [0, -0.9, 0.4], [0.2, -0.98, 0]], [[0, 0], [0, 1], [1, 0]], 0),
        ([[0, 0, 0], [0, 50, 0], [0, 0, 80]], [[-1, 0, 0], [-1, 0, 0], [-1, 0, 0]], [[0.2, 0.3], [0.9, 0.3], [0.2, 0.8]], 1),
        ([[10, 10, 10], [40, 10, 10], [10, 40, 30]], [[0, 0, 1], [0, 0, 1], [0, 0, 1]], [[0.5, 0.5], [0.5, 0.5], [0.5, 0.5]], 1),
        ([[5, 5, 5], [6, 6, 6], [7, 7, 7]], [[0, 0, 1], [0, 0, 1], [0, 0, 1]], [[0, 0], [1, 0], [0, 1]], 0),
    ]
    n = np.array([t[1] for t in tris], np.float64)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return dict(positions=np.array([t[0] for t in tris], np.float64), normals=n,
                uvs=np.array([t[2] for t in tris], np.float64), part=np.zeros(len(tris), np.int64),
                material=np.array([[3, 7][t[3]] for t in tris], np.int64), parts=['Box'], slots=[3, 7],
                box=[0, 0, 0, 100, 50, 80], triangles=len(tris), notes=[], dropped=0)


def rounded(arrays):
    return {k: [round(float(v), 6) for v in arrays[k]] for k in ('positions', 'normals', 'tangents', 'uvs')}


def cases():
    geo = case_geometry()
    base = rounded(asset_page.page_arrays(geo))
    return dict(note='A model\'s triangles at a placement\'s signed scale (asset_page.page_arrays, from made_model.placed '
                     'and made_mesh\'s corner frames): `base` the page\'s triangles at scale one, each case those at its '
                     'scale. web/made_models.js scaledArrays makes each case\'s from `base`. Written by '
                     'test_asset_page.py --write-cases.',
                base=base, cases=[dict(name=name, scale=scale, expect=rounded(asset_page.page_arrays(geo, scale)))
                                  for name, scale in SCALES])


class ScaleCases(unittest.TestCase):
    def test_the_case_file_is_the_rule(self):
        kept = json.loads(CASES.read_text(encoding='utf-8'))
        now = cases()
        self.assertEqual(len(kept['cases']), len(SCALES))
        for key in ('positions', 'normals', 'tangents', 'uvs'):
            np.testing.assert_allclose(kept['base'][key], now['base'][key], atol=1e-5)
        for k, c in zip(kept['cases'], now['cases']):
            with self.subTest(c['name']):
                for key in ('positions', 'normals', 'tangents', 'uvs'):
                    np.testing.assert_allclose(k['expect'][key], c['expect'][key], atol=1e-5)

    def test_a_triangle_of_no_area_is_left_out_and_a_mirror_turns_the_corners(self):
        geo = case_geometry()
        one = asset_page.page_arrays(geo)
        self.assertEqual(len(one['slot']), 4)
        mirrored = asset_page.page_arrays(geo, [-1, 1, 1])
        # (the page's first triangle at scale one is the game's corners 0, 2, 1 in the page's axes; mirrored on X its
        # corners come in the other order, and its normal's X turns)
        self.assertEqual(one['positions'][3:6], [0.0, 0.0, 50.0])
        self.assertEqual(mirrored['positions'][3:6], [-100.0, 0.0, 0.0])
        self.assertTrue(all(abs(abs(w) - 1) < 1e-9 for w in one['tangents'][3::4]))

    def test_the_page_tangent_is_the_exports_form_of_the_builds(self):
        # (mesh.read_mesh writes a mesh's tangent as (t0, t2, t1, -sign): the Build's own frame, read back as the page
        # reads a map's pieces)
        geo = case_geometry()
        arrays = asset_page.page_arrays(geo)
        t = np.array(arrays['tangents']).reshape(-1, 4)
        n = np.array(arrays['normals']).reshape(-1, 3)
        self.assertTrue(np.allclose((t[:, :3] * n).sum(1), 0, atol=1e-9))


class Store(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='asset-page-'))
        self.store = AssetStore(self.root / 'assets')
        self.cache = self.root / 'cache'
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb', tags=['Prop'])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_the_listing_gives_each_models_facts_and_its_records_address(self):
        listed = asset_page.listing(self.store, self.cache)
        self.assertTrue(listed['folder'])
        [row] = listed['models']
        self.assertEqual((row['id'], row['name'], row['tags'], row['state'], row['revision']), ('crate', 'Crate', ['Prop'], 'ok', 1))
        self.assertEqual(row['record'], '/assets/models/crate.json')
        self.assertEqual(row['facts']['tiles'], [1.33, 2.67])
        self.assertEqual(row['facts']['triangles'], 12)
        self.assertEqual(asset_page.listing(self.store, self.cache, ['lamp'])['models'], [])
        self.assertEqual(asset_page.listing(None, self.cache),
                         dict(version=asset_page.PAGE_VERSION, models=[], folder=False))

    def test_a_models_solids_are_triangles_whether_boxes_or_hulls(self):
        # (an import's collision is filled boxes where the file gives no helper: model_collision.py)
        rec = asset_page.model(self.store, self.cache, 'crate')
        self.assertEqual(rec['collision']['mode'], 'boxes')
        self.assertEqual(rec['collision']['cell'], self.store.load('model', 'crate')['collision'].get('cell'))
        box = rec['facts']['box']
        self.assertTrue(rec['collision']['solids'])
        for mode in ('boxes', 'hulls'):
            record = self.store.load('model', 'crate')
            geo = asset_page.LiveAssets(self.store, self.cache).geometry('crate')
            solids, _ = asset_page.solids_of(geo, mode, record['collision'].get('cell'))
            self.assertTrue(solids, mode)
            for solid in solids:
                self.assertEqual(len(solid) % 9, 0, mode)
                for k in range(0, len(solid), 3):
                    for axis in range(3):
                        self.assertGreaterEqual(solid[k + axis], box[axis] - 24.01, mode)
                        self.assertLessEqual(solid[k + axis], box[axis + 3] + 24.01, mode)
        # (a box's twelve triangles cover its six faces: each corner is used, each face twice)
        self.assertEqual(sorted(set(asset_page.BOX_TRIANGLES)), list(range(8)))
        self.assertEqual(len(asset_page.BOX_TRIANGLES), 36)

    def test_a_models_record_names_files_made_by_digest_and_the_builds_mip_blocks(self):
        rec = asset_page.model(self.store, self.cache, 'crate')
        self.assertEqual(rec['kind'], 'model')
        self.assertEqual(rec['mesh']['sections'], [0])
        self.assertIn('the game\'s shader could not be read here', rec['approximation'])
        mesh = asset_page.file_path(self.cache, rec['mesh']['url'][len(asset_page.URL):])
        self.assertTrue(mesh.is_file())
        self.assertTrue(mesh.read_bytes().startswith(b'glTF'))
        [mat] = rec['materials'].values()
        self.assertEqual({rec['textures'][mat['diffuse']]['role'], rec['textures'][mat['normal']]['role']}, {'Diffuse', 'Normal'})
        import material_make
        for tid, t in rec['textures'].items():
            path = asset_page.file_path(self.cache, t['url'][len(asset_page.URL):])
            data = path.read_bytes()
            self.assertEqual(data[:4], b'DDS ')
            width, mips = struct.unpack_from('<I', data, 16)[0], struct.unpack_from('<I', data, 28)[0]
            # (the blocks are the Build's: the cache's `mips` beside the page's file, every byte)
            raw = (path.parent / 'mips').read_bytes()
            head, _, body = raw.partition(b'\n')
            self.assertEqual(data[128:], body)
            self.assertEqual((width, mips, len(json.loads(head)['mips'])), (t['side'], len(json.loads(head)['mips']), mips))
            self.assertEqual(t['srgb'], material_make.ROLE_PROPERTIES[t['role']]['srgb'])
        # (asked again: read from what was kept)
        self.assertEqual(asset_page.model(self.store, self.cache, 'crate')['digest'], rec['digest'])
        # the roles a placement takes before the asset's own flags (the asset view's Flags): piece_flags.MADE_SHELL's
        import piece_flags
        self.assertEqual(rec['roleDefaults'], dict({k: piece_flags.MADE_SHELL[k] for k in ('structure', 'scenery')},
                                                   wreck=piece_flags.MODEL_WRECK))

    def test_a_slot_takes_the_controls_record_and_its_program_names_the_slots_textures(self):
        base = dict(record=dict(name='ArcadeMachine.Materials.ArcadeMachine', diffuse='lib-1-RGB', normal='lib-2',
                                opacity='lib-3-A', blend='BLEND_Masked', alphaTest=0.3333, vectors={}, scalars=dict(EmsValue=3.0),
                                render=dict(family='generic', opacitySource='packed-alpha', opacityChannel='A', uv=dict(channel=0))),
                    program=dict(textures=dict(t0=dict(parameter='Diffuse', texture='lib-1', srgb=True),
                                               t1=dict(parameter='Spc_Ems_Mpc_Opc', texture='lib-3', srgb=False),
                                               t2=dict(parameter='Detail', texture='lib-9', srgb=False)), constants={}),
                    textures={'lib-9': dict(url='/cache-library/URB_Bar/1/texture-lib-9.dds')})
        rec = asset_page.model(self.store, self.cache, 'crate', lambda: (base, None))
        self.assertIsNone(rec['approximation'])
        [mat] = rec['materials'].values()
        self.assertEqual(mat['scalars']['EmsValue'], 1.0)
        self.assertIsNone(mat['opacity'])
        self.assertNotIn('opacitySource', mat['render'])
        t = mat['program']['textures']
        self.assertEqual(rec['textures'][t['t0']['texture']]['role'], 'Diffuse')
        self.assertEqual((rec['textures'][t['t1']['texture']]['role'], t['t1']['srgb']), ('Spc_Ems_Mpc_Opc', True))
        self.assertEqual(t['t2']['texture'], 'lib-9')
        self.assertIn('lib-9', rec['textures'])

    def test_each_slot_is_drawn_on_its_base_with_the_builds_textures_and_values(self):
        """Stage L1d (the plan's 8.5): with every base switched on, as a trial builds them, each slot's page material is
        its base's record (the control's for PROP_Objects, the master's for another) naming the slot's textures by the
        base's parameters, with the Build's values; a cut-out keeps its base's cut and a DXT5 colour; glass its
        translucency and one tint; the sheet's backs are triangles of the page's mesh."""
        import material_bases
        kept = set(material_bases.TRYING)
        material_bases.TRYING.clear()
        material_bases.TRYING.add(('*',))
        try:
            self.store.import_model(sf.bases_model(), name='Bases', asset_id='bases', file_name='bases.glb')
            record = self.store.load('model', 'bases')
            slots = [dict(s) for s in record['slots']]
            slots[3]['backs'] = True
            slots[4]['base'] = 'PROP_DifEms_Nrm'
            self.store.save('model', 'bases', dict(record, slots=slots), expected=1)
            asked = []

            def base(name=None, values=None):
                asked.append((name, values))
                masked = name in (None, 'PROP_DifOpc_Nrm')
                rec = dict(name=name or 'control', diffuse='lib-1', normal='lib-2', opacity='lib-3-A' if masked else None,
                           blend='BLEND_Translucent' if name == 'PROP_Glass' else 'BLEND_Masked' if masked else 'BLEND_Opaque',
                           alphaTest=0.3333, vectors={}, scalars={}, render=dict(
                               family='generic', diffuseParameter=None if name == 'PROP_Glass' else 'Diffuse',
                               **({'opacitySource': 'diffuse-alpha' if name else 'packed-alpha'} if masked else {})))
                params = [p for p, _ in material_bases.BASES[name or 'PROP_Objects']['textures']]
                return dict(record=rec, program=dict(textures={'t%d' % k: dict(parameter=p, texture='lib-%d' % k)
                                                               for k, p in enumerate(params)}, constants={}),
                            textures={}), None
            rec = asset_page.model(self.store, self.cache, 'bases', base)
        finally:
            material_bases.TRYING.clear()
            material_bases.TRYING.update(kept)
        self.assertIsNone(rec['approximation'])
        by = {s['name']: s for s in rec['slots']}
        self.assertEqual({n: (s['base'], s['draws'], s['backs']) for n, s in by.items()}, dict(
            Solid=('PROP_Objects', 'opaque', False), Fence=('PROP_DifOpc_Nrm', 'cutout', False),
            Pane=('PROP_Glass', 'glass', False), Sheet=('PROP_Objects', 'opaque', True),
            Lamp=('PROP_DifEms_Nrm', 'opaque', False)))
        mats = {n: rec['materials'][s['material']] for n, s in by.items()}
        # (the cut-out: its base's cut kept, its colour DXT5 and its program's Diffuse the slot's)
        fence = mats['Fence']
        self.assertEqual(fence['render']['opacitySource'], 'diffuse-alpha')
        diffuse = fence['textureParameters']['Diffuse']
        self.assertEqual(rec['textures'][diffuse]['format'], 'PF_DXT5')
        dds = asset_page.file_path(self.cache, rec['textures'][diffuse]['url'][len(asset_page.URL):]).read_bytes()
        self.assertEqual(dds[84:88], b'DXT5')
        self.assertEqual(fence['program']['textures']['t0']['texture'], diffuse)
        self.assertEqual(fence['vectors']['SpcColor_SpcGloss'][3], 10.0)
        # (an opaque slot on the control drawn whole, its EmsValue its glow)
        self.assertNotIn('opacitySource', mats['Solid']['render'])
        self.assertEqual(mats['Solid']['scalars']['EmsValue'], 1.0)
        # (glass: translucent, its reflection map the slot's one tint)
        pane = mats['Pane']
        self.assertEqual(pane['blend'], 'BLEND_Translucent')
        tint = pane['program']['textures']['t0']['texture']
        self.assertEqual((pane['render']['glassOpacity'], pane['diffuse']), (0.1, tint))
        self.assertNotIn('glassOpacity', fence['render'])
        self.assertEqual(rec['textures'][tint]['role'], 'Tint')
        self.assertEqual(rec['textures'][tint]['side'], 4)
        # (the lamp on PROP_DifEms_Nrm: its glow by its colour's alpha, EmsValue set)
        self.assertEqual(mats['Lamp']['scalars']['EmsValue'], 1.0)
        self.assertEqual(rec['textures'][mats['Lamp']['textureParameters']['Diffuse']]['format'], 'PF_DXT5')
        self.assertEqual({n for n, _ in asked}, {None, 'PROP_DifOpc_Nrm', 'PROP_Glass', 'PROP_DifEms_Nrm'})
        # (the sheet's backs: twelve triangles more than its fronts)
        self.assertEqual(rec['facts']['triangles'], 72)
        # a base that can't be read: the slot drawn plainly, the approximation naming it and why
        self.cache = self.root / 'cache2'
        material_bases.TRYING.add(('*',))
        try:
            rec = asset_page.model(self.store, self.cache, 'bases',
                                   lambda name=None, values=None: (None, 'no install') if name else base()[0:1] + (None,))
        finally:
            material_bases.TRYING.clear()
            material_bases.TRYING.update(kept)
        self.assertIn('the slot "Fence" on PROP_DifOpc_Nrm: no install', rec['approximation'])
        fence = rec['materials'][next(s['material'] for s in rec['slots'] if s['name'] == 'Fence')]
        self.assertEqual((fence['blend'], fence['render']['opacitySource']), ('BLEND_Masked', 'diffuse-alpha'))
        pane = rec['materials'][next(s['material'] for s in rec['slots'] if s['name'] == 'Pane')]
        self.assertEqual(pane['blend'], 'BLEND_Translucent')
        self.assertEqual(pane['render']['glassOpacity'], 0.1)
        self.assertEqual(rec['textures'][pane['diffuse']]['role'], 'Tint')

    def test_the_controls_glow_is_worked_out_on_the_page_from_each_slots_value(self):
        # (a program's pixel scalars: c0's first component EmsValue times 2, its second a constant; c1 another parameter)
        import shader_cache
        E = shader_cache.Expr
        ems = E('FoldedMath', {'op': 'mul'}, [E('ScalarParameter', {'name': 'EmsValue', 'default': 1.0}), E('Constant', {'value': 2.0})])
        scalars = [ems, E('Constant', {'value': 0.5}), E('ScalarParameter', {'name': 'RefValue'})]
        prog = dict(constants=dict(k0=dict(value=[2.0, 0.5, 0.3, 0.0], uniform='scalars0'), k1=dict(value=[1, 1, 1, 1]),
                                   k2=dict(value=[0.0, 0, 0, 0], uniform='scalars1')))
        self.assertEqual(asset_page.live_scalar(prog, scalars, 'EmsValue'), 1)
        self.assertEqual(prog['constants']['k0']['scalars'], [ems.to_json(), None, None, None])
        self.assertNotIn('scalars', prog['constants']['k1'])
        self.assertNotIn('scalars', prog['constants']['k2'])
        # (a slot's glow strength the record's EmsValue for it, the page's record says each slot's)
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, slots=[dict(record['slots'][0], glow=3.0)]), expected=1)
        rec = asset_page.model(self.store, self.cache, 'crate')
        self.assertEqual(rec['slots'][0]['glow'], 3.0)
        self.assertEqual(next(iter(rec['materials'].values()))['scalars']['EmsValue'], 3.0)

    def test_the_notes_are_the_conversions_and_the_source_is_the_file_at_its_frame(self):
        """The Notes are what the Build changes of the file (a double-sided slot drawn from its front only, its occlusion
        left out), never the Collision section's words; `source` names the file by its digest and the page's frame of it
        at the saved size and pivot (the Source look, L3b)."""
        g = sf.Glb()
        base = g.picture(sf.png_bytes((200, 100, 50)), 'base')
        occ = g.picture(sf.png_bytes((255, 255, 255)), 'occ')
        mat = g.material('Cloth', base=base, occlusion=occ, extra=dict(doubleSided=True))
        pos, nrm, uv, idx = sf.box_arrays((1.0, 1.0, 1.0))
        g.scene([g.node(g.mesh(pos, idx, nrm, uv, mat), name='Box')])
        self.store.import_model(g.data(), name='Cloth box', asset_id='cloth', file_name='cloth.glb')
        record = self.store.load('model', 'cloth')
        self.store.save('model', 'cloth', dict(record, size=2.0, pivot=[10.0, 20.0, 30.0]), expected=record['revision'])
        rec = asset_page.model(self.store, self.cache, 'cloth')
        self.assertTrue(any('drawn from its front only' in n for n in rec['notes']), rec['notes'])
        self.assertTrue(any('occlusion picture is left out' in n for n in rec['notes']), rec['notes'])
        self.assertFalse([n for n in rec['notes'] if 'collision' in n.lower() or 'solid' in n.lower()], rec['notes'])
        saved = self.store.load('model', 'cloth')
        self.assertEqual(rec['source']['url'], '/assets/models/cloth/file?name=model.glb&sha256=%s' % saved['files']['model.glb']['sha256'])
        self.assertEqual(rec['source']['scale'], 128.0)
        self.assertEqual(rec['source']['offset'], [-20.0, -60.0, -40.0])

    def test_a_missing_model_says_what_the_deleted_assets_keep_of_it(self):
        with self.assertRaises(ProjectError) as caught:
            asset_page.model(self.store, self.cache, 'lamp')
        self.assertEqual((caught.exception.status, caught.exception.extra['code'], caught.exception.extra['deleted']), (404, 'missing', None))
        self.store.delete('model', 'crate')
        with self.assertRaises(ProjectError) as caught:
            asset_page.model(self.store, self.cache, 'crate')
        deleted = caught.exception.extra['deleted']
        self.assertEqual((deleted['name'], deleted['revision']), ('Crate', 1))
        self.assertEqual(deleted['facts']['box'], [0.0, 0.0, 0.0, 128.0, 256.0, 64.0])
        self.assertRegex(deleted['when'], r'^\d{8}$')

    def test_a_prefabs_model_is_boxed_by_its_asset_as_the_store_has_it(self):
        # (prefab_bounds.measure with asset_page.LiveAssets, as POST /prefabs/size asks: the box the compiler gives it)
        from prefab_bounds import made_box, measure
        live = asset_page.LiveAssets(self.store, self.cache)
        generated = dict(kind='model', version=1, model=dict(asset='crate', revision=1), scale=[2, 1, -1])
        box = made_box(generated, live)
        # (the crate 128 by 256 by 64 at scale one: twice as long, upside down)
        self.assertEqual([round(v, 3) + 0.0 for v in box], [0.0, 256.0, 0.0, 256.0, -64.0, 0.0])
        doc = dict(pieces=[dict(actor='TheWorld.PersistentLevel.StaticMeshActor_0_copy1', generated=generated,
                                components=['C'], location=[0, 0, 64], rotation=[0, 0, 0])], buildings=[], donors=[],
                   floor=dict(tiles=[3, 3]))
        size = measure(doc, None, assets=live)
        self.assertEqual(size['unknown'], [])
        self.assertEqual(measure(doc, None)['unknown'], ['TheWorld.PersistentLevel.StaticMeshActor_0_copy1'])
        with self.assertRaises(ValueError):
            live.model('not-here')

    def test_only_a_digests_page_mesh_and_a_keys_page_texture_have_a_file(self):
        d, k = 'a' * 64, 'b' * 64
        self.assertEqual(asset_page.file_path(self.cache, f'{d}/page-0123456789ab.glb'), self.cache / 'assets' / d / 'page-0123456789ab.glb')
        # (named by the texture writer's version: material_make.WRITER_VERSION)
        self.assertEqual(asset_page.file_path(self.cache, f'textures/{k}.dds').name, asset_page.DDS_NAME)
        for rel in (f'{d}/geometry', f'{d}/page-0123456789ab.json', f'{d[:-1]}/page-0123456789ab.glb', f'textures/{k}',
                    f'{d}/../{d}/page-0123456789ab.glb', 'models/crate/model.glb', f'textures/{k}.dds/x', f'{d}/sub/page-0123456789ab.glb'):
            self.assertIsNone(asset_page.file_path(self.cache, rel), rel)
        self.assertIsNone(asset_page.file_path(None, f'textures/{k}.dds'))


class Server(unittest.TestCase):
    """The routes on a real server: GET only, the files by digest from the cache, the assets folder never served."""

    def setUp(self):
        from viewer import Handler
        self.root = Path(tempfile.mkdtemp(prefix='asset-routes-'))
        self.store = AssetStore(self.root / 'assets')
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        builds = SimpleNamespace(assets=self.root / 'assets', cache=self.root / 'cache')
        catalogue = dict(maps={}, defaultMap=None)
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, catalogue=catalogue, builds=builds))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(timeout=5)))
        self.base = f'http://127.0.0.1:{server.server_port}'

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def get(self, path, method='GET'):
        from urllib.request import Request
        try:
            with urlopen(Request(self.base + path, method=method), timeout=30) as r:
                return r.status, r.read(), r.headers
        except HTTPError as error:
            return error.code, error.read(), error.headers

    def test_the_listing_the_record_and_its_files(self):
        status, body, _ = self.get('/assets/models.json?q=crate')
        self.assertEqual(status, 200)
        self.assertEqual([r['id'] for r in json.loads(body)['models']], ['crate'])
        status, body, headers = self.get('/assets/models/crate.json')
        self.assertEqual((status, headers['Cache-Control']), (200, 'no-store'))
        rec = json.loads(body)
        status, glb, headers = self.get(rec['mesh']['url'])
        self.assertEqual((status, glb[:4]), (200, b'glTF'))
        # (served as the cache's other files are: revalidated, so a heavy mesh is fetched once)
        self.assertIn('Last-Modified', headers)
        for t in rec['textures'].values():
            status, dds, _ = self.get(t['url'])
            self.assertEqual((status, dds[:4]), (200, b'DDS '))
            status, png, _ = self.get(t['url'] + '.png')
            self.assertEqual((status, png[:4]), (200, b'\x89PNG'))

    def test_a_missing_model_is_a_404_with_its_id_and_reads_write_nothing(self):
        status, body, _ = self.get('/assets/models/lamp.json')
        self.assertEqual((status, json.loads(body)['code'], json.loads(body)['id']), (404, 'missing', 'lamp'))
        # (the writes are asset_writes.py's, tests/test_asset_writes.py: the listing's address takes none)
        self.assertIn(self.get('/assets/models.json', 'POST')[0], (404, 405))
        self.assertEqual(self.get('/assets/models/Bad%20Id.json')[0], 404)
        self.assertEqual(self.store.load('model', 'crate')['revision'], 1)

    def test_the_assets_folder_is_never_a_file_route(self):
        glb = (self.root / 'assets' / 'models' / 'crate' / 'model.glb').read_bytes()
        digest = hashlib.sha256(glb).hexdigest()
        for path in ('/assets/models/crate/model.glb', '/assets/models/crate/asset.json', '/cache-assets/models/crate/model.glb',
                     f'/cache-assets/{digest}/geometry', '/cache-assets/../assets/models/crate/model.glb',
                     '/cache-assets/%2e%2e/assets/models/crate/model.glb'):
            status, body, _ = self.get(path)
            self.assertNotEqual(status, 200, path)
            self.assertNotEqual(body, glb, path)


if __name__ == '__main__':
    if '--write-cases' in sys.argv:
        with open(CASES, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(cases(), indent=1) + '\n')
        print(f'wrote {CASES}')
    else:
        unittest.main()
