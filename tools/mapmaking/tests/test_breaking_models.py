"""A model that breaks, through the map maker (asset_break_commands.py, model_break_checks.py; the asset library plan,
32.3 and 32.4; stage B1): `mapmaker asset set --breaks` writes the record the editor's store checks, `asset show` and
`asset check` say how it breaks, what it leaves (its wreck's tiles) and its blast, a generator's and a change list's
model take a durability, the project view says its hit points, and `mapmaker check` warns of a missing wreck, a
durability on a model that stays whole and a blast near the squad's start. Every model is made by the test; the
user's own assets are never read."""
import unittest

import spine_fixtures as sf
import mapmaking_fixtures as fx
from mapmaking_fixtures import box_model
import asset_store
import game_scene
from map_doc import Doc

from test_asset_commands import main_json
from test_placed_models import base, store_with_models


class Commands(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        store.import_model(box_model(), name='Crate', asset_id='crate', file_name='crate.glb')
        store.import_model(box_model(size=(2.0, 0.9, 4.0)), name='Crate wreck', asset_id='crate-wreck', file_name='w.glb')
        self.store = store

    def asset(self, *argv):
        return main_json('asset', *argv, '--workspace', self.ws.root)

    def test_blast_replay_warning_tracks_defaults_and_explicit_burning(self):
        for name, switch, expected in [('car', [], True), ('car', ['--burns-first', 'off'], False),
                                       ('small', [], False), ('small', ['--burns-first', 'on'], True)]:
            code, answer = self.asset('set', 'crate', '--breaks', 'nothing', '--blast', name, *switch)
            self.assertEqual(code, 0, answer)
            for verb in ('check', 'show'):
                code, answer = self.asset(verb, 'crate')
                self.assertEqual(code, 0, answer)
                self.assertEqual('restart the fire' in str(answer['findings']), expected, (name, switch, verb))

    def test_an_agent_makes_a_model_break_and_reads_it_back(self):
        code, answer = self.asset('set', 'crate', '--breaks', 'wreck=crate-wreck', '--hit-points', '60', '--blast', 'car',
                                  '--burns-first', 'off', '--wreck-offset', 'move=0,0,4', '--preview')
        self.assertEqual(code, 0, answer)
        self.assertNotIn('breaks', self.store.load('model', 'crate'))
        code, answer = self.asset('set', 'crate', '--breaks', 'wreck=crate-wreck', '--hit-points', '60', '--blast', 'car',
                                  '--burns-first', 'off', '--wreck-offset', 'move=0,0,4')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.store.load('model', 'crate')['breaks'],
                         dict(hitPoints=60, wreck=dict(asset='crate-wreck', revision=1), blast='car', burnsFirst=False,
                              wreckOffset=dict(move=[0.0, 0.0, 4.0])))
        self.assertIn('model-blast', [f['code'] for f in answer['findings']])
        code, answer = self.asset('show', 'crate')
        self.assertEqual(code, 0, answer)
        self.assertIn('It breaks in battle at 60 hit points', answer['summary'])
        self.assertEqual(answer['data']['breaks']['hitPoints'], 60)
        self.assertTrue(answer['data']['wreckTiles']['words'].startswith('its wreck '))
        # (one that breaks into a wreck is a floor, its wreck's top one after the swap: F-776)
        self.assertIs(answer['data']['roles']['floor'], True)
        self.assertIs(self.asset('show', 'crate-wreck')[1]['data']['roles']['floor'], False)
        notes = ' '.join(f['message'] for f in answer['findings'] if f['code'] == 'breaks')
        self.assertIn('radius 165 (1.7 tiles)', notes)
        code, answer = self.asset('check', 'crate')
        self.assertEqual(code, 0, answer)
        self.assertIn('model-blast', [f['code'] for f in answer['findings']])
        # (its reach on the model at its own size: how far past its sides, F-729)
        blast = next(f for f in answer['findings'] if f['code'] == 'model-blast')
        self.assertIn('units beyond its sides', blast['message'])
        self.assertEqual(len(blast['beyond']), 2)
        # (a label names its preset: Rubble is dust, the name the record keeps; show lists the presets, which are
        # offered (EXP-194, EXP-198, EXP-201) and each one's label, and says the record's in its label's words)
        code, answer = self.asset('set', 'crate', '--effect', 'Rubble')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.store.load('model', 'crate')['breaks']['effect'], 'dust')
        code, answer = self.asset('show', 'crate')
        presets = answer['data']['breakPresets']
        self.assertEqual([r['name'] for r in presets['effects'] if r['offered']],
                         ['dust', 'metal', 'splinters', 'glass', 'sparks', 'fire'])
        self.assertEqual([r['name'] for r in presets['blasts'] if r['offered']], ['small', 'car', 'large'])
        self.assertEqual(next(r['label'] for r in presets['effects'] if r['name'] == 'dust'), 'Rubble')
        notes = ' '.join(f['message'] for f in answer['findings'] if f['code'] == 'breaks')
        self.assertIn('Rubble: chunks of rubble', notes)
        self.assertNotIn('break-preset-waits', [f['code'] for f in self.asset('check', 'crate')[1]['findings']])
        import asset_break_commands
        self.assertEqual(asset_break_commands.preset_words('effect'), 'dust (Rubble), metal, splinters, glass, sparks, fire')
        self.assertEqual(asset_break_commands.preset_words('blast'), 'small, car, large')
        # (sparks, offered since EXP-201, is set and built with nothing said of a game run)
        self.assertEqual(self.asset('set', 'crate', '--effect', 'sparks')[0], 0)
        self.assertEqual(self.store.load('model', 'crate')['breaks']['effect'], 'sparks')
        self.assertNotIn('break-preset-waits', [f['code'] for f in self.asset('check', 'crate')[1]['findings']])
        # (a wreck may not break: refused by the store with the remedy; a model may not be its own wreck)
        code, answer = self.asset('set', 'crate-wreck', '--breaks', 'nothing')
        self.assertNotEqual(code, 0, answer)
        self.assertEqual(answer['data']['code'], 'wreck-breaks')
        code, answer = self.asset('set', 'crate', '--breaks', 'wreck=crate')
        self.assertNotEqual(code, 0, answer)
        self.assertIn('its own wreck', answer['summary'])
        # (an unknown preset, an option of a break on a model that stays whole: usage, nothing written)
        self.assertEqual(self.asset('set', 'crate', '--effect', 'confetti')[0], 2)
        self.assertEqual(self.asset('set', 'crate-wreck', '--hit-points', '5')[0], 2)
        # (the wreck gone: show and check say it leaves nothing)
        self.store.delete('model', 'crate-wreck')
        code, answer = self.asset('check', 'crate')
        self.assertIn('model-wreck-missing', [f['code'] for f in answer['findings']])
        code, answer = self.asset('show', 'crate')
        self.assertTrue(answer['data']['wreckTiles'].get('missing'))
        # (off: it stays whole again)
        code, answer = self.asset('set', 'crate', '--breaks', 'off')
        self.assertEqual(code, 0, answer)
        self.assertNotIn('breaks', self.store.load('model', 'crate'))
        code, answer = self.asset('show', 'crate')
        self.assertIn('it stays whole in battle', answer['summary'])

    def test_an_agent_sets_a_breaking_models_baked_shadow_and_reads_it_back(self):
        # (stage B2: kept is the default and absent from the record; none is written, said and digested)
        self.assertEqual(self.asset('set', 'crate', '--breaks', 'nothing')[0], 0)
        code, answer = self.asset('show', 'crate')
        self.assertEqual(answer['data']['bakedShadow'], 'kept')
        self.assertIn('baked shadow stays on the ground', ' '.join(f['message'] for f in answer['findings']))
        code, answer = self.asset('set', 'crate', '--baked-shadow', 'none')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.store.load('model', 'crate')['breaks'], dict(hitPoints=90, bakedShadow='none'))
        code, answer = self.asset('show', 'crate')
        self.assertEqual(answer['data']['bakedShadow'], 'none')
        self.assertIn('casts no baked shadow', ' '.join(f['message'] for f in answer['findings']))
        # (kept again: the field taken out, the record as before; a whole model's shadow is no option)
        self.assertEqual(self.asset('set', 'crate', '--baked-shadow', 'kept')[0], 0)
        self.assertEqual(self.store.load('model', 'crate')['breaks'], dict(hitPoints=90))
        self.assertEqual(self.asset('set', 'crate-wreck', '--baked-shadow', 'none')[0], 2)
        self.assertEqual(self.asset('set', 'crate', '--baked-shadow', 'faint')[0], 2)


