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
from unittest import mock

import numpy as np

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
BLANK, NO_BLANK = labpaths.install_map('CB2_MP_Blank')
PL = 'TheWorld.PersistentLevel.'
DIGEST = 'ab' * 32
BOX = [-64.0, 64.0, -32.0, 32.0, 0.0, 128.0]
# the impact definitions the reference props' actions name that the presets do not play (dust and metal, built as
# EXP-198 played them: F-733, F-762)
REFERENCE_IMPACTS = {'dust': {'FX_Destructible_Templates.Masonry': break_presets.IMPACT_MED},
                     'metal': {'FX_Destructible_Templates.Metal': break_presets.IMPACT_LARGE}}


def request(**fields):
    """A Build's request of a model that breaks (model_breaks.check's), under this table of presets."""
    return dict(version=model_breaks.VERSION, presets=break_presets.VERSION, **fields)


class Requests(unittest.TestCase):
    def test_a_full_request_is_taken_and_a_wrong_one_refused_saying_why(self):
        full = request(health=90, wreck=dict(asset='w', digest=DIGEST, offset=dict(move=[1, 2, 3], turn=15, size=1.2)),
                       light='even', effect='dust', blast='car', burnsFirst=False)
        self.assertIs(model_breaks.check(full), full)
        model_breaks.check(request(health=1, invincible=True))
        model_breaks.check(request(health=2 ** 31 - 1))
        model_breaks.check(request(health=5, shadow='none'))
        model_breaks.check(request(health=5, effect='dust', blast='small', footprint=[-1, 1, -2, 2, 0, 3]))
        for wrong, words in ((request(), 'hit points'), (request(health=0), 'hit points'),
                             (dict(request(health=5), version=1), 'version'),
                             (request(health=5, light='baked'), 'light'),
                             (request(health=5, colour='red'), 'no colour'),
                             (request(health=5, wreck=dict(asset='w')), 'digest'),
                             (request(health=5, wreck=dict(asset='w', digest=DIGEST, offset=dict(size=0))), 'offset'),
                             (dict(request(health=5), presets=1), 'compile it again'),
                             (request(health=5, effect='smoke'), 'no effect preset'),
                             (request(health=5, blast='huge'), 'no blast preset'),
                             (request(health=5, burnsFirst='yes'), 'burnsFirst'),
                             (request(health=5, shadow='faint'), 'baked shadow'),
                             (request(health=5, effect='dust', rebuilt=True), 'no rebuilt'),
                             (request(health=5, blast='small', footprint=[10, 0, 0, 1, 0, 1]), 'footprint'),
                             (request(health=5, blast='small', footprint=[0, 1, 0, 1]), 'footprint')):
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
        self.assertIn('FX_Vehicle_Destruction.P_Car_Explosion', break_presets.assets_of(None, 'car'))
        # (burns first is the car's own, and the record may say not to; a small blast doesn't burn first)
        self.assertEqual(break_presets.expand(None, 'car', BOX, False)['damaged'], [])
        self.assertEqual(break_presets.expand(None, 'small', BOX)['damaged'], [])
        self.assertEqual(len(break_presets.expand(None, 'small', BOX, True)['damaged']), 3)
        dust = break_presets.expand('dust', None, BOX)['destroyed']
        self.assertEqual([x['kind'] for x in dust], ['effect', 'sound'])
        self.assertTrue(dust[0]['params'])

    def test_the_small_blast_is_counted_from_the_models_sides(self):
        # (F-729: the game's one-blast props reach about half a tile past their farthest side; a generator's footprint
        # gives its own 96 back near enough, EXP-198's 316 by 404 model 250 from its middle)
        generator = [-49.6, 49.6, -48.6, 48.6, 0.0, 67.4]
        self.assertEqual(break_presets.placed_blasts('small', generator), [(97.6, 3.0, (0.0, 0.0, 0.0))])
        bastion = [-158.0, 158.0, -202.0, 202.0, 0.0, 200.0]
        self.assertEqual(break_presets.placed_blasts('small', bastion), [(250.0, 3.0, (0.0, 0.0, 0.0))])
        self.assertEqual(break_presets.beyond('small', bastion), (48.0, 92.0))
        self.assertEqual(break_presets.reach('small', bastion), (250.0, 3.0))
        # (a model whose pivot is not its middle: the blast stands at the footprint's middle, at its foot)
        self.assertEqual(break_presets.placed_blasts('small', [0.0, 200.0, 0.0, 100.0, 10.0, 50.0]),
                         [(148.0, 3.0, (100.0, 50.0, 10.0))])
        self.assertEqual(break_presets.reach('small', [0.0, 200.0, 0.0, 100.0, 10.0, 50.0])[0], 148.0)
        # (without a footprint its own row, its blast on a model one tile across)
        self.assertEqual(break_presets.placed_blasts('small'), [(96.0, 3.0, (0.0, 0.0, 0.0))])
        # (the car's and the large blasts stay their own, a sedan's 86 to 89 past its body, F-729)
        sedan = [-196.9, 196.9, -78.6, 78.6, 0.0, 110.3]
        self.assertEqual(break_presets.placed_blasts('car', sedan), break_presets.placed_blasts('car'))
        self.assertEqual(break_presets.beyond('car', sedan), (86.4, 88.1))
        self.assertEqual(break_presets.reach('car', sedan), (285.0, 6.0))
        self.assertIsNone(break_presets.beyond('car', None))
        # (the words say the true reach: past the sides on its own, the radius and the reach past them on a model)
        alone = break_presets.words('blast', 'small')
        self.assertIn('48 units (0.5 tiles) past its farthest side', alone)
        on = break_presets.words('blast', 'small', bastion)
        self.assertIn('radius 250 (2.6 tiles)', on)
        self.assertIn('48 to 92 units beyond its sides', on)
        self.assertIn('86 to 88 units beyond its sides', break_presets.words('blast', 'car', sedan))
        # (the request's footprint places it, the box where it names none)
        e = model_breaks.events(request(health=5, blast='small', footprint=bastion), BOX)['destroyed']
        self.assertEqual([(x['radius'], x['offset']) for x in e if x['kind'] == 'blast'], [(250.0, [0.0, 0.0, 0.0])])
        e = model_breaks.events(request(health=5, blast='small'), BOX)['destroyed']
        self.assertEqual([x['radius'] for x in e if x['kind'] == 'blast'], [112.0])

    def test_splinters_glass_and_sparks_are_made_as_their_reference_props_and_dust_and_metal_as_played(self):
        # (F-732, F-733: the whole height in Size_Z, and the impact definition the reference prop's action names, as
        # EXP-201 played them; dust and metal as EXP-198 played them: half the height, no impact definition, their
        # trial make-up of the props' kind not taken after EXP-201, F-762)
        def made(name):
            return {e['system']: (e.get('heights'), e.get('impact'))
                    for e in break_presets.expand(name, None, BOX, None, None)['destroyed'] if e['kind'] == 'effect'}
        self.assertEqual(made('sparks'), {'FX_Destructible_Templates.Machine_Human': ('whole', break_presets.IMPACT_NO_FLOOR),
                                          'FX_Environmental_XPack.P_Sparks_Burst': ('whole', None)})
        self.assertEqual(made('splinters'), {'FX_Destructible_Templates.Wood': ('whole', break_presets.IMPACT_MED)})
        self.assertEqual(made('glass'), {'FX_Destructible_Templates.Glass': ('whole', None)})
        self.assertEqual(made('dust'), {'FX_Destructible_Templates.Masonry': (None, None)})
        self.assertEqual(made('metal'), {'FX_Destructible_Templates.Metal': (None, None)})
        self.assertNotIn(break_presets.IMPACT_MED, break_presets.assets_of('dust'))
        self.assertNotIn(break_presets.IMPACT_LARGE, break_presets.assets_of('metal'))
        self.assertIn(break_presets.IMPACT_NO_FLOOR, break_presets.assets_of('sparks'))
        self.assertFalse(any('rebuilt' in spec for spec in break_presets.EFFECTS.values()))
        # (every path a preset plays has a donor and its bringing's cost)
        for name in break_presets.EFFECTS:
            for path in break_presets.assets_of(name, None, None):
                self.assertIn(path, break_presets.DONORS, path)
                self.assertTrue(break_presets.bring_bytes(path) and break_presets.bring_disk(path), path)
        # (the size rows: Size_Z the whole height where the make-up says so)
        e = dict(params=[('Size_X', 'size'), ('Size_Z', 'size')], heights='whole')
        self.assertEqual([r[-1][2] for r in model_breaks._params(e, BOX)], [64.0, 128.0])
        self.assertEqual([r[-1][2] for r in model_breaks._params(dict(e, heights=None), BOX)], [64.0, 64.0])

    def test_the_fire_lasts_and_the_others_play_once(self):
        # (KB-121, F-712, F-713: the fire is the car's own, on the destroyed event, and the model stays destroyed)
        fire = break_presets.expand('fire', None, BOX)
        self.assertTrue(fire['lasting'])
        self.assertEqual([x.get('system') or x.get('cue') for x in fire['destroyed']],
                         [break_presets.FIRE['system'], break_presets.FIRE['sound']])
        for name in ('dust', 'metal', 'splinters', 'glass', 'sparks'):
            self.assertFalse(break_presets.expand(name, 'car', BOX)['lasting'], name)

    def test_what_is_offered_waits_for_its_game_run(self):
        # (EXP-194 played the car's blast; EXP-198 the large one, fire, metal and dust, which is shown as Rubble;
        # EXP-201 splinters, glass, sparks and the small blast counted from the model's sides)
        self.assertEqual([n for n in break_presets.names('blast') if break_presets.offered('blast', n)], ['small', 'car', 'large'])
        self.assertEqual([n for n in break_presets.names('effect') if break_presets.offered('effect', n)],
                         ['dust', 'metal', 'splinters', 'glass', 'sparks', 'fire'])
        self.assertEqual(break_presets.label('effect', 'dust'), 'Rubble')
        self.assertEqual(break_presets.label('blast', 'large'), 'Large')
        self.assertEqual([break_presets.name_of('effect', w) for w in ('RUBBLE', 'dust', ' Metal', 'smoke', None)],
                         ['dust', 'dust', 'metal', None, None])
        self.assertIn('rubble', break_presets.words('effect', 'dust'))
        self.assertNotIn('dust', break_presets.words('effect', 'dust'))
        rows = {r['name']: r for r in break_presets.listing('effect')}
        self.assertEqual((rows['dust']['label'], rows['dust']['offered'], rows['sparks']['offered']), ('Rubble', True, True))
        # (a trial builds what is not offered: a blast of a kind, any of a kind, or all; every one is offered since
        # stage B3, so one is taken back here, as a later preset would wait)
        with mock.patch.dict(break_presets.OFFERED, {('blast', 'small'): ('built', 'a test')}):
            self.assertFalse(break_presets.offered('blast', 'small'))
            try:
                break_presets.TRYING.add(('blast', '*'))
                self.assertTrue(all(break_presets.offered('blast', n) for n in break_presets.names('blast')))
                self.assertFalse(break_presets.offered('blast', 'huge'))
            finally:
                break_presets.TRYING.discard(('blast', '*'))
            self.assertFalse(break_presets.offered('blast', 'small'))
        for (kind, name), (state, evidence) in break_presets.OFFERED.items():
            self.assertTrue(break_presets.known(kind, name), name)
            self.assertIn(state, ('played', 'built', 'failed'))
        self.assertEqual(sorted(break_presets.OFFERED), sorted([('effect', n) for n in break_presets.EFFECTS]
                                                               + [('blast', n) for n in break_presets.BLASTS]))
        self.assertIn('1.7 tiles', break_presets.words('blast', 'car'))


