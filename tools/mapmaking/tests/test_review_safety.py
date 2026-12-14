"""Project handoff regressions from EXP-157, on disposable editors."""
import json
import uuid

import patch_fixtures as pf
from projects import ProjectStore


class Safety(pf.Steps, pf.TwoEditors):
    def test_variants_keep_the_edited_layout_but_have_independent_identities(self):
        key, pid = self.published('Variant ' + uuid.uuid4().hex[:6])
        self.by_hand(pid)
        self.assertEqual(self.mm('fetch', '--from-key', key, '--editor', self.editor_url)[0], 0)
        source = self.editor.project(pid)
        for kind, expected in [('landed', 'LandedUFO'), ('crash', 'Crash')]:
            into = key + kind
            code, result = self.mm('variant', key, into, '--mission', kind, '--ship', 'eShip_UFOSmallScout')
            self.assertEqual(code, 0, result)
            doc = self.work.project(result['data']['id'])
            self.assertNotEqual(doc['id'], pid)
            self.assertNotEqual(doc['output'], source['output'])
            self.assertEqual(doc['added'], source['added'])
            self.assertEqual(doc['missions'], [dict(kind=expected, ship='eShip_UFOSmallScout')])
            self.assertNotIn('picture', doc)
            self.assertEqual(self.mm('diff', into + '@parent', into)[0], 0)
            self.assertEqual(self.mm('variant', key, into)[0], 3)
        self.assertEqual(self.editor.project(pid), source)

    def test_shared_copy_at_same_revision(self):
        key, pid = self.published('Shared ' + uuid.uuid4().hex[:6])
        self.assertEqual(self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=0,96,0')[0], 0)
        path = ProjectStore(self.user_ws.projects).path(pid)
        doc = json.loads(path.read_bytes())
        doc['missions'].append(dict(kind='TerrorSite'))
        self.crate(doc)['location'][0] = 109.37
        path.write_bytes(json.dumps(doc).encode())
        self.assertEqual(self.mm('fetch', '--from-key', key, '--editor', self.editor_url)[0], 3)
        self.assertEqual(self.mm('put', key, '--editor', self.editor_url)[0], 3)
        code, carried = self.mm('patch', 'carry-edits', key)
        self.assertEqual(code, 0, carried)
        code, done = self.approved('put', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, done)
        saved = self.editor.project(pid)
        self.assertEqual(self.crate(saved)['location'][0], 109.37)
        self.assertEqual(self.crate(saved, '_copy6')['location'][1], 384)
        self.assertEqual(saved['missions'], doc['missions'])

    def test_preview_is_specific_to_the_copy(self):
        key, pid = self.made_here('Approval ' + uuid.uuid4().hex[:6])
        for command in ('publish', 'put'):
            args = command, key, '--editor', self.editor_url
            before = self.editor_files()
            code, preview = self.mm(*args)
            self.assertEqual(code, 0, preview)
            token = preview['data']['proposal']
            self.assertEqual(self.mm(*args, '--apply')[0], 2)
            self.assertEqual(self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=0,96,0')[0], 0)
            self.assertEqual(self.mm(*args, '--proposal', token, '--apply')[0], 3)
            self.assertEqual(self.editor_files(), before)
            self.assertEqual(self.approved(*args)[0], 0)
            self.assertEqual(self.mm('patch', 'move', key, 'XComDestructibleActor_22_copy6=0,24,0')[0], 0)

    def test_draft_blocks_focused_and_list_edits(self):
        key, pid = self.published('Draft ' + uuid.uuid4().hex[:6])
        doc, data, digest, _ = ProjectStore(self.ws.projects).capture(pid)
        self.draft(pid, doc['revision'], self.work)
        edit = dict(format='mapmaker-changes', version=1, project=pid, operation='move',
                    copy=dict(sha256=digest, revision=doc['revision']),
                    changes=[dict(op='move', target='added:CoverBlock_copy4', by=[0, 96, 0])])
        path = self.home / 'edit.json'
        path.write_bytes(json.dumps(edit).encode())
        for argv in [('patch', 'apply', key, path), ('patch', 'move', key, 'CoverBlock_copy4=0,96,0'),
                     ('put', key, '--editor', self.editor_url), ('fetch', '--from-key', key, '--editor', self.editor_url)]:
            code, answer = self.mm(*argv)
            self.assertEqual((code, answer['data']['code']), (3, 'draft'), answer)
        self.assertEqual(ProjectStore(self.ws.projects).capture(pid)[1], data)
