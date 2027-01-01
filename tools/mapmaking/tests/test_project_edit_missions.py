"""A fetched project's change lists on what a mission plays on (change_missions.py through mapmaker patch apply): the
base map's alien spawn points moved by whole tiles (an amount that is not refused with the reason), copied and given
values by the compiler's own rule, no-spawn volumes placed and sized freely, landing zones added, set, moved, turned by
quarter turns and deleted by the editor's rule for a zone (spawns.valid_zone, the page's twin), and the missions the
map serves; an unrelated mission and every other record kept byte for byte on the saved file. Through mapmaker.main on
the made-up depot (edit_fixtures.py) with its spawn kit: a Meld point and a no-spawn volume beside the two pods. No game
install is read; RealGame (XCOM_PRE_RELEASE_TESTS) moves pods of a real map, builds it quick and checks its play."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import mapmaking_fixtures as fx
import edit_fixtures as ef
import spine_fixtures as sf
import change_lists

P = ef.P
KEYS = ('added', 'overrides', 'landingZones', 'missions', 'nextSerial', 'skyranger')


class PodTemplates(unittest.TestCase):
    def test_page_and_change_lists_agree_about_pod_templates(self):
        from change_missions import copy_template_why
        for entry, why in json.loads(Path(__file__).with_name('pod_copy_cases.json').read_bytes()):
            self.assertEqual(copy_template_why(entry) or '', why, entry)


class Missions(fx.Computer):
    def setUp(self):
        super().setUp()
        self.depot()

    def depot(self, name='work space'):
        self.ws = self.workspace(name)
        self.stand = sf.Stand(self, self.ws, library=ef.library())
        self.folder, self.saved = ef.fetched(self.ws, self.stand, spawn_kit=True)
        self.id = self.saved['id']

    def apply(self, changes, operation='op-1', **more):
        value = ef.change_list(self.ws, self.id, operation, changes, **more)
        with self.stand.serving():
            code, answer, err = sf.run_main('patch', 'apply', 'depot', ef.write_list(self.home, value), '--workspace', self.ws.root)
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err)
        return code, answer

    def now(self):
        return ef.copy_now(self.ws, self.id)


class Acceptance7c(Missions):
    """The plan's case: specified alien spawns moved, an unrelated mission kept."""

    def test_pods_move_by_whole_tiles_and_the_other_mission_stays(self):
        before, _, _ = self.now()
        code, answer = self.apply([dict(op='move', target='base:XComAlienPod_0', by=[192, 96, 0]),
                                   dict(op='move', target='base:XComAlienPod_1', to=[ef.SPAWN[0] + 96 * 4, ef.SPAWN[1] - 96 * 3, ef.SPAWN[2] + 64]),
                                   dict(op='missions', drop=[0])], 'pods')
        self.assertEqual(code, 0, answer)
        after, _, _ = self.now()
        self.assertEqual(ef.override_of(after, 'XComAlienPod_0'), dict(
            target=dict(package=ef.MAP, level='base', actor=P + 'XComAlienPod_0'), location=[ef.SPAWN[0] + 192, ef.SPAWN[1] + 96, ef.SPAWN[2]],
            rotation=[0, 0, 0]))
        self.assertEqual(ef.override_of(after, 'XComAlienPod_1')['location'], [ef.SPAWN[0] + 96 * 4, ef.SPAWN[1] - 96 * 3, ef.SPAWN[2] + 64])
        self.assertEqual(ef.override_of(after, 'XComAlienPod_1')['rotation'], [0, 16384, 0])
        # (the unrelated mission, the added TerrorSite, exactly as it was; the first entry dropped)
        self.assertEqual(after['missions'], [before['missions'][1]])
        self.assertEqual(json.dumps(after['missions'][0]), json.dumps(before['missions'][1]))
        self.assertEqual(ef.unrelated(after, ('overrides', 'missions')), ef.unrelated(before, ('overrides', 'missions')))
        self.assertEqual([c['part'] for c in answer['data']['diff']['changes']].count('overrides'), 2)
        # inspect reads them where they went: two tiles across and one down, on their own tiles' lattice
        with self.stand.serving():
            code, seen, _ = sf.run_main('inspect', 'depot', '--kind', 'spawn', '--workspace', self.ws.root)
        pods = {e['target']: e for e in seen['data']['entries']}
        self.assertEqual((pods['base:XComAlienPod_0']['status'], pods['base:XComAlienPod_0']['tile'][:2]), ('moved', [8.5, 21.5]))

    def test_a_pod_moved_off_its_tiles_is_refused_with_the_reason(self):
        _, data, _ = self.now()
        code, answer = self.apply([dict(op='move', target='base:XComAlienPod_0', by=[100, 0, 0])], 'pod-off')
        self.assertEqual((code, answer['data']['code']), (1, 'per-tile'), answer)
        self.assertIn('whole tiles (96)', answer['summary'])
        self.assertEqual(self.now()[1], data)
        # (a no-spawn volume is placed by its box, freely: snap off keeps any amount)
        code, answer = self.apply([dict(op='move', target='base:XComNoSpawnVolume_3', by=[10.5, 0, 0])], 'volume-free')
        self.assertEqual(code, 0, answer)
        self.assertEqual(ef.override_of(self.now()[0], 'XComNoSpawnVolume_3')['box'][0], ef.VOLUME[0] + 10.5)


