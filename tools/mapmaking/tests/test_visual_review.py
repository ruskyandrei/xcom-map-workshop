import unittest
import uuid
from unittest.mock import Mock

import mapmaking_fixtures
import visual_review
import edit_fixtures as ef
import copy
import projects
from command_results import Stop


class Snapshots(mapmaking_fixtures.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.store = projects.ProjectStore(self.ws.projects)
        self.client = Mock()
        self.client.post.return_value = dict(output=dict(shipAs='TempReview', patch='patch_tempreview'))
        self.client.save_project.side_effect = self.store.save

    def test_disposable_older_and_current_sides_leave_no_state_even_after_failure(self):
        old = dict(ef.project_document(str(uuid.uuid4())), schemaVersion=22, revision=3)
        original = copy.deepcopy(old)
        for i, side in enumerate([old, dict(old, schemaVersion=projects.SCHEMA_VERSION)]):
            with self.assertRaisesRegex(RuntimeError, 'page failed'):
                with visual_review.snapshot(self.ws, self.client, ef.MAP, side) as pid:
                    self.assertNotEqual(pid, old['id'])
                    staged = self.store.load(pid)
                    self.assertEqual(staged['schemaVersion'], side['schemaVersion'])
                    self.assertEqual(staged['added'], side['added'])
                    self.assertNotIn('picture', staged)
                    self.assertEqual(self.client.save_project.call_count, i)
                    self.store.state(pid).mkdir(parents=True, exist_ok=True)
                    raise RuntimeError('page failed')
            self.assertFalse(self.store.state(pid).exists())
            self.assertEqual(list(self.ws.projects.glob('*.json')), [])
        self.assertEqual(old, original)

    def test_future_schema_refused_before_staging(self):
        doc = dict(ef.project_document(str(uuid.uuid4())), schemaVersion=projects.SCHEMA_VERSION + 1)
        with self.assertRaises(Stop):
            with visual_review.snapshot(self.ws, self.client, ef.MAP, doc):
                self.fail('unreadable side opened')
        self.client.save_project.assert_not_called()
        self.assertEqual(list(self.ws.projects.glob('*.json')), [])

    def test_save_losing_its_answer_still_removes_only_the_temporary_copy(self):
        doc = ef.project_document(str(uuid.uuid4()))
        doc.pop('picture', None)
        self.store.save(doc['id'], doc, 0)
        original = self.store.capture(doc['id'])[1]

        def lost(*args):
            self.store.save(*args)
            raise ConnectionError('lost reply')
        self.client.save_project.side_effect = lost
        with self.assertRaises(ConnectionError):
            with visual_review.snapshot(self.ws, self.client, ef.MAP, doc):
                self.fail('save did not answer')
        self.assertEqual(self.store.capture(doc['id'])[1], original)
        self.assertEqual(len(list(self.ws.projects.glob('*.json'))), 1)


class Pairs(unittest.TestCase):
    def test_movement_and_cover(self):
        first = dict(tiles=[[1, 1, 0, 1, True, 0, []], [2, 2, 0, 0, True, 0, []]])
        other = copy.deepcopy(first)
        other['tiles'][0][3] = 2
        other['tiles'][1][-1] = [[2, 3, 0, "step"]]
        self.assertEqual([(t['cover'], t['movement']) for t in visual_review.tile_changes(first, other)],
                         [(True, False), (False, True)])
        self.assertEqual(visual_review.tile_changes(first, first), [])

    def test_changed_positions(self):
        before = dict(added=[dict(actor='Crate_copy1', id='one', location=[3, 4, 5])])
        after = copy.deepcopy(before)
        after['added'][0]['location'][0] = 4.25
        self.assertEqual(visual_review.positions(None, before, after),
                         [dict(target='added:one', before=[3, 4, 5], after=[4.25, 4, 5])])
