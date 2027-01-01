"""A fetched project's general editing path (project_edits.py, change_ops.py, project_view.py, change_lists.py):
`mapmaker inspect` names what the working copy holds and writes nothing; `mapmaker patch apply` makes a change list on
the copy whole or not at all, tied to the copy's hash and named by its operation (a retry answers, a reused name with
other contents is a conflict, an apply cut short is finished once); each operation's rules, its refusal of an invalid
edit, and the unrelated parts of the document kept byte for byte on the saved file. Through mapmaker.main, as an agent
runs it, on a made-up depot fetched into a workspace (edit_fixtures.py) with a stand-in editor; no game install is
read."""
import json
from pathlib import Path
import re
import shutil
import unittest
from unittest import mock

import mapmaking_fixtures as fx
import edit_fixtures as ef
import spine_fixtures as sf
import change_lists
import map_runs
import patch_ops
import project_edits

P = ef.P
CRATE1, CRATE2 = '00000000-0000-4000-8000-000000000001', '00000000-0000-4000-8000-000000000002'
BLOCK, WALL = '00000000-0000-4000-8000-000000000003', '00000000-0000-4000-8000-000000000004'


class Editing(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, library=ef.library())
        self.folder, self.saved = ef.fetched(self.ws, self.stand)
        self.id = self.saved['id']

    def mm(self, *argv):
        with self.stand.serving():
            code, answer, err = sf.run_main(*argv, '--workspace', self.ws.root)
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err)
        return code, answer

    def apply(self, changes, operation='op-1', **more):
        value = changes if isinstance(changes, dict) else ef.change_list(self.ws, self.id, operation, changes, **more)
        return self.mm('patch', 'apply', 'depot', ef.write_list(self.home, value))

    def now(self):
        return ef.copy_now(self.ws, self.id)

    def codes(self, answer):
        return [f['code'] for f in answer['findings']]

    def puts(self):
        return len(self.stand.asked('PUT', '/projects/'))

    def files(self):
        """Every file of the workspace and its bytes: what a command that writes nothing leaves as it was."""
        return {str(p): p.read_bytes() for p in Path(self.ws.root).rglob('*') if p.is_file()}


class Inspect(Editing):
    def test_inspect_shows_when_a_destructible_disappears_and_delete_leaves_it_out(self):
        scene = ef.scene_data()
        actor = 'XComDestructibleActor_70'
        prop = next(o for o in scene['objects'] if o['actor'] == P + actor)
        prop['destruction'] = dict(kind='prop', states=dict(destroyed=dict(look='gone')))
        sf.write_scene(self.ws.cache, scene)
        target = 'base:' + actor
        code, answer = self.mm('inspect', 'depot', '--target', target)
        self.assertEqual(code, 0, answer)
        entry, = answer['data']['entries']
        self.assertEqual(entry['export']['destruction']['states']['destroyed']['look'], 'gone')
        self.assertNotIn('assembly', entry)
        self.assertIn('use delete for a standalone piece', change_lists.help_text())
        code, answer = self.apply([dict(op='delete', target=target)])
        self.assertEqual(code, 0, answer)
        code, answer = self.mm('inspect', 'depot', '--target', target)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['entries'][0]['status'], 'deleted')

    def test_it_names_every_thing_with_its_target_and_writes_nothing(self):
        before = self.files()
        code, answer = self.mm('inspect', 'depot')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.files(), before)
        _, data, sha = self.now()
        copy_ = answer['data']['copy']
        self.assertEqual((copy_['project'], copy_['revision'], copy_['sha256'], copy_['owner'], copy_['baseline']), (self.id, 1, sha, 'user', 1))
        entries = {e['target']: e for e in answer['data']['entries']}
        crate = entries['added:' + CRATE1]
        self.assertEqual((crate['location'], crate['group'], crate['outer']), ([109.37, 2789.5, -32.0], ef.CRATE_GROUP, ef.CRATE_GROUP))
        self.assertEqual(crate['tile'][:2], [round((109.37 - ef.ORIGIN[0]) / 96, 3), round((2789.5 - ef.ORIGIN[1]) / 96, 3)])
        fence = entries['base:XComDestructibleActor_71']
        self.assertEqual((fence['kind'], fence['name'], fence['status'], fence['outer']), ('piece', 'FenceSection', 'kept', ef.PAIR_GROUP))
        self.assertEqual(fence['box'], [-816.0, 3356.0, -32.0, -720.0, 3364.0, 88.0])
        self.assertIn('car of XComDestructibleActor_90 (2 parts)', entries['base:XComFracLevelActor_91']['assembly'])
        self.assertEqual(entries['added:' + BLOCK]['box'][:3], [-816.0, 3352.0, -44.0])
        self.assertEqual(entries['group:' + ef.CRATE_GROUP]['members'], ['added:' + CRATE1, 'added:' + CRATE2])
        self.assertEqual(entries['building:shed']['box'][3:], [240.0, 3696.0, 160.0])
        self.assertNotIn('base:XComLevelActor_60', entries)         # (deleted by the project: --all lists it)
        self.assertEqual(entries['mission:1']['kind'], 'mission')
        code, every = self.mm('inspect', 'depot', '--all')
        self.assertEqual({e['target']: e.get('status') for e in every['data']['entries']}['base:XComLevelActor_60'], 'deleted')
        self.assertIn(sha, answer['next'])

    def test_chain_link_offers_a_broader_filter_without_false_hits(self):
        code, answer = self.mm('inspect', 'depot', '--text', 'chain-link')
        self.assertEqual(code, 0, answer)
        self.assertFalse(answer['data']['entries'])
        self.assertIn('--text fence', answer['next'])

    def test_filters_by_kind_text_tiles_and_box_and_targets_in_full(self):
        def listed(*more):
            code, answer = self.mm('inspect', 'depot', *more)
            self.assertEqual(code, 0, answer)
            return sorted(e['target'] for e in answer['data']['entries'])
        self.assertEqual(listed('--kind', 'cover'), ['added:' + BLOCK])
        self.assertEqual(listed('--kind', 'spawn'), ['base:XComAlienPod_0', 'base:XComAlienPod_1'])
        self.assertEqual(listed('--text', 'XComDestructibleActor_70'), ['base:XComDestructibleActor_70'])
        self.assertEqual(listed('--text', 'eDaNbO'), ['base:XComDestructibleActor_90'])  # SedanBody
        self.assertEqual(listed('--text', 'fence', 'section'), ['base:XComDestructibleActor_70', 'base:XComDestructibleActor_71',
                                                                'base:XComDestructibleActor_72'])
        self.assertEqual(listed('--tiles', '2,10,3,10', '--kind', 'base'), ['base:XComDestructibleActor_70', 'base:XComDestructibleActor_71'])
        self.assertIn('added:' + CRATE1, listed('--box', '100,2780,-40,120,2800,0'))
        self.assertNotIn('added:' + CRATE2, listed('--box', '100,2780,-40,120,2800,0'))
        code, answer = self.mm('inspect', 'depot', '--target', 'added:' + CRATE1, '--target', 'base:XComDestructibleActor_70')
        self.assertEqual(answer['data']['records'][0]['actor'], P + 'XComLevelActor_7_copy1')
        self.assertIsNone(answer['data']['records'][1])      # (the map's own, unchanged: the project has no record of it)
        code, answer = self.mm('inspect', 'depot', '--target', 'group:c0000000')
        self.assertEqual((code, answer['data']['code']), (1, 'ambiguous'))
        code, answer = self.mm('inspect', 'depot', '--kind', 'pieces')
        self.assertEqual(code, 2)

    def test_a_target_is_read_whole_with_its_record_and_why_it_has_no_box(self):
        before = self.files()
        code, answer = self.mm('inspect', 'depot', '--target', 'added:' + BLOCK, '--target', 'base:PointLight_5',
                               '--target', 'base:XComDestructibleActor_70', '--target', 'added:' + CRATE1)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.files(), before)
        block, light, fence, crate = answer['data']['entries']
        # in the data: the project's record of each, and a base thing's record in the map's export
        self.assertEqual((block['record']['cover'], block['record']['template']), (dict(type='low', size=[192, 16], heights=[-12, 84]),
                                                                                    dict(kind='cover', version=2)))
        self.assertEqual((light['record'], light['export']['brightness'], fence['export']['actorClass']), (None, 2.0, 'XComDestructibleActor'))
        self.assertIsNone(crate['export'])
        # in words: each record as JSON, a base thing's export with its mesh by name, and why a copy has no box
        said = {(f['code'], f.get('where')): f['message'] for f in answer['findings']}
        self.assertIn('the project\'s record of it: {"id": "%s"' % BLOCK, said[('record', 'added:' + BLOCK)])
        self.assertIn('"cover": {"type": "low", "size": [192, 16], "heights": [-12, 84]}', said[('record', 'added:' + BLOCK)])
        self.assertIn('"brightness": 2.0', said[('export', 'base:PointLight_5')])
        self.assertIn('the project keeps no record of it', said[('export', 'base:XComDestructibleActor_70')])
        self.assertIn('"mesh": "Fences.Meshes.FenceSection"', said[('export', 'base:XComDestructibleActor_70')])
        self.assertNotIn('"matrix"', said[('export', 'base:XComDestructibleActor_70')])
        self.assertIsNone(crate.get('box'))
        self.assertEqual(said[('no-box', 'added:' + CRATE1)], 'no box in the world: its donor map %s is not prepared here: mapmaker '
                                                                'prepare %s gives its box' % (sf.OTHER, sf.OTHER))
        self.assertEqual(crate['boxWhy'], 'its donor map %s is not prepared here: mapmaker prepare %s gives its box' % (sf.OTHER, sf.OTHER))
        # its sections' materials, slot by slot (what the page's eyedropper takes from a section clicked; a key the
        # export's table lacks named as none)
        self.assertEqual(fence['slots'], [dict(slot=0, material='Fences.Materials.Chainlink'), dict(slot=1, material='Fences.Materials.Post'),
                                          dict(slot=2, material=None)])
        self.assertEqual(said[('slots', 'base:XComDestructibleActor_70')],
                         "its sections' materials, slot by slot: 0 Fences.Materials.Chainlink; 1 Fences.Materials.Post; 2 (none)")
        self.assertEqual((light['slots'], block['slots']), ([], []))
        # a record past the words' bound is cut, saying how much more --json gives
        cut = project_edits.bounded(dict(a='x' * 2000))
        self.assertTrue(cut.endswith(' ... (%d characters more: --json gives it whole)' % (2009 - project_edits.RECORD_SHOWN)), cut[-60:])

    def test_without_the_maps_export_its_own_things_are_skipped_and_said(self):
        for path in Path(self.ws.cache).rglob('scene.json'):
            path.unlink()
        code, answer = self.mm('inspect', 'depot')
        self.assertEqual(code, 0, answer)
        self.assertIn('no-export', [f['code'] for f in answer['findings'] if f['level'] == 'skipped'])
        self.assertFalse([e for e in answer['data']['entries'] if e['part'] == 'base'])
        self.assertIn('added:' + CRATE1, [e['target'] for e in answer['data']['entries']])
        self.assertIn('mapmaker prepare', answer['next'])


