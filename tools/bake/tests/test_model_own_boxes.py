"""A model whose collision is boxes of the user's own (mode own; the asset library's stage C1) through the Build: on
the install's URB_Bar, two equal placements sharing one mesh and its solids, a mirrored and unevenly scaled one its
own, each box read back from the mesh's body setup where it was asked for under the placement's scale (a box on the
axes and one a quarter turned as boxes, one turned 30 degrees as the hull of its corners), and a breaking model's wreck
whose own boxes its offset takes along; the tile forecast of the same solids, the weight's collision, and the build
made stale by a change of the boxes alone. Every model is made in code."""
import math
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
import break_presets  # noqa: E402
import model_breaks  # noqa: E402
import model_collision  # noqa: E402
import shared_fixtures as sf  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = 'TheWorld.PersistentLevel.'
# (the crate is 2 by 1 by 2 metres: x 0 to 128, y 0 to 128, z 0 to 64 at size one, its pivot at the file's origin)
BOXES = [dict(centre=[32.0, 64.0, 32.0], size=[40.0, 60.0, 64.0]),
         dict(centre=[96.0, 32.0, 32.0], size=[30.0, 20.0, 64.0], turn=30.0),
         dict(centre=[96.0, 96.0, 32.0], size=[20.0, 40.0, 64.0], turn=90.0)]
WRECK_BOXES = [dict(centre=[16.0, 16.0, 8.0], size=[32.0, 32.0, 16.0])]
OFFSET = dict(move=[40.0, 0.0, 0.0], turn=90.0, size=0.5)


def store_of(root):
    """The crate with its own boxes and its wreck with its own, captured as a Build's pins; the store too."""
    import asset_pins
    from asset_store import AssetStore
    store = AssetStore(root / 'assets')
    store.import_model(sf.box_model(size=(2.0, 1.0, 2.0)), name='Crate', asset_id='crate', file_name='crate.glb')
    store.import_model(sf.box_model(size=(1.0, 0.5, 1.0)), name='Crate wreck', asset_id='crate-wreck', file_name='w.glb')
    for aid, boxes in (('crate', BOXES), ('crate-wreck', WRECK_BOXES)):
        record = store.load('model', aid)
        store.save('model', aid, dict(record, collision=dict(mode='own', boxes=boxes)), expected=1)
    doc = dict(added=[dict(actor=PL + 'A', generated=dict(kind='model', version=1, model=dict(asset=a, revision=2)))
                      for a in ('crate', 'crate-wreck')])
    pins = asset_pins.capture(store, doc, root / 'pins')
    pins.cache = root / 'cache'
    return store, pins, doc


def request(pins, asset, label, scale=None, breaks=None):
    import asset_refs
    import made_model
    import piece_flags
    record = pins.model(asset)['record']
    g = dict(kind='model', version=1, model=dict(asset=asset, revision=2), **({'scale': scale} if scale else {}))
    s = asset_refs.scale_of(g)
    digest = pins.row('model', asset)['digest']
    key = made_model.variant_key(digest, s, 'own', 0.2)
    g['build'] = dict(digest=digest, cut=[0, 1], placement=label, collides=True, roles=piece_flags.model_roles(record),
                      box=made_model.local_box(pins.geometry(asset), s, 0.2, None, key))
    if breaks:
        g['build']['breaks'] = breaks
    return g


