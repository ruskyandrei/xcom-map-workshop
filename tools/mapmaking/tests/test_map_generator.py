"""A map's generator run (map_generator.py): the script loaded (and refused without a generate), run in a process of
its own that finds a helper module lying beside it, the layout's name that ignores ids, and `mapmaker generate` end to
end against a stand-in editor keeping the project in the workspace's own store: the same layout from the same base and
seed, another seed another layout, a generator that fails or stops saving nothing, the server's refusal said, and a
generator run by nothing but `generate`. A map that is the user's, whose records disagree or whose project was changed
by hand is never generated over (map_ownership.py): the script is not loaded and the projects folder keeps every byte,
and a candidate of its own is generated beside it on asking. No game install is read."""
import contextlib
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import uuid

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Stop
import map_generator
import map_ownership
import map_runs
import page_runner
import page_steps

GENERATOR = '''\
def generate(ctx):
    d = ctx.doc
    crate = ctx.sources.name('CrateA')
    crates = []
    for k in range(3):
        crates += d.at_tile(crate, 2 + 3 * k + ctx.rng.random(), 4, z=d.z(0), deg=90 * k, tag='crate')
    d.cover('low', d.x(2), d.y(4), d.z(0), 96, 96, on=crates[:1])
    d.light(d.x(5), d.y(5), d.z(3), (255, 220, 180), 1.2, 600)
    ctx.intent(rooms=[dict(name='yard', tiles=[0, 0, 5, 5])])
    ctx.intent(rooms=dict(name='shed', tiles=[6, 6, 8, 8]))
    print('laid', len(crates), 'crates')
'''


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')
    return path


class Loading(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='generator-'))
        self.addCleanup(shutil.rmtree, self.folder, True)
        saved = list(sys.path)
        self.addCleanup(lambda: sys.path.__setitem__(slice(None), saved))

    def test_no_file_and_no_generate_are_usage_errors(self):
        with self.assertRaises(Stop) as stop:
            map_generator.load(self.folder / 'nothing.py')
        self.assertEqual(stop.exception.status, USAGE)
        with self.assertRaises(Stop) as stop:
            map_generator.load(write(self.folder / 'other.py', 'def make(ctx):\n    pass\n'))
        self.assertEqual(stop.exception.status, USAGE)
        self.assertIn('generate(ctx)', stop.exception.message)
        module = map_generator.load(write(self.folder / 'good.py', GENERATOR))
        self.assertTrue(callable(module.generate))


P = 'TheWorld.PersistentLevel.'