class Durability(Editing):
    PROP = 'base:XComDestructibleActor_70'

    def setUp(self):
        super().setUp()
        data = ef.scene_data()
        by = {o['actor']: o for o in data['objects']}
        by[P + 'XComDestructibleActor_70']['destruction'] = dict(kind='prop', health=3, defaulted=True)
        by[P + 'XComDestructibleActor_80']['destruction'] = dict(kind='prop', health=90, flags=['bFragile'])
        by[P + 'XComFracLevelActor_91']['destruction'] = dict(kind='fracture', health=10, flags=['bFragile'])
        for cls, n, damage in [('XComInteractiveLevelActor', 1, dict(kind='prop', health=5, flags=['bInvincible'])),
                               ('XComCollectible', 2, dict(kind='prop', health=3)),
                               ('XComFracLevelActor', 3, dict(kind='fracture', toughness=None, health=None)),
                               ('XComDecoFracLevelActor', 4, dict(kind='fracture', toughness='Glass', health=8, flags=['bInvincible'])),
                               ('XComDestructibleActor', 5, dict(kind='prop', toughness='Imported', health=None))]:
            data['objects'].append(sf.placed('%s_%d' % (cls, n), '10', cls, (0, 0, 0), destruction=damage))
        sf.write_scene(self.ws.cache, data)

    def inspect(self, *targets):
        code, answer = self.mm('inspect', 'depot', *(arg for t in targets for arg in ('--target', t)))
        self.assertEqual(code, 0, answer)
        return answer['data']['entries']

    def test_durability_defaults_per_prop_or_fragment(self):
        entries = self.inspect(self.PROP, 'base:XComInteractiveLevelActor_1', 'base:XComFracLevelActor_91',
                               'base:XComFracLevelActor_3', 'base:XComDecoFracLevelActor_4', 'base:XComDestructibleActor_5')
        self.assertEqual([e['defaultDurability'] for e in entries], [3, 'indestructible', 1, 1, 8, None])
        self.assertTrue(all(e['durability'] == 'default' and e['effectiveDurability'] == e['defaultDurability'] for e in entries))
        self.assertIn('defaultDurability', change_lists.help_text())

    def test_durability_patch_and_reset_leave_other_settings_in_place(self):
        glass = 'base:XComFracLevelActor_91'
        code, answer = self.apply([dict(op='flags', target=self.PROP, flags={'cover': False}),
                                   dict(op='durability', target=self.PROP, value=45, was=dict(defaultDurability=3)),
                                   dict(op='durability', target=glass, value='indestructible'),
                                   dict(op='add', ref='gate', piece='FenceGate', tile=[8, 12], durability=2147483647),
                                   dict(op='slab', ref='roof', look='Concrete Floor', at=[0, 3200, 160], size=[192, 96], durability=1),
                                   dict(op='durability', target='added:' + WALL, value='indestructible')])
        self.assertEqual(code, 0, answer)
        refs = answer['data']['refs']
        targets = [self.PROP, glass, refs['gate'], refs['roof'], 'added:' + WALL]
        entries = self.inspect(*targets)
        for e, value, default in zip(entries, [45, 'indestructible', 2147483647, 1, 'indestructible'],
                                     [3, 1, 90, 'indestructible', None]):
            self.assertEqual((e['record']['durability'], e['durability'], e['effectiveDurability']), (value, value, value))
            self.assertEqual(e['defaultDurability'], default)
        roof = entries[3]['record']['generated']
        self.assertNotIn('breaksInBattle', roof)
        self.assertIsNone(ef.override_of(self.now()[0], 'XComDestructibleActor_90'))
        code, answer = self.apply([dict(op='durability', target=t, value='default') for t in targets], 'restore')
        self.assertEqual(code, 0, answer)
        reset = self.inspect(*targets)
        self.assertTrue(all('durability' not in (e['record'] or {}) and e['durability'] == 'default' for e in reset))
        self.assertEqual(reset[0]['flags'], {'cover': False})
        self.assertIsNone(reset[1]['record'])
        self.assertEqual(reset[3]['record']['generated'], roof)
        self.assertEqual(reset[3]['effectiveDurability'], 'indestructible')

    def test_durability_refusals_do_not_save_any_part_of_the_list(self):
        original = self.now()[1]
        bad = [dict(op='durability', target=self.PROP, value=v) for v in (None, True, 0, 2147483648, 1.5, '10', 'custom')]
        bad += [dict(op='durability', target=t, value=10) for t in
                ('base:XComCollectible_2', 'base:XComLevelActor_2', 'added:' + BLOCK, 'added:' + CRATE1)]
        for change in bad:
            with self.subTest(change=change):
                code, answer = self.apply([dict(op='durability', target=self.PROP, value=42), change])
                self.assertNotEqual(code, 0, answer)
                self.assertEqual(self.now()[1], original)


class FindingPieces(Editing):
    """`inspect --text` finds a copy by the piece it copies: two chain-link fences the user copied from another map,
    named after their source actors (XComDestructibleActor_1), found by their mesh (Urb_PG_FencingD) and archetype once
    that map is prepared here, said where it is not, and by the generator's tag where a generation kept one."""

    GARAGE = 'URB_Garage'
    MESH = 'URB_ParkingGarage.Meshes.Urb_PG_FencingD'

    def setUp(self):
        super().setUp()
        data = sf.scene_data(name=self.GARAGE, sha=sf.sha256(self.GARAGE.encode()))
        data['meshes']['20'] = dict(name=self.MESH, bounds=[0, 0, 60, 96, 4, 60, 100])
        data['objects'].append(sf.placed('XComDestructibleActor_1', '20', 'XComDestructibleActor', (500, 500, 0),
                                         archetype='URB_ParkingGarage.Archetypes.ARC_Urb_PG_FencingD'))
        self.export = sf.write_scene(self.ws.cache, data)
        # the user's two copies of it, made in their editor
        doc = self.stand.projects.store.load(self.id)
        for serial, x in ((9, -400), (10, -304)):
            doc['added'].append(ef.crate(serial, [x, 3000, -32], actor=P + 'XComDestructibleActor_1_copy%d' % serial,
                                         components=[P + 'XComDestructibleActor_1.StaticMeshComponent_0'],
                                         **{'from': dict(package=self.GARAGE, level='base', actor=P + 'XComDestructibleActor_1')}))
        doc['nextSerial'] = 10
        self.stand.projects.store.save(self.id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
        self.copies = ['added:00000000-0000-4000-8000-%012d' % n for n in (9, 10)]

    def test_a_copy_is_found_by_the_mesh_and_archetype_it_copies(self):
        for words in (['fence'], ['fences'], ['PG_FencingD'], ['ARC_Urb_PG']):
            with self.subTest(words=words):
                code, answer = self.mm('inspect', 'depot', '--text', *words)
                self.assertEqual(code, 0, answer)
                found = [e['target'] for e in answer['data']['entries'] if e['part'] == 'added']
                self.assertEqual(found, self.copies)
        entry = next(e for e in answer['data']['entries'] if e['target'] == self.copies[0])
        self.assertEqual((entry['mesh'], entry['archetype'], entry['name']),
                         ('Urb_PG_FencingD', 'URB_ParkingGarage.Archetypes.ARC_Urb_PG_FencingD', '%s:XComDestructibleActor_1' % self.GARAGE))
        # each row shows the mesh beside the map and actor it copies
        rows = [l for l in ef.text_of(answer) if l.startswith('  [thing] ')]
        self.assertTrue(rows[0].startswith('  [thing] %s piece Urb_PG_FencingD %s:XComDestructibleActor_1 at (-400, 3000, -32)'
                                           % (self.copies[0], self.GARAGE)), rows)
        # the base map's own fence sections are found as before, the crates are not
        code, answer = self.mm('inspect', 'depot', '--text', 'fence')
        self.assertEqual(sorted(e['target'] for e in answer['data']['entries'] if e['part'] == 'base'),
                         ['base:XComDestructibleActor_%d' % n for n in (70, 71, 72, 80)])

    def test_a_copy_of_a_map_not_prepared_here_is_said_and_found_by_its_sources_name(self):
        shutil.rmtree(self.export.parent)
        code, answer = self.mm('inspect', 'depot', '--text', 'fence')
        self.assertEqual(code, 0, answer)
        self.assertFalse([e for e in answer['data']['entries'] if e['part'] == 'added'])
        said = next(f for f in answer['findings'] if f['code'] == 'donor-unprepared')
        self.assertEqual(said['level'], 'skipped')
        self.assertIn('URB_Garage: 2', said['message'])
        self.assertIn('mapmaker prepare URB_Garage', said['message'])
        # its box is said to need the map too
        code, answer = self.mm('inspect', 'depot', '--target', self.copies[0])
        self.assertEqual(answer['data']['entries'][0]['boxWhy'], 'its donor map URB_Garage is not prepared here: mapmaker prepare '
                                                                 'URB_Garage gives its box')
        # what the map's sources.json found the piece by stands in for its mesh
        map_runs.write_json(self.folder.sources_file, dict(version=1, lighter={}, sources={'ChainLinkFence': dict(
            library=dict(key='k', name='ChainLinkFence', kind='Fence'), parts=[dict(package=self.GARAGE, actor=P + 'XComDestructibleActor_1')])}))
        code, answer = self.mm('inspect', 'depot', '--text', 'chainlink')
        self.assertEqual([e['target'] for e in answer['data']['entries']], self.copies)
        said = next(f for f in answer['findings'] if f['code'] == 'donor-unprepared')      # (the crates' map, not prepared either)
        self.assertNotIn(self.GARAGE, said['message'])

    def test_the_generators_tags_where_a_generation_kept_them(self):
        run = self.folder.new_run().keep_project(self.stand.projects.store.load(self.id))
        run.keep_json('tags.json', {P + 'XComDestructibleActor_1_copy9': 'west fence'})
        code, answer = self.mm('inspect', 'depot', '--text', 'west', 'fence')
        self.assertEqual([e['target'] for e in answer['data']['entries']], self.copies[:1])
        self.assertEqual(answer['data']['entries'][0]['tag'], 'west fence')
        self.assertIn('(west fence)', '\n'.join(ef.text_of(answer)))


class Acceptance(Editing):
    """Fence sections replaced with a gate; the off-grid crate nearby and its group unchanged."""

    GATE = [dict(op='replace', targets=['base:XComDestructibleActor_71', 'base:XComDestructibleActor_72'],
                 **{'with': [dict(ref='gate', piece='FenceGate', **{'as': 'base:XComDestructibleActor_71'})]}),
            dict(op='pair-cover', block='added:' + BLOCK, pieces=['ref:gate'])]

    def test_fence_sections_replaced_by_a_gate_and_the_crate_kept(self):
        before, before_data, before_sha = self.now()
        code, answer = self.apply(self.GATE, 'west-gate')
        self.assertEqual(code, 0, answer)
        after, after_data, after_sha = self.now()
        self.assertEqual((answer['revision'], after['revision'], self.puts()), (2, 2, 1))
        # the sections deleted as the editor deletes them, the map's other deletion kept
        self.assertTrue(all(ef.override_of(after, a)['deleted'] for a in ('XComDestructibleActor_71', 'XComDestructibleActor_72', 'XComLevelActor_60')))
        # the gate where the first section stood, a copy of the library's gate with an id and a name of the list's own
        gate = ef.by_actor(after, 'XComDestructibleActor_80_copy5')
        self.assertEqual((gate['location'], gate['rotation'], gate['from']['actor']), ([-768.0, 3360.0, -32.0], [0, 0, 0], P + 'XComDestructibleActor_80'))
        self.assertEqual(answer['data']['refs'], {'gate': 'added:%s' % gate['id']})
        self.assertEqual(after['nextSerial'], 5)
        # the cover block breaks with the gate now, in a group of its own
        pair = [g for g in after['groups'] if g['breakTogether']]
        self.assertEqual([sorted(m['added'] for m in g['members']) for g in pair], [[P + 'CoverBlock_copy3', gate['actor']]])
        # the crate off the grid and its group, the other records and every unrelated part, byte for byte
        for short in ('XComLevelActor_7_copy1', 'XComLevelActor_7_copy2', 'CoverBlock_copy3', 'XComLevelActor_31_copy4'):
            self.assertEqual(json.dumps(ef.by_actor(after, short)), json.dumps(ef.by_actor(before, short)))
        self.assertEqual(ef.by_actor(after, 'XComLevelActor_7_copy1')['location'], [109.37, 2789.5, -32.0])
        self.assertEqual([g for g in after['groups'] if g['id'] == ef.CRATE_GROUP], [g for g in before['groups'] if g['id'] == ef.CRATE_GROUP])
        self.assertEqual(ef.unrelated(after, ('added', 'overrides', 'groups', 'nextSerial')),
                         ef.unrelated(before, ('added', 'overrides', 'groups', 'nextSerial')))
        for key in ('created', 'output', 'view', 'picture', 'futureField', 'missions', 'landingZones', 'buildings'):
            self.assertIn('"%s": %s' % (key, json.dumps(before[key], indent=1, ensure_ascii=False).replace('\n', '\n ')), after_data.decode('utf-8'))
        # the run keeps the copy before (its bytes), the list, the candidate, the saved file (its bytes) and the whole diff
        run = self.folder.run(answer['run'])
        self.assertEqual(run.path('before.json').read_bytes(), before_data)
        self.assertEqual(run.saved_bytes(), after_data)
        self.assertEqual(map_runs.read_json(run.path('changes.json'))['operation'], 'west-gate')
        self.assertEqual(map_runs.read_json(run.path('diff.json'))['changes'], patch_ops.diff(before, after)['changes'])
        kept = map_runs.read_json(self.folder.folder / 'edits' / 'west-gate.json')
        self.assertEqual((kept['state'], kept['before']['sha256'], kept['after']['sha256']), ('done', before_sha, after_sha))
        # (the put it names asks the editor the map came from, never the main one in its place)
        self.assertIn('mapmaker put depot --editor http://127.0.0.1:8797 ', answer['next'])
        self.assertIn('mapmaker review depot', answer['next'])

    def test_the_skills_worked_list_does_what_it_says(self):
        page = (fx.REPO / 'tools' / 'mapmaking' / 'skill' / 'references' / 'editing-a-project.md').read_text(encoding='utf-8')
        value = json.loads(re.search(r'<!-- changes -->\s*```json\n(.*?)```', page, re.S).group(1))
        document, _, sha = self.now()
        value.update(project=self.id, copy=dict(sha256=sha, revision=document['revision']))
        code, answer = self.apply(value)
        self.assertEqual(code, 0, answer)
        after = self.now()[0]
        self.assertEqual(ef.by_actor(after, 'XComLevelActor_7_copy1')['location'], [119.87, 2789.5, -32.0])
        self.assertEqual(ef.by_actor(after, 'XComDestructibleActor_80_copy5')['location'], [-768.0, 3360.0, -32.0])
        self.assertEqual(sorted(answer['data']['refs']), ['gate'])

    def test_the_same_gate_without_the_cover_block_paired_again_is_refused(self):
        _, data, _ = self.now()
        code, answer = self.apply(self.GATE[:1], 'gate-alone')
        self.assertEqual((code, answer['data']['code']), (1, 'cover-left'), answer)
        self.assertIn('CoverBlock_copy3', answer['summary'])
        self.assertEqual(self.now()[1], data)
        code, answer = self.apply([dict(self.GATE[0], keepCover=True)], 'gate-keeps-cover')
        self.assertEqual(code, 0, answer)


class Acceptance7b(Editing):
    """The plan's case for lights, made pieces and prefabs: two lights added, an opening of a made wall moved and a
    saved prefab pasted, in one list; the copy read again holds each as the editor would."""

    def setUp(self):
        super().setUp()
        self.prefab = ef.prefab(self.ws)
        ef.serve_pastes(self.stand, self.ws, self.id, ['dock', 'dock-again'])

    CHANGES = [dict(op='light', ref='lamp', at=[-480, 2900, 200], color=[255, 210, 160], brightness=2.5, radius=700, falloffExponent=0.5),
               dict(op='light', ref='spot', kind='spot', at=[-300, 2900, 320], pitch=-60, deg=90, outerConeAngle=30),
               dict(op='opening', target='added:' + WALL, index=0, by=[48, 0]),
               dict(op='paste', ref='dock', prefab='Loading Dock', tile=[20, 20])]

    def test_lights_an_opening_and_a_prefab_reopen_as_made(self):
        before, data, _ = self.now()
        page = ef.PastingPage(self.ws)
        with mock.patch.object(project_edits, 'page_session', page):
            code, answer = self.apply(self.CHANGES, 'dock')
        self.assertEqual(code, 0, answer)
        after, _, _ = self.now()                   # (the copy read again from its file)
        refs = answer['data']['refs']
        lamp = next(r for r in after['added'] if 'added:' + r['id'] == refs['lamp'])
        spot = next(r for r in after['added'] if 'added:' + r['id'] == refs['spot'])
        self.assertEqual((lamp['template'], lamp['location'], lamp['light']),
                         (dict(kind='point', version=1), [-480, 2900, 200],
                          dict(color=[255, 210, 160], brightness=2.5, radius=700, falloffExponent=0.5, enabled=True)))
        self.assertEqual((spot['template']['kind'], spot['rotation'], spot['light']['outerConeAngle'], spot['light']['innerConeAngle']),
                         ('spot', [-10923, 16384, 0], 30, 0.0))
        self.assertTrue(lamp['actor'].endswith('PointLight_copy5') and spot['actor'].endswith('SpotLight_copy6'))
        # the opening moved along the wall, the rest of the wall as it was
        wall = ef.by_actor(after, 'XComLevelActor_31_copy4')
        self.assertEqual(wall['generated']['wall']['openings'], [dict(x0=144, x1=240, z0=0, z1=200)])
        old_wall = ef.by_actor(before, 'XComLevelActor_31_copy4')
        self.assertEqual({k: v for k, v in wall['generated']['wall'].items() if k != 'openings'},
                         {k: v for k, v in old_wall['generated']['wall'].items() if k != 'openings'})
        # the prefab: every piece where the paste put it, the made wall in its own look (its material), the building
        # (the cutaway's floors) and all of it in one group of the prefab
        corner = [ef.ORIGIN[0] + 96 * 20, ef.ORIGIN[1] + 96 * 20, ef.ORIGIN[2]]
        group = next(g for g in after['groups'] if 'group:' + g['id'] == refs['dock'])
        self.assertEqual(group['prefab']['id'], self.prefab['id'])
        pasted = [r for r in after['added'] if dict(added=r['actor']) in group['members']]
        self.assertEqual(len(pasted), len(self.prefab['pieces']))
        self.assertEqual(sorted(r['location'] for r in pasted),
                         sorted([corner[k] + piece['location'][k] for k in range(3)] for piece in self.prefab['pieces']))
        made_wall = next(r for r in pasted if r.get('generated'))
        self.assertEqual(made_wall['generated']['wall']['look']['mesh'], 'Looks.Meshes.BrickWall256B')
        building = next(b for b in after['buildings'] if b['id'] not in {b['id'] for b in before['buildings']})
        self.assertIn(dict(building=building['id']), group['members'])
        self.assertEqual(building['floors'][0]['boxes'], [[corner[k % 3] + v for k, v in enumerate(box)]
                                                         for box in self.prefab['buildings'][0]['floors'][0]['boxes']])
        self.assertEqual(after['nextSerial'], 9)
        # the rest of the copy byte for byte, and nothing left of the disposable copy the page pasted into
        self.assertEqual(ef.unrelated(after, ('added', 'groups', 'buildings', 'nextSerial')), ef.unrelated(before, ('added', 'groups', 'buildings', 'nextSerial')))
        self.assertEqual([p.name for p in Path(self.ws.projects).glob('*.json')], [ef.ws_file(self.ws, self.id).name])
        self.assertEqual(page.opened, [dict(map=ef.MAP, project=project_edits.scratch_id(self.id, 'dock', 1))])
        self.assertFalse((Path(self.ws.projects) / '.workshop' / project_edits.scratch_id(self.id, 'dock', 1)).exists())
        # inspect reads it back: the building and the pieces in the prefab's group
        code, seen = self.mm('inspect', 'depot', '--kind', 'building')
        self.assertEqual(code, 0, seen)
        self.assertEqual({e['target']: e.get('group') for e in seen['data']['entries']},
                         {'building:shed': None, 'building:%s' % building['id']: group['id']})

    def test_records_the_pages_save_tidies_are_kept_as_they_were_and_said(self):
        with mock.patch.object(project_edits, 'page_session', ef.PastingPage(self.ws, tidies=True)):
            code, answer = self.apply([self.CHANGES[3]], 'dock')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.by_actor(self.now()[0], 'XComLevelActor_7_copy1')['location'], [109.37, 2789.5, -32.0])
        said = [f['message'] for f in answer['findings'] if f['level'] == 'warning']
        self.assertTrue(any('XComLevelActor_7_copy1 (location)' in m and 'keeps them as they were' in m for m in said), said)

    def test_a_paste_the_page_leaves_short_keeps_nothing_and_no_copy(self):
        _, data, _ = self.now()
        with mock.patch.object(project_edits, 'page_session', ef.PastingPage(self.ws, left=1)):
            code, answer = self.apply(self.CHANGES, 'dock-again')
        self.assertEqual((code, answer['data']['code']), (1, 'paste-left-out'), answer)
        self.assertIn('changes[3] paste', answer['summary'])
        self.assertEqual(self.now()[1], data)
        self.assertEqual([p.name for p in Path(self.ws.projects).glob('*.json')], [ef.ws_file(self.ws, self.id).name])


