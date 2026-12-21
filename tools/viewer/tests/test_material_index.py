"""The game's materials by name (material_index.py, material_scan.py, material_rows.py; the asset library plan 4.1,
4.3, stage M1): cold, warm, cancelled and changed-install scans, a holder gone, a texture cache changed under an
unchanged map, an imported map's material beside a game one of the same path, a few paths resolved on a cold cache,
the search, the textures made on request, the server's runner and routes, Cache everything's part, the format's
version (material_fingerprints.json) and the support table's game runs. On scratch installs of made-up maps
(viewer_fixtures.material_map); one test reads the configured install and skips without it.

  python -B tools/viewer/tests/test_material_index.py --write     write the fingerprints again (after raising the version)
"""
from argparse import Namespace
import contextlib
from functools import partial
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import material_index as mi  # noqa: E402
import material_rows  # noqa: E402
import material_scan  # noqa: E402
from projects import ProjectError  # noqa: E402
import settings  # noqa: E402
from viewer_fixtures import material_map, material_schema  # noqa: E402

FINGERPRINTS = HERE / 'material_fingerprints.json'
SUPPORT = HERE.parents[2] / 'research' / 'evidence' / 'asset-library-support.md'


class Shaders:
    """The install's shader cache stood in for: every material draws with map 7 and these factories."""
    factories = {'FLocalVertexFactory': 3, 'FGPUSkinVertexFactory': 3}

    def __init__(self, game, keep=None):
        pass

    def __call__(self, materials, path):
        return dict(match='exact', map=7, factories=dict(self.factories))


class Install(unittest.TestCase):
    """A scratch install (<root>/game) of made-up maps, a scratch cache and a library of imported maps; the donor
    lists and the script packages' schema stood in for."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game, self.cache, self.imported = self.root / 'game', self.root / 'cache', self.root / 'Imported maps'
        self.cooked = settings.game_cooked(self.game)
        self.cooked.mkdir(parents=True)
        self.lent = []
        self.put('URB_A')
        self.put('URB_B')
        patches = [mock.patch.object(mi, 'donors', self.donors),
                   mock.patch.object(mi, 'imported_donors', lambda imported: [
                       (n, self.imported / n / (n + '.upk'), 64) for n in self.lent]),
                   mock.patch.object(material_scan, '_schema', lambda folder: material_schema())]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def donors(self, game, imported=None):
        names = sorted(f.stem for f in self.cooked.glob('*.upk'))
        return [(n, 'base', self.cooked / (n + '.upk')) for n in names] + \
               [(n, 'base', self.imported / n / (n + '.upk')) for n in self.lent]

    def put(self, name, imported=False, **made):
        """A made-up map (material_map(**made)) written as `name`, its time a minute on from the last one's (a scan
        judges a map unchanged by its size and time, as the library's does)."""
        folder = self.imported / name if imported else self.cooked
        folder.mkdir(parents=True, exist_ok=True)
        data, tfc = material_map(**made)
        (folder / (name + '.upk')).write_bytes(data)
        self.clock = getattr(self, 'clock', time.time() - 86400) + 60
        os.utime(folder / (name + '.upk'), (self.clock, self.clock))
        if tfc:
            (folder / 'Textures.tfc').write_bytes(tfc)
        if imported and name not in self.lent:
            self.lent.append(name)

    def scan(self, **options):
        return mi.scan(self.game, self.cache, jobs=1, imported=self.imported, pool=False, wait=5, **options)

    def entries(self):
        return {e['path']: e for e in mi.load_index(self.cache)['materials']}


