"""A project taken from the user's editor, changed in a workspace and handed back (project_patch.py), against two real
editor servers on a made-up game: the workspace's own, and one standing for the user's editor. A proxy in front of
the second loses, refuses or drops the requests a test names. Each command runs through mapmaker.main, as an agent
runs it, and is judged by its exit status, its JSON answer and what the editors hold afterwards."""
import io
import json
import socket
import sys
import unittest
import uuid

import mapmaking_fixtures as fx
import patch_fixtures as pf
from map_runs import MapFolder, read_json
import mapmaker
import project_patch
from prefabs import PrefabStore
from projects import SCHEMA_VERSION

PL = pf.PL


class Transfers(pf.TwoEditors):
    # ---- helpers ------------------------------------------------------------------------------------------------------
    def mm(self, *argv):
        """mapmaker run as an agent runs it: (exit status, its JSON answer)."""
        out, err, real = io.StringIO(), io.StringIO(), (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = out, err
        try: code = mapmaker.main(['--json', '--workspace', str(self.ws.root)] + [str(a) for a in argv])
        finally: sys.stdout, sys.stderr = real
        answer = json.loads(out.getvalue())
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err.getvalue())
        return code, answer

    def codes(self, answer):
        return [f['code'] for f in answer['findings']]

    def made_here(self, name, picture=True, **changes):
        """A project made in the workspace (as `new` and `generate` make one): saved on the workspace's server with
        its picture, its map folder recording it. Gives (key, id)."""
        project_id = str(uuid.uuid4())
        self.save_new(self.work, pf.project(project_id, name, **changes), pf.png() if picture else None)
        key = 'k' + project_id[:8]
        MapFolder(self.ws, key).write_record(id=project_id, name=name, map='URB_Bar',
                                             copy=dict(sha256=project_patch.Copy(self.ws, project_id).sha256, base=None))
        return key, project_id

    def published(self, name):
        key, project_id = self.made_here(name)
        code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply')
        self.assertEqual(code, 0, answer)
        return key, project_id

    def by_hand(self, project_id):
        """The user's edits in the editor: a crate moved off the grid with Snap off, and a mission added."""
        def change(doc):
            crate = next(r for r in doc['added'] if r['actor'].endswith('XComDestructibleActor_20_copy1'))
            crate['location'] = [109.37, 189.5, 0]
            doc['missions'] = [dict(record=0), dict(kind='TerrorSite')]
        return self.edit(self.editor, project_id, change)

    def crate(self, doc, short='XComDestructibleActor_20_copy1'):
        return next(r for r in doc['added'] if r['actor'].endswith(short))

    def proxy(self):
        proxy = pf.Proxy(self.editor_url)
        self.addCleanup(proxy.close)
        return proxy

    # ---- publish ------------------------------------------------------------------------------------------------------
    def test_a_new_project_opens_with_its_picture_and_nothing_is_written_without_apply(self):
        key, project_id = self.made_here('Yard %s' % uuid.uuid4().hex[:6])
        before = self.editor_files()
        code, answer = self.mm('publish', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertIn('Nothing was written', answer['summary'])
        self.assertIn('--apply', answer['next'])
        self.assertEqual(self.editor_files(), before)
        self.assertIsNone(self.editor.project_or_none(project_id))
        code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply')
        self.assertEqual(code, 0, answer)
        saved = self.editor.project(project_id)
        self.assertEqual(saved['revision'], 2)          # its id first, then its picture's name
        picture = self.editor.bytes('/projects/%s/picture.png' % project_id, query={'sha256': saved['picture']['sha256']})
        self.assertEqual(picture, pf.png())
        folder = MapFolder(self.ws, key)
        self.assertEqual(read_json(folder.published / 'baseline.json'), saved)
        self.assertEqual((folder.published / 'picture.png').read_bytes(), picture)
        self.assertEqual(folder.record()['copy']['base'], 2)
        # published once: an update is a put
        code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'published'))

    def test_a_name_the_editor_holds_is_a_conflict_until_its_name_is_taken(self):
        name = 'Clash %s' % uuid.uuid4().hex[:6]
        self.save_new(self.editor, pf.project(str(uuid.uuid4()), name))        # the user's own project of that name
        key, project_id = self.made_here(name)
        code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'names'), answer)
        offered = answer['data']['offered']['shipAs']
        self.assertEqual(offered, pf.output_of(name)['shipAs'] + '_2')
        self.assertIsNone(self.editor.project_or_none(project_id))
        code, answer = self.mm('publish', key, '--editor', self.editor_url, '--apply', '--output', offered)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.editor.project(project_id)['output']['shipAs'], offered)

    def test_only_a_404_is_absence(self):
        key, project_id = self.made_here('Absent %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()
        proxy.rule('GET', '/projects/%s/project.json' % project_id, 'refuse', status=500)
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual(code, 1, answer)
        proxy.rule('GET', '/projects/%s/project.json' % project_id, 'drop-before')
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual(code, 4, answer)
        self.assertEqual(proxy.writes(), [])
        self.assertIsNone(self.editor.project_or_none(project_id))

    def test_a_failed_picture_upload_is_reported_in_part_and_finished_by_fetch_and_put(self):
        key, project_id = self.made_here('Picture %s' % uuid.uuid4().hex[:6])
        proxy = self.proxy()
        proxy.rule('PUT', '/projects/%s/picture.png' % project_id, 'refuse', status=500)
        code, answer = self.mm('publish', key, '--editor', proxy.url, '--apply')
        self.assertEqual((code, answer['data']['code']), (1, 'partial'), answer)
        self.assertIn(project_id, answer['summary'])
        self.assertIn('fetch', answer['next'])
        there = self.editor.project(project_id)
        self.assertEqual((there['revision'], there.get('picture')), (1, None))    # made, without its picture: never undone
        code, answer = self.mm('fetch', project_id, '--editor', self.editor_url, '--key', key)
        self.assertEqual(code, 0, answer)
        self.assertIsNotNone(project_patch.Copy(self.ws, project_id).picture)      # the copy it was made from is kept
        code, answer = self.mm('put', key, '--editor', self.editor_url, '--picture', '--apply')
        self.assertEqual(code, 0, answer)
        there = self.editor.project(project_id)
        self.assertEqual(self.editor.bytes('/projects/%s/picture.png' % project_id, query={'sha256': there['picture']['sha256']}),
                         pf.png())

    # ---- fetch, patch, put --------------------------------------------------------------------------------------------
    def test_a_manual_edit_and_a_mission_survive_an_unrelated_patch_and_put(self):
        key, project_id = self.published('Survive %s' % uuid.uuid4().hex[:6])
        self.by_hand(project_id)
        code, answer = self.mm('fetch', project_id, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['target'], key)
        self.assertIn('moved', self.codes(answer))
        code, answer = self.mm('patch', 'pair-cover', key, 'CoverBlock_copy4', 'XComDestructibleActor_20_copy1')
        self.assertEqual(code, 0, answer)
        self.assertTrue(answer['run'])
        code, answer = self.mm('diff', key + '@baseline', key)
        self.assertEqual(code, 0, answer)
        self.assertEqual({c['part'] for c in answer['data']['diff']['changes']}, {'groups'})   # the patch alone
        before = self.editor_files()
        code, answer = self.mm('put', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['baseline'], 3)
        self.assertEqual(self.editor_files(), before)
        code, answer = self.mm('put', key, '--editor', self.editor_url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertTrue(answer['data']['needsBuild'])
        saved = self.editor.project(project_id)
        self.assertEqual(saved['revision'], 4)
        self.assertEqual(self.crate(saved)['location'], [109.37, 189.5, 0])
        self.assertEqual(saved['missions'], [dict(record=0), dict(kind='TerrorSite')])
        self.assertTrue(any(g['breakTogether'] for g in saved['groups']))
        self.assertEqual(saved['output'], pf.output_of(saved['name']))
        self.assertIn('picture', saved)
        self.assertEqual(MapFolder(self.ws, key).record()['copy']['base'], 4)

    def test_a_copy_changed_here_takes_the_users_edits_by_carry_edits(self):
        key, project_id = self.published('Carry %s' % uuid.uuid4().hex[:6])
        code, answer = self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=0,96,0')
        self.assertEqual(code, 0, answer)
        self.by_hand(project_id)
        code, answer = self.mm('fetch', project_id, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'copy-changed'), answer)
        self.assertEqual(self.crate(project_patch.Copy(self.ws, project_id).document, '_copy6')['location'], [288, 384, 0])
        code, answer = self.mm('put', key, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'copy-behind'), answer)
        code, answer = self.mm('patch', 'carry-edits', key)
        self.assertEqual(code, 0, answer)
        self.assertIn('based', self.codes(answer))
        code, answer = self.mm('put', key, '--editor', self.editor_url, '--apply')
        self.assertEqual(code, 0, answer)
        saved = self.editor.project(project_id)
        self.assertEqual(self.crate(saved)['location'], [109.37, 189.5, 0])
        self.assertEqual(self.crate(saved, '_copy6')['location'], [288, 384, 0])
        self.assertEqual(saved['missions'], [dict(record=0), dict(kind='TerrorSite')])

    def test_a_save_made_in_the_editor_since_stops_the_put(self):
        key, project_id = self.published('Moved %s' % uuid.uuid4().hex[:6])
        self.assertEqual(self.mm('patch', 'delete-base', key, 'Emitter_77')[0], 0)
        users = self.edit(self.editor, project_id, lambda d: d['sun'].update(time=6.0))
        code, answer = self.mm('put', key, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'moved'), answer)
        self.assertIn('editor-sun', self.codes(answer))
        self.assertEqual(self.editor.project(project_id), users)
        self.assertTrue(any(e['what'].startswith('the editor\'s project') for e in answer['evidence']))

    def test_an_unresolved_draft_pauses_the_write(self):
        key, project_id = self.published('Draft %s' % uuid.uuid4().hex[:6])
        self.assertEqual(self.mm('patch', 'delete-base', key, 'Emitter_77')[0], 0)
        self.editor.put('/projects/%s/recovery.json' % project_id, dict(owner=str(uuid.uuid4()), baseRevision=2, document={}))
        before = self.editor.project(project_id)
        code, answer = self.mm('put', key, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'draft'), answer)
        self.assertEqual(self.editor.project(project_id), before)
        code, answer = self.mm('fetch', project_id, '--editor', self.editor_url)
        self.assertIn('draft', self.codes(answer))

    def test_a_lost_answer_is_read_back_before_anything_is_sent_again(self):
        key, project_id = self.published('Lost %s' % uuid.uuid4().hex[:6])
        path = '/projects/%s/project.json' % project_id
        for loss, then in (('drop-after', 'reconciled'), ('drop-before', 'resent')):
            with self.subTest(loss=loss):
                revision = self.editor.project(project_id)['revision']
                self.assertEqual(self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=1.5,0,0')[0], 0)
                proxy = self.proxy()
                proxy.rule('PUT', path, loss)
                code, answer = self.mm('put', key, '--editor', proxy.url, '--apply')
                self.assertEqual(code, 0, answer)
                self.assertIn('lost-answer', self.codes(answer))
                self.assertIn(then, self.codes(answer))
                self.assertEqual(sum(1 for m, p in proxy.writes() if p == path), 1)     # one write reached the editor
                self.assertEqual(self.editor.project(project_id)['revision'], revision + 1)

    def test_an_older_schema_is_saved_anew_by_the_page_with_its_changes_apart(self):
        project_id, name = str(uuid.uuid4()), 'Old %s' % uuid.uuid4().hex[:6]
        old = dict(pf.project(project_id, name), schemaVersion=19, revision=7, savedAt='2026-12-01T10:00:00Z')
        (self.user_ws.projects / (name + '.json')).write_text(json.dumps(old), encoding='utf-8')    # a file of an older editor
        code, answer = self.mm('fetch', name, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertIn('older-schema', self.codes(answer))
        key = answer['target']
        self.assertEqual(answer['next'], 'mapmaker upgrade %s' % key)
        code, answer = self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=1,0,0')
        self.assertEqual((code, answer['data']['code']), (4, 'older-schema'))

        def page_save(client, map_id, wanted):          # the page's save, as it writes one: the schema it writes now
            work = project_patch.Copy(self.ws, wanted)
            saved = dict(work.document, schemaVersion=SCHEMA_VERSION, revision=work.document['revision'] + 1, exaltCleanup=None)
            work.path.write_text(json.dumps(saved), encoding='utf-8')
            return dict(id=wanted, revision=saved['revision'])
        real, project_patch.save_on_page = project_patch.save_on_page, page_save
        try: code, answer = self.mm('upgrade', key)
        finally: project_patch.save_on_page = real
        self.assertEqual(code, 0, answer)
        # the migration's changes, and the server's own keys said apart from them
        self.assertEqual({c for c in self.codes(answer) if c.startswith('migration-')},
                         {'migration-exaltCleanup', 'migration-schemaVersion', 'migration-server-keys'})
        run = MapFolder(self.ws, key).run(answer['run'])
        self.assertEqual(read_json(run.path('before.json'))['schemaVersion'], 19)
        self.assertEqual(read_json(run.path('project.json'))['schemaVersion'], SCHEMA_VERSION)
        code, answer = self.mm('put', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertIn('schemaVersion', {c['part'] for c in answer['data']['diff']['changes']})

    def test_each_patch_saves_a_candidate_in_the_workspace_alone(self):
        key, project_id = self.made_here('Patches %s' % uuid.uuid4().hex[:6], picture=False)
        before = self.editor_files()
        for argv in (('faces', key, 'XComFracLevelActor_7_copy5', '--a', 'B'),
                     ('merge-buildings', key, 'Workshop', 'Shed', '--name', 'Works'),
                     ('to-grid', key, 'XComDestructibleActor_22_copy6', '--origin', '10,20', '--offset', '48'),
                     ('delete-base', key, 'Emitter_77')):
            with self.subTest(argv=argv[0]):
                revision = project_patch.Copy(self.ws, project_id).document['revision']
                code, answer = self.mm('patch', *argv)
                self.assertEqual(code, 0, answer)
                self.assertEqual(answer['revision'], revision + 1)
                run = MapFolder(self.ws, key).run(answer['run'])
                self.assertEqual(read_json(run.path('before.json'))['revision'], revision)
        copy = project_patch.Copy(self.ws, project_id).document
        self.assertEqual(self.crate(copy, '_copy6')['location'], [250, 260, 0])
        self.assertEqual([b['name'] for b in copy['buildings']], ['Works'])
        self.assertEqual(self.mm('patch', 'to-grid', key, 'XComDestructibleActor_22_copy6')[1]['data']['code'], 'no-export')
        self.assertEqual(self.mm('patch', 'pair-cover', key, 'CoverBlock_copy4', 'XComLevelActor_44_copy3')[0], 1)
        self.assertEqual(self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=1,2')[0], 2)
        # nothing of it reached the user's editor
        self.assertEqual(self.editor_files(), before)

    # ---- prefabs ------------------------------------------------------------------------------------------------------
    def test_a_prefab_with_its_picture_and_the_clashes(self):
        store = PrefabStore(self.ws.prefabs)
        prefab_id, name = str(uuid.uuid4()), 'Dock %s' % uuid.uuid4().hex[:6]
        store.save(prefab_id, pf.prefab(prefab_id, name), 0)
        store.save_picture(prefab_id, pf.png((10, 120, 30)))
        before = self.editor_files()
        code, answer = self.mm('prefab', 'import', name, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.editor_files(), before)
        code, answer = self.mm('prefab', 'import', name, '--editor', self.editor_url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.editor.get('/prefabs/%s/prefab.json' % prefab_id)['name'], name)
        self.assertEqual(self.editor.bytes('/prefabs/%s/picture.png' % prefab_id), pf.png((10, 120, 30)))
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'id-clash'), answer)
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', self.editor_url, '--apply', '--replace')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.editor.get('/prefabs/%s/prefab.json' % prefab_id)['revision'], 2)
        other = str(uuid.uuid4())
        store.save(other, pf.prefab(other, name + ' b'), 0)
        self.editor.post('/prefabs/import', dict(document=pf.prefab(str(uuid.uuid4()), name + ' b')))
        code, answer = self.mm('prefab', 'import', other, '--editor', self.editor_url)
        self.assertIn('name-clash', self.codes(answer))

    # ---- which editor -------------------------------------------------------------------------------------------------
    def test_only_the_users_editor_of_the_same_game_is_taken(self):
        self.assertEqual(self.mm('fetch', 'x', '--editor', self.work.base)[1]['data']['code'], 'own-server')
        for setup, code in ((dict(name='XCOM Map Workshop', settingsFile='elsewhere', game=dict(folder=str(self.home))), 'other-game'),
                            (dict(name='something else', settingsFile='elsewhere', game={}), 'not-editor')):
            other = fx.FakeEditor({('GET', '/setup.json'): lambda body, s=setup: s,
                                   ('GET', '/projects.json'): lambda body: dict(folder='elsewhere', projects=[])})
            self.addCleanup(other.close)
            self.assertEqual(self.mm('fetch', 'x', '--editor', other.url)[1]['data']['code'], code)
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            closed = s.getsockname()[1]
        status, answer = self.mm('fetch', 'x', '--editor', 'http://127.0.0.1:%d' % closed)
        self.assertEqual((status, answer['data']['code']), (4, 'no-editor'))
        self.assertEqual(self.mm('fetch', 'x', '--editor', 'http://example.com:80')[0], 2)


class DiffCommand(fx.Computer):
    def test_files_and_missing_inputs(self):
        ws = self.workspace()
        old = pf.project(str(uuid.uuid4()), 'Files')
        new = dict(old, revision=4, sun=dict(old['sun'], time=6.0), extra=True)
        for name, doc in (('old.json', old), ('new.json', new)):
            (self.home / name).write_text(json.dumps(doc), encoding='utf-8')
        out, real = io.StringIO(), sys.stdout
        sys.stdout = out
        try: code = mapmaker.main(['diff', str(self.home / 'old.json'), str(self.home / 'new.json'), '--json', '--workspace', str(ws.root)])
        finally: sys.stdout = real
        answer = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual({c['part'] for c in answer['data']['diff']['changes']}, {'sun', 'extra'})
        self.assertEqual(answer['data']['diff']['metadata'], dict(revision=[None, 4]))
        sys.stdout = io.StringIO()
        try: code = mapmaker.main(['diff', str(self.home / 'old.json'), str(self.home / 'gone.json'), '--workspace', str(ws.root)])
        finally: sys.stdout = real
        self.assertEqual(code, 4)


if __name__ == '__main__':
    unittest.main()