class CoverBlocks(Editing):
    """A blocker behind the whole fence (a block of its own, in no group), as a trial found on a real map: added, cut
    so a gate in the middle section opens its tile (shortened to the first section, the rest a new blocker), sized,
    retyped and deleted; each through patch apply, held to the compiler's rule for a block, the rest of the copy as it
    was."""

    BEHIND = ef.FENCE_Y + 4                     # the blocker's near side, just behind the sections (4 units thick)
    LEFT = ef.tile_x(2) - 48                    # the fence's first section's west side

    def add_blocker(self, **more):
        change = dict(op='cover', ref='blocker', kind='block', at=[self.LEFT, self.BEHIND, ef.ORIGIN[2]], size=[288, 12], **more)
        code, answer = self.apply([change], 'blocker')
        self.assertEqual(code, 0, answer)
        return answer['data']['refs']['blocker']

    def test_cover_split_preserves_yaw_and_rejects_short_segments(self):
        target = self.add_blocker(deg=90)
        original = self.now()[1]
        change = dict(op='cover-split', target=target, at=7.9, axis='x', gap=24, ref='end')
        self.assertNotEqual(self.apply([change], 'tiny')[0], 0)
        self.assertEqual(self.now()[1], original)
        code, answer = self.apply([dict(change, at=8.25)], 'split')
        self.assertEqual(code, 0, answer)
        blocks = [o for o in self.now()[0]['added'] if (o.get('cover') or {}).get('type') == 'block']
        self.assertEqual([o['cover']['size'] for o in blocks], [[8.25, 12], [255.75, 12]])
        self.assertEqual(blocks[0]['rotation'], blocks[1]['rotation'])
        self.assertAlmostEqual(blocks[1]['location'][1] - blocks[0]['location'][1], 32.25)
        code, answer = self.apply([dict(change, target=answer['data']['refs']['end'], at=101, gap=0)], 'snap', snap='tile')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.by_actor(self.now()[0], 'Blocker_copy6')['cover']['size'][0], 96)

    def test_a_blocker_is_added_as_d_cover_makes_one_and_inspect_shows_its_kind_and_box(self):
        before = self.now()[0]
        target = self.add_blocker()
        after = self.now()[0]
        made = ef.by_actor(after, 'Blocker_copy5')
        self.assertEqual(target, 'added:' + made['id'])
        self.assertEqual({k: made[k] for k in ('template', 'cover', 'location', 'rotation')},
                         dict(template=dict(kind='cover', version=2), cover=dict(type='block', size=[288, 12], heights=[-12.0, 96.0]),
                              location=[self.LEFT, self.BEHIND, ef.ORIGIN[2]], rotation=[0, 0, 0]))
        self.assertEqual(ef.unrelated(after, ('added', 'nextSerial')), ef.unrelated(before, ('added', 'nextSerial')))
        self.assertEqual([r for r in after['added'] if r is not made], before['added'])
        code, seen = self.mm('inspect', 'depot', '--kind', 'cover')
        entries = {e['target']: e for e in seen['data']['entries']}
        self.assertEqual(entries[target]['cover'], dict(type='block', size=[288, 12], heights=[-12.0, 96.0]))
        self.assertEqual(entries[target]['box'], [self.LEFT, self.BEHIND, -44.0, self.LEFT + 288, self.BEHIND + 12, 64.0])
        self.assertEqual(entries['added:' + BLOCK]['cover'], dict(type='low', size=[192, 16], heights=[-12, 84]))
        words = '\n'.join(ef.text_of(seen))
        self.assertIn('%s cover block blocker (no cover) 288 x 12 units, -12 to 96 about its floor at' % target, words)
        self.assertIn('added:%s cover block low cover 192 x 16 units, -12 to 84 about its floor at' % BLOCK, words)

    def test_a_gate_in_a_fence_with_a_blocker_behind_it(self):
        """The skill's case: the middle section becomes a gate, the low block that broke with it pairs with the gate, and
        the blocker behind the fence is cut so the gate's tile is open: the list the skill page shows."""
        self.add_blocker()
        before, _, _ = self.now()
        page = (fx.REPO / 'tools' / 'mapmaking' / 'skill' / 'references' / 'editing-a-project.md').read_text(encoding='utf-8')
        lists = [json.loads(m.group(1)) for m in re.finditer(r'<!-- changes -->\s*```json\n(.*?)```', page, re.S)]
        value = next(v for v in lists if v['operation'] == 'gate-in-blocked-fence')
        value.update(project=self.id, copy=dict(sha256=self.now()[2], revision=before['revision']))
        code, answer = self.apply(value)
        self.assertEqual(code, 0, answer)
        after = self.now()[0]
        # the blocker now behind the first section alone, where it stood; the rest of it a blocker of its own past the gate
        first, rest = ef.by_actor(after, 'Blocker_copy5'), ef.by_actor(after, 'Blocker_copy7')
        self.assertEqual((first['location'], first['cover']), ([self.LEFT, self.BEHIND, ef.ORIGIN[2]], dict(type='block', size=[96, 12], heights=[-12.0, 96.0])))
        self.assertEqual((rest['location'], rest['cover'], rest['template']),
                         ([self.LEFT + 192, self.BEHIND, ef.ORIGIN[2]], dict(type='block', size=[96, 12], heights=[-12.0, 96.0]),
                          dict(kind='cover', version=2)))
        self.assertEqual({k: v for k, v in first.items() if k != 'cover'}, {k: v for k, v in ef.by_actor(before, 'Blocker_copy5').items() if k != 'cover'})
        gate = ef.by_actor(after, 'XComDestructibleActor_80_copy6')
        self.assertEqual(gate['location'], [ef.tile_x(3), ef.FENCE_Y, ef.ORIGIN[2]])
        # nothing blocks the gate's tile edge: the blockers' boxes end at its sides
        code, seen = self.mm('inspect', 'depot', '--kind', 'cover', '--tiles', '3,10,3,10')
        self.assertEqual([e['target'] for e in seen['data']['entries'] if e['cover']['type'] == 'block'], [])
        # the crates, the made wall and the low block's numbers byte for byte; every other part of the copy as it was
        for short in ('XComLevelActor_7_copy1', 'XComLevelActor_7_copy2', 'CoverBlock_copy3', 'XComLevelActor_31_copy4'):
            self.assertEqual(json.dumps(ef.by_actor(after, short)), json.dumps(ef.by_actor(before, short)))
        self.assertEqual(ef.unrelated(after, ('added', 'overrides', 'groups', 'nextSerial')),
                         ef.unrelated(before, ('added', 'overrides', 'groups', 'nextSerial')))

    def test_sizes_kinds_snap_and_delete(self):
        target = self.add_blocker()
        # its kind: a blocker made low cover takes low cover's top (the editor's retype), its version kept
        code, answer = self.apply([dict(op='cover-set', target='added:' + BLOCK, kind='high')], 'high')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.by_actor(self.now()[0], 'CoverBlock_copy3')['cover'], dict(type='high', size=[192, 16], heights=[-12, 96]))
        # with snap fine a side moves in steps of 24 from where it stood, and the step is said
        code, answer = self.apply([dict(op='cover-set', target=target, size=[100, 12], was=dict(cover=dict(type='block', size=[288, 12], heights=[-12, 96])))],
                                  'fine', snap='fine')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.by_actor(self.now()[0], 'Blocker_copy5')['cover']['size'], [96, 12])
        self.assertIn('size x 96 in place of 100 (snap fine)', ' '.join(f['message'] for f in answer['findings'] if f['code'] == 'snapped'))
        # off: as given, heights too
        code, answer = self.apply([dict(op='cover-set', target=target, size=[100.5, 12], heights=[-12, 80.25])], 'off')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.by_actor(self.now()[0], 'Blocker_copy5')['cover'], dict(type='block', size=[100.5, 12], heights=[-12, 80.25]))
        # a block turned off the grid's lines takes a size, not a box in the world
        code, answer = self.apply([dict(op='cover', ref='slant', kind='low', at=[0, 3000, -32], size=[96, 24], deg=30),
                                   dict(op='cover-set', target='ref:slant', box=[0, 3000, -44, 96, 3024, 72])], 'slant')
        self.assertEqual((code, answer['data']['code']), (1, 'cover-turned'), answer)
        # deleted as the editor deletes it; a block paired with pieces leaves its group (the pieces stay in it)
        code, answer = self.apply([dict(op='delete', target=target), dict(op='delete', target='added:' + BLOCK)], 'gone')
        self.assertEqual(code, 0, answer)
        after = self.now()[0]
        self.assertFalse([r for r in after['added'] if r['actor'].endswith(('Blocker_copy5', 'CoverBlock_copy3'))])
        self.assertEqual([sorted(m['actor'].rsplit('.', 1)[1] for m in g['members']) for g in after['groups'] if g['id'] == ef.PAIR_GROUP],
                         [['XComDestructibleActor_71', 'XComDestructibleActor_72']])

    def test_a_block_the_compiler_refuses_is_not_saved_and_its_other_fields_are_kept(self):
        target = self.add_blocker()
        # a field of the record this tool does not know, as a later editor might write one
        doc = self.stand.projects.store.load(self.id)
        next(r for r in doc['added'] if r['actor'].endswith('Blocker_copy5'))['laterField'] = dict(kept=True)
        self.stand.projects.store.save(self.id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
        _, data, _ = self.now()
        for name, change, finding in (
                ('no size', dict(op='cover-set', target=target, size=[0, 12]), 'bad-cover'),
                ('too long', dict(op='cover-set', target=target, size=[128 * 96 + 1, 12]), 'bad-cover'),
                ('upside down', dict(op='cover-set', target=target, heights=[96, -12]), 'bad-cover'),
                ('a box upside down', dict(op='cover-set', target=target, box=[0, 0, 64, 96, 12, -44]), 'bad-cover'),
                ('a floor of a block', dict(op='cover-set', target=target, kind='floor'), 'bad-cover'),
                ('a floor with heights', dict(op='cover', kind='floor', at=[0, 3000, -32], size=[96, 96], heights=[-12, 84]), 'bad-cover'),
                ('no such kind', dict(op='cover', kind='full', at=[0, 3000, -32], size=[96, 96]), 'bad-cover'),
                ('not a block', dict(op='cover-set', target='added:' + WALL, size=[96, 12]), 'not-cover'),
                ('nothing asked', dict(op='cover-set', target=target), 'usage'),
                ('sized as a copy', dict(op='resize', target=target, sizeBy=[2, 1, 1]), 'not-sizable')):
            with self.subTest(name):
                code, answer = self.apply([change], 'bad-' + name.replace(' ', '-'))
                self.assertEqual((code, answer['data']['code']), (2 if finding == 'usage' else 1, finding), answer)
                self.assertEqual(self.now()[1], data)
        code, answer = self.apply([dict(op='cover-set', target=target, size=[192, 12])], 'shorter')
        self.assertEqual(code, 0, answer)
        made = ef.by_actor(self.now()[0], 'Blocker_copy5')
        self.assertEqual((made['cover']['size'], made['laterField'], made['location']), ([192, 12], dict(kept=True), [self.LEFT, self.BEHIND, ef.ORIGIN[2]]))

    def test_a_block_made_in_the_list_pairs_with_the_piece_it_stands_for(self):
        code, answer = self.apply([dict(op='add', ref='gate', piece='FenceGate', tile=[8, 12]),
                                   dict(op='cover', ref='low', kind='low', tile=[8, 12], size=[96, 24]),
                                   dict(op='pair-cover', block='ref:low', pieces=['ref:gate'])], 'paired')
        self.assertEqual(code, 0, answer)
        after = self.now()[0]
        refs = answer['data']['refs']
        low = next(r for r in after['added'] if 'added:' + r['id'] == refs['low'])
        gate = next(r for r in after['added'] if 'added:' + r['id'] == refs['gate'])
        self.assertEqual(low['location'], [ef.ORIGIN[0] + 96 * 8, ef.ORIGIN[1] + 96 * 12, ef.ORIGIN[2]])
        pair = [g for g in after['groups'] if g['breakTogether'] and dict(added=low['actor']) in g['members']]
        self.assertEqual([sorted(m['added'] for m in g['members']) for g in pair], [sorted([low['actor'], gate['actor']])])


class Operations(Editing):
    def test_hides_with_floor_requests_cutaway_separately_from_the_floor_flag(self):
        copy, base = 'added:' + CRATE1, 'base:XComDestructibleActor_70'
        before = self.now()[0]
        code, answer = self.apply([dict(op='flags', target=copy, flags=dict(hidesWithFloor=True, floor=False)),
                                   dict(op='flags', target=base, flags=dict(hidesWithFloor=True))], 'cutaway')
        self.assertEqual(code, 0, answer)
        code, answer = self.mm('inspect', 'depot', '--target', copy, '--target', base)
        self.assertEqual(code, 0, answer)
        crate, fence = answer['data']['entries']
        self.assertTrue(crate['hidesWithFloor'] and fence['hidesWithFloor'])
        self.assertEqual(crate['record'], dict(ef.by_actor(before, 'XComLevelActor_7_copy1'),
                                               hidesWithFloor=True, flags=dict(floor=False)))
        self.assertNotIn('flags', fence['record'])
        code, answer = self.apply([dict(op='flags', target=copy, flags=dict(hidesWithFloor=False), was=dict(hidesWithFloor=True)),
                                   dict(op='flags', target=base, flags=dict(hidesWithFloor=None))], 'automatic')
        self.assertEqual(code, 0, answer)
        after = self.now()[0]
        self.assertEqual(ef.by_actor(after, 'XComLevelActor_7_copy1'),
                         dict(ef.by_actor(before, 'XComLevelActor_7_copy1'), flags=dict(floor=False)))
        self.assertEqual(after['overrides'], before['overrides'])
        self.assertEqual(after['groups'], before['groups'])

    def test_hides_with_floor_refuses_a_cover_block_and_non_boolean_values(self):
        before = self.now()[1]
        for target, value, error in [('added:' + BLOCK, True, 'not-flaggable'), ('added:' + CRATE1, 1, 'bad-flags')]:
            code, answer = self.apply([dict(op='flags', target=target, flags=dict(hidesWithFloor=value))], error)
            self.assertEqual((code, answer['data']['code']), (1, error), answer)
            self.assertEqual(self.now()[1], before)

    def test_building_preserves_fractional_corners_and_bottom(self):
        box = [0.125, 3000.5, -31.25, 192.625, 3192.75, 160.75]
        code, answer = self.apply([dict(op='building', name='Raised shed', floors=[[box]])])
        self.assertEqual(code, 0, answer)
        shed = next(b for b in self.now()[0]['buildings'] if b.get('name') == 'Raised shed')
        self.assertEqual(shed['floors'][0]['boxes'], [box])

    def test_retried_and_reused_operation_names(self):
        changes = [dict(op='move', target='group:' + ef.CRATE_GROUP, by=[12.5, 0, 0])]
        code, first = self.apply(changes, 'nudge')
        self.assertEqual(code, 0, first)
        _, data, _ = self.now()
        value = json.loads(Path(self.home / 'changes.json').read_text(encoding='utf-8'))
        code, again = self.mm('patch', 'apply', 'depot', ef.write_list(self.home, value, 'again.json'))
        self.assertEqual((code, again['data']['retried'], again['run'], again['revision']), (0, True, first['run'], 2))
        self.assertIn('retried', self.codes(again))
        self.assertEqual((self.now()[1], self.puts()), (data, 1))
        value['changes'][0]['by'] = [13, 0, 0]
        code, other = self.mm('patch', 'apply', 'depot', ef.write_list(self.home, value, 'other.json'))
        self.assertEqual((code, other['data']['code']), (3, 'operation-reused'), other)
        self.assertEqual((self.now()[1], self.puts()), (data, 1))
        self.assertEqual(ef.by_actor(self.now()[0], 'XComLevelActor_7_copy1')['location'], [121.87, 2789.5, -32.0])

    def test_a_relative_move_cut_short_after_its_save_is_not_made_twice(self):
        changes = [dict(op='move', target='group:' + ef.CRATE_GROUP, by=[10.5, 0, 0])]
        real = project_edits.finish
        calls = []

        def cut(*args, **kw):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError('the process ended here')
            return real(*args, **kw)
        with mock.patch.object(project_edits, 'finish', cut):
            with self.stand.serving():
                code, answer, _ = sf.run_main('patch', 'apply', 'depot', ef.write_list(self.home, ef.change_list(self.ws, self.id, 'cut', changes)),
                                              '--workspace', self.ws.root)
        self.assertEqual((code, answer['data']['code']), (1, 'internal'))
        self.assertEqual(map_runs.read_json(self.folder.folder / 'edits' / 'cut.json')['state'], 'pending')
        self.assertEqual(ef.by_actor(self.now()[0], 'XComLevelActor_7_copy1')['location'], [119.87, 2789.5, -32.0])
        code, answer = self.mm('patch', 'apply', 'depot', self.home / 'changes.json')
        self.assertEqual(code, 0, answer)
        self.assertIn('resumed', self.codes(answer))
        doc = self.now()[0]
        self.assertEqual((ef.by_actor(doc, 'XComLevelActor_7_copy1')['location'], doc['revision'], self.puts()), ([119.87, 2789.5, -32.0], 2, 1))
        code, answer = self.mm('patch', 'apply', 'depot', self.home / 'changes.json')
        self.assertEqual((code, answer['data']['retried']), (0, True))

    def test_an_apply_cut_short_before_its_save_is_applied_once(self):
        changes = [dict(op='move', target='group:' + ef.CRATE_GROUP, by=[10.5, 0, 0])]
        with mock.patch.object(project_edits, 'save', side_effect=RuntimeError('the process ended here')), self.stand.serving():
            code, answer, _ = sf.run_main('patch', 'apply', 'depot', ef.write_list(self.home, ef.change_list(self.ws, self.id, 'cut', changes)),
                                          '--workspace', self.ws.root)
        self.assertEqual((code, answer['data']['code']), (1, 'internal'))
        self.assertEqual((self.now()[0]['revision'], self.puts()), (1, 0))
        code, answer = self.mm('patch', 'apply', 'depot', self.home / 'changes.json')
        self.assertEqual(code, 0, answer)
        self.assertEqual((ef.by_actor(self.now()[0], 'XComLevelActor_7_copy1')['location'][0], self.puts()), (119.87, 1))

    def test_a_lost_answer_is_read_back_not_sent_twice(self):
        import prefab_fixtures as pfx
        self.stand.client = pfx.LosingClient(self.stand.editor.url, timeout=20)
        self.stand.client.lose[('PUT', '/projects/%s/project.json' % self.id)] = 1
        code, answer = self.apply([dict(op='move', target='added:' + WALL, by=[0, 96, 0])])
        self.assertEqual(code, 0, answer)
        self.assertIn('lost-answer', self.codes(answer))
        self.assertEqual((self.now()[0]['revision'], self.puts()), (2, 1))

    def test_a_copy_changed_since_the_list_and_a_list_of_another_project(self):
        value = ef.change_list(self.ws, self.id, 'late', [dict(op='move', target='added:' + WALL, by=[0, 96, 0])])
        doc = self.stand.projects.store.load(self.id)
        self.stand.projects.store.save(self.id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
        _, data, _ = self.now()
        code, answer = self.apply(value)
        self.assertEqual((code, answer['data']['code']), (3, 'copy-moved'), answer)
        self.assertIn('mapmaker inspect depot', answer['next'])
        self.assertEqual(self.now()[1], data)
        value = ef.change_list(self.ws, self.id, 'other', [dict(op='move', target='added:' + WALL, by=[0, 96, 0])])
        value['project'] = '11111111-2222-4333-8444-555555555555'
        code, answer = self.apply(value)
        self.assertEqual((code, answer['data']['code']), (3, 'other-project'))

    def test_missing_ambiguous_and_changed_targets_fail_the_whole_list(self):
        _, data, _ = self.now()
        ok = dict(op='move', target='added:' + WALL, by=[0, 96, 0])
        for name, bad, code, finding in (
                ('missing', dict(op='delete', target='added:no-such-piece'), 1, 'no-target'),
                ('ambiguous', dict(op='move', target='group:c0000000', by=[1, 0, 0]), 1, 'ambiguous'),
                ('changed', dict(op='move', target='added:' + CRATE2, was=dict(location=[300, 2700, -32]), by=[1, 0, 0]), 3, 'target-changed'),
                ('a ref no change made', dict(op='delete', target='ref:gate'), 1, 'no-target')):
            with self.subTest(name):
                got, answer = self.apply([ok, bad], 'bad-' + name.replace(' ', '-'))
                self.assertEqual((got, answer['data']['code']), (code, finding), answer)
                self.assertIn('changes[1]', answer['summary'])
                self.assertEqual(self.now()[1], data)
        code, answer = self.apply([dict(ok, was=dict(location=[240, 2736, -32]))], 'was-right')
        self.assertEqual(code, 0, answer)

    def test_a_change_the_compiler_refuses_or_leaves_out_is_not_saved(self):
        _, data, _ = self.now()

        def compiled(ws, document):
            gone = any(o.get('deleted') and o['target']['actor'].endswith('_90') for o in document.get('overrides') or [])
            split = [dict(code='assembly-split', message='a car is split', entity='XComFracLevelActor_91')] if gone else []
            return dict(errors=split, warnings=[dict(code='old', message='there before', entity='x')], leftOut=[], compiled=not split)
        with mock.patch.object(project_edits, 'compile_document', compiled):
            code, answer = self.apply([dict(op='delete', target='base:XComDestructibleActor_90')], 'split')
        self.assertEqual((code, answer['data']['code']), (1, 'compile'), answer)
        self.assertIn('assembly-split', self.codes(answer))
        self.assertNotIn('old', self.codes(answer))
        self.assertEqual((self.now()[1], self.puts()), (data, 0))

    def test_a_list_that_changes_nothing_saves_nothing(self):
        _, data, _ = self.now()
        runs = sorted(p.name for p in self.folder.runs.glob('*')) if self.folder.runs.is_dir() else []
        code, answer = self.apply([dict(op='move', target='added:' + WALL, by=[0, 0, 0]),
                                   dict(op='flags', target='base:XComDestructibleActor_70', flags=dict(cover=None))], 'nothing')
        self.assertEqual(code, 0, answer)
        self.assertIn('Nothing to change', answer['summary'])
        self.assertEqual((answer['data']['diff']['changes'], self.now()[1], self.puts()), ([], data, 0))
        self.assertEqual(sorted(p.name for p in self.folder.runs.glob('*')) if self.folder.runs.is_dir() else [], runs)

    def test_snap_off_keeps_values_on_steps_rounds_them_and_says_so(self):
        code, answer = self.apply([dict(op='move', target='added:' + WALL, by=[10.25, -3.125, 0.5])], 'off')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.by_actor(self.now()[0], 'XComLevelActor_31_copy4')['location'], [240 + 10.25, ef.ORIGIN[1] + 96 * 4 - 3.125, -31.5])
        self.assertNotIn('snapped', self.codes(answer))
        code, answer = self.apply([dict(op='move', target='added:' + WALL, by=[30, 0, 0]),
                                   dict(op='rotate', target='added:' + WALL, by=20)], 'fine', snap='fine')
        self.assertEqual(code, 0, answer)
        wall = ef.by_actor(self.now()[0], 'XComLevelActor_31_copy4')
        # (24 units, and 15 degrees: a turn to 1/1,000 of a native unit, as the document keeps it)
        self.assertEqual((wall['location'][0], wall['rotation']), (240 + 10.25 + 24, [0, 2730.667, 0]))
        self.assertEqual(self.codes(answer).count('snapped'), 2)
        # a thing the game keeps per tile: whole tiles, or refused with the reason
        code, answer = self.apply([dict(op='move', target='base:XComAlienPod_0', by=[50, 0, 0])], 'pod-off')
        self.assertEqual((code, answer['data']['code']), (1, 'per-tile'), answer)
        self.assertIn('whole tiles', answer['summary'])
        code, answer = self.apply([dict(op='move', target='base:XComAlienPod_0', by=[96, -192, 0])], 'pod-whole')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.override_of(self.now()[0], 'XComAlienPod_0')['location'], [ef.SPAWN[0] + 96, ef.SPAWN[1] - 192, ef.SPAWN[2]])

    def test_the_maps_assemblies_move_and_go_whole(self):
        code, answer = self.apply([dict(op='move', target='base:XComDestructibleActor_90', by=[0, 48.5, 0])], 'car')
        self.assertEqual(code, 0, answer)
        doc = self.now()[0]
        self.assertEqual(ef.override_of(doc, 'XComFracLevelActor_91')['location'][1], ef.ORIGIN[1] + 96 * 14 + 48 + 48.5)
        self.assertEqual(ef.override_of(doc, 'XComDestructibleActor_90')['rotation'], [0, 16384, 0])
        code, answer = self.apply([dict(op='delete', target='base:XComDestructibleActor_90')], 'car-gone')
        self.assertEqual(code, 0, answer)
        doc = self.now()[0]
        self.assertEqual([ef.override_of(doc, a) for a in ('XComDestructibleActor_90', 'XComFracLevelActor_91')],
                         [dict(target=dict(package=ef.MAP, level='base', actor=P + a), deleted=True)
                          for a in ('XComDestructibleActor_90', 'XComFracLevelActor_91')])
        self.assertIn('check', self.codes(answer))         # (each had a move of its own, which a deletion keeps none of)