class Scans(Install):
    def test_a_cold_scan_reads_every_map_and_publishes_the_index(self):
        seen = []
        result = self.scan(progress=lambda done, total, name: seen.append((done, total)))
        self.assertEqual((result['state'], result['read'], result['kept'], result['failed']), ('done', 2, 0, []))
        self.assertEqual(seen, [(0, 2), (1, 2), (2, 2), (2, 2)])     # (the last: merging)
        self.assertEqual(sorted(f.name.split('-')[0] for f in mi.packages_folder(self.cache).glob('*.json')), ['URB_A', 'URB_B'])
        index = mi.load_index(self.cache)
        self.assertEqual((index['version'], index['counts']['game'], index['counts']['roots'], index['counts']['instances']),
                         (mi.MATERIAL_INDEX_VERSION, 2, 1, 1))
        wall = self.entries()['Kit.Wall']
        self.assertEqual([h['package'] for h in wall['holders']], ['URB_A', 'URB_B'])
        self.assertEqual((wall['root'], wall['chain'], wall['rootHeld'], wall['permutation']),
                         ('Kit.Master', ['Kit.Wall', 'Kit.Master'], True, 'none'))
        self.assertEqual(wall['parameters'], dict(textures={'Diffuse': 'Kit.Wall_DIF'}, scalars={'Tile': 2.0}, vectors={}))
        self.assertEqual((wall['dependencies']['objects'], wall['dependencies']['textures'], wall['dependencies']['cached']),
                         (4, 1, ['Textures']))
        # A2: a 96-unit square whose coordinates run 0 to 2 repeats every 48 units, and tiles
        self.assertEqual((wall['repeat']['u'], wall['repeat']['v'], wall['tiling']['kind']), (48.0, 48.0, 'tiles'))
        self.assertEqual((wall['uses']['plain'], wall['uses']['meshes']), (2, [dict(mesh='Kit.Quad', kind='plain', count=2)]))
        # no shader cache in this install: which shaders draw it is not known, which is not "incompatible"
        self.assertEqual({k: v['status'] for k, v in wall['support'].items()}, dict(plain='unknown', fracturing='unknown'))
        self.assertEqual(wall['shader'], dict(match='unknown', map=None, factories={}))
        # its colour texture, by the digest its export is kept under; nothing exported yet
        self.assertEqual(wall['swatch'], wall['textures'][0]['digest'])
        self.assertEqual(index['textures'][wall['swatch']]['path'], 'Kit.Wall_DIF')
        self.assertFalse(mi.textures_folder(self.cache).exists())
        self.assertEqual(mi.load_state(self.cache)['state'], 'done')
        self.assertIsNone(mi.stale(index, self.game, self.imported))

    def test_the_shader_cache_decides_support(self):
        with mock.patch.object(mi, 'Shaders', Shaders):
            self.scan()
        wall = self.entries()['Kit.Wall']
        self.assertEqual({k: v['status'] for k, v in wall['support'].items()}, dict(plain='measured', fracturing='untested'))
        self.assertEqual(wall['support']['plain']['reason'], "its shaders are in the install and the game's maps draw it "
                                                             "on 2 plain sections")
        # a material whose compiled shaders have no FLocalVertexFactory: confirmed incompatible, with its reason
        Shaders.factories = {'FGPUSkinVertexFactory': 3}
        self.addCleanup(setattr, Shaders, 'factories', {'FLocalVertexFactory': 3, 'FGPUSkinVertexFactory': 3})
        with mock.patch.object(mi, 'Shaders', Shaders):
            self.assertEqual(self.scan()['read'], 0)        # (the records are kept: a merge alone)
        self.assertEqual(self.entries()['Kit.Wall']['support']['plain']['status'], 'incompatible')

    def test_a_warm_scan_reads_no_map_again(self):
        first = self.scan()
        with mock.patch.object(material_scan, 'read_records', side_effect=AssertionError('a map read again')):
            again = self.scan()
        self.assertEqual((again['read'], again['kept']), (0, 2))
        self.assertEqual(again['summary']['materials'], first['summary']['materials'])
        self.assertEqual(self.entries()['Kit.Wall']['holders'][0]['package'], 'URB_A')

    def test_a_cancelled_scan_keeps_the_last_good_index_and_goes_on_from_there(self):
        # on a cold cache: no index is published
        stop = self.root / 'stop'
        result = self.scan(stop=stop, progress=lambda done, total, name: done == 1 and stop.write_text('stop'))
        self.assertEqual((result['state'], result['read'], len(result['pending'])), ('cancelled', 1, 1))
        self.assertIsNone(mi.load_index(self.cache))
        self.assertFalse(stop.exists())
        state = mi.load_state(self.cache)
        self.assertEqual((state['state'], state['pending']), ('cancelled', result['pending']))
        # the next scan reads only what was left
        done = self.scan()
        self.assertEqual((done['state'], done['read'], done['kept']), ('done', 1, 1))
        before = mi.index_path(self.cache).read_bytes()
        # a change, then a cancel: the last good index stays as it was, and says it is out of date
        self.put('URB_B', tile=3.0)
        self.put('URB_C')
        result = self.scan(stop=stop, progress=lambda done, total, name: done == 3 and stop.write_text('stop'))
        self.assertEqual(result['state'], 'cancelled')
        self.assertEqual(mi.index_path(self.cache).read_bytes(), before)
        stale = mi.stale(mi.load_index(self.cache), self.game, self.imported)
        self.assertEqual((stale['changed'], stale['missing']), (['URB_B'], ['URB_C']))
        done = self.scan()
        self.assertEqual((done['state'], done['read'] + done['kept'], done['read'] <= 2), ('done', 3, True))
        self.assertEqual(sorted(p['package'] for p in mi.load_index(self.cache)['packages']), ['URB_A', 'URB_B', 'URB_C'])

    def test_a_changed_map_is_read_again_alone(self):
        self.scan()
        self.put('URB_B', tile=3.0)
        index = mi.load_index(self.cache)
        self.assertEqual(mi.stale(index, self.game, self.imported)['changed'], ['URB_B'])
        again = self.scan()
        self.assertEqual((again['read'], again['kept']), (1, 1))
        wall = self.entries()['Kit.Wall']
        # two versions of the path: one is the source, the other a variant that never is
        self.assertEqual(([h['package'] for h in wall['holders']], wall['differing']),
                         (['URB_A'], [dict(packages=['URB_B'], differs=['scalars'])]))
        self.assertEqual([r['code'] for r in wall['restrictions']], ['variants'])

    def test_a_map_gone_from_the_install_drops_out_of_every_entry(self):
        self.scan()
        (self.cooked / 'URB_B.upk').unlink()
        self.assertEqual(mi.stale(mi.load_index(self.cache), self.game, self.imported)['gone'], ['URB_B'])
        again = self.scan()
        self.assertEqual((again['read'], again['kept']), (0, 1))
        self.assertEqual([h['package'] for h in self.entries()['Kit.Wall']['holders']], ['URB_A'])
        self.assertEqual([p['package'] for p in mi.load_index(self.cache)['packages']], ['URB_A'])

    def test_a_changed_texture_cache_gives_new_texture_digests_and_reads_no_map(self):
        self.put('URB_N', cache=None, kit='Inline')         # a map whose textures are all in the package
        self.scan()
        old = self.entries()
        made = mi.texture_file(self.cache, self.game, old['Kit.Wall']['swatch'], swatch=True, imported=self.imported)
        self.assertTrue(made.is_file() and made.name.endswith('.swatch.png'))
        (self.cooked / 'Textures.tfc').write_bytes(bytes(range(32)) * 2)     # the install's cache, another size
        self.assertEqual(mi.stale(mi.load_index(self.cache), self.game, self.imported)['inputs'], ['Textures.tfc'])
        with mock.patch.object(material_scan, 'read_records', side_effect=AssertionError('a map read again')):
            again = self.scan()
        self.assertEqual(again['read'], 0)
        new = self.entries()
        self.assertNotEqual(new['Kit.Wall']['swatch'], old['Kit.Wall']['swatch'])
        # only what reads that cache: a map's own textures keep their digests
        self.assertEqual(new['Inline.Wall']['swatch'], old['Inline.Wall']['swatch'])
        # the old export is pruned; the new one is made from the cache as it is now
        self.assertFalse(made.exists())
        dds = mi.texture_file(self.cache, self.game, new['Kit.Wall']['swatch'], imported=self.imported)
        self.assertEqual(dds.suffix, '.dds')
        self.assertIsNone(mi.stale(mi.load_index(self.cache), self.game, self.imported))

    def test_an_unreadable_map_is_listed_and_the_others_indexed(self):
        (self.cooked / 'URB_Bad.upk').write_bytes(b'not a package')
        result = self.scan()
        self.assertEqual([f['package'] for f in result['failed']], ['URB_Bad'])
        index = mi.load_index(self.cache)
        self.assertEqual([f['package'] for f in index['failed']], ['URB_Bad'])
        self.assertIn('Kit.Wall', self.entries())
        # read once: the failure is kept as the map's record until its file changes
        self.assertEqual(self.scan()['read'], 0)

    def test_another_format_version_reads_every_map_again(self):
        self.scan()
        new = mi.MATERIAL_INDEX_VERSION + 1
        with mock.patch.object(mi, 'MATERIAL_INDEX_VERSION', new), mock.patch.object(material_scan, 'MATERIAL_INDEX_VERSION', new):
            self.assertIsNone(mi.load_index(self.cache))
            self.assertEqual(self.scan()['read'], 2)
            # the records of the other version are pruned
            self.assertEqual(len(list(mi.packages_folder(self.cache).glob('*.json'))), 2)

    def test_another_scan_of_the_cache_is_waited_for_then_refused(self):
        from publication import FileLock
        lock = FileLock(mi.folder(self.cache) / 'scan.lock')
        mi.folder(self.cache).mkdir(parents=True)
        self.assertTrue(lock.acquire(0))
        self.addCleanup(lock.release)
        with self.assertRaises(mi.Busy):
            mi.scan(self.game, self.cache, jobs=1, pool=False, wait=0.2)


