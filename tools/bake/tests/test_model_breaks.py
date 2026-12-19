"""A placed model that breaks in battle (model_breaks.py; the asset library plan, 32 and 32.8, stage B0): the request
and its presets; on the install's URB_Bar, models built as the game's own props (an XComDestructibleActor of no
archetype, a toughness under it, its destroyed events a Hide or a swap to a wreck made as any model's, with its own
collision and materials, effects, sounds, a car's burn and blasts, a group that breaks together), read back with a
fresh reader; a model that doesn't break built with none of it; and an effect's sound brought from another map by the
transplant's breakAssets."""
import collections
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import paths  # noqa: E402,F401
import labpaths  # noqa: E402
import break_presets  # noqa: E402
import model_breaks  # noqa: E402
import shared_fixtures as sf  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
ALIEN, NO_ALIEN = labpaths.install_map('AlienBase01')
PL = 'TheWorld.PersistentLevel.'
DIGEST = 'ab' * 32
BOX = [-64.0, 64.0, -32.0, 32.0, 0.0, 128.0]


class Requests(unittest.TestCase):
    def test_a_full_request_is_taken_and_a_wrong_one_refused_saying_why(self):
        full = dict(version=1, health=90, wreck=dict(asset='w', digest=DIGEST), light='even',
                    **break_presets.expand('dust', 'car', BOX))
        self.assertIs(model_breaks.check(full), full)
        model_breaks.check(dict(version=1, health=1, invincible=True))
        for wrong, words in ((dict(version=1), 'hit points'), (dict(version=1, health=0), 'hit points'),
                             (dict(version=2, health=5), 'version'), (dict(version=1, health=5, light='baked'), 'light'),
                             (dict(version=1, health=5, colour='red'), 'no colour'),
                             (dict(version=1, health=5, wreck=dict(asset='w')), 'digest'),
                             (dict(version=1, health=5, destroyed=[dict(kind='burn', amount=1000)]), 'damaged event'),
                             (dict(version=1, health=5, destroyed=[dict(kind='blast', radius=0, amount=6)]), 'radius'),
                             (dict(version=1, health=5, destroyed=[dict(kind='effect')]), 'particle system'),
                             (dict(version=1, health=5, damaged=[dict(kind='smoke')]), 'one of')):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(model_breaks.BreakError, words):
                model_breaks.check(wrong)

    def test_the_car_preset_is_the_games_car(self):
        # (F-614: two blasts of 165 and 6, 120 each side; a fire, its sound and 1000 of explosion a turn later)
        e = break_presets.expand(None, 'car', BOX)
        blasts = [x for x in e['destroyed'] if x['kind'] == 'blast']
        self.assertEqual([(b['radius'], b['amount'], b['offset']) for b in blasts],
                         [(165.0, 6.0, [-120.0, 0.0, 0.0]), (165.0, 6.0, [120.0, 0.0, 0.0])])
        self.assertEqual([x['kind'] for x in e['damaged']], ['effect', 'sound', 'burn'])
        self.assertEqual((e['damaged'][2]['amount'], e['damaged'][2]['turns']), (1000, 1))
        self.assertIn('FX_Vehicle_Destruction.P_Car_Explosion', break_presets.assets_of(e))
        # (a small blast doesn't burn first; an effect preset plays its template and its sound)
        self.assertEqual(break_presets.expand(None, 'small', BOX)['damaged'], [])
        dust = break_presets.expand('dust', None, BOX)['destroyed']
        self.assertEqual([x['kind'] for x in dust], ['effect', 'sound'])
        self.assertTrue(dust[0]['params']['size'])


def model_request(pins, asset, label, scale=None, breaks=None):
    import asset_refs
    import made_model
    import piece_flags
    record = pins.model(asset)['record']
    g = dict(kind='model', version=1, model=dict(asset=asset, revision=1), **({'scale': scale} if scale else {}))
    s = asset_refs.scale_of(g)
    digest = pins.row('model', asset)['digest']
    key = made_model.variant_key(digest, s, 'hulls', 0.2)
    g['build'] = dict(digest=digest, cut=[0, 1], placement=label, collides=True, roles=piece_flags.model_roles(record),
                      box=made_model.local_box(pins.geometry(asset), s, 0.2, None, key))
    if breaks:
        g['build']['breaks'] = breaks
    return g