class NamedMaterials(Editing):
    """Game materials named on a made piece's zones from a fresh workspace (the asset library plan, 22.3): a change
    list names one on a wall's face and its band and clears one, inspect names them, the record is the compiler's
    form, a zone the piece has not is refused with nothing written, and a generator's wall takes materials=."""

    def test_plain_pieces_take_a_material_without_an_intermediate_look(self):
        doc = self.now()[0]
        wall = next(r for r in doc['added'] if r['id'] == WALL)
        n = wall['generated']['wall']
        n.pop('look')
        n.update(plain=True, x1=411.36, z0=-23.125)
        fixture = Path(__file__).resolve().parents[2] / 'viewer' / 'tests' / 'material_apply_cases.json'
        cases = json.loads(fixture.read_bytes())
        others = [ef.crate(10 + i, [0, 3000 + i * 96, -32], generated=c['request']) for i, c in enumerate(cases)]
        doc['added'].extend(others)
        self.stand.projects.store.save(self.id, project_edits.body_of(doc), doc['revision'])
        before = self.now()[1]
        sand = dict(asset='dune-sand', revision=1)
        changes = [dict(op='material', target='added:' + WALL, material=sand, zone='both')]
        changes.extend(dict(op='material', target='added:' + r['id'], material=sand, zone=c['zone'])
                       for r, c in zip(others, cases))
        path = ef.write_list(self.home, ef.change_list(self.ws, self.id, 'surfaces', changes))
        code, answer = self.mm('patch', 'apply', 'depot', path, '--dry-run')
        self.assertEqual(code, 0, answer)
        self.assertTrue(answer['data']['changed'])
        self.assertEqual(self.now()[1], before)
        code, answer = self.mm('patch', 'apply', 'depot', path)
        self.assertEqual(code, 0, answer)
        records = {r['id']: r['generated'] for r in self.now()[0]['added'] if r.get('generated')}
        sides = {x: dict(surface=dict(material=sand)) for x in 'AB'}
        n.pop('plain')
        self.assertEqual(records[WALL], dict(kind='fracWall', version=5, wall=dict(n, sides=sides)))
        for r, case in zip(others, cases):
            key = case['key']
            saved = records[r['id']][key]
            self.assertEqual([saved['z0'], saved['z1']], case['z'])
            self.assertNotIn('plain', saved)
            self.assertEqual(saved.get('look'), r['generated'][key].get('look'))
            if key == 'wall':
                self.assertEqual((saved['sides'], saved['y0'], saved['y1']), (sides, -8, 8))
            else:
                self.assertEqual(saved['materials'], dict(top=dict(material=sand)))
        self.assertIn('both wall faces', change_lists.help_text())

    def test_both_changes_only_the_surfaces_and_clears_them_together(self):
        target, path = 'added:' + WALL, 'Brick.Materials.Brick_Brown'
        band = dict(op='material', target=target, zone='A.band', material=path)
        mapped = dict(band, zone='A', mapping=dict(mode='size', modeV='fit', u=192, v=192, world=True))
        faces = dict(band, zone='both', material='Brick.Materials.Tan')
        original = next(r['generated']['wall'] for r in self.now()[0]['added'] if r['id'] == WALL)
        code, answer = self.apply([band, mapped, faces], 'two-faces')
        self.assertEqual(code, 0, answer)
        _, read = self.mm('inspect', 'depot', '--target', target)
        self.assertEqual(read['data']['entries'][0]['materials'],
                         {'A.surface': faces['material'], 'B.surface': faces['material'], 'A.band': path})
        sides = read['data']['records'][0]['generated']['wall']['sides']
        self.assertEqual(sides['A']['surface']['mapping'], mapped['mapping'])
        self.assertNotIn('mapping', sides['B']['surface'])
        code, answer = self.apply([dict(faces, material=None)], 'restore-faces')
        self.assertEqual(code, 0, answer)
        saved = next(r['generated']['wall'] for r in self.now()[0]['added'] if r['id'] == WALL)
        self.assertEqual(saved, dict(original, sides=dict(A=dict(band=dict(material=dict(game=path))))))

    def test_a_zone_set_cleared_and_refused(self):
        brick, dado = 'Brick.Materials.Brick_Brown', 'TexLibrary_Surfaces.Materials.WallBrickD_Tan'
        code, answer = self.apply([dict(op='material', target='added:' + WALL, zone='A', material=brick),
                                   dict(op='material', target='added:' + WALL, zone='A.band', material=dado,
                                        mapping=dict(mode='size', modeV='fit', u=192, v=192, world=True)),
                                   dict(op='material', target='added:' + WALL, zone='trim', material=brick)], 'name-them')
        self.assertEqual(code, 0, answer)
        wall = next(r for r in self.now()[0]['added'] if r['id'] == WALL)['generated']
        self.assertEqual(wall['wall']['sides']['A'], {'surface': {'material': {'game': brick}},
                                                      'band': {'material': {'game': dado}, 'mapping': dict(mode='size', modeV='fit', u=192, v=192, world=True)}})
        self.assertEqual(wall['wall']['materials'], {'trim': {'material': {'game': brick}}})
        import made_materials
        self.assertIsNone(made_materials.problem(wall))
        code, answer = self.mm('inspect', 'depot', '--target', 'added:' + WALL)
        self.assertEqual(code, 0, answer)
        [entry] = answer['data']['entries']
        self.assertEqual(entry['materials'], {'A.surface': brick, 'A.band': dado, 'trim': brick})
        [line] = [f['message'] for f in answer['findings'] if f['code'] == 'thing']
        self.assertIn('materials A.surface Brick_Brown, A.band WallBrickD_Tan, trim Brick_Brown', line)
        # cleared: the face's band alone stays; refused: nothing written, the reason said
        code, answer = self.apply([dict(op='material', target='added:' + WALL, zone='A', material=None)], 'clear-face')
        self.assertEqual(code, 0, answer)
        wall = next(r for r in self.now()[0]['added'] if r['id'] == WALL)['generated']
        self.assertEqual(set(wall['wall']['sides']['A']), {'band'})
        _, data, _ = self.now()
        code, answer = self.apply([dict(op='material', target='added:' + WALL, zone='trim', material=brick,
                                        mapping=dict(mode='size', u=64, v=64))], 'trim-mapped')
        self.assertEqual((code, answer['data'].get('code')), (1, 'bad-material'), answer)
        self.assertIn("a trim's strips keep their own", answer['summary'])
        self.assertEqual(self.now()[1], data)


