"""The worker consumes verified copies, shares reads and revokes stale answers."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import viewer
import installs
from tactical_preview import Preview, Grid
from tactical_source import ProjectError


class PreviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = dict(map='Base', sha256='b' * 64, exporterVersion=viewer.EXPORT_VERSION)
        self.document = dict(id='a', revision=2, source=self.source, output=dict(shipAs='Yard'))
        self.save = b'project'
        folder = self.root / 'Yard'
        self.path = folder / 'CookedPCConsole/Yard.upk'
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'grid')
        manifest = dict(schema=installs.PACKAGE_SCHEMA, source=self.source, variant='Yard', quick=True,
                        buildId='built', project=dict(id='a', revision=2, sha256=self.capture('a')[2]),
                        files={'CookedPCConsole/Yard.upk': installs.sha256(self.path)})
        (folder / 'manifest.json').write_bytes(json.dumps(manifest).encode())
        self.service = Preview(self, self.root, None)
        self.addCleanup(self.close)

    def close(self):
        self.service.worker.shutdown()
        if self.service.timer:
            self.service.timer.cancel()

    def capture(self, key):
        return self.document, self.save, hashlib.sha256(self.save).hexdigest(), self.path

    def prepare(self):
        job = self.service.submit(dict(project='a', revision=2))['job']
        for _ in range(300):
            status = self.service.status(job)
            if status['state'] in ('failed', 'ready'):
                return status
            time.sleep(.01)
        self.fail('preview did not complete')

    def test_independent_leases_and_replacement(self):
        with patch.object(Grid, 'read') as read:
            read.return_value.flags = read.return_value.floors = {}
            a, b = self.prepare(), self.prepare()
            self.assertEqual('ready', a['state'], a)
            self.assertEqual(1, read.call_count)
            self.service.release(a['job'])
            self.service.current(b['snapshot'])
            self.assertEqual(b'grid', self.path.read_bytes())
            self.path.write_bytes(b'changed')
            with self.assertRaises(ProjectError):
                self.service.current(b['snapshot'])
            self.assertEqual('failed', self.prepare()['state'])

    def test_ready_heartbeat_checks_the_saved_bytes_once_without_recounting_the_grid(self):
        with patch.object(Grid, 'read') as read:
            grid = read.return_value
            grid.flags = grid.floors = {}
            grid.summary.return_value = dict(stops=3)
            ready = self.prepare()
            path = ['jobs', ready['job']]
            with patch.object(self, 'capture', wraps=self.capture) as capture:
                status = self.service.handle('GET', path, None)
                capture.assert_called_once_with('a')
            self.assertEqual(status['snapshot'], ready['snapshot'])
            self.assertEqual(status['grid'], dict(stops=3))
            grid.summary.assert_called_once_with()
            self.save = b'changed elsewhere'
            with self.assertRaises(ProjectError): self.service.handle('GET', path, None)
            self.assertNotIn(ready['snapshot'], self.service.snapshots)

    def test_releasing_a_scan_keeps_the_parent_grid(self):
        with patch.object(Grid, 'read') as read:
            read.return_value.flags = read.return_value.floors = {}
            snapshot = self.prepare()['snapshot']
            with patch('tactical_preview.query', return_value=dict(tiles=[])):
                job = self.service.handle('POST', ['query'], dict(op='scan', snapshot=snapshot))['job']
                self.service.worker.submit(lambda: None).result()
                self.assertEqual('ready', self.service.status(job)['state'])
                self.service.release(job)
                self.assertIs(read.return_value, self.service.current(snapshot)[1])

    def test_cached_pair_is_bound_to_its_inputs_and_saved_bytes(self):
        with patch.object(Grid, 'read') as read:
            read.return_value.flags = read.return_value.floors = {}
            snapshot = self.prepare()['snapshot']
            q = {'op':'pair', 'snapshot':snapshot, 'from':[1,2,0], 'to':[5,6,0]}
            with patch('tactical_preview.query', return_value=dict(los='blocked')) as pair:
                self.service.answer(q)
                again = self.service.answer(dict(q, requestId=123))
                self.assertEqual(123, again['requestId'])
                self.assertEqual(1, pair.call_count)
                self.service.answer(dict(q, occupied=[1,3,0]))
                self.assertEqual(2, pair.call_count)
                self.save = b'updated'
                with self.assertRaises(ProjectError):
                    self.service.answer(q)
                self.assertFalse(self.service.answers)

    def test_save_during_decode(self):
        def decode(path):
            self.assertNotEqual(path, self.path)
            self.assertEqual(b'grid', path.read_bytes())
            self.save = b'new'
            return type('Stub', (), dict(flags={}, floors={}))()
        with patch.object(Grid, 'read', decode):
            self.assertEqual(409, self.prepare()['status'])

    def test_original_must_match_the_export(self):
        from tactical_source import Original
        from types import SimpleNamespace
        digest = installs.sha256(self.path)
        entry = dict(scope='map', root=self.root, priority=[viewer.EXPORT_VERSION], sha256=digest)
        live = SimpleNamespace(catalogue={'maps':{'Yard':entry}}, exports=SimpleNamespace(package=lambda key:self.path))
        original = Original(live, dict(original='Yard', sha256=digest, mission='0'))
        original.read(self.root / 'copy.upk')
        self.path.write_bytes(b'other')
        with self.assertRaises(ProjectError):
            original.check()

    def test_no_paths_or_arbitrary_packages(self):
        self.assertIn('tactical', viewer.Handler.ROUTES['POST'])
        with self.assertRaises(ValueError):
            from tactical_source import Source
            Source(self, self.root, None, dict(project='a', revision=2, path='elsewhere'))
