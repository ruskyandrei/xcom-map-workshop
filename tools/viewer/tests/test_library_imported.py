"""Imported maps lend their pieces (library.py; the import map lending plan, L1 and L2): the maps of the library of
imported maps are donors after the install's (one of Enemy Unknown's format when it was converted), a game map's copy of a piece is always its exemplar, an imported map is merged
into the index or taken out of it alone (as a scan of every donor would make it), and every reader of a donor's file
finds an imported map's in its folder. On scratch installs and libraries, with made-up scans."""
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'editor'))
import library  # noqa: E402
from projects import ProjectError  # noqa: E402
from test_library import donor, effect_piece, piece  # noqa: E402
from viewer_fixtures import library_map  # noqa: E402

RECORD = 'Maps=( MapFamily="%s", Name="%s", DisplayName="x", MissionType=eMission_Abduction )'


def imported(scan, sha='1'):
    """A scan of a map of the library of imported maps (scan() marks them)."""
    return dict(scan, imported=True, sha256=sha * 64)


def sized(p, size):
    """A copy whose size in its map is `size` (its DrawScale's: not the recipe's)."""
    return dict(p, size=size)


def game_maps():
    return [donor('URB_One', [piece('A_1', size=5000, floor=True), piece('A_2', mesh='Kit.Meshes.Lamp')],
                  effects=[effect_piece('Emitter_1')]),
            donor('URB_Two', [piece('B_1', size=900)])]


def map_a():
    return imported(donor('Imp_A', [piece('C_1', size=10), sized(piece('C_2', mesh='Kit.Meshes.Only', size=300), [20.0, 20.0, 20.0]),
                                    piece('C_3', mesh='Kit.Meshes.Only', size=300)],
                          effects=[effect_piece('Emitter_2', system='FX_Own.Misc.Glow')]), 'a')


def map_b():
    return imported(donor('Imp_B', [sized(piece('D_1', mesh='Kit.Meshes.Only', size=200, floor=True), [50.0, 50.0, 50.0]),
                                    piece('D_2', mesh='Kit.Meshes.Own_B'), piece('D_3', size=1)],
                          effects=[effect_piece('Emitter_3', system='FX_Own.Misc.Glow', size=100)]), 'b')


def same(index):
    """What two indexes of the same donors must agree on."""
    return dict(donors=index['donors'], failed=index['failed'], entries=index['entries'])


class ExemplarTests(unittest.TestCase):
    def test_an_imported_copy_of_a_game_maps_piece_adds_no_exemplar(self):
        index = library.build_index([donor('URB_One', [piece('A_1', size=5000)]),
                                     imported(donor('Imp_Copy', [piece('B_1', size=10),
                                                                 piece('B_2', mesh='Kit.Meshes.Only', size=300)]))])
        self.assertEqual([(d['package'], d.get('imported')) for d in index['donors']], [('Imp_Copy', True), ('URB_One', None)])
        entries = {e['name']: e for e in index['entries']}
        # the game's copy brings far more, and is still the one a piece is brought from
        self.assertEqual(entries['Crate']['source'], dict(kind='map', package='URB_One', level='base', actor='A_1'))
        self.assertEqual(entries['Crate']['placed'], {'maps': 2, 'count': 2, 'in': [0, 1]})
        # a piece only the imported map places is listed, with it as its source
        self.assertEqual(entries['Only']['source'], dict(kind='map', package='Imp_Copy', level='base', actor='B_2', imported=True))
        self.assertEqual((entries['Only']['placed'], entries['Only']['placeable']), ({'maps': 1, 'count': 1, 'in': [0]}, True))

    def test_what_enemy_withins_classes_lack_is_said(self):
        # (scan_donor's refusal of a closure of Enemy Unknown's cook: transplant.undeclared)
        import transplant
        lacking = piece('A_1', closure=None, refused=transplant.UNDECLARED + 'XComLevelActor.bOldFlag')
        entry, = library.build_index([imported(donor('EU_Place', [lacking]))])['entries']
        self.assertEqual((entry['placeable'], entry['blocked']), (False, 'closure'))
        self.assertEqual(entry['reason'], "It saves what Enemy Within's classes lack (XComLevelActor.bOldFlag): it can't be "
                                          "brought into another map.")
        effect = effect_piece('Emitter_1', closure=None, refused=transplant.UNDECLARED + 'Emitter.OldValue')
        entry, = library.build_index([imported(donor('EU_Place', [], effects=[effect]))])['entries']
        self.assertEqual(entry['blocked'], 'closure')
        self.assertTrue(entry['reason'].startswith("It saves what Enemy Within's classes lack (Emitter.OldValue)"), entry['reason'])

    def test_a_game_maps_copy_is_the_exemplar_even_where_it_can_not_be_placed(self):
        index = library.build_index([donor('URB_One', [piece('A_1', hidden=True)]), imported(donor('Imp_Copy', [piece('B_1')]))])
        entry, = index['entries']
        self.assertEqual((entry['source']['package'], entry['placeable'], entry['blocked']), ('URB_One', False, 'hidden'))

    def test_an_entry_describes_its_exemplar(self):
        # a recipe's size in its map is a copy's: the entry gives the copy it is brought from
        index = library.build_index([donor('URB_Big', [sized(piece('A_1', size=900), [10.0, 10.0, 10.0])]),
                                     donor('URB_Small', [sized(piece('B_1', size=100), [30.0, 30.0, 30.0])])])
        entry, = index['entries']
        self.assertEqual((entry['source']['package'], entry['size']), ('URB_Small', [30.0, 30.0, 30.0]))