class WallBody(Editing):
    """A made wall's trims and fragments apart from its faces from a fresh workspace (stage M3b): the trims operation
    sets a face's (none, a side of its own look, another look's by its mesh) and clears it, `made` sets fragments, a
    material on a face's trims alone, inspect names them, the record is the compiler's form, a value the rule refuses
    is refused with nothing written."""

    def test_trims_and_fragments_set_shown_and_refused(self):
        other = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
        code, answer = self.apply([dict(op='trims', target='added:' + WALL, face='A', trims='none'),
                                   dict(op='trims', target='added:' + WALL, face='B', trims=dict(look=other, side='B')),
                                   dict(op='material', target='added:' + WALL, zone='B.trim', material='Brick.Materials.Brick_Brown'),
                                   dict(op='made', target='added:' + WALL, set=dict(fragments='smaller'))], 'body')
        self.assertEqual(code, 0, answer)
        wall = next(r for r in self.now()[0]['added'] if r['id'] == WALL)['generated']
        self.assertEqual(wall['wall']['sides'], {'A': {'trims': 'none'},
                                                 'B': {'trims': {'look': {'mesh': other, 'measure': 1}, 'side': 'B'},
                                                       'trim': {'material': {'game': 'Brick.Materials.Brick_Brown'}}}})
        self.assertEqual(wall['wall']['fragments'], 'smaller')
        import made_materials
        self.assertIsNone(made_materials.problem(wall))
        code, answer = self.mm('inspect', 'depot', '--target', 'added:' + WALL)
        self.assertEqual(code, 0, answer)
        [entry] = answer['data']['entries']
        self.assertEqual(entry['body'], {'trims': {'A': 'none', 'B': {'look': {'mesh': other, 'measure': 1}, 'side': 'B'}},
                                         'fragments': 'smaller'})
        [line] = [f['message'] for f in answer['findings'] if f['code'] == 'thing']
        self.assertIn('trims A none, B side B of URB_BarIntWallA_FRACTURED', line)
        self.assertIn('fragments smaller', line)
        self.assertIn('B.trim Brick_Brown', line)
        # cleared: face A's trims its look's again, fragments its look's
        code, answer = self.apply([dict(op='trims', target='added:' + WALL, face='A', trims=None),
                                   dict(op='made', target='added:' + WALL, set=dict(fragments=None))], 'clear-body')
        self.assertEqual(code, 0, answer)
        wall = next(r for r in self.now()[0]['added'] if r['id'] == WALL)['generated']
        self.assertNotIn('A', wall['wall']['sides'])
        self.assertNotIn('fragments', wall['wall'])
        # refused, nothing written: a preset that is none, trims the rule doesn't read
        _, data, _ = self.now()
        code, answer = self.apply([dict(op='made', target='added:' + WALL, set=dict(fragments='tiny'))], 'tiny')
        self.assertEqual((code, answer['data'].get('code')), (1, 'bad-made'), answer)
        self.assertIn("a wall's fragments are its look's (left out) or smaller or larger", answer['summary'])
        code, answer = self.apply([dict(op='trims', target='added:' + WALL, face='A', trims='flat')], 'flat')
        self.assertEqual((code, answer['data'].get('code')), (2, 'usage'), answer)
        self.assertIn('changes[0].trims: none, A or B', answer['summary'])
        self.assertEqual(self.now()[1], data)
        self.assertIn('trims', change_lists.help_text())


