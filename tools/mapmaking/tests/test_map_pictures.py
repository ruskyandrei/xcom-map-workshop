"""The pictures (map_pictures.py): the cameras worked out from a map's grid, checked through a pinhole camera as the
page's is (axes x, up, y); the tile grid and spawn marks of an overhead; places on the command line; the shot list and
the contact sheet; each command on a made-up workspace with a stand-in page; and, where the game's Trainyard and
a compatible browser are available, a real workspace's pictures of it."""
import contextlib
import json
import os
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import mapmaking_fixtures as fx
import study_fixtures as sf
from command_results import USAGE, Result, Stop
from editor_client import EditorClient
import map_pictures as mp
import page_runner
import workspace_server

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'tools' / 'lab'))
import labpaths  # noqa: E402

TRAINYARD, NO_TRAINYARD = labpaths.install_map('URB_Trainyard')
ASPECT = 1.6


def ndc(shot, point, aspect=ASPECT):
    """Where a game point falls in a shot's picture, as the page's camera draws it: (x right, y up), -1 to 1 across
    the picture, and its depth in front of the camera."""
    t, c = shot['target'], shot['camera']
    page = lambda p: (p[0], p[2], p[1])     # noqa: E731 (game x, y, z to the page's x, up, y)
    eye, at, q = page([t[k] + c[k] for k in range(3)]), page(t), page(point)

    def sub(a, b): return [a[k] - b[k] for k in range(3)]
    def dot(a, b): return sum(a[k] * b[k] for k in range(3))
    def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    def unit(a): return [v / math.sqrt(dot(a, a)) for v in a]
    forward = unit(sub(at, eye))
    right = unit(cross(forward, [0, 1, 0]))
    up = cross(right, forward)
    v = sub(q, eye)
    depth, tan = dot(v, forward), math.tan(math.radians(shot['fov']) / 2)
    return dot(v, right) / depth / (tan * aspect), dot(v, up) / depth / tan, depth


def inside(shot, point):
    x, y, depth = ndc(shot, point)
    return depth > 0 and abs(x) <= 1.0001 and abs(y) <= 1.0001


ORIGIN, DIMS = [-480.0, -960.0, 0.0], [42, 54, 12]


def grid_corners(origin=ORIGIN, dims=DIMS, z=0.0):
    x0, y0, x1, y1 = mp.grid_box(origin, dims)
    return [[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]]


