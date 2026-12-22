"""A placed model whose asset breaks, in the compiler (model_breaking.py; the asset library plan, 32.3 and 32.4; stage
B1): the Build's request made from the asset's record and the placement's durability, its wreck from the capture
(which follows the asset's reference to it), the presets a game run has not shown left out with a note, a blast
warned of, a missing wreck building as leaving nothing with a warning, the effects and sounds gathered into the native
edit's breakAssets, a breaking model in a group that breaks together and a model of several cuts given a group of its
own; and a model that stays whole compiled as before. A placement built broken (stage B3, D30) is its wreck alone, a
plain model under its whole model's offset with the wreck's tiles (its top a floor), or nothing where its asset leaves
nothing; a model that stays whole, or a state but 'destroyed', is left out saying why."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import editor_fixtures as fx  # noqa: E402
import shared_fixtures as sf  # noqa: E402
import compiler  # noqa: E402
import asset_pins  # noqa: E402
import break_presets  # noqa: E402
import paths  # noqa: E402
paths.use('lab')
import labpaths  # noqa: E402
import model_breaks  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from test_compiler_model import placed  # noqa: E402

PL = fx.PL
BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')


def wreck_glb():
    g = sf.Glb()
    # (its pictures its own: none the crate's, which a map would hold once, with the crate)
    textures = [g.picture(sf.png_bytes(c), n) for c, n in (((90, 60, 40), 'base'), ((120, 130, 250), 'normal'))]
    mat = g.material('Burnt', base=textures[0], normal=textures[1])
    pos, nrm, uv, idx = sf.box_arrays((2.0, 1.0, 1.0))
    g.scene([g.node(g.mesh(pos, idx, nrm, uv, mat), name='Wreck')])
    return g.data()


class BreakingModels(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='model-breaks-'))
        self.store = AssetStore(self.root / 'assets')
        self.store.import_model(sf.box_model(size=(2.0, 1.0, 4.0)), name='Crate', asset_id='crate', file_name='crate.glb')
        self.store.import_model(wreck_glb(), name='Crate wreck', asset_id='crate-wreck', file_name='wreck.glb')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def breaks(self, aid='crate', **breaks):
        record = self.store.load('model', aid)
        record['breaks'] = breaks
        return self.store.save('model', aid, record, expected=record['revision'])

    def compile(self, added, groups=None):
        doc = fx.document(added=added)
        if groups:
            doc['groups'] = groups
        self.pins = asset_pins.capture(self.store, doc, self.root / 'pins')
        return compiler.compile_project(doc, fx.scene(), assets=self.pins)

    def requests(self, spec):
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        return {label: gen['build'].get('breaks') for label, gen in zip(copy['labels'], copy.get('generated') or [])
                if gen and gen.get('kind') == 'model'}

    def test_burn_replay_warning_only_for_a_placement_that_can_burn(self):
        self.breaks(hitPoints=90, blast='car')
        _, report = self.compile([placed('Crate_copy1'), placed('Crate_copy2', durability=1),
                                  placed('Crate_copy3', durability='indestructible')])
        self.assertEqual(fx.warned(report).count('model-burn-replay'), 1, report['warnings'])

    def test_a_breaking_model_carries_its_request_and_its_wreck_is_captured(self):
        self.breaks(hitPoints=120, wreck=dict(asset='crate-wreck', revision=1),
                    wreckOffset=dict(move=[10, 0, 0], turn=90), blast='car', burnsFirst=False)
        spec, report = self.compile([placed('Crate_copy1'), placed('Crate_copy2', durability=40),
                                     placed('Crate_copy3', durability='indestructible')])
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(fx.left_out(report), [])
        got = self.requests(spec)
        digest = self.pins.row('model', 'crate-wreck')['digest']
        first = got['Crate_copy1']
        self.assertIs(model_breaks.check(first), first)
        self.assertEqual({k: first[k] for k in ('version', 'health', 'presets', 'light', 'blast', 'burnsFirst')},
                         dict(version=model_breaks.VERSION, health=120, presets=break_presets.VERSION, light='none',
                              blast='car', burnsFirst=False))
        self.assertEqual(first['wreck']['asset'], 'crate-wreck')
        self.assertEqual(first['wreck']['digest'], digest)
        self.assertEqual(first['wreck']['offset'], dict(move=[10.0, 0.0, 0.0], turn=90.0, size=1.0))
        # (a placement's durability over the asset's hit points; indestructible keeps them, invincible)
        self.assertEqual((got['Crate_copy2']['health'], got['Crate_copy2'].get('invincible')), (40, None))
        self.assertEqual((got['Crate_copy3']['health'], got['Crate_copy3'].get('invincible')), (120, True))
        # (the capture took the wreck, which no placement names, beside the model: its row says whose it is)
        row = self.pins.row('model', 'crate-wreck')
        self.assertEqual((row['state'], row['named'], row['wreckOf']), ('ok', [], ['crate']))
        self.assertEqual(self.pins.table()['tools']['breakPresets'], break_presets.VERSION)
        # (the wreck's tiles after the break, forecast where it stands: noted for each placement)
        self.assertEqual(fx.noted(report).count('model-wreck-tiles'), 3)
        # (the blast is warned of with its reach; the report's row and note say how it breaks)
        self.assertIn('model-blast', fx.warned(report))
        self.assertNotIn('model-burn-replay', fx.warned(report))
        model = next(r for r in report['models'] if r['actor'] == 'Crate_copy1')
        self.assertEqual(model['breaks'], dict(health=120, invincible=False, wreck='crate-wreck', effect=None, blast='car',
                                               burnsFirst=False, cuts=1, bakedShadow='kept'))
        self.assertNotIn('shadow', first)          # (kept: the request as before stage B2)
        note = next(w for w in report['notes'] if w['code'] == 'generated-model' and w.get('entity', '').endswith('Crate_copy1'))
        self.assertIn('it breaks in battle at 120 hit points', note['message'])
        # (what it plays, with a map that holds each: the native edit's lane)
        _, native = compiler.native_split(spec)
        self.assertEqual([a['path'] for a in native['breakAssets']], break_presets.assets_of(None, 'car', False))
        self.assertTrue(all(a['donor']['package'] for a in native['breakAssets']))

    def test_presets_not_yet_shown_in_the_game_are_left_out_with_a_note(self):
        # (every preset is offered since stage B3: two are taken back for this test, as a later preset would wait)
        self.breaks(hitPoints=10, effect='sparks', blast='small')
        was = {k: break_presets.OFFERED[k] for k in (('effect', 'sparks'), ('blast', 'small'))}
        try:
            break_presets.OFFERED.update({k: ('built', 'a test') for k in was})
            spec, report = self.compile([placed('Crate_copy1')])
            first = self.requests(spec)['Crate_copy1']
            self.assertNotIn('effect', first)
            self.assertNotIn('blast', first)
            self.assertEqual(sorted(w['message'].split(' preset ')[1].split(' ')[0] for w in report['notes']
                                    if w['code'] == 'break-preset-waits'), ['small', 'sparks'])
            self.assertNotIn('breakAssets', compiler.native_split(spec)[1])
            try:
                break_presets.TRYING.add(('*',))
                spec, report = self.compile([placed('Crate_copy1')])
                first = self.requests(spec)['Crate_copy1']
                self.assertEqual((first['effect'], first['blast']), ('sparks', 'small'))
            finally:
                break_presets.TRYING.discard(('*',))
        finally:
            break_presets.OFFERED.update(was)

    def test_a_small_blast_is_counted_from_the_whole_models_sides_and_every_blast_says_its_reach_beyond_them(self):
        # (F-729: the small blast at the middle of the model's collision box, half a tile past its farthest side; the
        # request carries the box for the Build; a car's blasts stay its own, its warning saying how far past its sides)
        self.breaks(hitPoints=10, blast='small')
        try:
            break_presets.TRYING.add(('blast', 'small'))
            spec, report = self.compile([placed('Crate_copy1', scale=[2, 1, 1])])
        finally:
            break_presets.TRYING.discard(('blast', 'small'))
        first = self.requests(spec)['Crate_copy1']
        self.assertIs(model_breaks.check(first), first)
        record = self.pins.model('crate')['record']
        f = model_breaks.footprint(self.pins.geometry('crate'), (2.0, 1.0, 1.0), record['collision']['mode'],
                                   record['collision'].get('cell'))
        self.assertEqual(first['footprint'], f)
        half = max(f[1] - f[0], f[3] - f[2]) / 2
        [(radius, damage, offset)] = break_presets.placed_blasts('small', f)
        self.assertAlmostEqual(radius, 48 + half, places=1)
        warning = next(w for w in report['warnings'] if w['code'] == 'model-blast')
        self.assertAlmostEqual(warning['reach'], radius, places=1)
        self.assertEqual(warning['beyond'][0], 48.0)
        self.assertIn('units beyond its sides', warning['message'])
        events = model_breaks.events(first, f)['destroyed']
        self.assertEqual([(e['radius'], e['offset']) for e in events if e['kind'] == 'blast'], [(radius, list(offset))])
        # (a car's blast: no footprint in its request, its warning the reach past its sides)
        self.breaks(hitPoints=10, blast='car')
        spec, report = self.compile([placed('Crate_copy1')])
        first = self.requests(spec)['Crate_copy1']
        self.assertNotIn('footprint', first)
        warning = next(w for w in report['warnings'] if w['code'] == 'model-blast')
        f = model_breaks.footprint(self.pins.geometry('crate'), (1.0, 1.0, 1.0), record['collision']['mode'],
                                   record['collision'].get('cell'))
        # (its blasts 120 either side of the pivot: their reach from the crate's own middle, and past its sides)
        self.assertEqual(warning['reach'], round(break_presets.reach('car', f)[0], 1))
        self.assertEqual(warning['beyond'], list(break_presets.beyond('car', f)))
        self.assertIn('units beyond its sides', warning['message'])

    def test_dust_is_built_as_exp198_played_it(self):
        # (stage B3: the trial make-up EXP-201 played, the whole height and its reference's impact definition, was not
        # taken, F-762: dust has half the height and none, whatever a trial names)
        self.breaks(hitPoints=10, effect='dust')
        try:
            break_presets.TRYING.add(('rebuilt', 'dust'))
            spec, _ = self.compile([placed('Crate_copy1')])
        finally:
            break_presets.TRYING.discard(('rebuilt', 'dust'))
        first = self.requests(spec)['Crate_copy1']
        self.assertNotIn('rebuilt', first)
        self.assertNotIn(break_presets.IMPACT_MED, [a['path'] for a in compiler.native_split(spec)[1]['breakAssets']])
        masonry = model_breaks.events(first, None)['destroyed'][0]
        self.assertEqual((masonry.get('impact'), masonry.get('heights')), (None, None))

    def test_the_presets_exp198_and_exp201_played_are_built(self):
        # (fire, metal and dust, shown as Rubble, and the large blast: offered since EXP-198, F-724 to F-726; splinters,
        # glass and sparks since EXP-201, F-739, F-763)
        for effect, blast in (('dust', 'large'), ('metal', None), ('splinters', None), ('glass', None), ('sparks', None),
                              ('fire', None)):
            with self.subTest(effect=effect):
                record = self.store.load('model', 'crate')
                record['breaks'] = dict(hitPoints=10, effect=effect, **({'blast': blast} if blast else {}))
                self.store.save('model', 'crate', record, expected=record['revision'])
                spec, report = self.compile([placed('Crate_copy1')])
                first = self.requests(spec)['Crate_copy1']
                self.assertEqual((first.get('effect'), first.get('blast')), (effect, blast))
                self.assertNotIn('break-preset-waits', fx.noted(report))
                self.assertEqual(first['light'], 'none')
                paths = [a['path'] for a in compiler.native_split(spec)[1]['breakAssets']]
                self.assertEqual(paths, break_presets.assets_of(effect, blast, None))
        note = next(w for w in report['notes'] if w['code'] == 'generated-model')
        self.assertIn('plays fire effect', note['message'])

    def test_a_model_of_no_baked_shadow_asks_it_of_every_cut(self):
        # (stage B2: bakedShadow none, every cut's component casting none into the bake; said in its note)
        record = self.store.load('model', 'crate')
        record['light'] = dict(density=1.0)
        record['breaks'] = dict(hitPoints=10, bakedShadow='none')
        self.store.save('model', 'crate', record, expected=record['revision'])
        spec, report = self.compile([placed('Crate_copy1', scale=[4, 4, 4])])
        got = self.requests(spec)
        self.assertEqual(len(got), 4, fx.left_out(report))
        self.assertEqual({r.get('shadow') for r in got.values()}, {'none'})
        for r in got.values():
            self.assertIs(model_breaks.check(r), r)
        model = next(r for r in report['models'] if r['breaks'])
        self.assertEqual(model['breaks']['bakedShadow'], 'none')
        self.assertIn('casts no baked shadow', ' '.join(w['message'] for w in report['notes'] if w['code'] == 'generated-model'))

    def test_a_breaking_model_and_its_wreck_bound_to_a_material_from_pictures(self):
        # (stages B1 and L4a together: the capture takes the model, its wreck and the material their slots name, and
        # both requests build those slots from it)
        sf.save_material(self.store, 'soot', name='Soot')
        for aid in ('crate', 'crate-wreck'):
            record = self.store.load('model', aid)
            record['slots'][0]['material'] = dict(asset='soot', revision=1)
            self.store.save('model', aid, record, expected=record['revision'])
        self.breaks(hitPoints=10, wreck=dict(asset='crate-wreck', revision=2))
        spec, report = self.compile([placed('Crate_copy1')])
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(sorted((r['kind'], r['id'], r['state']) for r in self.pins.table()['rows']),
                         [('material', 'soot', 'ok'), ('model', 'crate', 'ok'), ('model', 'crate-wreck', 'ok')])
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        gen = next(g for g in copy['generated'] if g and g.get('kind') == 'model')
        self.assertEqual(gen['build']['slots'][0]['material']['asset'], 'soot')
        self.assertEqual(gen['build']['breaks']['wreck']['slots'][0]['material']['asset'], 'soot')
        self.assertNotIn('model-slot-material-missing', fx.warned(report))

    def test_a_missing_wreck_breaks_leaving_nothing_with_a_warning(self):
        self.breaks(hitPoints=10, wreck=dict(asset='crate-wreck', revision=1))
        self.store.delete('model', 'crate-wreck')
        spec, report = self.compile([placed('Crate_copy1')])
        self.assertEqual(fx.left_out(report), [])
        self.assertNotIn('wreck', self.requests(spec)['Crate_copy1'])
        warning = next(w for w in report['warnings'] if w['code'] == 'model-wreck-missing')
        self.assertIn('crate-wreck', warning['message'])
        self.assertIn('leaves nothing', warning['message'])

    def test_a_breaking_model_breaks_with_its_group_and_the_cuts_of_one_as_one(self):
        self.breaks(hitPoints=10)
        # (a group of the model and the map's own destructible prop's copy)
        prop = dict(id='p1', actor=PL + 'XComDestructibleActor_4_copy1', **{'from': fx.target('XComDestructibleActor_4')},
                    components=[PL + 'XComDestructibleActor_4.StaticMeshComponent_0'], location=[672.0, 480.0, 0.0],
                    rotation=[0, 0, 0])
        groups = [dict(id='g1', locked=True, breakTogether=True,
                       members=[dict(added=PL + 'Crate_copy1'), dict(added=prop['actor'])])]
        spec, report = self.compile([placed('Crate_copy1'), prop], groups=groups)
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        numbers = dict(zip(copy['labels'], copy['breakGroups']))
        self.assertEqual(numbers['Crate_copy1'], numbers['XComDestructibleActor_4_copy1'])
        self.assertGreater(numbers['Crate_copy1'], 0)
        group = next(g for g in report['groups'] if g['id'] == 'g1')
        self.assertIn('Crate_copy1', group['copies'])
        # (an indestructible placement stays in its group without breaking with it)
        spec, report = self.compile([placed('Crate_copy1', durability='indestructible'), prop], groups=groups)
        self.assertIn('group-indestructible', fx.noted(report))

    def test_a_breaking_model_can_remove_a_walls_block_unless_indestructible(self):
        self.breaks(hitPoints=10)
        wall = fx.made(dict(kind='fracWall', version=1, wall=dict(x0=0, x1=384, openings=[], seed=4)), serial=2)
        block = dict(id='b3', actor=PL + 'CoverBlock_copy3', template=dict(kind='cover', version=1),
                     cover=dict(width=1, length=1, type='high', height=1), location=[0, 576, 0], rotation=[0, 0, 0])
        for options in ({}, dict(durability='indestructible')):
            added = [placed('Crate_copy1', **options), wall, block]
            group = dict(id='wall', breakTogether=True, members=[dict(added=p['actor']) for p in added])
            _, report = self.compile(added, groups=[group])
            self.assertFalse(fx.refused(report), report)
            self.assertEqual(report['groups'][0]['blockParents'], [] if options else ['Crate_copy1'])
            self.assertEqual('group-block-no-parent' in fx.warned(report), bool(options))

    def test_a_model_of_several_cuts_breaks_as_one(self):
        record = self.store.load('model', 'crate')
        record['light'] = dict(density=1.0)
        record['breaks'] = dict(hitPoints=10, wreck=dict(asset='crate-wreck', revision=1))
        self.store.save('model', 'crate', record, expected=record['revision'])
        # (a box of 2 by 1 by 4 metres at scale 4 and a texel a unit: its lightmap past one mesh's, so four meshes)
        spec, report = self.compile([placed('Crate_copy1', scale=[4, 4, 4])])
        got = self.requests(spec)
        self.assertEqual(len(got), 4, fx.left_out(report))
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        numbers = {n for label, n in zip(copy['labels'], copy['breakGroups']) if label in got}
        self.assertEqual(len(numbers), 1)
        self.assertGreater(numbers.pop(), 0)
        first, *others = [got[k] for k in sorted(got)]
        self.assertIn('wreck', first)
        self.assertTrue(all('wreck' not in o and 'blast' not in o for o in others))
        self.assertIn('model-cuts-break', fx.noted(report))

    def models(self, spec):
        copy = next((o for o in spec['objects'] if o['type'] == 'copy'), None) if spec else None
        if copy is None:
            return {}
        return {label: gen for label, gen in zip(copy['labels'], copy.get('generated') or []) if gen and gen.get('kind') == 'model'}

    def test_a_placement_built_broken_is_its_wreck_alone_where_the_model_leaves_it(self):
        self.breaks(hitPoints=60, wreck=dict(asset='crate-wreck', revision=1), wreckOffset=dict(move=[12, 0, 0], turn=90),
                    blast='car', effect='sparks')
        spec, report = self.compile([placed('Crate_copy1', state='destroyed', durability=5),
                                     placed('Crate_copy2', scale=[2, 2, 2], state='destroyed'), placed('Crate_copy3')])
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(fx.left_out(report), [])
        got = self.models(spec)
        wreck = self.pins.row('model', 'crate-wreck')
        for label in ('Crate_copy1', 'Crate_copy2'):
            gen = got[label]
            # (the wreck's asset, a plain model: no breaks, no blast; its offset in the build, its key its own)
            self.assertEqual(gen['model'], dict(asset='crate-wreck', revision=wreck['revision']), label)
            self.assertEqual(gen['build']['digest'], wreck['digest'])
            self.assertEqual(gen['build']['offset'], dict(move=[12.0, 0.0, 0.0], turn=90.0, size=1.0))
            self.assertNotIn('breaks', gen['build'])
            self.assertTrue(gen['build']['roles']['floor'])              # (its top a floor, as a wreck after a break)
        self.assertIn('breaks', got['Crate_copy3']['build'])            # (the whole one breaks as before)
        # (its box the wreck's under the offset: turned a quarter, 1 metre by 2, moved 12)
        box = got['Crate_copy1']['build']['box']
        self.assertAlmostEqual(box[1] - box[0], 64.0, delta=0.5)
        self.assertAlmostEqual(box[3] - box[2], 128.0, delta=0.5)
        rows = {r['actor']: r for r in report['models']}
        self.assertEqual(rows['Crate_copy1']['builtBroken'], dict(model='crate', wreck='crate-wreck',
                                                                  offset=dict(move=[12.0, 0.0, 0.0], turn=90.0, size=1.0)))
        self.assertNotIn('breaks', rows['Crate_copy1'])
        self.assertEqual(sorted(next(r for r in report['assets'] if r['id'] == 'crate')['placements']),
                         ['m-Crate_copy1', 'm-Crate_copy2', 'm-Crate_copy3'])
        # (said: built broken, its tiles the wreck's, its durability ignored; one blast warning, the whole one's)
        self.assertEqual(fx.noted(report).count('model-built-broken'), 2)
        self.assertIn('durability-built-broken', fx.noted(report))
        self.assertEqual(fx.warned(report).count('model-blast'), 1)
        _, native = compiler.native_split(spec)
        self.assertEqual([a['path'] for a in native['breakAssets']], break_presets.assets_of('sparks', 'car', None))

    def test_a_model_that_breaks_into_a_wreck_is_a_floor_as_its_wreck_built_broken_is(self):
        # (F-776, KB-140: the actor keeps its flags when its mesh is swapped, so its wreck's top is a floor after the
        # break only where the whole model's Floor is on: on by default for one that breaks into a wreck, as for the
        # same wreck built broken; the asset's own flags over both)
        self.breaks(hitPoints=60, wreck=dict(asset='crate-wreck', revision=1))
        spec, report = self.compile([placed('Crate_copy1'), placed('Crate_copy2', state='destroyed')])
        self.assertTrue(report['ok'], report['errors'])
        got = self.models(spec)
        self.assertEqual([got[k]['build']['roles']['floor'] for k in ('Crate_copy1', 'Crate_copy2')], [True, True])
        self.assertIn('wreck', got['Crate_copy1']['build']['breaks'])
        # (one that leaves nothing keeps a structure's: no floor)
        self.breaks(hitPoints=60)
        spec, report = self.compile([placed('Crate_copy1')])
        self.assertFalse(self.models(spec)['Crate_copy1']['build']['roles']['floor'])
        # (Floor turned off on the asset: neither the whole nor its wreck, swapped or built broken)
        record = self.store.load('model', 'crate')
        record.update(breaks=dict(hitPoints=60, wreck=dict(asset='crate-wreck', revision=1)), flags=dict(floor=False))
        self.store.save('model', 'crate', record, expected=record['revision'])
        spec, report = self.compile([placed('Crate_copy1'), placed('Crate_copy2', state='destroyed')])
        got = self.models(spec)
        self.assertEqual([got[k]['build']['roles']['floor'] for k in ('Crate_copy1', 'Crate_copy2')], [False, False])

    def test_a_placement_built_broken_of_a_model_that_leaves_nothing_is_built_as_nothing(self):
        self.breaks(hitPoints=60)
        spec, report = self.compile([placed('Crate_copy1', state='destroyed'), placed('Crate_copy2')])
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(sorted(self.models(spec)), ['Crate_copy2'])
        note = next(w for w in report['notes'] if w['code'] == 'model-built-broken')
        self.assertIn('leaves nothing when it breaks, so nothing is built where it stands', note['message'])
        self.assertEqual(fx.left_out(report), [])
        # (a wreck the library lacks: nothing built either, warned of)
        self.breaks(hitPoints=60, wreck=dict(asset='crate-wreck', revision=1))
        self.store.delete('model', 'crate-wreck')
        spec, report = self.compile([placed('Crate_copy1', state='destroyed')])
        self.assertEqual(self.models(spec), {})
        self.assertIn('model-built-broken', fx.warned(report))

    def test_a_placement_built_broken_of_a_model_that_stays_whole_or_damaged_is_left_out_saying_why(self):
        spec, report = self.compile([placed('Crate_copy1', state='destroyed')])
        self.assertEqual(self.models(spec), {})
        self.assertEqual(fx.left_out(report), ['model-state'])          # (the rest of the project builds)
        self.assertIn('stays whole in battle', report['leftOut'][0]['message'])
        self.assertIn('mapmaker asset set crate --breaks', report['leftOut'][0]['message'])
        self.breaks(hitPoints=60)
        spec, report = self.compile([placed('Crate_copy1', state='damaged')])
        self.assertEqual(self.models(spec), {})
        self.assertEqual(fx.left_out(report), ['model-state'])
        self.assertIn('it has no damaged look', report['leftOut'][0]['message'])

    def test_a_model_that_stays_whole_compiles_as_before(self):
        before, _ = self.compile([placed('Crate_copy1')])
        self.assertEqual(self.requests(before), {'Crate_copy1': None})
        self.assertNotIn('breakPresets', self.pins.table()['tools'])
        self.assertNotIn('breakAssets', compiler.native_split(before)[1])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class CompiledThenBuilt(unittest.TestCase):
    """The compiler's requests built for real on the install's URB_Bar (native_copy.build, as the Build runs it), read
    back with a fresh reader: the class, the toughness, the events, the wreck's mesh and its collision, the group."""

    def test_the_compilers_requests_build_the_breaking_props_they_say(self):
        import model_breaks
        import native_copy
        from package import Package
        case = BreakingModels('test_a_model_that_stays_whole_compiles_as_before')
        case.setUp()
        try:
            case.breaks(hitPoints=120, wreck=dict(asset='crate-wreck', revision=1), blast='car', burnsFirst=False)
            prop = dict(id='p1', actor=PL + 'XComDestructibleActor_4_copy1', **{'from': fx.target('XComDestructibleActor_4')},
                        components=[PL + 'XComDestructibleActor_4.StaticMeshComponent_0'], location=[672.0, 480.0, 0.0],
                        rotation=[0, 0, 0])
            groups = [dict(id='g1', locked=True, breakTogether=True,
                           members=[dict(added=PL + 'Crate_copy2'), dict(added=PL + 'Crate_copy3')])]
            spec, report = case.compile([placed('Crate_copy1'), placed('Crate_copy2', durability=30),
                                         placed('Crate_copy3', scale=[-1, 1, 1]), prop], groups=groups)
            copy = next(o for o in spec['objects'] if o['type'] == 'copy')
            copies = []
            for k, (label, gen) in enumerate(zip(copy['labels'], copy['generated'])):
                if not gen or gen.get('kind') != 'model':
                    continue
                group = copy['breakGroups'][k]
                copies.append(dict(actor='XComLevelActor_131', label=label, location=[-1728.0, -1100.0 + 300 * k, 0.0],
                                   rotation=[0, 0, 0], generated=gen, **({'breakGroup': group} if group else {})))
            out = case.root / 'out'
            m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Compiled', copies, assets=case.root / 'pins',
                                                         asset_cache=case.root / 'cache'))
            q = Package(out / 'Compiled.upk')
            sec = {c['label']: c['export'] for c in m['nativeCopies']['copies']}
            rec = {r['label']: r for r in m['nativeCopies']['generatedWalls']}
            d = {label: model_breaks.describe(q, sec[label]) for label in sec}
            for label in ('Crate_copy1', 'Crate_copy2', 'Crate_copy3'):
                self.assertEqual((d[label]['class'], d[label]['archetype']), ('XComDestructibleActor', 0), label)
            self.assertEqual([d[x]['toughness']['health'] for x in ('Crate_copy1', 'Crate_copy2')], [120, 30])
            self.assertEqual([e['cls'] for e in d['Crate_copy1']['destroyed']],
                             ['SwapStaticMesh', 'PlayEffectCue', 'PlaySoundCue', 'RadialDamage', 'RadialDamage'])
            self.assertEqual(d['Crate_copy1']['damaged'], [])         # (burnsFirst false: no fire, no burn)
            wreck = rec['Crate_copy1']['breaks']['wreck']
            self.assertEqual(d['Crate_copy1']['swapMeshes'], [None, 'XComMapEdGeo.' + wreck['name']])
            self.assertTrue(wreck['collides'])
            self.assertGreater(q.own(q.by_name['XComMapEdGeo.' + wreck['name']], 'BodySetup'), 0)
            # (the mirrored placement's wreck is its own mirrored mesh; the two of the group link each other)
            self.assertNotEqual(rec['Crate_copy3']['breaks']['wreck']['name'], wreck['name'])
            self.assertEqual(d['Crate_copy2']['children'], [q.name(sec['Crate_copy3'])])
            self.assertEqual(d['Crate_copy3']['children'], [q.name(sec['Crate_copy2'])])
            # (the weight: the wrecks' meshes and body setups, pictures and instances a row of the wreck's asset, once a
            # variant; the forecast of the same document has the same row, its meshes within a tenth)
            import asset_weight
            import model_weight
            measured = {a['id']: a for a in model_weight.measure(out / 'Compiled.upk', m)['assets']}
            meshes = [e for e in measured['crate-wreck']['exports'] if e['kind'] == 'mesh' and not e.get('collision')]
            self.assertEqual(sorted(e['name'] for e in meshes),
                             sorted('XComMapEdGeo.' + rec[x]['breaks']['wreck']['name'] for x in ('Crate_copy1', 'Crate_copy3')))
            self.assertTrue(all(e.get('wreckOf') == 'crate' for e in meshes))
            self.assertEqual(sum(1 for e in measured['crate-wreck']['exports'] if e.get('collision')), 2)
            self.assertGreater(measured['crate-wreck']['bytes']['texture'], 0)
            doc = fx.document(added=[placed('Crate_copy1'), placed('Crate_copy2', durability=30),
                                     placed('Crate_copy3', scale=[-1, 1, 1])])
            box = asset_weight.forecast_box(case.store, case.root / 'cache', doc)
            row = next(r for r in box['assets'] if r['id'] == 'crate-wreck')
            self.assertEqual((row['placements'], row['wreckOf'], row['meshes']), (0, ['crate'], 2))
            self.assertLess(abs(row['bytes']['mesh'] - measured['crate-wreck']['bytes']['mesh']),
                            measured['crate-wreck']['bytes']['mesh'] / 10)
            self.assertEqual(row['bytes']['texture'], measured['crate-wreck']['bytes']['texture'])
            # (the car's blast's effects and sounds, brought into a map that can't be read: counted once, with the
            # breaking model's row, at the presets' figures)
            crate = next(r for r in box['assets'] if r['id'] == 'crate')
            self.assertEqual(crate['bytes']['effect'], sum(break_presets.BRING_BYTES[x] for x in
                                                           break_presets.assets_of(None, 'car', False)))
        finally:
            case.tearDown()

    def test_a_placement_built_broken_is_built_as_its_wreck_alone_a_plain_model(self):
        # (stage B3, D30: no destructible actor, no event, its mesh the wreck under the whole model's offset, its own
        # light as any model's; the offset's mesh a variant of its own beside the breaking one's wreck)
        import model_breaks
        import native_copy
        from package import Package
        case = BreakingModels('test_a_model_that_stays_whole_compiles_as_before')
        case.setUp()
        try:
            case.breaks(hitPoints=120, wreck=dict(asset='crate-wreck', revision=1), wreckOffset=dict(move=[20, 0, 0]),
                        blast='car')
            spec, report = case.compile([placed('Crate_copy1', state='destroyed'), placed('Crate_copy2')])
            self.assertTrue(report['ok'], report['errors'])
            copy = next(o for o in spec['objects'] if o['type'] == 'copy')
            copies = [dict(actor='XComLevelActor_131', label=label, location=[-1728.0, -1100.0 + 300 * k, 0.0],
                           rotation=[0, 0, 0], generated=gen) for k, (label, gen) in enumerate(zip(copy['labels'], copy['generated']))
                      if gen and gen.get('kind') == 'model']
            out = case.root / 'out'
            m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Compiled', copies, assets=case.root / 'pins',
                                                         asset_cache=case.root / 'cache'))
            q = Package(out / 'Compiled.upk')
            sec = {c['label']: c['export'] for c in m['nativeCopies']['copies']}
            rec = {r['label']: r for r in m['nativeCopies']['generatedWalls']}
            broken, whole = model_breaks.describe(q, sec['Crate_copy1']), model_breaks.describe(q, sec['Crate_copy2'])
            self.assertNotEqual(broken['class'], 'XComDestructibleActor')
            self.assertEqual((broken['toughness'], broken['destroyed'], broken['damaged']), (None, [], []))
            self.assertEqual(whole['class'], 'XComDestructibleActor')
            self.assertNotIn('breaks', rec['Crate_copy1'])
            # (its mesh the wreck's, under the offset: not the whole one's, nor the breaking one's swapped wreck)
            mesh = rec['Crate_copy1']['meshName']
            self.assertTrue(mesh.startswith('Model_crate_wreck_'), mesh)
            self.assertNotEqual(mesh, rec['Crate_copy2']['breaks']['wreck']['name'])
            self.assertEqual(broken['mesh'], 'XComMapEdGeo.' + mesh)
            # (the weight, KB-138: forecast as the Build writes it, the one built broken a placement of the wreck under
            # the offset, the whole model's row its whole placement's; mesh for mesh as measured)
            import asset_weight
            import model_weight
            measured = {a['id']: a for a in model_weight.measure(out / 'Compiled.upk', m)['assets']}
            box = asset_weight.forecast_box(case.store, case.root / 'cache', fx.document(added=[
                placed('Crate_copy1', state='destroyed'), placed('Crate_copy2')]))
            rows = {r['id']: r for r in box['assets']}
            for aid in ('crate', 'crate-wreck'):
                meshes = sum(1 for e in measured[aid]['exports'] if e['kind'] == 'mesh' and not e.get('collision'))
                self.assertEqual(rows[aid]['meshes'], meshes, aid)
                self.assertLess(abs(rows[aid]['bytes']['mesh'] - measured[aid]['bytes']['mesh']),
                                measured[aid]['bytes']['mesh'] / 10, aid)
            self.assertEqual((rows['crate']['placements'], rows['crate-wreck']['placements']), (1, 1))
        finally:
            case.tearDown()

    def test_its_flags_are_kept_through_the_retype_over_what_its_donors_archetype_saves(self):
        # (F-894: a donor whose archetype saves bCanStepUpOn off, the fog pod's of URB_Bar: the floor the breaking copy's
        # flags write on its clone is not followed by the old archetype's value when the copy is retyped)
        import model_breaks
        import native_copy
        import piece_flags
        from package import Package
        case = BreakingModels('test_a_model_that_stays_whole_compiles_as_before')
        case.setUp()
        try:
            case.breaks(hitPoints=60, wreck=dict(asset='crate-wreck', revision=1))
            spec, report = case.compile([placed('Crate_copy1')])
            self.assertTrue(report['ok'], report['errors'])
            copy = next(o for o in spec['objects'] if o['type'] == 'copy')
            gen = next(g for g in copy['generated'] if g and g.get('kind') == 'model')
            self.assertTrue(gen['build']['roles']['floor'])
            donor = Package(str(BAR))
            fog = piece_flags.resolve(donor, donor.by_name[PL + 'XComLevelActor_10'])
            self.assertEqual((fog['raw']['bCanStepUpOn'], fog['source']['bCanStepUpOn']), (False, 'archetype'))
            out = case.root / 'out'
            m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Compiled', [
                dict(actor='XComLevelActor_10', label='Crate_copy1', location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                     generated=gen)], assets=case.root / 'pins', asset_cache=case.root / 'cache'))
            q = Package(out / 'Compiled.upk')
            sec = {c['label']: c['export'] for c in m['nativeCopies']['copies']}
            self.assertEqual(model_breaks.describe(q, sec['Crate_copy1'])['class'], 'XComDestructibleActor')
            r = piece_flags.resolve(q, sec['Crate_copy1'])
            self.assertEqual({k: (r['raw'][k], r['source'][k]) for k in ('bPathColliding', 'bCanStepUpOn')},
                             dict(bPathColliding=(True, 'actor'), bCanStepUpOn=(True, 'actor')))
            self.assertTrue(piece_flags.states('XComDestructibleActor', r['raw'])['floor'])
        finally:
            case.tearDown()

    def test_a_wreck_bound_to_a_material_from_pictures_is_built_and_weighed_with_it(self):
        # (stages B1 and L4a together: the wreck's slot is the material's instance on PROP_Objects, after the model's
        # own slot in the breaking model's Materials, and the material is weighed once, measured and forecast alike)
        import asset_weight
        import model_weight
        import native_copy
        from package import Package
        case = BreakingModels('test_a_model_that_stays_whole_compiles_as_before')
        case.setUp()
        try:
            sf.save_material(case.store, 'soot', name='Soot')
            w = case.store.load('model', 'crate-wreck')
            w['slots'][0]['material'] = dict(asset='soot', revision=1)
            case.store.save('model', 'crate-wreck', w, expected=w['revision'])
            case.breaks(hitPoints=50, wreck=dict(asset='crate-wreck', revision=2))
            spec, report = case.compile([placed('Crate_copy1')])
            self.assertTrue(report['ok'], report['errors'])
            copy = next(o for o in spec['objects'] if o['type'] == 'copy')
            copies = [dict(actor='XComLevelActor_131', label=label, location=[-1728.0, -1100.0, 0.0], rotation=[0, 0, 0],
                           generated=gen) for label, gen in zip(copy['labels'], copy['generated'])
                      if gen and gen.get('kind') == 'model']
            out = case.root / 'out'
            m = native_copy.build(native_copy.BuildState(str(BAR), out, 'Compiled', copies, assets=case.root / 'pins',
                                                         asset_cache=case.root / 'cache'))
            q = Package(out / 'Compiled.upk')
            sec = {c['label']: c['export'] for c in m['nativeCopies']['copies']}
            comp = q.own(sec['Crate_copy1'], 'StaticMeshComponent')
            names = [q.name(x) if x else None for x in q.refs(q.effective(comp, 'Materials'))]
            soot = [n for n in names if 'XMW_M_soot_' in str(n)]
            self.assertEqual(len(soot), 1, names)
            self.assertEqual(names.index(soot[0]), len(names) - 1)           # (the wreck's slot after the model's own)
            self.assertEqual(q.name(q.own(q.by_name[soot[0]], 'Parent')), 'GEN_MaterialParents.Master_Materials.PROP_Objects')
            measured = [a for a in model_weight.measure(out / 'Compiled.upk', m)['assets'] if a['id'] == 'soot']
            self.assertEqual([a['kind'] for a in measured], ['material'])
            box = asset_weight.forecast_box(case.store, case.root / 'cache', fx.document(added=[placed('Crate_copy1')]))
            row = next(r for r in box['assets'] if r['id'] == 'soot')
            self.assertEqual(row['kind'], 'material')
            self.assertEqual(row['bytes']['texture'], measured[0]['bytes']['texture'])
        finally:
            case.tearDown()


if __name__ == '__main__':
    unittest.main()
