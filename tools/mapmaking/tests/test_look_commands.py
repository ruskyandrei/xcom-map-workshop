"""Saved looks through mapmaker (look_commands.py; the asset library plan, 12.4 and 22; stage M6), from a fresh
workspace with nothing else installed: an agent dresses a made wall of a fetched project, keeps its look (a preview
writing nothing first), reads it back in words, gives it to a new wall and to the first wall again in a change list
(each keeping its own size and gaps, a new wall becoming a copy of the base look's donor), exports it and imports it
into a second workspace; a generator's d.wall takes a saved look and says what does not fit; a piece that is no made
wall is refused with what to do. The user's own asset library is never read or written. No game install is read."""
import copy
from pathlib import Path
import unittest

import mapmaking_fixtures as fx     # (puts tools/ and the folders the modules use on the path)  # noqa: F401
import edit_fixtures as ef
import spine_fixtures as sf
import asset_store
import game_scene
import look_commands
import map_doc
import saved_looks

WALL = '00000000-0000-4000-8000-000000000004'           # the fetched project's made wall (edit_fixtures)
BRICK = 'Looks.Meshes.BrickWall256'
PLASTER = 'Looks.Meshes.PlasterWall'


class Agent(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws, library=ef.library())
        self.folder, self.saved = ef.fetched(self.ws, self.stand)
        self.id = self.saved['id']

    def mm(self, *argv, ws=None):
        with self.stand.serving():
            code, answer, err = sf.run_main(*argv, '--workspace', (ws or self.ws).root)
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err)
        return code, answer

    def apply(self, changes, operation):
        return self.mm('patch', 'apply', 'depot', ef.write_list(self.home, ef.change_list(self.ws, self.id, operation, changes)))

    def wall(self, wid=WALL):
        return next(r for r in ef.copy_now(self.ws, self.id)[0]['added'] if r['id'] == wid)

    def test_a_walls_look_kept_shown_given_passed_on_and_taken(self):
        import map_runs
        document = ef.copy_now(self.ws, self.id)[0]
        cap = dict(height=8.5, overhang=1.25, start=3)
        next(r for r in document['added'] if r['id'] == WALL)['generated']['wall']['cap'] = cap
        map_runs.write_json(ef.ws_file(self.ws, self.id), document)
        # a made wall dressed: face 2 another look's side, face 1's surface and its trims named
        code, answer = self.apply([dict(op='made', target='added:' + WALL, set=dict(sides={'B': {'look': {'mesh': PLASTER, 'measure': 1}, 'side': 'B'}})),
                                   dict(op='material', target='added:' + WALL, zone='A', material='Brick.Materials.Brick_Brown'),
                                   dict(op='material', target='added:' + WALL, zone='trim', material='Brick.Materials.Trim')], 'dress')
        self.assertEqual(code, 0, answer)
        store = asset_store.AssetStore(self.ws.settings()['assets'])
        # kept: a preview first, writing nothing
        code, answer = self.mm('asset', 'new', 'look', 'brick-look', '--from', 'depot', '--piece', 'added:' + WALL, '--name',
                               'Brick look', '--setting', 'Industrial', '--preview')
        self.assertEqual(code, 0, answer)
        self.assertIn('Nothing was written', answer['summary'])
        self.assertEqual(store.list('look'), [])
        code, answer = self.mm('asset', 'new', 'look', 'brick-look', '--from', 'depot', '--piece', 'added:' + WALL, '--name',
                               'Brick look', '--setting', 'Industrial')
        self.assertEqual((code, answer['revision']), (0, 1), answer)
        record = store.load('look', 'brick-look')
        dressed = self.wall()['generated']
        self.assertEqual(record['choices'], saved_looks.choices_of(dressed))
        self.assertNotIn('x1', record['choices'])
        self.assertEqual(dressed['wall']['cap'], cap)
        self.assertNotIn('cap', record['choices'])
        self.assertIn('d.wall(ctx.assets.look(\'brick-look\')', answer['next'])
        # shown in words
        code, answer = self.mm('asset', 'show', 'brick-look', '--type', 'look')
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['left'], sorted(saved_looks.LEFT))
        self.assertIn('cap', answer['data']['left'])
        self.assertIn('joined cap dimensions', answer['summary'])
        self.assertTrue(answer['data']['keeps'][0].startswith('Face 1: BrickWall256, side A; its surface Brick_Brown'), answer['data']['keeps'])
        self.assertIn('Not kept: its size, place, gaps and break pattern', answer['summary'])
        code, answer = self.mm('asset', 'check', 'brick-look', '--type', 'look')
        self.assertEqual(code, 0, answer)
        self.assertIn('its record reads', answer['summary'])
        code, answer = self.mm('asset', 'list', '--type', 'look')
        self.assertEqual([r['id'] for r in answer['data']['assets']], ['brick-look'])
        # given to a new wall of another look and to a short wall, in one list
        code, answer = self.apply([dict(op='wall', ref='new', look='Office Plaster', at=[0, 3200, -32], length=192),
                                   dict(op='apply-look', targets=['ref:new', 'added:' + WALL], look='brick-look')], 'give')
        self.assertEqual(code, 0, answer)
        document = ef.copy_now(self.ws, self.id)[0]
        new = next(r for r in document['added'] if r['id'] not in (self.saved_ids()) and r['generated'].get('kind') == 'fracWall')
        n = new['generated']['wall']
        self.assertEqual((n['x1'], n['look'], n['sides']), (192, {'mesh': BRICK, 'measure': 1}, dressed['wall']['sides']))
        self.assertEqual(new['generated']['wall']['materials'], dressed['wall']['materials'])
        self.assertNotIn('cap', n)
        self.assertTrue(new['from']['actor'].endswith('XComLevelActor_31'), new['from'])
        self.assertEqual(self.wall()['generated'], dressed)          # (the wall it came from: the same numbers)
        self.assertIn('now in the look brick-look (revision 1)', answer['summary'] + ' '.join(f['message'] for f in answer['findings']))
        # passed on: exported, then imported by a second workspace
        code, answer = self.mm('asset', 'export', 'brick-look', '--type', 'look')
        self.assertEqual(code, 0, answer)
        bundle = Path(answer['data']['file'])
        self.assertEqual([c['kind'] for c in answer['data']['manifest']['contents']], ['look'])
        other = self.workspace('second space')
        code, answer = self.mm('asset', 'import', bundle, ws=other)
        self.assertEqual(code, 0, answer)
        self.assertIn('look brick-look (add)', answer['summary'])
        self.assertEqual(answer['next'], 'mapmaker asset show brick-look --type look')
        theirs = asset_store.AssetStore(other.settings()['assets']).load('look', 'brick-look')
        self.assertEqual(theirs['choices'], record['choices'])
        # deleted here: the walls given it keep theirs
        code, answer = self.mm('asset', 'delete', 'brick-look', '--type', 'look')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.wall(new['id'])['generated']['wall']['sides'], dressed['wall']['sides'])

    def saved_ids(self):
        return {r['id'] for r in self.saved['added']}

    def test_a_look_kept_from_a_prefabs_wall(self):
        saved = ef.prefab(self.ws)
        wall = next(p for p in saved['pieces'] if (p.get('generated') or {}).get('kind') == 'fracWall')
        code, answer = self.mm('asset', 'new', 'look', 'dock-look', '--prefab', 'Loading Dock', '--piece',
                               wall['actor'].split('.')[-1], '--setting', 'Industrial')
        self.assertEqual((code, answer['revision']), (0, 1), answer)
        record = asset_store.AssetStore(self.ws.settings()['assets']).load('look', 'dock-look')
        self.assertEqual((record['choices'], record['setting']), (saved_looks.choices_of(wall['generated']), 'Industrial'))
        self.assertIn('the prefab Loading Dock', answer['summary'])

    def test_a_piece_that_is_no_made_wall_and_a_look_not_there_are_refused(self):
        code, answer = self.mm('asset', 'new', 'look', 'crate-look', '--from', 'depot', '--piece', 'added:00000000-0000-4000-8000-000000000001')
        self.assertEqual((code, answer['data']['code']), (2, 'look-piece'), answer)
        code, answer = self.mm('asset', 'new', 'look', 'x', '--piece', 'added:' + WALL)
        self.assertEqual((code, answer['data']['code']), (2, 'usage'), answer)
        code, answer = self.apply([dict(op='apply-look', targets=['added:' + WALL], look='nowhere')], 'missing')
        self.assertEqual((code, answer['data']['code']), (1, 'no-look'), answer)
        self.assertIn('the workspace has no look nowhere', answer['summary'])