class LayoutName(unittest.TestCase):
    """The layout's name (layout_of, version 2): the same whatever ids, copy serials and link serials a page paste gives
    and in whatever order it lists things; another for any piece moved, any member swapped between groups of one size,
    a break flag, a partner, a nested group, a building held or an assembly's links; none, with its reason, where pieces
    can't be told apart; and a reference to nothing said (KB-86)."""

    def document(self, k=0, dx=0.0, shuffle=False):
        """A layout as a page paste leaves it, every id and serial of the paste's making taken from `k`: three crates,
        a car (its body naming its glass, both sharing a link tag), a cover block; a group of two crates breaking
        together, one of a crate and the block, and one marking a pasted prefab that holds the first, the car's body,
        a building the paste made and a piece of the base map."""
        n = iter(range(100))

        def piece(name, x, link=None, partner=None, **more):
            return dict(id='id-%d-%d' % (k, next(n)), actor='%s%s_copy%d' % (P, name, 10 * k + len(more) + int(x)),
                        prefab=link, partner=partner, components=['C'], location=[x, 10.0, 0.0], rotation=[0, 0, 0],
                        **{'from': dict(package='URB_Spine', level='base', actor=P + name)}, **more)
        crates = [piece('Crate_1', 96.0 * c + (dx if c == 1 else 0), recipe=dict(key='crate', name='CrateA')) for c in range(3)]
        glass = piece('Glass_2', 501.0, link='copy%d:Car' % k)
        body = piece('Body_1', 500.0, link='copy%d:Car' % k, partner=glass['actor'])
        block = dict(id='id-%d-b' % k, actor='%sCoverBlock_copy%d' % (P, 77 + k), template=dict(kind='cover', version=2),
                     cover=dict(type='low', size=[96, 96], heights=[-12, 84]), location=[192.0, 10.0, 0.0], rotation=[0, 0, 0])
        added = crates + [glass, body, block]
        shed = dict(id='made-%d' % k, name='Shed', kind='building', floors=[dict(boxes=[[0, 0, 0, 96, 96, 192]])])
        groups = [dict(id='g-%d-1' % k, locked=True, breakTogether=True, members=[{'added': crates[0]['actor']}, {'added': crates[1]['actor']}]),
                  dict(id='g-%d-2' % k, locked=True, breakTogether=True, members=[{'added': crates[2]['actor']}, {'added': block['actor']}])]
        groups.append(dict(id='g-%d-3' % k, locked=True, breakTogether=False, prefab=dict(id='pf', name='Shed', revision=3),
                           members=[{'group': groups[0]['id']}, {'added': body['actor']}, {'building': shed['id']},
                                    dict(package='URB_Spine', level='base', actor=P + 'Fence_4')]))
        document = dict(id='p%d' % k, name='Yard', revision=4 + k, savedAt='t%d' % k, created='c', nextSerial=30 + k,
                        view=dict(camera=[k, 0, 0]), picture=dict(sha256=str(k) * 64), added=added, groups=groups,
                        buildings=[shed, dict(id='map:XComBuildingVolume_3', name='Hall', replaces=dict(package='URB_Spine', level='base',
                                                                                                        actor=P + 'XComBuildingVolume_3'),
                                              floors=[dict(boxes=[[0, 0, 0, 96, 96, 192]], volumes=['V'])])],
                        landingZones=[dict(id='a')], diagonalCover=dict(marks=[dict(tile=[1, 1], by=block['actor'])]))
        if shuffle:
            for key in ('added', 'groups', 'buildings'):
                document[key].reverse()
            for g in document['groups']:
                g['members'].reverse()
        return document

    def name(self, document):
        layout = map_generator.layout_of(document)
        self.assertIsNotNone(layout.digest, layout.reason)
        return layout.digest

    def actors(self, document):
        return {r['actor'].split('.')[-1].split('_copy')[0]: r['actor'] for r in document['added']}

    def test_the_same_layout_whatever_ids_serials_and_order(self):
        first = map_generator.layout_of(self.document(0))
        self.assertTrue(first.digest.startswith('layout/2:'), first.digest)
        self.assertEqual(first.findings, [])
        self.assertEqual(self.name(self.document(1, shuffle=True)), first.digest)
        self.assertEqual(self.name(self.document(7)), first.digest)

    def test_a_piece_moved_by_any_amount_is_another_layout(self):
        same = self.name(self.document(0))
        for dx in (0.001, -0.5, 96):
            self.assertNotEqual(self.name(self.document(0, dx=dx)), same, dx)
        moved = self.document(0)
        moved['buildings'][1]['id'] = 'map:XComBuildingVolume_4'      # a building of the map keeps its own id
        self.assertNotEqual(self.name(moved), same)
        zones = self.document(0)
        zones['landingZones'] = []
        self.assertNotEqual(self.name(zones), same)
        recipe = self.document(0)
        recipe['added'][0]['recipe'] = dict(key='crate-b', name='CrateA')
        self.assertNotEqual(self.name(recipe), same)
        marked = self.document(0)                   # (the rest names a piece by its label: another piece is another layout)
        marked['diagonalCover']['marks'][0]['by'] = marked['added'][0]['actor']
        self.assertNotEqual(self.name(marked), same)

    def test_each_relationship_changed_alone_is_another_layout(self):
        same = self.name(self.document(0))
        changes = {}

        def change(what, edit):
            doc = self.document(0)
            edit(doc, self.actors(doc), doc['groups'])
            changes[what] = self.name(doc)

        # members swapped between the two groups of two (the review's case: the sizes stay)
        change('swap', lambda d, a, g: (g[0]['members'].__setitem__(1, {'added': d['added'][2]['actor']}),
                                         g[1]['members'].__setitem__(0, {'added': d['added'][1]['actor']})))
        change('break flag', lambda d, a, g: g[0].__setitem__('breakTogether', False))
        change('locked', lambda d, a, g: g[1].__setitem__('locked', False))
        change('prefab mark', lambda d, a, g: g[2]['prefab'].__setitem__('revision', 4))
        change('partner', lambda d, a, g: [r.__setitem__('partner', d['added'][0]['actor']) for r in d['added'] if r['actor'] == a['Body_1']])
        change('no partner', lambda d, a, g: [r.__setitem__('partner', None) for r in d['added'] if r['actor'] == a['Body_1']])
        change('nested', lambda d, a, g: g[2]['members'].__setitem__(0, {'group': g[1]['id']}))
        change('building held', lambda d, a, g: g[2]['members'].pop(2))
        change('assembly', lambda d, a, g: [r.__setitem__('prefab', 'copy99:Car') for r in d['added'] if r['actor'] == a['Glass_2']])
        change('assembly tag', lambda d, a, g: [r.__setitem__('prefab', r['prefab'].replace('Car', 'Van')) for r in d['added'] if r.get('prefab')])
        change('base member', lambda d, a, g: g[2]['members'][3].__setitem__('actor', P + 'Fence_5'))
        for what, name in changes.items():
            self.assertNotEqual(name, same, what)
        self.assertEqual(len(set(changes.values())), len(changes))

    def test_duplicates_told_apart_by_their_links_or_said_unknown(self):
        def twins(k, grouped):
            doc = self.document(k)
            extra = [dict(copy.deepcopy(doc['added'][0]), id='dup-%d-%d' % (k, c), actor='%sCrate_1_copy%d' % (P, 900 + 10 * k + c),
                          location=[700.0, 10.0, 0.0]) for c in range(2)]
            doc['added'] += extra
            if grouped:     # (both in one group: still plain copies of one another)
                doc['groups'].append(dict(id='g-%d-9' % k, locked=True, breakTogether=True, members=[{'added': e['actor']} for e in extra]))
            return doc, extra
        for grouped in (False, True):
            self.assertEqual(self.name(twins(0, grouped)[0]), self.name(twins(1, grouped)[0]), grouped)
            self.assertNotEqual(self.name(twins(0, grouped)[0]), self.name(self.document(0)), grouped)
        # alike, each with a cover block of its own alike too, in groups of their own alike: which is which is not proved
        doc, extra = twins(0, False)
        for c, e in enumerate(extra):
            block = dict(copy.deepcopy(doc['added'][5]), id='blk-%d' % c, actor='%sCoverBlock_copy%d' % (P, 950 + c), location=[700.0, 10.0, 0.0])
            doc['added'].append(block)
            doc['groups'].append(dict(id='pair-%d' % c, locked=True, breakTogether=True, members=[{'added': e['actor']}, {'added': block['actor']}]))
        layout = map_generator.layout_of(doc)
        self.assertIsNone(layout.digest)
        self.assertIn('Crate_1_copy900', layout.reason)
        self.assertIn('can\'t be proved', layout.reason)

    def test_a_reference_to_nothing_is_a_finding(self):
        doc = self.document(0)
        doc['groups'][0]['members'].append({'added': P + 'Gone_copy5'})
        doc['groups'][1]['members'].append({'group': 'no-such-group'})
        for r in doc['added']:
            if r.get('prefab'): r['partner'] = P + 'Lost_copy6'
        layout = map_generator.layout_of(doc)
        self.assertIsNotNone(layout.digest)
        self.assertEqual([code for code, _ in layout.findings], ['broken-reference'] * 4)
        words = ' '.join(w for _, w in layout.findings)
        for said in ('Gone_copy5', 'a group the project does not have', 'Lost_copy6'):
            self.assertIn(said, words)

    def test_compared_only_with_a_name_of_its_own_version(self):
        now = map_generator.layout_of(self.document(0))
        other = map_generator.layout_of(self.document(0, dx=1))
        compare = map_generator.compare_layout
        self.assertEqual(compare({}, now), (None, dict(version=2, result='first', reason=None)))
        self.assertEqual(compare(dict(layout=now.digest), now), (True, dict(version=2, result='same', reason=None)))
        self.assertEqual(compare(dict(layout=other.digest), now), (False, dict(version=2, result='different', reason=None)))
        for last, said in ((dict(layout='0' * 64), 'earlier map maker'), (dict(layout=None, complete=False), 'did not finish'),
                           (dict(layout=None, layoutUnknown='some pieces stand alike'), 'some pieces stand alike')):
            same, comparison = compare(last, now)
            self.assertEqual((same, comparison['result']), (None, 'unknown'), last)
            self.assertIn(said, comparison['reason'])
        unnamed = map_generator.Layout(None, 'two crates alike')
        self.assertEqual(compare(dict(layout=now.digest), unnamed), (None, dict(version=2, result='unknown', reason='two crates alike')))


