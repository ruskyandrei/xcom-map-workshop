"""Prefabs pasted, taken out, checked and tested (prefab_commands.py): a paste recorded with exactly what it made, an
unpaste that takes out exactly that and keeps the rest, a check and a test whose findings name the prefab's own
pieces, a test followed to its end with its build kept for the other checks, and the failures: a moved revision, a lost
answer, a busy server, a failed test, a test of another revision, a test made stale. On a scratch computer with a
stand-in editor, then once against the real game where there is one."""
import os
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import mapmaking_fixtures as fx
import prefab_fixtures as pfx
from command_results import CONFLICT, FAILED, UNAVAILABLE, Stop
import map_runs
import prefab_commands
import prefab_doc
import workspace
import workspace_server


class Pasting(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.folder, self.base = pfx.make_map(self.ws, self.stand)
        self.dock = self.stand.add_prefab(pfx.prefab_document(name='Loading Dock'))

    def paste(self, *place, **more):
        return prefab_commands.paste(self.ws, self.stand.client, 'plaza', 'Loading Dock', *place,
                                     session=pfx.PastingPage(self.stand), **more)

    def test_a_paste_is_recorded_with_what_it_made(self):
        result = self.paste(10, 4.5, None, tile=True, deg=0)
        self.assertEqual(result.outcome(), 'ok', result.lines())
        record = self.folder.run(result.run).record['paste']
        self.assertEqual(record['prefab'], dict(id=self.dock['id'], name='Loading Dock', revision=1))
        self.assertEqual(record['target'], [pfx.ORIGIN[0] + 960, pfx.ORIGIN[1] + 432, pfx.ORIGIN[2]])    # (a half tile kept)
        self.assertEqual(record['tile'], [10, 4.5, 0])
        saved = self.stand.projects.load(self.base['id'])
        self.assertEqual(sorted(record['actors']), sorted(a['actor'] for a in saved['added']))
        self.assertEqual(record['groups'], [g['id'] for g in saved['groups']])
        self.assertEqual(record['buildings'], [b['id'] for b in saved['buildings']])
        self.assertEqual((record['before'], record['revision']), (1, 2))
        self.assertTrue((self.folder.runs / result.run / 'before-paste.json').is_file())

    def test_game_units_and_the_floor_by_default(self):
        result = self.paste(-1500.25, -700, None)
        self.assertEqual(self.folder.run(result.run).record['paste']['target'], [-1500.25, -700, pfx.ORIGIN[2]])

    def test_a_refused_paste_records_nothing(self):
        with self.assertRaises(Stop):
            prefab_commands.paste(self.ws, self.stand.client, 'plaza', 'Loading Dock', 0, 0,
                                  session=pfx.PastingPage(self.stand, fail='1 piece(s) can\'t be placed in this map'))
        self.assertFalse(list(self.folder.runs.glob('*/run.json')))

    def test_an_unknown_prefab_is_named(self):
        with self.assertRaises(Stop) as caught:
            prefab_commands.paste(self.ws, self.stand.client, 'plaza', 'Crane', 0, 0, session=pfx.PastingPage(self.stand))
        self.assertEqual(caught.exception.status, UNAVAILABLE)
        self.assertIn('Loading Dock', caught.exception.message)

    # ---- unpaste ---------------------------------------------------------------------------------------------------
    def test_an_unpaste_leaves_the_project_as_it_was_but_its_counters(self):
        pasted = self.paste(5, 5, None, tile=True)
        result = prefab_commands.unpaste(self.ws, self.stand.client, 'plaza', 'Loading Dock')
        self.assertEqual(result.outcome(), 'ok', result.lines())
        before = map_runs.read_json(self.folder.runs / pasted.run / 'before-paste.json')
        after = self.stand.projects.load(self.base['id'])
        same = lambda d: {k: v for k, v in d.items() if k not in ('revision', 'savedAt', 'nextSerial')}  # noqa: E731
        self.assertEqual(same(after), same(before))
        self.assertEqual(after['revision'], 3)
        self.assertEqual(self.folder.run(pasted.run).record['paste']['unpasted']['revision'], 3)
        with self.assertRaises(Stop) as caught:
            prefab_commands.unpaste(self.ws, self.stand.client, 'plaza', pasted.run)
        self.assertEqual(caught.exception.status, CONFLICT)         # (taken out already)

    def test_a_moved_piece_goes_and_an_unnamed_one_stays(self):
        pasted = self.paste(5, 5, None, tile=True)
        record = self.folder.run(pasted.run).record['paste']
        doc = self.stand.projects.load(self.base['id'])
        doc['added'][0]['location'] = [9999.0, 9999.0, 0.0]          # (moved by hand)
        mine = dict(copy.deepcopy(doc['added'][1]), id='3c0f8f0e-5d4b-4c48-9b7e-1c8a3f6d0a11', actor=pfx.P + 'Barrel_copy77')
        doc['added'].append(mine)                                    # (added by hand)
        doc['groups'].append(dict(id='by-hand', members=[dict(added=record['actors'][0]), dict(added=mine['actor']),
                                                         dict(added=record['actors'][1])]))
        self.stand.projects.save(self.base['id'], {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
        result = prefab_commands.unpaste(self.ws, self.stand.client, 'plaza', pasted.run)
        after = self.stand.projects.load(self.base['id'])
        self.assertEqual([a['actor'] for a in after['added']], [mine['actor']])
        self.assertEqual(after['buildings'], [])
        # the group made by hand lost two of its three members: gone, as the editor's reconcile has it
        self.assertEqual(after['groups'], [])
        self.assertEqual({f['code'] for f in result.findings}, {'group-member', 'group-dissolved'})

    def test_a_project_saved_meanwhile_is_a_conflict(self):
        pasted = self.paste(5, 5, None, tile=True)
        real = self.stand.client.project

        def saved_by_hand(project_id):
            doc = real(project_id)
            self.stand.projects.save(project_id, {k: v for k, v in doc.items() if k not in ('revision', 'savedAt')}, doc['revision'])
            return doc
        self.stand.client.project = saved_by_hand
        with self.assertRaises(Stop) as caught:
            prefab_commands.unpaste(self.ws, self.stand.client, 'plaza', pasted.run)
        self.assertEqual(caught.exception.status, CONFLICT)
        self.assertEqual(len(self.stand.projects.load(self.base['id'])['added']), 3)
        self.assertNotIn('unpasted', self.folder.run(pasted.run).record['paste'])

    def test_a_lost_answer_is_read_back(self):
        pasted = self.paste(5, 5, None, tile=True)
        self.stand.client.lose[('PUT', '/projects/%s/project.json' % self.base['id'])] = 1
        result = prefab_commands.unpaste(self.ws, self.stand.client, 'plaza', pasted.run)
        self.assertIn('lost-answer', [f['code'] for f in result.findings])
        self.assertEqual(self.stand.projects.load(self.base['id'])['added'], [])
        self.assertEqual(len(self.stand.asked('PUT', '/projects/')), 1)

    def test_no_recorded_paste(self):
        with self.assertRaises(Stop) as caught:
            prefab_commands.unpaste(self.ws, self.stand.client, 'plaza', 'Loading Dock')
        self.assertEqual(caught.exception.code, 'no-paste')


class Unpasted(unittest.TestCase):
    """The document without a paste (prefab_commands.unpasted), on records alone."""

    def test_nested_groups_partners_and_what_still_names_them(self):
        doc = dict(added=[dict(actor='a1'), dict(actor='a2'), dict(actor='keep', partner='a1'), dict(actor='keep2')],
                   buildings=[dict(id='b1'), dict(id='b9')],
                   groups=[dict(id='g1', members=[dict(added='a1'), dict(added='a2'), dict(building='b1')]),
                           dict(id='outer', members=[dict(group='g1'), dict(added='keep'), dict(added='keep2')]),
                           dict(id='small', members=[dict(added='a2'), dict(added='keep2')]),
                           dict(id='lonely', members=[dict(added='keep3')])],
                   lights=dict(bind='a2'))
        out, report = prefab_commands.unpasted(doc, dict(actors=['a1', 'a2', 'gone'], groups=['g1'], buildings=['b1']))
        self.assertEqual([a['actor'] for a in out['added']], ['keep', 'keep2'])
        self.assertIsNone(out['added'][0]['partner'])
        self.assertEqual(out['buildings'], [dict(id='b9')])
        self.assertEqual([g['id'] for g in out['groups']], ['outer', 'lonely'])     # (a group it did not touch stays as it is)
        self.assertEqual(out['groups'][0]['members'], [dict(added='keep'), dict(added='keep2')])
        self.assertEqual((report['missing'], report['dissolved'], report['named']), (['gone'], ['small'], ['lights.bind']))
        self.assertEqual(doc['added'][2]['partner'], 'a1')      # (the document given is left as it was)


class Checking(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.dock = self.stand.add_prefab(pfx.prefab_document(name='Loading Dock'))

    def test_findings_by_level_with_the_prefabs_own_names(self):
        self.stand.tests.check['issues'] += [dict(code='donor-changed', message='URB_Depot is not the file this prefab was saved from')]
        self.stand.size = dict(self.stand.measure(self.dock), outside=[pfx.P + 'PointLight_copy3'], bounds=[0, 0, -40, 288, 192, 200])
        result = prefab_commands.check(self.ws, self.stand.client, 'Loading Dock')
        self.assertEqual(result.outcome(), 'ok', result.lines())
        by = {f['code']: f for f in result.findings}
        self.assertEqual(by['floor-headroom']['level'], 'warning')
        self.assertEqual(by['floor-headroom']['message'], 'XComDestructibleActor_7_copy2 has XComDestructibleActor_7_copy1 less than 150 units over it')
        self.assertEqual(by['floor-headroom']['where'], 'XComDestructibleActor_7_copy2')
        self.assertEqual((by['donor-changed']['level'], by['outside-grid']['level']), ('judge', 'judge'))
        sent = self.stand.asked('POST', '/prefab-tests/check')[0][2]['snapshot']
        self.assertEqual((sent['id'], sent['revision']), (self.dock['id'], 1))

    def test_a_foot_under_the_grid_reaches_none(self):
        # the server names what reaches out of the grid's heights by more than half a unit; a piece's foot under
        # height 0 as the game's walls have it (16 under) is no part out of the grid, a piece deeper is to judge, and
        # so is a building's floor box under it
        bottoms = {pfx.P + 'XComDestructibleActor_7_copy1': -0.62, pfx.P + 'XComDestructibleActor_7_copy2': -16.4,
                   pfx.P + 'PointLight_copy3': -30.0}

        def size(body):
            pieces = body['document']['pieces']
            if len(pieces) == 1 and not body['document']['buildings']:
                z = bottoms[pieces[0]['actor']]
                return dict(bounds=[0, 0, z, 96, 96, z + 80], tiles=[1, 1], unknown=[], outside=[], warnings=[])
            return dict(bounds=[0, 0, -30, 288, 192, 204], tiles=[3, 2], unknown=[], warnings=[],
                        outside=[pfx.P + 'XComDestructibleActor_7_copy1', pfx.P + 'XComDestructibleActor_7_copy2',
                                 pfx.P + 'PointLight_copy3', 'Dock'])
        self.stand.editor.routes[('POST', '/prefabs/size')] = size
        result = prefab_commands.check(self.ws, self.stand.client, 'Loading Dock')
        judged = sorted(f['where'] for f in result.findings if f['code'] == 'outside-grid')
        self.assertEqual(judged, ['Dock', 'PointLight_copy3'])          # (the building's floor box from -10)
        self.assertIn('from -10.0 to 204.0', ' '.join(f['message'] for f in result.findings if f.get('where') == 'Dock'))
        [edge] = [f for f in result.findings if f['code'] == 'grid-edge']
        self.assertEqual(edge['level'], 'note')
        self.assertIn('XComDestructibleActor_7_copy1 from -0.62', edge['message'])
        self.assertIn('XComDestructibleActor_7_copy2 from -16.40', edge['message'])
        self.assertTrue(edge['message'].startswith('2 part(s)'), edge['message'])

    def test_a_piece_left_out_fails_and_a_refusal_is_said(self):
        self.stand.tests.check = dict(ready=True, refused='The 300 by 300 tile prefab is too large to test', leftOut=1, stage=None,
                                      issues=[dict(code='piece-geometry', message='Left out: the geometry could not be read',
                                                   leftOut=True, actor=pfx.P + 'XComDestructibleActor_7_copy1'),
                                              dict(code='off-grid', message='PrefabTest_copy1 is off the grid')])
        result = prefab_commands.check(self.ws, self.stand.client, self.dock['id'])
        self.assertEqual(result.outcome(), FAILED)
        codes = {(f['level'], f['code']) for f in result.findings}
        self.assertIn(('error', 'refused'), codes)
        self.assertIn(('error', 'piece-geometry'), codes)
        # (a piece left out shifts the stage's names: they are left as the stage's)
        self.assertIn('PrefabTest_copy1 is off the grid', [f['message'] for f in result.findings])

    def test_an_unprepared_stage_is_prepared_then_checked_or_skipped(self):
        answers = [dict(ready=False, message='The blank map has no export yet.'), dict(ready=True, refused=None, issues=[], leftOut=0, stage=[36, 36])]
        self.stand.editor.routes[('POST', '/prefab-tests/check')] = lambda body: answers.pop(0) if len(answers) > 1 else answers[0]
        result = prefab_commands.check(self.ws, self.stand.client, 'Loading Dock')
        self.assertEqual((result.outcome(), result.findings), ('ok', []))
        self.stand.editor.routes[('POST', '/prefab-tests/check')] = lambda body: dict(ready=False, message='not yet')
        result = prefab_commands.check(self.ws, self.stand.client, 'Loading Dock')
        self.assertEqual([f['level'] for f in result.findings], ['skipped'])


class Deleting(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.dock = self.stand.add_prefab(pfx.prefab_document(name='Loading Dock'))
        self.shed = self.stand.add_prefab(pfx.prefab_document(name='Shed'))
        for prefab_id in (self.dock['id'], self.shed['id']):
            self.stand.editor.routes[('DELETE', prefab_doc.prefab_path(prefab_id))] = \
                lambda body, prefab_id=prefab_id: pfx.answer_of(lambda: self.stand.prefabs.delete(prefab_id))

    def test_a_prefab_out_of_the_workspaces_library_by_name_or_id(self):
        result = prefab_commands.delete(self.stand.client, 'Shed')
        self.assertEqual(result.outcome(), 'ok', result.lines())
        self.assertEqual([p['name'] for p in self.stand.prefabs.list()], ['Loading Dock'])
        self.assertTrue(Path(result.data['kept']).is_file())         # (the server keeps its file aside)
        self.assertIn('out of the workspace\'s library', result.summary)
        prefab_commands.delete(self.stand.client, self.dock['id'])
        self.assertEqual(self.stand.prefabs.list(), [])
        with self.assertRaises(Stop) as caught:
            prefab_commands.delete(self.stand.client, 'Shed')
        self.assertEqual(caught.exception.status, UNAVAILABLE)

    def test_a_name_two_prefabs_have_is_refused(self):
        twin = self.stand.add_prefab(pfx.prefab_document(name='Shed'))
        with self.assertRaises(Stop) as caught:
            prefab_commands.delete(self.stand.client, 'Shed')
        self.assertEqual((caught.exception.status, caught.exception.code), (CONFLICT, 'prefab-name'))
        self.assertEqual(len(self.stand.prefabs.list()), 3)
        self.stand.editor.routes[('DELETE', prefab_doc.prefab_path(twin['id']))] = \
            lambda body: pfx.answer_of(lambda: self.stand.prefabs.delete(twin['id']))
        prefab_commands.delete(self.stand.client, twin['id'])         # (by its id)
        self.assertEqual(sorted(p['name'] for p in self.stand.prefabs.list()), ['Loading Dock', 'Shed'])


class Testing(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.dock = self.stand.add_prefab(pfx.prefab_document(name='Loading Dock'))

    def run_test(self, **more):
        return prefab_commands.test(self.ws, self.stand.client, 'Loading Dock', quick=more.pop('quick', True), **more)

    def test_a_test_followed_to_ready_and_its_build_kept_for_the_checks(self):
        result = self.run_test()
        self.assertEqual(result.outcome(), 'ok', result.lines())
        record = prefab_commands.test_records(self.ws, self.dock['id'])[0]
        self.assertEqual((record['phase'], record['quick'], record['prefab']['revision']), ('ready', True, 1))
        self.assertEqual(record['translation'], pfx.STAGE_SHIFT)
        # the stage's places and tiles said in units and ways: what to take for the prefab's own
        stage = next(f['message'] for f in result.findings if f['code'] == 'stage')
        self.assertIn('a prefab place plus the translation (%g, %g, %g) in game units' % tuple(pfx.STAGE_SHIFT), stage)
        self.assertIn('take %g from x' % pfx.STAGE_SHIFT[0], stage)
        self.assertIn('the prefab\'s tile (0, 0) being the stage\'s (4, 6), so take 4 from i and 6 from j', stage)
        self.assertEqual(record['names'], {'PrefabTest_copy1': 'XComDestructibleActor_7_copy1', 'PrefabTest_copy2': 'XComDestructibleActor_7_copy2',
                                           'PrefabTest_copy3': 'PointLight_copy3'})
        self.assertIn('XComDestructibleActor_7_copy2 has XComDestructibleActor_7_copy1', ' '.join(f['message'] for f in result.findings))
        folder, manifest, translation = prefab_commands.test_build(self.ws, 'Loading Dock')
        self.assertEqual((folder, manifest['buildId'], translation), (Path(record['folder']), record['buildId'], pfx.STAGE_SHIFT))
        self.assertEqual(prefab_commands.test_build(self.ws, self.dock['id'], client=self.stand.client)[0], folder)
        self.assertFalse(list(prefab_commands.tests_folder(self.ws, self.dock['id']).glob('request-*')))
        posted = self.stand.asked('POST', '/prefab-tests')
        self.assertEqual(len(posted), 1)
        self.assertEqual(set(posted[0][2]), {'snapshot', 'requestId', 'quick'})
        self.assertFalse(self.stand.asked('POST', '/prefab-tests/%s/play' % record['test']))       # (never played)
        # its next steps are the commands that read this build
        self.assertIn('mapmaker check build --prefab "Loading Dock", then mapmaker check cover --prefab "Loading Dock"', result.next)

    def test_a_lost_answer_is_the_same_request_again_and_one_test(self):
        self.stand.client.lose[('POST', '/prefab-tests')] = 1
        result = self.run_test()
        self.assertEqual(result.outcome(), 'ok', result.lines())
        posted = self.stand.asked('POST', '/prefab-tests')
        self.assertEqual(len(posted), 2)
        self.assertEqual(posted[0][2], posted[1][2])
        self.assertEqual(len(self.stand.tests.jobs), 1)

    def test_an_answer_lost_twice_keeps_the_request_for_the_next_run(self):
        self.stand.client.lose[('POST', '/prefab-tests')] = 2
        with self.assertRaises(Stop) as caught:
            self.run_test()
        self.assertEqual((caught.exception.status, caught.exception.code), (UNAVAILABLE, 'lost-answer'))
        kept = list(prefab_commands.tests_folder(self.ws, self.dock['id']).glob('request-*.json'))
        self.assertEqual(len(kept), 1)
        self.run_test()
        self.assertEqual(len(self.stand.tests.jobs), 1)            # (the next run asked again with the same request)
        self.assertEqual(len({c[2]['requestId'] for c in self.stand.asked('POST', '/prefab-tests') if c[1] == '/prefab-tests'}), 1)

    def test_a_busy_server_is_a_conflict(self):
        self.stand.tests.busy = ('build-busy', 'Freight Yard is building. Try again when it finishes.')
        with self.assertRaises(Stop) as caught:
            self.run_test()
        self.assertEqual((caught.exception.status, caught.exception.code), (CONFLICT, 'build-busy'))
        self.assertFalse(list(prefab_commands.tests_folder(self.ws, self.dock['id']).glob('request-*.json')))

    def test_a_failed_test_fails_and_is_recorded(self):
        self.stand.tests.end = 'failed'
        with self.assertRaises(Stop) as caught:
            self.run_test()
        self.assertEqual((caught.exception.status, caught.exception.code), (FAILED, 'test-failed'))
        self.assertEqual(prefab_commands.test_records(self.ws, self.dock['id'])[0]['phase'], 'failed')
        with self.assertRaises(Stop) as caught:
            prefab_commands.test_build(self.ws, 'Loading Dock')
        self.assertEqual(caught.exception.code, 'no-test')

    def test_a_test_of_another_revision_is_refused(self):
        real = self.stand.tests.view
        self.stand.tests.view = lambda job: dict(real(job), source=dict(id=self.dock['id'], revision=7))
        with self.assertRaises(Stop) as caught:
            self.run_test()
        self.assertEqual((caught.exception.status, caught.exception.code), (CONFLICT, 'other-test'))

    def test_a_test_whose_prefab_was_saved_since_or_whose_package_changed_is_stale(self):
        self.run_test()
        folder, _, _ = prefab_commands.test_build(self.ws, 'Loading Dock')
        upk = next((folder / 'CookedPCConsole').glob('*.upk'))
        upk.write_bytes(b'built again')
        with self.assertRaises(Stop) as caught:
            prefab_commands.test_build(self.ws, 'Loading Dock')
        self.assertEqual(caught.exception.status, UNAVAILABLE)      # (a file that differs from its manifest: no whole package)
        self.run_test()
        self.stand.prefabs.save(self.dock['id'], {k: v for k, v in self.stand.prefabs.load(self.dock['id']).items()
                                                  if k not in ('revision', 'savedAt')}, 1)
        with self.assertRaises(Stop) as caught:
            prefab_commands.test_build(self.ws, 'Loading Dock')
        self.assertEqual((caught.exception.status, caught.exception.code), (CONFLICT, 'stale-test'))

    def test_a_package_that_names_another_test_is_stale(self):
        # a test is told by its own identity: the test's id as its stage project's, quick or full, the snapshot it built
        self.run_test()
        folder, manifest, _ = prefab_commands.test_build(self.ws, 'Loading Dock')
        for field, change in (('test', lambda m: m['project'].update(id='00000000-0000-4000-8000-00000000beef')),
                              ('mode', lambda m: m.update(quick=not m['quick'])),
                              ('snapshot', lambda m: m['prefabTest'].update(snapshotHash='0' * 64))):
            with self.subTest(field):
                changed = copy.deepcopy(manifest)
                change(changed)
                map_runs.write_json(folder / 'manifest.json', changed)
                with self.assertRaises(Stop) as caught:
                    prefab_commands.test_build(self.ws, 'Loading Dock')
                self.assertEqual((caught.exception.status, caught.exception.code), (CONFLICT, 'stale-test'))
        map_runs.write_json(folder / 'manifest.json', manifest)
        self.assertEqual(prefab_commands.test_build(self.ws, 'Loading Dock')[0], folder)

    def test_a_test_that_does_not_end_in_time_says_how_to_follow_it(self):
        self.stand.tests.polls = 10 ** 6
        with self.assertRaises(Stop) as caught:
            self.run_test(wait=5)
        self.assertEqual(caught.exception.code, 'timeout')
        self.assertIn('follows the same test', caught.exception.next)


@unittest.skipUnless(fx.VENDOR.is_file(), 'the page\'s three.js is not installed (python tools/viewer/setup_vendor.py)')
class RealGame(unittest.TestCase):
    """Against the real game, on a workspace's own test server: a prefab made from numbers (copies and a made wall)
    saved, checked and tested quick on the editor's stage, pasted into a new cleared map and taken out again (the
    project as it was but for the server's metadata and counters), and the time set to 19:30 and read back. Skips
    without a game install or a headless browser."""
    MAP = 'URB_Trainyard'

    @classmethod
    def setUpClass(cls):
        if not os.environ.get('XCOM_PRE_RELEASE_TESTS'):
            raise unittest.SkipTest('a whole run of the map maker on a real map (minutes): a pre-release check, '
                                    'run_tests.py --pre-release sets XCOM_PRE_RELEASE_TESTS')
        import page_runner
        import settings as editor_settings
        try:
            game, note = editor_settings.game_install(editor_settings.load_settings())
        except (OSError, ValueError) as error:
            game, note = None, str(error)
        if game is None:
            raise unittest.SkipTest('no game install in the editor\'s settings (%s)' % note)
        probe = page_runner.probe()
        if not probe['ok']:
            raise unittest.SkipTest('no headless browser: %s' % probe['detail'])
        if all(workspace_server.port_taken(p) for p in range(8790, 8800)):
            raise unittest.SkipTest('no test port of 8790-8799 is free')
        cls.home = Path(tempfile.mkdtemp(prefix='mapmaking-prefabs-'))
        try:
            workspace.init(cls.home / 'work space')
            cls.ws = workspace.Workspace(cls.home / 'work space')
            workspace_server.start(cls.ws)
        except BaseException:
            shutil.rmtree(cls.home, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            workspace_server.stop(cls.ws, wait=600)
        finally:
            shutil.rmtree(cls.home, ignore_errors=True)

    def run_main(self, *argv):
        import io
        import sys
        import mapmaker
        out, err, real = io.StringIO(), io.StringIO(), (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = out, err
        try:
            code = mapmaker.main([str(a) for a in argv] + ['--json', '--workspace', str(self.ws.root)])
        finally:
            sys.stdout, sys.stderr = real
        answer = json.loads(out.getvalue())
        self.assertEqual(code, 0, json.dumps(answer)[:2000])
        return answer

    def test_a_prefab_from_numbers_through_to_a_map_and_back_and_the_time_of_day(self):
        import piece_sources
        self.run_main('prepare', self.MAP, '--no-library')
        client = workspace_server.client_of(self.ws, timeout=600)
        sources = piece_sources.Sources(None, client)
        p = prefab_doc.Prefab('Numbers Shed', (6, 4), sources, client)
        # (resolved once and passed as it is: a source named again is held to the whole piece library, which a cold
        # workspace reads in a minute)
        crate = sources.actor(self.MAP, 'XComDestructibleActor_103')
        crates = []
        for k in range(3):
            crates += p.copy(crate, 96 * (1 + k) + 48, 96 + 48, 0, deg=90 * k)
        p.wall(sources.look('wall', 'Core 256 Facade'), 0, 3 * 96, 0, 0, 6 * 96, openings=[dict(x0=192, x1=288, z0=0, z1=200)])
        p.cover('low', 96, 96, 0, 288, 96, on=crates)
        p.point(288, 192, 220, (255, 214, 170), 1.2, 512)
        p.building('Shed', [[[0, 0, -10, 576, 384, 204]]])
        saved = p.save()
        self.assertEqual((saved['revision'], saved['unknown']), (1, []))
        check = self.run_main('prefab', 'check', 'Numbers Shed')
        self.assertFalse([f for f in check['findings'] if f['level'] == 'error'], check['findings'])
        test = self.run_main('prefab', 'test', 'Numbers Shed', '--quick')
        folder, manifest, translation = prefab_commands.test_build(self.ws, 'Numbers Shed')
        self.assertTrue(folder.is_dir() and manifest['quick'] and len(translation) == 3)
        self.assertEqual(test['data']['translation'], translation)
        self.run_main('new', self.MAP, 'Numbers Yard', '--key', 'yard')
        pasted = self.run_main('prefab', 'paste', 'yard', 'Numbers Shed', 10, 10, '--tile')
        self.assertEqual(len(pasted['data']['actors']), 6)       # (three crates, the wall, the cover block, the light)
        folder = map_runs.map_of(self.ws, 'yard')
        before = map_runs.read_json(folder.runs / pasted['run'] / 'before-paste.json')
        self.run_main('prefab', 'unpaste', 'yard', pasted['run'])
        after = client.project(folder.record()['id'])
        same = lambda d: {k: v for k, v in d.items() if k not in ('revision', 'savedAt', 'nextSerial')}  # noqa: E731
        self.assertEqual(same(after), same(before))
        timed = self.run_main('settings', 'time', 'yard', '19.5')
        sun = client.project(folder.record()['id'])['sun']
        self.assertLessEqual(abs(sun['time'] - 19.5) * 60, 1)
        self.assertTrue(timed['data']['words'].startswith('19:30'), timed['data']['words'])