class Placements(unittest.TestCase):
    def setUp(self):
        self.assets = store_with_models(self, 'crate', 'crate-wreck', 'stall')
        r = self.assets.store.load('model', 'crate')
        r['breaks'] = dict(hitPoints=60, wreck=dict(asset='crate-wreck', revision=1), blast='car')
        self.assets.store.save('model', 'crate', r, expected=r['revision'])
        self.assets = type(self.assets)(self.assets.root, self.assets.cache)        # (read afresh)
        self.scene = game_scene.Scene(sf.scene_data())
        self.doc = Doc(base(), self.scene, sf.kept_sources(), assets=self.assets)

    def test_a_placement_takes_a_durability_and_the_view_says_its_hit_points(self):
        import project_view
        d = self.doc
        a = d.model('crate', 0, 0, 0, durability=25)
        b = d.model('stall', 960, 0, 0)
        records = {r['actor']: r for r in d.added}
        self.assertEqual(records[a]['durability'], 25)
        with self.assertRaises(ValueError):
            d.model('crate', 0, 0, 0, durability=0)
        view = project_view.View(d.document(), self.scene, assets=self.assets)
        e = view.added_entry(records[a]).as_dict()
        self.assertEqual((e['model']['hitPoints'], e['durability'], e['defaultDurability'], e['effectiveDurability']),
                         (60, 25, 60, 25))
        self.assertEqual(e['model']['breaks'], dict(wreck='crate-wreck', effect=None, blast='car'))
        self.assertIn('breaks at 60 hit points, leaving its wreck crate-wreck', view.added_entry(records[a]).line())
        whole = view.added_entry(records[b])
        self.assertNotIn('durability', whole.as_dict())
        self.assertIn('no hit points', whole.line())

    def test_the_check_warns_of_a_missing_wreck_a_needless_durability_and_a_blast_near_the_squad(self):
        import command_results
        import model_break_checks
        import project_checks
        d = self.doc
        d.model('crate', 0, 0, 0, tag='crate')
        d.model('stall', 960, 0, 0, tag='stall', durability=40)
        document = d.document()
        # (the squad's start: a landing zone beside the crate)
        document['landingZones'] = [dict(id='z1', kind='start', box=[100, 300, 0, 200])]
        pieces = project_checks.Pieces(document, None, None, d.tags, assets=self.assets)
        result = command_results.Result('check project', 'yard')
        counts = model_break_checks.check(result, pieces, document, None, [0, 0, 0])
        self.assertEqual(counts, dict(breaking=1, wrecksMissing=0, wholeWithDurability=1, blastsNear=1, builtBroken=0))
        codes = [f['code'] for f in result.findings]
        self.assertEqual(sorted(codes), ['durability-model-whole', 'model-blast-near'])
        near = next(f for f in result.findings if f['code'] == 'model-blast-near')
        self.assertIn('landing zone z1', near['message'])
        # (the wreck gone: named; the landing zone far off: no blast warning)
        self.assets.store.delete('model', 'crate-wreck')
        assets = type(self.assets)(self.assets.root, self.assets.cache)
        document['landingZones'] = [dict(id='z1', kind='start', box=[3000, 3200, 3000, 3200])]
        result = command_results.Result('check project', 'yard')
        model_break_checks.check(result, project_checks.Pieces(document, None, None, d.tags, assets=assets), document,
                                 None, [0, 0, 0])
        self.assertEqual(sorted(f['code'] for f in result.findings), ['durability-model-whole', 'model-wreck-missing'])

    def test_a_small_blast_is_near_within_half_a_tile_past_the_models_farthest_side(self):
        # (F-729: a blast counted from the model's sides, from the middle of its placed box; a trial switches it on)
        import break_presets
        import command_results
        import model_break_checks
        import project_checks
        r = self.assets.store.load('model', 'crate')
        r['breaks'] = dict(hitPoints=60, blast='small')
        self.assets.store.save('model', 'crate', r, expected=r['revision'])
        assets = type(self.assets)(self.assets.root, self.assets.cache)
        d = Doc(base(), self.scene, sf.kept_sources(), assets=assets)
        d.model('crate', 0, 0, 0, tag='crate')
        document = d.document()
        pieces = project_checks.Pieces(document, None, None, d.tags, assets=assets)
        box = next(p for p in pieces.items if p['kind'] == 'model')['box']
        [(radius, _, middle)] = break_presets.placed_blasts('small', box)
        half = max(box[1] - box[0], box[3] - box[2]) / 2
        self.assertAlmostEqual(radius, 48 + half, places=1)

        def check(x):
            document['landingZones'] = [dict(id='z1', kind='start', location=[x, middle[1], 0])]
            result = command_results.Result('check project', 'yard')
            try:
                break_presets.TRYING.add(('blast', 'small'))
                model_break_checks.check(result, pieces, document, None, [0, 0, 0])
            finally:
                break_presets.TRYING.discard(('blast', 'small'))
            return [f for f in result.findings if f['code'] == 'model-blast-near']
        inside = check(middle[0] + radius - 10)
        self.assertEqual(len(inside), 1)
        self.assertIn('Small: 3 damage within %d units of its middle' % radius, inside[0]['message'])
        self.assertIn('48 beyond its farthest side', inside[0]['message'])
        self.assertEqual(check(middle[0] + radius + 10), [])


