"""The saved project compiler exposes a separate coping through the installed agent command."""
import mapmaking_fixtures as fx
import spine_fixtures as sf
import game_scene
import map_runs


class CopingCommand(fx.Computer):
    def test_compile_warns_and_keeps_the_saved_cap(self):
        ws = self.workspace()
        stand = sf.Stand(self, ws, sf.Library())
        folder, base = sf.make_map(ws, store=stand.projects)
        path = game_scene.scene_of(ws, map_runs.read_json(folder.base_file)).path
        scene = map_runs.read_json(path)
        src = sf.placed('XComFracLevelActor_11', '10', 'XComFracLevelActor', [100, 2600, 0],
                        layer='base', sourcePackage=sf.MAP)
        scene['objects'].append(src)
        map_runs.write_json(path, dict(scene, lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[]))
        pieces = []
        for i, (z, height, half) in enumerate([(0, 72.25, 28), (72.25, 12, 33)], 1):
            wall = dict(free=1, x0=0, x1=328, y0=-half, y1=half, z0=0, z1=height, tall='repeat', openings=[], seed=i)
            pieces.append(dict(id='00000000-0000-4000-8000-%012d' % i, actor=src['actor'] + '_copy%d' % i,
                               components=[src['component']], location=[100.25, 2600.5, z], rotation=[0, 5943, 0],
                               generated=dict(kind='fracWall', version=5, wall=wall),
                               **{'from': dict(package=sf.MAP, level='base', actor=src['actor'])}))
        stand.projects.store.save(base['id'], dict(base, added=pieces), base['revision'])
        project = ws.projects / 'Spine Yard.json'
        before = project.read_bytes()
        with stand.serving():
            code, answer, _ = sf.run_main('compile', 'yard', '--workspace', ws.root)
        self.assertEqual(code, 0, answer)
        self.assertIn('wall-coping', [f['code'] for f in answer['findings'] if f['level'] == 'warning'], answer)
        self.assertEqual(project.read_bytes(), before)
