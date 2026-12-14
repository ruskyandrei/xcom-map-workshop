"""A tool's conditional write (projects.conditions, ProjectStore.require, pictures.save_picture_if, the prefab
library's import_file and save_picture, and the routes that take them): what it requires of the project or prefab
(its revision, its kept picture, no unsaved drafts) is checked in the store's lock as it writes, a condition that does
not hold refuses the write with nothing changed, and one the server does not know is refused rather than passed over.
A page's save names none and behaves as before; the project and prefab lists say which conditions the server checks."""
from functools import partial
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalogue import load_catalogue  # noqa: E402
import pictures  # noqa: E402
from projects import CONDITIONS, ProjectError, ProjectStore, conditions  # noqa: E402
from viewer_fixtures import ID, PrefabServer, document, png, prefab  # noqa: E402
from viewer import Handler, LocalServer  # noqa: E402

PAGE = 'aaaaaaaa-0000-4000-8000-00000000000a'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Store(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'projects'
        self.store = ProjectStore(self.root)

    def files(self):
        return {str(p): p.read_bytes() for p in sorted(self.root.rglob('*')) if p.is_file()}

    def refused(self, status, call, *args, **kwargs):
        before = self.files()
        with self.assertRaises(ProjectError) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.status, status, caught.exception.message)
        self.assertEqual(self.files(), before)          # nothing written
        return caught.exception

    def test_the_form_of_a_condition(self):
        self.assertEqual(conditions(dict(revision=2, picture=None, drafts='none')), dict(revision=2, picture=None, drafts='none'))
        for bad in ([], dict(revision=-1), dict(revision=True), dict(picture='x'), dict(drafts='some'), dict(owner=PAGE)):
            with self.subTest(bad=bad):
                with self.assertRaises(ProjectError) as caught:
                    conditions(bad)
                self.assertEqual(caught.exception.status, 400)
        self.assertEqual(CONDITIONS, ('revision', 'picture', 'drafts'))

    def test_a_save_is_made_only_while_what_it_requires_holds(self):
        made = self.store.save(ID, document(), 0, require=dict(picture=None, drafts='none'))
        self.assertEqual((made['revision'], made['required']), (1, dict(picture=None, drafts='none')))
        # a page's draft: refused, the draft and the project as they were
        self.store.save_recovery(ID, dict(owner=PAGE, baseRevision=1))
        error = self.refused(409, self.store.save, ID, document(name='B'), 1, require=dict(drafts='none'))
        self.assertEqual((error.extra['failed'], error.extra['found']['drafts']), (['drafts'], 1))
        self.store.drop_recovery(ID, PAGE)
        # a picture a page chose and has not saved: refused when the write requires the one read before it
        kept = pictures.save_picture(self.store, ID, png(colour=(1, 2, 3)))['sha256']
        error = self.refused(409, self.store.save, ID, document(name='B'), 1, require=dict(picture=None))
        self.assertEqual(error.extra['found']['picture'], kept)
        self.assertEqual(self.store.save(ID, document(name='B'), 1, require=dict(picture=kept))['revision'], 2)
        # the revision, as a condition of its own (a raw upload names no expectedRevision)
        error = self.refused(409, self.store.save, ID, document(name='C'), 2, require=dict(revision=1))
        self.assertEqual(error.extra['failed'], ['revision'])
        # a page's save names none and behaves as before: no `required` in its answer
        self.assertNotIn('required', self.store.save(ID, document(name='C'), 2, owner=PAGE))

    def test_a_condition_this_server_does_not_know_refuses_the_write(self):
        self.refused(400, self.store.save, ID, document(), 0, require=dict(drafts='none', future='yes'))
        self.assertIsNone(self.store._find(ID))

    def test_a_picture_kept_only_while_what_it_requires_holds(self):
        self.store.save(ID, document(), 0)
        data = png()
        self.store.save_recovery(ID, dict(owner=PAGE, baseRevision=1))
        self.refused(409, pictures.save_picture_if, self.store, ID, data, dict(revision=1, picture=None, drafts='none'))
        self.store.drop_recovery(ID, PAGE)
        self.refused(409, pictures.save_picture_if, self.store, ID, data, dict(revision=2))
        answer = pictures.save_picture_if(self.store, ID, data, dict(revision=1, picture=None, drafts='none'))
        self.assertEqual(answer, dict(sha256=sha(pictures.clean(data)), required=dict(revision=1, picture=None, drafts='none')))
        # the next one requires the picture now kept
        other = png(colour=(9, 9, 9))
        self.refused(409, pictures.save_picture_if, self.store, ID, other, dict(picture=None))
        self.assertEqual(pictures.save_picture_if(self.store, ID, other, dict(picture=answer['sha256']))['sha256'],
                         sha(pictures.clean(other)))
        self.refused(404, pictures.save_picture_if, self.store, '1a2b3c4d-5e6f-4a1b-8c2d-3e4f5a6b7c8d', data, dict(drafts='none'))


