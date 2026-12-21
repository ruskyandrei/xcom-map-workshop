"""A package can change between an export reading it and the server publishing its generation."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalogue import IMPORT_RECEIPT, PackageDigests, import_key, load_catalogue, public_catalogue, with_install
from exports import ExportRunner
from viewer_fixtures import game_folder, library_map, library_record, made_up_map


class ExportFreshness(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache, self.game = self.root / 'cache', self.root / 'game'
        self.cache.mkdir()
        game_folder(self.game, b'')
        self.package = self.game / 'XEW/XComGame/CookedPCConsole/URB_Bar.upk'
        self.digests = PackageDigests(self.cache)

    def generation(self, data, version):
        sha = hashlib.sha256(data).hexdigest()
        name = self.package.stem
        folder = self.cache / name / f'{sha[:16]}-v{version}-map'
        folder.mkdir(parents=True)
        scene = dict(schemaVersion=1, name=name, scope='map', exporterVersion=version, source=dict(sha256=sha))
        (folder / 'scene.json').write_text(json.dumps(scene), encoding='utf-8')
        return folder

    def begin(self, imported=None, standalone=False):
        """Real files and catalogue. Pause the child after its read and finish synchronously in each test."""
        self.name = self.package.stem
        initial = self.package.read_bytes()
        self.old = self.generation(initial, 1)
        catalogue = load_catalogue(self.cache)
        if not standalone:
            installed = {self.name: dict(label=self.name, groups=[], missions=[], imported=bool(imported))}
            catalogue = with_install(catalogue, installed, lambda name: self.digests.digest(self.package))
        self.entry = catalogue['maps'][self.name]
        self.runner = ExportRunner(catalogue, self.cache, None if standalone else self.game, prune=True,
                                   digests=None if standalone else self.digests, imported=imported)
        if standalone:
            self.runner.package = lambda name: self.package
        self.tree = Mock()
        self.tree.proc.wait.return_value = 0
        with patch('exports.procs.launch', return_value=self.tree) as launch, patch('exports.threading.Thread'):
            self.runner.start(self.name, prepare=True, owner='test')
        self.command = launch.call_args.args[0]
        self.assertEqual(self.command[self.command.index('export') + 1], str(self.package))
        self.job = self.runner.job
        self.new = self.generation(initial, 2)
        if imported:
            (self.new / IMPORT_RECEIPT).write_text(import_key(self.job['source']), encoding='ascii')
        self.tree.proc.stdout = io.StringIO(json.dumps(dict(folder=str(self.new)), indent=2))

    def finish(self):
        self.runner._follow(self.job, self.tree)
        self.tree.close.assert_called_once()
        return self.runner.status(self.name)

    def test_a_changed_package_needs_its_own_export(self):
        self.begin()
        self.package.write_bytes(b'replacement')
        status = self.finish()
        self.assertEqual((status['state'], status['ready']), ('failed', False))
        self.assertIn('changed', status['error'].lower())
        self.assertTrue(self.old.is_dir())
        self.runner.recheck()
        self.assertIsNone(self.entry['root'])
        self.assertFalse(public_catalogue(self.runner.catalogue)['maps'][0]['ready'])
        self.package.write_bytes(b'bar')
        self.runner.recheck()
        self.assertEqual(self.entry['root'], self.new)
        self.assertEqual(self.runner.status(self.name)['state'], 'ready')

    def test_a_changed_package_with_a_generation_selects_that_one(self):
        current = self.generation(b'replacement', 1)
        self.begin()
        self.package.write_bytes(b'replacement')
        status = self.finish()
        self.assertEqual(self.entry['root'], current)
        self.assertTrue(status['ready'])
        self.assertEqual((status['state'], self.job['folder']), ('ready', str(current)))
        self.assertEqual(self.entry['packageDigest'], self.digests.digest(self.package)[0])
        self.assertTrue(self.old.is_dir())
        self.runner.recheck()
        self.assertEqual(self.entry['root'], current)

    def test_a_transient_digest_failure_is_retried_by_the_next_listing(self):
        self.begin()
        with patch.object(self.digests, 'digest', side_effect=OSError('file held')):
            status = self.finish()
        self.assertEqual((status['state'], status['ready']), ('failed', False))
        self.assertTrue(self.old.is_dir())
        self.runner.recheck()
        self.assertEqual(self.entry['root'], self.new)
        self.assertEqual(self.entry['packageStamp'], self.digests.stamp(self.package))
        self.assertEqual(self.runner.status(self.name)['state'], 'ready')

    def test_cancelling_during_the_first_digest_starts_no_child(self):
        name = self.package.stem
        entry = dict(id=name, ready=False)
        runner = ExportRunner(dict(maps={name: entry}), self.cache, self.game, digests=self.digests)

        def cancel(path):
            self.assertFalse(runner.lock.locked())
            self.assertEqual(runner.running(), name)
            runner.cancel_owned('test')
            return PackageDigests().digest(path)

        with patch.object(self.digests, 'digest', side_effect=cancel), patch('exports.procs.launch') as launch:
            result = runner.start(name, owner='test')
        launch.assert_not_called()
        self.assertEqual(result['state'], 'failed')
        self.assertIsNone(runner.running())

    def test_an_import_uses_one_source_lookup_for_the_package_and_arguments(self):
        import map_sources

        imported = self.root / 'Imported'
        folder = library_map(imported, 'Place')
        self.package = folder / 'Place.upk'
        with patch.object(map_sources, 'library_entry', wraps=map_sources.library_entry) as get:
            self.begin(imported=imported)
        get.assert_called_once_with(imported, 'Place')
        self.assertEqual(self.finish()['state'], 'ready')

    def test_a_changed_import_record_invalidates_an_unchanged_package(self):
        imported = self.root / 'Imported'
        folder = library_map(imported, 'Place', records=[library_record('Place')])
        self.package = folder / 'Place.upk'
        self.begin(imported=imported)
        self.assertEqual(self.command[-4:], ['--records', str(folder / 'map.json'), '--game', str(self.game)])
        library_map(imported, 'Place', records=[library_record('Place', streams=('NewStream',))])
        status = self.finish()
        self.assertEqual((status['state'], status['ready']), ('failed', False))
        self.runner.recheck()
        self.assertIsNone(self.entry['root'])
        self.assertTrue(self.old.is_dir())

    def test_reimport_requires_current_missions_on_listing_restart_and_pinned_build(self):
        import compiler
        import export
        import map_import
        import viewer

        imported = self.root / 'Imported'
        source = self.root / 'Place.upk'
        source.write_bytes(made_up_map()[0])
        records = self.root / 'DefaultMaps.ini'
        records.write_text(library_record('Place', streams=()), encoding='ascii')
        entry = map_import.import_map(source, {}, self.game, imported)
        binding = dict(source=dict(map='Place', sha256=entry['sha256'], exporterVersion=export.EXPORT_VERSION))

        def restart():
            catalogue, runner = viewer.install_catalogue(load_catalogue(self.cache), self.cache,
                                                          dict(game=self.game), imported=imported)
            service = map_import.Imports(viewer.Live(catalogue, runner), imported)
            service.game = lambda: self.game
            return service, catalogue['maps'].get('Place')

        def prepare():
            import map_sources
            path = imported / 'Place' / 'map.json'
            return export.export_map(entry['package'], self.cache, 'map', records=map_sources.records_file(path),
                                     game=self.game, records_path=path)[0]

        old = prepare()
        service, row = restart()
        self.assertEqual(row['root'], old)
        service.remove('place')
        self.assertTrue(service.start(dict(file=str(source)))['map']['ready'])
        service.remove('PLACE')
        service, hidden = restart()
        self.assertIsNone(hidden)
        request = dict(file=str(source))
        request['preview'] = service.read(request)['preview']
        self.assertTrue(service.start(request)['map']['ready'])
        service.remove('Place')
        records.write_text(library_record('Place', mission='eMission_TerrorSite', streams=()), encoding='ascii')
        answer = service.start(dict(file=str(source)))['map']
        self.assertEqual(answer['missions'][0]['type'], 'TerrorSite')
        self.assertFalse(answer['ready'])
        self.assertFalse(restart()[1]['ready'])
        with self.assertRaises(compiler.ExportMissing):
            compiler.find_export(self.cache, binding, game=self.game, imported=imported)
        new = prepare()
        service, row = restart()
        self.assertEqual(row['root'], new)
        selected, data = compiler.find_export(self.cache, binding, game=self.game, imported=imported)
        self.assertEqual((selected, data['missions'][0]['type']), (new / 'scene.json', 'TerrorSite'))
        sidecar = imported / 'Place' / 'map.json'
        original = sidecar.read_bytes()
        changed = dict(json.loads(original), records=[library_record('Place', streams=())])
        sidecar.write_text(json.dumps(changed), encoding='utf-8')
        service.live.exports.recheck()
        self.assertEqual((row['root'], row['missions'][0]['type']), (old, 'Abduction'))
        changed['records'] = [library_record('Place', streams=(), display='A different place')]
        sidecar.write_text(json.dumps(changed), encoding='utf-8')
        service.live.exports.recheck()
        self.assertEqual((row['ready'], row['missions'][0]['type'], row['groups']), (False, 'Abduction', ['abduction']))
        self.assertEqual(row['missions'][0]['display'], 'A different place')
        sidecar.write_bytes(original)
        service.live.exports.recheck()
        self.assertEqual((row['ready'], row['missions'][0]['type']), (True, 'TerrorSite'))
        # A legacy generation without evidence cannot be used for this import.
        (new / IMPORT_RECEIPT).unlink()
        self.assertFalse(restart()[1]['ready'])

    def test_record_order_and_stream_and_texture_sources_belong_to_the_receipt(self):
        imported = self.root / 'Imported'
        records = [library_record('Place', streams=('Local',)), library_record('Place', mission='eMission_TerrorSite')]
        folder = library_map(imported, 'Place', records=records, streams=['Local'])
        self.package = folder / 'Place.upk'
        self.begin(imported=imported)
        self.assertEqual(self.finish()['state'], 'ready')
        intro = self.game / 'XEW/XComGame/CookedPCConsole/CIN_DropshipIntros.upk'
        original = intro.read_bytes()
        intro.write_bytes(b'changed game stream')
        self.runner.recheck()
        self.assertFalse(self.entry['ready'])
        intro.write_bytes(original)
        self.runner.recheck()
        self.assertTrue(self.entry['ready'])
        (folder / 'Local.upk').write_bytes(b'new stream')
        self.runner.recheck()
        self.assertFalse(self.entry['ready'])
        (folder / 'Local.upk').write_bytes(b'Local')
        self.runner.recheck()
        self.assertTrue(self.entry['ready'])
        (folder / 'Local.tfc').write_bytes(b'other')
        self.runner.recheck()
        self.assertFalse(self.entry['ready'])
        (folder / 'Local.tfc').unlink()
        library_map(imported, 'Place', records=records[::-1], streams=['Local'])
        self.runner.recheck()
        self.assertFalse(self.entry['ready'])

    def test_an_import_with_changed_records_cannot_publish_a_new_generation_for_a_restart(self):
        import export
        import map_sources

        imported = self.root / 'Imported'
        folder = library_map(imported, 'Place', data=made_up_map()[0], records=[library_record('Place', streams=())])
        path = folder / 'map.json'
        package = folder / 'Place.upk'
        records = map_sources.records_file(path)
        old, _ = export.export_map(package, self.cache, 'map', records=records, records_path=path, game=self.game)
        before = (old / 'scene.json').read_bytes()
        stale = [library_record('Place', streams=('NewStream',))]
        with self.assertRaisesRegex(ValueError, 'records changed'):
            export.export_map(package, self.cache, 'map', records=stale, records_path=path, game=self.game)
        self.assertEqual(load_catalogue(self.cache)['maps']['Place']['root'], old)
        self.assertEqual((old / 'scene.json').read_bytes(), before)
        self.assertEqual(list(old.parent.iterdir()), [old])

    def test_a_companion_changed_during_export_is_not_published(self):
        import export
        import map_sources
        imported = self.root / 'Imported'
        folder = library_map(imported, 'Place', data=made_up_map()[0], records=[library_record('Place', streams=())])
        path = folder / 'map.json'
        records = map_sources.records_file(path)
        def replace_companion(*args):
            (folder / 'Loose.tfc').write_bytes(b'changed')
            return records
        with patch.object(map_sources, 'records_file', side_effect=replace_companion):
            with self.assertRaisesRegex(ValueError, 'companion'):
                export.export_map(folder / 'Place.upk', self.cache, 'map', records=records,
                                  records_path=path, game=self.game)
        self.assertFalse(list((self.cache / 'Place').iterdir()))

    def test_a_superseded_job_cannot_publish_or_prune(self):
        self.begin()
        self.runner.job = dict(self.job)
        self.finish()
        self.assertEqual(self.entry['root'], self.old)
        self.assertTrue(self.old.is_dir())

    def test_replacing_a_catalogue_entry_during_export_leaves_its_new_owner_in_control(self):
        self.begin()
        replacement = dict(self.entry, root=None, ready=False)
        self.runner.catalogue['maps'][self.name] = replacement
        self.assertEqual(self.finish()['state'], 'failed')
        self.assertIsNone(replacement['root'])
        self.assertTrue(self.old.is_dir())

    def test_cancellation_wins_even_if_the_export_wrote_a_generation(self):
        self.begin()
        self.runner.cancel_owned('test')
        status = self.finish()
        self.assertEqual((status['state'], self.entry['root']), ('failed', self.old))
        self.assertTrue(self.old.is_dir())

    def test_an_unchanged_source_switches_generations_then_prunes(self):
        self.begin()
        self.assertEqual(self.finish()['state'], 'ready')
        self.assertEqual(self.entry['root'], self.new)
        self.assertFalse(self.old.exists())
        self.package.write_bytes(b'replacement')
        self.runner.recheck()
        self.assertEqual(self.runner.status(self.name)['state'], 'idle')

    def test_a_standalone_export_needs_no_install_or_stamp(self):
        self.begin(standalone=True)
        self.assertEqual(self.finish()['state'], 'ready')
        self.runner.recheck()
        self.assertEqual(self.entry['root'], self.new)
        self.assertIsNone(self.entry['packageStamp'])
        self.assertEqual(load_catalogue(self.new)['maps'][self.name]['root'], self.new)
