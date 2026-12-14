"""The second worked example, examples/depot-gate (a change to a project the user already has), run as its README
writes it: every `mapmaker` line it shows that the made-up game can run, its placeholders filled, in its order, with
its own change list (changes.json), against two stand-in editors: a real editor server standing for the user's (with a
proxy in front of it that can lose an answer), and a stand-in for the workspace's own server (its piece library and
project routes). The user's project is made in their editor as a user makes one (saved, a picture set, then a crate
moved off the grid and a mission added by hand); the fresh workspace never generated it. Each step is judged by what
the editor's store holds after it (the saved document field by field, the picture's bytes, the writes that reached
it), and the README's diff and put preview are held to what the commands answer. No game install is read, and nothing
talks to the main editor's port."""
import json
import re
import shutil
import textwrap
import unittest
import uuid

import mapmaking_fixtures as fx
import edit_fixtures as ef
import patch_fixtures as pf
import spine_fixtures as sf
from command_results import Result
from map_runs import MapFolder, read_json
import patch_ops
import project_patch
import workspace

EXAMPLES = fx.HERE.parent / 'examples'
EXAMPLE = EXAMPLES / 'depot-gate'
README = EXAMPLE / 'README.md'
CHANGES = EXAMPLE / 'changes.json'
P = ef.P
Z = ef.ORIGIN[2]
BLOCK = '00000000-0000-4000-8000-000000000003'
CRATE1, CRATE2 = 'XComLevelActor_7_copy1', 'XComLevelActor_7_copy2'
ON_GRID = [144.0, 2789.5, Z]                    # where the user's crate stood before they moved it by hand
OFF_GRID = [109.37, 2789.5, Z]                  # where they moved it, with Snap off
LATER = [312.5, 2801.25, Z]                     # the other crate, moved by hand while the change was in review
# what the change list asks for, and the links it needs: nothing else may differ between the user's save and the put
ASKED = ['added', 'added', 'added', 'groups', 'groups', 'nextSerial', 'overrides']


def shown_lines(text):
    """Every `mapmaker ...` line the README shows, in its order, each as one line of words (a line may wrap)."""
    return [' '.join(m.group(1).split()) for m in re.finditer(r'`mapmaker ([^`]*)`', text)]


def block_after(text, marker):
    """The lines of the first fenced block after `marker` in the README, dedented."""
    start = text.index(marker)
    opening = text.index('```', start)
    body = text.index('\n', opening) + 1
    return textwrap.dedent(text[body:text.index('```', body)]).splitlines()


def text_of(answer):
    """A --json answer as mapmaker prints it without --json."""
    result = Result(answer['command'], answer.get('target'))
    result.status = None if answer['status'] == 'ok' else answer['status']
    result.revision, result.run, result.summary, result.next = (answer.get(k) for k in ('revision', 'run', 'summary', 'next'))
    result.findings, result.evidence = answer['findings'], answer['evidence']
    return result.lines()