class ChildProcess(fx.Computer):
    def test_a_generator_imports_a_helper_beside_it(self):
        ws = self.workspace()
        folder, base = sf.make_map(ws)
        map_runs.write_json(folder.sources_file, sf.kept_sources().kept)      # resolved already: no server needed
        write(folder.folder / 'spine_helper_rows.py', 'def rows():\n    return [(2, 3), (5.5, 3), (9, 3.25)]\n')
        script = write(folder.generator, 'import spine_helper_rows\n\ndef generate(ctx):\n'
                                         '    print("rows", spine_helper_rows.rows())\n'
                                         '    for i, j in spine_helper_rows.rows():\n'
                                         '        ctx.doc.at_tile("CrateA", i, j, z=ctx.doc.z(0), tag="crate")\n'
                                         '    ctx.paste("Yard Shed", ctx.doc.x(10), ctx.doc.y(10), ctx.doc.z(0), deg=90)\n')
        out = ws.root / 'out'
        done = subprocess.run([sys.executable, '-B', map_generator.__file__, '--workspace', str(ws.root), '--key', 'yard',
                               '--script', str(script), '--seed', '3', '--out', str(out)], env=ws.environment(),
                              capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, '')                   # what the script prints is progress, on the error stream
        self.assertIn('rows [(2, 3), (5.5, 3), (9, 3.25)]', done.stderr)
        made = map_runs.read_json(out / map_generator.OUTPUT)
        self.assertEqual(sorted(made), ['boxes', 'document', 'dropped', 'fallbacks', 'intent', 'notes', 'pastes', 'sources', 'tags'])
        self.assertEqual(len(made['document']['added']), 3)
        self.assertEqual(sorted(made['tags'].values()), ['crate'] * 3)
        self.assertEqual(made['pastes'], [dict(prefab='Yard Shed', target=[sf.ORIGIN[0] + 960, sf.ORIGIN[1] + 960, sf.ORIGIN[2]],
                                               deg=90, corner=True, tag='Yard Shed')])
        self.assertEqual(made['document']['id'], base['id'])
        self.assertEqual(made['sources'], ['CrateA'])
        middles = sorted(((b[0] + b[1]) / 2, (b[2] + b[3]) / 2) for b in made['boxes'].values())
        self.assertEqual([(round((x - sf.ORIGIN[0] - 48) / 96, 6), round((y - sf.ORIGIN[1] - 48) / 96, 6)) for x, y in middles],
                         [(2, 3), (5.5, 3), (9, 3.25)])
        # a Stop inside the process is written for the command to read, with its status
        write(folder.generator, 'def generate(ctx):\n    ctx.sources.name("NotInTheLibrary")\n')
        done = subprocess.run([sys.executable, '-B', map_generator.__file__, '--workspace', str(ws.root), '--key', 'yard',
                               '--script', str(folder.generator), '--out', str(out)], env=ws.environment(), capture_output=True,
                              text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 1)
        self.assertEqual(map_runs.read_json(out / map_generator.OUTPUT)['stop']['code'], 'no-server')