class EachMissionOperation(Missions):
    """Each operation of stage 7c: a valid change saved with the rest as it was, an invalid one refused with nothing
    saved."""

    CASES = [
        ('spawn', dict(op='spawn', **{'from': 'base:XComAlienPod_0'}, tile=[8, 22], spawn=dict(use=True)),
         dict(op='spawn', **{'from': 'base:XComAlienPod_0'}, tile=[8.5, 22]), 'per-tile'),
        ('volume', dict(op='volume', box=[-1000, 3000, -40, -800, 3200, 200], spawn=dict(civilians=False)),
         dict(op='volume', box=[-800, 3000, -40, -1000, 3200, 200]), 'bad-box'),
        ('box', dict(op='box', target='base:XComNoSpawnVolume_3', box=[0, 3000, -40, 300, 3300, 200]),
         dict(op='box', target='base:XComAlienPod_0', box=[0, 3000, -40, 300, 3300, 200]), 'not-volume'),
        ('zone', dict(op='zone', at=[0, 2000, 32], direction='east', mission=['Depot_Night'], flight='03'),
         dict(op='zone', at=[0, 2000, 32], kind='sideways'), 'bad-zone'),
        ('zone-set', dict(op='zone-set', target='zone:lz1', set=dict(flight='02', kind='inside')),
         dict(op='zone-set', target='zone:lz1', set=dict(direction='up')), 'bad-zone'),
        ('intro', dict(op='intro', kind='rope'), dict(op='intro', kind='unknown'), 'bad-intro'),
        ('missions', dict(op='missions', add=[dict(kind='Abduction')]), dict(op='missions', add=[dict(record=5)]), 'bad-mission'),
    ]

    def test_each_operation_valid_and_invalid(self):
        self.assertEqual({c[0] for c in self.CASES}, {n for n, op in change_lists.OPERATIONS.items() if op.stage == '7c'})
        for name, good, bad, finding in self.CASES:
            with self.subTest(name):
                self.depot('work space %s' % name)
                before, data, _ = self.now()
                code, answer = self.apply([bad], 'bad-' + name)
                self.assertEqual((code, answer['data'].get('code')), (1, finding), answer)
                self.assertEqual(self.now()[1], data)
                code, answer = self.apply([good], 'good-' + name)
                self.assertEqual(code, 0, answer)
                after = self.now()[0]
                self.assertTrue(answer['data']['diff']['changes'])
                self.assertEqual(ef.unrelated(after, KEYS), ef.unrelated(before, KEYS))
                self.assertEqual(after['futureField'], dict(kept=[1, 2.5, 'three']))

    def test_rope_intro_round_trip_preserves_zones(self):
        # The retained mission and the added one both use the map's native rope stream.
        sf.write_scene(self.ws.cache, dict(ef.scene_data(True), lightMetadata=dict(version=1, areaMatcher=1)))
        (self.game / 'XEW/XComGame/Config/DefaultMaps.ini').write_bytes(
            ('Maps=(Name="%s", MissionType=eMission_Abduction, '
             'StreamingMaps[0]=(MapName="CIN_FastropeIntros"))\n' % ef.MAP).encode())
        before = self.now()[0]
        code, answer = self.apply([dict(op='intro', kind='rope')], 'rope')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.now()[0]['skyranger'], dict(rope=True))
        self.assertEqual(self.now()[0]['landingZones'], before['landingZones'])
        code, answer = self.apply([dict(op='intro', kind='default')], 'back')
        self.assertEqual(code, 0, answer)
        self.assertNotIn('skyranger', self.now()[0])
        self.assertEqual(self.now()[0]['landingZones'], before['landingZones'])

    def test_spawn_values_by_the_compilers_rule(self):
        code, answer = self.apply([dict(op='values', target='base:XComAlienPod_0', values=dict(difficulty='Easy'))], 'pod-meld-value')
        self.assertEqual((code, answer['data']['code']), (1, 'bad-spawn-values'), answer)
        self.assertIn('has no difficulty', answer['summary'])
        code, answer = self.apply([dict(op='values', target='base:XComMeldContainerSpawnPoint_2', values=dict(destroyedOnTurn=150))], 'meld-turn')
        self.assertEqual((code, answer['data']['code']), (1, 'bad-spawn-values'), answer)
        code, answer = self.apply([dict(op='values', target='base:XComMeldContainerSpawnPoint_2', values=dict(difficulty='Hard', spawnGroup=1)),
                                   dict(op='values', target='base:XComAlienPod_0', values=dict(use=False))], 'values')
        self.assertEqual(code, 0, answer)
        after = self.now()[0]
        # (a value the map has already, spawnGroup 1, is no override's)
        self.assertEqual(ef.override_of(after, 'XComMeldContainerSpawnPoint_2')['spawn'], dict(difficulty='Hard'))
        self.assertEqual(ef.override_of(after, 'XComAlienPod_0')['spawn'], dict(use=False))

    def test_a_copy_of_a_pod_that_is_not_plain_is_refused(self):
        code, answer = self.apply([dict(op='spawn', **{'from': 'base:XComAlienPod_1'}, tile=[3, 3])], 'commander')
        self.assertEqual((code, answer['data']['code']), (1, 'not-copyable'), answer)
        self.assertIn('the commander\'s place', answer['summary'])
        code, answer = self.apply([dict(op='spawn', ref='copy', **{'from': 'base:XComAlienPod_0'}, tile=[3, 4, 1])], 'plain')
        self.assertEqual(code, 0, answer)
        made = next(r for r in self.now()[0]['added'] if 'added:' + r['id'] == answer['data']['refs']['copy'])
        self.assertEqual((made['kind'], made['actor'], made['location']),
                         ('pod', P + 'XComAlienPod_0_copy5', [ef.ORIGIN[0] + 96 * 3 + 48, ef.ORIGIN[1] + 96 * 4 + 48, ef.SPAWN[2] + 64]))
        self.assertEqual(made['from'], dict(package=ef.MAP, level='base', actor=P + 'XComAlienPod_0'))

    def test_volumes_from_another_map_need_only_boxes_and_switches(self):
        boxes = [[-1000.5, 3000, -40, -800, 3200, 200], [-680, 2901.25, 25, -400, 3000, 225]]
        changes = [dict(op='volume', box=box, spawn=dict(aliens=i == 0, civilians=i == 1)) for i, box in enumerate(boxes)]
        code, answer = self.apply(changes, 'volumes')
        self.assertEqual(code, 0, answer)
        made = [r for r in self.now()[0]['added'] if r.get('kind') == 'noSpawn']
        self.assertEqual([(r['box'], r['spawn']) for r in made], [(c['box'], c['spawn']) for c in changes])
        self.assertTrue(all('from' not in r for r in made))

    def test_zones_turn_by_quarter_turns_move_freely_and_go(self):
        code, answer = self.apply([dict(op='rotate', target='zone:lz1', by=45)], 'zone-45')
        self.assertEqual((code, answer['data']['code']), (1, 'zone-turn'), answer)
        code, answer = self.apply([dict(op='rotate', target='zone:lz1', by=90), dict(op='move', target='zone:lz1', by=[10.25, 0, 0])], 'zone-turn-move')
        self.assertEqual(code, 0, answer)
        zone = self.now()[0]['landingZones'][0]
        self.assertEqual((zone['direction'], zone['location'][0]), ('east', ef.tile_x(10) + 10.25))
        code, answer = self.apply([dict(op='zone', ref='two', at=[0, 0, 0], mission=['Depot_Night']),
                                   dict(op='zone', at=[96, 0, 0], mission=['Depot_Night'])], 'ticked-twice')
        self.assertEqual((code, answer['data']['code']), (1, 'zone-ticks'), answer)
        code, answer = self.apply([dict(op='delete', target='zone:lz1')], 'zone-gone')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.now()[0]['landingZones'], [])

    def test_the_missions_list_as_the_build_can_write_it(self):
        code, answer = self.apply([dict(op='missions', set=None)], 'every')
        self.assertEqual(code, 0, answer)
        self.assertNotIn('missions', self.now()[0])         # (no list: every one of the base map's)
        code, answer = self.apply([dict(op='missions', set=[dict(record=1), dict(record=1)])], 'twice')
        self.assertEqual((code, answer['data']['code']), (1, 'mission-twice'), answer)
        code, answer = self.apply([dict(op='missions', set=[dict(record=0)], add=[dict(kind='Abduction')])], 'both')
        self.assertEqual(code, 2, answer)