def fixture_store(root):
    """A crate and its wreck (a lower box of another colour) in an asset store, captured as a Build's pins."""
    import asset_pins
    from asset_store import AssetStore
    store = AssetStore(root / 'assets')
    store.import_model(sf.box_model(size=(2.0, 1.0, 4.0)), name='Crate', asset_id='crate', file_name='crate.glb')
    g = sf.Glb()
    textures = [g.picture(sf.png_bytes(c), n) for c, n in (((90, 60, 40), 'base'), ((128, 128, 255), 'normal'))]
    mat = g.material('Burnt', base=textures[0], normal=textures[1])
    pos, nrm, uv, idx = sf.box_arrays((2.0, 1.0, 1.0))
    g.scene([g.node(g.mesh(pos, idx, nrm, uv, mat), name='Wreck')])
    store.import_model(g.data(), name='Crate wreck', asset_id='crate-wreck', file_name='wreck.glb')
    doc = dict(added=[dict(actor=PL + 'A', generated=dict(kind='model', version=1, model=dict(asset=a, revision=1)))
                      for a in ('crate', 'crate-wreck')])
    pins = asset_pins.capture(store, doc, root / 'pins')
    pins.cache = root / 'cache'
    return pins


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class BreakingModels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.pins = pins = fixture_store(root)
        wreck = dict(asset='crate-wreck', digest=pins.row('model', 'crate-wreck')['digest'])
        cases = [('Hide1', None, dict(version=1, health=1), None),
                 ('Wreck90', None, dict(version=1, health=90, wreck=wreck, **break_presets.expand('metal', None, BOX)), None),
                 ('Mirror', [-1.5, 1.5, 1.5], dict(version=1, health=90, wreck=wreck, light='even'), None),
                 ('Car', None, dict(version=1, health=90, wreck=wreck, **break_presets.expand(None, 'car', BOX)), None),
                 ('Never', None, dict(version=1, health=90, invincible=True), None),
                 ('GroupA', None, dict(version=1, health=40, wreck=wreck), 1),
                 ('GroupB', None, dict(version=1, health=40), 1),
                 ('Plain', None, None, None)]
        copies = []
        for k, (label, scale, breaks, group) in enumerate(cases):
            copies.append(dict(actor='XComLevelActor_131', label=label, location=[-1728.0, -1100.0 + 240 * k, 0.0],
                               rotation=[0, 0, 0], generated=model_request(pins, 'crate', label, scale, breaks),
                               **({'breakGroup': group} if group else {})))
        out = root / 'out'
        cls.m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Breaks', copies, assets=root / 'pins',
                                                         asset_cache=root / 'cache'))
        cls.q = Package(out / 'Breaks.upk')
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}
        cls.rec = {r['label']: r for r in cls.m['nativeCopies']['generatedWalls']}
        cls.d = {label: model_breaks.describe(cls.q, cls.sec[label]) for label, *_ in cases}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_a_model_that_breaks_is_a_prop_of_no_archetype_with_a_toughness_of_its_own(self):
        import native_copy
        listed = set(native_copy.level_actors(self.q))
        for label in ('Hide1', 'Wreck90', 'Car', 'Never'):
            d = self.d[label]
            self.assertEqual((d['class'], d['archetype']), ('XComDestructibleActor', 0), label)
            self.assertEqual(d['componentArchetype'], 'XComGame.Default__XComDestructibleActor.StaticMeshComponent0')
            self.assertEqual(d['toughness']['outer'], self.q.name(self.sec[label]))
            self.assertIs(d['surrounding'], False)
            self.assertIn(self.sec[label], listed)
        self.assertEqual(self.d['Hide1']['toughness'], dict(health=1, invincible=False, outer=self.q.name(self.sec['Hide1'])))
        self.assertEqual((self.d['Never']['toughness']['health'], self.d['Never']['toughness']['invincible']), (90, True))
        # (the plain model is the level actor it was, and its record says nothing of breaking)
        self.assertEqual(self.d['Plain']['class'], 'XComLevelActor')
        self.assertNotIn('breaks', self.rec['Plain'])
        self.assertEqual(self.rec['Car']['breaks']['look'], 'wreck')

    def test_it_hides_or_swaps_to_its_wreck_named_in_the_destroyed_record(self):
        self.assertEqual([e['cls'] for e in self.d['Hide1']['destroyed']], ['Hide'])
        self.assertEqual(self.d['Hide1']['swapMeshes'], [None, None])
        w = self.d['Wreck90']
        self.assertEqual([e['cls'] for e in w['destroyed']], ['SwapStaticMesh', 'PlayEffectCue', 'PlaySoundCue'])
        swap = w['destroyed'][0]
        wreck = self.rec['Wreck90']['breaks']['wreck']['name']
        self.assertEqual(swap['meshes'], ['XComMapEdGeo.' + wreck])
        self.assertEqual(swap['properties'], dict(MaterialOverrideMode='OVERRIDE_Keep'))     # (its wreck collides)
        self.assertEqual(w['swapMeshes'], [None, 'XComMapEdGeo.' + wreck])
        self.assertEqual(w['record'], dict(lightmap=0, shadowMaps=0, lights=0))     # (as the UFO cover's: F-611)
        self.assertEqual(w['destroyed'][1]['systems'], ['FX_Destructible_Templates.Metal'])
        # (the template's parameter set: the game's metal props' amounts, sized to the model's half extents)
        params = w['destroyed'][1]['params']
        box = self.rec['Wreck90']['box']           # (its world box: the model stands unturned)
        self.assertEqual(params['Spawn'], 0.75)
        for k, axis in enumerate('XYZ'):
            self.assertAlmostEqual(params['Size_' + axis], (box[2 * k + 1] - box[2 * k]) / 2, places=1)
        self.assertEqual(w['destroyed'][2]['properties'], dict(Sound='SoundAmbience.DebrisMetalCue'))

    def test_the_wreck_is_made_as_a_model_with_its_own_collision_and_materials(self):
        import gen_mesh
        q = self.q
        rec = self.rec['Wreck90']['breaks']['wreck']
        mesh = q.by_name['XComMapEdGeo.' + rec['name']]
        lod = gen_mesh.read(q, mesh)['lods'][0]
        self.assertEqual([s['slot'] for s in lod['sections']], [1])        # (after the crate's one slot)
        for name in ('UseSimpleLineCollision', 'UseSimpleBoxCollision', 'UseSimpleRigidBodyCollision'):
            self.assertIs(q.own(mesh, name), True, name)
        self.assertGreater(q.own(mesh, 'BodySetup'), 0)
        comp = q.own(self.sec['Wreck90'], 'StaticMeshComponent')
        mats = [q.name(r) for r in q.refs(q.effective(comp, 'Materials'))]
        self.assertEqual(len(mats), 2)
        self.assertNotEqual(mats[0], mats[1])
        self.assertEqual(rec['box'][4], 0.0)
        # (one wreck for every placement of one scale; the mirrored placement's its own, mirrored as its model)
        self.assertEqual(self.rec['Car']['breaks']['wreck']['name'], rec['name'])
        mirrored = self.rec['Mirror']['breaks']['wreck']
        self.assertNotEqual(mirrored['name'], rec['name'])
        self.assertLessEqual(mirrored['box'][1], 0.0)
        self.assertAlmostEqual(mirrored['box'][5] / rec['box'][5], 1.5, places=3)

    def test_a_car_like_blast_burns_a_turn_first(self):
        d = self.d['Car']
        self.assertEqual([e['cls'] for e in d['destroyed']],
                         ['SwapStaticMesh', 'PlayEffectCue', 'PlaySoundCue', 'RadialDamage', 'RadialDamage'])
        self.assertEqual(d['destroyed'][1]['systems'], ['FX_Vehicle_Destruction.P_Car_Explosion'])
        self.assertEqual([e['properties'] for e in d['destroyed'][3:]],
                         [dict(DamageRadius=165.0, DamageAmount=6.0, Offset=[-120.0, 0.0, 0.0]),
                          dict(DamageRadius=165.0, DamageAmount=6.0, Offset=[120.0, 0.0, 0.0])])
        self.assertEqual([(e['cls'], e['turns']) for e in d['damaged']],
                         [('PlayEffectCue', 0), ('PlaySoundCue', 0), ('DamageOverTime', 1)])
        self.assertEqual(d['damaged'][0]['systems'], ['FX_Fire_Dynamic.P_Fire_DamagedVehicle'])
        self.assertEqual(d['damaged'][2]['properties'], dict(DamageAmount=1000, DamageType='XComGame.XComDamageType_Explosion'))

    def test_the_even_light_gives_the_wreck_one_texel_and_a_shadow_map(self):
        rec = self.d['Mirror']['record']
        self.assertEqual(rec['lightmap'], 2)
        self.assertGreater(rec['lights'], 0)
        self.assertEqual(self.rec['Mirror']['breaks']['record']['light'], 'even')

    def test_a_group_breaks_together(self):
        a, b = self.q.name(self.sec['GroupA']), self.q.name(self.sec['GroupB'])
        self.assertEqual(self.d['GroupA']['children'], [b])
        self.assertEqual(self.d['GroupB']['children'], [a])
        self.assertEqual(sorted(self.m['nativeCopies']['breakGroups']['1']), sorted([a.split('.')[-1], b.split('.')[-1]]))

    def test_the_piece_keeps_what_its_old_archetypes_gave_it(self):
        kept = self.rec['Car']['breaks']['kept']
        self.assertIn('bCastDynamicShadow', kept['component'])     # (the donor's archetype's, which the class default changes)
        q = self.q
        comp = q.own(self.sec['Car'], 'StaticMeshComponent')
        self.assertIs(q.effective(comp, 'bCastDynamicShadow', True), False)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class PlainModels(unittest.TestCase):
    def test_a_model_that_does_not_break_is_built_with_none_of_it(self):
        """The default (no `breaks`): the Build runs nothing of model_breaks (a stand-in that refuses every use is in
        its place), and its map is the same bytes as with the module there."""
        import native_copy
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins = fixture_store(root)
            copies = [dict(actor='XComLevelActor_131', label=n, location=[-1728.0, y, 0.0], rotation=[0, 0, 0],
                           generated=model_request(pins, 'crate', n, s))
                      for n, s, y in (('A', None, -1100.0), ('B', [-1, 1.25, 1], -700.0))]
            built = {}
            real = sys.modules['model_breaks']

            class Refused(types.ModuleType):
                def __getattr__(self, name):
                    raise AssertionError('a plain model used model_breaks.%s' % name)
            for name, module in (('stand-in', Refused('model_breaks')), ('real', real)):
                sys.modules['model_breaks'] = module
                try:
                    native_copy.build(native_copy.BuildState(str(BAR), root / name, 'Plain', json.loads(json.dumps(copies)),
                                                             assets=root / 'pins', asset_cache=root / 'cache'))
                finally:
                    sys.modules['model_breaks'] = real
                built[name] = (root / name / 'Plain.upk').read_bytes()
            self.assertEqual(built['stand-in'], built['real'])


