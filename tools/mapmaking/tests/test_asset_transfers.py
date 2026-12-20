"""The user's asset library for an agent (asset_transfers.py; the asset library plan, 22.2 and 22.4), against two real
editor servers on a made-up game: the workspace's own and one standing for the user's editor, each with its own
assets folder, a proxy in front of the user's editor losing what a test names. An agent lists the user's models and
copies one whole into the workspace; offers a model of its own (a preview writes a proposal and nothing else, the
offer is written only with that proposal and --apply, while the user's library is as reviewed); is refused, with
nothing written, a different model of that id, one the user saved since, a stale review and an editor older than it;
publishes a map once its models are there; and settles an offer or a fetch cut short. Each case is judged by the user's
assets folder's files afterwards and the requests that reached it, never by an exit code alone. Every model is made by
the test."""
import json
import os
from pathlib import Path
import socket
import tempfile
import unittest
import uuid
import zipfile

import patch_fixtures as pf
import mapmaking_fixtures as fx
from mapmaking_fixtures import box_model
from map_runs import read_json
import asset_store

P = pf.PL


def model_record(n, asset='market-stall', at=(96, 96, 0), revision=1):
    return {'id': '00000000-0000-4000-8000-%012d' % (900 + n), 'actor': P + 'XComLevelActor_2_copy%d' % (900 + n),
            'from': dict(package='URB_Bar', level='base', actor=P + 'XComLevelActor_2'),
            'components': [P + 'XComLevelActor_2.StaticMeshComponent_0'], 'location': list(at), 'rotation': [0, 0, 0],
            'prefab': None, 'partner': None,
            'generated': {'kind': 'model', 'version': 1, 'model': {'asset': asset, 'revision': revision}}}


