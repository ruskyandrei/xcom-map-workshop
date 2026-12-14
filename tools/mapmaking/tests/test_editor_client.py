"""Requests to an editor (editor_client.py) against a stand-in server: only a loopback address, no redirect followed,
a refusal with the server's own words, no answer told apart from absence, and a wait that is always bounded."""
import hashlib
from pathlib import Path
import tempfile
import unittest

import mapmaking_fixtures as fx
from editor_client import EditorClient, EditorError, check_loopback


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Address(unittest.TestCase):
    def test_only_this_computer(self):
        self.assertEqual(check_loopback('http://127.0.0.1:8791/'), 'http://127.0.0.1:8791')
        self.assertEqual(check_loopback('http://localhost:8791'), 'http://127.0.0.1:8791')
        for bad in ('https://127.0.0.1:8791', 'http://example.com:8791', 'http://127.0.0.1', 'http://127.0.0.1:8791/x',
                    'http://192.168.1.4:8791', 'file:///c:/x'):
            with self.assertRaises(ValueError):
                check_loopback(bad)


class Requests(unittest.TestCase):
    def setUp(self):
        self.editor = fx.FakeEditor()
        self.addCleanup(self.editor.close)
        self.client = EditorClient(self.editor.url, timeout=5)

    def test_json_there_and_back(self):
        self.editor.routes[('PUT', '/projects/p1/project.json')] = lambda body: dict(revision=body['expectedRevision'] + 1)
        self.assertEqual(self.client.save_project('p1', {'id': 'p1'}, 4), {'revision': 5})
        self.assertEqual(self.editor.calls[-1][2], {'expectedRevision': 4, 'document': {'id': 'p1'}})

    def test_a_refusal_carries_the_servers_words(self):
        self.editor.routes[('PUT', '/projects/p1/project.json')] = lambda body: (409, dict(error='The project changed.', revision=7))
        with self.assertRaises(EditorError) as raised:
            self.client.save_project('p1', {}, 4)
        error = raised.exception
        self.assertTrue(error.conflict)
        self.assertEqual((error.status, error.message, error.body['revision']), (409, 'The project changed.', 7))

    def test_absent_is_only_what_the_server_says_is_absent(self):
        self.editor.routes[('GET', '/projects/gone/project.json')] = lambda body: (404, dict(error='No such project.'))
        self.editor.routes[('GET', '/projects/broken/project.json')] = lambda body: (500, dict(error='The project could not be read.'))
        self.assertIsNone(self.client.project_or_none('gone'))
        with self.assertRaises(EditorError) as raised:
            self.client.project_or_none('broken')
        self.assertEqual(raised.exception.status, 500)
        # a server that does not answer says nothing about absence
        self.editor.close()
        with self.assertRaises(EditorError) as raised:
            EditorClient(self.editor.url, timeout=2).project_or_none('gone')
        self.assertTrue(raised.exception.unanswered)

    def test_a_redirect_is_not_followed(self):
        other = fx.FakeEditor({('GET', '/setup.json'): lambda body: dict(name='elsewhere')})
        self.addCleanup(other.close)
        self.editor.routes[('GET', '/setup.json')] = lambda body: (302, {}, {'Location': other.url + '/setup.json'})
        with self.assertRaises(EditorError) as raised:
            self.client.get('/setup.json')
        self.assertEqual(raised.exception.status, 302)
        self.assertEqual(other.calls, [])

    def test_bytes_and_pictures(self):
        png = b'\x89PNG\r\n\x1a\n' + b'x' * 20
        self.editor.routes[('GET', '/projects/p1/picture.png')] = lambda body: png
        self.editor.routes[('PUT', '/projects/p1/picture.png')] = lambda body: dict(got=len(body))
        self.assertEqual(self.client.bytes('/projects/p1/picture.png', query={'sha256': 'ab'}), png)
        self.assertEqual(self.editor.calls[-1][1], '/projects/p1/picture.png?sha256=ab')
        self.assertEqual(self.client.put_bytes('/projects/p1/picture.png', png), {'got': len(png)})

    def test_identity(self):
        self.editor.routes[('GET', '/setup.json')] = lambda body: dict(name='XCOM Map Workshop', version='9.9.9', settingsFile='s.json',
                                                                       game=dict(folder='g', kind='lwr'))
        self.editor.routes[('GET', '/projects.json')] = lambda body: dict(folder='p', projects=[])
        self.assertEqual(self.client.identity(), dict(name='XCOM Map Workshop', version='9.9.9', settingsFile='s.json', game='g',
                                                      gameKind='lwr', projects='p', conditions=[]))
        # an editor that checks a write's conditions says which (an older one says none)
        self.editor.routes[('GET', '/projects.json')] = lambda body: dict(folder='p', projects=[], conditions=['revision', 'drafts'])
        self.assertEqual(self.client.identity()['conditions'], ['revision', 'drafts'])

    def test_a_conditional_write_carries_its_conditions(self):
        self.editor.routes[('PUT', '/projects/p1/project.json')] = lambda body: dict(revision=2, required=body.get('require'))
        self.editor.routes[('PUT', '/projects/p1/picture.png')] = lambda body: dict(sha256='ab')
        self.assertEqual(self.client.save_project('p1', dict(id='p1'), 1, require=dict(drafts='none'))['required'], dict(drafts='none'))
        self.assertNotIn('require', self.client.save_project('p1', dict(id='p1'), 1) or {})
        self.assertNotIn('require', self.editor.calls[-1][2])           # a save with none sends none
        self.client.put_bytes('/projects/p1/picture.png', b'\x89PNG', require=dict(revision=1, picture=None))
        self.assertEqual(self.editor.calls[-1][1], '/projects/p1/picture.png?require=%7B%22picture%22%3A+null%2C+%22revision%22%3A+1%7D')

    def test_a_wait_ends(self):
        states = iter(['running', 'running', 'built'])
        self.editor.routes[('GET', '/job.json')] = lambda body: dict(state=next(states))
        seen = []
        done, last = self.client.follow('/job.json', lambda a: a['state'] == 'built', timeout=30, every=0, progress=seen.append)
        self.assertTrue(done)
        self.assertEqual((last['state'], len(seen)), ('built', 2))
        self.editor.routes[('GET', '/job.json')] = lambda body: dict(state='running')
        clock = iter(range(100))
        with self.assertRaises(TimeoutError):
            self.client.follow('/job.json', lambda a: a['state'] == 'built', timeout=3, clock=lambda: next(clock), sleep=lambda s: None)

    def test_a_download_is_its_hash_or_nothing(self):
        data = b'a package ' * 1000
        self.editor.routes[('GET', '/maps/M/imported/M.upk')] = lambda body: data
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'M.upk'
            self.assertEqual(self.client.download('/maps/M/imported/M.upk', target, sha(data), query={'sha256': sha(data)}, chunk=333),
                             sha(data))
            self.assertEqual((target.read_bytes(), self.editor.calls[-1][1]), (data, '/maps/M/imported/M.upk?sha256=' + sha(data)))
            # a file that is there is never written over, nor taken away
            with self.assertRaises(FileExistsError):
                self.client.download('/maps/M/imported/M.upk', target, sha(data))
            self.assertEqual(target.read_bytes(), data)
            # other bytes than the hash asked for, a refusal, no answer: no file left
            other = Path(folder) / 'other.upk'
            with self.assertRaises(ValueError):
                self.client.download('/maps/M/imported/M.upk', other, '0' * 64)
            self.assertFalse(other.exists())
            self.editor.routes[('GET', '/maps/M/imported/M.upk')] = lambda body: (409, dict(error='Changed.', code='import-changed'))
            with self.assertRaises(EditorError) as raised:
                self.client.download('/maps/M/imported/M.upk', other, sha(data))
            self.assertEqual((raised.exception.status, raised.exception.body['code'], other.exists()), (409, 'import-changed', False))
            self.editor.close()
            with self.assertRaises(EditorError) as raised:
                EditorClient(self.editor.url, timeout=2).download('/maps/M/imported/M.upk', other, sha(data))
            self.assertTrue(raised.exception.unanswered)
            self.assertFalse(other.exists())

    def test_an_answer_that_is_not_json(self):
        self.editor.routes[('GET', '/maps.json')] = lambda body: b'<html>'
        with self.assertRaises(EditorError):
            self.client.get('/maps.json')


if __name__ == '__main__':
    unittest.main()