class EachOperation(Editing):
    """Each operation: a valid change saved with the unrelated parts as they were, and an invalid one refused with
    nothing saved."""

    CASES = [
        ('move', dict(op='move', target='added:' + WALL, to=[0, 3000, -32]), dict(op='move', target='added:' + CRATE1, by=[1, 0, 0]), 'in-group'),
        ('rotate', dict(op='rotate', target='group:' + ef.CRATE_GROUP, by=90),
         dict(op='rotate', target='building:shed', by=45), 'building-turn'),
        ('resize', dict(op='resize', target='base:XComDestructibleActor_70', sizeBy=[1, 2, 1]),
         dict(op='resize', target='added:' + BLOCK, sizeBy=[2, 1, 1]), 'not-sizable'),
        ('delete', dict(op='delete', target='base:XComDestructibleActor_70'),
         [dict(op='delete', target='base:XComDestructibleActor_71'), dict(op='delete', target='base:XComDestructibleActor_72')], 'cover-left'),
        ('add', dict(op='add', piece='FenceGate', tile=[5, 12], deg=90), dict(op='add', piece='NoSuchGate', at=[0, 0, 0]), 'no-piece'),
        ('replace', dict(op='replace', targets=['added:' + CRATE2], **{'with': [dict(piece='CrateA', **{'as': 'added:' + CRATE2})]}),
         dict(op='replace', targets=['added:' + WALL], **{'with': [dict(piece='CrateA', at=[0, 0, 0], sizeBy=[0, 1, 1])]}), 'bad-size'),
        ('flags', dict(op='flags', target='base:XComDestructibleActor_70', flags=dict(cover=False)),
         dict(op='flags', target='added:' + BLOCK, flags=dict(cover=False)), 'not-flaggable'),
        ('group', dict(op='group', members=['added:' + WALL, 'base:XComDestructibleActor_70'], together=True),
         dict(op='group', members=['added:' + WALL]), 'too-few'),
        ('ungroup', dict(op='ungroup', target='group:' + ef.CRATE_GROUP), dict(op='ungroup', target='added:' + CRATE1), 'not-group'),
        ('pair-cover', dict(op='pair-cover', block='added:' + BLOCK, pieces=['base:XComDestructibleActor_70']),
         dict(op='pair-cover', block='added:' + BLOCK, pieces=['added:' + WALL]), 'not-breakable'),
        ('cover', dict(op='cover', kind='low', at=[0, 3000, -32], size=[96, 96]),
         dict(op='cover', kind='floor', at=[0, 3000, -32], size=[96, 96], heights=[-12, 84]), 'bad-cover'),
        ('cover-set', dict(op='cover-set', target='added:' + BLOCK, size=[96, 16]),
         dict(op='cover-set', target='added:' + BLOCK, heights=[84, -12]), 'bad-cover'),
        # (7b: lights, effects and sounds, made pieces, buildings, prefabs)
        ('light', dict(op='light', at=[0, 3000, 100], brightness=3, color=[255, 220, 180]),
         dict(op='light', at=[0, 3000, 100], brightness=500), 'bad-light'),
        ('values', dict(op='values', target='base:PointLight_5', values=dict(brightness=4, radius=None)),
         dict(op='values', target='base:PointLight_3', values=dict(brightness=4)), 'light-view-only'),
        ('effect', dict(op='effect', **{'from': ef.MAP + ':Emitter_4'}, at=[0, 3100, -32], scale=2),
         dict(op='effect', **{'from': ef.MAP + ':Emitter_99'}, at=[0, 3100, -32]), 'no-effect'),
        ('wall', dict(op='wall', look='Warehouse Brick', at=[0, 3200, -32], length=192, openings=[dict(x0=48, x1=144, z0=0, z1=200)]),
         dict(op='wall', look='Warehouse Brick', at=[0, 3200, -32], length=192, openings=[dict(x0=150, x1=250, z0=0, z1=200)]), 'bad-made'),
        ('slab', dict(op='slab', look='Concrete Floor', at=[0, 3200, 160], size=[192, 96]),
         dict(op='slab', look='Concrete Floor', at=[0, 3200, 160], size=[192, 96], holes=[dict(x0=0, x1=96, y0=50, y1=150)]), 'bad-made'),
        ('ground', dict(op='ground', look='Dirt Ground', at=[0, 3300, -32], size=[96, 96]),
         dict(op='ground', look='Dirt Ground', shape='cube', at=[0, 3300, -32], size=[96, 96]), 'bad-made'),
        ('shell', dict(op='shell', donor='CrateA', shell=ef.SHELL, at=[0, 3400, -32]),
         dict(op='shell', donor='CrateA', shell=dict(ef.SHELL, parts=[]), at=[0, 3400, -32]), 'shell-refused'),
        ('shell-collision', [dict(op='shell', ref='ledge', donor='CrateA', shell=ef.SHELL, at=[0, 3400, -32]),
                             {'op': 'shell-collision', 'target': 'ref:ledge', 'collision': {'mode': 'none'}}],
         dict(op='shell-collision', target='added:' + WALL, collision=dict(mode='none')), 'not-shell'),
        # (a model of the workspace's assets: the case's workspace holds market-stall, a box made by the test)
        ('model', dict(op='model', asset='market-stall', at=[0, 3400, -32], deg=15, scale=[-1, 1, 1.5]),
         dict(op='model', asset='no-such-model', at=[0, 3400, -32]), 'model-refused'),
        ('model-set', [dict(op='model', ref='stall', asset='market-stall', at=[0, 3400, -32]),
                       dict(op='model-set', target='ref:stall', scale=[2, 2, 2])],
         dict(op='model-set', target='added:' + WALL, scale=[1, 1, 1]), 'not-model'),
        ('made', dict(op='made', target='added:' + WALL, set=dict(z1=300, tall='stretch')),
         dict(op='made', target='added:' + WALL, set=dict(x1=-10)), 'bad-made'),
        # (a game material named on a made piece's zone: a wall has no top)
        ('material', dict(op='material', target='added:' + WALL, zone='A', material='Brick.Materials.Brick_Brown'),
         dict(op='material', target='added:' + WALL, zone='top', material='Brick.Materials.Brick_Brown'), 'bad-material'),
        # (a face's trims apart from what it shows, stage M3b: a wall has faces A and B only)
        ('trims', dict(op='trims', target='added:' + WALL, face='A', trims='none'),
         dict(op='trims', target='added:' + WALL, face='C', trims='none'), 'bad-trims'),
        ('opening', dict(op='opening', target='added:' + WALL, index=0, by=[96, 0]),
         dict(op='opening', target='added:' + WALL, index=3, by=[96, 0]), 'no-opening'),
        ('building', dict(op='building', name='Kiosk', floors=[[[0, 3000, -32, 192, 3192, 160]]]),
         dict(op='building', name='Kiosk', floors=[[]]), 'bad-building'),
        ('floors', dict(op='floors', target='building:shed', floors=[[[-1056, 2400, -32, -672, 2784, 160]], [[-1056, 2400, 160, -672, 2784, 352]]]),
         dict(op='floors', target='building:shed', floors=[[[-1056, 2400, -32, -1056, 2784, 160]]]), 'bad-building'),
        ('merge-buildings', [dict(op='building', ref='kiosk', floors=[[[0, 3000, -32, 192, 3192, 160]]]),
                             dict(op='merge-buildings', keep='building:shed', fold='ref:kiosk')],
         dict(op='merge-buildings', keep='building:shed', fold='added:' + WALL), 'not-building'),
        ('paste', dict(op='paste', prefab='Loading Dock', tile=[20, 20]), dict(op='paste', prefab='Loading Dock', tile=[20, 20]), 'paste-left-out'),
        # (a saved look of the workspace's, stage M6: given to the made wall; a building is no made wall)
        ('apply-look', dict(op='apply-look', targets=['added:' + WALL], look='brick-trim'),
         dict(op='apply-look', targets=['building:shed'], look='brick-trim'), 'not-made'),
    ]
    KEYS = ('added', 'overrides', 'groups', 'nextSerial', 'buildings')
    LEFT = {'paste': 1}         # (the page of the invalid paste leaves this many of the prefab's pieces out)

    def test_each_operation_valid_and_invalid(self):
        names = {n for n, op in change_lists.OPERATIONS.items() if op.stage in ('7a', '7b')}     # (7c's: test_project_edit_missions)
        self.assertEqual({c[0] for c in self.CASES}, names)
        for name, good, bad, finding in self.CASES:
            with self.subTest(name):
                self.ws = self.workspace('work space %s' % name)        # (each case on a depot of its own)
                self.stand = sf.Stand(self, self.ws, library=ef.library())
                self.folder, self.saved = ef.fetched(self.ws, self.stand)
                self.id = self.saved['id']
                ef.prefab(self.ws)
                if name.startswith('model'):
                    import asset_store
                    asset_store.AssetStore(self.ws.settings()['assets']).import_model(
                        fx.box_model(), name='Market Stall', asset_id='market-stall', file_name='Market Stall.glb')
                if name == 'apply-look':
                    import asset_store
                    asset_store.AssetStore(self.ws.settings()['assets']).save('look', 'brick-trim', dict(
                        name='Brick trim', tags=[], origin=dict(how='made'), licence=None, credits=None, piece='wall',
                        choices=dict(look=dict(mesh='Looks.Meshes.BrickWall256', measure=1),
                                     materials={'trim': {'material': {'game': 'Brick.Materials.Brick_Brown'}}})), expected=0)
                ef.serve_pastes(self.stand, self.ws, self.id, ['bad-' + name, 'good-' + name])
                before, data, _ = self.now()
                with mock.patch.object(project_edits, 'page_session', ef.PastingPage(self.ws, left=self.LEFT.get(name, 0))):
                    code, answer = self.apply(bad if isinstance(bad, list) else [bad], 'bad-' + name)
                self.assertEqual((code, answer['data'].get('code')), (1, finding), answer)
                self.assertEqual(self.now()[1], data)
                with mock.patch.object(project_edits, 'page_session', ef.PastingPage(self.ws)):
                    code, answer = self.apply(good if isinstance(good, list) else [good], 'good-' + name)
                self.assertEqual(code, 0, answer)
                after = self.now()[0]
                self.assertTrue(answer['data']['diff']['changes'])
                self.assertEqual(ef.unrelated(after, self.KEYS), ef.unrelated(before, self.KEYS))
                self.assertEqual(after['futureField'], dict(kept=[1, 2.5, 'three']))

    def test_shell_collision_preserves_the_drawing_and_rejects_a_bad_solid_before_saving(self):
        code, answer = self.apply([dict(op='shell', donor='CrateA', shell=ef.SHELL, at=[9, 3456, -32], deg=23)], 'make-ledge')
        self.assertEqual(code, 0, answer)
        before, data, _ = self.now()
        shape, = [r for r in before['added'] if r.get('generated', {}).get('kind') == 'shell']
        target = 'added:' + shape['id']
        bad = dict(mode='given', solids=[dict(box=[0, 96, 0, 96, 8, 0])])
        code, answer = self.apply([dict(op='shell-collision', target=target, collision=bad)], 'bad-solid')
        self.assertEqual((code, answer['data'].get('code')), (1, 'shell-refused'), answer)
        self.assertEqual(self.now()[1], data)
        collision = dict(mode='given', solids=[dict(box=[0, 96, 0, 96, 0, 7.25])])
        code, answer = self.apply([dict(op='shell-collision', target=target, collision=collision)], 'fit-ledge')
        self.assertEqual(code, 0, answer)
        shape['generated']['shell']['collision'] = collision
        self.assertTrue(patch_ops.same_content(before, self.now()[0]))

    def test_a_wrong_list_is_a_usage_error_naming_its_place(self):
        for name, change, words in (
                ('no op', dict(op='teleport', target='added:x'), 'no operation'),
                ('unknown field', dict(op='move', target='added:x', by=[1, 0, 0], speed=2), 'takes no field'),
                ('both to and by', dict(op='move', target='added:x', by=[1, 0, 0], to=[0, 0, 0]), 'exactly one of'),
                ('not a number', dict(op='move', target='added:x', by=[1, 'a', 0]), 'three finite numbers')):
            with self.subTest(name):
                code, answer = self.apply([change], 'usage-' + name.replace(' ', '-'))
                self.assertEqual(code, 2, answer)
                self.assertIn('changes[0]', answer['summary'])
                self.assertIn(words, answer['summary'])


