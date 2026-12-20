"""The cases the asset library branch's review found in reading a model file and writing its mesh, each class
under the known bug it holds fixed (KNOWN-BUGS.md's KB-163, KB-169, KB-173, KB-174 and KB-175 as the review left
them). Every model and picture is made in code."""
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import asset_model  # noqa: E402
import made_model  # noqa: E402
import material_bases  # noqa: E402
import material_make  # noqa: E402
import model_file  # noqa: E402
import model_tiles  # noqa: E402
import model_writer  # noqa: E402
import shared_fixtures as sf  # noqa: E402

PL = 'TheWorld.PersistentLevel.'


def record(mode='hulls', **more):
    return dict(dict(size=1.0, pivot=[0, 0, 0], collision=dict(mode=mode), light=dict(density=0.2)), **more)


def faces_cube(name='Cube', side=1.0, materials=True, nodes=1):
    """A .glb of one cube whose mesh draws each of its six faces in a primitive of its own, each in a material of its
    own (`materials`; else none), drawn by `nodes` nodes a little apart (each an instance of the one mesh)."""
    g = sf.Glb()
    mats = [g.material('Face%d' % k) for k in range(6)] if materials else [None] * 6
    pos, nrm, uv, idx = sf.box_arrays((side, side, side))
    prims = []
    for k in range(6):
        m = g.mesh(pos[4 * k:4 * k + 4], [i - 4 * k for i in idx[6 * k:6 * k + 6]], nrm[4 * k:4 * k + 4],
                   uv[4 * k:4 * k + 4], mats[k])
        prims.append(g.doc['meshes'][m]['primitives'][0])
    g.doc['meshes'] = [dict(primitives=prims)]
    g.scene([g.node(0, name=name if nodes == 1 else '%s%d' % (name, n), translation=[3.0 * n, 0.0, 0.0])
             for n in range(nodes)])
    return g.data()


def one_cube(name='Cube', side=1.0):
    g = sf.Glb()
    pos, nrm, uv, idx = sf.box_arrays((side, side, side))
    g.scene([g.node(g.mesh(pos, idx, nrm, uv), name=name)])
    return g.data()


# ---------------------------------------------------------------- KB-163: the tile forecast's bound
class ForecastBound(unittest.TestCase):
    ROLES = dict(walking=True, cover=True, sight=True, floor=False)

    def test_at_the_bound_it_is_forecast_and_one_over_refused_before_any_tile_is_made(self):
        box = ([0.0, 0.0, 0.0], [192.0, 192.0, 64.0])
        _, _, dims = model_tiles.region([box])
        count = int(np.prod(dims))
        with mock.patch.object(model_tiles, 'TILES', count):
            f = model_tiles.forecast([box], roles=self.ROLES)
        self.assertEqual(f['counts']['filled'], 4)
        with mock.patch.object(model_tiles, 'TILES', count - 1), \
                mock.patch.object(model_tiles.tile_batch, 'occupancy', side_effect=AssertionError('a tile was made')):
            with self.assertRaises(model_tiles.ForecastLimit) as refused:
                model_tiles.forecast([box], roles=self.ROLES)
        e = refused.exception
        self.assertEqual((e.code, e.numbers['limit'], e.numbers['found'], e.numbers['dims']),
                         ('limit-forecast-tiles', count - 1, count, list(dims)))
        # (a refusal the Build's callers already take: what a collision that can't be made is)
        self.assertIsInstance(e, made_model.ModelBuildError)
        self.assertIn('%d' % count, str(e))

    def test_a_box_two_hundred_tiles_a_side_is_refused_with_the_limit_said(self):
        box = ([0.0, 0.0, 0.0], [96.0 * 200, 96.0 * 200, 640.0])
        start = time.perf_counter()
        with self.assertRaises(model_tiles.ForecastLimit) as refused:
            model_tiles.forecast([box], roles=self.ROLES)
        self.assertLess(time.perf_counter() - start, 1.0)
        self.assertEqual(refused.exception.numbers['limit'], model_tiles.TILES)
        self.assertIn('%s' % format(model_tiles.TILES, ','), str(refused.exception))

    def test_the_reviews_box_of_a_hundred_thousand_units_is_refused_at_once(self):
        box = ([0.0, 0.0, 0.0], [100000.0, 100000.0, 100000.0])
        start = time.perf_counter()
        with self.assertRaises(model_tiles.ForecastLimit) as refused:
            model_tiles.forecast([box], roles=self.ROLES)
        self.assertLess(time.perf_counter() - start, 0.5)
        n = refused.exception.numbers
        self.assertEqual(n['dims'], [1046, 1046, 1565])
        self.assertEqual(n['found'], 1_712_291_540)

    def test_a_models_own_box_written_by_hand_is_refused_through_its_asset(self):
        rec = record('own', collision=dict(mode='own', boxes=[dict(centre=[0, 0, 50000], size=[100000, 100000, 100000])]))
        geo = asset_model.geometry(rec, one_cube())
        start = time.perf_counter()
        with self.assertRaises(model_tiles.ForecastLimit) as refused:
            model_tiles.of_asset(rec, geo)
        self.assertLess(time.perf_counter() - start, 1.0)
        self.assertIn('units', str(refused.exception))
        # (a box of its own of a sensible size is forecast as before)
        rec = record('own', collision=dict(mode='own', boxes=[dict(centre=[32, 32, 32], size=[64, 64, 64])]))
        self.assertEqual(model_tiles.of_asset(rec, asset_model.geometry(rec, one_cube()))['counts']['filled'], 1)


