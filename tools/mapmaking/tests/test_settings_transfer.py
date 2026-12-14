"""A setting changed on a project fetched from the user's editor and handed back (map_settings.py with
project_patch.py), against two real editor servers on a made-up game, as an agent runs the commands: the project
fetched cold into a workspace that has no base for it, its background sound saved in the working copy alone, the
whole difference from the baseline being that field, and put back to the editor, which then holds it with the user's
own edits. No game install is read, and nothing talks to the main editor's port."""
import io
import json
import sys
import unittest
import uuid

import patch_fixtures as pf      # (first: it puts tools/ and the suite's folders on the path)
import prefab_fixtures as pfx
from map_runs import MapFolder
import mapmaker


class FetchedSettings(pf.TwoEditors):
    def mm(self, *argv):
        out, err, real = io.StringIO(), io.StringIO(), (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = out, err
        try: code = mapmaker.main(['--json', '--workspace', str(self.ws.root)] + [str(a) for a in argv])
        finally: sys.stdout, sys.stderr = real
        answer = json.loads(out.getvalue())
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err.getvalue())
        return code, answer

    def test_a_sound_set_on_a_fetched_project_goes_back_with_the_users_edits(self):
        # the base map's export in the workspace (the settings read its own sound from it): the Bar of the made-up game
        pfx.write_scene(self.ws.cache, dict(pfx.scene_data(), name=pf.SOURCE['map'], exporterVersion=pf.SOURCE['exporterVersion'],
                                            source=dict(file='<game>/URB_Bar.upk', sha256=pf.SOURCE['sha256'])))
        project_id, name = str(uuid.uuid4()), 'Sound %s' % uuid.uuid4().hex[:6]
        self.save_new(self.editor, pf.project(project_id, name))
        users = self.edit(self.editor, project_id, lambda d: d['missions'].append(dict(kind='TerrorSite')))     # the user's own
        code, answer = self.mm('fetch', project_id, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        key = answer['target']
        folder = MapFolder(self.ws, key)
        self.assertFalse(folder.base_file.exists())
        code, sound = self.mm('settings', 'sound', key, 'Rooftop', 'wind')
        self.assertEqual((code, sound['data']['keptInBase'], sound['data']['owner']), (0, [], 'user'), sound)
        self.assertIn('working-copy', [f['code'] for f in sound['findings']])
        self.assertFalse(folder.base_file.exists())
        code, diff = self.mm('diff', key + '@baseline', key)
        self.assertEqual([c['part'] for c in diff['data']['diff']['changes']], ['backgroundSound'])
        before = self.editor_files()
        code, put = self.mm('put', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, put)
        self.assertEqual(self.editor_files(), before)       # (a preview writes nothing)
        code, put = self.mm('put', key, '--editor', self.editor_url, '--proposal', put['data']['proposal'], '--apply')
        self.assertEqual(code, 0, put)
        saved = self.editor.project(project_id)
        self.assertEqual((saved['revision'], saved['backgroundSound']), (users['revision'] + 1, dict(cue='SoundAmbience.RooftopWind01Cue')))
        self.assertEqual(saved['missions'], users['missions'])
        self.assertFalse(folder.base_file.exists())


if __name__ == '__main__':
    unittest.main()