class MapFeatures(Editing):
    def setUp(self):
        super().setUp()
        scene = ef.scene_data()
        self.obj = P + 'XComLadder_1'
        scene['streams'] = dict(patch_yard=dict(kind='lwr', script=dict(whole=False, changes=[dict(id='Change_1')]),
                                                objects=[dict(actor=self.obj, actorClass='XComLadder', location=[0, 0, 0],
                                                              rotation=[0, 0, 0])],
                                                rebuildSpheres=[dict(actor=P+'Volume_1', centre=[0, 0, 0], radius=150)]))
        scene['donors'] = dict(CaptureAndHold=dict(stream='Depot_CNH', missionObjects=[
            dict(actor=P+'Hold_0', actorClass='XComCapturePointVolume', group='capture', kind='capturePoint',
                 box=dict(min=[0, 0, 0], max=[192, 192, 256]), location=[96, 96, 128]),
            dict(actor=P+'Point_0', group='capture', kind='capturePoint', location=[96, 96, 48]),
            dict(actor=P+'Agent_0', kind='operative', location=[48, 48, 48])]))
        sf.write_scene(self.ws.cache, scene)

    @mock.patch.dict('council_pairs.PAIRS', {ef.MAP: ('Original', {'Special/Rescue': ('VIP', 'Council rescue', True)})})
    def test_paired_council_choices_are_opt_in_and_restricted_to_the_prepared_layout(self):
        scene = ef.scene_data()
        scene['missions'] = [dict(label='Terror', streams=[])]
        scene['councilMissions'] = {'Special/Rescue': dict(label='Council rescue', source='Original', stream='VIP')}
        sf.write_scene(self.ws.cache, scene, version=63)
        code, info = self.mm('features', 'depot', 'council')
        self.assertEqual(code, 0, info)
        before = self.now()[0]['missions']
        choice = info['data']['council']['Special/Rescue']
        self.assertEqual((choice['mode'], choice['selected'], choice['stream']), ('replace', False, 'VIP'))
        code, answer = self.apply([dict(op='missions', add=[dict(kind='Special/Assault')])])
        self.assertNotEqual(code, 0, answer)
        with mock.patch.object(project_edits, 'check_compile'):
            code, answer = self.apply([dict(op='missions', add=[dict(kind='Special/Rescue')])], 'rescue')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.now()[0]['missions'], before + [dict(kind='Special/Rescue')])
        self.assertTrue(self.mm('features', 'depot', 'council')[1]['data']['council']['Special/Rescue']['selected'])

    def test_bare_extraction_level_distinguishes_a_kept_mission_from_a_donor(self):
        import export
        scene = ef.scene_data()
        line = ('Maps=(Name=%s, MissionType=eMission_CovertOpsExtraction, '
                'StreamingMaps[0]=(MapName=CIN_FastropeIntros), StreamingMaps[1]=(MapName=Depot_EXT))' % scene['name'])
        scene['missions'] = export.map_records(Path(scene['name'] + '.upk'), records=[line])
        scene['streams'] = dict(Depot_EXT=dict(kind='mission', missionObjects=[
            dict(actor=P+'Array_0', kind='radar', location=[0, 0, 0])]))
        scene['donors'] = dict(CaptureAndHold=dict(stream='Other_CNH', missionObjects=[]))
        sf.write_scene(self.ws.cache, scene)
        code, info = self.mm('features', 'depot', 'exalt')
        self.assertEqual(code, 0, info)
        levels = info['data']['exalt']
        self.assertEqual(levels['Depot_EXT']['baseMissions'], [dict(record=0, label='Covert extraction')])
        self.assertEqual(levels['Other_CNH']['baseMissions'], [])
        self.assertEqual(levels['Depot_EXT']['parts'][0]['target'], 'stream:Depot_EXT:Array_0')

    def test_mission_level_drop_in_is_discoverable_and_moves_by_tiles(self):
        scene = ef.scene_data()
        scene['streams'] = dict(Depot_Night=dict(kind='mission', missionObjects=[
            dict(actor=P+'Drop_1', kind='dropIn', location=[48, 144, 48], rotation=[0, 0, 0]),
            dict(actor=P+'Exit_0', group='evac', location=[64, 200, 48])]))
        sf.write_scene(self.ws.cache, scene)
        code, info = self.mm('inspect', 'depot', '--kind', 'mission')
        self.assertEqual(code, 0, info)
        targets = [e['target'] for e in info['data']['entries'] if e['part'] == 'stream']
        self.assertEqual(targets, ['stream:Depot_Night:Drop_1'])
        before = self.now()[1]
        change = dict(op='move', target=targets[0], by=[0, 2.75, 0])
        code, refused = self.apply([change], 'off-tile')
        self.assertEqual(refused['data']['code'], 'per-tile')
        self.assertEqual(self.now()[1], before)
        with mock.patch.object(project_edits, 'check_compile'):
            code, result = self.apply([dict(change, by=[96, 0, 64])], 'move-stream')
        self.assertEqual(code, 0, result)
        _, info = self.mm('inspect', 'depot', '--target', targets[0])
        self.assertEqual(info['data']['entries'][0]['location'], [144, 144, 112])

    def test_exalt_copies_belong_to_the_selected_stage_and_level(self):
        scene = ef.scene_data()
        scene['streams'] = dict(Depot_EXT=dict(kind='mission', missionObjects=[
            dict(actor=P+'Drop_0', kind='dropIn', location=[0, 0, 0]),
            dict(actor=P+'Array_0', kind='radar', location=[0, 0, 0])],
            waveSets=[dict(system='Waves', set=4, event='SpawnArray3Reinforcements')]))
        sf.write_scene(self.ws.cache, scene)
        drop = dict(op='exalt-copy', target='stream:Depot_EXT:Drop_0', tile=[2, 4, 0], stage=dict(system='Waves', set=4))
        radar = dict(op='exalt-copy', target='stream:Depot_EXT:Array_0', tile=[3, 4, 0], array=3)
        before = self.now()[1]
        self.assertNotEqual(self.apply([drop, dict(radar, array=6)], 'bad-array')[0], 0)
        self.assertEqual(self.now()[1], before)
        code, result = self.apply([drop, radar], 'waves')
        self.assertEqual(code, 0, result)
        _, info = self.mm('features', 'depot', 'exalt')
        rows = {o['record']['kind']: o['record'] for o in info['data']['exalt']['Depot_EXT']['copies']}
        self.assertEqual(rows['dropIn']['stage'], drop['stage'])
        self.assertEqual(rows['radar']['values'], dict(array=3))
        import game_scene
        import map_doc
        api = map_doc.Doc(self.saved, game_scene.scene_of(self.ws, self.saved), None)
        api.feature(**radar)
        api.feature(**drop)
        self.assertEqual(len({r['id'] for r in api.added}), len(api.added))
        self.assertEqual(len({r['actor'] for r in api.added}), len(api.added))
        self.assertEqual(rows['dropIn']['location'][2] - rows['radar']['location'][2], 48)

    def test_exalt_clear_matches_the_view_for_kept_and_added_levels(self):
        import game_scene
        import map_doc
        fixture = Path(__file__).resolve().parents[2] / 'viewer' / 'tests' / 'exalt_clear_cases.json'
        case = json.loads(fixture.read_text(encoding='utf-8'))
        level, info = case['stream'], case['level']
        scene = ef.scene_data()
        scene['missions'][0].update(kind='CaptureAndHold', streams=[level])
        scene['streams'] = {level: info}
        scene['donors'] = dict(CaptureAndHold=dict(info, stream=level))
        edits = [dict(target=dict(level='stream', package=level, actor=o['actor']), location=[48, 48, 64],
                      rotation=[0, 0, 0]) for o in info['missionObjects']]
        edits.append(dict(target=dict(level='stream', package='Other', actor=P+'Start'), deleted=True))
        copies = [dict(id=str(i), actor=P+name+'_copy%d' % i, kind=kind, location=[0, 0, 0], rotation=[0, 0, 0],
                       **{'from': dict(level='stream', package=package, actor=P+name)})
                  for i, (name, kind, package) in enumerate([('Radar', 'radar', level), ('Wave', 'dropIn', level),
                                                           ('Radar', 'radar', 'Other')], 5)]
        for kept in (True, False):
            with self.subTest(kept=kept):
                doc = dict(self.saved, overrides=self.saved['overrides'] + edits, added=self.saved['added'] + copies,
                           missions=[dict(record=0) if kept else dict(kind='CaptureAndHold')], exaltCleanup=dict(mode='keep'))
                api = map_doc.Doc(doc, game_scene.Scene(scene), None)
                api.feature('exalt-clear', level=level)
                after = api.document()
                expected = [row for row in doc['overrides'] if row['target']['package'] != level
                            or patch_ops.short(row['target']['actor']) in case['kept']]
                if kept:
                    expected.extend(dict(target=dict(package=level, level='stream', actor=P+name), deleted=True)
                                    for name in case['deleted'])
                self.assertCountEqual(after['overrides'], expected)
                self.assertCountEqual(after['added'], self.saved['added'] + copies[2:])
                for field in ('missions', 'landingZones', 'exaltCleanup'):
                    self.assertEqual(after[field], doc[field])
                api.feature('exalt-clear', level=level)
                self.assertEqual(api.document(), after)
                api.feature('exalt', target='stream:%s:Hold' % level, tile=[3, 4, 0])
                api.feature('exalt', target='stream:%s:Start' % level, tile=[5, 7, 0])
                placed = {patch_ops.short(r['target']['actor']): r for r in api.document()['overrides']
                          if r['target']['package'] == level}
                self.assertIn('box', placed['Hold'])
                for name in case['reset'] + ['Start']:
                    self.assertIn('location', placed[name])

    def test_exalt_clear_requires_an_active_level_and_replacement_of_required_parts(self):
        scene = ef.scene_data()
        scene['lightMetadata'] = dict(version=1, areaMatcher=True)
        scene['missions'][0].update(kind='CaptureAndHold', type='CaptureAndHold', label='Data recovery', streams=['Depot_CNH'])
        scene['streams'] = dict(Depot_CNH=dict(kind='mission', missionObjects=[
            dict(actor=P+'Agent_0', kind='operative', location=[48, 48, 48], rotation=[0, 0, 0]),
            dict(actor=P+'Array_0', kind='radar', location=[48, 144, 0], rotation=[0, 0, 0])]))
        sf.write_scene(self.ws.cache, scene)
        clear = dict(op='exalt-clear', level='Depot_CNH')
        self.assertIn('exalt-clear', change_lists.help_text())
        before = self.now()[1]
        code, answer = self.apply([dict(op='missions', set=[dict(record=1)]), clear], 'inactive')
        self.assertNotEqual(code, 0, answer)
        self.assertEqual(answer['data']['code'], 'feature')
        code, answer = self.apply([clear], 'incomplete')
        self.assertNotEqual(code, 0, answer)
        self.assertIn('mission-exalt-needs', self.codes(answer))
        self.assertEqual(self.now()[1], before)
        code, answer = self.apply([clear, dict(op='exalt', target='stream:Depot_CNH:Agent_0', tile=[5, 7, 0])], 'complete')
        self.assertEqual(code, 0, answer)
        code, info = self.mm('features', 'depot', 'exalt')
        self.assertEqual(code, 0, info)
        layout = info['data']['exalt']['Depot_CNH']
        self.assertEqual(layout['layout'], 'kept')
        self.assertIn('location', layout['parts'][0]['edit'])
        self.assertTrue(layout['parts'][1]['edit']['deleted'])

    def test_patch_levels_identify_shared_and_mission_specific_records(self):
        scene = ef.scene_data()
        scene['missions'] = [dict(label='Terror', streams=['shared', 'clean']),
                             dict(label='Crash', streams=['shared', 'hide']),
                             dict(label='Crash', streams=['shared'])]
        scene['streams'] = {name: dict(kind='lwr') for name in ('shared', 'clean', 'hide')}
        sf.write_scene(self.ws.cache, scene)
        before = self.now()[1]
        code, info = self.mm('features', 'depot', 'patches')
        self.assertEqual(code, 0, info)
        uses = {name: row['baseMissions'] for name, row in info['data']['patches'].items()}
        records = [dict(record=i, label=label) for i, label in enumerate(('Terror', 'Crash', 'Crash'))]
        self.assertEqual(uses, dict(shared=records, clean=records[:1], hide=records[1:2]))
        self.assertEqual(self.now()[1], before)

    def test_new_operations_and_defaults(self):
        import map_doc
        import game_scene
        code, info = self.mm('features', 'depot')
        self.assertEqual(code, 0, info)
        self.assertEqual(info['data']['patches']['patch_yard']['changes'][0]['id'], 'Change_1')
        change = dict(op='diagonal', tile=[4, 6, 0], toward=[[1, -1]], low=[[1, -1]])
        steps = [change, dict(op='patch-level', level='patch_yard', skip=['Change_1']),
                 dict(op='patch-part', target='stream:patch_yard:XComLadder_1', at=[.25, -2.25, 1.75]),
                 dict(op='patch-part', target='stream:patch_yard:Volume_1', radius=181.75),
                 dict(op='exalt', target='stream:Depot_CNH:Hold_0', tile=[3, 4, 0], values=dict(turnsToCapture=3)),
                 dict(op='exalt', target='stream:Depot_CNH:Agent_0', tile=[5, 7, 0]),
                 dict(op='exalt-cleanup', mode='keep')]
        with mock.patch.object(project_edits, 'check_compile'):
            code, answer = self.apply(steps)
        self.assertEqual(code, 0, answer)
        doc = self.now()[0]
        by = {r['target']['actor']: r for r in doc['overrides']}
        self.assertEqual(by[self.obj]['location'], [.25, -2.25, 1.75])
        self.assertEqual(by[P+'Volume_1']['area']['radius'], 181.75)
        self.assertEqual(by[P+'Hold_0']['values'], dict(turnsToCapture=3))
        self.assertEqual(by[P+'Point_0']['location'], [ef.ORIGIN[0]+4*96, ef.ORIGIN[1]+5*96, ef.ORIGIN[2]+48])
        self.assertEqual(doc['exaltCleanup']['mode'], 'keep')
        self.assertEqual(doc['patches']['patch_yard']['skip'], ['Change_1'])
        api = map_doc.Doc(self.saved, game_scene.scene_of(self.ws, self.saved), None)
        api.feature(**change)
        self.assertEqual(doc['diagonalCover'], api.document()['diagonalCover'])
        code, info = self.mm('features', 'depot', 'exalt')
        self.assertEqual(info['data']['exalt']['Depot_CNH']['parts'][0]['edit']['values']['turnsToCapture'], 3)

    def test_refusal_preserves_whole_document(self):
        original = self.now()[1]
        for item in [dict(op='diagonal', tile=[1.25, 2], toward=[[1, 1]]),
                     dict(op='diagonal', tile=[1, 2], toward=[[1, 1]], low=[[1, -1]]),
                     dict(op='patch-level', level='patch_yard', skip=['missing']),
                     dict(op='exalt', target='stream:Depot_CNH:Hold_0', tile=[1, 2], size=[2.5, 2, 2]),
                     dict(op='patch-part', target='stream:patch_yard:XComLadder_1', radius=4)]:
            code, answer = self.apply([dict(op='exalt-cleanup', mode='keep'), item])
            self.assertNotEqual(code, 0, answer)
            self.assertEqual(self.now()[1], original)


