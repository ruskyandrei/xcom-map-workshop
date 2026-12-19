"""A model that breaks, as the user's assets keep it (asset_breaks.py; the asset library plan, 32.3; stage B1): the
record's `breaks` checked with the remedy, a record written before read, digested and kept byte for byte, the rules
one asset's reference to another keeps at a save (its wreck may not break, a model that is a wreck may not, a wreck of
a later revision, a wreck the library lacks said and let through), a delete of a wreck naming who uses it, a reimport
keeping the break, a build's capture following the reference to the wreck, and the build stale when the wreck or the
presets change."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_breaks  # noqa: E402
import asset_pins  # noqa: E402
import asset_store  # noqa: E402
import break_presets  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402


def doc(*assets):
    return dict(added=[dict(actor='TheWorld.PersistentLevel.M_%d' % k, generated=dict(kind='model', version=1,
                                                                                      model=dict(asset=a, revision=1)))
                       for k, a in enumerate(assets)])


class Records(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='breaks-'))
        self.store = AssetStore(self.root / 'assets')
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.store.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Wreck', asset_id='wreck', file_name='w.glb')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def record(self, aid='crate', **breaks):
        r = self.store.load('model', aid)
        if breaks:
            r['breaks'] = breaks
        return r

    def save(self, aid='crate', **breaks):
        r = self.record(aid, **breaks)
        return self.store.save('model', aid, r, expected=r['revision'])

    def test_a_full_break_is_taken_and_each_wrong_one_refused_saying_what_to_do(self):
        good = dict(hitPoints=90, wreck=dict(asset='wreck', revision=1),
                    wreckOffset=dict(move=[12.5, 0, -4], turn=-30, size=0.8), effect='sparks', blast='car', burnsFirst=False)
        asset_store.validate('model', self.record(**good), 'crate')
        asset_store.validate('model', self.record(hitPoints=1), 'crate')
        asset_store.validate('model', self.record(hitPoints=1, bakedShadow='none'), 'crate')
        asset_store.validate('model', self.record(hitPoints=1, bakedShadow='kept'), 'crate')
        for wrong, words in ((dict(hitPoints=None), 'hit points'), (dict(hitPoints=0), 'hit points'), (dict(hitPoints=2 ** 31), 'hit points'),
                             (dict(hitPoints=True), 'hit points'), (dict(hitPoints=5, colour='red'), "doesn't know"),
                             (dict(hitPoints=5, wreck='wreck'), 'not a model of the library'),
                             (dict(hitPoints=5, wreck=dict(asset='crate', revision=1)), 'its own wreck'),
                             (dict(hitPoints=5, wreckOffset=dict(turn=10)), 'no wreck'),
                             (dict(good, wreckOffset=dict(size=0)), 'size'),
                             (dict(good, wreckOffset=dict(turn=400)), 'turn'),
                             (dict(good, wreckOffset=dict(move=[1, 2])), 'move'),
                             (dict(good, wreckOffset=dict(spin=1)), 'wreck offset'),
                             (dict(hitPoints=5, effect='Dust!'), "preset's name"),
                             (dict(hitPoints=5, burnsFirst=True), 'no blast'),
                             (dict(good, burnsFirst='yes'), 'true or false'),
                             (dict(hitPoints=5, bakedShadow='faint'), 'bakedShadow')):
            with self.subTest(wrong=wrong), self.assertRaises(ProjectError) as refused:
                asset_store.validate('model', self.record(**wrong), 'crate')
            self.assertIn(words, refused.exception.message)
        # (its own wreck is said with the remedy)
        with self.assertRaises(ProjectError) as refused:
            asset_store.validate('model', self.record(hitPoints=5, wreck=dict(asset='crate', revision=1)), 'crate')
        self.assertIn('Name another model as its wreck, or leave nothing', refused.exception.message)

    def test_a_record_written_before_is_read_digested_and_kept_as_it_was(self):
        path = self.store.record_path('model', 'crate')
        before = path.read_bytes()
        record = self.store.load('model', 'crate')
        digest = asset_store.content_digest('model', record, {n: e['sha256'] for n, e in record['files'].items()})
        self.assertNotIn('breaks', record)
        self.store.list()
        self.store.capture('model', 'crate')
        self.assertEqual(path.read_bytes(), before)
        # (a break is the model's content: its digest changes with it, and back without it)
        r = self.record(hitPoints=90)
        self.assertNotEqual(asset_store.content_digest('model', r, {n: e['sha256'] for n, e in r['files'].items()}), digest)
        self.assertNotIn('breaks', [k for row in self.store.list('model') for k in row if row['id'] == 'crate'])

    def test_a_wreck_may_not_break_and_a_model_that_is_one_may_not_either(self):
        self.save('wreck', hitPoints=5)
        with self.assertRaises(ProjectError) as refused:
            self.save(hitPoints=90, wreck=dict(asset='wreck', revision=2))
        self.assertEqual(refused.exception.extra['code'], 'wreck-breaks')
        self.assertIn('set wreck to stay whole first', refused.exception.message)
        r = self.store.load('model', 'wreck')
        r.pop('breaks')
        self.store.save('model', 'wreck', r, expected=r['revision'])
        answer = self.save(hitPoints=90, wreck=dict(asset='wreck', revision=3))
        self.assertNotIn('notes', answer)
        self.assertEqual([r.get('breaks') for r in self.store.list('model') if r['id'] == 'crate'],
                         [dict(hitPoints=90, wreck='wreck')])
        with self.assertRaises(ProjectError) as refused:
            self.save('wreck', hitPoints=5)
        self.assertEqual((refused.exception.extra['code'], refused.exception.extra['users']), ('wreck-breaks', ['crate']))
        self.assertIn('Name another wreck for it first', refused.exception.message)
        # (a revision of the wreck later than the library holds is refused; an earlier one is the Build's to take)
        with self.assertRaises(ProjectError) as refused:
            self.save(hitPoints=90, wreck=dict(asset='wreck', revision=9))
        self.assertEqual(refused.exception.extra['code'], 'wreck-revision')

    def test_a_wreck_the_library_lacks_is_said_and_let_through(self):
        answer = self.save(hitPoints=90, wreck=dict(asset='gone', revision=1))
        self.assertEqual([n['code'] for n in answer['notes']], ['wreck-missing'])
        self.assertIn('leaves nothing', answer['notes'][0]['words'])

    def test_deleting_a_wreck_names_the_models_it_serves_and_a_restore_brings_it_back(self):
        self.save(hitPoints=90, wreck=dict(asset='wreck', revision=1))
        answer = self.store.delete('model', 'wreck')
        self.assertEqual(answer['wreckOf'], [dict(id='crate', name='Crate')])
        self.assertIn('crate', answer['notes'][0]['words'])
        self.assertEqual(self.store.restore('model', answer['entry'])['id'], 'wreck')
        self.assertNotIn('wreckOf', self.store.delete('model', 'crate'))

    def test_a_reimport_keeps_the_break(self):
        self.save(hitPoints=70, wreck=dict(asset='wreck', revision=1), blast='car')
        r = self.store.load('model', 'crate')
        self.store.reimport('crate', sf.box_model(size=(3.0, 1.0, 1.0)), r['revision'], file_name='crate2.glb')
        self.assertEqual(self.store.load('model', 'crate')['breaks'],
                         dict(hitPoints=70, wreck=dict(asset='wreck', revision=1), blast='car'))

    def test_a_change_of_several_judges_the_wreck_among_its_own(self):
        # (a bundle's import, commit_many: a model and its wreck written together; a wreck that breaks refused)
        crate = self.record(hitPoints=90, wreck=dict(asset='wreck', revision=1))
        wreck = self.record('wreck')
        files = {aid: self.store.capture('model', aid)[1] for aid in ('crate', 'wreck')}
        items = [dict(kind='model', id='crate', record=crate, files=files['crate'], expected=crate['revision']),
                 dict(kind='model', id='wreck', record=dict(wreck, breaks=dict(hitPoints=3)), files=files['wreck'],
                      expected=wreck['revision'])]
        with self.assertRaises(ProjectError) as refused:
            self.store.commit_many(items)
        self.assertEqual(refused.exception.extra['code'], 'wreck-breaks')
        items[1]['record'] = wreck
        self.store.commit_many(items)
        self.assertEqual(asset_breaks.wreck_of(self.store.load('model', 'crate')), 'wreck')

    def test_the_page_records_carry_the_break_and_its_words(self):
        import asset_page
        self.save(hitPoints=90, wreck=dict(asset='wreck', revision=1), blast='car')
        got = asset_page.model(self.store, self.root / 'cache', 'crate')
        self.assertEqual(got['breaks']['hitPoints'], 90)
        self.assertIn('radius 165', ' '.join(got['breaksWords']))
        self.save(hitPoints=90, wreck=dict(asset='wreck', revision=1), effect='dust')
        with mock.patch.dict(break_presets.OFFERED, {('effect', 'dust'): ('built', '')}):
            words = ' '.join(asset_page.model(self.store, self.root / 'cache', 'crate')['breaksWords'])
        self.assertNotIn('until then', words)
        self.assertNotIn('Dust', words)
        rows = {r['id']: r for r in asset_page.listing(self.store, self.root / 'cache')['models']}
        self.assertEqual(rows['crate']['breaks']['wreck'], dict(asset='wreck', revision=1))
        self.assertNotIn('breaks', rows['wreck'])
        self.assertNotIn('breaks', asset_page.model(self.store, self.root / 'cache', 'wreck'))

    def test_the_words_say_how_it_breaks_what_it_leaves_and_what_each_preset_does(self):
        whole = asset_breaks.describe(self.store.load('model', 'crate'))
        self.assertEqual(whole, ['It stays whole in battle: it has no hit points.'])
        said = asset_breaks.describe(self.record(hitPoints=90, wreck=dict(asset='wreck', revision=1), effect='dust',
                                                 blast='car'), {'wreck': 'Wreck'})
        text = ' '.join(said)
        self.assertIn('90 hit points', text)
        self.assertIn('leaves its wreck wreck ("Wreck")', text)
        # (dust is shown by its label, Rubble, offered since EXP-198: nothing said of a game run)
        self.assertIn('Rubble: chunks of rubble', text)
        self.assertNotIn('until then', text)
        # (a preset a game run has not shown says it waits: every one is offered since stage B3, so one is taken back)
        with mock.patch.dict(break_presets.OFFERED, {('effect', 'sparks'): ('built', '')}):
            sparks = ' '.join(asset_breaks.describe(self.record(hitPoints=90, effect='sparks')))
        self.assertIn('until then', sparks)
        self.assertNotIn('until then', ' '.join(asset_breaks.describe(self.record(hitPoints=90, effect='sparks'))))
        # (the small blast's true reach: half a tile past the model's farthest side, F-729)
        small = ' '.join(asset_breaks.describe(self.record(hitPoints=90, blast='small')))
        self.assertIn('48 units (0.5 tiles) past its farthest side', small)
        self.assertIn('radius 165 (1.7 tiles)', text)
        self.assertIn('burns a turn first', text)
        self.assertIn('away from where the squad starts', text)
        # (the editor's own words say what the Build makes: a preset it does not offer is not named in them, nor a
        # blast's burning and reach when the blast is one it does not offer; mapmaker asset show's words, above, say it)
        table = {('effect', 'dust'): ('built', ''), ('blast', 'large'): ('built', ''), ('blast', 'car'): ('played', '')}
        with mock.patch.dict(break_presets.OFFERED, table):
            page = ' '.join(asset_breaks.describe(self.record(hitPoints=90, effect='dust', blast='large'), page=True))
            offered = ' '.join(asset_breaks.describe(self.record(hitPoints=90, blast='car'), page=True))
        self.assertNotIn('dust', page.lower())
        self.assertNotIn('until then', page)
        self.assertNotIn('burns', page)
        self.assertNotIn('away from where the squad starts', page)
        self.assertIn('radius 165', offered)
        # (its baked shadow: kept unsaid, as the game's props' (F-710); none said, stage B2)
        self.assertNotIn('baked shadow', text)
        self.assertEqual(asset_breaks.baked_shadow(self.record(hitPoints=90)), 'kept')
        none = self.record(hitPoints=90, bakedShadow='none')
        self.assertEqual(asset_breaks.baked_shadow(none), 'none')
        self.assertIn('It casts no baked shadow', asset_breaks.describe(none)[-1])
        self.assertEqual(asset_breaks.hit_points(self.record(hitPoints=90), None), (90, False))
        self.assertEqual(asset_breaks.hit_points(self.record(hitPoints=90), 'indestructible'), (90, True))
        self.assertEqual(asset_breaks.hit_points(self.record(hitPoints=90), 12), (12, False))


class Capture(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='breaks-pins-'))
        self.store = AssetStore(self.root / 'assets')
        self.store.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.store.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Wreck', asset_id='wreck', file_name='w.glb')
        self.store.import_model(sf.box_model(size=(2.0, 1.0, 1.0)), name='Lamp', asset_id='lamp', file_name='l.glb')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def breaks(self, aid, **b):
        r = self.store.load('model', aid)
        r['breaks'] = b
        self.store.save('model', aid, r, expected=r['revision'])

    def test_a_plain_capture_is_as_it_was(self):
        pins = asset_pins.capture(self.store, doc('crate'), self.root / 'pins')
        table = json.loads((self.root / 'pins' / asset_pins.PINS).read_text(encoding='utf-8'))
        self.assertEqual(sorted(table), ['rows', 'schema', 'version'])
        self.assertEqual([sorted(r) for r in table['rows']], [['digest', 'files', 'id', 'kind', 'named', 'revision', 'state']])
        self.assertEqual(sorted(pins.table()['tools']), ['assetModel'])

    def test_the_capture_follows_the_wreck_once_and_says_whose_it_is(self):
        self.breaks('crate', hitPoints=90, wreck=dict(asset='wreck', revision=1))
        self.breaks('lamp', hitPoints=20, wreck=dict(asset='wreck', revision=1))
        pins = asset_pins.capture(self.store, doc('crate', 'lamp', 'crate'), self.root / 'pins')
        rows = {r['id']: r for r in pins.rows}
        self.assertEqual(sorted(rows), ['crate', 'lamp', 'wreck'])
        self.assertEqual((rows['wreck']['named'], rows['wreck']['wreckOf']), ([], ['crate', 'lamp']))
        self.assertEqual(pins.model('wreck')['record']['id'], 'wreck')
        self.assertEqual(pins.table()['tools']['breakPresets'], break_presets.VERSION)
        # (the wreck's change makes the build stale, named; so does another table of presets)
        table = pins.table()
        self.assertEqual(asset_pins.changes(table, self.store), [])
        r = self.store.load('model', 'wreck')
        r['pivot'] = [0, 0, 8]
        self.store.save('model', 'wreck', r, expected=r['revision'])
        self.assertEqual([c['id'] for c in asset_pins.changes(table, self.store)], ['wreck'])
        stale = copy.deepcopy(pins.table())
        stale['tools']['breakPresets'] = break_presets.VERSION - 1
        self.assertEqual([c['id'] for c in asset_pins.changes(stale, self.store)], ['break-presets', 'wreck'])
        # (a wreck the library lacks is a row of its state, the model's still captured)
        self.store.delete('model', 'wreck')
        pins = asset_pins.capture(self.store, doc('crate'), self.root / 'pins2')
        self.assertEqual({r['id']: r['state'] for r in pins.rows}, dict(crate='ok', wreck='missing'))


class WreckTiles(unittest.TestCase):
    """What is left after a break, forecast (model_tiles.of_wreck through asset_page.tiles' wreck): a low wreck's top
    is a floor units stand on (F-715, KB-122), its sides give the tiles beside it low cover."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='breaks-tiles-'))
        self.store = AssetStore(self.root / 'assets')
        # (a block of 3 by 3 metres, 4 high: 192 by 192 units, 256 up; its wreck a slab of the same, 0.9 high: 58 up)
        self.store.import_model(sf.box_model(size=(3.0, 4.0, 3.0)), name='Block', asset_id='block', file_name='b.glb')
        self.store.import_model(sf.box_model(size=(3.0, 0.9, 3.0)), name='Slab', asset_id='slab', file_name='s.glb')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_a_low_wreck_is_a_floor_with_low_cover_beside_it(self):
        import asset_page
        cache = self.root / 'cache'
        whole = asset_page.tiles(self.store, cache, 'block')
        self.assertEqual(asset_page.tiles(self.store, cache, 'block', wreck=True)['words'],
                         'it stays whole in battle: nothing is left of it to stand')
        r = self.store.load('model', 'block')
        r['breaks'] = dict(hitPoints=40)
        self.store.save('model', 'block', r, expected=r['revision'])
        self.assertIn('leaves nothing', asset_page.tiles(self.store, cache, 'block', wreck=True)['words'])
        r = self.store.load('model', 'block')
        r['breaks'] = dict(hitPoints=40, wreck=dict(asset='slab', revision=1))
        self.store.save('model', 'block', r, expected=r['revision'])
        got = asset_page.tiles(self.store, cache, 'block', wreck=True)
        self.assertEqual(got['wreck'], 'slab')
        self.assertTrue(got['words'].startswith('its wreck '))
        on = [row for row in got['rows'] if row.get('onModel')]
        self.assertTrue(on, got['rows'])
        self.assertTrue(all(row['floor'] and 'low' not in (row.get('cover') or {}).values() for row in on))
        beside = [row for row in got['rows'] if not row.get('onModel') and 'low' in (row.get('cover') or {}).values()]
        self.assertTrue(beside)
        self.assertNotIn('high', got['covers'])
        self.assertIn('high', whole['covers'])
        # (its offset moves it: a quarter turn of a square slab about its pivot covers the same tiles)
        r = self.store.load('model', 'block')
        r['breaks']['wreckOffset'] = dict(turn=90)
        self.store.save('model', 'block', r, expected=r['revision'])
        turned = asset_page.tiles(self.store, cache, 'block', wreck=True)
        self.assertEqual(sorted(tuple(x['tile']) for x in turned['rows']), sorted(tuple(x['tile']) for x in got['rows']))


class BroughtEffects(unittest.TestCase):
    def test_the_measured_table_counts_what_was_brought_once_with_the_first_asset_that_plays_it(self):
        import model_weight
        walls = [dict(kind='model', asset='b-crate', breaks=dict(plays=['FX.Car', 'Snd.Car'])),
                 dict(kind='model', asset='a-crate', breaks=dict(plays=['Snd.Car'])),
                 dict(kind='model', asset='plain')]
        fixture = dict(nativeCopies=dict(generatedWalls=walls))
        brought = [dict(path='FX.Car', names=['FX.Car', 'FX.Car.Emitter_0']), dict(path='Snd.Car', names=['Snd.Car']),
                   dict(path='Snd.Old', already=True)]
        rows = model_weight.effect_rows(fixture, brought)
        self.assertEqual([(r['asset'], r['name']) for r in rows],
                         [('b-crate', 'FX.Car'), ('b-crate', 'FX.Car.Emitter_0'), ('a-crate', 'Snd.Car')])
        self.assertEqual(model_weight.effect_rows(fixture, None), [])


class Bundles(unittest.TestCase):
    """A breaking model passed on with its wreck (asset_bundles, asset_exchange): exported together, judged beside each
    other in a second library, the reference pointed at where the wreck ends up (added, the same, reused or kept as a
    new id), and a wreck left out named."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='breaks-bundles-'))
        self.a = AssetStore(self.root / 'a')
        self.b = AssetStore(self.root / 'b')
        self.a.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        self.a.import_model(sf.box_model(size=(1.0, 1.0, 0.5)), name='Wreck', asset_id='wreck', file_name='w.glb')
        r = self.a.load('model', 'crate')
        r['breaks'] = dict(hitPoints=90, wreck=dict(asset='wreck', revision=1), blast='car')
        self.a.save('model', 'crate', r, expected=r['revision'])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def taken(self, store, choices=None):
        import asset_bundles
        import asset_exchange
        data, manifest = asset_bundles.of_model(self.a, 'crate')
        path = self.root / ('bundle-%d.zip' % len(list(self.root.glob('bundle-*.zip'))))
        path.write_bytes(data)
        checked = asset_bundles.read(path)
        judged = asset_exchange.plan(checked, store)
        seen = {r['key']: dict(state=r['state'], revision=(r.get('here') or {}).get('revision')) for r in judged['models']}
        items, _, outcome, _ = asset_exchange.resolve(checked, judged, store, None, choices or {}, seen)
        if items:
            store.commit_many(items)
        return manifest, judged, outcome

    def test_a_breaking_model_goes_with_its_wreck_and_lands_pointing_at_it(self):
        manifest, judged, outcome = self.taken(self.b)
        self.assertEqual([c['id'] for c in manifest['contents']], ['wreck', 'crate'])
        self.assertEqual({r['id']: (r['state'], r.get('wreck')) for r in judged['models']},
                         dict(wreck=('add', None), crate=('add', 'wreck')))
        self.assertEqual(self.b.load('model', 'crate')['breaks']['wreck'], dict(asset='wreck', revision=1))
        self.assertEqual([o['id'] for o in outcome], ['wreck', 'crate'])
        # (again: both the same, nothing written)
        _, judged, _ = self.taken(self.b)
        self.assertEqual({r['id']: r['state'] for r in judged['models']}, dict(wreck='same', crate='same'))

    def test_a_wreck_kept_as_a_new_id_takes_the_reference_with_it(self):
        self.b.import_model(sf.box_model(size=(2.0, 2.0, 2.0)), name='Other', asset_id='wreck', file_name='o.glb')
        _, judged, _ = self.taken(self.b, {'model/wreck': 'keep'})
        rows = {r['id']: r for r in judged['models']}
        self.assertEqual((rows['wreck']['state'], rows['wreck']['keepAs'], rows['crate']['state']),
                         ('conflict', 'wreck-2', 'add'))
        self.assertEqual(self.b.load('model', 'crate')['breaks']['wreck'], dict(asset='wreck-2', revision=1))
        self.assertEqual(self.b.load('model', 'wreck')['name'], 'Other')
        # (the same content again: both the same now, the crate's wreck read as the content of wreck-2)
        _, judged, _ = self.taken(self.b)
        self.assertEqual({r['id']: r['state'] for r in judged['models']}, dict(wreck='reuse', crate='same'))

    def test_the_same_model_with_another_wreck_is_another_model(self):
        # (library b has the crate with the same content and a wreck of the same id that is something else)
        self.b.import_model(sf.box_model(size=(3.0, 1.0, 1.0)), name='Wreck', asset_id='wreck', file_name='w.glb')
        self.b.import_model(sf.box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        r = self.b.load('model', 'crate')
        r['breaks'] = dict(hitPoints=90, wreck=dict(asset='wreck', revision=1), blast='car')
        self.b.save('model', 'crate', r, expected=r['revision'])
        _, judged, _ = self.taken(self.b, {'model/wreck': 'keep', 'model/crate': 'keep'})
        self.assertEqual({r['id']: r['state'] for r in judged['models']}, dict(wreck='conflict', crate='conflict'))
        self.assertEqual(self.b.load('model', 'crate-2')['breaks']['wreck'], dict(asset='wreck-2', revision=1))

    def test_a_wreck_the_library_cant_give_is_named_and_the_model_goes(self):
        import asset_bundles
        import asset_exchange
        self.a.delete('model', 'wreck')
        data, manifest = asset_bundles.of_model(self.a, 'crate')
        self.assertEqual([c['id'] for c in manifest['contents']], ['crate'])
        self.assertEqual([(m['id'], m['wreckOf']) for m in manifest['missing']], [('wreck', 'crate')])
        path = self.root / 'gone.zip'
        path.write_bytes(data)
        judged = asset_exchange.plan(asset_bundles.read(path), self.b)
        self.assertEqual([m['id'] for m in judged['missing']], ['wreck'])
        self.assertIn('leaves nothing', judged['missing'][0]['words'])


if __name__ == '__main__':
    unittest.main()