class BuiltBroken(Placements):
    """A placement built broken (stage B3, D30) through the map maker: Doc.model's state, the damage change, and the
    check standing it as its wreck (its box, roles and collision the wreck's), or as nothing, or warning that the compile
    leaves it out."""

    def test_a_placement_is_built_broken_by_doc_and_checked_as_its_wreck(self):
        import command_results
        import model_break_checks
        import project_checks
        d = self.doc
        a = d.model('crate', 0, 0, 0, tag='crate', state='destroyed')
        with self.assertRaises(ValueError) as caught:
            d.model('stall', 960, 0, 0, state='destroyed')
        self.assertIn('stays whole in battle', str(caught.exception))
        with self.assertRaises(ValueError):
            d.model('crate', 0, 0, 0, state='damaged')
        records = {r['actor']: r for r in d.added}
        self.assertEqual(records[a]['state'], 'destroyed')
        document = d.document()
        pieces = project_checks.Pieces(document, None, None, d.tags, assets=self.assets)
        item = next(p for p in pieces.items if p['kind'] == 'model')
        wreck = self.assets.model('crate-wreck')['facts']['box']
        self.assertEqual((item['asset'], item['wreckOf'], item['how']), ('crate-wreck', 'crate', 'wreck'))
        self.assertAlmostEqual(item['box'][5] - item['box'][4], wreck[5] - wreck[2], places=3)
        self.assertTrue(item['roles']['floor'])
        result = command_results.Result('check project', 'yard')
        counts = model_break_checks.check(result, pieces, document, None, [0, 0, 0])
        self.assertEqual((counts['builtBroken'], counts['breaking'], counts['blastsNear']), (1, 0, 0))
        self.assertEqual([f['code'] for f in result.findings], [])
        # (its asset made to stay whole since: warned, as the compile leaves it out)
        r = self.assets.store.load('model', 'crate')
        r.pop('breaks')
        self.assets.store.save('model', 'crate', r, expected=r['revision'])
        assets = type(self.assets)(self.assets.root, self.assets.cache)
        result = command_results.Result('check project', 'yard')
        model_break_checks.check(result, project_checks.Pieces(document, None, None, d.tags, assets=assets), document, None,
                                 [0, 0, 0])
        warning = next(f for f in result.findings if f['code'] == 'model-state')
        self.assertIn('stays whole in battle', warning['message'])

    def test_a_model_that_leaves_nothing_built_broken_has_no_box(self):
        import project_checks
        r = self.assets.store.load('model', 'crate')
        r['breaks'] = dict(hitPoints=60)
        self.assets.store.save('model', 'crate', r, expected=r['revision'])
        assets = type(self.assets)(self.assets.root, self.assets.cache)
        d = Doc(base(), self.scene, sf.kept_sources(), assets=assets)
        d.model('crate', 0, 0, 0, tag='crate', state='destroyed')
        item = next(p for p in project_checks.Pieces(d.document(), None, None, d.tags, assets=assets).items if p['kind'] == 'model')
        self.assertEqual((item.get('box'), item['how'], item['builtBroken']['wreck']), (None, 'built broken: nothing', None))