class Generate(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, sf.Library())
        self.folder, self.base = sf.make_map(self.ws, store=self.stand.projects)
        self.store = self.stand.projects.store
        write(self.folder.generator, GENERATOR)

    def generate(self, **more):
        with self.stand.serving():
            return map_generator.generate(self.ws, 'yard', **more)

    def puts(self):
        return [p['expectedRevision'] for p in self.stand.projects.puts]

    def test_twice_the_same_layout_and_it_says_so(self):
        first = self.generate()
        self.assertEqual((first.outcome(), first.revision, first.data['saved'], first.data['sameAsLast']), ('ok', 2, 2, None))
        with self.stand.serving():
            code, second, _ = sf.run_main('generate', 'yard', '--workspace', self.ws.root)
        self.assertEqual(code, 0, second)
        self.assertEqual((second['revision'], second['data']['sameAsLast']), (3, True))
        self.assertEqual(second['data']['layout'], first.data['layout'])
        self.assertIn('the same layout as the last generation', second['summary'])
        self.assertEqual(self.puts(), [1, 2])
        # what each run keeps
        run = self.folder.run()
        self.assertEqual(run.name, second['run'])
        self.assertEqual(run.record['project']['revision'], 3)
        self.assertEqual(run.record['project']['sha256'], sf.sha256((self.ws.projects / 'Spine Yard.json').read_bytes()))
        self.assertEqual((run.record['seed'], run.record['layout'], run.record['sources']), (0, first.data['layout'], ['CrateA']))
        self.assertEqual(sorted(map_runs.read_json(run.path('tags.json')).values()), ['cover', 'crate', 'crate', 'crate', 'light'])
        self.assertEqual(len(map_runs.read_json(run.path('boxes.json'))), 4)     # (a light has no box)
        self.assertEqual(map_runs.read_json(run.path('intent.json')), dict(rooms=[dict(name='yard', tiles=[0, 0, 5, 5]),
                                                                                  dict(name='shed', tiles=[6, 6, 8, 8])]))
        self.assertIn('laid 3 crates', run.path('generator.log').read_text(encoding='utf-8'))
        self.assertEqual(run.project()['revision'], 3)
        self.assertEqual(self.folder.record()['generated'], dict(revision=3, run=run.name, layout=first.data['layout'], complete=True,
                                                                 sha256=run.record['project']['sha256']))
        saved = self.store.load(self.base['id'])
        self.assertEqual((len(saved['added']), len(saved['groups']), saved['created']), (5, 1, self.base['created']))

    def test_a_layout_named_by_an_earlier_version_is_compared_with_none(self):
        first = self.generate()
        self.assertEqual(first.data['layoutComparison'], dict(version=2, result='first', reason=None))
        record = self.folder.record()
        self.folder.write_record(generated=dict(record['generated'], layout='0' * 64))      # (as an earlier map maker named it)
        again = self.generate()
        self.assertEqual((again.data['sameAsLast'], again.data['layoutComparison']['result']), (None, 'unknown'))
        self.assertIn('earlier map maker', again.data['layoutComparison']['reason'])
        self.assertIn('layout-unknown', [f['code'] for f in again.findings])
        self.assertNotIn('the same layout', again.summary)
        third = self.generate()
        self.assertEqual((third.data['sameAsLast'], third.data['layoutComparison']['result']), (True, 'same'))
        self.assertEqual(third.data['layout'], first.data['layout'])

    def test_a_piece_from_another_map_than_the_one_preferred_is_said(self):
        write(self.folder.generator, 'def generate(ctx):\n    ctx.doc.at_tile(ctx.sources.name("CrateA", prefer="URB_Nowhere"), 1, 1)\n'
                                     '    ctx.doc.at_tile(ctx.sources.name("CrateA", prefer="URB_Spine"), 3, 1)\n')
        result = self.generate()
        notes = [f for f in result.findings if f['code'] == 'other-map']
        self.assertEqual([f['level'] for f in notes], ['note'])
        self.assertIn('CrateA: URB_Nowhere is not prepared here', notes[0]['message'])
        self.assertIn('so it is URB_Other\'s XComLevelActor_7', notes[0]['message'])
        self.assertIn('URB_Nowhere is not prepared here', self.folder.run().path('generator.log').read_text(encoding='utf-8'))

    def test_another_seed_another_layout(self):
        one = self.generate(seed=1)
        two = self.generate(seed=2)
        self.assertNotEqual(one.data['layout'], two.data['layout'])
        self.assertFalse(two.data['sameAsLast'])
        self.assertEqual(self.folder.record()['seed'], 2)
        again = self.generate()                 # the map's last seed
        self.assertEqual((again.data['layout'], again.data['sameAsLast']), (two.data['layout'], True))

    def test_a_project_changed_by_hand_is_kept_and_not_replaced(self):
        self.generate()
        changed = self.store.load(self.base['id'])
        changed['added'][0]['location'][0] += 0.5          # moved by hand, with Snap off
        by_hand = self.stand.client.save_project(self.base['id'], changed, 2)['revision']
        runs = sorted(p.name for p in self.folder.runs.iterdir())
        with self.assertRaises(Stop) as stop:
            self.generate()
        self.assertEqual((stop.exception.status, stop.exception.code), (CONFLICT, 'changed-by-hand'))
        self.assertIn('--into', stop.exception.next)
        kept = self.store.load(self.base['id'])
        self.assertEqual((kept['revision'], kept['added'][0]['location']), (by_hand, changed['added'][0]['location']))
        self.assertEqual(self.puts()[-1], 2)                # (the hand's save: nothing was sent after it)
        self.assertEqual(sorted(p.name for p in self.folder.runs.iterdir()), runs)      # no run begun

    def test_a_settings_save_is_no_change_by_hand(self):
        # what a settings command saved is a state of the workspace's own (map.json notes its file's hash) and is in the
        # base too: the next generation saves over it without calling it changed by hand, and keeps the setting
        sf.write_scene(self.ws.cache, dict(sf.scene_data(), backgroundSound=dict(cue='SoundSpine.SpineAmbienceCue', volume=None)))
        self.generate()

        def sound(*words):
            with self.stand.serving():
                return sf.run_main('settings', 'sound', 'yard', *words, '--workspace', self.ws.root)
        code, answer, _ = sound('Rooftop', 'wind')
        self.assertEqual((code, answer['data']['keptInBase']), (0, ['backgroundSound']), answer)
        again = self.generate()
        self.assertNotIn('changed-by-hand', [f['code'] for f in again.findings])
        self.assertEqual(self.store.load(self.base['id'])['backgroundSound'], dict(cue='SoundAmbience.RooftopWind01Cue'))
        # a change by hand before the setting is still a change by hand: the setting's save is not the workspace's own
        changed = self.store.load(self.base['id'])
        changed['added'][0]['location'][0] += 0.5
        self.stand.client.save_project(self.base['id'], changed, changed['revision'])
        code, answer, _ = sound('--none')
        self.assertEqual(code, 0, answer)
        self.assertIn('not-generated-state', [f['code'] for f in answer['findings']])
        with self.assertRaises(Stop) as stop:
            self.generate()
        self.assertEqual(stop.exception.code, 'changed-by-hand')

    def test_a_generator_that_fails_saves_nothing(self):
        write(self.folder.generator, 'def generate(ctx):\n    ctx.doc.at_tile("CrateA", 1, 1)\n'
                                     '    raise ValueError("the yard has no room for a crate")\n')
        with self.assertRaises(Stop) as stop:
            self.generate()
        self.assertEqual(stop.exception.status, FAILED)
        self.assertIn('ValueError: the yard has no room for a crate', stop.exception.message)
        self.assertIn('Traceback', stop.exception.message + self.folder.run().path('generator.log').read_text(encoding='utf-8'))
        self.assertEqual(self.puts(), [])
        self.assertEqual(self.store.load(self.base['id'])['revision'], 1)
        self.assertNotIn('generated', self.folder.record())

    def test_a_stop_inside_the_generator_keeps_its_status(self):
        write(self.folder.generator, 'from command_results import Stop\n\ndef generate(ctx):\n'
                                     '    raise Stop("unavailable", "the brief asks for a map not prepared", next="mapmaker prepare URB_Bar", '
                                     'code="not-prepared")\n')
        with self.stand.serving():
            code, answer, _ = sf.run_main('generate', 'yard', '--workspace', self.ws.root)
        self.assertEqual((code, answer['status'], answer['data']['code'], answer['next']), (4, UNAVAILABLE, 'not-prepared', 'mapmaker prepare URB_Bar'))
        self.assertEqual(self.puts(), [])

    def test_the_servers_refusal_is_said(self):
        write(self.folder.generator, 'def generate(ctx):\n    ctx.doc.set("landingZones", "everywhere")\n')
        with self.assertRaises(Stop) as stop:
            self.generate()
        self.assertEqual(stop.exception.status, FAILED)
        self.assertIn('the server refused the generated project: "landingZones" must be a list of records', stop.exception.message)
        self.assertEqual(self.store.load(self.base['id'])['revision'], 1)
        # a project saved meanwhile (by the page, while the generator ran) is a conflict: its save is refused by the
        # revision the file had when it was read
        write(self.folder.generator, GENERATOR)
        read = map_ownership.saved_file

        def read_then_saved_elsewhere(ws, project_id):
            current = read(ws, project_id)
            if current[0]['revision'] == 1:
                self.store.save(project_id, self.store.load(project_id), current[0]['revision'])
            return current
        with mock.patch.object(map_ownership, 'saved_file', read_then_saved_elsewhere), self.assertRaises(Stop) as stop:
            self.generate()
        self.assertEqual(stop.exception.status, CONFLICT)
        self.assertIn('saved elsewhere since (revision 2)', stop.exception.message)
        self.assertEqual(self.puts()[-1], 1)
        self.assertEqual(self.store.load(self.base['id'])['revision'], 2)

    def test_a_project_gone_from_the_server_is_a_conflict(self):
        self.store.root.joinpath('Spine Yard.json').unlink()
        with self.assertRaises(Stop) as stop:
            self.generate()
        self.assertEqual(stop.exception.status, CONFLICT)

    def test_pasted_prefabs_are_recorded_with_the_saved_project_after_them(self):
        write(self.folder.generator, GENERATOR + '    ctx.paste("Yard Shed", d.x(10), d.y(10), d.z(0), deg=90, tag="shed")\n')
        pasted = []

        def paste(page, map_id, project_id, pastes):
            # the page pastes and saves: a revision of its own, with the prefab's pieces in
            pasted.append((map_id, project_id, pastes))
            document = self.store.load(project_id)
            document['added'].append(dict(id='page-made', actor='TheWorld.PersistentLevel.XComLevelActor_31_copy90',
                                          **{'from': dict(package=sf.MAP, level='base', actor='TheWorld.PersistentLevel.XComLevelActor_31')},
                                          components=['TheWorld.PersistentLevel.XComLevelActor_31.StaticMeshComponent_0'],
                                          location=[0, 0, 0], rotation=[0, 0, 0], prefab=None, partner=None))
            saved = self.store.save(project_id, document, document['revision'])
            return [dict(prefab='Yard Shed', id='shed-id', pasted=1, of=1, buildings=0, groups=0, actors=['x'], offset=[0, 0],
                         target=pastes[0]['target'], deg=90, tag='shed', revision=saved['revision'])]

        @contextlib.contextmanager
        def page(client):
            yield 'a page'
        with mock.patch.object(page_runner, 'PageSession', page), mock.patch.object(page_steps, 'paste_prefabs', paste):
            result = self.generate()
        self.assertEqual(pasted[0][:2], (sf.MAP, self.base['id']))
        self.assertEqual(pasted[0][2], [dict(prefab='Yard Shed', target=[sf.ORIGIN[0] + 960, sf.ORIGIN[1] + 960, sf.ORIGIN[2]], deg=90,
                                             corner=True, tag='shed')])
        self.assertEqual((result.data['saved'], result.revision, result.data['added']), (2, 3, 6))
        run = self.folder.run()
        self.assertEqual((run.record['project']['revision'], run.record['pastes'][0]['prefab']), (3, 'Yard Shed'))
        self.assertEqual(self.folder.record()['generated']['revision'], 3)
        self.assertIn('1 prefab(s) pasted', result.summary)


