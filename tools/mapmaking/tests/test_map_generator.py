"""A map's generator run (map_generator.py): the script loaded (and refused without a generate), run in a process of
its own that finds a helper module lying beside it, the layout's name that ignores ids, and `mapmaker generate` end to
end against a stand-in editor keeping the project in the workspace's own store: the same layout from the same base and
seed, another seed another layout, a project changed by hand kept before it is replaced, a generator that fails or
stops saving nothing, the server's refusal said, and a generator run by nothing but `generate`. No game install is
read."""
import contextlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import CONFLICT, FAILED, UNAVAILABLE, USAGE, Stop
import map_generator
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


class LayoutDigest(unittest.TestCase):
    def document(self, k=0, dx=0.0):
        added = [dict(id='id-%d-%d' % (k, n), actor='TheWorld.PersistentLevel.Crate_copy%d' % (10 * k + n), prefab='copy%d:Car' % k,
                      partner=None, recipe=dict(key='r%d' % k), **{'from': dict(package='URB_Spine', level='base', actor='Crate_1')},
                      components=['C'], location=[96.0 * n + (dx if n == 1 else 0), 10.0, 0.0], rotation=[0, 16384 * n, 0])
                 for n in range(3)]
        return dict(id='p', name='Yard', revision=4 + k, savedAt='t%d' % k, created='c', nextSerial=30 + k, view=dict(camera=[k, 0, 0]),
                    picture=dict(sha256=str(k) * 64), added=added,
                    groups=[dict(id='g-%d' % k, locked=True, breakTogether=True, members=[{'added': added[0]['actor']}, {'added': added[1]['actor']}])],
                    buildings=[dict(id='made-%d' % k, name='Shed', floors=[dict(boxes=[[0, 0, 0, 96, 96, 192]])]),
                               dict(id='map:XComBuildingVolume_3', name='Hall', floors=[])],
                    landingZones=[dict(id='a')])

    def test_the_same_layout_whatever_its_ids(self):
        self.assertEqual(map_generator.layout_digest(self.document(0)), map_generator.layout_digest(self.document(1)))

    def test_a_piece_moved_by_any_amount_is_another_layout(self):
        same = map_generator.layout_digest(self.document(0))
        for dx in (0.001, -0.5, 96):
            self.assertNotEqual(map_generator.layout_digest(self.document(0, dx=dx)), same, dx)
        moved = self.document(0)
        moved['buildings'][1]['id'] = 'map:XComBuildingVolume_4'      # a building of the map keeps its own id
        self.assertNotEqual(map_generator.layout_digest(moved), same)
        regrouped = self.document(0)
        regrouped['groups'][0]['members'].append({'added': regrouped['added'][2]['actor']})
        self.assertNotEqual(map_generator.layout_digest(regrouped), same)
        zones = self.document(0)
        zones['landingZones'] = []
        self.assertNotEqual(map_generator.layout_digest(zones), same)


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
        self.assertEqual(sorted(made), ['boxes', 'document', 'fallbacks', 'intent', 'pastes', 'sources', 'tags'])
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
        self.assertEqual(self.folder.record()['generated'], dict(revision=3, run=run.name, layout=first.data['layout']))
        saved = self.store.load(self.base['id'])
        self.assertEqual((len(saved['added']), len(saved['groups']), saved['created']), (5, 1, self.base['created']))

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

    def test_a_project_changed_by_hand_is_kept_before_it_is_replaced(self):
        first = self.generate()
        changed = self.store.load(self.base['id'])
        changed['added'][0]['location'][0] += 0.5          # moved by hand, with Snap off
        by_hand = self.stand.client.save_project(self.base['id'], changed, 2)['revision']
        again = self.generate()
        self.assertEqual([f['code'] for f in again.findings if f['level'] == 'warning'], ['changed-by-hand'])
        kept = map_runs.read_json(self.folder.run().path('before-by-hand.json'))
        self.assertEqual((kept['revision'], kept['added'][0]['location']), (by_hand, changed['added'][0]['location']))
        self.assertIn('before-by-hand.json', ' '.join(e['path'] for e in again.evidence))
        self.assertEqual(self.puts()[-1], by_hand)          # saved over the revision it found
        self.assertEqual(again.data['layout'], first.data['layout'])

    def test_a_settings_save_is_no_change_by_hand(self):
        # what a settings command saved is in the base too: the next generation replaces the save without calling it
        # changed by hand, and keeps the setting
        import map_settings
        self.generate()
        before = self.store.load(self.base['id'])
        after = dict(before, sun=dict(time=19.5))
        saved = self.stand.client.save_project(self.base['id'], {k: v for k, v in after.items() if k not in ('revision', 'savedAt', 'file')}, 2)
        after['revision'] = saved['revision']
        self.assertEqual(map_settings.keep_in_base(self.folder, before, after), ['sun'])
        again = self.generate()
        self.assertNotIn('changed-by-hand', [f['code'] for f in again.findings])
        self.assertEqual(self.store.load(self.base['id'])['sun'], dict(time=19.5))
        # a change by hand before the setting is still a change by hand
        changed = self.store.load(self.base['id'])
        changed['added'][0]['location'][0] += 0.5
        by_hand = self.stand.client.save_project(self.base['id'], changed, changed['revision'])['revision']
        changed['revision'] = by_hand
        later = dict(changed, sun=dict(time=7.5))
        later['revision'] = self.stand.client.save_project(self.base['id'], {k: v for k, v in later.items() if k != 'revision'}, by_hand)['revision']
        map_settings.keep_in_base(self.folder, changed, later)
        self.assertIn('changed-by-hand', [f['code'] for f in self.generate().findings])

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
        # a project saved meanwhile (by the page, while the generator ran) is a conflict: its save is refused
        write(self.folder.generator, GENERATOR)
        read = self.stand.client.project_or_none

        def read_then_saved_elsewhere(project_id):
            current = read(project_id)
            self.store.save(project_id, self.store.load(project_id), current['revision'])
            return current
        self.stand.client.project_or_none = read_then_saved_elsewhere
        with self.assertRaises(Stop) as stop:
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