class Imported(Install):
    def test_an_imported_maps_material_never_takes_a_game_paths_place(self):
        self.put('Imp_Same', imported=True)                      # the game's material, as the game holds it
        self.put('Imp_Other', imported=True, tile=9.0)          # another version of the same path
        self.put('Imp_Own', imported=True, kit='Own')           # a path no game map holds
        self.scan()
        entries = self.entries()
        wall = entries['Kit.Wall']
        # the game maps first, an imported map that holds the same after them; the other version never the source
        self.assertEqual([(h['package'], h.get('imported')) for h in wall['holders']],
                         [('URB_A', None), ('URB_B', None), ('Imp_Same', True)])
        self.assertEqual(wall['differing'], [dict(packages=['Imp_Other'], differs=['scalars'], imported=True)])
        self.assertEqual(wall['parameters']['scalars'], {'Tile': 2.0})
        self.assertNotIn('imported', wall)
        own = entries['Own.Wall']
        self.assertEqual((own['imported'], [r['code'] for r in own['restrictions']]), (True, ['imported']))
        index = mi.load_index(self.cache)
        self.assertEqual((index['counts']['game'], index['counts']['imported']), (2, 2))
        # a search can keep to the game's or the imported maps'
        self.assertEqual([e['path'] for e in mi.search(index, 'wall', imported=False)['entries']], ['Kit.Wall'])
        self.assertEqual([e['path'] for e in mi.search(index, 'wall', imported=True)['entries']], ['Own.Wall'])

    def test_a_game_paths_entry_from_imported_maps_alone_says_so(self):
        for f in self.cooked.glob('*.upk'):
            f.unlink()
        self.put('Imp_Same', imported=True)
        self.scan()
        wall = self.entries()['Kit.Wall']
        self.assertEqual((wall.get('imported'), wall['holders'][0]['package']), (True, 'Imp_Same'))


