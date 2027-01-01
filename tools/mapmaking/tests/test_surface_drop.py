"""The drop command with the page's measurement supplied. The browser case is in test_page_steps."""
import contextlib
from unittest import mock

import mapmaking_fixtures as fx
import patch_fixtures as pf
import prefab_fixtures as pfx
import spine_fixtures as sf
from command_results import Stop
import surface_drop


class SurfaceDrop(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)
        self.piece = pf.piece(1, 'XComDestructibleActor_20', [0.123456, -2, 100], rotation=[324, 0, -23])
        self.folder, self.before = pfx.make_map(self.ws, self.stand, added=[self.piece])
        self.member = dict(name='XComDestructibleActor_20_copy1', added=self.piece['actor'])

    def drop(self, answer, *args):
        page = sf.FakePage(self.stand.client, [answer])
        with mock.patch.object(surface_drop, 'PageSession', return_value=contextlib.nullcontext(page)), self.stand.serving():
            return sf.run_main('drop', *args, '--workspace', self.ws.root)[:2]

    def test_drop_preserves_nonvertical_fields_and_warns_about_game_pose(self):
        response = dict(moved=True, distance=19.123456, offPose=True, members=[self.member])
        args = ['plaza', 'added:' + self.piece['id']]
        code, preview = self.drop(response, *args, '--dry-run')
        self.assertEqual(code, 0, preview)
        self.assertIn('Would lower', preview['summary'])
        self.assertEqual(preview['data']['target'], 'floor')
        self.assertFalse(self.stand.asked('PUT'))
        code, saved = self.drop(response, *args)
        self.assertEqual(code, 0, saved)
        self.assertEqual(self.folder.run(saved['run']).record['command'], 'drop')
        self.assertIn('off-pose', [f['code'] for f in saved['findings']])
        actual = self.stand.projects.load(self.before['id'])
        self.assertEqual(actual['added'], [dict(self.piece, location=[0.123456, -2, 80.8765])])
        self.assertEqual(actual['view'], self.before['view'])
        self.assertEqual(self.stand.asked('PUT')[0][2]['require'], dict(drafts='none'))

    def test_ceiling_preview_and_save_raise_the_same_selection(self):
        def response(arg):
            self.assertEqual(arg[-1], 'ceiling')
            return dict(moved=True, target='ceiling', distance=19.125, members=[self.member])

        args = ['plaza', 'added:' + self.piece['id'], '--ceiling']
        code, preview = self.drop(response, *args, '--dry-run')
        self.assertEqual(code, 0, preview)
        self.assertIn('Would raise', preview['summary'])
        self.assertFalse(self.stand.asked('PUT'))
        code, saved = self.drop(response, *args)
        self.assertEqual(code, 0, saved)
        for answer in (preview, saved):
            data = answer['data']
            self.assertEqual((data['target'], data['distance'], data['selection']), ('ceiling', 19.125, [self.member['name']]))
        self.assertTrue(saved['data']['saved'])
        actual = self.stand.projects.load(self.before['id'])
        self.assertEqual(actual['added'], [dict(self.piece, location=[0.123456, -2, 119.125])])
        self.assertEqual(actual['view'], self.before['view'])

    def test_ceiling_with_no_hit_or_a_floor_measurement_saves_nothing(self):
        args = ['plaza', self.member['name'], '--ceiling']
        empty = dict(moved=False, target='ceiling', distance=0, members=[self.member], message='No visible surface above')
        code, answer = self.drop(empty, *args)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['summary'], empty['message'])
        self.assertFalse(answer['data']['saved'])
        # An older page can ignore the requested direction and return an ordinary drop.
        floor = dict(moved=True, distance=19.125, members=[self.member])
        for response in (floor, dict(floor, target='floor')):
            code, answer = self.drop(response, *args)
            self.assertEqual(code, 1, answer)
            self.assertEqual(answer['data']['code'], 'surface-target')
        self.assertFalse(self.stand.asked('PUT'))

    def test_no_surface_missing_piece_and_stale_page_save_nothing(self):
        cases = [
            (dict(moved=False, distance=0, members=[self.member], message='No visible surface'), 0, 'No visible surface'),
            (dict(refused='Missing piece'), 1, 'Missing piece'),
            (dict(conflict=True), 3, 'revision changed'),
        ]
        for response, expected, why in cases:
            code, answer = self.drop(response, 'plaza', self.member['name'])
            self.assertEqual(code, expected, answer)
            self.assertIn(why, answer['summary'])
        self.assertFalse(self.stand.asked('PUT'))

    def test_base_poses_and_grouped_building_follow_the_drop(self):
        target = dict(package=pfx.MAP, level='base', actor=pfx.P + 'StaticMeshActor_1')
        other = dict(target, actor=pfx.P + 'StaticMeshActor_2')
        existing = dict(target=target, location=[11, 12, 24], rotation=[0, 1200, 30], sizeBy=[1.5, 1, 1])
        before = dict(self.before, overrides=[existing], buildings=pfx.prefab_document()['buildings'])
        members = [dict(name='base', target=t, location=[1, 2, 10], rotation=[5, 15, 0]) for t in (target, other)]
        after = surface_drop.shifted(before, members + [dict(building='dock-building')], -8.125, False)
        self.assertEqual(after['overrides'], [dict(existing, location=[11, 12, 15.875]),
                                              dict(target=other, location=[1, 2, 1.875], rotation=[5, 15, 0])])
        self.assertEqual(after['buildings'][0]['floors'][0]['boxes'], [[0, 0, -18.125, 288, 192, 195.875]])

    def test_prefab_draft_blocks_a_write(self):
        doc = self.stand.add_prefab(pfx.prefab_document())
        path = '/prefabs/%s/recovery.json' % doc['id']
        self.stand.editor.routes[('GET', path)] = lambda _: dict(owner='test')
        code, answer = self.drop({}, '--prefab', doc['name'], doc['pieces'][0]['actor'])
        self.assertEqual(code, 3, answer)
        self.assertIn('unsaved', answer['summary'])
        self.assertFalse(self.stand.asked('POST', '/prefabs/import'))
        self.assertEqual(self.stand.prefabs.load(doc['id']), doc)

    def test_a_missing_member_of_a_locked_group_refuses_the_whole_drop(self):
        doc = pfx.prefab_document()
        members = [dict(added=p['actor']) for p in doc['pieces']]
        doc['groups'] = [dict(id='held', locked=True, members=members)]
        with self.assertRaises(Stop) as error:
            surface_drop.shifted(doc, members[:2], 14, True)
        self.assertEqual(error.exception.code, 'incomplete-group')