class Review(Editing):
    """The copy and its baseline compiled by the editor's compiler; a warning the change brought told from one there
    before and one gone."""

    def test_new_warnings_are_told_from_old_ones(self):
        code, answer = self.apply([dict(op='move', target='added:' + WALL, by=[0, 96, 0])], 'for-review')
        self.assertEqual(code, 0, answer)
        old = dict(code='off-grid', message='a door off the grid', entity='door-1')
        reports = {1: dict(errors=[], warnings=[old, dict(code='gone-one', message='fixed by the change', entity='x')], leftOut=[]),
                   2: dict(errors=[], warnings=[old, dict(code='trees-on-landing', message='trees where the Skyranger lands', entity='wall')],
                           leftOut=[dict(code='unknown-template', message='a copy of a piece the library lacks', entity='crate')])}

        def compiled(ws, document):
            return dict(reports[document['revision']], compiled=True)
        with mock.patch.object(project_edits, 'compile_document', compiled):
            code, answer = self.mm('review', 'depot', '--no-pictures')
        self.assertEqual(code, 1, answer)          # (a record left out with the change is an error of it)
        found = {(f['level'], f['code']) for f in answer['findings']}
        self.assertLessEqual({('warning', 'trees-on-landing'), ('error', 'unknown-template'), ('note', 'old-off-grid'),
                              ('note', 'gone-gone-one')}, found)
        self.assertEqual((answer['data']['against'], answer['data']['old'], answer['data']['gone']), ('depot@baseline', 1, 1))
        self.assertEqual([c['part'] for c in answer['data']['diff']['changes']], ['added'])
        self.assertTrue(Path(answer['evidence'][0]['path']).is_file())
        self.assertIn('mapmaker put depot --editor http://127.0.0.1:8797 ', answer['next'])

    def test_a_map_with_no_baseline_needs_a_side_to_compare_with(self):
        import shutil
        shutil.rmtree(self.folder.published)
        code, answer = self.mm('review', 'depot', '--no-pictures')
        self.assertEqual((code, answer['data']['code']), (2, 'no-baseline'))


class Lists(unittest.TestCase):
    def test_the_snap_steps_are_the_pages(self):
        text = (fx.REPO / 'tools' / 'viewer' / 'web' / 'snap_steps.js').read_text(encoding='utf-8')
        found = {m.group(1): dict(across=int(m.group(2) if m.group(2).isdigit() else 96), up=int(m.group(3) if m.group(3).isdigit() else 64),
                                  turn=int(m.group(4)))
                 for m in re.finditer(r'(\w+): Object\.freeze\(\{ across: (\w+), up: (\w+), turn: (\d+) \}\)', text)}
        self.assertEqual(found, change_lists.SNAP_STEPS)
        self.assertIn('TILE', text)          # (tile's steps are the constants' TILE and LEVEL: 96 and 64)

    def test_the_help_is_made_from_the_table(self):
        words = change_lists.help_text()
        self.assertRegex(words, r'falloffExponent: .*lower values keep the light brighter')
        for name, op in change_lists.OPERATIONS.items():
            self.assertIn('  %s: ' % name, words)
            for field, _, _ in op.fields:
                self.assertIn('    %s: ' % field, words)


if __name__ == '__main__':
    unittest.main()
