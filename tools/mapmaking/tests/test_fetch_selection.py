"""Which project a fetch takes from the user's editor (project_patch.py's fetch, fetch --from-key and projects), run
as the skill documents it against two stand-in editors (two real editor servers, each with stores of its own, on one
made-up game): projects of one name, a workspace key that is another project's name, a renamed project and a bound
project that is gone. Each case is judged by the project the workspace then holds, the map folders it has and the
requests the editors were sent, not by an exit code alone. Every step names its editor by address; none is sent to
the main editor's port."""
import json
from pathlib import Path
import re
import unittest
import uuid

import mapmaking_fixtures as fx
import patch_fixtures as pf
from editor_client import EditorClient
from map_runs import MapFolder, read_json
import project_patch
import workspace_server

# the second stand-in editor's: any test port the two others (patch_fixtures) do not take
SECOND_PORTS = [p for p in range(8790, 8800) if p not in pf.WORK_PORTS and p not in pf.USER_PORTS]
SKILL = fx.HERE.parent / 'skill' / 'references' / 'published-projects.md'


def documented():
    """The fetch steps the skill's page on published projects shows, as written: {first word after fetch or the
    command: the line}."""
    lines = re.findall(r'`mapmaker ((?:projects|fetch)[^`]*)`', SKILL.read_text(encoding='utf-8').replace('\n  ', ' '))
    return [' '.join(line.split()) for line in lines]