class Cameras(unittest.TestCase):
    def test_the_overhead_holds_the_grid_with_x_right_and_y_down(self):
        top = mp.top_shots(ORIGIN, [20, 16, 4], 0.0, ASPECT)
        self.assertEqual([s['out'] for s in top], ['top.png'])
        corners = grid_corners(dims=[20, 16, 4])
        self.assertTrue(all(inside(top[0], p) for p in corners))
        (ax, ay, _), (bx, by, _) = ndc(top[0], corners[0]), ndc(top[0], corners[2])
        self.assertLess(ax, bx)         # low x on the left
        self.assertGreater(ay, by)      # low y on top: +y down the picture
        self.assertLess(abs(top[0]['camera'][1]) / top[0]['camera'][2], 1e-2)   # from straight above

    def test_a_large_grid_is_also_taken_in_sections(self):
        shots = mp.top_shots(ORIGIN, DIMS, 0.0, ASPECT)
        self.assertEqual([s['out'] for s in shots], ['top.png', 'top-0-0.png', 'top-0-1.png', 'top-1-0.png', 'top-1-1.png'])
        self.assertTrue(all(inside(shots[0], p) for p in grid_corners()))
        covered = set()
        for s in shots[1:]:
            x0, y0, x1, y1 = s['area']
            i0, j0, i1, j1 = [round(v) for v in ((x0 - ORIGIN[0]) / 96, (y0 - ORIGIN[1]) / 96, (x1 - ORIGIN[0]) / 96, (y1 - ORIGIN[1]) / 96)]
            self.assertLessEqual(max(i1 - i0, j1 - j0), mp.SECTION + 1)
            covered |= {(i, j) for i in range(i0, i1) for j in range(j0, j1)}
            self.assertTrue(all(inside(s, [x, y, 0]) for x in (x0, x1) for y in (y0, y1)))
        self.assertEqual(covered, {(i, j) for i in range(DIMS[0]) for j in range(DIMS[1])})

    def test_each_side_looks_out_across_its_whole_edge(self):
        shots = mp.side_shots(ORIGIN, DIMS, 0.0, ASPECT)
        self.assertEqual([s['out'] for s in shots], ['side-y0.png', 'side-x1.png', 'side-y1.png', 'side-x0.png'])
        x0, y0, x1, y1 = mp.grid_box(ORIGIN, DIMS)
        ends = {'y0': ([x0, y0, 0], [x1, y0, 0]), 'x1': ([x1, y0, 0], [x1, y1, 0]), 'y1': ([x0, y1, 0], [x1, y1, 0]),
                'x0': ([x0, y0, 0], [x0, y1, 0])}
        middle = [(x0 + x1) / 2, (y0 + y1) / 2]
        for s in shots:
            edge = s['out'][5:7]
            eye = [s['target'][k] + s['camera'][k] for k in range(3)]
            # the camera stands nearer the grid's middle than the edge does, looking out past it
            self.assertLess(math.dist(eye[:2], middle), math.dist(s['edge'][:2], middle) + 1)
            self.assertGreater(math.dist(s['target'][:2], middle), math.dist(s['edge'][:2], middle))
            pitch = math.degrees(math.atan2(s['camera'][2], math.hypot(*s['camera'][:2])))
            self.assertAlmostEqual(pitch, mp.BATTLE_PITCH)
            for p in ends[edge]:
                self.assertLessEqual(abs(ndc(s, p)[0]), 1.0, (s['out'], p))

    def test_storeys_from_above_and_at_an_angle(self):
        shed = dict(name='Shed', floors=[[[0, 0, 0, 288, 192, 192]], [[0, 0, 192, 288, 192, 384]]])
        shots = mp.floor_shots([shed], ['1', '2'], ASPECT)
        self.assertEqual([(s['out'], s['floor']) for s in shots], [('floors-1-above.png', '1'), ('floors-1-angle.png', '1'),
                                                                  ('floors-2-above.png', '2'), ('floors-2-angle.png', '2')])
        self.assertEqual([s['target'][2] for s in shots], [0, 0, 192, 192])
        for s in shots:
            self.assertTrue(all(inside(s, [x, y, s['target'][2]]) for x in (0, 288) for y in (0, 192)), s['out'])
        self.assertEqual(mp.floor_shots([], ['1'], ASPECT), [])

    def test_eye_height_from_each_place_toward_each_target(self):
        froms = [dict(name='landing1', words='landing zone 1', at=[0, 0, 10])]
        tos = [dict(name='middle', words='the middle', at=[960, 0, 0]), dict(name='near', words='too near', at=[40, 0, 0])]
        shots = mp.eye_shots(froms, tos)
        self.assertEqual([s['out'] for s in shots], ['eye-landing1-to-middle.png'])     # a target within a tile is passed over
        s = shots[0]
        eye = [s['target'][k] + s['camera'][k] for k in range(3)]
        self.assertEqual(eye, [0, 0, 10 + mp.EYE])
        self.assertTrue(inside(s, [960, 0, 0]))
        self.assertTrue(s['grab'])
        self.assertEqual(s['orientation'], dict(forward='+X', right='+Y'))
        other = mp.eye_shots(froms, [dict(name='down', words='down', at=[0, 960, 0])])[0]
        self.assertIn('Looking +Y    |    Right -X', other['caption'])

    def test_fronts_are_square_on_and_whole(self):
        shed = dict(name='The Shed', floors=[[[0, 0, 0, 480, 192, 192]], [[0, 0, 192, 480, 192, 384]]])
        shots = mp.front_shots([shed], ASPECT)
        self.assertEqual([s['out'] for s in shots], ['front-the-shed-y0.png', 'front-the-shed-x1.png', 'front-the-shed-y1.png',
                                                     'front-the-shed-x0.png'])
        low_y = shots[0]
        self.assertEqual((low_y['camera'][0], low_y['target'][1]), (0, 0))
        self.assertLess(low_y['camera'][1], 0)
        self.assertTrue(all(inside(low_y, [x, 0, z]) for x in (0, 480) for z in (0, 384)))
        self.assertLess(low_y['near'], abs(low_y['camera'][1]))     # the near plane falls short of the front

    def test_a_prefab_from_four_sides_and_above(self):
        bounds = [0, 0, 0, 192, 960, 256]
        shots = mp.prefab_shots(bounds, ASPECT)
        self.assertEqual(len(shots), 5)
        corners = [[x, y, z] for x in (0, 192) for y in (0, 960) for z in (0, 256)]
        for s in shots:
            self.assertTrue(all(inside(s, p) for p in corners), s['out'])

    def test_fit_distance_holds_the_rectangle(self):
        d = mp.fit_distance(4000, 1000, 20, ASPECT, margin=1)
        self.assertAlmostEqual(2000 / d, math.tan(mp.half_wide(20, ASPECT)))
        d = mp.fit_distance(1000, 4000, 20, ASPECT, margin=1)
        self.assertAlmostEqual(2000 / d, math.tan(math.radians(10)))