def extents(solids):
    """Each solid's corners' box, [x0, y0, z0, x1, y1, z1] rounded to a hundredth, in order."""
    return [[round(float(v), 2) for v in list(np.min(v, 0)) + list(np.max(v, 0))] for v, *_ in solids]


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class OwnBoxesBuilt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.store, cls.pins, cls.doc = store_of(root)
        wreck = dict(asset='crate-wreck', digest=cls.pins.row('model', 'crate-wreck')['digest'], offset=OFFSET)
        breaks = dict(version=model_breaks.VERSION, presets=break_presets.VERSION, health=5, wreck=wreck)
        cases = [('Own1', None, None), ('Own2', None, None), ('Own3', [-1, 1.25, 1], None), ('Breaks', None, breaks)]
        copies = [dict(actor='XComLevelActor_131', label=label, location=[-1728.0, -1100.0 + 240 * k, 0.0], rotation=[0, 0, 0],
                       generated=request(cls.pins, 'crate', label, scale, b)) for k, (label, scale, b) in enumerate(cases)]
        out = root / 'out'
        cls.m = native_copy.build(native_copy.BuildState(str(BAR), out, 'OwnBoxes', copies, assets=root / 'pins',
                                                         asset_cache=root / 'cache'))
        cls.q = Package(out / 'OwnBoxes.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}
        cls.rec = {r['label']: r for r in cls.m['nativeCopies']['generatedWalls']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def mesh(self, label):
        q = self.q
        return q.own(q.own(self.sec[label], 'StaticMeshComponent'), 'StaticMesh')

    def solids(self, mesh):
        import tile_world
        return tile_world.MeshCollision(self.q, mesh).solids

    def test_equal_placements_share_one_mesh_and_its_solids(self):
        self.assertEqual(self.mesh('Own1'), self.mesh('Own2'))
        self.assertNotEqual(self.mesh('Own1'), self.mesh('Own3'))
        self.assertEqual([self.rec[k]['solids'] for k in ('Own1', 'Own2', 'Own3')], [3, 3, 3])

    def test_each_box_is_read_back_where_it_was_asked_for_a_turned_one_as_its_hull(self):
        got = extents(self.solids(self.mesh('Own1')))
        a, b, c = (model_collision.box_corners(x['centre'], x['size'], x.get('turn', 0)) for x in BOXES)
        want = [[round(float(v), 2) for v in list(np.min(p, 0)) + list(np.max(p, 0))] for p in (a, b, c)]
        self.assertEqual(sorted(got), sorted(want))
        turned = next(v for v, *_ in self.solids(self.mesh('Own1')) if len(v) == 8 and
                      abs(float(np.min(v, 0)[0]) - min(p[0] for p in b)) < 0.05)
        self.assertTrue(np.allclose(np.sort(np.asarray(turned), 0), np.sort(np.asarray(b), 0), atol=0.05))

    def test_a_mirrored_and_unevenly_scaled_placement_has_its_boxes_under_its_scale(self):
        got = extents(self.solids(self.mesh('Own3')))
        s = np.array([-1.0, 1.25, 1.0])
        want = []
        for x in BOXES:
            p = np.asarray(model_collision.box_corners(x['centre'], x['size'], x.get('turn', 0))) * s
            want.append([round(float(v), 2) for v in list(p.min(0)) + list(p.max(0))])
        self.assertEqual(sorted(got), sorted(want))

    def test_a_wrecks_own_boxes_are_taken_along_by_its_offset(self):
        w = self.rec['Breaks']['breaks']['wreck']
        self.assertEqual(w['solids'], 1)
        mesh = self.q.by_name['XComMapEdGeo.' + w['name']]
        (lo_hi,) = extents(self.solids(mesh))
        # (the wreck's box: centre (16, 16, 8), sized by half, turned a quarter about the pivot, moved 40 along x)
        moved, = model_collision.moved_boxes(model_collision.own_boxes(WRECK_BOXES), OFFSET)
        p = np.asarray(model_collision.box_corners(moved['centre'], moved['size'], moved['turn']))
        self.assertEqual(lo_hi, [round(float(v), 2) for v in list(p.min(0)) + list(p.max(0))])
        self.assertTrue(np.allclose(moved['centre'], [32.0, 8.0, 4.0]))


class OwnBoxesOffline(unittest.TestCase):
    """What needs no install: the forecast of the boxes, the weight's collision, and a build's staleness."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.store, cls.pins, cls.doc = store_of(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_forecast_reads_the_boxes(self):
        import model_tiles
        record = self.pins.model('crate')['record']
        f = model_tiles.of_asset(record, self.pins.geometry('crate'))
        self.assertGreater(f['counts']['filled'] + f['counts']['partly'] + f['counts']['covered'], 0)
        # (the same tiles as a forecast of the boxes' solids made by hand)
        import made_model
        elements, _ = made_model.solids(self.pins.geometry('crate'), [1.0, 1.0, 1.0], 'own')
        again = model_tiles.forecast(elements, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0), 0.0, None)
        self.assertEqual(f['filled'], again['filled'])
        wreck = model_tiles.wreck_solids(dict(breaks=dict(wreckOffset=OFFSET)), self.pins.model('crate-wreck')['record'],
                                          self.pins.geometry('crate-wreck'))
        self.assertEqual(len(wreck), 1)

    def test_the_weight_counts_the_boxes_collision(self):
        import asset_weight
        record, files, digest = self.store.capture('model', 'crate')
        table, counted = asset_weight.forecast(record, files, digest, self.root / 'cache')
        self.assertTrue(counted['collision'], counted)
        mesh = [e for a in table['assets'] for e in a['exports'] if e['kind'] == 'mesh']
        body = [e for e in mesh if e.get('collision')]
        self.assertTrue(len(body) == 1 and body[0]['bytes'] > 0 and body[0]['name'].endswith('.BodySetup'), mesh)

    def test_a_change_of_the_boxes_alone_makes_a_build_stale(self):
        import asset_pins
        manifest = dict(assets=self.pins.table())
        self.assertEqual([c for c in asset_pins.build_changes(manifest, self.store.root, game=None)
                          if c['kind'] == 'model'], [])
        record = self.store.load('model', 'crate')
        moved = [dict(BOXES[0], centre=[34.0, 64.0, 32.0])] + BOXES[1:]
        self.store.save('model', 'crate', dict(record, collision=dict(mode='own', boxes=moved)), expected=2)
        changed = [c for c in asset_pins.build_changes(manifest, self.store.root, game=None) if c['kind'] == 'model']
        self.assertEqual([c['id'] for c in changed], ['crate'])


if __name__ == '__main__':
    unittest.main()
