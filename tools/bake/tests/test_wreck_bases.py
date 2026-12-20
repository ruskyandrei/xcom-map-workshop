"""A placed model whose wreck alone needs a base the map being built lacks (KB-171): the Build's staging brings the
masters of the wreck's slots (`build.breaks.wreck.slots`) as it brings the intact model's (wall_faces.skin_donors,
material_bases.needs), so the model builds on any map.

The model: an opaque crate that breaks, leaving a wreck whose one material is a cut-out (glTF's MASK), built on
PROP_DifOpc_Nrm by a recipe. LSupplyShip_RockyGorge holds PROP_Objects but neither PROP_DifOpc_Nrm nor the control
instance (material_bases.MAP, URB_Bar, holds both). The request is the compiler's (model_edits.slot_plans of each
model's geometry, the wreck's under its `breaks`), read back from the staged and written map with a fresh reader."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import fixtures  # noqa: E402,F401
import labpaths  # noqa: E402
import material_bases  # noqa: E402
import shared_fixtures as sf  # noqa: E402
import wall_faces  # noqa: E402

ROCKY, NO_ROCKY = labpaths.install_map('LSupplyShip_RockyGorge')
BAR, NO_BAR = labpaths.install_map('URB_Bar')
DONOR = 'XComLevelActor_275'        # a rock pile of the gorge's own, plain and colliding
CUTOUT = material_bases.master('PROP_DifOpc_Nrm')


def store_with_wreck(root):
    """The crate and its cut-out wreck in an asset store, captured as a Build's pins: (pins, its folder)."""
    import asset_pins
    from asset_store import AssetStore
    store = AssetStore(root / 'assets')
    store.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Crate', asset_id='crate', file_name='crate.glb')
    g = sf.Glb()
    textures = [g.picture(sf.png_bytes(c), n) for c, n in (((90, 60, 40), 'base'), ((128, 128, 255), 'normal'))]
    mat = g.material('Grille', base=textures[0], normal=textures[1], extra=dict(alphaMode='MASK'))
    pos, nrm, uv, idx = sf.box_arrays((1.0, 0.25, 1.0))
    g.scene([g.node(g.mesh(pos, idx, nrm, uv, mat), name='Wreck')])
    store.import_model(g.data(), name='Crate wreck', asset_id='crate-wreck', file_name='wreck.glb')
    record = store.load('model', 'crate')
    record['breaks'] = dict(hitPoints=30, wreck=dict(asset='crate-wreck', revision=1))
    store.save('model', 'crate', record, expected=record['revision'])
    doc = dict(added=[dict(generated=dict(kind='model', version=1, model=dict(asset='crate', revision=2)))])
    pins = asset_pins.capture(store, doc, root / 'pins')
    pins.cache = root / 'cache'
    return pins


def request(pins):
    """The crate's request as the compiler makes it: its own slots' plans (none: an opaque slot on the control's copy)
    and its wreck's, under its breaks."""
    import paths
    paths.use('editor')
    import asset_refs
    import break_presets
    import made_model
    import model_breaks
    import model_edits
    import piece_flags
    record = pins.model('crate')['record']
    g = dict(kind='model', version=1, model=dict(asset='crate', revision=pins.row('model', 'crate')['revision']))
    scale = asset_refs.scale_of(g)
    geo = pins.geometry('crate')
    key = made_model.variant_key(pins.row('model', 'crate')['digest'], scale, record['collision']['mode'],
                                 float(record['light']['density']))
    wreck = dict(asset='crate-wreck', digest=pins.row('model', 'crate-wreck')['digest'],
                 slots=model_edits.slot_plans(pins.geometry('crate-wreck')))
    g['build'] = dict(digest=pins.row('model', 'crate')['digest'], cut=[0, 1], placement='Crate_copy1',
                      collides=True, roles=piece_flags.model_roles(record),
                      box=made_model.local_box(geo, scale, float(record['light']['density']), None, key),
                      breaks=dict(version=model_breaks.VERSION, presets=break_presets.VERSION, health=30, wreck=wreck))
    assert model_edits.slot_plans(geo) is None, 'the crate is to be opaque on the control\'s copy'
    return g


class Donors(unittest.TestCase):
    def test_the_wrecks_slots_name_their_masters_for_the_staging(self):
        plans = [dict(base='PROP_DifOpc_Nrm', route='recipe', built='MASK', cutoff=0.5, backs=False)]
        copy = dict(actor='XComLevelActor_9', generated=dict(kind='model', build=dict(
            breaks=dict(wreck=dict(asset='w', digest='0' * 64, slots=plans)))))
        got = wall_faces.skin_donors([copy], 'LSupplyShip_RockyGorge')
        self.assertIn(dict(map=material_bases.MAP, material=CUTOUT, copy='XComLevelActor_9'), got)
        self.assertIn(dict(map=material_bases.MAP, material=material_bases.CONTROL, copy='XComLevelActor_9'), got)
        # (each once, for a wreck's slot that the model's own slots name too)
        both = dict(copy, generated=dict(kind='model', build=dict(copy['generated']['build'], slots=plans)))
        self.assertEqual([r['material'] for r in wall_faces.skin_donors([both], 'LSupplyShip_RockyGorge')].count(CUTOUT), 1)
        # (the map that holds the masters is given none to bring)
        self.assertEqual(wall_faces.skin_donors([copy], material_bases.MAP), [])


@unittest.skipUnless(ROCKY and ROCKY.exists() and BAR and BAR.exists(), NO_ROCKY or NO_BAR)
class OnAMapWithoutTheBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        import transplant
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.pins = store_with_wreck(root)
        cls.generated = request(cls.pins)
        p = Package(ROCKY)
        assert CUTOUT not in p.by_name and material_bases.CONTROL not in p.by_name
        at = list(native_copy.placed_pose(p, p.by_name['TheWorld.PersistentLevel.' + DONOR])[0])
        copies = [dict(actor=DONOR, label='Crate_copy1', location=[at[0] + 300.0, at[1], at[2]], rotation=[0, 0, 0],
                       generated=cls.generated)]
        staged, edit, cls.report = transplant.stage_edit(ROCKY, root / 'transplant', dict(copies=copies))
        cls.m = native_copy.build(native_copy.BuildState(str(staged), root / 'out', 'Wreck', edit['copies'], tiles=False,
                                                         assets=root / 'pins', asset_cache=root / 'cache'))
        cls.q = Package(root / 'out' / 'Wreck.upk')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_staging_brings_the_wrecks_master(self):
        brought = {s for d in self.report.get('faceMaterials') or [] for s in d.get('skins') or []}
        self.assertIn(CUTOUT, brought)
        self.assertIn(material_bases.CONTROL, brought)

    def test_the_wrecks_material_is_an_instance_of_its_master(self):
        q = self.q
        rec = next(r for r in self.m['nativeCopies']['generatedWalls'] if r['label'] == 'Crate_copy1')
        self.assertIn('wreck', rec['breaks'])
        comp = q.own(next(c['export'] for c in self.m['nativeCopies']['copies'] if c['label'] == 'Crate_copy1'),
                     'StaticMeshComponent')
        mats = q.refs(q.effective(comp, 'Materials'))
        self.assertEqual(len(mats), 2)          # (the crate's slot, then its wreck's)
        parents = [q.name(q.own(m, 'Parent')) for m in mats]
        self.assertEqual(parents[1], CUTOUT)
        self.assertNotEqual(parents[0], CUTOUT)


if __name__ == '__main__':
    unittest.main()
