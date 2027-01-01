"""The steps only the editor's page can take (page_steps.py) and the whole generator spine on the real game.

Offline: the page's scripts are valid JavaScript (with node), and each step, given a stand-in page and a stand-in
editor, checks through the server what the page says it did (a refused save, a revision that did not move, a paste
that did not arrive, a building's pieces left out); the new, prefab from-building and prefab list commands.

On the game (when the editor's settings name a game install and a local browser starts headless): one workspace
in a temporary folder with its own test server, through the commands: prepare, new, prefab from-building, a small
generator run twice (the same layout; the pasted pieces where the paste's place and turn put them), compile, a quick
build recorded on its run, and that build's evidence going stale only when a later build replaces its package."""
import contextlib
import copy
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from unittest import mock

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import CONFLICT, FAILED, Stop
import game_scene
import map_runs
import page_runner
import page_steps
import prefabs
import workspace
import workspace_server

PAGE_SCRIPTS = {'CLEAR': page_steps.CLEAR, 'SAVE': page_steps.SAVE, 'PASTE': page_steps.PASTE, 'FROM_BUILDING': page_steps.FROM_BUILDING}
PAGE_FUNCTIONS = {'READY': page_runner.READY, 'SETTLED': page_runner.SETTLED, 'WEBGL2': page_runner.WEBGL2}