class Reads(Install):
    def test_export_lookup_checks_chunk_spans_before_reading_and_decodes_only_tables(self):
        import decomp
        import package_edit
        import upkinfo
        path = self.cooked / 'URB_A.upk'
        expected = material_scan.exports_of(path)
        packed = bytearray(package_edit.compressed_layout(path.read_bytes()))
        chunks = upkinfo.summary(packed)['chunks']
        self.assertGreater(len(chunks), 1)
        path.write_bytes(packed)
        with mock.patch.object(decomp, 'decode_blocks', wraps=decomp.decode_blocks) as decode:
            self.assertEqual(material_scan.exports_of(path), expected)
            self.assertEqual(decode.call_count, 1)

        # The first chunk claims an end beyond EOF. Never request its advertised length.
        table = package_edit.chunk_table_offset(packed, chunks)
        packed[table + 16:table + 20] = (1000000).to_bytes(4, 'little')
        path.write_bytes(packed)
        with path.open('rb') as f, mock.patch.object(material_scan, 'open', return_value=f):
            read = f.read

            def bounded(n):
                self.assertLessEqual(n, 1 << 16)
                return read(n)

            with mock.patch.object(f, 'read', bounded):
                record = material_scan.locate(dict(name='URB_A', path=path))
        self.assertIn('chunk', record['error'])

    def test_a_few_paths_resolve_on_a_cold_cache_without_a_scan_or_a_swatch(self):
        self.put('URB_Other', kit='Other')                  # a map that holds none of them: never opened
        mi._HOLDS.clear()
        self.addCleanup(mi._HOLDS.clear)
        with mock.patch.object(material_scan, 'read_records', wraps=material_scan.read_records) as read:
            found = mi.resolve(self.cache, self.game, ['Kit.Wall', 'Kit.Nowhere'], self.imported, pool=False)
        self.assertEqual(sorted(Path(c.args[0]).stem for c in read.call_args_list), ['URB_A', 'URB_B'])
        self.assertIsNone(found['Kit.Nowhere'])
        wall = found['Kit.Wall']
        # the entry the index would give: its holders, root and uses
        self.assertEqual(([h['package'] for h in wall['holders']], wall['root'], wall['uses']['plain'], wall['tiling']['kind']),
                         (['URB_A', 'URB_B'], 'Kit.Master', 2, 'tiles'))
        self.assertIsNone(mi.load_index(self.cache))
        self.assertFalse(mi.textures_folder(self.cache).exists())
        # the holders' records are kept: the scan reads only the map that holds none of them
        self.assertEqual((self.scan()['read'], self.scan()['kept']), (1, 3))
        # with the index made and current, from the index
        with mock.patch.object(material_scan, 'locate', side_effect=AssertionError('a map read')):
            self.assertEqual(mi.resolve(self.cache, self.game, ['Kit.Wall'], self.imported, pool=False)['Kit.Wall'],
                             self.entries()['Kit.Wall'])
        # with the install changed, from the maps: the changed one alone read
        self.put('URB_B', tile=3.0)
        with mock.patch.object(material_scan, 'read_records', wraps=material_scan.read_records) as read:
            found = mi.resolve(self.cache, self.game, ['Kit.Wall'], self.imported, pool=False)
        self.assertEqual([Path(c.args[0]).stem for c in read.call_args_list], ['URB_B'])
        self.assertEqual(found['Kit.Wall']['differing'][0]['packages'], ['URB_B'])

    def test_a_search_by_words_setting_tiling_and_support(self):
        self.put('URB_Once', kit='Once', span=1.0)          # a sheet of parts: within one repeat
        with mock.patch.object(mi, 'Shaders', Shaders):
            self.scan()
        index = mi.load_index(self.cache)
        found = mi.search(index, 'wall')
        self.assertEqual([e['path'] for e in found['entries']], ['Kit.Wall', 'Once.Wall'])
        self.assertEqual(found['entries'][0]['support'], dict(plain='measured', fracturing='untested'))
        self.assertEqual(found['entries'][0]['uses'], dict(plain=2, fracturing=0))
        self.assertEqual([e['path'] for e in mi.search(index, 'wall', tiles=True)['entries']], ['Kit.Wall'])
        self.assertEqual(self.entries()['Once.Wall']['tiling']['kind'], 'once')
        self.assertEqual(mi.search(index, 'wall', on='fracturing')['total'], 0)
        # (on a kind of made piece: the fitness rule decides, each answer with its fitness)
        import material_fit
        for on in ('wall', 'floor', 'ground'):
            found = mi.search(index, 'wall', on=on, install='lwr')
            want = [e['path'] for e in mi.search(index, 'wall')['entries']
                    if material_fit.fitness(self.entries()[e['path']], mi.ON_USE[on], 'lwr')['status'] == 'offered']
            self.assertEqual([e['path'] for e in found['entries']], want, on)
            self.assertTrue(all(e['fitness']['use'] == mi.ON_USE[on] for e in found['entries']))
        self.assertIn('Kit.Master', [e['path'] for e in mi.search(index, 'master')['entries']])
        self.assertEqual(mi.search(index, 'wall', setting='brick')['total'], 0)
        self.assertEqual(len(mi.search(index, '', limit=1)['entries']), 1)

    def test_a_texture_is_made_on_first_request_and_kept(self):
        self.scan()
        wall = self.entries()['Kit.Wall']
        with self.assertRaises(ProjectError) as caught:
            mi.texture_file(self.cache, self.game, '0' * 16)
        self.assertEqual(caught.exception.status, 404)
        with self.assertRaises(ProjectError):
            mi.texture_file(self.cache, self.game, '../index.json')
        dds = mi.texture_file(self.cache, self.game, wall['swatch'], imported=self.imported)
        self.assertEqual((dds.parent, dds.read_bytes()[:4]), (mi.textures_folder(self.cache), b'DDS '))
        with mock.patch('texture.export_texture', side_effect=AssertionError('made again')):
            self.assertEqual(mi.texture_file(self.cache, self.game, wall['swatch'], imported=self.imported), dds)
            swatch = mi.texture_file(self.cache, self.game, wall['swatch'], swatch=True, imported=self.imported)
        self.assertEqual(swatch.read_bytes()[:8], b'\x89PNG\r\n\x1a\n')
        # its map changed since the index was made: said, not made from the wrong bytes
        (self.cooked / 'URB_A.upk').write_bytes(material_map(tile=5.0)[0])
        for f in mi.textures_folder(self.cache).iterdir():
            f.unlink()
        with self.assertRaises(ProjectError) as caught:
            mi.texture_file(self.cache, self.game, wall['swatch'], imported=self.imported)
        self.assertEqual(caught.exception.extra['code'], 'materials-stale')

    def test_the_command_line_says_when_the_index_is_not_made(self):
        args = Namespace(action='status', words=[], cache=self.cache, game=self.game, imported=self.imported, jobs=1,
                         stop_file=None, limit=5)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(mi.command(args, self.fail), 1)
        self.assertIn('has not been built', out.getvalue())
        self.assertIn('viewer.py materials scan', out.getvalue())
        with mock.patch.object(mi, 'scan', lambda *a, **k: dict(state='done')), contextlib.redirect_stdout(out):
            self.assertEqual(mi.command(Namespace(**dict(vars(args), action='scan')), self.fail), 0)
        self.assertIn('result: {"state": "done"}', out.getvalue())

    def test_cache_everything_makes_the_index_after_the_pieces(self):
        plan = mi.plan_summary(self.cache, self.game, self.imported)
        self.assertEqual(plan, dict(ready=False, stale=False, packages=2, missing=2))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            brief = mi.precache_scan(self.game, self.cache, 1, None, self.imported)      # (one job: no processes)
        self.assertEqual((brief['state'], brief['read'], brief['failed']), ('done', 2, 0))
        self.assertIn("progress: reading the game's materials 2/2", out.getvalue())
        self.assertIn("progress: merging the index of the game's materials 2/2", out.getvalue())
        self.assertEqual(mi.plan_summary(self.cache, self.game, self.imported)['missing'], 0)
        # a scan that can't run is the brief's error, never the pieces'
        with mock.patch.object(mi, 'scan', side_effect=mi.Busy('another scan')):
            self.assertEqual(mi.precache_scan(self.game, self.cache), dict(state='failed', error='another scan'))