class Selection(pf.Steps, pf.TwoEditors):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if all(workspace_server.port_taken(p) for p in SECOND_PORTS):
            cls._clean()
            raise unittest.SkipTest('no test port is free for the second editor (%s)' % ', '.join(map(str, SECOND_PORTS)))
        try:
            cls.second_ws = cls._workspace('second editor')
            workspace_server.start(cls.second_ws, ports=SECOND_PORTS)
            cls.started.append(cls.second_ws)
        except BaseException:
            cls._clean()
            raise
        cls.second_url = workspace_server.read_record(cls.second_ws)['url']
        cls.second = EditorClient(cls.second_url)

    # ---- helpers ------------------------------------------------------------------------------------------------------
    def users_project(self, name, client=None):
        """A project the user made in an editor (never in this workspace): its id."""
        project_id, client = str(uuid.uuid4()), client or self.editor
        # (the map name the editor offers for that name, as its page takes one: a second project of one name gets another)
        output = client.post('/projects/output-names', dict(name=name, map='URB_Bar', target=None))['output']
        self.save_new(client, pf.project(project_id, name, output=output))
        return project_id

    def run_line(self, line, **values):
        """A documented line run with its placeholders filled: (exit status, answer)."""
        words = line.split()
        filled = []
        for w in words:
            m = re.fullmatch(r'<(\w+)>', w)
            filled.append(values[m.group(1)] if m else w)
        return self.mm(*filled)

    def step(self, starts, **values):
        line = next(l for l in documented() if l.startswith(starts))
        return self.run_line(line, **values)

    def project_file(self, store, project_id):
        return next(p for p in store.glob('*.json') if json.loads(p.read_text(encoding='utf-8')).get('id') == project_id)

    def test_project_folders_are_previewed_then_applied_and_listed_by_id(self):
        key = self.users_project('Move ' + uuid.uuid4().hex[:6])
        folder = 'Night ' + uuid.uuid4().hex[:6]
        def run(*args):
            code, result = self.mm(*args, '--editor', self.editor_url)
            self.assertEqual(code, 0, result)
            return result['data']
        def where():
            return next(p for p in run('projects')['projects'] if p['id'] == key)
        before = where()
        run('project-folder', 'create', folder)
        self.assertNotIn(folder, run('projects')['folders'])
        run('project-folder', 'create', folder, '--apply')
        self.assertIn(folder, run('projects')['folders'])
        move = ('project-folder', 'move', key, '--to', folder)
        run(*move)
        self.assertEqual(where(), before)
        run(*move, '--apply')
        self.assertEqual(where()['path'], folder + '/' + before['path'])
        run('project-folder', 'rename', folder, '--to', folder + ' edition', '--apply')
        self.assertEqual(where()['folder'], folder + ' edition')
        run('project-folder', 'remove', folder + ' edition', '--apply')
        self.assertEqual(where(), before)

    def keys(self):
        return sorted(p.parent.name for p in self.ws.maps.glob('*/map.json'))

    def held(self, key):
        return project_patch.Copy(self.ws, MapFolder(self.ws, key).record()['id']).document

    # ---- the documented sequence ------------------------------------------------------------------------------------------
    def test_the_skill_documents_the_list_the_fetch_by_id_and_the_fetch_by_key(self):
        lines = documented()
        self.assertIn('projects --editor <url>', lines)
        self.assertIn('fetch <id> --editor <url> --key <key>', lines)
        self.assertIn('fetch --from-key <key> --editor <url>', lines)
        self.assertNotIn('fetch <key> --editor', ' | '.join(lines))      # a key is never given where a project is

    def test_projects_of_one_name_are_told_apart_by_id(self):
        name = 'Twin %s' % uuid.uuid4().hex[:6]
        first, second = self.users_project(name), self.users_project(name)
        before = self.keys()
        code, answer = self.mm('fetch', name, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (2, 'ambiguous'), answer)
        self.assertEqual(self.keys(), before)                                       # nothing fetched
        code, answer = self.step('projects', url=self.editor_url)
        self.assertEqual(code, 0, answer)
        listed = [p for p in answer['data']['projects'] if p.get('name') == name]
        self.assertEqual(sorted(p['id'] for p in listed), sorted([first, second]))
        self.assertTrue(all(p['sameName'] == 2 for p in listed))
        for word, ids in [(name.upper(), [first, second]), (first, [first]), ('no-such-project', [])]:
            code, answer = self.mm('projects', '--editor', self.editor_url, '--filter', word)
            self.assertEqual(code, 0, answer)
            matches = answer['data']['projects']
            self.assertEqual(sorted(p['id'] for p in matches), sorted(ids))
            self.assertTrue(all(p['sameName'] == 2 for p in matches))
        key = 'twin-' + uuid.uuid4().hex[:6]
        code, answer = self.step('fetch <id>', id=second, url=self.editor_url, key=key)
        self.assertEqual((code, answer['data']['id'], answer['data']['key']), (0, second, key), answer)
        code, answer = self.step('fetch --from-key', key=key, url=self.editor_url)
        self.assertEqual((code, answer['data']['id'], answer['target']), (0, second, key), answer)
        self.assertEqual(self.held(key)['id'], second)
        code, answer = self.step('projects', url=self.editor_url)
        self.assertEqual(next(p for p in answer['data']['projects'] if p.get('id') == second)['key'], key)

    def test_a_key_that_is_another_projects_name_fetches_the_bound_project(self):
        bound = self.users_project('Harbour Night %s' % uuid.uuid4().hex[:6])
        key = 'harbour-' + uuid.uuid4().hex[:6]
        self.assertEqual(self.step('fetch <id>', id=bound, url=self.editor_url, key=key)[0], 0)
        other = self.users_project(key)                                             # the user names a project after the key
        before = self.keys()
        # the old instruction (the key where a project is meant) is refused, not taken as the other project's name
        code, answer = self.mm('fetch', key, '--editor', self.editor_url)
        self.assertEqual(self.keys(), before, answer)                               # no suffixed key, nothing fetched
        self.assertEqual((code, answer['data']['code']), (3, 'key-not-name'), answer)
        self.assertIn('fetch --from-key %s --editor %s' % (key, self.editor_url), answer['next'])
        self.assertIn(other, answer['summary'])
        code, answer = self.step('fetch --from-key', key=key, url=self.editor_url)
        self.assertEqual((code, answer['data']['id'], answer['target']), (0, bound, key), answer)
        self.assertEqual(self.held(key)['id'], bound)
        self.assertEqual(self.keys(), before)

    def test_a_renamed_project_is_still_fetched_by_its_key(self):
        bound = self.users_project('Quarry %s' % uuid.uuid4().hex[:6])
        key = 'quarry-' + uuid.uuid4().hex[:6]
        self.assertEqual(self.step('fetch <id>', id=bound, url=self.editor_url, key=key)[0], 0)
        renamed = self.edit(self.editor, bound, lambda d: d.update(name='Quarry at dawn %s' % key))
        code, answer = self.step('fetch --from-key', key=key, url=self.editor_url)
        self.assertEqual((code, answer['data']['id'], answer['data']['name']), (0, bound, renamed['name']), answer)
        self.assertEqual(self.held(key)['name'], renamed['name'])
        self.assertEqual(read_json(MapFolder(self.ws, key).published / 'baseline.json'), renamed)

    def test_a_bound_project_that_is_gone_is_never_looked_for_by_name(self):
        name = 'Gone %s' % uuid.uuid4().hex[:6]
        bound = self.users_project(name)
        key = 'gone-' + uuid.uuid4().hex[:6]
        self.assertEqual(self.step('fetch <id>', id=bound, url=self.editor_url, key=key)[0], 0)
        self.project_file(self.user_ws.projects, bound).unlink()                   # deleted by the user
        self.users_project(name)                                                   # and another of its name made
        held = self.held(key)
        code, answer = self.step('fetch --from-key', key=key, url=self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'no-project'), answer)
        self.assertEqual(self.held(key), held)                                     # the copy and its project as they were
        self.assertEqual(MapFolder(self.ws, key).record()['id'], bound)

    def test_a_key_bound_to_one_editor_is_never_fetched_from_another(self):
        bound = self.users_project('Depot %s' % uuid.uuid4().hex[:6])
        key = 'depot-' + uuid.uuid4().hex[:6]
        self.assertEqual(self.step('fetch <id>', id=bound, url=self.editor_url, key=key)[0], 0)
        # the second editor holds a project of the same id (a copy of the file): still another store
        source = self.project_file(self.user_ws.projects, bound)
        self.second_ws.projects.mkdir(parents=True, exist_ok=True)
        (self.second_ws.projects / source.name).write_bytes(source.read_bytes())
        self.assertEqual(self.second.project(bound)['id'], bound)
        held = self.held(key)
        code, answer = self.step('fetch --from-key', key=key, url=self.second_url)
        self.assertEqual((code, answer['data']['code']), (3, 'other-editor'), answer)
        self.assertEqual(answer['next'], 'mapmaker fetch --from-key %s --editor %s' % (key, self.editor_url))
        self.assertEqual(self.held(key), held)

    def test_a_key_never_fetched_or_published_names_no_project(self):
        key = 'k' + uuid.uuid4().hex[:8]
        MapFolder(self.ws, key).write_record(id=str(uuid.uuid4()), name='Made here', map='URB_Bar')
        code, answer = self.step('fetch --from-key', key=key, url=self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'not-bound'), answer)
        code, answer = self.mm('fetch', '--from-key', 'no-such-key', '--editor', self.editor_url)
        self.assertEqual(code, 4, answer)
        with self.assertRaises(SystemExit) as caught:                              # a project and a key: one or the other
            self.mm('fetch', 'x', '--from-key', key, '--editor', self.editor_url)
        self.assertEqual(caught.exception.code, 2)
        code, answer = self.mm('fetch', '--from-key', key, '--key', 'other', '--editor', self.editor_url)
        self.assertEqual((code, answer['status']), (2, 'usage'), answer)

    def test_a_file_the_editor_cant_read_is_listed_apart_from_a_project_it_does_not_have(self):
        broken = self.user_ws.projects / ('Broken %s.json' % uuid.uuid4().hex[:6])
        broken.write_text('{"id": ', encoding='utf-8')
        self.addCleanup(broken.unlink)
        code, answer = self.step('projects', url=self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertIn(broken.name, [e['file'] for e in answer['data']['unreadable']])
        self.assertNotIn(broken.name, [p['id'] for p in answer['data']['projects']] + [p['name'] for p in answer['data']['projects']])
        self.assertIn('unreadable', self.codes(answer))
        gone = str(uuid.uuid4())
        code, answer = self.mm('fetch', gone, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'no-project'), answer)
        self.assertIn('can\'t be read', answer['summary'])

    # ---- every next step keeps the editor it worked on -------------------------------------------------------------------
    def test_next_steps_name_the_editor_given(self):
        key, project_id = self.published('Next %s' % uuid.uuid4().hex[:6])
        code, answer = self.mm('patch', 'delete-base', key, 'Emitter_77')                # a patch names the map's own editor
        self.assertEqual(code, 0, answer)
        self.assertTrue(answer['next'].endswith('then mapmaker put %s --editor %s' % (key, self.editor_url)), answer['next'])
        self.edit(self.editor, project_id, lambda d: d['sun'].update(time=6.0))
        code, answer = self.mm('put', key, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'moved'), answer)
        self.assertTrue(answer['next'].startswith('mapmaker fetch --from-key %s --editor %s ' % (key, self.editor_url)), answer['next'])
        code, answer = self.mm('put', key, '--editor', self.editor_url)
        self.assertNotRegex(answer.get('next') or '', r'--editor(?! %s)' % re.escape(self.editor_url))
        code, answer = self.mm('publish', key, '--editor', self.editor_url)
        self.assertEqual(answer['next'], 'mapmaker put %s --editor %s' % (key, self.editor_url))


if __name__ == '__main__':
    unittest.main()