class Routes(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        scene = root / 'cache' / 'URB_Bar' / 'current'; scene.mkdir(parents=True)
        (scene / 'scene.json').write_text(json.dumps(dict(schemaVersion=1, exporterVersion=12, name='URB_Bar', scope='map')),
                                          encoding='utf8', newline='\n')
        self.store = ProjectStore(root / 'projects')
        self.server = LocalServer(('127.0.0.1', 0), partial(Handler, catalogue=load_catalogue(root / 'cache'), projects=self.store))
        thread = threading.Thread(target=self.server.serve_forever, daemon=True); thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close(), thread.join(timeout=5)))

    def call(self, method, path, body=None, raw=None, kind='application/json'):
        data = raw if raw is not None else None if body is None else json.dumps(body).encode()
        request = Request(self.base + path, data=data, method=method, headers={'Content-Type': kind})
        try:
            with urlopen(request) as response: return response.status, json.load(response)
        except HTTPError as error: return error.code, json.load(error)

    def test_the_list_names_the_conditions_checked(self):
        self.assertEqual(self.call('GET', '/projects.json')[1]['conditions'], list(CONDITIONS))

    def test_a_save_and_a_picture_with_conditions_over_http(self):
        status, made = self.call('PUT', f'/projects/{ID}/project.json', dict(expectedRevision=0, document=document(),
                                                                               require=dict(picture=None, drafts='none')))
        self.assertEqual((status, made['required']), (200, dict(picture=None, drafts='none')))
        self.call('PUT', f'/projects/{ID}/recovery.json', dict(owner=PAGE, baseRevision=1))
        require = quote(json.dumps(dict(revision=1, picture=None, drafts='none')))
        status, refused = self.call('PUT', f'/projects/{ID}/picture.png?require={require}', raw=png(), kind='image/png')
        self.assertEqual((status, refused['failed']), (409, ['drafts']))
        self.assertIsNone(pictures.picture_file(self.store, ID))
        status, refused = self.call('PUT', f'/projects/{ID}/project.json', dict(expectedRevision=1, document=document(name='B'),
                                                                                  require=dict(drafts='none')))
        self.assertEqual((status, refused['failed']), (409, ['drafts']))
        self.call('DELETE', f'/projects/{ID}/recovery.json?owner={PAGE}')
        status, kept = self.call('PUT', f'/projects/{ID}/picture.png?require={require}', raw=png(), kind='image/png')
        self.assertEqual((status, kept['required']), (200, dict(revision=1, picture=None, drafts='none')))
        self.assertEqual(self.call('PUT', f'/projects/{ID}/picture.png?require=nonsense', raw=png(), kind='image/png')[0], 400)
        # a page's upload names none, and is answered as before
        self.assertEqual(self.call('PUT', f'/projects/{ID}/picture.png', raw=png(colour=(5, 5, 5)), kind='image/png')[1],
                         dict(sha256=sha(pictures.clean(png(colour=(5, 5, 5))))))