@unittest.skipUnless(BAR and BAR.exists() and ALIEN and ALIEN.exists(), NO_BAR or NO_ALIEN)
class StagedBreakAssets(unittest.TestCase):
    def test_a_sound_the_map_lacks_is_brought_and_played(self):
        import native_copy
        import transplant
        from package import Package
        from test_transplant import game_schema
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spark = 'SoundFX.ElectricalSparkCue'
            self.assertNotIn(spark, Package(str(BAR)).by_name)
            lane = [dict(path=spark, donor=dict(package='AlienBase01')),
                    dict(path='SoundAmbience.DebrisMetalCue', donor=dict(package='AlienBase01'))]
            staged, edit, report = transplant.stage_edit(BAR, root / 'stage', dict(copies=[], breakAssets=lane),
                                                         schema=game_schema())
            rows = {r['path']: r for r in report['breakAssets']}
            self.assertGreater(rows[spark]['objectsBrought'], 1)
            self.assertTrue(rows['SoundAmbience.DebrisMetalCue'].get('already'))     # (the Bar has it)
            pins = fixture_store(root)
            breaks = dict(version=1, health=10, **break_presets.expand('sparks', None, BOX))
            copies = [dict(actor='XComLevelActor_131', label='Sparks', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                           generated=model_request(pins, 'crate', 'Sparks', None, breaks))]
            m = native_copy.build(native_copy.BuildState(str(staged), root / 'out', 'Sparks', copies,
                                                         assets=root / 'pins', asset_cache=root / 'cache'))
            q = Package(root / 'out' / 'Sparks.upk')
            d = model_breaks.describe(q, m['nativeCopies']['copies'][0]['export'])
            sounds = collections.Counter(e['properties'].get('Sound') for e in d['destroyed'] if e['cls'] == 'PlaySoundCue')
            self.assertEqual(sounds, collections.Counter({spark: 1, 'SoundAmbience.DebrisMetalCue': 1}))
            self.assertEqual([e.get('systems') for e in d['destroyed'] if e['cls'] == 'PlayEffectCue'],
                             [['FX_Environmental_XPack.P_Sparks_Burst'], ['FX_Destructible_Templates.Machine_Human']])
            # (a cue no map is asked for is refused by name)
            with self.assertRaisesRegex(ValueError, 'ElectricalSparkCue'):
                native_copy.build(native_copy.BuildState(str(BAR), root / 'refused', 'NoSparks', copies,
                                                         assets=root / 'pins', asset_cache=root / 'cache'))


if __name__ == '__main__':
    unittest.main()
