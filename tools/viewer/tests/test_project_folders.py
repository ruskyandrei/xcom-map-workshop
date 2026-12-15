"""The same library behind the file picker, manager, builds and agent."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atomic_files
import manager
import outputnames
import pictures
from prefabs import PrefabStore
from project_folders import change
from projects import ProjectError, ProjectStore
from viewer_fixtures import ID, OTHER, document, png


class FolderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'projects'
        self.store = ProjectStore(self.root)
        self.act('create', name='First')
        self.act('create', name='Second')

    def act(self, action, **fields):
        return change(self.store, dict(action=action, apply=True, **fields))

    def move(self, key, dest):
        row = next(p for p in self.store.list() if p['id'] == key)
        return dict(id=key, path=row['path'], revision=row['revision'], to=dest)

    def test_folders_follow_explorer_and_save_in_place(self):
        s = self.store
        s.save(ID, document(), 0, folder='First')
        s.save_recovery(ID, dict(baseRevision=1, overrides=[], added=[]))
        s.save(OTHER, document(OTHER), 0, folder='Second')
        self.assertEqual(s.path(OTHER).name, s.path(ID).name)
        target = self.root / 'First' / 'Deeper'
        target.mkdir()
        s.path(ID).rename(target / 'From Explorer.json')
        self.assertEqual(s.capture(ID)[3].parent, target)
        with self.assertRaises(ProjectError):
            s.save(ID, document(), 1, folder='First')
        s.save(ID, document(), 1)
        self.assertEqual(s.path(ID), target / 'Bar remix.json')
        self.assertEqual(s.load(ID)['revision'], 2)
        self.assertTrue(s.recovery(ID))
        self.assertTrue((self.root / '.workshop' / ID / 'project.prev.json').is_file())
        (self.root / 'packs').mkdir()
        (self.root / 'packs/record.json').write_bytes(b'{}')
        (target / 'broken.json').write_bytes(b'{')
        (self.root / 'copy.json').write_bytes(s.path(ID).read_bytes())
        listing = {p['path']: p for p in s.list()}
        self.assertEqual(s.folders, ['First', 'First/Deeper', 'Second'])
        self.assertIn('error', listing['First/Deeper/broken.json'])
        self.assertIn('copy', listing['copy.json']['error'])
        self.assertEqual(len(listing), 4)
        self.assertEqual(len(PrefabStore(self.root).list()), 1)

    def test_move_keeps_contents_picture_time_and_undo_verifies_bytes(self):
        data = png()
        s = self.store
        s.save(ID, document(), 0)
        doc = s.load(ID)
        doc['picture'] = dict(sha256=pictures.sha256(data))
        s._write(s.path(ID), doc)
        path = s.path(ID)
        pictures.beside(path).write_bytes(data)
        content, modified = path.read_bytes(), path.stat().st_mtime_ns
        req = self.move(ID, 'First')
        result = self.act('move', moves=[req])
        self.assertEqual(s.capture(ID)[1], content)
        self.assertEqual(s.path(ID).stat().st_mtime_ns, modified)
        self.assertEqual(pictures.beside(s.path(ID)).read_bytes(), data)
        with self.assertRaises(ProjectError): self.act('move', moves=[req])
        reverse = self.act('move', moves=result['undo'])
        self.assertEqual(pictures.beside(path).read_bytes(), data)
        path.write_bytes(content + b' ')
        with self.assertRaises(ProjectError): self.act('move', moves=reverse['undo'])
        self.assertTrue(path.exists())

    def test_preflight_and_partial_failure_restore_originals(self):
        s = self.store
        s.save(ID, document(), 0)
        s.save(OTHER, document(OTHER, name='Station'), 0)
        moves = [self.move(k, 'First') for k in (ID, OTHER)]
        obstacle = self.root / 'First/STATION.json'
        obstacle.write_bytes(b'{}')
        with self.assertRaises(ProjectError): self.act('move', moves=moves)
        self.assertEqual(obstacle.read_bytes(), b'{}')
        self.assertEqual(s.path(ID).parent, self.root)
        obstacle.unlink()
        move = atomic_files.move_new
        def fail_second(source, target):
            if source.name == 'Station.json': raise PermissionError('held')
            move(source, target)
        with patch.object(atomic_files, 'move_new', side_effect=fail_second):
            with self.assertRaises(ProjectError): self.act('move', moves=moves)
        self.assertTrue(all(s.path(k).parent == self.root for k in (ID, OTHER)))
        self.assertFalse(list((self.root / 'First').iterdir()))

    def test_remove_only_known_files(self):
        self.store.save(ID, document(), 0, folder='First')
        self.act('rename', folder='First', name='Spring')
        moves = [self.move(ID, '')]
        extra = self.root / 'Spring' / 'notes.txt'
        extra.write_bytes(b'test')
        with self.assertRaises(ProjectError): self.act('remove', folder='Spring', moves=moves)
        self.assertEqual(extra.read_bytes(), b'test')
        extra.unlink()
        with self.assertRaises(ProjectError): self.act('remove', folder='Spring', moves=[])
        self.act('remove', folder='Spring', moves=moves)
        self.assertEqual(self.store.path(ID).parent, self.root)
        self.assertFalse(extra.parent.exists())

    @unittest.skipUnless(os.name == 'nt', 'Windows case-insensitive folder names')
    def test_case_only_rename_changes_spelling_and_preserves_selection(self):
        self.store.save(ID, document(), 0, folder='First')
        self.act('rename', folder='First', name='FIRST')
        self.assertEqual(self.store.list()[0]['path'], 'FIRST/Bar remix.json')
        with self.assertRaises(ProjectError): self.act('rename', folder='FIRST', name='second')

    def test_unreadable_folder_warns_and_does_not_hide_the_rest(self):
        self.store.save(ID, document(), 0, folder='Second')
        original = Path.iterdir
        def read(path):
            if path == self.root / 'First': raise PermissionError('access denied')
            return original(path)
        with patch.object(Path, 'iterdir', read):
            self.assertEqual(self.store.list()[0]['id'], ID)
            self.assertIn('First', self.store.folder_warnings[0])
            with self.assertRaises(OSError): self.store.claimed()

    def test_bad_targets_and_changed_preview(self):
        s = self.store
        for name in ('first', 'PackS', '.workshop', '..', '.', 'C:', '../escape', 'a/b', 'aux', 'nul.txt', 'bad.', 'bad '):
            with self.subTest(name=name), self.assertRaises(ProjectError): self.act('create', name=name)
        for folder in ('../escape', 'packs', '.workshop', str(self.root), 'First/..', 'missing'):
            with self.subTest(folder=folder), self.assertRaises(ProjectError): s.save(ID, document(), 0, folder=folder)
        proposed = s.preview_file('Bar remix', None, 'First')
        other = self.root / proposed
        other.write_bytes(b'{}')
        with self.assertRaises(ProjectError): s.save(ID, document(), 0, folder='First', expected_path=proposed)
        self.assertEqual(other.read_bytes(), b'{}')

    def test_no_links_in_listing_or_cached_lookups(self):
        s = self.store
        s.save(ID, document(), 0, folder='First')
        (self.root / 'First').rename(self.root.parent / 'outside')
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(self.root.parent / 'outside'), str(self.root / 'First'))
        else:
            os.symlink(self.root.parent / 'outside', self.root / 'First', target_is_directory=True)
        with self.assertRaises(ProjectError): s.path(ID)
        self.assertEqual(s.list(), [])
        with self.assertRaises(ProjectError): s.save(OTHER, document(OTHER), 0, folder='First')

    def test_flat_export_keeps_both_files_and_claims_cover_all_folders(self):
        s = self.store
        for key, folder, colour in [(ID, 'First', (90, 120, 60)), (OTHER, 'Second', (60, 100, 70))]:
            s.save(key, document(key, output=dict(shipAs=folder, patch=folder + '_Patch')), 0, folder=folder)
            digest = pictures.save_picture(s, key, png(colour=colour))['sha256']
            s.save(key, dict(s.load(key), picture=dict(sha256=digest)), 1)
        for source in (s, self.root):
            names = outputnames.Claims(source)
            self.assertIn('first', names.held)
            self.assertIn('second', names.held)
        parts = [dict(id=key, name='Bar remix', revision=2) for key in (ID, OTHER)]
        records, files = manager._project_files(s, dict(projectFiles=True), parts)
        self.assertEqual(set(files), {'Bar remix.json', 'Bar remix (2).json', 'Bar remix.picture.png', 'Bar remix (2).picture.png'})
        for record in records:
            self.assertEqual(files[record['file']], s.path(record['id']).read_bytes())
            self.assertEqual(pictures.sha256(files[record['picture']]), pictures.named(s.load(record['id'])))