class Overlay(unittest.TestCase):
    def test_grid_lines_and_numbers(self):
        lines, labels = mp.grid_lines(ORIGIN, [12, 10], mp.grid_box(ORIGIN, [12, 10]), 0)
        self.assertEqual(len(lines), 13 + 11)
        self.assertEqual([n for _, _, strong in lines[:13] for n in [strong]].count(True), 3)     # tiles 0, 5, 10
        self.assertEqual([t for _, t in labels], ['0', '5', '10', '0', '5'])
        self.assertEqual(labels[1][0][0], lines[5][0][0])
        self.assertEqual(labels[-1][0][1], lines[13+5][0][1])
        part = [ORIGIN[0] + 96 * 4, ORIGIN[1] + 96 * 2, ORIGIN[0] + 96 * 9, ORIGIN[1] + 96 * 6]
        lines, labels = mp.grid_lines(ORIGIN, [12, 10], part, 0)
        self.assertEqual(len(lines), 6 + 5)
        self.assertEqual([t for _, t in labels], ['5', '5'])

    def test_spawn_spots(self):
        area = [0, 0, 960, 960]
        spawns = [dict(kind='pod', at=[100, 100, 64]), dict(kind='point', at=[200, 100, 64]), dict(kind='meld', at=[5000, 0, 0]),
                  dict(kind='noSpawn', at=[0, 0, 0], box=[0, 0, 0, 96, 192, 128]), dict(kind='odd', at=[300, 300, 0])]
        spots, areas = mp.spawn_spots(spawns, area)
        self.assertEqual([(letter, p[:2]) for p, letter, _ in spots], [('P', [100, 100]), ('a', [200, 100]), ('O', [300, 300])])
        self.assertEqual(areas, [[[0, 0, 0], [96, 0, 0], [96, 192, 0], [0, 192, 0]]])

    def test_the_markers_follow_the_projects_moves_of_the_base(self):
        # the base's pods and Meld points as the project moves or deletes them, though the page drew them where the map
        # has them (a move the page did not take): the Build puts them at the project's places
        import game_scene
        P = 'TheWorld.PersistentLevel.'
        scene = game_scene.Scene(dict(name='MadeMap', meshes={}, objects=[], buildings=[], source=dict(sha256='made'),
                                      tileGrid=dict(origin=list(ORIGIN), dimensions=list(DIMS), size=[96, 96, 64]),
                                      spawns=[dict(actor=P + 'XComAlienPod_Abduction_0', kind='pod', location=[0, 0, 1], rotation=[0, 0, 0]),
                                              dict(actor=P + 'XComAlienPod_Abduction_1', kind='pod', location=[96, 0, 1], rotation=[0, 0, 0]),
                                              dict(actor=P + 'XComMeldContainerSpawnPoint_0', kind='meld', location=[192, 0, 1], rotation=[0, 0, 0])]))
        target = lambda name: dict(package='MadeMap', level='base', actor=P + name)     # noqa: E731
        document = dict(source=dict(map='MadeMap'), overrides=[dict(target=target('XComAlienPod_Abduction_0'), location=[500, 600, 28]),
                                                               dict(target=target('XComMeldContainerSpawnPoint_0'), deleted=True)])
        moves = mp.spawn_moves(scene, document)
        self.assertEqual(moves, {'XComAlienPod_Abduction_0': [500, 600, 28], 'XComMeldContainerSpawnPoint_0': None})
        drawn = [dict(kind='pod', at=[0, 0, 1], actor=P + 'XComAlienPod_Abduction_0', layer='base'),
                 dict(kind='pod', at=[96, 0, 1], actor=P + 'XComAlienPod_Abduction_1', layer='base'),
                 dict(kind='meld', at=[192, 0, 1], actor=P + 'XComMeldContainerSpawnPoint_0', layer='base'),
                 dict(kind='pod', at=[0, 0, 1], actor=P + 'XComAlienPod_Abduction_0', layer='stream')]
        self.assertEqual([(s['actor'][-6:], s['at'], s['layer']) for s in mp.moved_spawns(drawn, moves)],
                         [('tion_0', [500, 600, 28], 'base'), ('tion_1', [96, 0, 1], 'base'), ('tion_0', [0, 0, 1], 'stream')])
        # each overhead that draws the markers carries the moves
        shots = mp.with_grid(mp.top_shots(ORIGIN, [20, 16, 4], 0.0, ASPECT), ORIGIN, [20, 16], moves)
        self.assertEqual(shots[0]['spawnMoves'], moves)

    def test_places_on_the_command_line(self):
        p = mp.parse_place('3,4', ORIGIN)
        self.assertEqual(p['at'], [ORIGIN[0] + 336, ORIGIN[1] + 432, 0])
        p = mp.parse_place('3.25,4,2', ORIGIN)
        self.assertEqual((p['at'], p['name']), ([ORIGIN[0] + 312, ORIGIN[1] + 432, 128], '3-25-4-2'))
        with self.assertRaises(Stop) as refused:
            mp.parse_place('the middle', ORIGIN)
        self.assertEqual(refused.exception.status, USAGE)