class MergeTests(unittest.TestCase):
    """merge_donor and drop_donor give what build_index over the donors there are gives."""

    def test_merging_one_imported_map_gives_a_scan_of_every_donor(self):
        full = library.build_index(game_maps() + [map_a(), map_b()])
        for first, then in ((map_a(), map_b()), (map_b(), map_a())):
            index = library.build_index(game_maps())
            library.merge_donor(index, first)
            self.assertEqual(same(index), same(library.build_index(game_maps() + [first])))
            library.merge_donor(index, then)
            self.assertEqual(same(index), same(full))
        entries = {e['name']: e for e in full['entries']}
        # the cheaper imported copy is the exemplar, described as it is in its map; the game's crate stays the game's
        self.assertEqual((entries['Only']['source']['package'], entries['Only']['size'], entries['Only']['floorMaps']),
                         ('Imp_B', [50.0, 50.0, 50.0], [1]))
        self.assertEqual(entries['Only']['placed'], {'maps': 2, 'count': 3, 'in': [0, 1]})
        self.assertEqual(entries['Crate']['source']['package'], 'URB_Two')
        self.assertEqual(entries['Glow']['source'], dict(kind='map', package='Imp_B', level='base', actor='Emitter_3', imported=True))

    def test_taking_one_imported_map_out_gives_a_scan_of_the_others(self):
        scans = {'imp_a': map_a(), 'imp_b': map_b()}
        for gone, left in (('Imp_B', [map_a()]), ('Imp_A', [map_b()])):
            index = library.build_index(game_maps() + [map_a(), map_b()])
            library.drop_donor(index, gone, scans)
            self.assertEqual(same(index), same(library.build_index(game_maps() + left)), gone)
        # taken out in turn, the game's maps are left as they were scanned
        index = library.build_index(game_maps() + [map_a(), map_b()])
        library.drop_donor(index, 'imp_a', scans)
        library.drop_donor(index, 'IMP_B', scans)
        self.assertEqual(same(index), same(library.build_index(game_maps())))
        entries = {e['name'] for e in index['entries']}
        self.assertNotIn('Only', entries)
        self.assertNotIn('Own_B', entries)

    def test_a_map_that_failed_its_scan_is_listed_and_taken_out(self):
        index = library.build_index(game_maps())
        library.merge_donor(index, dict(package='Imp_Bad', role='base', error='FormatError: no', imported=True))
        self.assertEqual(index['failed'], [dict(package='Imp_Bad', role='base', error='FormatError: no', imported=True)])
        self.assertEqual(same(index)['entries'], same(library.build_index(game_maps()))['entries'])
        library.drop_donor(index, 'Imp_Bad', {})
        self.assertEqual(index['failed'], [])

    def test_what_can_not_be_done_alone_is_refused_and_changes_nothing(self):
        index = library.build_index(game_maps() + [map_a(), map_b()])
        before = json.loads(json.dumps(index))
        with self.assertRaisesRegex(ValueError, 'drop it first'):
            library.merge_donor(index, map_a())
        with self.assertRaisesRegex(ValueError, 'game map'):
            library.drop_donor(index, 'URB_One', {})
        with self.assertRaisesRegex(ValueError, 'not kept'):
            library.drop_donor(index, 'Imp_A', {})
        # Imp_B's copy is the exemplar of a piece Imp_A places too: Imp_A's scan is needed to take Imp_B out
        with self.assertRaisesRegex(ValueError, 'Imp_A is not kept'):
            library.drop_donor(index, 'Imp_B', {'imp_b': map_b()})
        with self.assertRaisesRegex(ValueError, 'not kept'):
            library.drop_donor(index, 'Imp_B', {'imp_b': dict(map_b(), sha256='c' * 64), 'imp_a': map_a()})
        self.assertEqual(index, before)


