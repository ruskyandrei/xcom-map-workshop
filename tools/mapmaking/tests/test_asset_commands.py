"""The workspace's own assets through mapmaker (asset_commands.py; the asset library plan, 22.1 and 22.2): an agent
imports a self-contained .glb into a fresh workspace with nothing else installed, the workspace keeping its own copy
when the file goes, sees its size in tiles and storeys, its slots, limits, revision and digests, checks it, finds the
cache made again when it is deleted, and is refused a malformed or over-limit file with nothing written. The user's
own asset library is never read or written. Every model is made by the test."""
import io
import json
from pathlib import Path
import shutil
import sys
import unittest

import mapmaking_fixtures as fx
from mapmaking_fixtures import Glb, box_model
import mapmaker


def main_json(*argv):
    out, real = io.StringIO(), sys.stdout
    sys.stdout = out
    try:
        code = mapmaker.main([str(a) for a in argv] + ['--json'])
    finally:
        sys.stdout = real
    return code, json.loads(out.getvalue())


def main_text(*argv):
    out, real = io.StringIO(), sys.stdout
    sys.stdout = out
    try:
        code = mapmaker.main([str(a) for a in argv])
    finally:
        sys.stdout = real
    return code, out.getvalue()


class Assets(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.file = self.home / 'downloads' / 'Market Stall.glb'
        self.file.parent.mkdir()
        self.file.write_bytes(box_model())          # 2 m wide, 1 m high, 4 m deep
        self.user_assets = self.user / 'assets'     # (the user's own library: never touched)

    def asset(self, *argv):
        return main_json('asset', *argv, '--workspace', self.ws.root)

    def test_an_agent_imports_shows_and_checks_a_model(self):
        code, answer = self.asset('import', self.file, '--preview')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertEqual(answer['data']['id'], 'market-stall')
        self.assertFalse((self.ws.assets / 'models').exists())
        code, answer = self.asset('import', self.file, '--tag', 'market', '--licence', 'CC0')
        self.assertEqual((code, answer['revision'], answer['data']['id']), (0, 1, 'market-stall'), answer)
        self.assertTrue((self.ws.assets / 'models' / 'market-stall' / 'model.glb').is_file())
        code, answer = self.asset('import', self.file, '--id', 'market-stall')     # (an id that is taken)
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'taken'), answer)
        self.file.unlink()                          # the workspace keeps its own copy
        code, answer = self.asset('show', 'market-stall')
        self.assertEqual(code, 0, answer)
        data = answer['data']
        self.assertEqual((data['facts']['tiles'], data['facts']['storeys'], data['facts']['levels']), ([1.33, 2.67], 0.33, 1.0))
        self.assertEqual(data['slots'], [dict(name='Baked', source=0)])
        # (each slot's binding and what its conversion changes: this one glows, and says what that does to its colour)
        row, = data['materials']
        self.assertEqual((row['name'], row['source'], row['glow'], row['alpha']), ('Baked', 0, 1.0, 'OPAQUE'))
        self.assertIn('slot-glow', [n['code'] for n in row['notes']])
        self.assertIn('slot-glow', [f['code'] for f in answer['findings']])
        self.assertEqual(data['limits']['triangles'], dict(found=12, limit=250_000, within=True))
        self.assertEqual(len(data['digest']), 64)
        self.assertEqual(list(data['files']), ['model.glb'])
        self.assertEqual((data['revision'], data['licence'], data['tags']), (1, 'CC0', ['market']))
        self.assertEqual((data['collision']['mode'], data['collision']['cell'], data['collision']['pieces']), ('boxes', 24, 1))
        self.assertEqual(data['tiles']['counts']['filled'], 6)      # (128 by 256 on a tile corner: two by three tiles, ...)
        code, answer = self.asset('check', 'market-stall')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        # (... its +X side 32 units into its tile: the tiles beyond get no cover from it, F-318)
        gap = [f for f in answer['findings'] if f['code'] == 'cover-gap']
        self.assertEqual([f['level'] for f in gap], ['warning'])
        self.assertEqual({w for g in answer['data']['tiles']['gaps'] for w in g['ways']}, {'-X'})
        code, answer = self.asset('list', 'market')
        self.assertEqual([r['id'] for r in answer['data']['assets']], ['market-stall'])
        self.assertEqual(self.asset('list', 'nothing-like-it')[1]['data']['assets'], [])
        self.assertFalse(self.user_assets.exists())

    def test_a_gltf_comes_in_with_its_files_by_itself_its_folder_or_the_files_given(self):
        from shared_fixtures import to_gltf
        folder = self.home / 'downloads' / 'stall'
        folder.mkdir()
        text, files = to_gltf(box_model())
        (folder / 'Stall.gltf').write_bytes(text)
        for name, data in files.items():
            (folder / name).write_bytes(data)
        (folder / 'readme.txt').write_text('not part of it', encoding='utf-8', newline='\n')
        code, answer = self.asset('import', folder / 'Stall.gltf', '--preview')
        self.assertEqual((code, answer['status'], answer['data']['facts']['triangles']), (0, 'ok', 12), answer)
        self.assertIn('bundle-unused', [f['code'] for f in answer['findings']])
        code, answer = self.asset('import', folder, '--id', 'stall-a')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        record = json.loads((self.ws.assets / 'models' / 'stall-a' / 'asset.json').read_text(encoding='utf-8'))
        self.assertIn('source/scene.gltf', record['files'])
        self.assertTrue((self.ws.assets / 'models' / 'stall-a' / 'source' / 'buffer-0.bin').is_file())
        given = [folder / 'Stall.gltf'] + [folder / n for n in files]
        code, answer = self.asset('import', *given, '--id', 'stall-b')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertNotIn('bundle-unused', [f['code'] for f in answer['findings']])
        code, answer = self.asset('import', folder / 'Stall.gltf', folder / 'model.bin', '--id', 'stall-c')
        self.assertEqual((code, answer['status'], answer['data']['code']), (1, 'failed', 'bundle-missing'), answer)
        self.assertFalse((self.ws.assets / 'models' / 'stall-c').exists())
        self.assertEqual(self.asset('check', 'stall-a')[1]['status'], 'ok')

    def test_an_agent_sets_what_a_model_is_built_as_and_nothing_else_changes(self):
        self.asset('import', self.file)
        code, answer = self.asset('set', 'market-stall', '--collision', 'boxes', '--cell', '48', '--preview')
        self.assertEqual((code, answer['revision'], answer['data']['changes']), (0, 1, ['collision cell 24, mode boxes -> '
                                                                                      'cell 48, mode boxes']), answer)
        code, answer = self.asset('set', 'market-stall', '--cell', '12', '--density', '0.4', '--charts', 'split',
                                  '--glow', 'Baked=2.5')
        self.assertEqual((code, answer['status'], answer['revision']), (0, 'ok', 2), answer)
        record = json.loads((self.ws.assets / 'models' / 'market-stall' / 'asset.json').read_text(encoding='utf-8'))
        self.assertEqual((record['collision'], record['light'], record['slots'][0]['glow']),
                         (dict(mode='boxes', cell=12), dict(density=0.4, charts='split'), 2.5))
        self.assertEqual(answer['data']['collision']['cell'], 12)
        self.assertIn('tiles', answer['data'])
        code, answer = self.asset('set', 'market-stall', '--reset-slot', '1', '--charts', 'auto', '--collision', 'hulls')
        record = json.loads((self.ws.assets / 'models' / 'market-stall' / 'asset.json').read_text(encoding='utf-8'))
        self.assertEqual((record['slots'], record['light'], record['collision']),
                         ([dict(name='Baked', source=0)], dict(density=0.4), dict(mode='hulls')))
        code, answer = self.asset('set', 'market-stall', '--collision', 'hulls')
        self.assertEqual((code, answer['revision'], answer['data']['changes']), (0, 3, []))
        for argv, status in ((('--glow', 'Glass=2'), 'usage'), (('--glow', '2'), 'usage'), (('--cell', '24'), 'usage'),
                             (('--detail', 'finest'), 'usage'), (('--detail', '1'), 'failed'), (('--density', '9'), 'failed')):
            with self.subTest(argv):
                code, answer = self.asset('set', 'market-stall', *argv)
                self.assertEqual(answer['status'], status, answer)
        self.assertEqual(json.loads((self.ws.assets / 'models' / 'market-stall' / 'asset.json').read_text(
            encoding='utf-8'))['revision'], 3)

    def test_an_agent_reads_each_slots_kind_and_base_and_sets_its_backs_and_base(self):
        """Stage L1d: show gives each slot's kind as its file reads it and as it is built, its base, route and backs, and
        the bases that serve it. Check warns of the fixed opacity of glass. Set gives a double-sided slot backs and
        a slot another base, and takes them back."""
        from shared_fixtures import bases_model
        self.file.write_bytes(bases_model())
        self.asset('import', self.file, '--id', 'bases')
        code, answer = self.asset('show', 'bases')
        self.assertEqual(code, 0, answer)
        rows = {r['name']: r for r in answer['data']['materials']}
        self.assertEqual((rows['Fence']['alpha'], rows['Fence']['built'], rows['Fence']['base'], rows['Fence']['cutoff']),
                         ('MASK', 'MASK', 'PROP_DifOpc_Nrm', 0.5))
        self.assertEqual(rows['Fence']['bases'], ['PROP_DifOpc_Nrm', 'PROP_Objects'])
        self.assertEqual((rows['Pane']['alpha'], rows['Pane']['built'], rows['Pane']['base']), ('BLEND', 'BLEND', 'PROP_Glass'))
        said = [f['message'] for f in answer['findings'] if f['code'] == 'slot']
        self.assertTrue(any('"Pane": read see-through, built see-through on PROP_Glass' in m for m in said), said)
        self.assertTrue(any('"Sheet"' in m and 'backs off' in m for m in said), said)
        code, answer = self.asset('check', 'bases')
        warned = [f['message'] for f in answer['findings'] if f['level'] == 'warning' and f['code'] == 'slot-glass']
        self.assertFalse(any('"Fence"' in m for m in warned), warned)
        self.assertTrue(any('"Pane"' in m and 'PROP_Glass' in m and 'opacity at 0.1' in m for m in warned), warned)
        self.assertNotIn('slot-opaque', [f['code'] for f in answer['findings']])
        code, answer = self.asset('set', 'bases', '--backs', 'Sheet=on', '--base', 'Lamp=PROP_DifEms_Nrm')
        self.assertEqual((code, answer['status'], answer['revision']), (0, 'ok', 2), answer)
        self.assertEqual(answer['data']['changes'], ['slot "Sheet" backs off -> on', 'slot "Lamp" base default -> '
                                                                                     'PROP_DifEms_Nrm'])
        record = json.loads((self.ws.assets / 'models' / 'bases' / 'asset.json').read_text(encoding='utf-8'))
        self.assertEqual((record['slots'][3].get('backs'), record['slots'][4].get('base')), (True, 'PROP_DifEms_Nrm'))
        warned = {f['code'] for f in answer['findings'] if f['level'] == 'warning'}
        self.assertFalse({'slot-backs-unavailable', 'slot-base-unavailable'} & warned, warned)
        code, answer = self.asset('show', 'bases')
        rows = {r['name']: r for r in answer['data']['materials']}
        self.assertEqual((rows['Sheet']['backs'], rows['Lamp']['base']), (True, 'PROP_DifEms_Nrm'))
        code, answer = self.asset('set', 'bases', '--backs', 'Sheet=off', '--base', 'Lamp=default')
        record = json.loads((self.ws.assets / 'models' / 'bases' / 'asset.json').read_text(encoding='utf-8'))
        self.assertEqual(record['slots'], [dict(name=n, source=k) for k, n in enumerate(
            ('Solid', 'Fence', 'Pane', 'Sheet', 'Lamp'))])
        for argv in (('--backs', 'Sheet=yes'), ('--base', 'Lamp=BLDG_Enterable'), ('--base', 'Nope=PROP_Glass')):
            with self.subTest(argv):
                self.assertEqual(self.asset('set', 'bases', *argv)[1]['status'], 'usage')

    def test_naming_the_glass_base_warns_about_the_approximation_and_preserves_the_source(self):
        from shared_fixtures import bases_model
        self.file.write_bytes(bases_model())
        self.asset('import', self.file, '--id', 'bases')
        command = ('set', 'bases', '--base', 'Pane=PROP_Glass')
        code, answer = self.asset(*command)
        self.assertEqual(code, 0, answer)
        pane = next(m for m in answer['data']['materials'] if m['name'] == 'Pane')
        self.assertEqual((pane['built'], pane['base']), ('BLEND', 'PROP_Glass'))
        self.assertTrue(any(f['code'] == 'slot-glass' and 'opacity at 0.1' in f['message'] for f in answer['findings']))
        self.assertEqual((self.ws.assets / 'models' / 'bases' / 'model.glb').read_bytes(), self.file.read_bytes())
        _, again = self.asset(*command)
        self.assertEqual(again['revision'], answer['revision'])
        self.assertIn('already has these settings', again['summary'])

    def test_a_picture_material_replaces_the_glass_until_the_file_is_selected_again(self):
        from shared_fixtures import bases_model, png_bytes
        self.file.write_bytes(bases_model())
        self.asset('import', self.file, '--id', 'bases')
        colour = self.file.with_suffix('.png')
        colour.write_bytes(png_bytes((150, 120, 75)))
        code, made = self.asset('new', 'material', 'paint', '--colour', colour)
        self.assertEqual(code, 0, made)
        for binding, expected in [('paint', 'OPAQUE'), ('file', 'BLEND')]:
            for command in [('set', 'bases', '--material', 'Pane=' + binding), ('show', 'bases'), ('check', 'bases')]:
                code, answer = self.asset(*command)
                self.assertEqual(code, 0, answer)
                pane = next(m for m in answer['data']['materials'] if m['name'] == 'Pane')
                self.assertEqual(pane['built'], expected)
                self.assertEqual('slot-glass' in [n['code'] for n in pane['notes']], binding == 'file')

    def test_the_cache_is_made_again_when_deleted(self):
        self.asset('import', self.file)
        cache = self.ws.settings()['cache']
        notes = lambda answer: [f['message'] for f in answer['findings'] if f['code'] == 'cache']
        self.assertIn('made', notes(self.asset('show', 'market-stall')[1])[0])
        self.assertIn('read from the cache', notes(self.asset('show', 'market-stall')[1])[0])
        shutil.rmtree(Path(cache) / 'assets')
        code, answer = self.asset('check', 'market-stall')
        self.assertEqual(code, 0, answer)
        self.assertIn('made again', notes(answer)[0])

    def test_a_bad_file_is_refused_with_nothing_written(self):
        g = Glb()
        positions = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
        mesh = g.mesh(positions, extra=dict(targets=[{'POSITION': g.accessor(positions)}]))
        g.scene([g.node(mesh, name='Door')])
        self.file.write_bytes(g.data())
        code, answer = self.asset('import', self.file)
        self.assertEqual((code, answer['status'], answer['data']['code']), (1, 'failed', 'morph'), answer)
        self.assertIn('"Door"', answer['data']['where'])
        self.assertIn('does not play. Apply the shape keys', answer['summary'])          # (what is wrong, then what to do)
        self.assertFalse((self.ws.assets / 'models').exists())
        code, answer = self.asset('import', self.home / 'no such file.glb')
        self.assertEqual((code, answer['status']), (4, 'unavailable'))

    def test_a_damaged_asset_is_said(self):
        self.asset('import', self.file)
        path = self.ws.assets / 'models' / 'market-stall' / 'model.glb'
        path.write_bytes(path.read_bytes()[:-1] + b'!')
        code, answer = self.asset('check', 'market-stall')
        self.assertEqual((code, answer['status'], answer['data']['code']), (3, 'conflict', 'damaged'), answer)
        code, answer = self.asset('show', 'nothing-here')
        self.assertEqual((code, answer['status']), (4, 'unavailable'))

    def test_every_command_has_its_help(self):
        for name in ('list', 'show', 'import', 'set', 'check'):
            with self.subTest(name):
                with self.assertRaises(SystemExit) as stopped:
                    main_text('asset', name, '--help')
                self.assertEqual(stopped.exception.code, 0)
        self.assertIn('asset_commands', mapmaker.FAMILIES)


if __name__ == '__main__':
    unittest.main()
