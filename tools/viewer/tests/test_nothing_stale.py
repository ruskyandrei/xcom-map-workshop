"""Nothing stale (the asset library plan, 4.3 and 8; stage M5): for each change a user makes to an asset or the game
under a built project, every reader of what was made from it goes stale, and nothing else does; and the caches an
unrelated change leaves are reused, so a Build from a warm cache makes what a cold one makes.

The library (every model and picture made by the test): a kiosk whose own collision boxes are kept and whose slot is
bound to the material `tile`, a cart and its wreck imported as a pair, the materials `tile` and `sand`, a look naming
`tile`, and beside them a crate and a material `other` the project uses not. The project places the kiosk and the cart
and has a made wall whose face 1 names `sand`, and its Build brought a game material by name from a map of a generated
install. The changes: the kiosk's file imported again; its collision boxes edited; the cart's breaks changed; its
wreck's file imported again; the tile's picture replaced; its repeat changed; the game material's map changed on disk;
the install changed (another folder, its maps of other bytes); the material index made again; and, unrelated, the crate
edited and the other material's picture replaced. The readers:

- the Build's staleness (asset_pins.build_changes, the one judgement Play, Install, the map maker's proof and `mapmaker
  check build` take of a build: tactical_source.py, installs.py, map_runs.py), and the page's baked light
  (build_light.light's assetsChanged), each naming what changed;
- Bake preview's kept result of the kiosk (its key: bake_preview.inputs_of, as start reads it);
- the page's card pictures (a model's and a look's kept by the listing's `drawn`, a material's by its revision);
- the weight table's kept forecasts (asset_weight's files in the cache, by the asset whose content they are of).
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_page  # noqa: E402
import asset_pairs  # noqa: E402
import asset_pins  # noqa: E402
import asset_weight  # noqa: E402
import bake_preview  # noqa: E402
import build_light  # noqa: E402
import look_writes  # noqa: E402
import paths  # noqa: E402
from asset_store import AssetStore  # noqa: E402
paths.use('editor', 'bake')

BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                  tall='repeat', openings=[], seed=2, look=dict(mesh=BAR_B, measure=1),
                                                  sides=dict(A=dict(surface=dict(material=dict(asset='sand', revision=1))))))
PL = 'TheWorld.PersistentLevel.'
VARIANT = 'URB_Bar_Remix_0f8b'
BUILD_ID = VARIANT + '-20261219-101500-0a1b2c3d'
PROJECT = '0f8b2c4e-1d2a-4b6c-8e9f-0123456789ab'
GAME_MATERIAL = 'URB_Foo.Materials.M_Brick'
STAGE = dict(sun=dict(rotation=[-8192, 8192, 0], color=[255, 245, 215], brightness=1.1), light=None)
READERS = ('build', 'light', 'bake', 'cards', 'weight')


def bare(record):
    return {k: v for k, v in record.items() if k != 'files'}


def install(root, holder=b'URB_Foo, as cooked', stage=b'the blank stage'):
    """A generated game folder: its cooked folder holding the game material's map and the blank stage."""
    cooked = Path(root) / 'XEW' / 'XComGame' / 'CookedPCConsole'
    cooked.mkdir(parents=True)
    (Path(root) / 'XEW' / 'XComGame' / 'Config').mkdir(parents=True)
    (cooked / 'URB_Foo.upk').write_bytes(holder)
    (cooked / 'CB2_MP_Blank.upk').write_bytes(stage)
    return Path(root)


def stand_in_read(package_path, m, out, caches=None):
    """build_light.read's stand-in: a Build's light of no piece (what it holds is build_light's own tests')."""
    return dict(format=build_light.FORMAT, buildId=m['buildId'], diagnostics=[], pieces={}, textures={})