class AssetTransfers(pf.Steps, pf.TwoEditors):
    @classmethod
    def setUpClass(cls):
        # (this file's own ports: 8790-8791 the workspace's, 8792-8793 the user's editor's)
        saved = pf.WORK_PORTS, pf.USER_PORTS
        pf.WORK_PORTS, pf.USER_PORTS = range(8790, 8792), range(8792, 8794)
        try:
            super().setUpClass()
        finally:
            pf.WORK_PORTS, pf.USER_PORTS = saved

    # ---- helpers --------------------------------------------------------------------------------------------------------
    def setUp(self):
        super().setUp()
        self.tag = uuid.uuid4().hex[:6]

    def ours(self):
        return asset_store.AssetStore(self.ws.settings()['assets'])

    def theirs(self):
        return asset_store.AssetStore(self.user_ws.settings()['assets'])

    def mine(self, aid, size=(2.0, 1.0, 4.0)):
        """A model imported into the workspace (as `asset import <file>` imports one)."""
        self.ours().import_model(box_model(size), name=aid.replace('-', ' ').title(), asset_id=aid, file_name='%s.glb' % aid)
        return aid

    def users(self, aid, size=(2.0, 1.0, 4.0)):
        """A model the user imported into their editor's library."""
        self.theirs().import_model(box_model(size), name=aid.replace('-', ' ').title(), asset_id=aid, file_name='%s.glb' % aid)
        return aid

    def library_files(self):
        """Every file of the user's assets folder but the lock, with its bytes."""
        root = self.user_ws.settings()['assets']
        from pathlib import Path
        out = {}
        for path in sorted(Path(root).rglob('*')):
            if path.is_file() and path.name != 'store.lock':
                out[str(path.relative_to(root))] = path.read_bytes()
        return out

    def models_of(self, files):
        return sorted({p.split('\\')[1] if '\\' in p else p.split('/')[1] for p in files if p.startswith('models')})

    def offer(self, aid, *more, url=None):
        """The preview of an offer: (status, answer)."""
        return self.mm('asset', 'import', aid, '--editor', url or self.editor_url, *more)

    def offered(self, aid, *more, url=None):
        """An offer as an agent makes it on the user's yes: the preview, then --proposal <reference> --apply."""
        code, preview = self.offer(aid, *more, url=url)
        self.assertEqual(code, 0, preview)
        return self.mm('asset', 'import', aid, '--editor', url or self.editor_url, *more, '--proposal',
                       preview['data']['proposal'], '--apply')

    # ---- reads ------------------------------------------------------------------------------------------------------------
    def test_an_agent_lists_the_users_models_and_fetches_one_whole(self):
        aid = self.users('stall-%s' % self.tag)
        before = self.library_files()
        code, answer = self.mm('asset', 'list', '--editor', self.editor_url, aid)
        self.assertEqual(code, 0, answer)
        row, = [r for r in answer['data']['models'] if r['id'] == aid]
        self.assertEqual((row['revision'], row['facts']['tiles'], row['facts']['triangles'], row['here']), (1, [1.33, 2.67], 12, None))
        self.assertEqual(len(row['digest']), 64)
        self.assertGreater(row['weight']['memory'], 0)
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.library_files(), before)                      # only read there
        record, files, digest = self.ours().capture('model', aid)
        theirs = self.theirs().capture('model', aid)
        self.assertEqual((record['revision'], record['created'], record['origin'], digest), (1, theirs[0]['created'],
                                                                                              theirs[0]['origin'], theirs[2]))
        link = read_json(self.ws.state / 'asset-links' / ('model-%s.json' % aid))
        self.assertEqual((link['how'], link['theirs']['digest']), ('fetched', digest))
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url)       # the same: nothing copied
        self.assertEqual(code, 0, answer)
        self.assertIn('already', answer['summary'])
        code, answer = self.mm('asset', 'list', '--editor', self.editor_url, aid)
        self.assertIn('the same model', [r for r in answer['data']['models'] if r['id'] == aid][0]['here'])

    def test_a_fetch_never_writes_over_the_workspaces_own_model(self):
        aid = self.users('crate-%s' % self.tag)
        self.mine(aid, size=(1.0, 1.0, 1.0))                                # another model of that id, made here
        before = self.ours().capture('model', aid)
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'id-taken'), answer)
        self.assertIn('--as', answer['next'])
        self.assertEqual(self.ours().capture('model', aid)[2], before[2])
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url, '--as', aid + '-theirs')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.ours().capture('model', aid + '-theirs')[2], self.theirs().capture('model', aid)[2])

    def test_a_gltf_model_travels_whole_both_ways(self):
        from shared_fixtures import to_gltf
        text, files = to_gltf(box_model())
        given = {'Crate.gltf': text.encode() if isinstance(text, str) else text, **files}
        sizes = {n: len(b) for n, b in given.items()}
        aid = 'gltf-%s' % self.tag
        self.ours().import_gltf('Crate.gltf', sizes, given.__getitem__, name='Gltf Crate', asset_id=aid)
        sources = sorted(n for n in self.ours().load('model', aid)['files'] if n.startswith('source/'))
        self.assertGreater(len(sources), 1)
        code, answer = self.offered(aid)
        self.assertEqual(code, 0, answer)
        held = self.theirs().load('model', aid)
        self.assertEqual(sorted(n for n in held['files'] if n.startswith('source/')), sources)
        self.assertEqual(held['origin']['sources'], self.ours().load('model', aid)['origin']['sources'])
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url, '--as', aid + '-back')
        self.assertEqual(code, 0, answer)
        self.assertEqual(sorted(self.ours().load('model', aid + '-back')['files']), sorted(held['files']))

    # ---- offers -----------------------------------------------------------------------------------------------------------
    def test_publish_waits_for_the_offer_and_the_offer_waits_for_the_users_yes(self):
        aid = self.mine('stall-%s' % self.tag)
        key, project_id = self.made_here('Stalls %s' % self.tag, added=[model_record(1, aid)])
        before = self.library_files()
        code, answer = self.mm('publish', key, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'assets-not-in-library'), answer)
        self.assertIn(aid, answer['summary'])
        self.assertIn('mapmaker asset import %s --editor %s --proposal' % (aid, self.editor_url), answer['next'])
        self.assertIsNone(self.editor.project_or_none(project_id))
        # the preview: a proposal, and nothing written there (permission off)
        code, preview = self.offer(aid, '--proposal')
        self.assertEqual(code, 0, preview)
        self.assertEqual(preview['data']['action'], 'add')
        self.assertIn('Nothing was written', preview['summary'])
        self.assertIn('user\'s yes', preview['summary'])
        reference = preview['data']['proposal']
        self.assertEqual(preview['next'], 'mapmaker asset import %s --editor %s --proposal %s --apply' % (aid, self.editor_url, reference))
        proposal = read_json(self.ws.state / 'asset-transfers' / ('model-%s' % aid) / 'proposals' / ('%s.json' % reference))
        self.assertEqual((proposal['action'], proposal['expected'], proposal['theirs']), ('add', 0, None))
        self.assertGreater(proposal['weight']['memory'], 0)
        self.assertEqual(self.library_files(), before)
        # --apply without the reference, or with another, writes nothing
        code, answer = self.mm('asset', 'import', aid, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, answer['data']['code']), (2, 'no-proposal'), answer)
        code, answer = self.mm('asset', 'import', aid, '--editor', self.editor_url, '--proposal', 'f' * 16, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'changed-since-review'), answer)
        self.assertEqual(self.library_files(), before)
        # the user's yes: written, the same content there
        code, answer = self.mm('asset', 'import', aid, '--editor', self.editor_url, '--proposal', reference, '--apply')
        self.assertEqual(code, 0, answer)
        held = self.theirs().capture('model', aid)
        self.assertEqual((held[0]['revision'], held[2]), (1, self.ours().capture('model', aid)[2]))
        self.assertFalse(list((self.theirs().root / '.workshop' / 'uploads').glob('*.glb')))          # the upload let go
        logged = [json.loads(line) for f in sorted(self.user_ws.logs.glob('editor-*.jsonl'))
                  for line in f.read_text(encoding='utf-8').splitlines() if '"asset"' in line]
        self.assertTrue(any(e.get('do') == 'offer' and e.get('by') == 'agent' and e.get('id') == aid
                            and e.get('proposal') == reference for e in logged), logged[-3:])
        # and the map is published
        code, answer = self.approved('publish', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        published = self.editor.project(project_id)
        self.assertEqual(published['added'][-1]['generated']['model']['asset'], aid)
        page = self.editor.get('/assets/models/%s.json' % aid)
        self.assertTrue(page['mesh']['url'].startswith('/cache-assets/'))
        self.assertTrue(self.editor.bytes(page['mesh']['url']).startswith(b'glTF'))
        # offered again: the very model, nothing to write
        code, answer = self.offer(aid)
        self.assertEqual((code, answer['data']['action']), (0, 'same'), answer)

    def test_an_offer_of_a_breaking_model_names_its_wreck(self):
        aid, wid = self.mine('crate-%s' % self.tag), self.mine('wreck-%s' % self.tag, size=(2.0, 0.5, 4.0))
        record = self.ours().load('model', aid)
        record['breaks'] = dict(hitPoints=60, wreck=dict(asset=wid, revision=1))
        self.ours().save('model', aid, record, expected=record['revision'])
        code, preview = self.offer(aid, '--proposal')
        self.assertEqual(code, 0, preview)
        self.assertEqual((preview['data']['wreck']['id'], preview['data']['wreck']['theirs']), (wid, None))
        warned = next(f for f in preview['findings'] if f['code'] == 'wreck-not-offered')
        self.assertIn('mapmaker asset import %s --editor %s --proposal' % (wid, self.editor_url), warned['message'])
        # (the wreck offered first: the model's preview says the user's library holds it as here)
        code, answer = self.offered(wid)
        self.assertEqual(code, 0, answer)
        code, preview = self.offer(aid, '--proposal')
        self.assertEqual(code, 0, preview)
        self.assertTrue(preview['data']['wreck']['same'])
        self.assertIn('wreck', [f['code'] for f in preview['findings']])
        code, answer = self.offered(aid)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.theirs().load('model', aid)['breaks']['wreck'], dict(asset=wid, revision=1))

    def test_a_newer_revision_is_offered_over_the_users_and_named_by_publish(self):
        aid = self.users('tank-%s' % self.tag)
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        code, answer = self.mm('asset', 'set', aid, '--cell', '12')
        self.assertEqual(code, 0, answer)
        key, _ = self.made_here('Tanks %s' % self.tag, added=[model_record(1, aid, revision=2)])
        code, answer = self.mm('publish', key, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'assets-older-in-library'), answer)
        self.assertIn('mapmaker asset import %s --editor' % aid, answer['next'])
        code, preview = self.offer(aid)
        self.assertEqual((code, preview['data']['action']), (0, 'revise'), preview)
        said = [f['message'] for f in preview['findings'] if f['code'] == 'proposal']
        self.assertIn('over the user\'s revision 1', said[0])
        self.assertIn('collision', [d['field'] for d in preview['data']['differs']])
        code, answer = self.mm('asset', 'import', aid, '--editor', self.editor_url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual(code, 0, answer)
        held = self.theirs().capture('model', aid)
        self.assertEqual((held[0]['revision'], held[0]['collision'], held[2]), (2, dict(mode='boxes', cell=12),
                                                                                self.ours().capture('model', aid)[2]))
        code, answer = self.approved('publish', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)

    def test_another_model_of_the_id_or_one_saved_since_is_never_written_over(self):
        aid = self.users('bench-%s' % self.tag)
        self.mine(aid, size=(3.0, 1.0, 1.0))                                  # the workspace's own, another model
        before, theirs = self.library_files(), self.theirs().capture('model', aid)[2]
        code, answer = self.offer(aid)
        self.assertEqual((code, answer['data']['code']), (3, 'id-taken'), answer)
        self.assertIn('--as <new id>', answer['next'])
        self.assertEqual(self.library_files(), before)
        code, answer = self.offered(aid, '--as', aid + '-2')
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.theirs().capture('model', aid)[2], theirs)
        self.assertEqual(self.theirs().capture('model', aid + '-2')[2], self.ours().capture('model', aid)[2])
        self.assertEqual(self.ours().capture('model', aid + '-2')[2], self.ours().capture('model', aid)[2])   # kept here too
        self.assertIn(aid + '-2', answer['next'])
        # a map naming the workspace's id is pointed at the new one
        key, _ = self.made_here('Benches %s' % self.tag, added=[model_record(1, aid)])
        code, answer = self.mm('publish', key, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'asset-offered-as'), answer)
        # the user saves their own since a fetch: theirs is never written over
        other = self.users('lamp-%s' % self.tag)
        self.assertEqual(self.mm('asset', 'fetch', other, '--editor', self.editor_url)[0], 0)
        self.assertEqual(self.mm('asset', 'set', other, '--density', '0.5')[0], 0)
        record = self.theirs().load('model', other)
        self.theirs().save('model', other, dict(record, size=1.5), expected=record['revision'])
        before = self.library_files()
        code, answer = self.offer(other)
        self.assertEqual((code, answer['data']['code']), (3, 'theirs-changed'), answer)
        self.assertEqual(self.library_files(), before)

    def test_a_stale_review_writes_nothing(self):
        aid = self.users('rack-%s' % self.tag)
        self.assertEqual(self.mm('asset', 'fetch', aid, '--editor', self.editor_url)[0], 0)
        self.assertEqual(self.mm('asset', 'set', aid, '--cell', '48')[0], 0)
        code, preview = self.offer(aid)
        self.assertEqual(code, 0, preview)
        record = self.theirs().load('model', aid)                           # the user renames theirs meanwhile
        self.editor.put('/assets/models/%s.json' % aid, dict(expectedRevision=record['revision'], changes=dict(name='Rack two')))
        before = self.library_files()
        code, answer = self.mm('asset', 'import', aid, '--editor', self.editor_url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'changed-since-review'), answer)
        self.assertIn('saved again', answer['summary'])
        self.assertEqual(self.library_files(), before)

    def test_an_older_editor_is_named_and_nothing_is_written(self):
        aid = self.mine('cart-%s' % self.tag)
        proxy = self.proxy()
        proxy.rule('GET', '/assets/library.json', 'refuse', times=10, status=404, words='Not found')
        before = self.library_files()
        for argv in (('asset', 'list', '--editor', proxy.url), ('asset', 'import', aid, '--editor', proxy.url),
                     ('asset', 'fetch', aid, '--editor', proxy.url)):
            code, answer = self.mm(*argv)
            self.assertEqual((code, answer['data']['code']), (4, 'old-editor'), answer)
            self.assertIn('xcom_editor.cmd restart', answer['next'])
        key, _ = self.made_here('Carts %s' % self.tag, added=[model_record(1, aid)])
        code, answer = self.mm('publish', key, '--editor', proxy.url)
        self.assertEqual((code, answer['data']['code']), (4, 'old-editor'), answer)
        self.assertEqual(self.library_files(), before)
        with socket.socket() as s:                              # (a port nothing answers on: closed as soon as found)
            s.bind(('127.0.0.1', 0))
            closed = s.getsockname()[1]
        code, answer = self.mm('asset', 'list', '--editor', 'http://127.0.0.1:%d' % closed)
        self.assertEqual(answer['data']['code'], 'no-editor', answer)

    def test_needs_names_the_fetch_and_the_offer(self):
        theirs, mine = self.users('pump-%s' % self.tag), self.mine('hose-%s' % self.tag)
        key, _ = self.made_here('Pumps %s' % self.tag, added=[model_record(1, theirs), model_record(2, mine, at=(300, 96, 0))])
        code, answer = self.mm('needs', key, '--editor', self.editor_url)
        rows = {r['id']: r for r in answer['data']['needs'] if r['role'] == 'asset'}
        self.assertEqual(rows[theirs]['state'], 'missing')
        self.assertEqual(rows[theirs]['next'], 'mapmaker asset fetch %s --editor %s' % (theirs, self.editor_url))
        self.assertEqual(rows[mine]['state'], 'present')
        self.assertEqual(rows[mine]['offer'], 'mapmaker asset import %s --editor %s --proposal' % (mine, self.editor_url))
        self.assertIn('need-offer', self.codes(answer))
        self.assertEqual(self.mm('asset', 'fetch', theirs, '--editor', self.editor_url)[0], 0)
        self.assertEqual(self.offered(mine)[0], 0)
        code, answer = self.mm('needs', key, '--editor', self.editor_url)
        self.assertTrue(all(r['state'] == 'present' and not r.get('offer') for r in answer['data']['needs'] if r['role'] == 'asset'), answer)

    def test_prefab_import_waits_for_the_offer(self):
        from prefabs import PrefabStore
        aid = self.mine('stand-%s' % self.tag)
        prefab_id, name = str(uuid.uuid4()), 'Stand %s' % self.tag
        document = pf.prefab(prefab_id, name)
        document['pieces'].append({k: v for k, v in model_record(1, aid).items() if k != 'id'})
        PrefabStore(self.ws.prefabs).save(prefab_id, document, 0)
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'assets-not-in-library'), answer)
        self.assertIn('mapmaker asset import %s' % aid, answer['next'])
        self.assertEqual(self.offered(aid)[0], 0)
        code, answer = self.mm('prefab', 'import', prefab_id, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)

    # ---- cut short --------------------------------------------------------------------------------------------------------
    def test_an_offer_cut_short_is_settled_by_recover_and_never_sent_again(self):
        aid = self.mine('drum-%s' % self.tag)
        code, preview = self.offer(aid)
        self.assertEqual(code, 0, preview)
        proxy = self.proxy()
        proxy.rule('POST', '/assets/models/%s/offer' % aid, 'drop-before', times=2)
        code, answer = self.mm('asset', 'import', aid, '--editor', proxy.url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual((code, answer['data']['code']), (4, 'unknown-outcome'), answer)
        self.assertIn('mapmaker asset recover %s' % aid, answer['next'])
        uploads = list((self.theirs().root / '.workshop' / 'uploads').glob('*.glb'))
        self.assertEqual(len(uploads), 1)                                  # an upload left waiting there
        code, answer = self.offer(aid)                                     # nothing more until it is settled
        self.assertEqual((code, answer['data']['code']), (3, 'pending'), answer)
        code, answer = self.mm('asset', 'recover', aid)                    # (without --editor: it asks for one)
        self.assertEqual(answer['data']['transfers'][0]['action'], 'ask', answer)
        before = self.library_files()
        code, answer = self.mm('asset', 'recover', aid, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['transfers'][0]['action']), (0, 'not-made'), answer)
        self.assertEqual(self.library_files(), before)                     # said, nothing done
        code, answer = self.mm('asset', 'recover', aid, '--editor', self.editor_url, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertIn('let go', answer['data']['transfers'][0]['words'])
        self.assertFalse(list((self.theirs().root / '.workshop' / 'uploads').glob('*.glb')))
        self.assertNotIn(aid, self.models_of(self.library_files()))
        self.assertEqual(len([c for c in proxy.calls if c[0] == 'POST' and c[1].startswith('/assets/models/')]), 2)
        self.assertEqual(self.offered(aid)[0], 0)                          # a new review goes through

    def test_an_offer_whose_answer_was_lost_is_read_back_as_made(self):
        aid = self.mine('keg-%s' % self.tag)
        code, preview = self.offer(aid)
        proxy = self.proxy()
        proxy.rule('POST', '/assets/models/%s/offer' % aid, 'drop-after')
        code, answer = self.mm('asset', 'import', aid, '--editor', proxy.url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual(code, 0, answer)
        self.assertIn('lost-answer', self.codes(answer))
        self.assertEqual(self.theirs().capture('model', aid)[2], self.ours().capture('model', aid)[2])
        self.assertEqual(len([c for c in proxy.calls if c[0] == 'POST' and c[1].startswith('/assets/models/')]), 1)
        self.assertFalse((self.ws.state / 'asset-transfers' / ('model-%s' % aid) / 'pending.json').exists())

    def test_a_fetch_cut_short_is_settled(self):
        aid = self.users('vat-%s' % self.tag)
        home = self.ws.state / 'asset-transfers' / ('model-%s' % aid)
        (home / 'op1').mkdir(parents=True)
        (home / 'op1' / 'model.glb').write_bytes(b'half a file')
        digest = self.theirs().capture('model', aid)[2]
        pf_record = dict(kind='fetch', id=aid, operation='op1', phase='prepared', source=aid, revision=1, digest=digest,
                         expected=0, editor=self.editor_url)
        (home / 'pending.json').write_text(json.dumps(pf_record), encoding='utf-8', newline='\n')
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (3, 'pending'), answer)
        code, answer = self.mm('asset', 'recover', aid)
        self.assertEqual(answer['data']['transfers'][0]['action'], 'not-made', answer)
        self.assertIn('half copied', answer['data']['transfers'][0]['words'])
        self.assertTrue((home / 'op1').is_dir())                         # said, nothing done
        code, answer = self.mm('asset', 'recover', aid, '--apply')
        self.assertEqual(code, 0, answer)
        self.assertFalse((home / 'op1').exists())
        self.assertEqual(self.ours().list('model', [aid]), [])
        self.assertEqual(self.mm('asset', 'fetch', aid, '--editor', self.editor_url)[0], 0)
        # one whose copy is whole but whose record was not finished: recorded as made
        (home / 'op2').mkdir(parents=True)
        (home / 'pending.json').write_text(json.dumps(dict(pf_record, operation='op2')), encoding='utf-8', newline='\n')
        (self.ws.state / 'asset-links' / ('model-%s.json' % aid)).unlink()
        code, answer = self.mm('asset', 'recover', aid, '--apply')
        self.assertEqual((code, answer['data']['transfers'][0]['action']), (0, 'finish'), answer)
        self.assertEqual(read_json(self.ws.state / 'asset-links' / ('model-%s.json' % aid))['theirs']['digest'], digest)

    def test_a_bundle_holding_other_files_is_refused(self):
        aid = self.mine('box-%s' % self.tag)
        record, files, _ = self.ours().capture('model', aid)
        import io
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as z:
            z.writestr('model.glb', files['model.glb'])
            z.writestr('../evil.txt', b'x')
        token = self.editor.json('POST', '/assets/uploads', raw=out.getvalue(), kind='application/zip',
                                 query={'name': 'x.zip', 'bundle': '1'})['upload']
        before = self.library_files()
        from editor_client import EditorError
        with self.assertRaises(EditorError) as caught:
            self.editor.post('/assets/models/%s/offer' % aid, dict(upload=token, record=record, expectedRevision=0))
        self.assertEqual((caught.exception.status, caught.exception.body['code']), (422, 'bundle'))
        self.assertEqual(self.models_of(self.library_files()), self.models_of(before))
        self.assertFalse(self.editor.get('/assets/offers/%s.json' % token)['waiting'])     # let go


STALLS = """\
def generate(ctx):
    d = ctx.doc
    d.model('market-stall', d.x(4), d.y(4), d.z(0), tag='stall')
    d.model('market-stall', d.x(8), d.y(4), d.z(0), deg=90, tag='turned stall')
"""


@unittest.skipUnless(os.environ.get('XCOM_PRE_RELEASE_TESTS'), 'a real quick build, run with --pre-release')
class AcceptedOffer(unittest.TestCase):
    """The acceptance run on the selected install, from a fresh workspace with the editor's own commands only: a model
    imported, placed by a generator on a New map, checked and built quick; publish refused, naming the offer; the
    offer previewed (nothing written), applied on the user's yes; publish then made, and the user's editor (a second
    scratch server on a test port, standing for theirs) holds the project and serves the model's page record and mesh.
    Nothing of this computer's own is written; no game runs."""

    def setUp(self):
        import settings
        import workspace
        import workspace_server
        game, why = settings.game_install(settings.load_settings())
        if not game or settings.game_kind(game) not in ('lwr', 'ew'):
            self.skipTest('requires Enemy Within or Long War Rebalance (%s)' % why)
        if not (settings.game_cooked(game) / 'CB2_MP_Blank.upk').is_file():
            self.skipTest('requires the blank stage on the selected install')
        if not fx.VENDOR.is_file() or any(workspace_server.port_taken(p) for p in (8794, 8795)):
            self.skipTest('requires installed viewer files and test ports 8794 and 8795')
        tmp = tempfile.TemporaryDirectory(prefix='asset-offer-')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        for name in ('work', 'user'):
            workspace.init(self.home / name)
        self.ws, self.user = workspace.Workspace(self.home / 'work'), workspace.Workspace(self.home / 'user')
        for ws, port in ((self.ws, 8794), (self.user, 8795)):
            self.addCleanup(workspace_server.stop, ws, wait=600)
            workspace_server.start(ws, ports=[port])
        self.url = workspace_server.read_record(self.user)['url']

    def command(self, *args, code=0):
        import spine_fixtures as sf
        got, result, err = sf.run_main(*args, '--workspace', self.ws.root)
        self.assertEqual(got, code, '%s\n%s\n%s' % (args, str(result)[:1700], err[-1200:]))
        return result

    def test_import_place_build_offer_and_publish(self):
        import map_runs
        from editor_client import EditorClient
        glb = self.home / 'Market Stall.glb'
        glb.write_bytes(box_model())
        self.command('asset', 'import', glb, '--id', 'market-stall')
        self.command('blank', 'Stalls', '--key', 'stalls', '--size', '20', '20', '6')
        map_runs.map_of(self.ws, 'stalls').generator.write_text(STALLS, encoding='utf-8', newline='\n')
        self.command('generate', 'stalls')
        compiled = self.command('compile', 'stalls')
        self.assertNotIn('model-missing', [f['code'] for f in compiled['findings']])
        self.command('check', 'project', 'stalls')
        built = self.command('build', 'stalls', '--quick')
        self.assertEqual([a['id'] for a in built['data']['assets']], ['market-stall'])
        theirs = asset_store.AssetStore(self.user.settings()['assets'])
        refused = self.command('publish', 'stalls', '--editor', self.url, code=4)
        self.assertEqual(refused['data']['code'], 'assets-not-in-library')
        self.assertIn('mapmaker asset import market-stall --editor %s --proposal' % self.url, refused['next'])
        preview = self.command('asset', 'import', 'market-stall', '--editor', self.url, '--proposal')
        self.assertEqual(theirs.list('model'), [])                       # nothing written without the user's yes
        self.command('asset', 'import', 'market-stall', '--editor', self.url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual(theirs.capture('model', 'market-stall')[2], preview['data']['digest'])
        review = self.command('publish', 'stalls', '--editor', self.url)
        made = self.command('publish', 'stalls', '--editor', self.url, '--proposal', review['data']['proposal'], '--apply')
        editor = EditorClient(self.url)
        project = editor.project(review['data']['id'])
        self.assertEqual(sum(1 for r in project['added'] if (r.get('generated') or {}).get('kind') == 'model'), 2, made)
        page = editor.get('/assets/models/market-stall.json')
        self.assertTrue(editor.bytes(page['mesh']['url']).startswith(b'glTF'))
        self.assertIsNone(page['approximation'])                         # drawn in the game's own shader
