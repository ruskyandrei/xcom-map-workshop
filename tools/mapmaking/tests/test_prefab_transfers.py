"""A prefab sent to the user's editor's library (project_patch.py's prefab import and prefab recover), against two
real editor servers on a made-up game, a proxy in front of the user's editor losing, refusing or holding what a test
names. A replacement is written only as it was reviewed (the preview's proposal), and an import cut short is finished
by its preview alone: each case is judged by the library's documents and files afterwards and the requests that
reached it, never by an exit code alone."""
import hashlib
import unittest
import uuid

import patch_fixtures as pf
from editor_client import EditorError
from map_runs import read_json
from prefabs import PrefabStore

PREVIEW = hashlib.sha256(pf.png((10, 120, 30))).hexdigest()


class PrefabTransfers(pf.Steps, pf.TwoEditors):
    # ---- helpers ------------------------------------------------------------------------------------------------------
    def made(self, name='Dock'):
        """A prefab of the workspace's library, with its preview: (id, name)."""
        prefab_id, name = str(uuid.uuid4()), '%s %s' % (name, uuid.uuid4().hex[:6])
        store = PrefabStore(self.ws.prefabs)
        store.save(prefab_id, pf.prefab(prefab_id, name), 0)
        store.save_picture(prefab_id, pf.png((10, 120, 30)))
        return prefab_id, name

    def doc_path(self, prefab_id):
        return '/prefabs/%s/prefab.json' % prefab_id

    def preview_path(self, prefab_id):
        return '/prefabs/%s/picture.png' % prefab_id

    def library(self, prefab_id):
        return self.editor.get(self.doc_path(prefab_id))

    def imported(self, prefab_id, url, *more):
        """The import as an agent makes it: the preview, then --apply with what the preview named (an older map maker
        named nothing)."""
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', url, *more)
        self.assertEqual(code, 0, answer)
        proposal = (answer.get('data') or {}).get('proposal')
        return self.mm('prefab', 'import', prefab_id, '--editor', url, *(more + (('--proposal', proposal) if proposal else ()) + ('--apply',)))

    def review(self, prefab_id, *more):
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', self.editor_url, *more)
        self.assertEqual(code, 0, answer)
        return answer['data']['proposal']

    def rename(self, prefab_id, name):
        """The user renames the prefab in the editor (a save of its next revision)."""
        doc = self.library(prefab_id)
        self.editor.post('/prefabs/import', dict(document=dict(doc, name=name), clash='replace', expectedRevision=doc['revision']))
        return self.library(prefab_id)

    def prefab_draft(self, prefab_id):
        doc = self.library(prefab_id)
        self.editor.put('/prefabs/%s/recovery.json' % prefab_id, dict(owner=str(uuid.uuid4()), baseRevision=doc['revision'],
                                                                      document=pf.prefab(prefab_id, doc['name']), envelope=None, nextSerial=3))

    def cut_short(self, prefab_id):
        """An import whose preview the editor refuses after the prefab is stored."""
        proxy = self.proxy()
        proxy.rule('PUT', self.preview_path(prefab_id), 'refuse', status=500)
        code, answer = self.imported(prefab_id, proxy.url)
        self.assertEqual((code, answer['data']['code']), (1, 'partial'), answer)
        self.assertEqual(self.library(prefab_id)['revision'], 1)
        return answer

    def document_writes(self, proxy, prefab_id):
        return [c for c in proxy.writes() if c[1] == '/prefabs/import' or c[1] == self.doc_path(prefab_id)]

    # ---- KB-79: a preview refused after the import --------------------------------------------------------------------
    def test_the_old_advice_after_a_refused_preview_keeps_the_users_rename(self):
        prefab_id, name = self.made()
        answer = self.cut_short(prefab_id)
        renamed = self.rename(prefab_id, name + ' renamed')                    # revision 2
        before = self.editor_files()
        # what the old answer advised: the whole import again, replacing
        again = self.mm('prefab', 'import', prefab_id, '--editor', self.editor_url, '--replace', '--apply')
        now = self.library(prefab_id)
        self.assertEqual((now['revision'], now['name']), (2, name + ' renamed'), again)
        self.assertEqual(now, renamed)
        self.assertEqual(self.editor_files(), before)
        self.assertNotEqual(again[0], 0, again)
        self.assertTrue(answer['next'].startswith('mapmaker prefab recover %s --editor ' % prefab_id), answer['next'])

    def test_a_preview_retry_sends_the_preview_alone_and_leaves_the_prefab(self):
        prefab_id, name = self.made()
        answer = self.cut_short(prefab_id)
        self.assertEqual(read_json(self.ws.state / 'published-prefabs' / ('%s.json' % prefab_id))['revision'], 1)   # recorded first
        proxy = self.proxy()
        before = self.editor_files()
        code, answer = self.mm('prefab', 'recover', prefab_id, '--editor', proxy.url)
        self.assertEqual((code, answer['data']['decision']['action']), (0, 'resume'), answer)
        self.assertEqual(self.editor_files(), before)
        code, answer = self.mm('prefab', 'recover', prefab_id, '--editor', proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertEqual(proxy.writes(), [('PUT', self.preview_path(prefab_id))])        # never /prefabs/import
        added, changed, removed = pf.changed(before, self.editor_files())
        self.assertEqual((len(added), changed, removed), (1, [], []))
        self.assertTrue(added[0].endswith('picture.png'), added)
        self.assertEqual(self.library(prefab_id)['revision'], 1)                             # the revision left alone
        self.assertEqual(self.editor.bytes(self.preview_path(prefab_id)), pf.png((10, 120, 30)))
        record = read_json(self.ws.state / 'published-prefabs' / ('%s.json' % prefab_id))
        self.assertEqual((record['revision'], record['picture']), (1, PREVIEW))
        code, answer = self.mm('prefab', 'recover', prefab_id, '--editor', proxy.url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertIn('nothing to recover', answer['summary'])
        self.assertEqual(len(proxy.writes()), 1)

    def test_recover_after_a_rename_stops_without_writing(self):
        prefab_id, name = self.made()
        self.cut_short(prefab_id)
        renamed = self.rename(prefab_id, name + ' renamed')
        proxy = self.proxy()
        code, answer = self.mm('prefab', 'recover', prefab_id, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'moved'), answer)
        self.assertEqual(proxy.writes(), [])
        self.assertEqual(self.library(prefab_id), renamed)
        self.assertTrue(answer['next'].startswith('mapmaker prefab import %s --editor %s --replace' % (prefab_id, proxy.url)))

    # ---- a replacement bound to the revision reviewed -------------------------------------------------------------------
    def stale(self, prefab_id, change, code='changed-since-review'):
        """A replacement reviewed, the library changed by `change`, then applied: refused, nothing written."""
        proposal = self.review(prefab_id, '--replace')
        change()
        before = self.editor_files()
        proxy = self.proxy()
        status, answer = self.mm('prefab', 'import', prefab_id, '--editor', proxy.url, '--replace', '--proposal', proposal, '--apply')
        self.assertEqual((status, answer['data']['code']), (2 if code == 'no-proposal' else 3, code), answer)
        self.assertEqual(self.document_writes(proxy, prefab_id), [])
        self.assertEqual(self.editor_files(), before)
        return answer

    def test_no_stale_replacement_succeeds(self):
        cases = (('a rename', lambda i, n: self.rename(i, n + ' renamed'), 'renamed', 'changed-since-review'),
                 ('a new preview', lambda i, n: self.editor.put_bytes(self.preview_path(i), pf.png((200, 10, 10))), 'preview',
                  'changed-since-review'),
                 ('the prefab deleted', lambda i, n: self.editor.delete(self.doc_path(i)), 'deleted', 'changed-since-review'),
                 ('a draft', lambda i, n: self.prefab_draft(i), 'unsaved', 'draft'),
                 ('a prefab of its name', lambda i, n: self.editor.post('/prefabs/import', dict(document=pf.prefab(str(uuid.uuid4()), n))),
                  'name', 'changed-since-review'))
        for what, change, said, code in cases:
            with self.subTest(what=what):
                prefab_id, name = self.made()
                self.assertEqual(self.imported(prefab_id, self.editor_url)[0], 0)
                answer = self.stale(prefab_id, lambda: change(prefab_id, name), code)
                self.assertIn(said, answer['summary'])

    def test_the_editor_itself_refuses_a_replacement_whose_prefab_went_as_it_was_sent(self):
        prefab_id, name = self.made()
        self.assertEqual(self.imported(prefab_id, self.editor_url)[0], 0)
        proposal = self.review(prefab_id, '--replace')
        proxy = self.proxy()
        proxy.rule('POST', '/prefabs/import', 'pass', before=lambda: self.editor.delete(self.doc_path(prefab_id)))
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', proxy.url, '--replace', '--proposal', proposal, '--apply')
        self.assertEqual((code, answer['data']['code'], answer['data']['outcome']), (3, 'moved', 'not-made'), answer)
        self.assertIsNone(next((p for p in self.editor.get('/prefabs.json')['prefabs'] if p.get('id') == prefab_id), None))

    def test_a_replacement_as_reviewed_is_written_on_that_revision(self):
        prefab_id, name = self.made()
        self.assertEqual(self.imported(prefab_id, self.editor_url)[0], 0)
        PrefabStore(self.ws.prefabs).save(prefab_id, pf.prefab(prefab_id, name + ' v2'), 1)
        proxy = self.proxy()
        code, answer = self.imported(prefab_id, proxy.url, '--replace')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.library(prefab_id)['name'], name + ' v2')
        self.assertEqual(self.library(prefab_id)['revision'], 2)
        self.assertEqual([c for c in self.document_writes(proxy, prefab_id)], [('POST', '/prefabs/import')])

    # ---- lost answers ---------------------------------------------------------------------------------------------------
    def test_a_lost_import_reply_and_a_lost_preview_reply_are_read_back(self):
        for path, what in (('/prefabs/import', 'import'), (None, 'preview')):
            with self.subTest(lost=what):
                prefab_id, name = self.made()
                proxy = self.proxy()
                proxy.rule('POST' if path else 'PUT', path or self.preview_path(prefab_id), 'drop-after')
                code, answer = self.imported(prefab_id, proxy.url)
                self.assertEqual(code, 0, answer)
                self.assertIn('reconciled', self.codes(answer))
                self.assertEqual(len(self.document_writes(proxy, prefab_id)), 1)              # one import reached it
                self.assertEqual(sum(1 for c in proxy.writes() if c[1] == self.preview_path(prefab_id)), 1)
                self.assertEqual(self.library(prefab_id)['revision'], 1)
                self.assertEqual(self.editor.bytes(self.preview_path(prefab_id)), pf.png((10, 120, 30)))

    def test_a_preview_already_kept_is_recorded_without_writing(self):
        prefab_id, name = self.made()
        proxy = self.proxy()
        proxy.rule('PUT', self.preview_path(prefab_id), 'drop-after')
        proxy.rule('GET', self.preview_path(prefab_id), 'drop-before')                     # its read back lost too
        code, answer = self.imported(prefab_id, proxy.url)
        self.assertEqual((code, answer['data']['code'], answer['data']['outcome']), (4, 'unknown-outcome', 'unknown'), answer)
        before = self.editor_files()
        code, answer = self.mm('prefab', 'recover', prefab_id, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['decision']['action']), (0, 'finalize'), answer)
        self.assertEqual(self.editor_files(), before)
        self.assertEqual(read_json(self.ws.state / 'published-prefabs' / ('%s.json' % prefab_id))['picture'],
                         PREVIEW)

    def test_a_new_draft_as_the_preview_goes_in_is_refused_by_the_editor_itself(self):
        prefab_id, name = self.made()
        self.cut_short(prefab_id)
        proxy = self.proxy()
        proxy.rule('PUT', self.preview_path(prefab_id), 'pass', before=lambda: self.prefab_draft(prefab_id))
        code, answer = self.mm('prefab', 'recover', prefab_id, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'partial'), answer)
        self.assertIn('unsaved changes', answer['summary'])
        with self.assertRaises(EditorError) as caught:                                    # no preview taken in
            self.editor.bytes(self.preview_path(prefab_id))
        self.assertTrue(caught.exception.missing)
        self.assertEqual(self.document_writes(proxy, prefab_id), [])


if __name__ == '__main__':
    unittest.main()