class Scripts(unittest.TestCase):
    def test_the_page_scripts_are_javascript(self):
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed: the page scripts\' syntax is not checked')
        folder = Path(tempfile.mkdtemp(prefix='page-scripts-'))
        self.addCleanup(shutil.rmtree, folder, True)
        # as PageSession.run sends a step (an async function's body) and page_runner's own functions
        files = [(name, 'const step = async (arg) => {%s};\n' % body) for name, body in PAGE_SCRIPTS.items()]
        files += [(name, 'const probe = %s;\n' % body) for name, body in PAGE_FUNCTIONS.items()]
        for name, text in files:
            path = folder / (name.lower() + '.js')
            path.write_text(text, encoding='utf-8', newline='\n')
            done = subprocess.run([node, '--check', str(path)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(done.returncode, 0, '%s: %s' % (name, done.stderr))
        # and the check would see a broken one
        broken = folder / 'broken.js'
        broken.write_text('const step = async (arg) => {return {a: };};\n', encoding='utf-8', newline='\n')
        self.assertNotEqual(subprocess.run([node, '--check', str(broken)], capture_output=True).returncode, 0)


# ---- the steps, with a stand-in page --------------------------------------------------------------------------------

class Prefabs:
    """The prefab routes over a few documents in memory: the listing, a prefab read and saved with its revision (the
    server's own check, prefabs.validate, refuses a document of the wrong shape)."""

    def __init__(self, editor):
        self.editor, self.docs, self.puts = editor, {}, []
        editor.routes[('GET', '/prefabs.json')] = lambda body: dict(prefabs=[
            dict(id=d['id'], name=d['name'], tiles=d['floor']['tiles'], pieces=len(d['pieces']), buildings=len(d.get('buildings') or []))
            for d in self.docs.values()])

    def add(self, name, pieces=3):
        prefab_id = str(uuid.uuid4())
        piece = lambda k: dict(actor=sf.P + 'XComLevelActor_%d_copy%d' % (k, k + 1),  # noqa: E731
                               **{'from': dict(package=sf.MAP, level='base', actor=sf.P + 'XComLevelActor_%d' % k)},
                               components=[sf.P + 'XComLevelActor_%d.StaticMeshComponent_0' % k], location=[48.0 + 96 * k, 48.0, 0.0],
                               rotation=[0, 0, 0], prefab=None, partner=None)
        self.docs[prefab_id] = dict(schema=prefabs.SCHEMA, schemaVersion=prefabs.SCHEMA_VERSION, id=prefab_id, name=name,
                                    floor=dict(tiles=[pieces, 1]), pieces=[piece(k) for k in range(pieces)], groups=[], buildings=[],
                                    donors=[dict(package=sf.MAP, sha256=sf.SHA)], mission=None, revision=1)
        path = '/prefabs/%s/prefab.json' % prefab_id

        def put(body):
            self.puts.append(body)
            current = self.docs[prefab_id]
            if body['expectedRevision'] != current['revision']:
                return 409, dict(error='This prefab was saved elsewhere since.')
            try:
                prefabs.validate(body['document'], prefab_id)
            except Exception as error:      # noqa: BLE001 (the store's refusal, said as the server says it)
                return 422, dict(error=str(getattr(error, 'message', error)))
            self.docs[prefab_id] = dict(body['document'], revision=current['revision'] + 1)
            return dict(revision=current['revision'] + 1)
        self.editor.routes[('GET', path)] = lambda body: copy.deepcopy(self.docs[prefab_id])
        self.editor.routes[('PUT', path)] = put
        return prefab_id


def building(prefab_id, left=(), deck=0.0):
    """What the page's step answers for a building of the made-up export: its floors' boxes, what stands in them and,
    unless only asked, the prefab it saved (`left`: what the page could not put into it). `deck`: how far over the
    map's grid bottom (-32) its lowest floor box starts."""
    def answer(arg):
        volume, name, skip, pad, dry, replace = arg
        z = -32 + deck
        out = dict(building=volume, floors=[[[250, 2550, z, 550, 2650, z + 192]], [[250, 2550, z + 192, 550, 2650, z + 384]]],
                   low=[250, 2550, z], high=[550, 2650, z + 384], pieces=3, kinds=dict(XComLevelActor=2, XComDestructibleActor=1),
                   skipped={'Pipe': 1} if any(s.lower() == 'pipe' for s in skip) else {},
                   outside=[dict(actor='XComDestructibleActor_20', mesh='SedanBody', location=[200, 2600, z])] if pad > 10 else [])
        if dry:
            return out
        out.update(base=[192.0, 2544.0, -32.0], bottom=deck - 4.5, left=list(left),
                   saved=dict(id=replace['id'] if replace else prefab_id, revision=1, name=name))
        return out
    return answer


class Steps(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, sf.Library())
        self.store = self.stand.projects.store
        sf.write_scene(self.ws.cache)

    def cleared(self, arg, name=None, revision_off=0):
        """What the page's Clear map does: a new project saved; the step's answer."""
        document = sf.project_document(str(uuid.uuid4()), name or arg[0])
        saved = self.stand.projects.add(document)
        return dict(id=saved['id'], revision=saved['revision'] + revision_off, names=dict(output=saved['output']), grid=None, zones=0,
                    overrides=0, changes=0)

    def test_clear_map(self):
        page = sf.FakePage(self.stand.client, [self.cleared])
        out = page_steps.clear_map(page, sf.MAP, 'Spine Yard', [20, 24, 3])
        self.assertEqual(page.opened, [dict(map=sf.MAP, project=None, prefab=None)])
        self.assertEqual(page.ran[0], (page_steps.CLEAR, ['Spine Yard', [20, 24, 3]]))
        self.assertEqual(self.store.load(out['id'])['name'], 'Spine Yard')
        # the server holds another revision (or name) than the page said: not taken
        for answer in (lambda arg: self.cleared(arg, revision_off=1), lambda arg: self.cleared(arg, name='Other')):
            with self.assertRaises(Stop) as stop:
                page_steps.clear_map(sf.FakePage(self.stand.client, [answer]), sf.MAP, 'Spine Yard')
            self.assertEqual(stop.exception.status, FAILED)
        with self.assertRaises(Stop) as stop:
            page_steps.clear_map(sf.FakePage(self.stand.client, [dict(refused='the map name is taken: ["Spine_Yard"]')]), sf.MAP, 'Spine Yard')
        self.assertIn('the map name is taken', stop.exception.message)
        for size in ([20, 24], [20, 0, 3], [20.5, 24, 3], [20, 24, 3, 1]):
            page = sf.FakePage(self.stand.client, [])
            with self.assertRaises(Stop, msg=size):
                page_steps.clear_map(page, sf.MAP, 'Spine Yard', size)
            self.assertEqual(page.ran, [])

    def test_keep_original_layout(self):
        page = sf.FakePage(self.stand.client, [self.cleared])
        page_steps.clear_map(page, sf.MAP, 'Spine Yard', keep_layout=True)
        self.assertEqual(page.ran[0][1], ['Spine Yard', None, True])
        self.assertIn('if (!keepLayout)', page.ran[0][0])

    def test_save_in_current_schema(self):
        saved = self.stand.projects.add(sf.project_document(str(uuid.uuid4())))

        def save(arg, off=0):
            again = self.store.save(saved['id'], self.store.load(saved['id']), self.store.load(saved['id'])['revision'])
            return dict(id=saved['id'], revision=again['revision'] + off, before=again['revision'] - 1, changes=0)
        page = sf.FakePage(self.stand.client, [save])
        self.assertEqual(page_steps.save_in_current_schema(page, sf.MAP, saved['id'])['revision'], 2)
        self.assertEqual(page.opened, [dict(map=sf.MAP, project=saved['id'], prefab=None)])
        with self.assertRaises(Stop):
            page_steps.save_in_current_schema(sf.FakePage(self.stand.client, [lambda arg: save(arg, 1)]), sf.MAP, saved['id'])
        with self.assertRaises(Stop) as stop:
            page_steps.save_in_current_schema(sf.FakePage(self.stand.client, [dict(refused='no project is open')]), sf.MAP, saved['id'])
        self.assertIn('no project is open', stop.exception.message)

    def pasted(self, project_id, save=True, actors=None, pasted=2):
        def paste(arg):
            pastes, base = arg
            document = self.store.load(project_id)
            out = []
            for k, p in enumerate(pastes):
                made = ['%sXComLevelActor_%d_copy%d' % (sf.P, n, 50 + 10 * k + n) for n in range(pasted)]
                for actor in made:
                    document['added'].append(dict(id=str(uuid.uuid4()), actor=actor,
                                                  **{'from': dict(package=sf.MAP, level='base', actor=actor.rsplit('_copy', 1)[0])},
                                                  components=[actor.rsplit('_copy', 1)[0] + '.StaticMeshComponent_0'],
                                                  location=[0, 0, 0], rotation=[0, 0, 0], prefab=None, partner=None))
                out.append(dict(prefab=p['prefab'], id='prefab-id', pasted=pasted, of=2, buildings=1, groups=0,
                                actors=actors if actors is not None else made, offset=[0, 0]))
            revision = self.store.save(project_id, document, document['revision'])['revision'] if save else document['revision']
            return dict(out=out, revision=revision)
        return paste

    def test_paste_prefabs(self):
        saved = self.stand.projects.add(sf.project_document(str(uuid.uuid4())))
        pastes = [dict(prefab='Yard Shed', target=[100, 200, 0], deg=90, corner=True, tag='shed'),
                  dict(prefab='Yard Shed', target=[900, 200, 0], deg=0, corner=True, tag='shed two')]
        page = sf.FakePage(self.stand.client, [list(sf.ORIGIN), self.pasted(saved['id'])])
        out = page_steps.paste_prefabs(page, sf.MAP, saved['id'], pastes)
        self.assertEqual(page.ran[1], (page_steps.PASTE, [pastes, sf.ORIGIN]))      # the map's grid corner, as the page has it
        self.assertEqual([(o['target'], o['deg'], o['tag'], o['pasted']) for o in out],
                         [([100, 200, 0], 90, 'shed', 2), ([900, 200, 0], 0, 'shed two', 2)])
        self.assertEqual(len(self.store.load(saved['id'])['added']), 4)
        # a corner given is not asked of the page
        page = sf.FakePage(self.stand.client, [self.pasted(saved['id'])])
        page_steps.paste_prefabs(page, sf.MAP, saved['id'], pastes[:1], base=[0, 0, 0])
        self.assertEqual(page.ran[0][1][1], [0, 0, 0])
        # each way the paste did not arrive
        for paste, words in ((self.pasted(saved['id'], save=False), 'not the one the page saved'),
                             (self.pasted(saved['id'], actors=[sf.P + 'Missing_copy1']), 'did not reach the saved project'),
                             (self.pasted(saved['id'], pasted=0), 'did not reach the saved project'),
                             (dict(refused='Yard Shed: 1 piece(s) can\'t be placed in this map (Crate)'), 'can\'t be placed')):
            with self.assertRaises(Stop, msg=words) as stop:
                page_steps.paste_prefabs(sf.FakePage(self.stand.client, [paste]), sf.MAP, saved['id'], pastes[:1], base=[0, 0, 0])
            self.assertEqual(stop.exception.status, FAILED)
            self.assertIn(words, stop.exception.message)

    def test_a_paste_the_page_does_not_answer_for_is_a_failure(self):
        saved = self.stand.projects.add(sf.project_document(str(uuid.uuid4())))
        pastes = [dict(prefab='Yard Shed', target=[100, 200, 0], deg=0, corner=True, tag='shed'),
                  dict(prefab='Yard Shed', target=[900, 200, 0], deg=0, corner=True, tag='shed two')]
        answer = self.pasted(saved['id'])

        def one_of_two(arg):
            out = answer(arg)
            out['out'] = out['out'][:1]
            return out
        with self.assertRaises(Stop) as stop:
            page_steps.paste_prefabs(sf.FakePage(self.stand.client, [one_of_two]), sf.MAP, saved['id'], pastes, base=[0, 0, 0])
        self.assertEqual(stop.exception.status, FAILED)

    def test_prefab_from_building(self):
        shelf = Prefabs(self.stand.editor)
        prefab_id = shelf.add('Yard Shed')
        page = sf.FakePage(self.stand.client, [building(prefab_id)])
        out = page_steps.prefab_from_building(page, sf.MAP, 'XComBuildingVolume_3', 'Yard Shed', skip=['Pipe'], pad=12)
        self.assertEqual(page.ran[0][1], ['XComBuildingVolume_3', 'Yard Shed', ['Pipe'], 12, False, None])
        [put] = shelf.puts
        self.assertEqual(put['expectedRevision'], 1)
        [record] = put['document']['buildings']
        self.assertEqual(record, dict(id=str(uuid.uuid5(uuid.UUID(prefab_id), 'XComBuildingVolume_3')), name='Yard Shed', kind='building',
                                        floors=[dict(boxes=[[58.0, 6.0, 0.0, 358.0, 106.0, 192.0]]), dict(boxes=[[58.0, 6.0, 192.0, 358.0, 106.0, 384.0]])]))
        self.assertNotIn('revision', put['document'])
        self.assertEqual(out['saved'], dict(id=prefab_id, revision=2, name='Yard Shed', tiles=[3, 1], pieces=3, lights=0, effects=0,
                                            sounds=0, flares=0, buildings=1))
        self.assertEqual(out['height'], dict(step=0.0, gridBottom=-32.0, lowestFloor=-32, kept=False, found=False))
        # a piece that can't go into a prefab: none is kept out silently
        with self.assertRaises(Stop) as stop:
            page_steps.prefab_from_building(sf.FakePage(self.stand.client, [building(prefab_id, left=['a ladder of a stream'])]),
                                            sf.MAP, 'XComBuildingVolume_3', 'Yard Shed')
        self.assertIn('1 piece(s) of XComBuildingVolume_3', stop.exception.message)
        self.assertEqual(len(shelf.puts), 1)
        # only what would be selected
        dry = page_steps.prefab_from_building(sf.FakePage(self.stand.client, [building(prefab_id)]), sf.MAP, 'XComBuildingVolume_3',
                                              'Yard Shed', dry=True)
        self.assertNotIn('saved', dry)
        self.assertEqual(len(shelf.puts), 1)
        with self.assertRaises(Stop) as stop:
            page_steps.prefab_from_building(sf.FakePage(self.stand.client, [dict(refused='0 buildings of this map are called X')]),
                                            sf.MAP, 'X', 'Yard Shed')
        self.assertIn('no prefab was made of X', stop.exception.message)

    def test_a_building_on_a_deck_has_its_floor_at_height_0(self):
        # the pier's site office: its floor a level over the map's grid bottom (its box a unit over that); the page's
        # own save puts height 0 at the grid bottom, so its floor would stand a level over any ground it is pasted on
        shelf = Prefabs(self.stand.editor)
        prefab_id = shelf.add('Site Office')
        out = page_steps.prefab_from_building(sf.FakePage(self.stand.client, [building(prefab_id, deck=65)]), sf.MAP,
                                              'XComBuildingVolume_3', 'Site Office', cursor=True, ground=64.0)
        [put] = shelf.puts
        self.assertEqual(out['height'], dict(step=64.0, gridBottom=-32.0, lowestFloor=33, kept=False, found=True))
        self.assertEqual([p['location'][2] for p in put['document']['pieces']], [-64.0] * 3)      # (every piece down a level)
        [record] = put['document']['buildings']
        self.assertEqual(record['floors'][0]['boxes'], [[58.0, 6.0, 1.0, 358.0, 106.0, 193.0]])
        self.assertIs(record['cursorFloors'], True)
        # kept where the editor's Save as prefab puts it, on asking
        shelf = Prefabs(self.stand.editor)
        prefab_id = shelf.add('Site Office')
        out = page_steps.prefab_from_building(sf.FakePage(self.stand.client, [building(prefab_id, deck=65)]), sf.MAP,
                                              'XComBuildingVolume_3', 'Site Office', keep_height=True, ground=64.0)
        [put] = shelf.puts
        self.assertEqual((out['height']['step'], put['document']['pieces'][0]['location'][2]), (0.0, 0.0))
        self.assertEqual(put['document']['buildings'][0]['floors'][0]['boxes'][0][2], 65.0)
        self.assertNotIn('cursorFloors', put['document']['buildings'][0])

    def test_a_buildings_ground_is_where_the_floor_tiles_round_it_are(self):
        # the floor tiles in the ring round its boxes, the most of them: a deck's office stands a level up, a boxcar on
        # its wheels on the ground though its floor box starts most of a level up
        import types

        def scene(floor_z, ring):
            boxes = [dict(min=[96, 96, floor_z], max=[288, 288, floor_z + 192])]
            tiles = [dict(tile=[i, j, k], location=[0, 0, 0]) for (i, j), k in ring.items()]
            tiles += [dict(tile=[2, 2, 1], location=[0, 0, 0])]                 # (inside: not counted)
            return types.SimpleNamespace(s=dict(buildings=[dict(actor='XComBuildingVolume_1', floors=[dict(boxes=boxes)])],
                                                tactical=dict(floorTiles=tiles)), origin=[0.0, 0.0, -64.0])
        ring = [(0, j) for j in range(5)] + [(4, j) for j in range(5)] + [(i, 0) for i in range(1, 4)] + [(i, 4) for i in range(1, 4)]
        office = scene(65, {t: 1 for t in ring})
        self.assertEqual(page_steps.building_ground(office, 'XComBuildingVolume_1'), 64.0)
        boxcar = scene(61, {**{t: 0 for t in ring}, (0, 2): 1, (4, 2): 1})      # (its open doors' deck tiles)
        self.assertEqual(page_steps.building_ground(boxcar, 'XComBuildingVolume_1'), 0.0)
        self.assertIsNone(page_steps.building_ground(scene(0, {}), 'XComBuildingVolume_1'))
        self.assertIsNone(page_steps.building_ground(office, 'XComBuildingVolume_9'))
        self.assertIsNone(page_steps.building_ground(None, 'XComBuildingVolume_1'))

    def test_a_prefab_saved_over_its_own_name(self):
        shelf = Prefabs(self.stand.editor)
        prefab_id = shelf.add('Yard Shed')
        page = sf.FakePage(self.stand.client, [building('another-id')])
        out = page_steps.prefab_from_building(page, sf.MAP, 'XComBuildingVolume_3', 'Yard Shed', replace=dict(id=prefab_id, revision=1))
        self.assertEqual(page.ran[0][1][5], dict(id=prefab_id, revision=1))     # (the page saves over it)
        self.assertEqual((out['saved']['id'], shelf.puts[0]['expectedRevision']), (prefab_id, 1))
        # a page that saved a new one in its place is refused
        page = sf.FakePage(self.stand.client, [lambda arg: dict(building('another-id')(arg[:5] + [None]))])
        with self.assertRaises(Stop) as stop:
            page_steps.prefab_from_building(page, sf.MAP, 'XComBuildingVolume_3', 'Yard Shed', replace=dict(id=prefab_id, revision=2))
        self.assertIn('not over', stop.exception.message)


class StepCommands(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, sf.Library())
        self.store = self.stand.projects.store
        sf.write_scene(self.ws.cache)
        self.stand.editor.routes[('GET', '/maps.json')] = lambda body: dict(maps=[dict(id=sf.MAP, label='Spine Yard', ready=True)])
        self.shelf = Prefabs(self.stand.editor)
        self.pages = []

    @contextlib.contextmanager
    def page(self, answers):
        def session(client):
            page = sf.FakePage(client, answers)
            self.pages.append(page)
            return contextlib.nullcontext(page)
        with mock.patch.object(page_steps, 'PageSession', session), self.stand.serving():
            yield

    def cleared(self, arg):
        name, size = arg
        saved = self.stand.projects.add(sf.project_document(str(uuid.uuid4()), name))
        return dict(id=saved['id'], revision=saved['revision'], names={}, grid=size, zones=0, overrides=0, changes=0)

    def test_new(self):
        with self.page([self.cleared]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        folder = map_runs.map_of(self.ws, 'yard')
        base = folder.base()
        self.assertEqual((answer['revision'], answer['data']['id'], answer['data']['map']), (1, base['id'], sf.MAP))
        self.assertEqual(base, self.store.load(base['id']))
        record = folder.record()
        self.assertEqual({k: record[k] for k in ('id', 'name', 'map', 'sha256', 'output')},
                         dict(id=base['id'], name='Spine Yard', map=sf.MAP, sha256=sf.SHA, output=base['output']))
        self.assertEqual(self.pages[0].ran[0][1], ['Spine Yard', None])
        # the key made from the name, and a size
        with self.page([self.cleared]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Small Yard 2', '10', '12', '2', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertTrue(map_runs.MapFolder(self.ws, 'small-yard-2').exists())
        self.assertEqual(self.pages[1].ran[0][1], ['Small Yard 2', [10, 12, 2]])
        # a key the workspace has already: nothing is opened, and the way to start its base over is named
        with self.page([self.cleared]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--workspace', self.ws.root)
        self.assertEqual((code, answer['status']), (3, CONFLICT))
        self.assertIn('--replace', answer['next'])
        self.assertEqual(len(self.pages), 2)

    def test_new_replace_starts_a_base_over(self):
        with self.page([self.cleared]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        folder = map_runs.map_of(self.ws, 'yard')
        old = folder.record()
        for name in ('generator.py', 'sources.json', 'marks.json'):
            (folder.folder / name).write_text('kept\n', encoding='utf-8', newline='\n')
        run = folder.new_run().keep_project(self.store.load(old['id']), b'{}')
        folder.write_record(seed=3, generated=dict(revision=7, run=run.name, layout='x'), settingsSaved=dict(revision=2, fields=['sun']))
        with self.page([self.cleared]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '10', '12', '2', '--key', 'yard', '--replace',
                                          '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.pages[-1].ran[0][1], ['Spine Yard', [10, 12, 2]])
        record, base = folder.record(), folder.base()
        self.assertNotEqual(record['id'], old['id'])
        self.assertEqual((record['id'], base['id'], record['seed'], record['created']), (answer['data']['id'], record['id'], 3, old['created']))
        self.assertEqual(record['replaced']['id'], old['id'])
        self.assertNotIn('generated', record)
        self.assertNotIn('settingsSaved', record)
        for name in ('generator.py', 'sources.json', 'marks.json'):
            self.assertEqual((folder.folder / name).read_text(encoding='utf-8'), 'kept\n')
        self.assertTrue(run.file.is_file())
        # the old project was moved out of the store into a run of the map, its bytes kept, and the answer says so
        with self.assertRaises(page_steps.projects.ProjectError):
            self.store.load(old['id'])
        aside = folder.run(answer['data']['replaced']['setAside'])
        self.assertEqual(answer['data']['replaced'], dict(id=old['id'], name='Spine Yard', kept=False, setAside=aside.name))
        self.assertEqual((aside.record['command'], aside.record['project']['id']), ('new --replace', old['id']))
        self.assertEqual(json.loads((aside.folder / 'project.json').read_bytes())['id'], old['id'])
        self.assertEqual(len(list((aside.folder / 'replaced' / 'project').glob('*.json'))), 1)
        self.assertIn('old-project-set-aside', [f['code'] for f in answer['findings']])
        # the old project's run is no evidence of the new one
        with self.assertRaises(Stop):
            folder.run()
        # a map fetched from or published to the user's editor is not started over, whichever record says so (the rule
        # generate shares, map_ownership.py), nor one whose records disagree
        record = folder.record()
        for name, make, code_of in (('a copy record', lambda: folder.write_record(copy=dict(sha256='x', base=1)), 'user-project'),
                                    ('a publish cut short', lambda: folder.write_record(publishing=dict(id=record['id'])), 'user-project'),
                                    ('a published folder', lambda: folder.published.mkdir(), 'user-project'),
                                    ('no base', lambda: folder.base_file.unlink(), 'owner-unknown')):
            with self.subTest(name):
                base = folder.base()
                make()
                with self.page([self.cleared]):
                    code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--replace', '--workspace', self.ws.root)
                self.assertEqual((code, answer['status'], answer['data']['code']), (3, CONFLICT, code_of))
                self.assertEqual(len(self.pages), 2)            # (no page opened)
                if folder.published.exists(): folder.published.rmdir()
                map_runs.write_json(folder.record_file, record)
                map_runs.write_json(folder.base_file, base)

    def named(self, arg):
        """Clear map as the page does it: the new project's map names asked of the server's names (outputnames), which
        leave out every name the store's projects and the builds folder hold."""
        name, size = arg
        output = page_steps.outputnames.Service(self.store, self.ws.builds, lambda: []).preview(name, sf.MAP)['output']
        saved = self.stand.projects.add(sf.project_document(str(uuid.uuid4()), name, output=output))
        return dict(id=saved['id'], revision=saved['revision'], names={}, grid=size, zones=0, overrides=0, changes=0)

    def build_of(self, project):
        """A build folder of the project in the workspace's builds, named after its map name, as the Build leaves one."""
        folder = self.ws.builds / project['output']['shipAs']
        folder.mkdir(parents=True)
        (folder / 'manifest.json').write_text(json.dumps(dict(
            schema=page_steps.outputnames.BUILD_SCHEMA, variant=project['output']['shipAs'], patch=project['output']['patch'],
            project=dict(id=project['id'], name=project['name']), files={})), encoding='utf-8', newline='\n')
        return folder

    def test_preview_and_restore_interrupted_replacement(self):
        with self.page([self.named]):
            _, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--workspace', self.ws.root)
        old = self.store.load(answer['data']['id'])
        built = self.build_of(old)
        path = self.store.path(old['id'])
        original = path.read_bytes()
        folder = map_runs.map_of(self.ws, 'yard')
        page_steps.SetAside(self.ws, folder, folder.record())
        args = ['restore-replaced', 'yard', '--workspace', self.ws.root]
        code, preview, _ = sf.run_main(*args)
        self.assertEqual(code, 0, preview)
        self.assertFalse(path.exists())
        built.mkdir()
        self.assertEqual(sf.run_main(*args, '--apply')[0], 3)
        built.rmdir()
        code, result, _ = sf.run_main(*args, '--apply')
        self.assertEqual(code, 0, result)
        self.assertEqual(path.read_bytes(), original)
        self.assertTrue((built / 'manifest.json').is_file())
        self.assertEqual(sf.run_main(*args, '--apply')[0], 3)

    def test_new_replace_frees_the_old_projects_map_names(self):
        with self.page([self.named]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        old = self.store.load(answer['data']['id'])
        names = old['output']
        self.assertEqual(names['shipAs'], 'SpineYard')
        built = self.build_of(old)
        theirs = self.store.path(old['id']).read_bytes()
        # a Clear that fails: everything moved is put back where it was
        with self.page([lambda arg: dict(refused='the page did not save the project')]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--replace', '--workspace', self.ws.root)
        self.assertNotEqual(code, 0, answer)
        self.assertEqual(self.store.path(old['id']).read_bytes(), theirs)
        self.assertTrue((built / 'manifest.json').is_file())
        # replaced: the new project takes the same map names (before, it got others, and publish then stopped on the
        # clash), the old one and its build kept in a run of the map
        with self.page([self.named]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--replace', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['output'], names)
        aside = map_runs.map_of(self.ws, 'yard').run(answer['data']['replaced']['setAside'])
        self.assertEqual((aside.folder / 'project.json').read_bytes(), theirs)
        self.assertTrue((aside.folder / 'replaced' / 'builds' / names['shipAs'] / 'manifest.json').is_file())
        self.assertFalse(built.exists())
        self.assertIn('the new project\'s are %s, %s' % (names['shipAs'], names['patch']), next(
            f['message'] for f in answer['findings'] if f['code'] == 'old-project-set-aside'))
        # a project a page keeps unsaved changes of stays in the store, and the answer says its names stay taken
        now = self.store.load(answer['data']['id'])
        self.store.save_recovery(now['id'], dict(baseRevision=now['revision'], document={k: v for k, v in now.items()
                                                                                         if k not in ('revision', 'savedAt')}))
        with self.page([self.named]):
            code, answer, _ = sf.run_main('new', sf.MAP, 'Spine Yard', '--key', 'yard', '--replace', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertIsNotNone(self.store.load(now['id']))
        self.assertNotEqual(answer['data']['output']['shipAs'], names['shipAs'])
        kept = next(f for f in answer['findings'] if f['code'] == 'old-project-kept')
        self.assertEqual(kept['level'], 'warning')
        self.assertIn('a page keeps unsaved changes of it', kept['message'])

    def test_prefab_ground_bottom_includes_geometry_below_the_floor_box(self):
        prefab_id = self.shelf.add('Roof shed')
        with self.page([building(prefab_id, deck=192)]):
            code, answer, _ = sf.run_main('prefab', 'from-building', sf.MAP, 'XComBuildingVolume_3', 'Roof Copy',
                                          '--ground-bottom', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertIn('lowest piece or floor box is at height 0', answer['summary'])
        self.assertEqual(answer['data']['corner']['at'][2], 155.5)
        self.assertEqual(self.shelf.docs[prefab_id]['buildings'][-1]['floors'][0]['boxes'][0][2], 4.5)

    def test_prefab_from_building_and_list(self):
        made = building(self.shelf.add('Yard Shed'))
        with self.page([made]):
            code, answer, _ = sf.run_main('prefab', 'from-building', sf.MAP, 'XComBuildingVolume_3', 'Spine Shed', '--skip', 'Pipe,Wire',
                                          '--pad', '4', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.pages[0].ran[0][1], ['XComBuildingVolume_3', 'Spine Shed', ['Pipe', 'Wire'], 4.0, False, None])
        self.assertIn('3 pieces, 1 building(s), 3 by 1 tiles', answer['summary'])
        # (the made-up map has no floor tiles round the shed: its ground is not found, and that is said)
        self.assertIn('as the editor\'s Save as prefab has it (no floor tile of the map is round it', answer['summary'])
        # the paste's height is the map's ground where it stands, not the grid's bottom flatly; a generator pastes it on
        # a map made here, a change list's paste on a map fetched or published
        self.assertIn("in a generator (a map made here): ctx.paste('Spine Shed', d.x(i), d.y(j), z); on a map fetched or "
                      'published (no generator runs over it): a change list\'s paste, {"op": "paste", "prefab": "Spine Shed", '
                      '"tile": [i, j], "z": z} (mapmaker patch apply --help), z: the top of the map\'s ground where it stands',
                      answer['next'])
        self.assertIn('d.z(0) only where the ground is the grid\'s bottom', answer['next'])
        self.assertIn('mapmaker prefab test "Spine Shed" --quick', answer['next'])
        # where it stood in its map: its corner's tile and level, and the paste that puts it back there
        self.assertEqual(answer['data']['corner'], dict(at=[192, 2544, -32], tile=[13.5, 2], level=0, words='13.5, 2', height='level 0'))
        self.assertIn('It was taken from URB_Spine with its corner at tile 13.5, 2, its height 0 at level 0 (z -32)', answer['summary'])
        self.assertIn('back where the game has it, on a map of URB_Spine: ctx.paste(\'Spine Shed\', 192, 2544, -32), or '
                      '{"op": "paste", "prefab": "Spine Shed", "at": [192, 2544, -32]}', answer['next'])
        self.assertIn('It is at revision 2: the page\'s Save as prefab saves it, then this command saves', answer['summary'])
        # a --skip name that left nothing out is a warning (Pipe did; Wire matched nothing)
        warned = [f for f in answer['findings'] if f['code'] == 'skip-unmatched']
        self.assertEqual(len(warned), 1)
        self.assertIn('--skip Wire matched no piece', warned[0]['message'])
        # names in any case; what a wide --pad takes outside the boxes is named
        with self.page([made]):
            code, answer, _ = sf.run_main('prefab', 'from-building', sf.MAP, 'XComBuildingVolume_3', 'Spine Shed', '--dry',
                                          '--skip', ' pipe ', '--pad', '200', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.pages[1].ran[0][1][2], ['pipe'])
        self.assertIn('nothing was saved', answer['summary'])
        self.assertNotIn('skip-unmatched', [f['code'] for f in answer['findings']])
        [outside] = [f for f in answer['findings'] if f['code'] == 'pad-outside']
        self.assertIn('1 piece(s) taken stand outside the building\'s floor boxes, within --pad 200 of them: '
                      'XComDestructibleActor_20 (SedanBody)', outside['message'])
        # a name the library has already: nothing is opened, and the way out is said
        with self.page([made]):
            code, answer, _ = sf.run_main('prefab', 'from-building', sf.MAP, 'XComBuildingVolume_3', 'Yard Shed', '--workspace', self.ws.root)
        self.assertEqual((code, answer['status']), (3, CONFLICT))
        self.assertIn('--replace', answer['next'])
        self.assertIn('mapmaker prefab delete "Yard Shed"', answer['next'])
        self.assertEqual(len(self.pages), 2)
        # --replace: saved over it as its next revision, with its floors the cursor's, at the grid's height on asking
        shed = next(p for p in self.shelf.docs.values() if p['name'] == 'Yard Shed')
        with self.page([building(shed['id'], deck=65)]):
            code, answer, _ = sf.run_main('prefab', 'from-building', sf.MAP, 'XComBuildingVolume_3', 'Yard Shed', '--replace', '--cursor',
                                          '--keep-height', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.pages[2].ran[0][1][5], dict(id=shed['id'], revision=2))      # (its revision now, read from it)
        self.assertIn('replacing the one of that name', answer['summary'])
        self.assertIn('with its floors the cursor\'s', answer['summary'])
        self.assertIn("ctx.paste('Yard Shed', d.x(i), d.y(j), z)", answer['next'])
        self.assertIn('its height 0 is URB_Spine\'s grid bottom, as the editor\'s Save as prefab has it', answer['summary'])
        self.assertEqual(answer['data']['corner']['at'], [192, 2544, -32])
        self.assertTrue(self.shelf.docs[shed['id']]['buildings'][0]['cursorFloors'])
        with self.stand.serving():
            code, answer, _ = sf.run_main('prefab', 'list', '--workspace', self.ws.root)
        self.assertEqual(code, 0)
        self.assertEqual([p['name'] for p in answer['data']['prefabs']], ['Yard Shed'])
        self.assertIn('1 building(s)', answer['summary'])


# ---- the spine on the game ------------------------------------------------------------------------------------------

BASE_MAP = 'URB_Trainyard'
VOLUME = 'XComBuildingVolume_5'
PREFAB = 'Spine Boxcar'
GENERATOR = '''\
CRATE = %(crate)r
PREFAB = %(prefab)r


def generate(ctx):
    d = ctx.doc
    crate = ctx.sources.name(CRATE, prefer=%(map)r)
    crates = []
    for k, (i, j) in enumerate(((3, 3), (5, 3), (7.5, 3), (3, 5.5))):
        crates += d.at_tile(crate, i, j, z=d.z(0), deg=90 * (k %% 2), tag='crate')
    d.cover('low', d.x(3), d.y(3), d.z(0), 96, 96, on=crates[:1])
    ctx.paste(PREFAB, d.x(20), d.y(4), d.z(0), deg=0, tag='boxcar')
    ctx.paste(PREFAB, d.x(20), d.y(24), d.z(0), deg=90, tag='boxcar turned')
'''


def short(actor):
    return str(actor).split('.')[-1]


class OnTheGame(unittest.TestCase):
    """One workspace for the class: its server started once, stopped and the workspace deleted however the class
    ends."""

    @classmethod
    def setUpClass(cls):
        if not os.environ.get('XCOM_PRE_RELEASE_TESTS'):
            raise unittest.SkipTest('a whole run of the map maker on a real map (minutes): a pre-release check, '
                                    'run_tests.py --pre-release sets XCOM_PRE_RELEASE_TESTS')
        import settings as editor_settings
        try:
            game, note = editor_settings.game_install(editor_settings.load_settings())
        except (OSError, ValueError) as error:
            game, note = None, str(error)
        if game is None:
            raise unittest.SkipTest('no game install is configured in the editor\'s settings (%s)' % note)
        if not fx.VENDOR.is_file():
            raise unittest.SkipTest('the page\'s three.js is not installed (python tools/viewer/setup_vendor.py)')
        probe = page_runner.probe()
        if not probe['ok']:
            raise unittest.SkipTest('a local browser does not start headless: %s' % probe['detail'])
        cls.started, cls.steps = time.monotonic(), []
        cls.home = Path(tempfile.mkdtemp(prefix='spine-'))
        cls.addClassCleanup(shutil.rmtree, cls.home, True)
        workspace.init(cls.home / 'ws')
        cls.ws = workspace.Workspace(cls.home / 'ws')
        cls.addClassCleanup(cls.stop_server)
        workspace_server.start(cls.ws)
        cls.client = workspace_server.client_of(cls.ws, timeout=600)

    @classmethod
    def stop_server(cls):
        try:
            workspace_server.stop(cls.ws, wait=600)
        except Stop as stop:
            sys.stderr.write('the spine test\'s server did not stop: %s\n' % stop.message)
        sys.stderr.write('the spine on the game: %s; %.0f s in all\n' % (
            ', '.join('%s %.0f s' % step for step in cls.steps), time.monotonic() - cls.started))

    def command(self, *argv):
        began = time.monotonic()
        code, answer, err = sf.run_main(*argv, '--workspace', self.ws.root)
        self.steps.append((' '.join(argv[:2]), time.monotonic() - began))
        self.assertEqual(code, 0, '%s: %s\n%s' % (' '.join(argv), json.dumps(answer, indent=1)[:3000], err[-3000:]))
        return answer

    def test_drop_to_surface_on_saved_map_and_prefab(self):
        # Two pairs of slabs, one under a ledge and one above another ledge. Each ledge catches
        # the edge of the large slab, away from its centre. Pick the small one to move both.
        self.command('prepare', 'URB_CommercialAlley')
        self.command('new', 'URB_CommercialAlley', 'Drop Alley', '--key', 'drop')
        folder = map_runs.map_of(self.ws, 'drop')
        folder.generator.write_text('''\
def generate(ctx):
    look = ctx.sources.look('slab', 'Core 512 Floor B')
    d = ctx.doc
    p = ctx.prefab('Drop shelf', (5, 4))
    for doc, x, y, z in [(d, d.x(4), d.y(4), d.z(0)), (p, 0, 0, 0)]:
        doc.slab(look, x + 336, y, z, 96, 384)
        low = doc.slab(look, x, y + 96, z + 96.375, 384, 192)
        high = doc.slab(look, x, y + 96, z + 160.375, 96, 96)
        doc.group([low, high], locked=True)
        low = doc.slab(look, x, y + 96, z + 256.625, 96, 96)
        high = doc.slab(look, x, y + 96, z + 320.625, 384, 192)
        doc.group([low, high], locked=True)
        doc.slab(look, x + 336, y, z + 416.875, 96, 384)
    p.save()
''', encoding='utf-8', newline='\n')
        self.command('generate', 'drop')
        pid = folder.record()['id']
        prefab_id = next(p['id'] for p in self.command('prefab', 'list')['data']['prefabs'] if p['name'] == 'Drop shelf')
        self.assertEqual(len(self.command('drop', '--prefab', 'Drop shelf')['data']['pieces']), 6)
        code, bad, _ = sf.run_main('drop', 'drop', 'MissingActor', '--workspace', self.ws.root)
        self.assertEqual((code, bad['data']['code']), (1, 'selection'))
        for target, key, read in [
            (['drop'], 'added', lambda: self.client.project(pid)),
            (['--prefab', 'Drop shelf'], 'pieces', lambda: self.client.get('/prefabs/%s/prefab.json' % prefab_id)),
        ]:
            def name(p):
                return 'added:' + p['id'] if key == 'added' else short(p['actor'])

            before = read()
            top = max(before[key], key=lambda p: p['location'][2])
            empty = self.command('drop', *target, name(top), '--ceiling')
            self.assertFalse(empty['data']['saved'], empty)
            self.assertEqual(read(), before)
            for small, large, dz, flags in [(2, 1, -92.375, []), (3, 4, 92.25, ['--ceiling'])]:
                before = read()
                slabs = sorted(before[key], key=lambda p: p['location'][2])
                args = ['drop', *target, name(slabs[small]), *flags]
                preview = self.command(*args, '--dry-run')
                self.assertEqual(read(), before)
                self.assertEqual(preview['data']['target'], 'ceiling' if dz > 0 else 'floor')
                self.assertAlmostEqual(preview['data']['distance'], abs(dz), delta=0.001, msg=preview)
                saved = self.command(*args)
                self.assertTrue(saved['data']['saved'], saved)
                after = read()
                self.assertEqual(after['revision'], before['revision'] + 1)
                for p in (slabs[small], slabs[large]):
                    # The map's exported grid origin may carry float noise. Save keeps Z to 1/10000.
                    p['location'][2] = round(p['location'][2] + dz, 4)
                self.assertEqual(after[key], before[key])
                self.assertEqual(after['groups'], before['groups'])
                self.assertFalse(self.command(*args)['data']['saved'])
                self.assertEqual(read(), after)

    def test_drop_on_portent_shop_roof(self):
        # This patch of the lower roof is painted out in the source but drawn at Z 274 in battle.
        # Copy just the roof and a small AC unit, so no debris or room below can catch the drop.
        self.command('prepare', 'DLC2_1_Portent')
        self.command('new', 'DLC2_1_Portent', 'Portent roof', '--key', 'portent')
        folder = map_runs.map_of(self.ws, 'portent')
        folder.generator.write_text('''\
def generate(ctx):
    ctx.doc.like('DLC2_1_Portent:XComFracLevelActor_3')
    ctx.doc.piece('DLC2_1_Portent:XComDestructibleActor_103', -1488, 1392, 400)
''', encoding='utf-8', newline='\n')
        self.command('generate', 'portent')
        pid = folder.record()['id']
        before = self.client.project(pid)
        unit = next(p for p in before['added'] if p['location'] == [-1488, 1392, 400])
        preview = self.command('drop', 'portent', 'added:' + unit['id'], '--dry-run')
        self.assertAlmostEqual(preview['data']['distance'], 126, delta=0.1, msg=preview)
        self.assertEqual(self.client.project(pid), before)

    def test_the_spine(self):
        ws, client = self.ws, self.client
        self.command('prepare', BASE_MAP)

        # a new map: the base cleared and kept
        self.command('new', BASE_MAP, 'Spine Yard', '--key', 'yard')
        folder = map_runs.map_of(ws, 'yard')
        base, record = folder.base(), folder.record()
        self.assertFalse(base.get('added'), 'the cleared base has added pieces')
        self.assertIsInstance(base['revision'], int)
        self.assertEqual((base['source']['map'].lower(), record['map'].lower()), (BASE_MAP.lower(), BASE_MAP.lower()))
        self.assertEqual(client.project(base['id'])['revision'], base['revision'])

        # a building saved as a prefab
        answer = self.command('prefab', 'from-building', BASE_MAP, VOLUME, PREFAB)
        saved = answer['data']['saved']
        self.assertGreater(saved['pieces'], 0)
        self.assertEqual(saved['buildings'], 1)
        prefab = client.get('/prefabs/%s/prefab.json' % saved['id'])
        tiles = client.post('/prefabs/size', {'document': prefab})['tiles']
        listed = self.command('prefab', 'list')
        self.assertIn(PREFAB, [p['name'] for p in listed['data']['prefabs']])

        # a small generator, run twice
        index = game_scene.library_index(client)
        crates = [e for e in index['entries'] if e.get('placeable') and e.get('mesh') and not e.get('assembly') and 'crate' in e['name'].lower()
                  and e['source']['package'].lower() == BASE_MAP.lower() and e.get('size') and max(e['size'][:2]) <= 96]
        self.assertTrue(crates, 'the library has no crate of %s to place' % BASE_MAP)
        crate = max(crates, key=lambda e: (e['placed']['count'], e['key']))['name']
        folder.generator.write_text(GENERATOR % dict(crate=crate, prefab=PREFAB, map=BASE_MAP), encoding='utf-8', newline='\n')
        first = self.command('generate', 'yard')
        second = self.command('generate', 'yard')
        self.assertEqual(second['data']['layout'], first['data']['layout'])
        self.assertIs(second['data']['sameAsLast'], True)
        pasted = second['data']['pasted']
        self.assertEqual([(p['prefab'], p['pasted'], p['of']) for p in pasted], [(PREFAB, len(prefab['pieces']), len(prefab['pieces']))] * 2)
        project = client.project(base['id'])
        self.assertEqual(len(project.get('buildings') or []), len(base.get('buildings') or []) + sum(p['buildings'] for p in pasted))
        self.assertGreaterEqual(sum(p['buildings'] for p in pasted), 2)
        self.assertEqual(sorted(t for t in map_runs.read_json(folder.run(second['run']).path('tags.json')).values()), ['cover'] + ['crate'] * 4)
        self.check_pastes(project, prefab, tiles, pasted)

        # the saved project compiled and built quick, the package proven to be the run's
        compiled = self.command('compile', 'yard')
        self.assertEqual([f for f in compiled['findings'] if f['level'] == 'error'], [])
        built = self.command('build', 'yard', '--quick')
        run = folder.run(built['run'])
        self.assertEqual((run.record['build']['mode'], run.record['build']['revision']), ('quick', project['revision']))
        self.assertEqual(run.record['compile']['errors'], 0)
        package, manifest = map_runs.package_of(run)
        self.assertEqual(manifest['attempt'], run.record['build']['attempt'])

        # saved again: the package is the same, so the run's evidence stands; a later build replaces it
        document = client.project(base['id'])
        client.save_project(base['id'], document, document['revision'])
        self.assertEqual(map_runs.package_of(folder.run(run.name))[1]['attempt'], manifest['attempt'])
        again = self.command('build', 'yard', '--quick')
        self.assertNotEqual(again['run'], run.name)
        with self.assertRaises(Stop) as stop:
            map_runs.package_of(folder.run(run.name))
        self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'stale-build'))
        self.assertEqual(map_runs.package_of(folder.run(again['run']))[1]['attempt'], folder.run(again['run']).record['build']['attempt'])

    def check_pastes(self, project, prefab, tiles, pasted):
        """Each pasted piece stands where the paste puts the prefab's piece: the prefab's own corner at the target, the
        prefab turned `deg` from x toward y about it and, a quarter turned, moved so its footprint starts at the target."""
        by_source = {}
        for p in prefab['pieces']:
            if p.get('from'):
                by_source.setdefault((p['from']['package'].lower(), short(p['from']['actor'])), []).append(p)
        unique = {k: v[0] for k, v in by_source.items() if len(v) == 1}
        added = {a['actor']: a for a in project['added']}
        for paste in pasted:
            deg = paste['deg']
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            w, h = tiles[0] * 96, tiles[1] * 96
            corners = [(x * c - y * s, x * s + y * c) for x, y in ((0, 0), (w, 0), (0, h), (w, h))]
            offset = [-min(v[0] for v in corners), -min(v[1] for v in corners)]
            for k in range(2):
                self.assertAlmostEqual(paste['offset'][k], offset[k], places=3, msg=paste)
            tx, ty, tz = paste['target']
            matched = 0
            for actor in paste['actors']:
                record = added[actor]
                piece = unique.get((record['from']['package'].lower(), short(record['from']['actor']))) if record.get('from') else None
                if piece is None:
                    continue
                px, py, pz = piece['location']
                want = [tx + offset[0] + px * c - py * s, ty + offset[1] + px * s + py * c, tz + pz]
                for k in range(3):
                    self.assertAlmostEqual(record['location'][k], want[k], delta=0.05, msg='%s pasted at %s, not %s (turned %s)'
                                           % (short(actor), record['location'], want, deg))
                turn = (record['rotation'][1] - piece['rotation'][1] - deg * 65536 / 360) % 65536
                self.assertLess(min(turn, 65536 - turn), 2, '%s turned %s, not %s more' % (short(actor), record['rotation'], deg))
                matched += 1
            self.assertGreaterEqual(matched, min(5, len(paste['actors'])), 'too few pasted pieces matched their prefab piece')


if __name__ == '__main__':
    unittest.main()