# ---------------------------------------------------------------------------------------------------- the server's side
PROGRAM = ("import json\n"
           "print('progress: reading the materials 1/2', flush=True)\n"
           "%s\n"
           "print('result: ' + json.dumps(dict(state='done', read=2, kept=0, failed=[], total=2)), flush=True)\n")


class Library:
    """The server's library runner: what the routes reach (its material index)."""

    def __init__(self, material_index):
        self.material_index = material_index


class Server(Install):
    def setUp(self):
        super().setUp()
        from viewer import Handler, Live, LocalServer
        self.runner = mi.MaterialIndexRunner(self.cache, self.game, self.imported, resolve_game=lambda: self.game,
                                             command=lambda game: [sys.executable, '-c', PROGRAM % ''])
        live = Live(dict(defaultMap=None, maps={}), None, None, Library(self.runner))
        self.server = LocalServer(('127.0.0.1', 0), partial(Handler, live=live))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.base = 'http://127.0.0.1:%d' % self.server.server_port

    def call(self, method, path, body=None, origin=True, raw=False):
        headers = {'Content-Type': 'application/json', 'Origin': self.base if origin else 'http://elsewhere.example'}
        request = Request(self.base + path, data=json.dumps(body).encode() if body is not None else None, method=method,
                          headers=headers)
        try:
            with urlopen(request) as response:
                data = response.read()
                return response.status, data if raw else json.loads(data)
        except HTTPError as error:
            data = error.read()
            return error.code, json.loads(data) if data.startswith(b'{') else None

    def wait(self, seconds=20):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            status = self.call('GET', '/materials/scan.json')[1]
            if status['state'] != 'running':
                return status
            time.sleep(0.02)
        self.fail('the scan did not end')

    def test_the_state_a_scan_and_a_cancel(self):
        status, body = self.call('GET', '/materials.json')
        self.assertEqual((status, body['ready'], body['scan']['state']), (200, False, 'idle'))
        self.assertEqual(self.call('GET', '/materials/index.json')[1]['code'], 'materials-not-scanned')
        self.assertEqual(self.call('POST', '/materials/search.json', dict(words='wall'))[0], 409)
        self.assertEqual(self.call('POST', '/materials/scan', dict(), origin=False)[0], 403)
        status, body = self.call('POST', '/materials/scan', dict())
        self.assertEqual((status, body['state']), (202, 'running'))
        done = self.wait()
        self.assertEqual((done['state'], done['progress']['done'], done['result']['read']), ('ready', 1, 2))
        # nothing runs: a cancel answers the state as it is, and leaves no stop file
        self.assertEqual(self.call('POST', '/materials/cancel', dict())[1]['scan']['state'], 'ready')
        self.assertFalse(mi.stop_path(self.cache).exists())

    def test_a_cancel_asks_the_running_scan_to_stop(self):
        stop = mi.stop_path(self.cache)
        self.runner.command = lambda game: [sys.executable, '-c', PROGRAM % (
            "import os,time\nwhile not os.path.exists(%r): time.sleep(0.02)\n"
            "print('result: ' + json.dumps(dict(state='cancelled', read=1, kept=0, failed=[], total=2)), flush=True)\n"
            "raise SystemExit(0)" % str(stop))]
        self.call('POST', '/materials/scan', dict())
        self.call('POST', '/materials/cancel', dict())
        self.assertEqual(self.wait()['state'], 'cancelled')

    def test_the_reads_of_a_made_index(self):
        self.scan()
        status, body = self.call('GET', '/materials.json')
        self.assertEqual((body['ready'], body['summary']['game'], body['stale']), (True, 2, None))
        status, raw = self.call('GET', '/materials/index.json', raw=True)
        self.assertEqual(json.loads(raw)['version'], mi.MATERIAL_INDEX_VERSION)
        status, found = self.call('POST', '/materials/search.json', dict(words='wall', limit=5))
        self.assertEqual((status, [e['path'] for e in found['entries']], found['stale']), (200, ['Kit.Wall'], None))
        self.assertEqual(self.call('POST', '/materials/search.json', dict(on='walls'))[0], 400)
        status, body = self.call('POST', '/materials/entries.json', dict(paths=['Kit.Wall', 'Kit.Nowhere']))
        self.assertEqual((status, body['entries']['Kit.Wall']['root'], body['entries']['Kit.Nowhere']), (200, 'Kit.Master', None))
        self.assertEqual(self.call('POST', '/materials/entries.json', dict(paths='Kit.Wall'))[0], 400)
        self.assertEqual(self.call('POST', '/materials/entries.json', dict(paths=['../x']))[0], 400)
        swatch = self.entries()['Kit.Wall']['swatch']
        status, raw = self.call('GET', '/materials/swatches/%s.png' % swatch, raw=True)
        self.assertEqual((status, raw[:4]), (200, b'\x89PNG'))
        status, raw = self.call('GET', '/materials/textures/%s.dds' % swatch, raw=True)
        self.assertEqual((status, raw[:4]), (200, b'DDS '))
        self.assertEqual(self.call('GET', '/materials/textures/%s.png' % swatch)[0], 404)
        self.assertEqual(self.call('GET', '/materials/textures/%s.dds' % ('0' * 16))[0], 404)
        self.assertEqual(self.call('GET', '/materials/swatches/%s.dds' % swatch)[0], 404)
        self.assertEqual(self.call('DELETE', '/materials.json')[0], 405)

    def test_the_pickers_list_for_a_kind_of_piece_and_a_few_paths_judged(self):
        # (material_offer.py: every material judged by the fitness rule for the piece's kind, kept for the index read)
        self.assertEqual(self.call('POST', '/materials/offer.json', dict(on='wall'))[0], 409)
        self.scan()
        status, body = self.call('POST', '/materials/offer.json', dict(on='wall'))
        self.assertEqual((status, body['on'], body['use'], body['total'], body['stale']), (200, 'wall', 'fracturing', 2, None))
        self.assertEqual(sorted(r['path'] for r in body['rows']), ['Kit.Master', 'Kit.Wall'])
        self.assertEqual([k['key'] for k in body['kinds']][:2], ['brick', 'stone'])
        self.assertIs(self.runner.offer(dict(on='wall'))['rows'], self.runner.offer(dict(on='wall'))['rows'])
        self.assertEqual(self.call('POST', '/materials/offer.json', dict(on='walls'))[0], 400)
        status, body = self.call('POST', '/materials/offer.json', dict(on='ground', paths=['Kit.Wall', 'Kit.Nowhere']))
        self.assertEqual((status, body['use'], sorted(body['rows'])), (200, 'ground', ['Kit.Nowhere', 'Kit.Wall']))
        self.assertEqual((body['rows']['Kit.Nowhere']['status'], body['rows']['Kit.Nowhere']['code']), ('refused', 'not-indexed'))
        self.assertEqual(self.call('POST', '/materials/offer.json', dict(on='wall', paths=['../x']))[0], 400)

    def test_the_pages_records_of_indexed_materials_come_in_the_library_materials_shapes(self):
        self.scan()
        answer = dict(version=1, source=dict(package='URB_A', sha256='a' * 64), base='/cache-library/URB_A/g/',
                      materials={'lib-URB_A-1': {}}, textures={}, found={'Kit.Wall': 'lib-URB_A-1'}, missing=[])
        with mock.patch('library_assets.materials', return_value=answer) as asked:
            status, body = self.call('POST', '/materials/records.json', dict(paths=['Kit.Wall', 'Kit.Nowhere']))
        self.assertEqual(status, 200)
        # asked of the path's source, as /library/materials.json is
        self.assertEqual(asked.call_args.args[2:4], ('URB_A', ['Kit.Wall']))
        self.assertEqual((body['answers'], body['found'], body['missing']),
                         ([answer], {'Kit.Wall': dict(package='URB_A', key='lib-URB_A-1')}, ['Kit.Nowhere']))
        self.assertEqual(body['entries']['Kit.Wall']['source'], 'URB_A')