# ---------------------------------------------------------------- KB-169: one part and one hull a node
class PartsByNode(unittest.TestCase):
    def test_a_node_drawn_in_six_materials_is_one_part_with_one_hull(self):
        model = model_file.read(faces_cube())
        self.assertEqual(model['parts'], ['Cube'])
        self.assertEqual(len(model['instances']), 1)
        self.assertEqual(sorted(set(model['material'].tolist())), [0, 1, 2, 3, 4, 5])
        geo = asset_model.geometry(record(), faces_cube())
        pieces = geo['collision']['pieces']
        self.assertEqual([(p['kind'], p['part'], len(p['points'])) for p in pieces], [('hull', 'Cube', 8)])
        self.assertNotIn('collision-part-flat', [n['code'] for n in geo['collision']['notes']])
        # (the same hull as the cube drawn in one primitive)
        plain = asset_model.geometry(record(), one_cube())
        self.assertTrue(np.allclose(np.sort(np.array(pieces[0]['points']), 0),
                                    np.sort(np.array(plain['collision']['pieces'][0]['points']), 0)))

    def test_each_instance_of_a_mesh_in_several_materials_is_a_part_of_its_own(self):
        model = model_file.read(faces_cube(nodes=2))
        self.assertEqual(model['parts'], ['Cube0', 'Cube1'])
        geo = asset_model.geometry(record(), faces_cube(nodes=2))
        self.assertEqual([p['part'] for p in geo['collision']['pieces']], ['Cube0', 'Cube1'])

    def test_a_model_whose_nodes_draw_one_material_each_reads_as_before(self):
        data = sf.parts_model([('Body', (2, 1, 2), (0, 0, 0)), ('Lid', (2, 0.2, 2), (0, 1, 0))])
        model = model_file.read(data)
        self.assertEqual((model['parts'], model['part'].tolist()), (['Body', 'Lid'], [0] * 12 + [1] * 12))


# ---------------------------------------------------------------- KB-173: backs on the detail level built
def levels_model():
    """A crate at two levels of detail, each in a material of its own: Wood for level 0, Sheet (double-sided) for
    level 1."""
    g = sf.Glb()
    wood = g.material('Wood')
    sheet = g.material('Sheet', extra=dict(doubleSided=True))
    nodes = []
    for name, m, size in (('Crate_LOD0', wood, (1.0, 1.0, 1.0)), ('Crate_LOD1', sheet, (1.0, 0.9, 1.0))):
        pos, nrm, uv, idx = sf.box_arrays(size)
        nodes.append(g.node(g.mesh(pos, idx, nrm, uv, m), name=name))
    g.scene(nodes)
    return g.data()