class Prefabs(PrefabServer, unittest.TestCase):
    """The prefab library's import and picture, with what the library's prefab must be as they are written."""

    def files(self):
        return {str(p): p.read_bytes() for p in sorted(self.store.root.rglob('*')) if p.is_file()}

    def refused(self, call, *args, **kwargs):
        before = self.files()
        with self.assertRaises(ProjectError) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.status, 409, caught.exception.message)
        self.assertEqual(self.files(), before)
        return caught.exception.extra['failed']

    def draft(self):
        self.store.save_recovery(ID, dict(owner=PAGE, baseRevision=1, document=prefab(), envelope=None, nextSerial=6))

    def test_the_list_names_the_conditions_checked(self):
        self.assertEqual(self.call('GET', '/prefabs.json')[1]['conditions'], list(CONDITIONS))

    def test_an_import_lands_only_on_the_prefab_reviewed(self):
        made = self.store.import_file(prefab(), require=dict(revision=0, picture=None, drafts='none'))
        self.assertEqual((made['revision'], made['required']['revision']), (1, 0))
        self.assertEqual(self.refused(self.store.import_file, prefab(), require=dict(revision=0)), ['revision'])
        replace = dict(clash='replace', expected=1, require=dict(revision=1, picture=None, drafts='none'))
        # saved again since (a rename), drawn since, drafted since: each refused, nothing written
        self.store.import_file(prefab(name='Renamed'), 'replace', 1)
        self.assertEqual(self.refused(self.store.import_file, prefab(), **replace), ['revision'])
        replace = dict(clash='replace', expected=2, require=dict(revision=2, picture=None, drafts='none'))
        self.store.save_picture(ID, png())
        self.assertEqual(self.refused(self.store.import_file, prefab(), **replace), ['picture'])
        replace['require']['picture'] = sha(png())
        self.draft()
        self.assertEqual(self.refused(self.store.import_file, prefab(), **replace), ['drafts'])
        self.store.drop_recovery(ID, PAGE)
        self.assertEqual(self.store.import_file(prefab(), **replace)['revision'], 3)
        # gone since: a replace that requires it is refused, where the page's own replace makes it anew as before
        self.store.delete(ID)
        replace = dict(clash='replace', expected=3, require=dict(revision=3))
        self.assertEqual(self.refused(self.store.import_file, prefab(), **replace), ['revision'])
        self.assertIsNone(self.store._find(ID))
        self.assertEqual(self.store.import_file(prefab(), 'replace', 3)['revision'], 1)

    def test_a_picture_kept_only_on_the_prefab_and_picture_reviewed(self):
        self.store.import_file(prefab())
        self.assertEqual(self.refused(self.store.save_picture, ID, png(), require=dict(revision=2)), ['revision'])
        self.draft()
        self.assertEqual(self.refused(self.store.save_picture, ID, png(), require=dict(revision=1, drafts='none')), ['drafts'])
        self.store.drop_recovery(ID, PAGE)
        answer = self.store.save_picture(ID, png(), require=dict(revision=1, picture=None, drafts='none'))
        self.assertEqual((answer['sha256'], answer['required']['picture']), (sha(png()), None))
        self.assertEqual(self.refused(self.store.save_picture, ID, png(colour=(1, 1, 1)), require=dict(picture=None)), ['picture'])
        # the page's own picture names none, and is answered as before
        self.assertEqual(self.store.save_picture(ID, png(colour=(1, 1, 1))), dict(ok=True))
        # over HTTP: the conditions in the query, refused with what failed
        require = quote(json.dumps(dict(revision=1, picture=None)))
        status, answer = self.call('PUT', f'/prefabs/{ID}/picture.png?require={require}', raw=png())
        self.assertEqual((status, answer['failed']), (409, ['picture']))
        status, answer = self.call('POST', '/prefabs/import', dict(document=prefab(), clash='replace', expectedRevision=1,
                                                                     require=dict(revision=1, drafts='none')))
        self.assertEqual((status, answer['required']), (200, dict(revision=1, drafts='none')))


if __name__ == '__main__':
    unittest.main()