class ScanTests(unittest.TestCase):
    """scan() and the server's runner with the library of imported maps: the kept scans, a merge and a removal."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache, self.game, self.imported = self.root / 'cache', self.root / 'game', self.root / 'Imported maps'
        self.scans = {r['package']: r for r in game_maps() + [map_a(), map_b()]}
        self.lent = ['Imp_A']
        owner = sys.modules[library.scan.__module__]
        patches = [mock.patch.object(owner, 'donors', lambda game, imported=None: [
                       (n, 'base', self.root / (n + '.upk')) for n in ['URB_One', 'URB_Two'] + self.lent]),
                   mock.patch.object(owner, 'imported_donors', lambda imported: [
                       (n, self.root / (n + '.upk'), 59 if n.startswith('EU_') else 64) for n in self.lent]),
                   mock.patch.object(owner, 'scan_donor', self.scan_donor)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.asked, self.folders = [], {}

    def scan_donor(self, job):
        name, role, path, schema_folder, within = job
        self.asked.append((name, schema_folder is not None))
        self.folders[name] = (schema_folder, within)
        r = {k: v for k, v in self.scans[name].items() if k != 'imported'}       # (scan() marks the imported)
        return json.loads(json.dumps(r))

    def test_an_imported_map_is_merged_alone_and_taken_out_alone(self):
        alone = library.scan(self.game, self.cache, jobs=1, imported=self.imported)
        self.assertEqual(sorted(self.asked), [('Imp_A', True), ('URB_One', False), ('URB_Two', False)])
        self.assertEqual(sorted(library.kept_scans(self.cache)), ['imp_a'])
        # an import: the new map scanned alone and merged
        self.lent.append('Imp_B')
        self.asked.clear()
        with mock.patch('library_scan.kept_scans', side_effect=AssertionError('pure addition')):
            merged = library.scan(self.game, self.cache, jobs=1, only=['Imp_B'], imported=self.imported, merge=True)
        self.assertEqual(self.asked, [('Imp_B', True)])
        self.assertEqual(same(merged), same(library.build_index(game_maps() + [map_a(), map_b()])))
        self.assertEqual(library.load_index(self.cache), merged)
        # the same map imported again (another file): taken out and merged again
        self.scans['Imp_B'] = imported(dict(map_b(), pieces=map_b()['pieces'][:1]), 'e')
        again = library.scan(self.game, self.cache, jobs=1, only=['Imp_B'], imported=self.imported, merge=True)
        self.assertEqual(same(again), same(library.build_index(game_maps() + [map_a(), self.scans['Imp_B']])))
        # a removal: the server's runner takes it out at once, and its kept scan goes with it
        self.lent.remove('Imp_B')
        runner = library.LibraryRunner(self.cache, None, imported=self.imported)
        self.assertTrue(runner.drop('Imp_B'))
        self.assertEqual(same(library.load_index(self.cache)), same(alone))
        self.assertEqual(sorted(library.kept_scans(self.cache)), ['imp_a'])
        self.assertFalse(runner.drop('Imp_B'))                 # (not in the index any more)

    def controlled(self):
        for patch in (mock.patch('library.threading.Thread'), mock.patch('procs.launch'),
                      mock.patch.object(library.LibraryRunner, 'install', return_value=self.game)):
            patch.start()
            self.addCleanup(patch.stop)
        return library.LibraryRunner(self.cache, self.game, imported=self.imported)

    def finish(self, runner, code=0):
        tree = mock.Mock()
        tree.proc.stdout = io.StringIO()
        tree.proc.wait.return_value = code
        runner._follow(runner.job, tree)

    def test_three_imports_finish_in_one_scan_and_one_batch(self):
        import map_import
        from viewer import Handler, Live
        from viewer_fixtures import made_up_map
        self.lent.clear()
        library.scan(self.game, self.cache, jobs=1, imported=self.imported)
        runner = self.controlled()
        handler = mock.Mock(path='/maps/import')
        handler.same_origin.return_value = True
        handler.imports = map_import.Imports(Live(dict(maps={}, defaultMap=None), library=runner), self.imported)
        self.scans['Imp_C'] = imported(donor('Imp_C', [piece('E_1', mesh='Kit.Meshes.Only')]), 'c')
        for n in ('Imp_A', 'Imp_B', 'Imp_C'):
            source = self.root / f'{n}.upk'
            source.write_bytes(made_up_map()[0])
            handler.body_json.return_value = dict(file=str(source))
            self.assertTrue(Handler.handle_imports(handler, 'POST'))
            status, result = handler.send_json.call_args.args
            self.assertEqual((status, result['map']['id']), (200, n))
            self.lent.append(n)
        runner.merge('imp_b')
        self.assertEqual(runner.job['merge'], ['--only', 'Imp_A', '--merge'])
        library.scan(self.game, self.cache, jobs=1, only=['Imp_A'], imported=self.imported, merge=True)
        self.finish(runner)
        self.assertTrue(runner.running())
        self.assertEqual(runner.job['merge'], ['--only', 'Imp_B', 'Imp_C', '--merge'])
        library.scan(self.game, self.cache, jobs=1, only=['Imp_B', 'Imp_C'], imported=self.imported, merge=True)
        self.finish(runner)
        self.assertFalse(runner.running())
        self.assertFalse(runner.pending_path.exists())
        self.assertEqual(same(runner.index()[0]), same(library.build_index(list(self.scans.values()))))

    def test_imports_during_a_first_scan_follow_replacement_and_removal(self):
        import map_import
        runner = self.controlled()
        runner.start()
        library_map(self.imported, 'Imp_A')
        library_map(self.imported, 'Imp_B')
        runner.merge('Imp_A')
        runner.merge('Imp_B')
        map_import.remove(self.imported, 'Imp_B')
        runner.drop('Imp_B')
        library.scan(self.game, self.cache, jobs=1, imported=self.imported)
        library_map(self.imported, 'Imp_A', data=b'replaced')
        self.finish(runner)
        self.assertEqual(runner.job['merge'], ['--only', 'Imp_A', '--merge'])

    def test_interrupted_batch_resumes_without_retrying_the_failed_worker_in_a_loop(self):
        library.scan(self.game, self.cache, jobs=1, imported=self.imported)
        runner = self.controlled()
        library_map(self.imported, 'Imp_B')
        runner.merge('Imp_B')
        self.finish(runner, code=1)
        self.assertEqual(runner.job['state'], 'failed')
        restarted = library.LibraryRunner(self.cache, self.game, imported=self.imported)
        self.assertEqual(restarted.job['merge'], ['--only', 'Imp_B', '--merge'])
        self.finish(restarted)
        self.assertFalse(restarted.pending_path.exists())

    def test_each_map_is_read_with_its_cooks_scripts(self):
        # a game map with its own folder's; an imported map of Enemy Within's format with the install's; one of Enemy
        # Unknown's with the base game's, its pieces checked against Enemy Within's
        import settings
        self.scans['EU_Place'] = imported(donor('EU_Place', [piece('E_1', mesh='EU.Meshes.Own')]), 'f')
        self.lent.append('EU_Place')
        library.scan(self.game, self.cache, jobs=1, imported=self.imported)
        within, base = (str(f) for f in settings.cooked_folders(self.game))
        self.assertEqual(self.folders, {'URB_One': (None, None), 'URB_Two': (None, None), 'Imp_A': (within, None),
                                        'EU_Place': (base, within)})

    def test_a_map_that_can_not_be_taken_out_alone_leaves_the_index_out_of_date(self):
        library.scan(self.game, self.cache, jobs=1, imported=self.imported)
        for f in library.kept_scans_path(self.cache).iterdir():
            f.unlink()
        before = library.index_path(self.cache).read_bytes()
        runner = library.LibraryRunner(self.cache, None, imported=self.imported)
        self.assertFalse(runner.drop('Imp_A'))
        self.assertEqual(library.index_path(self.cache).read_bytes(), before)
        with self.assertRaisesRegex(ValueError, 'not kept'):
            library.scan(self.game, self.cache, jobs=1, only=['Imp_A'], imported=self.imported, merge=True)
        with self.assertRaisesRegex(ValueError, 'only maps of the library'):
            library.scan(self.game, self.cache, jobs=1, only=['URB_One'], imported=self.imported, merge=True)

    def test_the_runners_status_names_a_merge_and_the_imported_maps_labels(self):
        library_map(self.imported, 'Imp_A', label='Corner shop')
        runner = library.LibraryRunner(self.cache, self.game, imported=self.imported)
        runner.install = lambda: self.game
        self.assertEqual(runner.status()['labels'], {'Imp_A': 'Corner shop'})
        self.assertEqual(library.LibraryRunner(self.cache, self.game).labels(), {})
        runner.job = dict(state='running', started=0, seconds=None, progress=None, error=None, lines=[], startedAt='x',
                          merge=['--only', 'Imp_A', '--merge'])
        self.assertEqual(runner.status()['scan']['merge'], 'Imp_A')
        runner.job = dict(runner.job, merge=None)
        self.assertIsNone(runner.status()['scan']['merge'])

    def test_the_runner_merges_an_import_only_into_an_index_there_is(self):
        runner = library.LibraryRunner(self.cache, self.game, imported=self.imported)
        started = []
        runner.start = lambda *extra: started.append(extra) or dict(state='running')
        self.assertIsNone(runner.merge('Imp_B'))                # never scanned: its first scan takes it
        library.scan(self.game, self.cache, jobs=1, imported=self.imported)
        self.assertEqual(runner.merge('Imp_B'), dict(state='running'))
        self.assertEqual(started, [('--only', 'Imp_B', '--merge')])
        self.assertIsNone(library.LibraryRunner(self.cache, self.game).merge('Imp_B'))     # no library of imported maps
        command = library.LibraryRunner(self.cache, self.game, imported=self.imported).command(self.game, '--only', 'Imp_B', '--merge')
        self.assertEqual(command[-5:], ['--imported', str(self.imported), '--only', 'Imp_B', '--merge'])


class DonorTests(unittest.TestCase):
    """The donors and a donor's file with a scratch install and library of imported maps."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game, self.imported = self.root / 'game', self.root / 'Imported maps'
        self.cooked = library.cooked_of(self.game)
        self.cooked.mkdir(parents=True)
        (self.cooked / 'URB_One.upk').write_bytes(struct.pack('<IHH', 0x9E2A83C1, 845, 64))
        maps = mock.patch('installs.maps_text', return_value=RECORD % ('URB_One', 'URB_One'))
        maps.start()
        self.addCleanup(maps.stop)
        library_map(self.imported, 'Imp_A')
        library_map(self.imported, 'URB_One')           # (a name the install has: the install's stays)
        # Enemy Unknown's format: one converted for Enemy Within lends its pieces, one the import found unconverted not
        self.eu_map('EU_New')
        self.eu_map('EU_Old', unconverted=True)

    def eu_map(self, name, **fields):
        folder = library_map(self.imported, name)
        doc = json.loads((folder / 'map.json').read_text(encoding='utf-8'))
        (folder / 'map.json').write_text(json.dumps(dict(doc, licensee=59, **fields)), encoding='utf-8')
        return folder

    def test_a_map_of_enemy_unknowns_format_lends_once_converted(self):
        import map_sources
        note = map_sources.UNCONVERTED_NOTE + ' for Enemy Within (its buildings list no piece on their floors): ...'
        for entry, lends in ((dict(licensee=64), True), (dict(licensee=59), True), (dict(licensee=59, unconverted=False), True),
                             (dict(licensee=59, unconverted=True), False), (dict(licensee=59, notes=[note]), False),
                             (dict(licensee=59, notes=['Its records stream X.']), True), (dict(licensee=0), False)):
            self.assertEqual(library.lends(entry), lends, entry)

    def test_the_library_maps_are_donors_after_the_installs(self):
        self.assertEqual(library.donors(self.game), [('URB_One', 'base', self.cooked / 'URB_One.upk')])
        found = library.donors(self.game, self.imported)
        self.assertEqual(found, [('URB_One', 'base', self.cooked / 'URB_One.upk'),
                                 ('EU_New', 'base', self.imported / 'EU_New' / 'EU_New.upk'),
                                 ('Imp_A', 'base', self.imported / 'Imp_A' / 'Imp_A.upk')])
        # listed once for the library as it stands; a map imported or removed is seen
        with mock.patch.object(sys.modules[library.donors.__module__], '_list_donors', side_effect=AssertionError('listed again')):
            self.assertEqual(library.donors(self.game, self.imported), found)
        library_map(self.imported, 'Imp_B')
        self.assertEqual([n for n, _, _ in library.donors(self.game, self.imported)], ['URB_One', 'EU_New', 'Imp_A', 'Imp_B'])
        for f in (self.imported / 'Imp_A').iterdir():
            f.unlink()
        (self.imported / 'Imp_A').rmdir()
        self.assertEqual([n for n, _, _ in library.donors(self.game, self.imported)], ['URB_One', 'EU_New', 'Imp_B'])

    def test_a_donors_file_is_found_through_the_library_and_a_missing_one_said(self):
        shared = library.shared_for(self.imported)
        self.assertEqual(library.donor_path(self.game, 'imp_a', shared), self.imported / 'Imp_A' / 'Imp_A.upk')
        self.assertEqual(shared['caches'], self.cooked)     # (where its reader finds the game's texture caches)
        with self.assertRaises(ProjectError) as raised:
            library.donor_path(self.game, 'Imp_Gone', library.shared_for(self.imported))
        self.assertEqual(raised.exception.extra.get('code'), 'donor-missing')
        self.assertIn('neither the game install nor your imported maps', raised.exception.message)
        with self.assertRaises(ProjectError) as raised:
            library.donor_path(self.game, 'Imp_A', library.shared_for(None))
        self.assertIn('is not in the game install', raised.exception.message)

    def test_the_transplanter_finds_a_donor_in_the_library(self):
        sys.path.insert(0, str(HERE.parents[1] / 'bake'))
        import transplant
        self.assertEqual(transplant.donor_file(self.cooked, 'URB_ONE', self.imported), self.cooked / 'URB_One.upk')
        self.assertEqual(transplant.donor_file(self.cooked, 'imp_a', self.imported), self.imported / 'Imp_A' / 'Imp_A.upk')
        with self.assertRaises(transplant.DonorError) as raised:
            transplant.donor_file(self.cooked, 'Imp_A')
        self.assertEqual(raised.exception.code, 'no-donor')
        with self.assertRaisesRegex(transplant.DonorError, 'nor among the imported maps'):
            transplant.donor_file(self.cooked, 'Imp_Gone', self.imported)

    def test_a_removed_maps_piece_is_donor_missing_for_the_compiler(self):
        import piece_lookup
        cache = self.root / 'cache'
        library.write_index(cache, library.build_index([donor('URB_One', [piece('A_1')]),
                                                        imported(donor('Imp_Gone', [piece('B_1', mesh='Kit.Meshes.Only')]))]))
        target = dict(package='Imp_Gone', level='base', actor='TheWorld:PersistentLevel.B_1')
        with self.assertRaises(piece_lookup.LibraryError) as raised:
            piece_lookup.Library(cache, self.game, self.imported).record(target)
        self.assertEqual((raised.exception.code, str(raised.exception)),
                         ('donor-missing', 'neither the game install nor your imported maps have a map Imp_Gone, which B_1 comes from'))
        with self.assertRaises(piece_lookup.LibraryError) as raised:
            piece_lookup.Library(cache, self.game).effect(target)
        self.assertEqual((raised.exception.code, str(raised.exception)),
                         ('donor-missing', 'the game install has no map Imp_Gone, which B_1 comes from'))

    def test_the_index_is_out_of_date_for_a_map_imported_removed_or_replaced(self):
        index = library.build_index([dict(donor('URB_One', []), size=8, mtime=int((self.cooked / 'URB_One.upk').stat().st_mtime))])
        self.assertEqual(library.stale(index, self.game, self.imported), ([], ['EU_New', 'Imp_A']))
        path = self.imported / 'Imp_A' / 'Imp_A.upk'
        stat = path.stat()
        index['donors'].append(dict(package='Imp_A', role='base', sha256='0' * 64, size=stat.st_size, mtime=int(stat.st_mtime),
                                    pieces=0, effects=0, imported=True))
        self.assertEqual(library.stale(index, self.game, self.imported), ([], ['EU_New']))
        path.write_bytes(b'another map')
        self.assertEqual(library.stale(index, self.game, self.imported), (['Imp_A'], ['EU_New']))
        self.assertEqual(library.stale(index, self.game), (['Imp_A'], []))      # (a server without the library)


if __name__ == '__main__':
    unittest.main()