class ChangeLists(unittest.TestCase):
    def test_the_model_operation_takes_a_durability(self):
        import change_lists
        op = change_lists.OPERATIONS['model']
        self.assertIn('durability', [f[0] for f in op.fields])
        self.assertIn('state', [f[0] for f in op.fields])
        self.assertIn('placed model', change_lists.OPERATIONS['damage'].does)


class Pairs(fx.Computer):
    """A file holding a wreck beside its model (asset_pairs.py, D26, stage B3): `mapmaker asset import` makes the two,
    by default and with --pair, says so in its result, and with --as-one makes one model of the whole file."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.file = self.home / 'downloads' / 'Crate.glb'
        self.file.parent.mkdir()
        from shared_fixtures import pair_model
        self.file.write_bytes(pair_model())

    def asset(self, *argv):
        return main_json('asset', *argv, '--workspace', self.ws.root)

    def test_a_pair_is_imported_by_default_and_said(self):
        code, answer = self.asset('import', self.file, '--preview')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertEqual((answer['data']['id'], answer['data']['pair']['wreck']['id']), ('crate', 'crate-wreck'))
        self.assertIn('Would import Crate.glb as model crate (12 triangles) and its wreck crate-wreck', answer['summary'])
        self.assertFalse((self.ws.assets / 'models').exists())
        code, answer = self.asset('import', self.file, '--tag', 'Prop')
        self.assertEqual((code, answer['revision']), (0, 1), answer)
        pair = answer['data']['pair']
        self.assertEqual((pair['wreck']['id'], pair['wreck']['revision'], pair['objects']),
                         ('crate-wreck', 1, dict(whole=['Crate'], wreck=['Crate_wreck'])))
        self.assertEqual(pair['breaks'], dict(hitPoints=90, wreck=dict(asset='crate-wreck', revision=1)))
        self.assertIn('and its wreck crate-wreck', answer['summary'])
        self.assertTrue(any(n['code'] == 'pair' and '--as-one' in n['message'] for n in answer['findings']), answer['findings'])
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        self.assertEqual(store.load('model', 'crate')['breaks']['wreck'], dict(asset='crate-wreck', revision=1))
        code, shown = self.asset('show', 'crate')
        self.assertEqual(code, 0, shown)
        self.assertTrue(any('leaves its wreck crate-wreck' in n['message'] for n in shown['findings']), shown['findings'])

    def test_a_pairs_collision_option_is_the_whole_models(self):
        code, answer = self.asset('import', self.file, '--collision', 'none')
        self.assertEqual((code, answer['revision']), (0, 2), answer)
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        self.assertEqual(store.load('model', 'crate')['collision']['mode'], 'none')
        self.assertNotEqual(store.load('model', 'crate-wreck')['collision']['mode'], 'none')
        self.assertEqual(store.load('model', 'crate')['breaks']['wreck']['asset'], 'crate-wreck')
        self.assertTrue(any(n['code'] == 'pair-collision' for n in answer['findings']), answer['findings'])

    def test_as_one_imports_the_whole_file_and_pair_refuses_a_plain_one(self):
        code, answer = self.asset('import', self.file, '--as-one')
        self.assertEqual((code, answer['data']['pair'], answer['data']['facts']['triangles']), (0, None, 36), answer)
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        self.assertNotIn('breaks', store.load('model', 'crate'))
        plain = self.home / 'downloads' / 'Box.glb'
        plain.write_bytes(box_model())
        code, answer = self.asset('import', plain, '--pair')
        self.assertNotEqual(code, 0, answer)
        self.assertEqual(answer['data']['code'], 'no-pair', answer)
        self.assertIn('--as-one', answer['next'])
        code, answer = self.asset('import', plain)          # (a plain file is one model, as always)
        self.assertEqual((code, answer['data']['pair']), (0, None), answer)

    def test_a_gltf_with_its_files_is_imported_as_a_pair_keeping_its_sources(self):
        import json
        import model_file
        doc, binary = model_file._container(self.file.read_bytes())
        doc['buffers'] = [dict(byteLength=len(binary), uri='crate.bin')]
        folder = self.home / 'downloads' / 'crate gltf'
        folder.mkdir()
        (folder / 'crate.gltf').write_text(json.dumps(doc), encoding='utf-8', newline='\n')
        (folder / 'crate.bin').write_bytes(bytes(binary))
        code, answer = self.asset('import', folder / 'crate.gltf', '--name', 'Crate')
        self.assertEqual((code, answer['data']['pair']['wreck']['id']), (0, 'crate-wreck'), answer)
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        self.assertEqual([r['name'] for r in store.load('model', 'crate')['origin']['sources']], ['crate.gltf', 'crate.bin'])
        self.assertEqual(store.load('model', 'crate-wreck')['origin']['file'], 'crate.gltf')


if __name__ == '__main__':
    unittest.main()