class AnyProject(dict):
    """A stand-in editor's routes (mapmaking_fixtures.FakeEditor's) with every project's read and save served by the
    store, so a project whose id the command makes (a candidate's) is served as the editor serves any."""

    def __init__(self, routes, projects):
        super().__init__(routes)
        self.projects = projects

    def get(self, key, default=None):
        found = super().get(key)
        if found is None and key[1].startswith('/projects/') and key[1].endswith('/project.json'):
            self.projects.serve(key[1].split('/')[2])
            found = super().get(key)
        return default if found is None else found


class KeepsTheUsersWork(fx.Computer):
    """`mapmaker generate` on a map that is the user's (fetched, published, a transfer pending), whose records
    disagree, or whose saved project was changed by hand: refused before the script is loaded, every byte of the
    workspace's projects folder as it was; and generation into a candidate of its own beside it (KB-80)."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, sf.Library())
        self.stand.editor.routes = AnyProject(self.stand.editor.routes, self.stand.projects)
        self.stand.editor.routes[('POST', '/projects/output-names')] = self.names
        self.folder, self.base = sf.make_map(self.ws, store=self.stand.projects)
        self.store = self.stand.projects.store
        self.file = self.ws.projects / 'Spine Yard.json'
        # (a generator that says it ran: its module writes ran.txt beside it as it is loaded)
        write(self.folder.generator, GENERATOR + '\nfrom pathlib import Path as _Path\n'
                                                 '_Path(__file__).with_name("ran.txt").write_text("ran", encoding="utf-8")\n')
        self.ran = self.folder.folder / 'ran.txt'

    def names(self, body):
        """POST /projects/output-names as the editor answers for a new project: the names its name gives."""
        import outputnames
        ship = outputnames.convert(body['name'])[:outputnames.LIMIT]
        return dict(name=body['name'], fresh=True, output=dict(shipAs=ship, patch=outputnames.patch_name(ship)), reason=None, conflicts=[])

    def generate(self, *argv, key='yard'):
        with self.stand.serving():
            return sf.run_main('generate', key, *argv, '--workspace', self.ws.root)

    def generated_once(self):
        code, answer, _ = self.generate()
        self.assertEqual(code, 0, answer)
        self.ran.unlink()
        return answer

    def files(self):
        """Every file of the workspace's projects folder with its bytes (projects, pictures, drafts, revisions kept)."""
        return {str(p): p.read_bytes() for p in sorted(self.ws.projects.rglob('*')) if p.is_file()}

    def refused(self, code, *argv):
        """generate refused with the conflict `code`: the script never loaded, the projects folder unchanged."""
        before = self.files()
        exit_code, answer, _ = self.generate(*argv)
        self.assertEqual((exit_code, answer['status'], answer.get('data', {}).get('code')), (3, CONFLICT, code), answer)
        self.assertFalse(self.ran.exists(), 'the generator was loaded')
        self.assertEqual(self.files(), before)
        return answer

    def fetched(self, revision, dx=15.625):
        """What a fetch leaves after the user moved the generated light in their editor: the editor's save (at
        `revision`, the editor's own counter) as the baseline and put in place as the working copy, and map.json's
        record of the copy."""
        theirs = self.store.load(self.base['id'])
        light = next(a for a in theirs['added'] if (a.get('template') or {}).get('kind') == 'point')
        light['location'][0] += dx
        theirs.update(revision=revision, savedAt='2026-12-14T12:00:%02dZ' % revision)
        data = json.dumps(theirs, indent=1).encode('utf-8')
        self.folder.published.mkdir(exist_ok=True)
        (self.folder.published / 'baseline.json').write_bytes(data)
        map_runs.write_json(self.folder.published / 'record.json', dict(how='fetch', id=self.base['id'], revision=revision,
                                                                       sha256=sf.sha256(data)))
        self.file.write_bytes(data)
        self.folder.write_record(copy=dict(sha256=sf.sha256(data), base=revision), editor='http://127.0.0.1:8795', publishing=None)
        return theirs

    def test_a_fetched_copy_is_never_generated_over(self):
        # the review's case: the generated save and the editor's (the light moved by 15.625) both revision 2; then
        # another revision than the generation's
        self.generated_once()
        for revision in (2, 5):
            with self.subTest(revision=revision):
                self.fetched(revision)
                answer = self.refused('user-project')
                self.assertIn('working copy', answer['summary'])
                for words in ('mapmaker fetch --from-key yard --editor http://127.0.0.1:8795', 'mapmaker patch ... yard',
                              'mapmaker diff yard@baseline yard', 'mapmaker put yard --editor'):
                    self.assertIn(words, answer['next'])
                # nothing for put to send back: the working copy is still the editor's baseline, no move undone
                code, diff, _ = sf.run_main('diff', 'yard@baseline', 'yard', '--workspace', self.ws.root)
                self.assertEqual((code, diff['data']['diff']['changes']), (0, []), diff)

    def test_old_folders_a_partial_publish_and_a_pending_transfer_are_the_users(self):
        self.generated_once()
        record = self.folder.record()
        cases = {
            'a published folder alone': lambda: map_runs.write_json(self.folder.published / 'baseline.json', self.store.load(self.base['id'])),
            'a copy record alone': lambda: self.folder.write_record(copy=dict(sha256='0' * 64, base=2)),
            'a publish cut short': lambda: self.folder.write_record(publishing=dict(id=self.base['id'], editor='http://127.0.0.1:8795', at='t')),
            'a transfer pending': lambda: map_runs.write_json(self.folder.published / 'transfers' / 'pending.json', dict(operation='o', phase='sent')),
        }
        for name, make in cases.items():
            with self.subTest(name):
                shutil.rmtree(self.folder.published, True)
                map_runs.write_json(self.folder.record_file, record)
                make()
                answer = self.refused('user-project')
                self.assertEqual(answer['data']['owner']['kind'], 'user')

    def test_records_that_disagree_change_nothing(self):
        self.generated_once()
        record, base = self.folder.record(), self.folder.base()
        cases = {
            'no base': lambda: self.folder.base_file.unlink(),
            'the base of another project': lambda: map_runs.write_json(self.folder.base_file, dict(base, id=str(uuid.uuid4()))),
            'a base that can\'t be read': lambda: self.folder.base_file.write_text('{', encoding='utf-8'),
            'a record that can\'t be read': lambda: self.folder.record_file.write_text('{"id":', encoding='utf-8'),
        }
        for name, make in cases.items():
            with self.subTest(name):
                map_runs.write_json(self.folder.record_file, record)
                map_runs.write_json(self.folder.base_file, base)
                make()
                answer = self.refused('owner-unknown')
                self.assertIn('mapmaker runs yard', answer['next'])

    def test_interrupted_candidate_can_finish_without_a_second_save(self):
        from unittest import mock
        original = self.file.read_bytes()
        with mock.patch.object(map_runs.MapFolder, 'write_record', side_effect=OSError('disk full')):
            code, out, _ = self.generate('--into', 'spare')
        self.assertEqual(out['next'], 'mapmaker recover-candidate spare')
        code, out, _ = sf.run_main('recover-candidate', 'spare', '--workspace', self.ws.root)
        self.assertEqual(code, 0, out)
        self.assertEqual(map_runs.map_of(self.ws, 'spare').base()['revision'], 1)
        self.assertEqual(self.file.read_bytes(), original)
        self.assertEqual(sf.run_main('recover-candidate', 'spare', '--workspace', self.ws.root)[0], 3)

    def test_a_save_by_hand_is_kept_and_a_candidate_generated_beside_it(self):
        first = self.generated_once()
        generated = self.file.read_bytes()
        # a save in the workspace's page: another revision
        changed = self.store.load(self.base['id'])
        changed['added'][0]['location'][0] += 0.5
        self.stand.client.save_project(self.base['id'], changed, 2)
        answer = self.refused('changed-by-hand')
        self.assertIn('mapmaker generate yard --into', answer['next'])
        self.assertIn('mapmaker diff yard@run:%s yard' % first['run'], answer['next'])
        # the same counter, other bytes: a file put in place over the generation's
        written = json.loads(generated)
        written['added'][0]['location'][0] += 0.25
        self.file.write_bytes(json.dumps(written).encode('utf-8'))
        self.refused('changed-by-hand')
        # an unsaved draft of the workspace's page: kept, and generation waits for it
        self.file.write_bytes(generated)
        state = self.store.state(self.base['id'])
        state.mkdir(parents=True, exist_ok=True)
        map_runs.write_json(state / ('recovery-%s.json' % uuid.uuid4()), dict(savedAt='2026-12-14T12:00:00Z', baseRevision=2, document={}))
        self.refused('draft')
        for draft in state.glob('recovery-*.json'):
            draft.unlink()
        # into a candidate: a map of its own beside it (its key, its project, its map names), the original untouched
        self.file.write_bytes(json.dumps(written).encode('utf-8'))
        original = self.file.read_bytes()
        code, made, _ = self.generate('--into', 'yard-2')
        self.assertEqual(code, 0, made)
        self.assertTrue(self.ran.exists())
        self.assertEqual(self.file.read_bytes(), original)
        candidate = map_runs.map_of(self.ws, 'yard-2')
        record = candidate.record()
        self.assertNotEqual(record['id'], self.base['id'])
        self.assertEqual(record['candidateOf']['key'], 'yard')
        self.assertEqual(record['candidateOf']['id'], self.base['id'])
        self.assertNotEqual(record['output'], self.base['output'])
        self.assertEqual(made['data']['candidate']['id'], record['id'])
        self.assertEqual((made['data']['added'], made['data']['byTag']), (first['data']['added'], first['data']['byTag']))
        kept = {k: v for k, v in candidate.base().items() if k not in ('id', 'name', 'output', 'revision', 'savedAt', 'created')}
        self.assertEqual(kept, {k: v for k, v in self.base.items() if k not in ('id', 'name', 'output', 'revision', 'savedAt', 'created')})
        self.assertEqual(self.store.load(record['id'])['revision'], 2)
        self.assertIn('mapmaker diff yard yard-2', made['next'])
        # generated again by its own key, with maps/yard's generator; a key that is taken is a conflict
        self.ran.unlink()
        code, again, _ = self.generate(key='yard-2')
        self.assertEqual((code, again['data']['sameAsLast']), (0, True), again)
        code, taken, _ = self.generate('--into', 'yard-2')
        self.assertEqual((code, taken['data']['code']), (3, 'key-taken'), taken)

    def test_generation_goes_on_from_each_known_state(self):
        # the base; a generation (its hash in map.json, or, for an older record, in its run); a settings save
        self.generated_once()
        record = self.folder.record()
        self.assertEqual(record['generated']['sha256'], sf.sha256(self.file.read_bytes()))
        self.assertTrue(record['generated']['complete'])
        old = dict(record, generated={k: v for k, v in record['generated'].items() if k not in ('sha256', 'complete')})
        map_runs.write_json(self.folder.record_file, old)
        self.generated_once()
        # a settings save an older map maker noted: its revision and fields alone, the setting in the base
        before = self.store.load(self.base['id'])
        saved = self.stand.client.save_project(self.base['id'], {k: v for k, v in dict(before, sun=dict(time=19.5)).items()
                                                                  if k not in ('revision', 'savedAt')}, before['revision'])
        map_runs.write_json(self.folder.base_file, dict(self.folder.base(), sun=dict(time=19.5)))
        self.folder.write_record(settingsSaved=dict(revision=saved['revision'], fields=['sun']))
        answer = self.generated_once()
        self.assertEqual(self.store.load(self.base['id'])['sun'], dict(time=19.5))
        self.assertNotIn('changed-by-hand', [f['code'] for f in answer['findings']])

    def test_a_failed_paste_stays_incomplete_and_the_next_generation_goes_on(self):
        write(self.folder.generator, GENERATOR + '    ctx.paste("Yard Shed", d.x(10), d.y(10), d.z(0))\n')

        def paste(page, map_id, project_id, pastes):
            document = self.store.load(project_id)       # half pasted by the page, then the page fails
            document['added'].append(dict(id='page-made', actor='TheWorld.PersistentLevel.XComLevelActor_31_copy90',
                                          **{'from': dict(package=sf.MAP, level='base', actor='TheWorld.PersistentLevel.XComLevelActor_31')},
                                          components=['TheWorld.PersistentLevel.XComLevelActor_31.StaticMeshComponent_0'],
                                          location=[0, 0, 0], rotation=[0, 0, 0], prefab=None, partner=None))
            self.store.save(project_id, document, document['revision'])
            raise Stop(FAILED, 'the page stopped pasting')

        @contextlib.contextmanager
        def page(client):
            yield 'a page'
        with mock.patch.object(page_runner, 'PageSession', page), mock.patch.object(page_steps, 'paste_prefabs', paste):
            code, answer, _ = self.generate()
            self.assertEqual(code, 1, answer)
            generated = self.folder.record()['generated']
            self.assertEqual((generated['complete'], generated['layout'], generated['revision']), (False, None, 2))
            self.assertEqual(generated['sha256'], sf.sha256(self.file.read_bytes()))      # the state it left, its own
            code, again, _ = self.generate()
            self.assertEqual(code, 1, again)
            self.assertNotEqual(again.get('data', {}).get('code'), 'changed-by-hand')


class NeverRunElsewhere(fx.Computer):
    def test_a_generator_runs_only_by_generate(self):
        ws = self.workspace()
        stand = sf.Stand(self, ws, sf.Library())
        stand.editor.routes[('GET', '/prefabs.json')] = lambda body: dict(prefabs=[])
        folder, _ = sf.make_map(ws, store=stand.projects)
        marker = folder.folder / 'ran.txt'
        write(folder.generator, 'from pathlib import Path\nPath(__file__).with_name("ran.txt").write_text("ran", encoding="utf-8")\n\n'
                                'def generate(ctx):\n    pass\n')
        import importlib
        import mapmaker
        for name in mapmaker.FAMILIES:
            importlib.import_module(name)
        mapmaker.parser()
        with stand.serving():
            for argv in (('runs', 'yard'), ('sources', 'resolve', 'yard'), ('prefab', 'list'), ('scene', 'buildings', sf.MAP)):
                code, answer, _ = sf.run_main(*argv, '--workspace', ws.root)
                self.assertEqual(code, 0, (argv, answer))
        self.assertFalse(marker.exists())
        with stand.serving():
            map_generator.generate(ws, 'yard')
        self.assertTrue(marker.exists())


if __name__ == '__main__':
    unittest.main()
