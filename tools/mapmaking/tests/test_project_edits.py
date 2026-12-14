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

    def test_filters_by_kind_text_tiles_and_box_and_targets_in_full(self):
        def listed(*more):
            code, answer = self.mm('inspect', 'depot', *more)
            self.assertEqual(code, 0, answer)
            return sorted(e['target'] for e in answer['data']['entries'])
        self.assertEqual(listed('--kind', 'cover'), ['added:' + BLOCK])
        self.assertEqual(listed('--kind', 'spawn'), ['base:XComAlienPod_0', 'base:XComAlienPod_1'])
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

    def test_without_the_maps_export_its_own_things_are_skipped_and_said(self):
        for path in Path(self.ws.cache).rglob('scene.json'):
            path.unlink()
        code, answer = self.mm('inspect', 'depot')
        self.assertEqual(code, 0, answer)
        self.assertIn('no-export', [f['code'] for f in answer['findings'] if f['level'] == 'skipped'])
        self.assertFalse([e for e in answer['data']['entries'] if e['part'] == 'base'])
        self.assertIn('added:' + CRATE1, [e['target'] for e in answer['data']['entries']])
        self.assertIn('mapmaker prepare', answer['next'])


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
        self.assertIn('mapmaker put depot --editor', answer['next'])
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


class Operations(Editing):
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
    ]
    KEYS = ('added', 'overrides', 'groups', 'nextSerial', 'buildings')

    def test_each_operation_valid_and_invalid(self):
        names = set(change_lists.OPERATIONS)
        self.assertEqual({c[0] for c in self.CASES}, names - {'replace'} | {'replace'})
        for name, good, bad, finding in self.CASES:
            with self.subTest(name):
                self.ws = self.workspace('work space %s' % name)        # (each case on a depot of its own)
                self.stand = sf.Stand(self, self.ws, library=ef.library())
                self.folder, self.saved = ef.fetched(self.ws, self.stand)
                self.id = self.saved['id']
                before, data, _ = self.now()
                code, answer = self.apply(bad if isinstance(bad, list) else [bad], 'bad-' + name)
                self.assertEqual((code, answer['data'].get('code')), (1, finding), answer)
                self.assertEqual(self.now()[1], data)
                code, answer = self.apply([good], 'good-' + name)
                self.assertEqual(code, 0, answer)
                after = self.now()[0]
                self.assertTrue(answer['data']['diff']['changes'])
                self.assertEqual(ef.unrelated(after, self.KEYS), ef.unrelated(before, self.KEYS))
                self.assertEqual(after['futureField'], dict(kept=[1, 2.5, 'three']))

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
            code, answer = self.mm('review', 'depot')
        self.assertEqual(code, 1, answer)          # (a record left out with the change is an error of it)
        found = {(f['level'], f['code']) for f in answer['findings']}
        self.assertLessEqual({('warning', 'trees-on-landing'), ('error', 'unknown-template'), ('note', 'old-off-grid'),
                              ('note', 'gone-gone-one')}, found)
        self.assertEqual((answer['data']['against'], answer['data']['old'], answer['data']['gone']), ('depot@baseline', 1, 1))
        self.assertEqual([c['part'] for c in answer['data']['diff']['changes']], ['added'])
        self.assertTrue(Path(answer['evidence'][0]['path']).is_file())
        self.assertIn('mapmaker put depot --editor', answer['next'])

    def test_a_map_with_no_baseline_needs_a_side_to_compare_with(self):
        import shutil
        shutil.rmtree(self.folder.published)
        code, answer = self.mm('review', 'depot')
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
        for name, op in change_lists.OPERATIONS.items():
            self.assertIn('  %s: ' % name, words)
            for field, _, _ in op.fields:
                self.assertIn('    %s: ' % field, words)


if __name__ == '__main__':
    unittest.main()