class Sheets(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='pictures-'))
        self.addCleanup(shutil.rmtree, self.folder, True)

    def test_contact_sheet_and_plain_pictures(self):
        items = []
        for k in range(3):
            path = self.folder / ('p%d.png' % k)
            path.write_bytes(sf.png_bytes())
            items.append((path, 'picture %d [neutral look]' % k))
        out = mp.contact_sheet(items, self.folder / 'sheet.png', 'A sheet')
        from PIL import Image
        with Image.open(out) as im:
            self.assertEqual(im.size, (1800, 34 + 2 * (round(40 * 900 / 64) + 44)))
        plain = self.folder / 'plain.png'
        plain.write_bytes(sf.png_bytes(varied=False))
        self.assertTrue(mp.plain(plain))
        self.assertFalse(mp.plain(items[0][0]))

    def test_merged_shot_lists_keep_order_and_replace_by_file(self):
        old = [dict(out='a.png', n=1), dict(out='b.png', n=1)]
        self.assertEqual(mp.merged(old, [dict(out='a.png', n=2), dict(out='c.png', n=2)]),
                         [dict(out='b.png', n=1), dict(out='a.png', n=2), dict(out='c.png', n=2)])

    def test_the_shot_list_says_the_look_and_floor_each_picture_has(self):
        page = sf.FakePage(game_look=False, floors=['1'])
        pictures = mp.Pictures(page, self.folder / 'shots', self.folder / 'shots.json', dict(map=sf.MAP))
        self.assertAlmostEqual(pictures.ready(), 1.6)
        top = mp.with_grid(mp.top_shots(ORIGIN, [12, 10, 4], 0, 1.6), ORIGIN, [12, 10, 4])
        side = mp.side_shots(ORIGIN, [12, 10, 4], 0, 1.6)[:1]
        upstairs = dict(mp.floor_shots([dict(name='S', floors=[[[0, 0, 0, 96, 96, 96]]] * 3)], ['3'], 1.6)[0])
        pictures.take(top, 'top')
        pictures.take(side, 'sides', 'game')
        pictures.take([upstairs], 'floors')
        listing = pictures.save()
        self.assertEqual([(s['out'], s['lookUsed'], s['set']) for s in listing['shots']],
                         [('top.png', 'neutral', 'top'), ('side-y0.png', 'neutral', 'sides'), ('floors-3-above.png', 'neutral', 'floors')])
        self.assertEqual([s['pixelRatio'] for s in listing['shots']], [1, 1, 1])
        self.assertIn('only the neutral look', listing['shots'][1]['note'])
        self.assertIn('no 3 here', listing['shots'][2]['note'])
        self.assertEqual(listing['shots'][0]['file'], 'shots/top.png')
        self.assertIn('not of the game', listing['preview'])
        self.assertTrue((self.folder / 'shots' / 'side-y0.png').is_file())     # the view's own picture, decoded
        self.assertEqual(len(page.page.shots), 2)                               # the overheads: the canvas with the grid
        grid = next(arg for body, arg in page.ran if body.startswith('(([lines'))
        self.assertEqual(len(grid[0]), 13 + 11)
        bounds = dict(x=120, y=320, width=640, height=480)
        _, texts, _, _ = mp.grid_overlay(page, top[0], bounds)
        self.assertTrue(all(p[0] >= 135 and p[1] >= 331 for p, _ in texts))
        self.assertEqual([letter for _, letter, _ in grid[2]], ['P'])
        result = Result('shots top', 'study')
        mp.report(result, pictures)
        self.assertEqual(len(result.evidence), 4)