# ---------------------------------------------------------------------------------------------------- the format
def fingerprints():
    """{record, entry}: 16 hex digits each of what a made-up map's package record and its index entry hold, but for
    the file's identity (its digest, size, time) and the digests made from it."""
    with tempfile.TemporaryDirectory(prefix='material-version-') as folder:
        folder = Path(folder)
        data, tfc = material_map(paint=bytes([10, 20, 30, 255]))
        (folder / 'URB_Made.upk').write_bytes(data)
        (folder / 'Textures.tfc').write_bytes(tfc)
        with mock.patch.object(material_scan, '_schema', lambda f: material_schema()):
            record = material_scan.read_records(folder / 'URB_Made.upk', folder)
    head = dict(version=mi.MATERIAL_INDEX_VERSION, package='URB_Made', role='base', imported=False, sha256='0' * 64,
                size=0, mtime=0)
    index = material_rows.build([dict(head, **record)], Shaders(None), {}, {}, dict(kind='lwr', label='x'),
                                lambda rec, path: 'd' * 16)
    entry = next(e for e in index['materials'] if e['path'] == 'Kit.Wall')

    def digest(doc):
        return hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()[:16]
    return dict(record=digest(record), entry=digest(entry), keys=sorted(entry))


class Version(unittest.TestCase):
    def test_a_changed_record_or_entry_raises_the_format_version(self):
        recorded = json.loads(FINGERPRINTS.read_text(encoding='utf-8'))
        write = f'write them again: python -B tools/viewer/tests/{Path(__file__).name} --write'
        self.assertEqual(recorded['version'], mi.MATERIAL_INDEX_VERSION,
                         f'MATERIAL_INDEX_VERSION was raised to {mi.MATERIAL_INDEX_VERSION} and the fingerprints are of '
                         f'{recorded["version"]}: {write}')
        now = fingerprints()
        changed = [k for k in ('record', 'entry') if now[k] != recorded[k]]
        self.assertFalse(changed, f'what a material index {" and ".join(changed)} holds changed and '
                                  f'MATERIAL_INDEX_VERSION is still {mi.MATERIAL_INDEX_VERSION}: an index of the old '
                                  f'format would be read as this one. Raise material_scan.MATERIAL_INDEX_VERSION, then '
                                  f'{write} (entry keys now: {", ".join(now["keys"])})')

    def test_the_version_is_its_own(self):
        import library
        import library_assets
        # (the library's piece and material versions say what other files hold: never this one's)
        self.assertIs(mi.MATERIAL_INDEX_VERSION, material_scan.MATERIAL_INDEX_VERSION)
        self.assertTrue(record_name_ok(material_scan.record_name('URB_Bar', 'ab' * 32)))
        self.assertIsNot(getattr(library, 'MATERIAL_INDEX_VERSION', None), library_assets.MATERIAL_VERSION)