def model_request(pins, asset, label, scale=None, breaks=None, roles=None):
    import asset_refs
    import made_model
    import piece_flags
    record = pins.model(asset)['record']
    g = dict(kind='model', version=1, model=dict(asset=asset, revision=1), **({'scale': scale} if scale else {}))
    s = asset_refs.scale_of(g)
    digest = pins.row('model', asset)['digest']
    key = made_model.variant_key(digest, s, 'hulls', 0.2)
    g['build'] = dict(digest=digest, cut=[0, 1], placement=label, collides=True,
                      roles=dict(piece_flags.model_roles(record), **(roles or {})),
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
        turned = dict(wreck, offset=dict(move=[40.0, 0.0, 0.0], turn=90.0, size=0.5))
        # (Floor: its roles as the compiler gives a model that breaks into a wreck, piece_flags.MODEL_WRECK)
        cases = [('Hide1', None, request(health=1), None),
                 ('Floor', None, request(health=5, wreck=wreck), None),
                 ('Wreck90', None, request(health=90, wreck=wreck, effect='metal'), None),
                 ('Mirror', [-1.5, 1.5, 1.5], request(health=90, wreck=wreck, light='even'), None),
                 ('Car', None, request(health=90, wreck=wreck, blast='car'), None),
                 ('Never', None, request(health=90, invincible=True), None),
                 ('GroupA', None, request(health=40, wreck=wreck), 1),
                 ('GroupB', None, request(health=40), 1),
                 ('Fire', None, request(health=5, effect='fire'), None),
                 ('Turned', None, request(health=5, wreck=turned), None),
                 ('Plain', None, None, None),
                 ('NoShadow', None, request(health=5, shadow='none'), None),
                 ('Splinters', None, request(health=5, effect='splinters'), None),
                 ('Glass', None, request(health=5, effect='glass'), None)]
        copies = []
        for k, (label, scale, breaks, group) in enumerate(cases):
            copies.append(dict(actor='XComLevelActor_131', label=label, location=[-1728.0, -1100.0 + 240 * k, 0.0],
                               rotation=[0, 0, 0], generated=model_request(pins, 'crate', label, scale, breaks,
                                                                           dict(floor=True) if label == 'Floor' else None),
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
        # (only the fire's model stays destroyed for good, F-713)
        self.assertEqual({label: self.d[label]['timeBeforeDeath'] for label in self.d if self.d[label]['timeBeforeDeath']},
                         {'Fire': -1.0})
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
        # (a request that names no light gets none, the default: F-723)
        self.assertEqual(self.rec['Wreck90']['breaks']['record']['light'], 'none')
        self.assertEqual((model_breaks.WRECK_LIGHT, model_breaks.wreck_light()), ('none', 'none'))
        self.assertEqual(w['destroyed'][1]['systems'], ['FX_Destructible_Templates.Metal'])
        # (the template's parameter set: the game's kitchen counter's, parameter for parameter, sized to the model's
        # half extents: F-714)
        params = w['destroyed'][1]['params']
        box = self.rec['Wreck90']['box']           # (its world box: the model stands unturned)
        self.assertEqual(params['Spawn'], 1.0)
        for k, axis in enumerate('XYZ'):
            self.assertAlmostEqual(params['Size_' + axis], (box[2 * k + 1] - box[2 * k]) / 2, places=1)
        self.assertEqual([r['Name'] for r in w['destroyed'][1]['paramRows']],
                         [row[0] for row in break_presets.EFFECTS['metal']['effects'][0][1]])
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
        # (a wreck with its model's offset is a variant of its own: turned a quarter, half its size, moved 40 along x)
        turned = self.rec['Turned']['breaks']['wreck']
        self.assertNotEqual(turned['name'], rec['name'])
        self.assertEqual(turned['placedBy'], dict(move=[40.0, 0.0, 0.0], turn=90.0, size=0.5))
        self.assertAlmostEqual(turned['box'][1] - turned['box'][0], (rec['box'][3] - rec['box'][2]) * 0.5, places=2)
        self.assertAlmostEqual((turned['box'][0] + turned['box'][1]) / 2, 40.0 + (rec['box'][2] + rec['box'][3]) / -4, places=2)
        self.assertAlmostEqual(turned['box'][5], rec['box'][5] * 0.5, places=2)

    def test_its_floor_is_its_roles_whose_wreck_keeps_it_through_the_swap(self):
        # (F-776, KB-140: the swap keeps the actor's flags, so the wreck's top is a floor only where the breaking actor
        # saves bPathColliding, as the game's props that leave a wreck to stand on do; the retype to a prop, whose class
        # default is off, keeps what the roles wrote)
        self.assertIs(self.q.effective(self.sec['Floor'], 'bPathColliding', False), True)
        self.assertEqual(self.d['Floor']['class'], 'XComDestructibleActor')
        self.assertEqual(self.d['Floor']['destroyed'][0]['cls'], 'SwapStaticMesh')
        self.assertIs(self.q.effective(self.sec['Wreck90'], 'bPathColliding', False), False)     # (a structure's roles)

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

    def test_an_effect_names_its_reference_props_impact_definition_and_sizes_by_the_whole_height(self):
        # (F-732, F-733: the splinters as the game's diner table makes them, the glass as its window does (no impact
        # definition); metal as EXP-198 played it: no impact definition, Size_Z the half height)
        box = self.rec['Splinters']['box']
        for label, system, impact in (('Splinters', 'FX_Destructible_Templates.Wood', break_presets.IMPACT_MED),
                                      ('Glass', 'FX_Destructible_Templates.Glass', None)):
            with self.subTest(label=label):
                effect = next(e for e in self.d[label]['destroyed'] if e['cls'] == 'PlayEffectCue' and e['systems'] == [system])
                self.assertEqual(effect['systems'], [system])
                self.assertEqual(effect['properties'].get('WeaponImpactDefinitions'), impact)
                self.assertAlmostEqual(effect['params']['Size_Z'], box[5] - box[4], places=1)
                self.assertAlmostEqual(effect['params']['Size_X'], (box[1] - box[0]) / 2, places=1)
                if impact:
                    self.assertIn(impact, self.rec[label]['breaks']['plays'])
        metal = self.d['Wreck90']['destroyed'][1]
        self.assertNotIn('WeaponImpactDefinitions', metal['properties'])
        self.assertNotIn('rebuilt', self.rec['Wreck90']['breaks']['presets'])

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

    def test_one_of_no_baked_shadow_saves_its_component_casting_none(self):
        # (stage B2: the relight leaves out a component that saves bCastStaticShadow off, shadows.is_caster)
        import shadows
        q = self.q
        self.assertIs(self.d['NoShadow']['staticShadow'], False)
        self.assertEqual(self.rec['NoShadow']['breaks']['shadow'], 'none')
        for label in ('Hide1', 'Wreck90', 'Plain'):
            self.assertIs(self.d[label]['staticShadow'], True, label)
            self.assertNotIn('shadow', self.rec[label].get('breaks') or {})
        self.assertFalse(shadows.is_caster(q, q.own(self.sec['NoShadow'], 'StaticMeshComponent')))
        # (its events are those of any model that leaves nothing)
        self.assertEqual([e['cls'] for e in self.d['NoShadow']['destroyed']], ['Hide'])

    def test_the_piece_keeps_what_its_old_archetypes_gave_it(self):
        kept = self.rec['Car']['breaks']['kept']
        self.assertIn('bCastDynamicShadow', kept['component'])     # (the donor's archetype's, which the class default changes)
        q = self.q
        comp = q.own(self.sec['Car'], 'StaticMeshComponent')
        self.assertIs(q.effective(comp, 'bCastDynamicShadow', True), False)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class PresetsAsTheGame(unittest.TestCase):
    def test_each_effect_is_its_reference_props_parameter_for_parameter(self):
        """Each effect preset's effects are those its reference prop of URB_Bar plays on being destroyed, each with
        the game's parameter set row for row (its name, type, colour and the vector beside it, scalar, vector), but
        for the sizes, which are the model's (F-714)."""
        from package import Package
        q = Package(str(BAR))

        def value(v):
            return v['value'] if isinstance(v, dict) else v
        for name, spec in break_presets.EFFECTS.items():
            if name == 'fire':
                continue        # (the car's damaged fire, on a destroyed event: test_the_fire_lasts_...)
            with self.subTest(preset=name):
                arch = q.by_name[spec['reference']]
                played, impacts = [], {}
                for row in q.structs(q.own(arch, 'DestroyedEvents')):
                    action = value(row.get(('Action', 0)))
                    cue = q.own(action, 'EffectCue') if action else None
                    if not cue:
                        continue
                    systems = [q.name(value(r.get(('ParticleSystem', 0)))) for r in q.structs(q.own(cue, 'ParticleSystems'))]
                    rows = [{k[0]: value(v) for k, v in r.items()}
                            for r in q.structs(q.own(q.own(action, 'InstanceParameters'), 'InstanceParameters'))]
                    played.append((systems[0], rows))
                    impact = q.own(action, 'WeaponImpactDefinitions')
                    impacts[systems[0]] = q.name(impact) if impact else None
                ours = [(system, rows) for system, rows, _ in spec['effects']]
                self.assertEqual(sorted(s for s, _ in played if s in {o for o, _ in ours}), sorted(s for s, _ in ours))
                # (the impact definition each action names, as the game's make-up of it gives it: F-733; dust and
                # metal are played without the ones their reference props name, EXP-198, F-762)
                game_like = dict(break_presets.make_up(name).get('impacts') or {}, **REFERENCE_IMPACTS.get(name, {}))
                self.assertEqual({s: game_like.get(s) for s, _ in ours}, {s: impacts[s] for s, _ in ours})
                for system, rows in ours:
                    game = dict(played)[system]
                    self.assertEqual([r['Name'] for r in game], [r[0] for r in rows])
                    for g, r in zip(game, rows):
                        kind = r[1]
                        self.assertEqual(g['ParamType'], dict(color='PSPT_Color', vector='PSPT_Vector').get(kind, 'PSPT_Scalar'))
                        if kind == 'color':
                            self.assertEqual([round(c * 255) for c in g['Color']], list(r[2]), r[0])
                            self.assertEqual([round(v, 4) for v in g['Vector']], list(r[3]), r[0])
                        elif kind == 'vector':
                            self.assertEqual((round(g['Scalar'], 4), [round(v, 4) for v in g['Vector']]), (r[2], list(r[3])))
                        elif kind == 'scalar':
                            self.assertEqual(None if 'Scalar' not in g else round(g['Scalar'], 4), r[2], r[0])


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


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class BakedShadow(unittest.TestCase):
    """(asset library stage B2) A crate that breaks, built baked at one place on URB_Bar's outdoor ground twice: with
    its baked shadow kept (the default, as the game's props keep theirs, F-710) the ground round it is relit darker
    than the map's bake; with none its component saves bCastStaticShadow off, the relight leaves it out as a caster,
    nothing but the crate itself is relit, and the ground's texels under it read as the map's bake. Read from the
    built packages' own lighting textures."""
    PLACE = [-1728.0, -1440.0, 0.0]

    @classmethod
    def setUpClass(cls):
        import native_copy
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        pins = fixture_store(root)
        cls.p = Package(str(BAR))
        cls.built = {}
        for shadow in ('kept', 'none'):
            breaks = request(health=5, **({'shadow': 'none'} if shadow == 'none' else {}))
            copies = [dict(actor='XComLevelActor_131', label='Crate', location=cls.PLACE, rotation=[0, 0, 0],
                           generated=model_request(pins, 'crate', 'Crate', None, breaks))]
            out = root / shadow
            m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Shadow', copies, assets=root / 'pins',
                                                         asset_cache=root / 'cache', bake=True, cache='Shadow_Lighting'))
            relit = json.loads((out / 'Shadow.relight.json').read_text(encoding='utf-8'))
            # (the textures the relight did not write are read where the game reads them: the map's own cache)
            import package as viewer_package
            viewer_package.link_caches(out, Path(BAR).parent)
            cls.built[shadow] = dict(m=m, q=Package(out / 'Shadow.upk'), relit=relit)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def crate(self, shadow):
        b = self.built[shadow]
        (rec,) = b['m']['nativeCopies']['generatedWalls']
        (copy,) = b['m']['nativeCopies']['copies']
        return rec, b['q'].name(b['q'].own(copy['export'], 'StaticMeshComponent'))

    def ground_light(self, p, name, box):
        """The flat light and the shadow-map values of the component `name`'s texels on the ground round the crate's
        world box (within a tile of it, at its foot), or None where it has none there."""
        import lightmap_encode
        import lightmap_texels
        import lightmap_textures
        import lighting_records
        import shadowmaps
        ci = p.by_name[name]
        lm = lighting_records.component_record(p, ci)['lods'][0]['lightmap']
        if lm.get('type') != 2:
            return None
        nac_i, dmc_i = lm['slots'][0]['index'], lm['slots'][1]['index']
        nac = lightmap_textures.top_mip_rgb(p, nac_i)
        h, w = nac.shape[:2]
        t = lightmap_texels.rasterise(lightmap_texels.component_mesh(p, ci), lightmap_texels.world_matrix(p, ci),
                                      lm, [w, h], normals_only=True)
        x, y, z = t['world'][:, 0], t['world'][:, 1], t['world'][:, 2]
        near = ((x > box[0] - 96) & (x < box[1] + 96) & (y > box[2] - 96) & (y < box[3] + 96)
                & (np.abs(z - box[4]) < 4))
        if near.sum() < 8:
            return None
        px, py = t['px'][near], t['py'][near]
        colour, directional = lightmap_encode.decode(nac[py, px], lightmap_textures.top_mip_rgb(p, dmc_i)[py, px],
                                                     lm['slots'][1]['scale'])
        flat = (colour * directional.sum(-1, keepdims=True)).mean(-1)
        # (each shadow map read at the same points: the lightmap's texel back to the mesh's coordinates, then through
        # the shadow map's own scale and bias)
        (ls_x, ls_y), (lb_x, lb_y) = lm['coordinateScale'], lm['coordinateBias']
        u, v = ((px + 0.5) / w - lb_x) / ls_x, ((py + 0.5) / h - lb_y) / ls_y
        shade = []
        for sm in shadowmaps.shadow_maps(p, ci):
            raw, sw, sh = lightmap_textures.top_mip_bytes(p, sm['texture'])
            image = np.frombuffer(raw, np.uint8).reshape(sh, sw) / 255.0
            sx = np.clip(np.floor((u * sm['scale'][0] + sm['bias'][0]) * sw), 0, sw - 1).astype(np.int64)
            sy = np.clip(np.floor((v * sm['scale'][1] + sm['bias'][1]) * sh), 0, sh - 1).astype(np.int64)
            shade.append(image[sy, sx])
        return dict(flat=flat, shade=np.concatenate(shade) if shade else np.zeros(0))

    def test_kept_the_ground_round_it_is_relit_darker(self):
        rec, comp = self.crate('kept')
        relit = [c['component'] for c in self.built['kept']['relit']['components'] if c['component'] != comp]
        self.assertTrue(relit)
        drops = []
        for name in relit:
            before, after = self.ground_light(self.p, name, rec['box']), self.ground_light(self.built['kept']['q'], name, rec['box'])
            if before is None or after is None:
                continue
            drops.append(float((before['flat'] - after['flat']).mean() + ((before['shade'] - after['shade']).mean()
                                                                           if len(before['shade']) else 0.0)))
        self.assertTrue(drops, 'no ground under the crate was relit')
        self.assertGreater(max(drops), 0.01, drops)

    def test_none_casts_nothing_and_the_ground_under_it_reads_as_the_maps_bake(self):
        import shadows
        rec, comp = self.crate('none')
        b = self.built['none']
        self.assertFalse(shadows.is_caster(b['q'], b['q'].by_name[comp]))
        self.assertEqual(rec['breaks']['shadow'], 'none')
        # (nothing but the crate is relit: no edit box of it as a caster reaches another piece)
        self.assertEqual([c['component'] for c in b['relit']['components']], [comp])
        # (it is still lit itself: its own lightmap written, as the kept one's is)
        self.assertGreater(b['relit']['components'][0]['texels']['ours'], 0)
        # (the ground the kept crate darkens reads here as the map's bake, texel for texel)
        kept_rec, kept_comp = self.crate('kept')
        compared = 0
        for c in self.built['kept']['relit']['components']:
            if c['component'] == kept_comp:
                continue
            before, after = self.ground_light(self.p, c['component'], rec['box']), self.ground_light(b['q'], c['component'], rec['box'])
            if before is None:
                continue
            np.testing.assert_allclose(after['flat'], before['flat'], atol=1e-6)
            np.testing.assert_allclose(after['shade'], before['shade'], atol=1e-6)
            compared += 1
        self.assertGreater(compared, 0)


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
            breaks = request(health=10, effect='sparks')
            copies = [dict(actor='XComLevelActor_131', label='Sparks', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                           generated=model_request(pins, 'crate', 'Sparks', None, breaks))]
            m = native_copy.build(native_copy.BuildState(str(staged), root / 'out', 'Sparks', copies,
                                                         assets=root / 'pins', asset_cache=root / 'cache'))
            q = Package(root / 'out' / 'Sparks.upk')
            d = model_breaks.describe(q, m['nativeCopies']['copies'][0]['export'])
            sounds = collections.Counter(e['properties'].get('Sound') for e in d['destroyed'] if e['cls'] == 'PlaySoundCue')
            self.assertEqual(sounds, collections.Counter({spark: 1, 'SoundAmbience.DebrisMetalCue': 1}))
            self.assertEqual([e.get('systems') for e in d['destroyed'] if e['cls'] == 'PlayEffectCue'],
                             [['FX_Destructible_Templates.Machine_Human'], ['FX_Environmental_XPack.P_Sparks_Burst']])
            # (the impact definition the sparks' machine debris names: URB_Bar holds it, F-733)
            machine = next(e for e in d['destroyed'] if e.get('systems') == ['FX_Destructible_Templates.Machine_Human'])
            self.assertEqual(machine['properties']['WeaponImpactDefinitions'], break_presets.IMPACT_NO_FLOOR)
            # (a cue no map is asked for is refused by name)
            with self.assertRaisesRegex(ValueError, 'ElectricalSparkCue'):
                native_copy.build(native_copy.BuildState(str(BAR), root / 'refused', 'NoSparks', copies,
                                                         assets=root / 'pins', asset_cache=root / 'cache'))


@unittest.skipUnless(BAR and BAR.exists() and BLANK and BLANK.exists(), NO_BAR or NO_BLANK)
class StagedImpactDefinitions(unittest.TestCase):
    def test_an_impact_definition_the_map_lacks_is_brought_with_its_effects(self):
        # (the blank base new maps are made on holds none of the three, F-733: the Build brings one from URB_Bar)
        import transplant
        from package import Package
        from test_transplant import game_schema
        self.assertNotIn(break_presets.IMPACT_NO_FLOOR, Package(str(BLANK)).by_name)
        with tempfile.TemporaryDirectory() as tmp:
            lane = [dict(path=break_presets.IMPACT_NO_FLOOR, donor=dict(package=break_presets.DONORS[
                break_presets.IMPACT_NO_FLOOR]))]
            staged, _, report = transplant.stage_edit(BLANK, Path(tmp) / 'stage', dict(copies=[], breakAssets=lane),
                                                      schema=game_schema())
            row = report['breakAssets'][0]
            self.assertGreater(row['objectsBrought'], 1)
            q = Package(str(staged))
            index = q.by_name[break_presets.IMPACT_NO_FLOOR]
            self.assertEqual(q.cls(index), model_breaks.IMPACT_CLASS)
            # (and the burning sparks an explosion's impact plays with it)
            self.assertTrue(any(q.cls(i + 1) == 'ParticleSystem' and 'Fire_Md_NoFloor' in q.name(i + 1)
                                for i in range(len(q.exports))))


if __name__ == '__main__':
    unittest.main()