class Generator(unittest.TestCase):
    """A generator's d.wall given a saved look (ctx.assets.look): its numbers the wall's, the look's the rest; a face it
    is too thin for said in doc.notes and given as near as it can be."""

    def setUp(self):
        import shutil
        import tempfile
        self.root = Path(tempfile.mkdtemp(prefix='look-generator-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.store = asset_store.AssetStore(self.root / 'assets')
        sources = sf.kept_sources()
        kept = sources.kept['sources']
        base = kept['look:wall:Warehouse Brick']
        for mesh in ('URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED',):
            kept['look:wall:%s' % mesh] = dict(base, name='look:wall:%s' % mesh, mesh=mesh)
        self.doc = map_doc.Doc(dict(sf.project_document('6c0a3f52-91d2-4b8e-9d55-2f3c1e7a0b11'), revision=3),
                               game_scene.Scene(sf.scene_data()), sources)

    def test_d_wall_keeps_only_its_own_cap_when_using_an_older_saved_look(self):
        choices = dict(look=dict(mesh=saved_looks.DEFAULT_MESH, measure=1), cap=dict(height=12, overhang=5, end=6))
        self.store.save('look', 'masonry', dict(name='Masonry', tags=[], origin=dict(how='made'), licence=None,
                                               credits=None, piece='wall', choices=choices), expected=0)
        look = look_commands.saved(self.store, 'masonry')
        self.doc.wall(look, 0, 0, 0, 0, 288)
        self.assertNotIn('cap', self.doc.added[-1]['generated']['wall'])
        own = dict(height=8.5, overhang=1.25, start=3)
        self.doc.wall(look, 0, 400, 0, 0, 288, cap=own)
        self.assertEqual(self.doc.added[-1]['generated']['wall']['cap'], own)

    def test_d_wall_takes_a_saved_look(self):
        thin = 'URB_TireMerchant_FRAC.Meshes.TireMerchantWallC_FRACTURED'
        choices = dict(look=dict(mesh='URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', measure=1),
                       sides={'A': {'surface': {'material': {'game': 'URB_Bar.Materials.Bar_Tile'}}},
                              'B': {'base': {'look': {'mesh': thin, 'measure': 1}, 'side': 'A'},
                                    'surface': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}}})
        self.store.save('look', 'tiled', dict(name='Tiled', tags=[], origin=dict(how='made'), licence=None, credits=None,
                                              piece='wall', choices=choices), expected=0)
        look = look_commands.saved(self.store, 'tiled')
        actor = self.doc.wall(look, 0, 0, 0, 90, 288, openings=[dict(x0=96, x1=192, z0=0, z1=200)], tag='hall wall')
        record = next(r for r in self.doc.added if r['actor'] == actor)
        n = record['generated']['wall']
        self.assertEqual((n['x1'], n['z1'], n['openings'], n['look']), (288, 256, [dict(x0=96, x1=192, z0=0, z1=200)], choices['look']))
        self.assertEqual(n['sides']['A'], choices['sides']['A'])
        # (face 2 another look's side the 16-thick wall is too thin for: its own side, its zones kept, and said)
        self.assertEqual(n['sides']['B'], {'surface': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}})
        self.assertEqual([c for c, _ in self.doc.notes], ['look-face-thin'])
        self.assertTrue(self.doc.notes[0][1].startswith('hall wall: the look tiled: face 2 shows side A'), self.doc.notes)
        # (sides given beside it go over the look's)
        self.doc.wall(look, 0, 400, 0, 0, 192, sides={'A': 'B'})
        self.assertEqual(self.doc.added[-1]['generated']['wall']['sides'], {'A': 'B'})
        with self.assertRaises(ValueError) as caught:
            look_commands.saved(self.store, 'other')
        self.assertIn('its looks: tiled', str(caught.exception))