def record_name_ok(name):
    return re.fullmatch(r'URB_Bar-[0-9a-f]{16}-m%d\.json' % mi.MATERIAL_INDEX_VERSION, name) is not None


class SupportTable(unittest.TestCase):
    """material_rows.RUNS against the support table's game runs (research/evidence/asset-library-support.md)."""

    def rows(self):
        # (the table of base, permutation and mesh only: the document's other tables, as the Build's bases', have their
        # own columns)
        out, header = [], None
        for line in SUPPORT.read_text(encoding='utf-8').splitlines():
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if cells and cells[0] == 'Base':
                header = cells
            if len(cells) == 6 and cells[0].startswith('`') and header and header[1] == 'Permutation':
                out.append(cells)
        return out

    def test_every_game_run_is_in_the_table_and_every_played_row_is_a_run(self):
        rows = self.rows()
        self.assertTrue(rows)
        for (base, permutation, kind), (status, evidence, _, installs) in material_rows.RUNS.items():
            row = next((r for r in rows if r[0] == '`%s`' % base and r[1] in (permutation, 'any') and r[2] in (kind, 'any')), None)
            self.assertIsNotNone(row, (base, permutation, kind))
            for install, column in (('lwr', 3), ('ew', 4)):
                self.assertEqual(('**%s**' % status) in row[column], install in installs, (row, install))
            self.assertIn(evidence, row[5])
        for r in rows:
            if '**played**' in r[3] or '**failed**' in r[3] or '**played**' in r[4] or '**failed**' in r[4]:
                key = (r[0].strip('`'), r[1], r[2])
                self.assertIn(key, material_rows.RUNS, r)