def comparable(lines, url=None):
    """Lines with what differs from one run to another said as a placeholder: the editor's address, the base map's
    name, the server's times and the short hash of a picture."""
    out = []
    for line in lines:
        if url: line = line.replace(url, '<url>')
        line = re.sub(r'--proposal [0-9a-f]{64}', '--proposal <reference>', line)
        line = line.replace(ef.MAP, '<map>')
        line = re.sub(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', '<time>', line)
        line = line.replace(', savedAt <time> -> <time>', '')      # (two saves within a second have one time)
        out.append(re.sub(r'picture kept \([0-9a-f]{12}\)', 'picture kept (<hash>)', line))
    return out


class DepotGate(pf.Steps, pf.TwoEditors):
    """The example's story in one run: fetch, inspect, the change list, review, the whole diff, the put's preview, a
    save by the user that stops the put, the fetch and carry that follow, the preview again, a put whose answer is lost,
    and the recovery that settles it."""

    def setUp(self):
        super().setUp()
        self.readme = README.read_text(encoding='utf-8')
        self.lines = shown_lines(self.readme)
        self.fresh = workspace.Workspace(self.home / ('fresh %s' % uuid.uuid4().hex[:6]))
        workspace.init(self.fresh.root, game=self.game, stores={})
        self.addCleanup(shutil.rmtree, self.fresh.root, True)
        # the base map prepared in the workspace (what `mapmaker prepare <map>` leaves: its export in the cache), and
        # the workspace's own server: its piece library (the gate) and its project routes
        sf.write_scene(self.fresh.cache, ef.scene_data())
        self.stand = sf.Stand(self, self.fresh, library=ef.library())
        self.ran = []

    # ---- running the README's lines ------------------------------------------------------------------------------
    def mm_here(self, *argv):
        """mapmaker in the fresh workspace, as an agent runs it: (exit status, its JSON answer)."""
        with self.stand.serving():
            code, answer, err = sf.run_main(*argv, '--workspace', self.fresh.root)
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err)
        return code, answer

    def line(self, starts):
        """The README's first line that is `starts` or starts with it and a space."""
        found = [k for k, l in enumerate(self.lines) if l == starts or l.startswith(starts + ' ')]
        self.assertTrue(found, 'the README shows no line mapmaker %s' % starts)
        return found[0]

    def run_line(self, starts, **values):
        """The README's line that starts with `starts`, run with its placeholders filled: (exit status, answer)."""
        k = self.line(starts)
        self.ran.append(k)
        words = []
        for w in self.lines[k].split():
            m = re.fullmatch(r'<(\w+)>', w)
            if m:
                self.assertIn(m.group(1), values, 'a placeholder the test does not fill: %s' % w)
            words.append(values[m.group(1)] if m else values.get(w, w))
        if '--editor' in words:          # (never `--editor` alone: that is the main editor's port)
            self.assertTrue(words.index('--editor') + 1 < len(words) and words[words.index('--editor') + 1].startswith('http'), words)
        return self.mm_here(*words)

    # ---- the user's side ---------------------------------------------------------------------------------------------
    def users_project(self):
        """The user's depot as their editor keeps it: made (revision 1), a picture set (2), a crate moved off the grid
        and a mission added by hand (3). Gives the saved document."""
        document = ef.project_document(self.project_id, 'Depot')
        document.pop('picture')
        # (the map name the editor gives a new project of that name, as its page takes one)
        document['output'] = self.editor.post('/projects/output-names', dict(name='Depot', map=ef.MAP, target=None))['output']
        document['missions'] = [dict(record=0)]
        self.crate(document, CRATE1)['location'] = list(ON_GRID)
        self.save_new(self.editor, document, pf.png())

        def by_hand(doc):
            self.crate(doc, CRATE1)['location'] = list(OFF_GRID)
            doc['missions'] = [dict(record=0), dict(kind='TerrorSite')]
        return self.edit(self.editor, self.project_id, by_hand)

    def editor_project(self):
        return self.editor.project(self.project_id)

    def editor_picture(self, document):
        return self.editor.bytes('/projects/%s/picture.png' % self.project_id, query={'sha256': document['picture']['sha256']})

    def pictures_kept(self):
        """The picture files of the user's editor's store, with their bytes."""
        return {p: data for p, data in self.editor_files().items() if p.lower().endswith('.png')}

    def the_change_list(self, copy_now):
        """The example's changes.json with this project's id and the copy's hash and revision (what inspect gave)."""
        value = json.loads(CHANGES.read_text(encoding='utf-8'))
        value.update(project=self.project_id, copy=dict(sha256=copy_now['sha256'], revision=copy_now['revision']))
        path = self.fresh.root / 'changes.json'
        path.write_text(json.dumps(value, indent=1), encoding='utf-8', newline='\n')
        return path

    def working_copy(self):
        return project_patch.Copy(self.fresh, self.project_id).document

    def parts(self, diff):
        return sorted(c['part'] for c in diff['changes'])

    def asked_in(self, doc, before, skip=()):
        """The asked changes found in `doc`, made over `before` (the user's save): every other field as theirs but
        `skip`."""
        gate = self.crate(doc, 'XComDestructibleActor_80_copy5')
        self.assertEqual((gate['location'], gate['rotation'], gate['from']['actor']), ([-768.0, 3360.0, Z], [0, 0, 0], P + 'XComDestructibleActor_80'))
        lamps = sorted((r for r in doc['added'] if (r.get('template') or {}).get('kind') == 'point'), key=lambda r: r['location'])
        self.assertEqual([(r['location'], r['light']) for r in lamps],
                         [([x, 3312, 192], dict(color=[255, 214, 170], brightness=1.5, radius=512, falloffExponent=2.0, enabled=True))
                          for x in (-864, -672)])
        deleted = [o['target']['actor'] for o in doc['overrides'] if o.get('deleted')]
        self.assertEqual(sorted(deleted), [P + 'XComDestructibleActor_71', P + 'XComLevelActor_60'])
        pair = [g for g in doc['groups'] if g['breakTogether']]
        self.assertEqual([sorted(json.dumps(m, sort_keys=True) for m in g['members']) for g in pair], [sorted(json.dumps(m, sort_keys=True) for m in [
            dict(added=P + 'CoverBlock_copy3'), dict(added=gate['actor']),
            dict(package=ef.MAP, level='base', actor=P + 'XComDestructibleActor_72')])])
        self.assertEqual(doc['nextSerial'], 7)
        # the user's records, byte for byte, and every other field as their save has it
        new = {gate['actor']} | {r['actor'] for r in lamps}
        self.assertEqual([r for r in doc['added'] if r['actor'] not in new], before['added'])
        self.assertEqual([g for g in doc['groups'] if not g['breakTogether']], [g for g in before['groups'] if not g['breakTogether']])
        for key in sorted(set(before) | set(doc)):
            if key not in ('added', 'overrides', 'groups', 'nextSerial', 'revision', 'savedAt') + tuple(skip):
                with self.subTest(field=key):
                    self.assertEqual(doc.get(key), before.get(key))

    # ---- the story ---------------------------------------------------------------------------------------------------
    def test_the_example_as_written(self):
        self.project_id = json.loads(CHANGES.read_text(encoding='utf-8'))['project']
        users = self.users_project()
        self.assertEqual((users['revision'], self.crate(users, CRATE1)['location'], len(users['missions'])), (3, OFF_GRID, 2))
        picture = self.editor_picture(users)
        pictures = self.pictures_kept()
        proxy = self.proxy()
        url = proxy.url
        self.stand.projects.serve(self.project_id)

        # 1. find it and fetch it, by its id
        code, answer = self.run_line('projects --editor', url=url)
        self.assertEqual(code, 0, answer)
        self.assertEqual([(p['id'], p['name'], p['revision']) for p in answer['data']['projects']], [(self.project_id, 'Depot', 3)])
        code, answer = self.run_line('fetch <id>', id=self.project_id, url=url)
        self.assertEqual((code, answer['data']['key'], answer['data']['revision'], answer['data']['picture']), (0, 'depot', 3, 'present'), answer)
        folder = MapFolder(self.fresh, 'depot')
        self.assertEqual(read_json(folder.published / 'baseline.json'), users)
        self.assertEqual((folder.published / 'picture.png').read_bytes(), picture)
        self.assertTrue(patch_ops.same_content(self.working_copy(), users))
        self.assertLess(self.line('prepare <map>'), self.line('inspect depot'))     # (stood in for here: the export is written)

        # 2. find the targets
        code, answer = self.run_line('inspect depot --text fence')
        self.assertEqual(code, 0, answer)
        entries = {e['target']: e for e in answer['data']['entries']}
        self.assertEqual(sorted(entries), ['base:XComDestructibleActor_%d' % n for n in (70, 71, 72, 80)])
        self.assertEqual([entries['base:XComDestructibleActor_%d' % n].get('group') for n in (70, 71, 72)], [None, ef.PAIR_GROUP, ef.PAIR_GROUP])
        shown = block_after(self.readme, '`mapmaker inspect depot --text fence`')
        self.assertEqual(shown, [l.split(' @ ')[0].strip() for l in text_of(answer) if l.startswith('  [thing]')])
        copy_now = answer['data']['copy']
        code, answer = self.run_line('inspect depot --kind cover')
        self.assertEqual([(e['target'], e['group']) for e in answer['data']['entries']], [('added:' + BLOCK, ef.PAIR_GROUP)])
        code, answer = self.run_line('inspect depot --target')
        self.assertEqual((code, [e['name'] for e in answer['data']['entries']]), (0, ['FenceSection']), answer)
        code, answer = self.run_line('sources resolve depot')
        self.assertEqual((code, answer['data']['sources']['FenceGate']['size']), (0, [96, 12, 120]), answer)

        # 3. the change list, applied in the workspace alone
        listed = self.the_change_list(copy_now)
        code, applied = self.run_line('patch apply depot', **{'changes.json': listed})
        self.assertEqual((code, applied['revision']), (0, 4), applied)
        code, again = self.mm_here('patch', 'apply', 'depot', listed)                  # given again: answered, nothing changed
        self.assertEqual((code, again['data']['retried'], again['revision']), (0, True, 4), again)
        self.assertIn('Operation fence-gate saved in the working copy as revision 4: added 3 added; overrides 1 deleted; groups 1 added, '
                      '1 removed; nextSerial 1 changed.', self.readme.replace('\n', ' '))
        self.assertTrue(applied['summary'].startswith('Operation fence-gate saved in the working copy as revision 4: added 3 added; '
                                                      'overrides 1 deleted; groups 1 added, 1 removed; nextSerial 1 changed'), applied['summary'])
        self.asked_in(self.working_copy(), users)
        self.assertEqual(proxy.writes(), [])

        # 4. review: both sides compiled, the whole diff, the put's preview; nothing written
        code, review = self.run_line('review depot')
        self.assertEqual((code, review['data']['new']), (0, []), review)
        code, diff = self.run_line('diff depot@baseline depot')
        self.assertEqual((code, self.parts(diff['data']['diff'])), (0, ASKED), diff)
        self.assertEqual(comparable(block_after(self.readme, 'mapmaker diff depot@baseline depot`: the whole difference')),
                         comparable(text_of(diff)))
        code, preview = self.run_line('put depot --editor', url=url)
        self.assertEqual((code, self.parts(preview['data']['diff'])), (0, ASKED), preview)
        self.assertEqual(comparable(block_after(self.readme, 'mapmaker put depot --editor <url>`: what would be sent')),
                         comparable(text_of(preview), url))
        self.assertEqual(proxy.writes(), [])
        self.assertEqual(self.editor_project(), users)

        # 5. the user saves again while the change is in review: the put stops and writes nothing; fetched again, the
        # user's edit carried onto the copy, the same change previewed on their new save
        later = self.edit(self.editor, self.project_id, lambda d: self.crate(d, CRATE2).update(location=list(LATER)))
        before = self.editor_files()
        code, stopped = self.run_line('put depot --editor <url> --proposal <reference> --apply', url=url, reference=preview['data']['proposal'])
        self.assertEqual((code, stopped['data']['code']), (3, 'moved'), stopped)
        self.assertEqual(self.editor_files(), before)
        self.assertEqual(proxy.writes(), [])
        self.assertTrue(stopped['next'].startswith('mapmaker fetch --from-key depot --editor %s ' % url), stopped['next'])
        code, fetched = self.run_line('fetch --from-key depot', url=url)
        self.assertEqual((code, fetched['data']['code']), (3, 'copy-changed'), fetched)
        self.assertEqual(read_json(folder.published / 'baseline.json'), later)
        self.assertEqual(self.crate(self.working_copy(), CRATE2)['location'], self.crate(users, CRATE2)['location'])     # (kept)
        code, carried = self.run_line('patch carry-edits depot')
        self.assertEqual((code, carried['data']['left']), (0, []), carried)
        self.assertEqual(folder.record()['copy']['base'], 4)
        self.asked_in(self.working_copy(), later)
        code, review = self.mm_here('review', 'depot', '--no-pictures')
        self.assertEqual((code, review['data']['new']), (0, []), review)
        code, diff = self.mm_here('diff', 'depot@baseline', 'depot')
        self.assertEqual(self.parts(diff['data']['diff']), ASKED)
        code, preview = self.mm_here('put', 'depot', '--editor', url)
        self.assertEqual((code, preview['revision'], self.parts(preview['data']['diff'])), (0, 4, ASKED), preview)
        self.assertEqual(self.editor_files(), before)

        # 6. the put whose answer is lost (and the read after it): its outcome unknown, a second put refused, and the
        # recovery that finds it made and settles it without a second write
        path = '/projects/%s/project.json' % self.project_id
        proxy.calls.clear()
        proxy.rule('GET', path, 'pass')                     # the read before the put
        proxy.rule('PUT', path, 'drop-after')               # the save made, its answer lost
        proxy.rule('GET', path, 'drop-before')              # the read after the lost answer
        code, lost = self.mm_here('put', 'depot', '--editor', url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual((code, lost['data']['code'], lost['data']['outcome']), (4, 'unknown-outcome', 'unknown'), lost)
        self.assertTrue(lost['next'].startswith('mapmaker recover depot --editor %s ' % url), lost['next'])
        self.assertEqual(self.editor_project()['revision'], 5)
        code, again = self.mm_here('put', 'depot', '--editor', url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual((code, again['data']['code']), (3, 'pending'), again)
        code, said = self.run_line('recover depot --editor', url=url)
        self.assertEqual((code, said['data']['decision']['action']), (0, 'finalize'), said)
        self.assertEqual(said['summary'], 'Would take the editor\'s project as the baseline: nothing is sent. Nothing was written.')
        code, done = self.run_line('recover depot --editor <url> --apply', url=url)
        self.assertEqual((code, done['revision']), (0, 5), done)
        self.assertEqual(proxy.writes(), [('PUT', path)])                               # one write in all
        final = self.editor_project()
        self.assertEqual(final['revision'], 5)
        self.assertEqual(read_json(folder.published / 'baseline.json'), final)
        self.assertIsNone(project_patch.Transfer.pending(folder.published, 'depot'))
        self.assertTrue(patch_ops.same_content(self.working_copy(), final))                # the working copy is the save
        self.assertEqual(folder.record()['copy']['base'], 5)

        # the user's editor holds their revision 4 and the asked change, field by field; the hand edits and the picture
        # untouched
        self.asked_in(final, later)
        self.assertEqual((self.crate(final, CRATE1)['location'], self.crate(final, CRATE2)['location']), (OFF_GRID, LATER))
        self.assertEqual(final['missions'], [dict(record=0), dict(kind='TerrorSite')])
        self.assertEqual((final['picture'], self.editor_picture(final)), (users['picture'], picture))
        self.assertEqual(self.pictures_kept(), pictures)
        self.assertEqual(self.parts(patch_ops.diff(later, final)), ASKED)
        # every line run is the README's, in the README's order
        self.assertEqual(self.ran, sorted(self.ran))


class Listed(unittest.TestCase):
    def test_the_example_is_listed_and_its_change_list_is_the_one_shown(self):
        listed = [l.split('#', 1)[0].strip() for l in (EXAMPLES / 'EXAMPLES.txt').read_text(encoding='utf-8').splitlines()]
        self.assertIn('depot-gate', listed)
        text = README.read_text(encoding='utf-8')
        shown = re.search(r'<!-- changes -->\s*```json\n(.*?)```', text, re.S).group(1)
        self.assertEqual(json.loads(shown), json.loads(CHANGES.read_text(encoding='utf-8')))
        self.assertEqual(CHANGES.read_bytes().count(b'\r'), 0)


if __name__ == '__main__':
    unittest.main()