class Commands(fx.Computer):
    """Each command on a workspace with the made-up map prepared and a cleared project of it, the page a stand-in."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        sf.write_scene(self.ws.cache)
        self.document = sf.cleared_project(self.ws, landingZones=[dict(id='z1', location=sf.at(10, 8, 64), direction=0, kind='LZ')])
        self.editor = fx.FakeEditor()
        self.addCleanup(self.editor.close)
        sf.serve_projects(self.editor, self.ws)
        self.builds = [dict(job=None)]          # what build.json answers, in turn (the last one from then on)
        self.editor.routes[('GET', '/projects/%s/build.json' % self.document['id'])] = (
            lambda body: self.builds.pop(0) if len(self.builds) > 1 else self.builds[0])
        self.editor.routes[('GET', '/maps.json')] = lambda body: dict(maps=[dict(id=sf.MAP, ready=True)])
        self.editor.routes[('GET', '/prefabs.json')] = lambda body: dict(prefabs=[dict(id='p1', name='Shed Prefab', revision=2)])
        self.client = EditorClient(self.editor.url, timeout=20)
        shed = dict(name='Shed', floors=[[[sf.at(4, 6)[0] - 48, sf.at(4, 6)[1] - 48, 0, sf.at(6, 8)[0] + 48, sf.at(6, 8)[1] + 48, 192]]])
        self.page = sf.FakePage(buildings=[shed])

    @contextlib.contextmanager
    def serving(self, page=None):
        session = sf.FakeSession(page or self.page)
        client = self.client

        @contextlib.contextmanager
        def server(ws, timeout=60):
            yield client
        with mock.patch.object(workspace_server, 'session', server), mock.patch.object(page_runner, 'PageSession', session):
            yield session

    def shots(self, *argv):
        code, answer, err = sf.run_main('shots', *argv, '--workspace', self.ws.root)
        return code, answer

    def test_top_then_a_sheet_that_reuses_it(self):
        with self.serving() as session:
            code, a = self.shots('top', 'study')
            self.assertEqual(code, 0, a)
            self.assertEqual(session.sessions, 1)
            self.assertEqual(self.page.opened, [dict(map=sf.MAP, project=self.document['id'], prefab=None)])
            run = self.ws.maps / 'study' / 'runs' / a['data']['run']
            listing = json.loads((run / 'shots.json').read_text(encoding='utf-8'))
            self.assertEqual([(s['out'], s['gridDims']) for s in listing['shots']], [('top.png', [12, 10])])
            self.assertEqual(listing['grid'], dict(origin=sf.ORIGIN, dimensions=sf.DIMENSIONS))
            code, a = self.shots('sheet', 'study', 'top')
            self.assertEqual(code, 0, a)
            self.assertEqual(session.sessions, 1)           # the overhead of this very saved project is reused
            self.assertTrue((run / 'sheet-top.png').is_file())

    def test_the_overhead_says_the_projects_grid_and_its_base_maps_where_they_differ(self):
        with self.serving():
            code, a = self.shots('top', 'study')
        self.assertEqual(code, 0, a)
        [top] = [s for s in a['data']['shots'] if s['out'] == 'top.png']
        self.assertTrue(top['what'].startswith('the project\'s whole grid (12 by 10 tiles) from straight above'), top['what'])
        # a project whose own grid is smaller than its base map's (a stage's grid): both are said
        smaller = sf.cleared_project(self.ws, key='smaller', name='Smaller Yard', stage=dict(grid=[8, 6]))
        self.editor.routes[('GET', '/projects/%s/build.json' % smaller['id'])] = lambda body: dict(job=None)
        with self.serving():
            code, a = self.shots('top', 'smaller')
        self.assertEqual(code, 0, a)
        [top] = [s for s in a['data']['shots'] if s['out'] == 'top.png']
        self.assertTrue(top['what'].startswith('the project\'s whole grid (8 by 6 tiles; its base map\'s is 12 by 10) from '
                                               'straight above'), top['what'])
        self.assertEqual(top['gridDims'], [8, 6])

    def test_one_browser_for_all_a_commands_pictures(self):
        with self.serving() as session:
            code, a = self.shots('sheet', 'study')
        self.assertEqual(code, 0, a)
        self.assertEqual(session.sessions, 1)
        sets = {s['set'] for s in a['data']['shots']}
        self.assertEqual(sets, {'top', 'sides', 'floors', 'eye'})

    def test_eye_from_the_landing_zone_and_from_tiles(self):
        with self.serving():
            code, a = self.shots('eye', 'study')
            self.assertEqual(code, 0, a)
            self.assertEqual([s['out'] for s in a['data']['shots']], ['eye-landing1-to-middle.png', 'eye-landing1-to-shed.png'])
            code, a = self.shots('eye', 'study', '--from', '2,2', '--to', '9,7')
        self.assertEqual(code, 0, a)
        s = a['data']['shots'][0]
        self.assertEqual(s['out'], 'eye-2-2-to-9-7.png')
        self.assertEqual(s['target'][2] + s['camera'][2], mp.EYE)

    def test_floors_and_fronts_without_a_building(self):
        with self.serving(sf.FakePage(buildings=[])):
            code, a = self.shots('floors', 'study')
            self.assertEqual(code, 0, a)
            self.assertIn('no-floors', [f['code'] for f in a['findings']])
            code, a = self.shots('fronts', 'study')
        self.assertIn('no-fronts', [f['code'] for f in a['findings']])

    def test_a_blank_picture_is_a_warning(self):
        with self.serving(sf.FakePage(plain_picture=True)):
            code, a = self.shots('top', 'study')
        self.assertIn('blank-picture', [f['code'] for f in a['findings']])

    def test_a_picture_waits_for_a_build_of_its_project(self):
        # the page shows the build's window over the view while a build runs: the picture is taken after it
        self.builds[:] = [dict(job=dict(state='running')), dict(job=dict(state='running')), dict(job=dict(state='done'))]
        with self.serving(), mock.patch.object(mp, 'BUILD_EVERY', 0.01):
            code, a = self.shots('top', 'study')
        self.assertEqual(code, 0, a)
        self.assertEqual(self.builds, [dict(job=dict(state='done'))])
        self.assertEqual(len(self.page.opened), 1)

    def test_marked_shots_from_a_file(self):
        plan = self.home / 'marks.json'
        plan.write_text(json.dumps(dict(map=sf.MAP, shots=[dict(out='crates', title='The crates', target=sf.at(2, 2), camera=[-300, -400, 500],
                                                                marks=[dict(n='1', at=sf.at(2, 2, 40), text='low cover')])])),
                        encoding='utf-8')
        with self.serving():
            code, a = self.shots('marked', 'study', plan)
        self.assertEqual(code, 0, a)
        s = a['data']['shots'][0]
        self.assertEqual((s['out'], s['set'], s['marks'][0]['text']), ('crates.png', 'marked', 'low cover'))
        overlay = [arg for body, arg in self.page.ran if 'markLayer' in body and arg]
        self.assertEqual(overlay[0][1], [dict(n='1', text='low cover', color='#5ad17a')])
        bad = self.home / 'bad.json'
        bad.write_text('{"shots": [{"title": "no camera"}]}', encoding='utf-8')
        with self.serving():
            code, a = self.shots('marked', 'study', bad)
            self.assertEqual(a['status'], USAGE)
            code, a = self.shots('marked', 'study')                 # no file named, and the map folder has none
            self.assertEqual(a['status'], USAGE)
            self.assertIn('maps/study/marks.json', a['next'])
            shutil.copyfile(plan, self.ws.maps / 'study' / 'marks.json')
            code, a = self.shots('marked', 'study')
        self.assertEqual(code, 0, a)
        self.assertEqual([s['out'] for s in a['data']['shots']], ['crates.png'])

    def test_a_game_map_for_study(self):
        with self.serving():
            code, a = self.shots('map', sf.MAP, '--at', '3,3')
            self.assertEqual(code, 0, a)
            self.assertEqual([s['out'] for s in a['data']['shots']], ['at-3-3.png'])
            self.assertTrue(Path(a['data']['folder']).is_relative_to(self.ws.root / 'study'))
            code, a = self.shots('map', sf.MAP)
        self.assertEqual(len(a['data']['shots']), 5)
        self.editor.routes[('GET', '/maps.json')] = lambda body: dict(maps=[dict(id=sf.MAP, ready=False)])
        with self.serving():
            code, a = self.shots('map', sf.MAP)
        self.assertEqual((a['status'], a['next']), ('unavailable', 'mapmaker prepare %s' % sf.MAP))

    def test_a_prefab(self):
        with self.serving():
            code, a = self.shots('prefab', 'Shed Prefab')
            self.assertEqual(code, 0, a)
            self.assertEqual(len(a['data']['shots']), 5)
            self.assertEqual(self.page.opened[-1], dict(map=None, project=None, prefab='p1'))
            code, a = self.shots('prefab', 'No Such Prefab')
        self.assertEqual(a['status'], 'unavailable')


@unittest.skipUnless(TRAINYARD and TRAINYARD.exists(), NO_TRAINYARD)
class RealPictures(unittest.TestCase):
    """The Trainyard prepared in a scratch workspace and pictured as the game ships it, in a local browser on the
    workspace's own test server: every picture drawn (none of one colour), the overheads with their grid."""

    @classmethod
    def setUpClass(cls):
        if not os.environ.get('XCOM_PRE_RELEASE_TESTS'):
            raise unittest.SkipTest('a whole run of the map maker on a real map (minutes): a pre-release check, '
                                    'run_tests.py --pre-release sets XCOM_PRE_RELEASE_TESTS')
        probe = page_runner.probe()
        if not probe['ok']:
            raise unittest.SkipTest('no headless page here: %s' % probe['detail'])

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='mm-shots-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.ws = self.root / 'ws'
        self.mapmaker = [sys.executable, '-B', str(REPO / 'tools' / 'mapmaking' / 'mapmaker.py')]

    def mm(self, *argv, ok=(0, 1)):
        done = subprocess.run(self.mapmaker + list(argv) + ['--workspace', str(self.ws), '--json'], capture_output=True,
                              text=True, encoding='utf-8', errors='replace', timeout=1800)
        self.assertIn(done.returncode, ok, done.stdout[-2000:] + done.stderr[-2000:])
        return json.loads(done.stdout)

    def test_the_trainyard_as_the_game_ships_it(self):
        self.mm('init', str(self.ws), ok=(0,))
        self.addCleanup(lambda: subprocess.run(self.mapmaker + ['server', 'stop', '--workspace', str(self.ws)], capture_output=True))
        self.mm('prepare', 'URB_Trainyard', '--no-library', ok=(0,))
        a = self.mm('shots', 'map', 'URB_Trainyard', ok=(0,))
        shots = a['data']['shots']
        self.assertEqual([s['out'] for s in shots], ['top.png', 'top-0-0.png', 'top-0-1.png', 'top-1-0.png', 'top-1-1.png',
                                                     'side-y0.png', 'side-x1.png', 'side-y1.png', 'side-x0.png'])
        self.assertNotIn('blank-picture', [f['code'] for f in a['findings']])
        folder = Path(a['data']['folder'])
        for s in shots:
            self.assertFalse(mp.plain(folder / s['file']), s['out'])
            self.assertGreater(s['drawCalls'], 0, s['out'])
            self.assertEqual(s['pixelRatio'], 1)
        self.assertEqual({s['lookUsed'] for s in shots[5:]}, {'game'})
        self.assertTrue((folder / 'sheet.png').is_file())


if __name__ == '__main__':
    unittest.main()
