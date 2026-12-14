"""A publish or put to the user's editor cut short, and what finishes or settles it (project_patch.py's Transfer and
recover), against two real editor servers on a made-up game, a proxy in front of the user's editor losing, refusing
or holding the requests a test names. Each case is judged by what the user's editor holds afterwards (documents,
pictures, the files of its store), the requests that reached it and what the workspace keeps, not by an exit code
alone. No request goes to the main editor's port, and no build is started."""
import json
import os
import subprocess
import sys
import unittest
from unittest import mock
import uuid

import mapmaking_fixtures as fx
import patch_fixtures as pf
from map_runs import MapFolder, read_json
import patch_ops
import project_patch

MAPMAKER = fx.HERE.parent / 'mapmaker.py'


class Recovery(pf.Steps, pf.TwoEditors):
    # ---- helpers ------------------------------------------------------------------------------------------------------
    def project_path(self, project_id):
        return '/projects/%s/project.json' % project_id

    def picture_path(self, project_id):
        return '/projects/%s/picture.png' % project_id

    def pending(self, key):
        path = MapFolder(self.ws, key).published / 'pending.json'
        return read_json(path) if path.is_file() else None

    def transfer_root(self, key, operation):
        return MapFolder(self.ws, key).published / 'transfers' / operation

    def no_build(self, proxy):
        self.assertEqual([c for c in proxy.calls if '/build' in c[1]], [])

    def cut_short_publish(self, name):
        """A publish whose picture the editor refuses after the first save: (key, id, the answer, the working copy's
        bytes as it began, the editor's first save)."""
        key, project_id = self.made_here('%s %s' % (name, uuid.uuid4().hex[:6]))
        work = project_patch.Copy(self.ws, project_id).data
        proxy = self.proxy()
        proxy.rule('PUT', self.picture_path(project_id), 'refuse', status=500)
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code']), (1, 'partial'), answer)
        self.no_build(proxy)
        first = self.editor.project(project_id)
        self.assertEqual((first['revision'], first.get('picture')), (1, None))      # made, without its picture: never undone
        return key, project_id, answer, work, first

    def test_a_partial_publish_says_what_is_held_and_names_the_recovery(self):
        key, project_id, answer, work, first = self.cut_short_publish('Said')
        self.assertEqual(answer['data']['outcome'], 'partial')
        self.assertIn('revision 1, without its picture', answer['summary'])
        self.assertEqual(answer['next'].split(' (')[0], 'mapmaker recover %s --editor %s' % (key, answer['data']['editor']))
        self.assertNotIn('put', answer['next'])
        self.assertEqual(self.pending(key)['phase'], 'first-saved')

    def recover(self, key, url, *more):
        return self.mm('recover', key, '--editor', url, *more)

    def in_new_process(self, *argv):
        """mapmaker run in a process of its own (what a later session runs): (exit status, its JSON answer)."""
        done = subprocess.run([sys.executable, '-B', str(MAPMAKER), '--json', '--workspace', str(self.ws.root)] + [str(a) for a in argv],
                              capture_output=True, text=True, encoding='utf-8', timeout=300, env=dict(os.environ))
        return done.returncode, json.loads(done.stdout)

    # ---- KB-78: a picture refused after the first save ------------------------------------------------------------------
    def test_the_old_advice_after_a_partial_publish_keeps_the_users_later_save(self):
        key, project_id, answer, work, first = self.cut_short_publish('Partial')
        users = self.by_hand(project_id)                    # the crate moved off the grid, a mission added: revision 2
        before = self.editor_files()
        # what the old answer advised: fetch the id into the key, then put the copy back with its picture
        fetched = self.mm('fetch', project_id, '--editor', self.editor_url, '--key', key)
        put = self.mm('put', key, '--editor', self.editor_url, '--picture', '--apply')
        now = self.editor.project(project_id)
        self.assertEqual((now['revision'], self.crate(now)['location'], now['missions']),
                         (2, [109.37, 189.5, 0], [dict(record=0), dict(kind='TerrorSite')]), (fetched, put))
        self.assertEqual(now, users)
        self.assertEqual(self.editor_files(), before)       # nothing written: the copy is the user's save now
        self.assertEqual(fetched[0], 0, fetched)
        self.assertIn('transfer-superseded', self.codes(fetched[1]))
        self.assertEqual(put[0], 0, put)
        # the copy the publish began from is kept apart, byte for byte; the working copy is the user's save, never the
        # old copy given the new revision
        folder = MapFolder(self.ws, key)
        kept = [p for p in (folder.published / 'transfers').glob('*/candidate.json')]
        self.assertEqual([p.read_bytes() for p in kept], [work])
        copy = project_patch.Copy(self.ws, project_id)
        self.assertTrue(patch_ops.same_content(copy.document, users))
        self.assertEqual(folder.record()['copy']['base'], 2)
        self.assertIsNone(self.pending(key))

    def test_recover_stops_on_a_later_save_with_the_users_save_and_the_candidate_kept_apart(self):
        key, project_id, answer, work, first = self.cut_short_publish('Stopped')
        operation = answer['data']['transfer']
        users = self.by_hand(project_id)
        before = self.editor_files()
        proxy = self.proxy()
        for more in ((), ('--apply',)):
            code, answer = self.recover(key, proxy.url, *more)
            self.assertEqual((code, answer['data']['code']), (3, 'moved'), answer)
            self.assertIn('editor-missions', self.codes(answer))
            self.assertTrue(answer['next'].startswith('mapmaker fetch --from-key %s --editor %s ' % (key, proxy.url)), answer['next'])
        self.assertEqual(proxy.writes(), [])
        self.assertEqual(self.editor_files(), before)
        root = self.transfer_root(key, operation)
        self.assertEqual(read_json(root / 'editor-2.json'), users)                  # the user's save
        self.assertEqual((root / 'candidate.json').read_bytes(), work)              # the copy the publish began from
        self.assertIn('picture', read_json(root / 'final.json'))                    # what it was to save, apart from both
        self.assertEqual(project_patch.Copy(self.ws, project_id).data, work)        # the working copy untouched
        self.assertEqual(self.pending(key)['phase'], 'first-saved')                 # still under way: nothing assumed

    def test_recover_sets_the_picture_on_the_first_save_alone_and_then_has_nothing_to_do(self):
        key, project_id, answer, work, first = self.cut_short_publish('Finish')
        operation = answer['data']['transfer']
        proxy = self.proxy()
        before = self.editor_files()
        code, answer = self.recover(key, proxy.url)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['decision']['action'], 'resume')
        self.assertIn('Nothing was written', answer['summary'])
        self.assertEqual(answer['next'], 'mapmaker recover %s --editor %s --apply' % (key, proxy.url))
        self.assertEqual(self.editor_files(), before)
        code, answer = self.recover(key, proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertEqual(proxy.writes(), [('PUT', self.picture_path(project_id)), ('PUT', self.project_path(project_id))])
        saved = self.editor.project(project_id)
        self.assertEqual(saved['revision'], 2)
        self.assertEqual([c['part'] for c in patch_ops.diff(first, saved)['changes']], ['picture'])    # the picture alone
        self.assertEqual(self.editor.bytes(self.picture_path(project_id), query={'sha256': saved['picture']['sha256']}), pf.png())
        folder = MapFolder(self.ws, key)
        self.assertEqual(read_json(folder.published / 'baseline.json'), saved)
        self.assertEqual(folder.record()['copy']['base'], 2)
        self.assertIsNone(self.pending(key))
        self.assertEqual(read_json(self.transfer_root(key, operation) / 'outcome.json')['outcome'], 'made')
        # a repeated recovery sends nothing
        after = self.editor_files()
        code, answer = self.recover(key, proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertIn('nothing to recover', answer['summary'])
        self.assertEqual(self.editor_files(), after)
        self.assertEqual(len(proxy.writes()), 2)
        self.no_build(proxy)

    def test_a_draft_between_the_preview_and_the_apply_stops_the_recovery(self):
        key, project_id, answer, work, first = self.cut_short_publish('Drafted')
        proxy = self.proxy()
        self.assertEqual(self.recover(key, proxy.url)[0], 0)
        self.draft(project_id, 1)
        before = self.editor_files()
        code, answer = self.recover(key, proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'draft'), answer)
        self.assertEqual(proxy.writes(), [])
        self.assertEqual(self.editor_files(), before)

    def test_a_draft_made_as_the_picture_goes_in_is_refused_by_the_editor_itself(self):
        key, project_id, answer, work, first = self.cut_short_publish('Raced')
        proxy = self.proxy()
        # a page keeps unsaved changes just before the picture reaches the editor: the editor checks for them as it
        # keeps the picture, in its store's lock, and refuses
        proxy.rule('PUT', self.picture_path(project_id), 'pass', before=lambda: self.draft(project_id, 1))
        code, answer = self.recover(key, proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'partial'), answer)
        self.assertIn('unsaved changes', answer['summary'])
        self.assertEqual(self.editor.project(project_id), first)
        self.assertIsNone(project_patch.current_picture(self.editor, project_id))     # no picture taken in
        self.assertEqual(self.pending(key)['phase'], 'first-saved')

    def test_a_save_in_the_editor_just_before_the_last_save_stops_it(self):
        key, project_id = self.made_here('Before %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()
        users = {}
        proxy.rule('PUT', self.project_path(project_id), 'pass')
        proxy.rule('PUT', self.project_path(project_id), 'pass', before=lambda: users.update(self.by_hand(project_id)))
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['status'], answer['data']['outcome']), (3, 'conflict', 'partial'), answer)
        self.assertEqual(self.editor.project(project_id), users)                     # the user's save stands
        self.assertEqual(self.crate(users)['location'], [109.37, 189.5, 0])
        self.assertEqual(self.pending(key)['phase'], 'picture-kept')
        code, answer = self.recover(key, self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'moved'), answer)

    def test_a_working_copy_changed_during_the_upload_is_kept_and_said(self):
        key, project_id = self.made_here('Scratch %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()

        def change_scratch():
            self.edit(self.work, project_id, lambda d: d['sun'].update(time=7.5))
        proxy.rule('PUT', self.picture_path(project_id), 'pass', before=change_scratch)
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertIn('copy-diverged', self.codes(answer))
        saved = self.editor.project(project_id)
        self.assertNotEqual(saved['sun']['time'], 7.5)                               # what was sent: the candidate
        copy = project_patch.Copy(self.ws, project_id)
        self.assertEqual(copy.document['sun']['time'], 7.5)                          # the change here is kept
        record = MapFolder(self.ws, key).record()['copy']
        self.assertEqual(record['base'], saved['revision'])
        self.assertNotEqual(record['sha256'], copy.sha256)                           # and reads as a change made here
        code, answer = self.mm('diff', key + '@baseline', key)
        self.assertEqual([c['part'] for c in answer['data']['diff']['changes']], ['sun'])

    def test_a_lost_last_read_is_finished_by_reading_alone(self):
        key, project_id = self.made_here('Read %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()
        proxy.rule('GET', self.project_path(project_id), 'pass')                    # the check that it is absent
        proxy.rule('GET', self.project_path(project_id), 'drop-before')             # the read after the last save
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code'], answer['data']['outcome']), (4, 'unknown-outcome', 'unknown'), answer)
        self.assertNotIn('nothing was published', answer['summary'])
        self.assertEqual(self.editor.project(project_id)['revision'], 2)
        writes = len(proxy.writes())
        before = self.editor_files()
        code, answer = self.recover(key, proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['decision']['action'], 'finalize')
        self.assertEqual(len(proxy.writes()), writes)                                # no picture and no save again
        self.assertEqual(self.editor_files(), before)
        self.assertIsNone(self.pending(key))
        self.assertEqual(read_json(MapFolder(self.ws, key).published / 'baseline.json'), self.editor.project(project_id))

    # ---- KB-84: a lost answer to a creation -----------------------------------------------------------------------------
    def test_a_create_lost_before_and_its_retry_lost_after_are_reconciled_into_one_project(self):
        key, project_id = self.made_here('Twice %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()
        proxy.rule('PUT', self.project_path(project_id), 'drop-before')
        proxy.rule('PUT', self.project_path(project_id), 'drop-after')
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertEqual([c for c in self.codes(answer) if c in ('lost-answer', 'resent', 'reconciled')],
                         ['lost-answer', 'resent', 'lost-answer', 'reconciled'])
        # one creation reached the editor, then the save naming the picture
        self.assertEqual(proxy.writes(), [('PUT', self.project_path(project_id)), ('PUT', self.picture_path(project_id)),
                                          ('PUT', self.project_path(project_id))])
        self.assertEqual(self.editor.project(project_id)['revision'], 2)
        self.assertIsNone(self.pending(key))

    def test_an_unknown_creation_keeps_its_record_and_a_later_run_finishes_it_without_a_second(self):
        key, project_id = self.made_here('Unknown %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()
        proxy.rule('GET', self.project_path(project_id), 'pass', times=2)            # absent, then absent after the first loss
        proxy.rule('GET', self.project_path(project_id), 'drop-before')             # the read after the retry's loss
        proxy.rule('PUT', self.project_path(project_id), 'drop-before')
        proxy.rule('PUT', self.project_path(project_id), 'drop-after')
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code'], answer['data']['outcome']), (4, 'unknown-outcome', 'unknown'), answer)
        self.assertNotIn('nothing was published', answer['summary'].lower())
        self.assertEqual(answer['next'].split(' (')[0], 'mapmaker recover %s --editor %s' % (key, proxy.url))
        self.assertEqual(self.pending(key)['phase'], 'prepared')
        self.assertEqual(self.editor.project(project_id)['revision'], 1)            # the retry was made
        # a fetch of its own id is not refused as an untracked copy: it points to the recovery that can finish it
        for by in ((project_id, '--key', key), ('--from-key', key)):
            code, answer = self.mm('fetch', *by, '--editor', proxy.url)
            self.assertEqual((code, answer['data']['code']), (3, 'pending'), answer)
            self.assertTrue(answer['next'].startswith('mapmaker recover %s --editor %s' % (key, proxy.url)))
        creations = sum(1 for m, p in proxy.writes() if p == self.project_path(project_id))
        self.assertEqual(creations, 1)
        code, answer = self.recover(key, proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['decision']['code'], 'first-saved')
        self.assertEqual(sum(1 for m, p in proxy.writes() if p == self.project_path(project_id)), creations + 1)   # the save naming the picture
        saved = self.editor.project(project_id)
        self.assertEqual((saved['revision'], saved['picture']['sha256']), (2, project_patch.sha256(pf.png())))
        self.assertIsNone(self.pending(key))
        self.no_build(proxy)

    def test_a_refused_creation_read_back_as_absent_is_closed_as_nothing_published(self):
        key, project_id = self.made_here('Refused %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()
        proxy.rule('PUT', self.project_path(project_id), 'refuse', status=500)
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code'], answer['data']['outcome']), (1, 'not-published', 'not-made'), answer)
        self.assertIsNone(self.editor.project_or_none(project_id))
        self.assertIsNone(self.pending(key))
        code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply')
        self.assertEqual(code, 0, answer)

    # ---- interrupted after each phase, finished in a new process -------------------------------------------------------
    def test_a_publish_interrupted_after_each_phase_is_finished_by_a_new_process(self):
        original_mark = project_patch.Transfer.mark

        def stop_after(phase):
            def mark(transfer, reached, revision):
                original_mark(transfer, reached, revision)
                if reached == phase: raise KeyboardInterrupt
            return mock.patch.object(project_patch.Transfer, 'mark', mark)
        cases = (('prepared', mock.patch.object(project_patch, 'drive', side_effect=KeyboardInterrupt), 'create', 3),
                 ('first-saved', stop_after('first-saved'), 'resume', 2),
                 ('picture-kept', stop_after('picture-kept'), 'resume', 1),
                 ('saved', mock.patch.object(project_patch, 'verify', side_effect=KeyboardInterrupt), 'finalize', 0))
        for phase, interrupt, action, writes in cases:
            with self.subTest(phase=phase):
                key, project_id = self.made_here('Cut %s %s' % (phase, uuid.uuid4().hex[:6]))
                with interrupt:
                    code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply')
                self.assertEqual((code, answer['summary']), (1, 'interrupted'))
                self.assertIsNotNone(self.pending(key))
                proxy = self.proxy()
                code, answer = self.in_new_process('recover', key, '--editor', proxy.url)
                self.assertEqual((code, answer['data']['decision']['action']), (0, action), answer)
                self.assertEqual(proxy.writes(), [])
                code, answer = self.in_new_process('recover', key, '--editor', proxy.url, '--apply')
                self.assertEqual(code, 0, answer)
                self.assertEqual(len(proxy.writes()), writes)
                saved = self.editor.project(project_id)
                self.assertEqual((saved['revision'], saved['picture']['sha256']), (2, project_patch.sha256(pf.png())))
                self.assertIsNone(self.pending(key))

    # ---- updates ---------------------------------------------------------------------------------------------------------
    def test_an_update_whose_outcome_is_unknown_is_finished_by_reading(self):
        key, project_id = self.published('Update %s' % uuid.uuid4().hex[:6])
        self.assertEqual(self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=0,96,0')[0], 0)
        proxy = self.proxy()
        proxy.rule('PUT', self.project_path(project_id), 'drop-after')
        proxy.rule('GET', self.project_path(project_id), 'pass')                    # the read before the put
        proxy.rule('GET', self.project_path(project_id), 'drop-before')             # the read after the lost answer
        code, answer = self.mm('put', key, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code'], answer['data']['outcome']), (4, 'unknown-outcome', 'unknown'), answer)
        self.assertEqual(self.editor.project(project_id)['revision'], 3)
        code, answer = self.mm('put', key, '--editor', proxy.url, '--apply')         # no second put meanwhile
        self.assertEqual((code, answer['data']['code']), (3, 'pending'), answer)
        code, answer = self.recover(key, proxy.url, '--apply')
        self.assertEqual((code, answer['data']['decision']['action']), (0, 'finalize'), answer)
        self.assertEqual(sum(1 for m, p in proxy.writes() if p == self.project_path(project_id)), 1)
        self.assertEqual(MapFolder(self.ws, key).record()['copy']['base'], 3)
        self.assertEqual(self.crate(self.editor.project(project_id), '_copy6')['location'], [288, 384, 0])

    # ---- what an older map maker or editor leaves --------------------------------------------------------------------
    def test_a_publish_an_older_map_maker_cut_short_is_compared_never_taken_as_finished(self):
        key, project_id = self.made_here('Legacy %s' % uuid.uuid4().hex[:6])
        copy = project_patch.Copy(self.ws, project_id)
        work = copy.data
        first = {k: v for k, v in copy.document.items() if k not in ('revision', 'savedAt', 'created', 'picture')}
        self.editor.save_project(project_id, first, 0)                               # what the older one made
        users = self.by_hand(project_id)
        folder = MapFolder(self.ws, key)
        folder.write_record(publishing=dict(id=project_id, editor=self.editor_url, at='2026-12-13T10:00:00Z'))
        code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'legacy-pending'), answer)
        code, answer = self.recover(key, self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'legacy-pending'), answer)
        self.assertTrue(answer['next'].startswith('mapmaker fetch --from-key %s --editor %s ' % (key, self.editor_url)), answer['next'])
        before = self.editor_files()
        code, answer = self.mm('fetch', '--from-key', key, '--editor', self.editor_url)     # as the next step says
        self.assertEqual(code, 0, answer)
        self.assertIn('transfer-superseded', self.codes(answer))
        self.assertEqual(self.editor_files(), before)
        self.assertEqual([p.read_bytes() for p in (folder.published / 'transfers').glob('*/candidate.json')], [work])
        self.assertTrue(patch_ops.same_content(project_patch.Copy(self.ws, project_id).document, users))
        self.assertEqual(folder.record()['copy']['base'], users['revision'])
        self.assertIsNone(folder.record().get('publishing'))

    def test_an_editor_that_does_not_check_a_writes_conditions_is_not_written_to(self):
        key, project_id = self.made_here('Older %s' % uuid.uuid4().hex[:6])
        setup = dict(name='XCOM Map Workshop', version=project_patch.VERSION, settingsFile='elsewhere', game=dict(folder=str(self.game)))
        older = fx.FakeEditor({('GET', '/setup.json'): lambda body: setup,
                               ('GET', '/projects.json'): lambda body: dict(folder='elsewhere', projects=[]),
                               ('POST', '/projects/output-names'): lambda body: dict(output=pf.output_of(body['name']))})
        self.addCleanup(older.close)
        code, answer = self.mm('publish', key, '--editor', older.url)               # a preview reads only: it may
        self.assertEqual(code, 0, answer)
        code, answer = self.mm('publish', key, '--editor', older.url, '--apply')
        self.assertEqual((code, answer['data']['code']), (4, 'old-editor'), answer)
        self.assertEqual([c for c in older.calls if c[0] in ('PUT', 'DELETE') or (c[0] == 'POST' and 'output-names' not in c[1])], [])
        self.assertIsNone(self.pending(key))


if __name__ == '__main__':
    unittest.main()