class ChildProcess(fx.Computer):
    """The generator as mapmaker generate runs it, in a process of its own: ctx.assets.look reads the workspace's
    store, and what did not fit comes back in its output's notes."""

    def test_a_generator_gives_a_saved_look_in_its_own_process(self):
        import subprocess
        import sys
        import map_generator
        import map_runs
        ws = self.workspace()
        folder, _ = sf.make_map(ws)
        kept = sf.kept_sources().kept
        base = kept['sources']['look:wall:Warehouse Brick']
        bar = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
        kept['sources']['look:wall:%s' % bar] = dict(base, name='look:wall:%s' % bar, mesh=bar)
        map_runs.write_json(folder.sources_file, kept)
        thin = 'URB_TireMerchant_FRAC.Meshes.TireMerchantWallC_FRACTURED'
        choices = dict(look=dict(mesh=bar, measure=1), sides={'A': {'surface': {'material': {'game': 'URB_Bar.Materials.Bar_Tile'}}},
                                                               'B': {'look': {'mesh': thin, 'measure': 1}, 'side': 'A'}})
        asset_store.AssetStore(ws.settings()['assets']).save('look', 'tiled', dict(
            name='Tiled', tags=[], origin=dict(how='made'), licence=None, credits=None, piece='wall', choices=choices), expected=0)
        script = folder.generator
        script.write_text('def generate(ctx):\n    d = ctx.doc\n'
                          '    d.wall(ctx.assets.look("tiled"), d.x(2), d.y(2), d.z(0), 0, 288, tag="hall wall")\n',
                          encoding='utf-8', newline='\n')
        out = ws.root / 'out'
        done = subprocess.run([sys.executable, '-B', map_generator.__file__, '--workspace', str(ws.root), '--key', 'yard',
                               '--script', str(script), '--seed', '3', '--out', str(out)], env=ws.environment(),
                              capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        made = map_runs.read_json(out / map_generator.OUTPUT)
        wall, = [r for r in made['document']['added'] if (r.get('generated') or {}).get('kind') == 'fracWall']
        self.assertEqual((wall['generated']['wall']['x1'], wall['generated']['wall']['sides']['A']), (288, choices['sides']['A']))
        self.assertEqual([c for c, _ in made['notes']], ['look-face-thin'])


if __name__ == '__main__':
    unittest.main()
