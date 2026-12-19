"""What the asset view's Breaking fold asks of the server (asset_break_page.py; the asset library plan, 32.1; stage B2):
the wrecks a model may take, each refusal the store would make said with its remedy before any save; the presets with
only those break_presets.OFFERED offers pickable, a preset switched on there pickable with nothing else changed; a
draft's breaks checked as a save checks them, its wreck's tiles where it stands by the draft's offset; the routes; the
save of a break whole or taken away (asset_writes.merged_record); and the rules held alike with the page
(break_cases.json, asset_breaks_rules_test.mjs)."""
import json
import math
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import asset_break_page  # noqa: E402
import asset_breaks  # noqa: E402
import asset_writes  # noqa: E402
import break_presets  # noqa: E402
import model_wrecks  # noqa: E402
import shared_fixtures as sf  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402

CASES = json.loads((HERE / 'break_cases.json').read_text(encoding='utf-8'))


class SharedRules(unittest.TestCase):
    """The rules on both sides, on one set of cases."""

    def test_the_hit_points_the_page_takes_are_the_ones_the_store_takes(self):
        for text, want in CASES['hitPoints']:
            with self.subTest(text=text):
                if want is not None:
                    asset_breaks.check(dict(id='m', breaks=dict(hitPoints=want)))
                    continue
                try:
                    value = float(text)
                except ValueError:
                    continue            # (no number at all: nothing to send)
                value = int(value) if value.is_integer() else value
                with self.assertRaises(ProjectError):
                    asset_breaks.check(dict(id='m', breaks=dict(hitPoints=value)))

    def test_a_wrecks_point_under_its_offset_is_where_the_build_puts_it(self):
        import numpy as np
        for c in CASES['offsets']:
            with self.subTest(offset=c['offset']):
                offset = model_wrecks.offset_of(dict(wreckOffset=c['offset']))
                geo = dict(positions=np.array([c['point']], float), normals=np.array([[0.0, 0.0, 1.0]]), box=[0.0] * 6, helpers=[])
                got = model_wrecks.placed(geo, offset, dict(collision=dict(mode='none')))['positions'][0]
                for a, b in zip(got, c['expected']):
                    self.assertTrue(math.isclose(a, b, abs_tol=1e-9), (list(got), c['expected']))


    def test_the_presets_listed_follow_the_table_alone(self):
        # (the shared cases: with only `played` switched on in break_presets.OFFERED, the rows' offered ones are what the
        # page lists; asset_breaks_rules_test.mjs reads the same cases through presetLists)
        for c in CASES['presets']:
            with self.subTest(case=c):
                table = {(c['kind'], name): ('played' if name in c['played'] else 'built', '') for name in c['names']}
                with mock.patch.dict(break_presets.OFFERED, table), mock.patch.object(break_presets, 'TRYING', set()):
                    rows = asset_break_page.preset_rows(c['kind'])
                self.assertEqual([r['name'] for r in rows], c['names'])
                self.assertEqual([r['name'] for r in rows if r['offered']], c['listed'])
                chosen = next((r for r in rows if r['name'] == c['chosen']), None)
                self.assertEqual(c['leftOut'], c['chosen'] if chosen is not None and not chosen['offered'] else None)