class NothingStale(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='nothing-stale-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.game = install(self.root / 'game')
        self.settings = self.root / 'settings.json'
        self.use_game(self.game)
        before = os.environ.get('XCOM_MAP_WORKSHOP_SETTINGS')
        os.environ['XCOM_MAP_WORKSHOP_SETTINGS'] = str(self.settings)
        self.addCleanup(lambda: os.environ.pop('XCOM_MAP_WORKSHOP_SETTINGS', None) if before is None
                        else os.environ.__setitem__('XCOM_MAP_WORKSHOP_SETTINGS', before))
        for name in ('read',):
            p = mock.patch.object(build_light, name, stand_in_read)
            p.start()
            self.addCleanup(p.stop)
        self.store = s = AssetStore(self.root / 'assets')
        self.cache = self.root / 'cache'
        sf.save_material(s, 'tile', 'Blue tile', colour=(40, 70, 160), surface='tile', repeat=[128, 128])
        sf.save_material(s, 'sand', 'Sand', colour=(200, 180, 120), surface='sand')
        sf.save_material(s, 'other', 'Other', colour=(90, 90, 90), surface='stone')
        s.import_model(sf.box_model(size=(1.0, 2.5, 1.0)), name='Kiosk', asset_id='kiosk', file_name='kiosk.glb')
        r = s.load('model', 'kiosk')
        s.save('model', 'kiosk', dict(bare(r), collision=dict(mode='own', boxes=[dict(centre=[32, -32, 80], size=[64, 64, 160])]),
                                      slots=[dict(x, material=dict(asset='tile', revision=1)) for x in r['slots']]), expected=1)
        asset_pairs.import_pair(s, sf.pair_model(), name='Cart', file_name='cart.glb')
        s.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name='Crate', asset_id='crate', file_name='crate.glb')
        s.save('look', 'tile-wall', dict(name='Tile wall', tags=[], origin=dict(how='made'), licence=None, credits=None, piece='wall',
                                         setting='Urban', choices=dict(look=dict(mesh=BAR_B, measure=1), sides={
                                             'A': {'surface': {'material': {'asset': 'tile', 'revision': 1}}}})), expected=0)
        self.document = sf.compile_document([sf.placed_model('Kiosk_copy1', 'kiosk', revision=2),
                                             sf.placed_model('Cart_copy2', 'cart'),
                                             sf.made_piece(WALL, 'Wall_copy3')])
        self.build()

    def use_game(self, game):
        self.settings.write_text(json.dumps(dict(game=str(game), assets=str(self.root / 'assets'), cache=str(self.root / 'cache'))),
                                 encoding='utf-8', newline='\n')

    def build(self):
        """The project built: its assets captured, compiled and made (shared_fixtures.built_offline, the Build's
        generators) from the warm cache, and its manifest with the game material it brought."""
        import compiler
        folder = self.root / ('pins-%s' % hashlib.sha256(os.urandom(8)).hexdigest()[:8])
        asset_pins.capture(self.store, self.document, folder)
        pins = asset_pins.Pins(folder, cache=self.cache)            # (as build.py reads its capture)
        spec, report = compiler.compile_project(self.document, sf.compile_scene(), assets=pins)
        self.assertEqual(report['leftOut'], [])
        holder = self.game / 'XEW' / 'XComGame' / 'CookedPCConsole' / 'URB_Foo.upk'
        named = dict(materials=[dict(path=GAME_MATERIAL, how='holder', package='URB_Foo', file='%s\\XEW\\XComGame\\CookedPCConsole\\URB_Foo.upk'
                                     % asset_pins.INSTALL, sha256=hashlib.sha256(holder.read_bytes()).hexdigest(), zones=['Wall_copy3:B.surface'])])
        self.manifest = dict(schema='xcom-map-workshop/package', buildId=BUILD_ID, builtAt='2026-12-19T10:15:00', quick=False,
                             variant=VARIANT, project=dict(id=PROJECT, revision=3), source=dict(map='URB_Bar'), files={},
                             lightingUnchanged=False, builtActors={PL + 'Kiosk_copy1': PL + 'XComLevelActor_412'},
                             asBuilt=self.document, assets=pins.table(), namedMaterials=named)
        package = self.root / 'builds' / VARIANT
        (package / 'CookedPCConsole').mkdir(parents=True, exist_ok=True)
        (package / 'CookedPCConsole' / (VARIANT + '.upk')).write_bytes(b'the built map')
        (package / 'manifest.json').write_text(json.dumps(self.manifest), encoding='utf-8')
        self.made = sf.built_offline(spec, pins, self.cache)
        return spec, pins

    # ---- the readers

    def digests(self):
        return {r['id']: self.store.capture(r['kind'], r['id'])[2] for r in self.store.list() if r['state'] == 'ok'}

    def read(self):
        """Each reader's view now: {reader: what it keeps its result by, or the changes it names}."""
        out = {}
        out['build'] = sorted(c['id'] for c in asset_pins.build_changes(self.manifest, self.store.root))
        light = build_light.light(self.cache, self.root / 'builds', PROJECT, VARIANT, assets=self.store.root)
        out['light'] = sorted(c['id'] for c in light.get('assetsChanged') or [])
        record = self.store.load('model', 'kiosk')
        draft = bake_preview.draft_of(record, {})
        out['bake'] = bake_preview.inputs_of('kiosk', record, draft, record['files'], bake_preview.stage_of(STAGE), 0,
                                             bake_preview.slot_materials(draft, lambda i: self.store.capture('material', i)),
                                             bake_preview.stage_digest(json.loads(self.settings.read_text())['game']))[1]
        cards = {('model', r['id']): r['drawn'] for r in asset_page.listing(self.store, self.cache)['models']}
        cards.update({('look', r['id']): r['drawn'] for r in look_writes.listing(self.store)['looks']})
        cards.update({('material', r['id']): r['revision'] for r in self.store.list('material')})
        out['cards'] = cards
        before = set(self.weights())
        asset_weight.forecast_box(self.store, self.cache, self.document)
        for r in self.store.list('material'):
            import material_weight
            rec, files, digest = self.store.capture('material', r['id'])
            material_weight.card(rec, files, self.cache, digest)
        made, owners = set(self.weights()) - before, self.owners()
        out['weight'] = sorted({owners.get(f, f) for f in made})
        return out

    def weights(self):
        """The weight table's kept files: a model's forecasts (under its digest) and a material's textures' mips
        (under each texture's key), each as the digest or key it is kept by."""
        import material_make
        root, mips = self.cache / 'assets', Path(self.cache).joinpath(*material_make.FOLDER)
        out = [p.relative_to(root).parts[0] for p in root.rglob('weight-*')] if root.is_dir() else []
        return out + ([p.relative_to(mips).parts[0] for p in mips.rglob('*') if p.is_file()] if mips.is_dir() else [])

    def owners(self):
        """{digest or texture key: asset id} of what the library holds now."""
        import material_bases
        import material_pictures
        out = {d: aid for aid, d in self.digests().items()}
        for r in self.store.list('material'):
            record, files, _ = self.store.capture('material', r['id'])
            for base in {b for b, _ in material_pictures.USE_BASES.values()} | {material_bases.FALLBACK}:
                try:
                    out.update({t['key']: r['id'] for t in material_pictures.textures(record, files, base).values()})
                except (KeyError, ValueError):
                    pass
        return out

    def stale(self, then, now):
        """{reader: what of it went stale}: the ids the Build's and the light's checks name, whether the bake's key
        changed, the cards whose key changed, the assets whose weight was forecast anew."""
        return dict(build=now['build'], light=now['light'], bake=then['bake'] != now['bake'],
                    cards=sorted(k[1] for k in set(then['cards']) | set(now['cards'])
                                 if then['cards'].get(k) != now['cards'].get(k)),
                    weight=now['weight'])

    # ---- the changes

    def model_file(self, aid, size):
        r = self.store.load('model', aid)
        self.store.reimport(aid, sf.box_model(size=size), r['revision'], file_name='%s.glb' % aid)

    def record(self, kind, aid, **changes):
        r = self.store.load(kind, aid)
        self.store.save(kind, aid, dict(bare(r), **changes), expected=r['revision'])

    def picture(self, aid, colour):
        r = self.store.load('material', aid)
        files = {n: self.store.read_file('material', aid, n, r) for n in r['files']}
        files[r['pictures']['colour']] = sf.png_bytes(colour, (128, 64))
        self.store.save('material', aid, bare(r), files, expected=r['revision'])

    def holder(self, data):
        (self.game / 'XEW' / 'XComGame' / 'CookedPCConsole' / 'URB_Foo.upk').write_bytes(data)

    def other_install(self):
        self.use_game(install(self.root / 'game-2', holder=b'URB_Foo, of another install', stage=b'another blank stage'))

    def index_again(self):
        """The material index made again: its published file written anew, the install as it was."""
        index = self.cache / 'materials' / 'index.json'
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(json.dumps(dict(version=1, packages=[], materials=[])), encoding='utf-8')

    CASES = [
        ('the kiosk\'s file imported again', lambda t: t.model_file('kiosk', (1.0, 2.0, 1.0)),
         dict(build=['kiosk'], light=['kiosk'], bake=True, cards=['kiosk'], weight=['kiosk'])),
        ('its collision boxes edited', lambda t: t.record('model', 'kiosk', collision=dict(
            mode='own', boxes=[dict(centre=[32, -32, 64], size=[64, 64, 128])])),
         dict(build=['kiosk'], light=['kiosk'], bake=True, cards=['kiosk'], weight=['kiosk'])),
        ('the cart\'s breaks changed', lambda t: t.record('model', 'cart', breaks=dict(
            t.store.load('model', 'cart')['breaks'], hitPoints=40)),
         dict(build=['cart'], light=['cart'], bake=False, cards=['cart'], weight=['cart'])),
        ('its wreck\'s file imported again', lambda t: t.model_file('cart-wreck', (2.0, 0.5, 2.0)),
         dict(build=['cart-wreck'], light=['cart-wreck'], bake=False, cards=['cart-wreck'], weight=['cart-wreck'])),
        ('the tile\'s picture replaced', lambda t: t.picture('tile', (200, 30, 30)),
         dict(build=['tile'], light=['tile'], bake=True, cards=['kiosk', 'tile', 'tile-wall'], weight=['tile'])),
        # (its textures are its pictures' alone: the weight's are kept; a card is kept by the content of the materials
        # it shows, so the kiosk's is drawn again though a slot takes its model's mapping)
        ('its repeat changed', lambda t: t.record('material', 'tile', repeat=[64, 64]),
         dict(build=['tile'], light=['tile'], bake=False, cards=['kiosk', 'tile', 'tile-wall'], weight=[])),
        ('the game material\'s map changed on disk', lambda t: t.holder(b'URB_Foo, patched'),
         dict(build=[GAME_MATERIAL], light=[GAME_MATERIAL], bake=False, cards=[], weight=[])),
        ('the install changed', lambda t: t.other_install(),
         dict(build=[GAME_MATERIAL], light=[GAME_MATERIAL], bake=True, cards=[], weight=[])),
        ('the material index made again', lambda t: t.index_again(),
         dict(build=[], light=[], bake=False, cards=[], weight=[])),
        ('unrelated: the crate edited', lambda t: t.record('model', 'crate', size=2.0),
         dict(build=[], light=[], bake=False, cards=['crate'], weight=[])),
        ('unrelated: another material\'s picture replaced', lambda t: t.picture('other', (10, 200, 10)),
         dict(build=[], light=[], bake=False, cards=['other'], weight=['other'])),
    ]

    def test_each_change_makes_its_readers_stale_and_nothing_else(self):
        for words, change, expected in self.CASES:
            with self.subTest(words):
                self.setUp_again()
                then = self.read()
                self.assertEqual(self.stale(then, self.read()), dict(build=[], light=[], bake=False, cards=[], weight=[]),
                                 'read twice: nothing stale')
                change(self)
                self.assertEqual(self.stale(then, self.read()), expected)

    def setUp_again(self):
        if getattr(self, '_fresh', True):
            self._fresh = False
            return
        self.doCleanups()
        self.setUp()

    def test_a_bound_slots_page_material_is_named_by_the_materials_content(self):
        """The page holds a model's materials by id and keeps the first it read (model_wiring.js register): a bound
        slot's id ends with its material's content, so a material saved since is drawn as it is now."""
        def slot():
            record = asset_page.model(self.store, self.cache, 'kiosk')
            return record['slots'][0]['material'], record['materials'][record['slots'][0]['material']]
        first, page = slot()
        self.assertEqual(slot()[0], first)
        self.record('model', 'crate', size=2.0)
        self.record('material', 'tile', name='Tile, renamed')
        self.assertEqual(slot()[0], first, 'nothing it draws changed')
        self.picture('tile', (200, 30, 30))
        now, page_now = slot()
        self.assertNotEqual(now, first)
        self.assertTrue(now.startswith(first.rsplit(':', 1)[0] + ':'))
        self.assertNotEqual(page_now, page)

    def test_a_warm_cache_makes_what_a_cold_one_makes_and_an_unrelated_change_reuses_it(self):
        spec, pins = self.build()
        warm = sf.built_offline(spec, pins, self.cache)
        self.assertEqual(warm, self.made)
        cold = sf.built_offline(spec, pins, self.root / 'cold')
        self.assertEqual(cold, warm)
        # (an unrelated change: the kept geometry and mips are used as they are, none made again)
        self.record('model', 'crate', size=2.0)
        self.picture('other', (10, 200, 10))
        with self.making() as made:
            spec2, pins2 = self.build()
            self.assertEqual(self.made, warm)
        self.assertEqual(made, dict(geometry=[], mips=0))
        # (a related one: what it changed is made again, the tile's textures alone, and the rest is the same)
        self.picture('tile', (200, 30, 30))
        with self.making() as made:
            spec3, pins3 = self.build()
            changed = self.made
        self.assertEqual((made['geometry'], made['mips'] > 0), ([], True))
        self.assertEqual(changed, sf.built_offline(spec3, pins3, self.root / 'cold-2'))
        self.assertEqual(changed['meshes'], warm['meshes'])
        # (the kiosk's slot binds the tile as it is now; the wall's face, of the sand, as it was)
        self.assertEqual(sorted(k for k in warm['bindings'] if changed['bindings'][k] != warm['bindings'][k]), ['Kiosk_copy1'])
        self.assertNotEqual(changed['mips'], warm['mips'])
        self.assertEqual({k: v for k, v in changed['mips'].items() if 'tile' not in k},
                         {k: v for k, v in warm['mips'].items() if 'tile' not in k})
        # (the kiosk's file imported again: its geometry alone made again)
        self.model_file('kiosk', (1.0, 2.0, 1.0))
        self.document['added'][0]['generated']['model']['revision'] = 3
        with self.making() as made:
            self.build()
        self.assertEqual((made['geometry'], made['mips']), (['kiosk'], 0))

    def making(self):
        """A context counting what is made rather than read from the cache: the models' geometry (by id) and the
        textures' mips encoded."""
        import contextlib
        import asset_model
        import material_make
        made = dict(geometry=[], mips=0)
        geometry, encode = asset_model.geometry, material_make.encode

        def counted_geometry(record, data, limits=None):
            made['geometry'].append(record['id'])
            return geometry(record, data, limits)

        def counted_encode(*args, **kwargs):
            made['mips'] += 1
            return encode(*args, **kwargs)

        @contextlib.contextmanager
        def context():
            with mock.patch.object(asset_model, 'geometry', counted_geometry), mock.patch.object(material_make, 'encode', counted_encode):
                yield made
        return context()

if __name__ == '__main__':
    unittest.main()
