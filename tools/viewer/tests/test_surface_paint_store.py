"""Ground strokes on disk. The browser uses the same valid and invalid fixtures."""
import json
from pathlib import Path
import tempfile
import unittest

import prefabs
import projects
from viewer_fixtures import ID, OTHER, document, prefab


def cases():
    return json.loads(Path(__file__).with_name('surface_paint_cases.json').read_bytes())


def saved(piece):
    return document(added=[dict(piece, id=OTHER)])


def library(piece):
    return prefab(pieces=[piece], groups=[], buildings=[], donors=[dict(package=piece['from']['package'])])


class PaintedStores(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.projects = projects.ProjectStore(Path(temp.name) / 'maps')
        self.prefabs = prefabs.PrefabStore(Path(temp.name) / 'prefabs')
        self.piece = cases()['piece']

    def test_round_trip_and_clear_last_stroke_in_draft(self):
        doc = saved(self.piece)
        self.projects.save(ID, doc, 0)
        self.assertEqual(self.projects.load(ID)['added'], doc['added'])
        draft = dict(schemaVersion=25, owner=OTHER, baseRevision=1, added=doc['added'], overrides=[])
        self.projects.save_recovery(ID, draft)
        self.assertEqual(self.projects.recovery(ID)['added'], doc['added'])
        doc['added'][0].pop('surfacePaint')
        self.projects.save_recovery(ID, draft)
        self.assertNotIn('surfacePaint', self.projects.recovery(ID)['added'][0])
        self.assertIn('surfacePaint', self.projects.load(ID)['added'][0])
        self.projects.save(ID, doc, 1, owner=OTHER)
        self.assertIsNone(self.projects.recovery(ID))
        self.assertNotIn('surfacePaint', self.projects.load(ID)['added'][0])

    def test_prefab_import_copy_and_draft(self):
        doc = library(self.piece)
        self.assertEqual(prefabs.validate(doc, ID), [])
        self.prefabs.import_file(doc)
        copy = self.prefabs.import_file(doc, 'copy')
        self.assertEqual(self.prefabs.load(copy['id'])['pieces'], [self.piece])
        state = dict(owner=OTHER, baseRevision=1, document=doc, nextSerial=2, envelope=None)
        self.prefabs.save_recovery(ID, state)
        self.assertEqual(self.prefabs.recovery(ID)['document']['pieces'], [self.piece])
        del doc['pieces'][0]['surfacePaint']
        self.prefabs.save_recovery(ID, state)
        self.assertNotIn('surfacePaint', self.prefabs.recovery(ID)['document']['pieces'][0])
        self.assertIn('surfacePaint', self.prefabs.load(copy['id'])['pieces'][0])

    def test_stale_save_direct_reads_and_drafts(self):
        for store, doc, previous in [(self.projects, saved(self.piece), 24), (self.prefabs, library(self.piece), 12)]:
            store.save(ID, doc, 0)
            old = dict(doc, schemaVersion=previous)
            with self.assertRaises(projects.ProjectError) as caught:
                store.save(ID, old, 1)
            self.assertTrue(caught.exception.extra['stale'])
            path = next(store.root.glob('*.json'))
            path.write_bytes(json.dumps(old).encode())
            with self.assertRaisesRegex(projects.ProjectError, 'Surface paint'):
                store.load(ID)
        with self.assertRaisesRegex(projects.ProjectError, 'Surface paint'):
            self.prefabs.import_file(dict(library(self.piece), schemaVersion=12))
        bad = dict(owner=OTHER, baseRevision=1, added=[self.piece], schemaVersion=24)
        with self.assertRaisesRegex(projects.ProjectError, 'Surface paint'):
            self.projects.save_recovery(ID, bad)
        self.projects._state_folder(ID)
        self.projects._draft_path(ID, OTHER).write_bytes(json.dumps(bad).encode())
        self.assertIsNone(self.projects.recovery(ID))

    def test_reject_malformed_records_before_saving(self):
        for keys, value in cases()['refused']:
            piece = cases()['piece']
            obj = piece
            for key in keys[:-1]:
                obj = obj[key]
            obj[keys[-1]] = value
            with self.subTest(keys=keys):
                with self.assertRaises(projects.ProjectError):
                    self.projects.save(ID, saved(piece), 0)
                with self.assertRaises(projects.ProjectError):
                    self.prefabs.import_file(library(piece))
        with self.assertRaises(projects.ProjectError):
            self.projects.save(ID, document(overrides=[self.piece]), 0)
        self.assertFalse(self.projects.root.exists())
        self.assertFalse(self.prefabs.root.exists())

    def test_document_aggregate_limit_keeps_previous_revision(self):
        doc = saved(self.piece)
        self.projects.save(ID, doc, 0)
        piece = doc['added'][0]
        surface = piece['surfacePaint']['surfaces'][0]
        surface['strokes'] = [surface['strokes'][0]] * 10_001
        doc['added'].append(dict(piece, id=ID, actor='Second'))
        with self.assertRaisesRegex(projects.ProjectError, '20000 strokes'):
            self.projects.save(ID, doc, 1)
        self.assertEqual(self.projects.load(ID)['revision'], 1)