class Choices(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='break-page-'))
        self.store = AssetStore(self.root / 'assets')
        for aid, size in (('crate', (2.0, 1.0, 2.0)), ('slab', (2.0, 0.4, 2.0)), ('barrel', (1.0, 1.0, 1.0))):
            self.store.import_model(sf.box_model(size=size), name=aid.capitalize(), asset_id=aid, file_name=f'{aid}.glb')
        r = self.store.load('model', 'barrel')
        r['breaks'] = dict(hitPoints=30, blast='car')
        self.store.save('model', 'barrel', r, expected=r['revision'])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_the_wrecks_it_may_take_and_why_not_the_others(self):
        got = asset_break_page.choices(self.store, 'crate')
        self.assertIsNone(got['refusal'])
        w = got['wrecks']
        self.assertEqual(w['slab'], dict(ok=True))
        self.assertEqual((w['crate']['ok'], w['crate']['code'], w['crate']['short']), (False, 'wreck-self', 'this model'))
        self.assertEqual((w['barrel']['code'], w['barrel']['short']), ('wreck-breaks', 'breaks itself'))
        self.assertIn('set barrel to stay whole first', w['barrel']['words'])          # (the store's own remedy)
        self.assertEqual(got['hitPoints'], dict(default=asset_breaks.DEFAULT_HIT_POINTS, most=2147483647))
        self.assertEqual(set(got['shadows']), {'kept', 'none'})

    def test_a_model_that_is_anothers_wreck_is_told_before_it_is_set_to_break(self):
        r = self.store.load('model', 'crate')
        r['breaks'] = dict(hitPoints=90, wreck=dict(asset='slab', revision=1))
        self.store.save('model', 'crate', r, expected=r['revision'])
        got = asset_break_page.choices(self.store, 'slab')
        self.assertEqual((got['refusal']['code'], got['refusal']['users']), ('wreck-breaks', ['crate']))
        self.assertIn('Name another wreck for it first', got['refusal']['words'])
        # (and the draft that would make it break says the same, as the save would)
        d = asset_break_page.draft(self.store, self.root / 'cache', 'slab', dict(breaks=dict(hitPoints=5)))
        self.assertEqual((d['ok'], d['problem']['code']), (False, 'wreck-breaks'))

    def test_only_the_offered_presets_are_pickable_and_switching_one_on_is_all_it_takes(self):
        got = asset_break_page.choices(self.store, 'crate')
        for kind, rows in (('effect', got['effects']), ('blast', got['blasts'])):
            self.assertEqual([r['name'] for r in rows], break_presets.names(kind))
            for r in rows:
                self.assertEqual(r['offered'], break_presets.offered(kind, r['name']), r['name'])
                # (nothing in a row tells why one is not offered: the page lists only the offered ones)
                self.assertFalse({'status', 'statusWords'} & set(r), r['name'])
        car = next(r for r in got['blasts'] if r['name'] == 'car')
        # (its reach from this model's middle, as the compile's warning gives it)
        self.assertEqual((car['radius'], car['damage'], car['reach'], car['burns']),
                         (165.0, 6.0, round(break_presets.reach('car', got['footprint'])[0], 1), True))
        self.assertEqual([b['offset'] for b in car['blasts']], [[-120.0, 0.0, 0.0], [120.0, 0.0, 0.0]])
        self.assertEqual(car['system'], 'FX_Vehicle_Destruction.P_Car_Explosion')
        self.assertTrue(car['burnPlays'] and all(p in got['bring'] for p in car['plays'] + car['burnPlays']))
        self.assertGreater(car['disk'], 0)
        metal = next(r for r in got['effects'] if r['name'] == 'metal')
        self.assertEqual(metal['systems'], ['FX_Destructible_Templates.Metal'])
        with mock.patch.dict(break_presets.OFFERED, {('effect', 'metal'): ('played', 'a game run')}):
            switched = asset_break_page.choices(self.store, 'crate')
        self.assertTrue(next(r for r in switched['effects'] if r['name'] == 'metal')['offered'])
        # (the preset rows alone are the model's but for where a blast stands on it, its reach and its words)
        plain = {r['name']: r for r in asset_break_page.presets()['blasts']}
        for r in got['blasts']:
            self.assertEqual({k: v for k, v in r.items() if k not in ('blasts', 'radius', 'reach', 'words', 'beyond', 'onModel')},
                             {k: v for k, v in plain[r['name']].items() if k not in ('blasts', 'radius', 'reach', 'words')})
        # (what EXP-198 and EXP-201 played is offered, each by its label and words: dust is shown as Rubble)
        self.assertEqual([(r['name'], r['label']) for r in got['effects'] if r['offered']],
                         [('dust', 'Rubble'), ('metal', 'Metal'), ('splinters', 'Splinters'), ('glass', 'Glass'),
                          ('sparks', 'Sparks'), ('fire', 'Fire')])
        self.assertEqual([r['name'] for r in got['blasts'] if r['offered']], ['small', 'car', 'large'])
        dust = next(r for r in got['effects'] if r['name'] == 'dust')
        self.assertEqual(dust['words'], break_presets.words('effect', 'dust'))
        self.assertIn('chunks of rubble', dust['words'])

    def test_a_models_blasts_are_the_builds_on_it_at_each_scale(self):
        # (stage B3, F-729: the small blast counted from the model's sides, from the compiler's own rule over the same
        # geometry: its collision box's middle, 48 past its larger half; the rows the page draws the ring from)
        import asset_model
        import asset_page
        import model_breaks
        cache = self.root / 'cache'
        record = self.store.load('model', 'crate')
        geo, _ = asset_model.cached(cache, asset_page._digest_of(record), record,
                                    self.store.read_file('model', 'crate', 'model.glb', record))

        def build(scale):
            f = model_breaks.footprint(geo, scale, record['collision']['mode'], record['collision'].get('cell'))
            return f, break_presets.placed_blasts('small', f)
        got = asset_break_page.choices(self.store, 'crate', cache)
        f, [(radius, damage, middle)] = build([1.0, 1.0, 1.0])
        self.assertEqual(got['footprint'], f)
        small = next(r for r in got['blasts'] if r['name'] == 'small')
        self.assertTrue(small['onModel'])
        self.assertEqual((small['radius'], small['blasts']), (radius, [dict(radius=radius, damage=damage, offset=list(middle))]))
        self.assertAlmostEqual(radius, 48 + max(f[1] - f[0], f[3] - f[2]) / 2, places=1)
        self.assertEqual(small['words'], break_presets.words('blast', 'small', f))
        self.assertEqual(small['beyond'], list(break_presets.beyond('small', f)))
        # (the car's own blasts, wherever the model's box is; its reach past the sides said)
        car = next(r for r in got['blasts'] if r['name'] == 'car')
        self.assertEqual([b['offset'] for b in car['blasts']], [[-120.0, 0.0, 0.0], [120.0, 0.0, 0.0]])
        self.assertIn('units beyond its sides', car['words'])
        # (a placement's, at its signed scale: twice the size, and mirrored, the middle mirrored too)
        for scale in ([2.0, 2.0, 2.0], [-1.0, 1.0, 1.0], [-2.0, 1.5, 1.0]):
            with self.subTest(scale=scale):
                status, at = asset_break_page.answer('GET', ['models', 'crate', 'reach.json'], self.store, cache, None,
                                                     {'scale': [','.join('%g' % v for v in scale)]})
                f, [(radius, damage, middle)] = build(scale)
                self.assertEqual((status, at['scale'], at['footprint']), (200, scale, f))
                small = next(r for r in at['blasts'] if r['name'] == 'small')
                self.assertEqual((small['radius'], small['blasts'][0]['offset']), (radius, list(middle)))
        twice = asset_break_page.reach(self.store, cache, 'crate', {'scale': ['2,2,2']})
        once = asset_break_page.reach(self.store, cache, 'crate', {})
        grow = [next(r for r in a['blasts'] if r['name'] == 'small')['radius'] for a in (once, twice)]
        self.assertAlmostEqual(grow[1] - 48, 2 * (grow[0] - 48), delta=0.2)
        # (a draft's collision: its blasts on that, before a save; a wrong scale or mode refused)
        d = asset_break_page.draft(self.store, cache, 'crate', dict(breaks=dict(hitPoints=5, blast='small'),
                                                                    collision=dict(mode='boxes', cell=24)))
        boxes = model_breaks.footprint(geo, [1.0, 1.0, 1.0], 'boxes', 24)
        self.assertEqual(d['footprint'], boxes)
        self.assertEqual(next(r for r in d['blasts'] if r['name'] == 'small')['radius'],
                         break_presets.placed_blasts('small', boxes)[0][0])
        self.assertNotIn('blasts', asset_break_page.draft(self.store, cache, 'crate', dict(breaks=dict(hitPoints=5))))
        for query in ({'scale': ['0,1,1']}, {'scale': ['x']}, {'mode': ['jelly']}):
            with self.subTest(query=query), self.assertRaises(ProjectError):
                asset_break_page.reach(self.store, cache, 'crate', query)
        # (a preset row of presets.json: the small blast's on a model one tile across, as before)
        self.assertEqual(next(r for r in asset_break_page.presets()['blasts'] if r['name'] == 'small')['radius'], 96.0)
        self.assertNotIn('onModel', asset_break_page.presets()['blasts'][0])

    def test_a_material_is_never_a_wreck(self):
        # (a library that also holds materials made from pictures, stage L4a: the choices list its models only, and a
        # draft naming a material's id as its wreck meets what the store says of it, a wreck the library lacks)
        sf.save_material(self.store, 'soot', name='Soot')
        got = asset_break_page.choices(self.store, 'crate')
        self.assertNotIn('soot', got['wrecks'])
        self.assertEqual(set(got['wrecks']), {'crate', 'slab', 'barrel'})
        d = asset_break_page.draft(self.store, self.root / 'cache', 'crate', dict(breaks=dict(hitPoints=5, wreck=dict(asset='soot', revision=1))))
        _, notes = asset_breaks.wreck_refusal(self.store, 'crate', dict(id='crate', breaks=dict(hitPoints=5, wreck=dict(asset='soot', revision=1))))
        self.assertEqual([n['code'] for n in d['notes']], [n['code'] for n in notes])
        self.assertEqual([n['code'] for n in notes], ['wreck-missing'])

    def test_the_words_name_only_what_the_build_makes(self):
        # (a preset this editor does not offer is named only in its own row of the Breaking section)
        with mock.patch.dict(break_presets.OFFERED, {('effect', 'dust'): ('built', ''), ('blast', 'car'): ('played', '')}):
            d = asset_break_page.draft(self.store, self.root / 'cache', 'crate', dict(breaks=dict(hitPoints=5, effect='dust', blast='car')))
        self.assertTrue(d['ok'])
        self.assertNotIn('dust', ' '.join(d['words']).lower())
        self.assertIn('radius 165', ' '.join(d['words']))

    def test_a_draft_is_checked_as_a_save_would_check_it(self):
        cache = self.root / 'cache'
        good = dict(hitPoints=40, wreck=dict(asset='slab', revision=1), blast='car', bakedShadow='none')
        d = asset_break_page.draft(self.store, cache, 'crate', dict(breaks=good))
        self.assertTrue(d['ok'])
        self.assertEqual(d['wreck'], dict(id='slab', name='Slab', users=[dict(id='crate', name='Crate')]))
        self.assertIn('casts no baked shadow', ' '.join(d['words']))
        for wrong, code in ((dict(hitPoints=0), 'breaks'), (dict(hitPoints=5, wreck=dict(asset='crate', revision=1)), 'wreck-self'),
                            (dict(hitPoints=5, wreck=dict(asset='barrel', revision=2)), 'wreck-breaks'),
                            (dict(hitPoints=5, wreck=dict(asset='slab', revision=9)), 'wreck-revision')):
            with self.subTest(wrong=wrong):
                d = asset_break_page.draft(self.store, cache, 'crate', dict(breaks=wrong))
                self.assertEqual((d['ok'], d['problem']['code']), (False, code))
                self.assertEqual(d['words'], [])
        gone = asset_break_page.draft(self.store, cache, 'crate', dict(breaks=dict(hitPoints=5, wreck=dict(asset='gone', revision=1))))
        self.assertTrue(gone['ok'])
        self.assertEqual([n['code'] for n in gone['notes']], ['wreck-missing'])
        whole = asset_break_page.draft(self.store, cache, 'crate', dict(breaks=None))
        self.assertEqual((whole['ok'], whole['words']), (True, ['It stays whole in battle: it has no hit points.']))
        with self.assertRaises(ProjectError):
            asset_break_page.draft(self.store, cache, 'crate', dict(hitPoints=5))
        # (nothing was written: the saved crate stays whole)
        self.assertNotIn('breaks', self.store.load('model', 'crate'))

    def test_the_wrecks_tiles_follow_the_drafts_offset(self):
        cache = self.root / 'cache'
        at = asset_break_page.draft(self.store, cache, 'crate', dict(breaks=dict(hitPoints=40, wreck=dict(asset='slab', revision=1)), tiles=True))
        moved = asset_break_page.draft(self.store, cache, 'crate', dict(breaks=dict(hitPoints=40, wreck=dict(asset='slab', revision=1),
                                                                                    wreckOffset=dict(move=[384.0, 0.0, 0.0])), tiles=True))
        self.assertEqual(at['tiles']['wreck'], 'slab')
        self.assertTrue(at['tiles']['counts']['filled'] or at['tiles']['counts']['floors'])
        # (the tiles it stands on, where they are: four tiles along x further)
        where = lambda t: sorted((round(r['at'][0]), round(r['at'][1])) for r in t['rows'] if r.get('filled') or r.get('onModel'))
        self.assertEqual([(x + 384, y) for x, y in where(at['tiles'])], where(moved['tiles']))
        self.assertNotIn('tiles', asset_break_page.draft(self.store, cache, 'crate', dict(breaks=dict(hitPoints=40))))
        with self.assertRaises(ProjectError):
            asset_break_page.draft(self.store, cache, 'crate', dict(breaks=dict(hitPoints=40, wreck=dict(asset='slab', revision=1)), tiles=True, turn='x'))

    def test_the_routes(self):
        cache = self.root / 'cache'
        self.assertEqual(asset_break_page.answer('GET', ['models', 'crate', 'breaks.json'], self.store, cache, None)[1]['id'], 'crate')
        status, body = asset_break_page.answer('POST', ['models', 'crate', 'breaks.json'], self.store, cache, lambda: dict(breaks=dict(hitPoints=3)))
        self.assertEqual((status, body['ok']), (200, True))
        self.assertEqual(asset_break_page.answer('GET', ['presets.json'], None, cache, None)[0], 200)
        self.assertIsNone(asset_break_page.answer('GET', ['models', 'crate', 'tiles.json'], self.store, cache, None))
        with self.assertRaises(ProjectError):
            asset_break_page.choices(None, 'crate')

    def test_a_break_is_saved_whole_and_taken_away_with_null(self):
        r = self.store.load('model', 'crate')
        merged = asset_writes.merged_record(r, dict(breaks=dict(hitPoints=40, blast='car')))
        self.assertEqual(merged['breaks'], dict(hitPoints=40, blast='car'))
        later = asset_writes.merged_record(dict(r, breaks=dict(hitPoints=40, blast='car', effect='metal')), dict(breaks=dict(hitPoints=40)))
        self.assertEqual(later['breaks'], dict(hitPoints=40))               # (whole: a field taken away goes)
        self.assertNotIn('breaks', asset_writes.merged_record(dict(r, breaks=dict(hitPoints=4)), dict(breaks=None)))
        with self.assertRaises(ProjectError):
            asset_writes.merged_record(r, dict(breaks='yes'))
        answer = asset_writes.save_edit(self.store, 'crate', dict(expectedRevision=r['revision'],
                                                                  changes=dict(breaks=dict(hitPoints=40, wreck=dict(asset='slab', revision=1)))))
        self.assertEqual(self.store.load('model', 'crate')['breaks']['wreck']['asset'], 'slab')
        with self.assertRaises(ProjectError) as refused:
            asset_writes.save_edit(self.store, 'crate', dict(expectedRevision=answer['revision'],
                                                             changes=dict(breaks=dict(hitPoints=40, wreck=dict(asset='barrel', revision=2)))))
        self.assertEqual(refused.exception.extra['code'], 'wreck-breaks')


if __name__ == '__main__':
    unittest.main()
