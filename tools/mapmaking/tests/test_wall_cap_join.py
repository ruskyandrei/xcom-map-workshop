"""Join cap through the mapmaker command, with the page's geometry and material cases."""
from copy import deepcopy
import json
from pathlib import Path

import mapmaking_fixtures as fx
import patch_fixtures as pf
import prefab_fixtures as pfx
import spine_fixtures as sf
from command_results import Stop
import wall_cap_join


CASES = Path(__file__).resolve().parents[2] / 'viewer' / 'tests' / 'wall_cap_join_cases.json'


def pair(case):
    def wall(i, at, yaw, half, length, height, more):
        rec = pf.made_wall(i, at)
        rec['rotation'][1] = yaw
        rec['generated']['wall'].update(y0=-half, y1=half, x1=length, z1=height, tall='repeat', seed=i, openings=[])
        rec['generated']['wall'].update(more or {})
        return rec
    angle = case.get('yaw', 0)
    upper = wall(2, case.get('loc', [0, 0, 72]), case.get('other', angle), 33, 334, 12, case.get('upper'))
    upper.update(case.get('state', {}))
    upper['generated'].update(case.get('generated', {}))
    return [wall(1, [0, 0, 0], angle, 28, 328, 72, case.get('lower')), upper]


class JoinCap(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)

    def command(self, *args):
        with self.stand.serving():
            return sf.run_main('join-cap', *args, '--workspace', self.ws.root)[:2]

    def test_same_cases_as_page(self):
        for case in json.loads(CASES.read_bytes()):
            with self.subTest(case['name']):
                walls = pair(case)
                doc = dict(added=walls)
                saved = deepcopy(doc)
                names = [p['actor'] for p in reversed(walls)]
                if 'cap' in case:
                    result, lower, _, changed = wall_cap_join.joined(doc, names)
                    self.assertEqual(lower['generated']['wall']['cap'], case['cap'])
                    self.assertEqual(result['added'], [lower])
                    self.assertEqual(changed, case.get('changed', False))
                else:
                    with self.assertRaises(Stop):
                        wall_cap_join.joined(doc, names)
                self.assertEqual(doc, saved)

    def test_preview_then_save_in_workspace(self):
        red = dict(material=dict(asset='red', revision=2))
        lower, upper = pair(dict(yaw=5193, upper=dict(materials=dict(trim=red), sides={
            face: dict(surface=red, trims='none') for face in 'AB'})))
        lower['generated']['wall']['materials'] = dict(trim=dict(material=dict(game='Stone.Grey')))
        folder, doc = pfx.make_map(self.ws, self.stand, added=[lower, upper])
        names = [w['actor'].split('.')[-1] for w in (upper, lower)]
        code, preview = self.command('plaza', *names, '--dry-run')
        self.assertEqual(code, 0, preview)
        self.assertTrue(preview['data']['trimChanged'])
        self.assertEqual(self.stand.projects.load(doc['id']), doc)
        self.assertFalse(self.stand.asked('PUT'))
        code, saved = self.command('plaza', *names)
        self.assertEqual(code, 0, saved)
        self.assertTrue(saved['data']['saved'])
        self.assertEqual(folder.run(saved['run']).record['command'], 'join-cap')
        after = self.stand.projects.load(doc['id'])
        lower['generated']['wall'].update(cap=dict(height=12, start=0, end=6, overhang=5), materials=dict(trim=red))
        self.assertEqual(after['added'], [lower])

    def test_links_in_either_direction_and_groups_survive(self):
        walls = pair({})
        names = [w['actor'] for w in walls]
        third = pf.made_wall(3, [1300, 0, 0])
        for pieces in ([dict(walls[0], partner=third['actor']), walls[1], third],
                       [*walls, dict(third, partner=walls[1]['actor'])],
                       [walls[0], dict(walls[1], prefab='instance')],
                       [*walls, third]):
            with self.subTest(pieces=pieces):
                doc = dict(pieces=pieces)
                if pieces == [*walls, third]:
                    doc['groups'] = [dict(id='pair', members=[dict(added=n) for n in names])]
                before = deepcopy(doc)
                with self.assertRaisesRegex(Stop, 'ungrouped, unlinked'):
                    wall_cap_join.joined(doc, names, prefab=True)
                self.assertEqual(doc, before)

    def test_unrepresentable_or_grouped_walls_do_not_save(self):
        walls = pair({})
        names = [w['actor'] for w in walls]
        group = dict(id='pair', locked=True, members=[dict(added=n) for n in names])
        _, before = pfx.make_map(self.ws, self.stand, added=walls, groups=[group])
        for actors in (names, names[:1] * 2, [names[0], 'Missing']):
            code, answer = self.command('plaza', *actors)
            self.assertEqual(code, 1, answer)
        self.assertEqual(self.stand.projects.load(before['id']), before)
        self.assertFalse(self.stand.asked('PUT'))

    def test_prefab_preview_and_conflict(self):
        pieces = [{k: v for k, v in w.items() if k != 'id'} for w in pair({})]
        doc = self.stand.add_prefab(pfx.prefab_document(pieces=pieces))
        args = ['--prefab', doc['name'], *[p['actor'] for p in pieces]]
        path = '/prefabs/%s/recovery.json' % doc['id']
        self.stand.editor.routes[('GET', path)] = lambda _: None
        code, preview = self.command(*args, '--dry-run')
        self.assertEqual(code, 0, preview)
        self.assertEqual(preview['data']['cap']['end'], 6)
        self.stand.editor.routes[('GET', path)] = lambda _: dict(owner='test')
        code, answer = self.command(*args)
        self.assertEqual(code, 3, answer)
        self.assertFalse(self.stand.asked('POST', '/prefabs/import'))
        self.assertEqual(self.stand.prefabs.load(doc['id']), doc)

        def save(body):
            self.assertEqual(body['require'], dict(revision=doc['revision'], picture=None, drafts='none'))
            self.stand.prefabs.save(doc['id'], body['document'], body['expectedRevision'])
            return dict(id=doc['id'], revision=doc['revision'] + 1, required=body['require'])

        self.stand.editor.routes[('GET', path)] = lambda _: None
        self.stand.editor.routes[('POST', '/prefabs/import')] = save
        code, saved = self.command(*args)
        self.assertEqual(code, 0, saved)
        [lower] = self.stand.prefabs.load(doc['id'])['pieces']
        self.assertEqual(lower['generated']['wall']['cap'], preview['data']['cap'])