class RealGame(unittest.TestCase):
    """Against the real game, on a workspace's own test server: a project of the user's kept with the map's own pieces
    (a fence and a gate of a real map), alien pods moved by whole tiles, two lights and a prefab from numbers pasted by
    the real page on a disposable copy, a fence section replaced by the map's own gate, then a quick build and its
    checks: the built pods stand where the list put them and the play check finds their routes. Skips without a game
    install, a headless browser or a free test port."""
    MAP = 'URB_FastFood'

    @classmethod
    def setUpClass(cls):
        if not os.environ.get('XCOM_PRE_RELEASE_TESTS'):
            raise unittest.SkipTest('a whole run of the map maker on a real map (minutes): a pre-release check, '
                                    'run_tests.py --pre-release sets XCOM_PRE_RELEASE_TESTS')
        import page_runner
        import settings as editor_settings
        import workspace
        import workspace_server
        try:
            game, note = editor_settings.game_install(editor_settings.load_settings())
        except (OSError, ValueError) as error:
            game, note = None, str(error)
        if game is None:
            raise unittest.SkipTest('no game install in the editor\'s settings (%s)' % note)
        probe = page_runner.probe()
        if not probe['ok']:
            raise unittest.SkipTest('no headless browser: %s' % probe['detail'])
        if not (fx.REPO / 'tools' / 'viewer' / 'web' / 'vendor').is_dir():
            raise unittest.SkipTest('the page\'s vendor folder is not in this checkout')
        if all(workspace_server.port_taken(p) for p in range(8790, 8800)):
            raise unittest.SkipTest('no test port of 8790-8799 is free')
        cls.home = Path(tempfile.mkdtemp(prefix='mapmaking-edits-'))
        try:
            workspace.init(cls.home / 'work space')
            cls.ws = workspace.Workspace(cls.home / 'work space')
            workspace_server.start(cls.ws)
        except BaseException:
            shutil.rmtree(cls.home, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        import workspace_server
        try:
            workspace_server.stop(cls.ws, wait=600)
        finally:
            shutil.rmtree(cls.home, ignore_errors=True)

    def run_main(self, *argv, code=0):
        import io
        import sys
        import mapmaker
        out, err, real = io.StringIO(), io.StringIO(), (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = out, err
        try:
            got = mapmaker.main([str(a) for a in argv] + ['--json', '--workspace', str(self.ws.root)])
        finally:
            sys.stdout, sys.stderr = real
        answer = json.loads(out.getvalue())
        if code is not None:
            self.assertEqual(got, code, json.dumps(answer)[:3000])
        return answer

    def users_project(self, client, scene):
        """A project of the map as the user keeps one (nothing cleared), laid out as a fetch leaves it."""
        import map_runs
        import projects
        import uuid
        offer = client.post('/projects/output-names', dict(name='Edited Fast Food', map=self.MAP, target=None))
        project_id = str(uuid.uuid4())
        document = dict(schema=projects.SCHEMA, schemaVersion=projects.SCHEMA_VERSION, id=project_id, name='Edited Fast Food', mode='edit',
                        source=dict(map=self.MAP, sha256=scene.s['source']['sha256'], exporterVersion=scene.s.get('exporterVersion')),
                        overrides=[], added=[], groups=[], cleared=dict(pieces={}, lights={}, effects={}, triggers={}), landingZones=[],
                        output=offer['output'],
                        view=dict(camera=[0, 3000, 0], target=[0, 0, 0]), nextSerial=0)
        saved = client.save_project(project_id, document, 0)
        data = projects.ProjectStore(self.ws.projects).path(project_id).read_bytes()
        folder = map_runs.MapFolder(self.ws, 'food')
        folder.published.mkdir(parents=True)
        (folder.published / 'baseline.json').write_bytes(data)
        map_runs.write_json(folder.published / 'record.json', dict(how='fetch', id=project_id, revision=saved['revision'], sha256=sf.sha256(data)))
        folder.write_record(id=project_id, name=document['name'], map=self.MAP, sha256=document['source']['sha256'],
                            editor='http://127.0.0.1:8799', copy=dict(sha256=sf.sha256(data), base=saved['revision']))
        return project_id

    def change(self, project_id, operation, changes):
        import projects
        data = projects.ProjectStore(self.ws.projects).path(project_id).read_bytes()
        value = dict(format='mapmaker-changes', version=1, project=project_id, operation=operation, changes=changes,
                     copy=dict(sha256=sf.sha256(data), revision=json.loads(data)['revision']))
        path = self.home / ('%s.json' % operation)
        path.write_text(json.dumps(value), encoding='utf-8', newline='\n')
        return self.run_main('patch', 'apply', 'food', path)

    def test_fence_gate_lights_prefab_and_pods_on_a_real_map(self):
        import game_scene
        import piece_sources
        import prefab_doc
        import workspace_server
        self.run_main('prepare', self.MAP, '--no-library')
        client = workspace_server.client_of(self.ws, timeout=600)
        scene = game_scene.open_scene(self.ws, self.MAP)
        project_id = self.users_project(client, scene)
        # the user's project built as it is first: what its checks find there is the map's own, not the change's
        self.run_main('build', 'food', '--quick')
        before = {kind: self.errors(self.run_main('check', kind, 'food', code=None)) for kind in ('build', 'play')}
        seen = self.run_main('inspect', 'food', '--text', 'FenceTallLong')
        fences = sorted((e for e in seen['data']['entries'] if e['part'] == 'base' and e['kind'] == 'piece' and e['name'] == 'FenceTallLong'),
                        key=lambda e: e['actor'])
        gate = next(e for e in self.run_main('inspect', 'food', '--text', 'DriveThroughGate')['data']['entries'] if e['part'] == 'base')
        pods = [e for e in self.run_main('inspect', 'food', '--kind', 'spawn')['data']['entries'] if e['kind'] == 'spawn (pod)']
        self.assertTrue(fences and pods, 'the map\'s fences and pods')
        # two copies off the grid in a group of their own, which the fence's change must leave as it is
        crate = self.change(project_id, 'crates', [
            dict(op='add', ref='a', piece='%s:%s' % (self.MAP, gate['actor']), at=[gate['location'][0] + 300.37, gate['location'][1], gate['location'][2]]),
            dict(op='add', ref='b', piece='%s:%s' % (self.MAP, gate['actor']), at=[gate['location'][0] + 500.5, gate['location'][1], gate['location'][2]]),
            dict(op='group', ref='g', members=['ref:a', 'ref:b'])])
        kept = {k: v for k, v in json.loads(projects_file(self.ws, project_id)).items() if k in ('groups',)}
        # the fence section replaced by the map's own gate, standing where it stood
        done = self.change(project_id, 'gate', [dict(op='replace', targets=['base:%s' % fences[0]['actor']],
                                                     **{'with': [dict(ref='gate', piece='%s:%s' % (self.MAP, gate['actor']),
                                                                      **{'as': 'base:%s' % fences[0]['actor']})]})])
        self.assertFalse([f for f in done['findings'] if f['level'] == 'error'])
        after = json.loads(projects_file(self.ws, project_id))
        self.assertEqual({k: after[k] for k in kept}, kept)
        self.assertEqual(crate['data']['refs']['g'], 'group:%s' % after['groups'][0]['id'])
        # two lights and a prefab from numbers pasted by the real page
        sources = piece_sources.Sources(None, client)
        p = prefab_doc.Prefab('Edit Kiosk', (8, 6), sources, client)
        p.copy(sources.actor(self.MAP, fences[-1]['actor']), 96 * 4, 96 * 3, 0)
        p.building('Kiosk', [[[0, 0, -10, 288, 192, 204]]])
        p.save()
        pasted = self.change(project_id, 'kiosk', [dict(op='light', at=[pods[0]['location'][0], pods[0]['location'][1], pods[0]['location'][2] + 300]),
                                                   dict(op='light', kind='spot', at=[pods[0]['location'][0] + 96, pods[0]['location'][1], pods[0]['location'][2] + 300]),
                                                   dict(op='paste', ref='kiosk', prefab='Edit Kiosk', tile=[2, 2])])
        after = json.loads(projects_file(self.ws, project_id))
        group = next(g for g in after['groups'] if 'group:' + g['id'] == pasted['data']['refs']['kiosk'])
        self.assertEqual(len(group['members']), 2)
        self.assertEqual(sorted(p_.name for p_ in Path(self.ws.projects).glob('*.json')), [projects_file_name(self.ws, project_id)])
        # the pods moved by whole tiles: the compile hands the Build the pod at its new place; the quick build and its checks
        import project_edits
        self.change(project_id, 'pods', [dict(op='move', target=pods[0]['target'], by=[96, 0, 0])])
        report = project_edits.compile_document(self.ws, json.loads(projects_file(self.ws, project_id)))
        moved = [e for e in report.get('entities') or [] if e.get('kind') == 'spawn' and e.get('op') == 'move']
        self.assertEqual([e['target'].rsplit('.', 1)[-1] for e in moved], [pods[0]['actor']])
        # (to the compiler's thousandth of a unit)
        for got, want in zip(moved[0]['location'], [pods[0]['location'][0] + 96] + pods[0]['location'][1:]):
            self.assertAlmostEqual(got, want, delta=1e-3)
        # KB-237. An upgrade leaves the fetched baseline at its old schema.
        baseline = self.ws.maps / 'food' / 'published' / 'baseline.json'
        record = baseline.with_name('record.json')
        old = dict(json.loads(baseline.read_bytes()), schemaVersion=22)
        original = json.dumps(old).encode()
        baseline.write_bytes(original)
        record.write_bytes(json.dumps(dict(json.loads(record.read_bytes()), sha256=sf.sha256(original))).encode())
        working = projects_file(self.ws, project_id)
        review = self.run_main('review', 'food', code=None)
        self.assertFalse([f for f in review['findings'] if f['level'] == 'error'], review['findings'])
        sheet, = [Path(e['path']) for e in review['evidence'] if e['path'].endswith('comparison.png')]
        self.assertGreater(sheet.stat().st_size, 1000)
        self.assertEqual((baseline.read_bytes(), projects_file(self.ws, project_id)), (original, working))
        self.assertFalse(any(p.name.startswith('Review ') for p in self.ws.projects.glob('*.json')))
        self.run_main('build', 'food', '--quick')
        for kind in ('build', 'play'):
            found = self.run_main('check', kind, 'food', code=None)
            self.assertEqual(self.errors(found) - before[kind], set(), found['findings'])
            if kind == 'build':         # (the pasted building is built, its floor reached from the ground and back)
                self.assertIn('the building \'Kiosk\', floor 0: all', json.dumps(found['findings']))

    @staticmethod
    def errors(answer):
        """A check's errors, by their code and place."""
        return {(f['code'], json.dumps(f.get('where'))) for f in answer['findings'] if f['level'] == 'error'}


def projects_file(ws, project_id):
    import projects
    return projects.ProjectStore(ws.projects).path(project_id).read_bytes()


def projects_file_name(ws, project_id):
    import projects
    return projects.ProjectStore(ws.projects).path(project_id).name


if __name__ == '__main__':
    unittest.main()