@unittest.skipUnless(settings.load_settings().get('game'), 'no game install in the settings')
class RealInstall(unittest.TestCase):
    """One map of the configured install resolved into a scratch cache (read-only on the install)."""

    def test_a_game_material_resolves_from_its_map(self):
        game, note = settings.resolve_game(settings.load_settings()['game'])
        if game is None:
            self.skipTest(note)
        bar = settings.game_cooked(game) / 'URB_Bar.upk'
        if not bar.is_file():
            self.skipTest('the install has no URB_Bar')
        with tempfile.TemporaryDirectory(prefix='material-index-') as cache:
            with mock.patch.object(mi, 'donor_list', lambda game, imported=None: [('URB_Bar', 'base', bar, False)]):
                found = mi.resolve(cache, game, ['ArcadeMachine.Materials.ArcadeMachine'], pool=False)
        e = found['ArcadeMachine.Materials.ArcadeMachine']
        self.assertEqual((e['root'], e['holders'][0]['package'], e['uses']['plain'] > 0),
                         ('GEN_MaterialParents.Master_Materials.PROP_Objects', 'URB_Bar', True))
        # (a game run played it on Long War Rebalance; elsewhere the game's maps draw it so)
        self.assertEqual(e['support']['plain']['status'], 'played' if settings.game_kind(game) == 'lwr' else 'measured')


if __name__ == '__main__':
    if sys.argv[1:] == ['--write']:
        now = fingerprints()
        FINGERPRINTS.write_text(json.dumps(dict(version=mi.MATERIAL_INDEX_VERSION, record=now['record'], entry=now['entry']),
                                           indent=1) + '\n', encoding='utf-8', newline='\n')
        print('wrote', FINGERPRINTS.name, now)
    else:
        unittest.main()