class BacksOnTheLevelBuilt(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
        import asset_pins
        from asset_store import AssetStore
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.store = AssetStore(root / 'assets')
        self.store.import_model(levels_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.capture = lambda: asset_pins.capture(self.store, dict(added=[dict(actor=PL + 'A', generated=dict(
            kind='model', version=1, model=dict(asset='crate', revision=self.store.load('model', 'crate')['revision'])))]),
            root / ('pins%d' % self.store.load('model', 'crate')['revision']))

    def tearDown(self):
        self.tmp.cleanup()

    def backs_on(self, *names):
        rec = self.store.load('model', 'crate')
        self.assertEqual(rec['detail'], dict(level=0))
        for slot in rec['slots']:
            slot['backs'] = slot['name'] in names
        self.store.save('model', 'crate', {k: v for k, v in rec.items() if k not in (
            'schema', 'schemaVersion', 'id', 'revision', 'savedAt', 'created', 'files')}, expected=rec['revision'])
        return self.capture()

    def request(self, pins):
        """The compiler's request of a placement (model_edits.slot_plans' build.slots from the geometry's rows)."""
        import asset_refs
        import piece_flags
        rec = pins.model('crate')['record']
        geo = pins.geometry('crate')
        g = dict(kind='model', version=1, model=dict(asset='crate', revision=rec['revision']))
        digest = pins.row('model', 'crate')['digest']
        key = made_model.variant_key(digest, asset_refs.scale_of(g), 'hulls', 0.2)
        plans = [dict(base=r['base'], route=r['route'], built=r['built'], cutoff=r['cutoff'], backs=bool(r['backs']))
                 for r in geo['materials']]
        g['build'] = dict(digest=digest, cut=[0, 1], placement='A', collides=True, roles=piece_flags.model_roles(rec),
                          box=made_model.local_box(geo, [1.0, 1.0, 1.0], 0.2, None, key), slots=plans)
        return g, geo

    def test_backs_on_a_slot_only_another_level_draws_build_the_level_chosen(self):
        pins = self.backs_on('Sheet')
        g, geo = self.request(pins)
        self.assertEqual([p['backs'] for p in g['build']['slots']], [False, True])
        self.assertFalse(geo['back'].any())             # (level 0 draws no Sheet: nothing to turn round)
        _, name = model_writer.Models(pins).mesh(model_writer.check(g))
        self.assertTrue(name)
        self.assertEqual(geo['triangles'], 12)

    def test_backs_on_the_level_built_are_built_and_a_plan_that_disagrees_still_refused(self):
        pins = self.backs_on('Wood')
        g, geo = self.request(pins)
        self.assertEqual(int(geo['back'].sum()), 12)
        model_writer.Models(pins).mesh(model_writer.check(g))
        # (a plan with no backs where the geometry has them: compiled with another table of bases)
        g['build']['slots'][0]['backs'] = False
        with self.assertRaises(ValueError) as refused:
            model_writer.Models(pins).mesh(g)
        self.assertIn('compile it again', str(refused.exception))


# ---------------------------------------------------------------- KB-174: a cut-out cut at zero
def cutout_model(cutoff=0.0, colours=None, normal=None, scale=None):
    """A .glb of a thin panel in one MASK material at `cutoff`, its colour a grille's picture (alpha 1 on its bars, 0
    between); `colours` [rgba] a corner (COLOR_0, linear) given; `normal` a normal picture's colour, at `scale`."""
    g = sf.Glb()
    slots = dict(base=g.picture(sf.mask_png(), 'grille'))
    if normal is not None:
        slots['normal'] = g.picture(sf.png_bytes(normal), 'normal')
    extra = dict(alphaMode='MASK', alphaCutoff=cutoff)
    m = g.material('Fence', extra=extra, **slots)
    if scale is not None:
        g.doc['materials'][m]['normalTexture']['scale'] = scale
    pos, nrm, uv, idx = sf.box_arrays((1.5, 1.5, 0.1))
    more = {}
    if colours is not None:
        more['COLOR_0'] = g.accessor(colours, 'VEC4')
    g.scene([g.node(g.mesh(pos, idx, nrm, uv, m, more=more), name='Fence')])
    return g.data()


class CutAtZero(unittest.TestCase):
    def test_the_cut_keeps_every_texel_at_zero_and_none_past_one_as_gltf_does(self):
        a = np.array([0.0, 1e-3, 0.4, 0.5, 1.0])
        self.assertTrue((material_make.cut(a, 0.0) >= material_bases.THRESHOLD).all())
        self.assertTrue((material_make.cut(a, 1.5) < material_bases.THRESHOLD).all())
        # (a cutoff of 0.5 and of 1 as before)
        self.assertEqual((material_make.cut(a, 0.5) >= material_bases.THRESHOLD - 1e-12).tolist(),
                         [False, False, False, True, True])
        self.assertEqual((material_make.cut(a, 1.0) >= material_bases.THRESHOLD - 1e-12).tolist(),
                         [False, False, False, False, True])

    def test_a_slot_cut_at_zero_is_planned_checked_and_made_with_full_coverage(self):
        geo = asset_model.geometry(record(), cutout_model(0.0))
        row, = geo['materials']
        self.assertEqual((row['built'], row['cutoff']), ('MASK', 0.0))
        plan = dict(base=row['base'], route=row['route'], built=row['built'], cutoff=row['cutoff'], backs=False)
        model_writer._check_plans([plan])
        model = model_file.read(cutout_model(0.0))
        for role, t in material_make.slot_textures(model, 0, model_writer.slot_plans(
                dict(build=dict(slots=[plan])), dict(slots=[dict(name='Fence', source=0)]))[0]).items():
            if t['alpha'] == 'cut':
                top = t['make']()
                self.assertEqual(material_make.coverage(top[:, :, 3]), 1.0, role)
                mips = material_make.levels(role, top, 'cut')
                self.assertTrue(all(material_make.coverage(m[:, :, 3]) == 1.0 for m in mips), role)

    def test_a_cutoff_below_zero_is_refused_at_import_with_the_reason(self):
        with self.assertRaises(model_file.ModelError) as refused:
            model_file.read(cutout_model(-0.25))
        e = refused.exception
        self.assertEqual(e.code, 'material')
        self.assertIn('alphaCutoff', str(e))
        self.assertIn('Fence', e.where)

    def test_the_writer_takes_what_the_reader_and_planner_take(self):
        for cutoff in (0.0, 0.5, 1.0, 1.5):
            model_writer._check_plans([dict(base='PROP_DifOpc_Nrm', route='recipe', built='MASK', cutoff=cutoff,
                                            backs=False)])
        for bad in (-0.1, float('nan'), True):
            with self.assertRaises(ValueError, msg=bad):
                model_writer._check_plans([dict(base='PROP_DifOpc_Nrm', route='recipe', built='MASK', cutoff=bad,
                                                backs=False)])


# ---------------------------------------------------------------- KB-175: vertex alpha and the normal's scale
class Fidelity(unittest.TestCase):
    PLAN = dict(base='PROP_DifOpc_Nrm', route='recipe', draws='cutout', cutoff=0.5, backs=False)

    def made(self, data, plan=None):
        """(the model, its slot's textures) on the cut-out's base at the file's own cutoff, or on `plan`."""
        model = model_file.read(data)
        return model, material_make.slot_textures(model, 0, plan or dict(self.PLAN, cutoff=model['materials'][0]['cutoff']))

    def coverage(self, data):
        _, t = self.made(data)
        return material_make.coverage(t['Diffuse']['make']()[:, :, 3])

    def test_vertex_alpha_counts_in_a_cut_outs_coverage(self):
        n = 24                                  # (the panel's corners: six faces of four)
        plain = self.coverage(cutout_model(0.5))
        self.assertTrue(0.2 < plain < 0.9, plain)
        self.assertEqual(self.coverage(cutout_model(0.5, colours=[[1, 1, 1, 0]] * n)), 0.0)
        self.assertEqual(self.coverage(cutout_model(0.5, colours=[[1, 1, 1, 1]] * n)), plain)
        # (alpha 0.4 on every corner: 0.4 of the bars' 1 is under the cutoff of 0.5, over a cutoff of 0.3)
        self.assertEqual(self.coverage(cutout_model(0.5, colours=[[1, 1, 1, 0.4]] * n)), 0.0)
        self.assertEqual(self.coverage(cutout_model(0.3, colours=[[1, 1, 1, 0.4]] * n)), self.coverage(cutout_model(0.3)))

    def test_varying_vertex_alpha_is_painted_through_the_texture_coordinates(self):
        # (the panel's faces are islands of their own: its front, the first face of box_arrays, alpha 0, the rest 1)
        colours = [[1, 1, 1, 0]] * 4 + [[1, 1, 1, 1]] * 20
        model, t = self.made(cutout_model(0.5, colours=colours))
        alpha = t['Diffuse']['make']()[:, :, 3]
        side = alpha.shape[0]
        uv = model['uvs'][model['material'] == 0]
        front = uv[:2].reshape(-1, 2)           # (the first face's two triangles)
        lo, hi = np.floor(front.min(0) * side).astype(int) + 2, np.floor(front.max(0) * side).astype(int) - 2
        self.assertTrue((alpha[lo[1]:hi[1], lo[0]:hi[0]] < material_bases.THRESHOLD).all())
        whole = self.made(cutout_model(0.5))[1]['Diffuse']['make']()[:, :, 3]
        self.assertGreater(material_make.coverage(whole), material_make.coverage(alpha))

    def test_an_opaque_slot_and_a_cut_out_without_vertex_alpha_keep_their_keys(self):
        n = 24
        _, a = self.made(cutout_model(0.5))
        _, b = self.made(cutout_model(0.5, colours=[[1, 1, 1, 1]] * n))
        self.assertEqual({r: t['key'] for r, t in a.items()}, {r: t['key'] for r, t in b.items()})
        opaque = dict(base='PROP_Objects', route='copy', draws='opaque', cutoff=None, backs=False)
        _, c = self.made(cutout_model(0.5, colours=[[1, 1, 1, 0]] * n), opaque)
        _, d = self.made(cutout_model(0.5, colours=[[1, 1, 1, 1]] * n), opaque)
        self.assertEqual({r: t['key'] for r, t in c.items()}, {r: t['key'] for r, t in d.items()})

    def test_a_normal_pictures_scale_is_read_and_honoured(self):
        tilted = (200, 128, 220)
        model = model_file.read(cutout_model(0.5, normal=tilted, scale=0.0))
        self.assertEqual(model['materials'][0]['normalScale'], 0.0)
        self.assertNotIn('normalScale', model_file.read(cutout_model(0.5, normal=tilted))['materials'][0])
        normals = {}
        for scale in (None, 1.0, 0.5, 0.0):
            _, t = self.made(cutout_model(0.5, normal=tilted, scale=scale))
            normals[scale] = (t['Normal']['key'], t['Normal']['make']())
        self.assertEqual(normals[None][0], normals[1.0][0])
        self.assertTrue(np.allclose(normals[None][1], normals[1.0][1]))
        flat = normals[0.0][1] * 2 - 1
        self.assertTrue(np.allclose(flat, [0, 0, 1], atol=1e-9))
        self.assertEqual(len({normals[s][0] for s in (1.0, 0.5, 0.0)}), 3)
        tilt = lambda n: float(np.degrees(np.arccos(np.clip((n * 2 - 1)[..., 2].mean(), -1, 1))))  # noqa: E731
        self.assertLess(tilt(normals[0.5][1]), tilt(normals[1.0][1]))
        self.assertGreater(tilt(normals[0.5][1]), 1.0)

    def test_a_normal_scale_that_is_no_number_is_refused(self):
        with self.assertRaises(model_file.ModelError) as refused:
            model_file.read(cutout_model(0.5, normal=(200, 128, 220), scale='strong'))
        self.assertEqual(refused.exception.code, 'material')


if __name__ == '__main__':
    unittest.main()
