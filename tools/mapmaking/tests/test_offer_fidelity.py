"""What an agent's offer to the user's asset library says and sends (asset_transfers.py; the asset library review's
KB-166, KB-183, KB-184 and KB-186), against two real editor servers on a made-up game, on this file's own ports (8794
the workspace's, 8795 the user's editor's), a proxy in front of the user's editor losing what a test names. A preview
lists every change its content digest covers and keeps them in its proposal; a transfer whose outcome is not known
stays pending, and a later recover settles it from the user's library; an offer naming a material or a wreck the user's
library holds as the workspace does, under another revision, is sent naming theirs, a saved look's too (held there,
listed held by their editor); needs on a material the user saved
since says what to do. Each case is judged by the user's assets folder and the workspace's records afterwards, never
by an exit code alone. Every model and picture is made by the test."""
import json
import unittest
import uuid

import patch_fixtures as pf
from mapmaking_fixtures import box_model
from map_runs import read_json
import asset_store
import shared_fixtures as sf

P = pf.PL


def model_record(n, asset, at=(96, 96, 0), revision=1):
    """A placed model as the editor saves one in a project (contracts section 26), on the Bar."""
    return {'id': '00000000-0000-4000-8000-%012d' % (950 + n), 'actor': P + 'XComLevelActor_2_copy%d' % (950 + n),
            'from': dict(package='URB_Bar', level='base', actor=P + 'XComLevelActor_2'),
            'components': [P + 'XComLevelActor_2.StaticMeshComponent_0'], 'location': list(at), 'rotation': [0, 0, 0],
            'prefab': None, 'partner': None,
            'generated': {'kind': 'model', 'version': 1, 'model': {'asset': asset, 'revision': revision}}}


class OfferFidelity(pf.Steps, pf.TwoEditors):
    @classmethod
    def setUpClass(cls):
        # (this file's own ports: 8794 the workspace's, 8795 the user's editor's)
        saved = pf.WORK_PORTS, pf.USER_PORTS
        pf.WORK_PORTS, pf.USER_PORTS = range(8794, 8795), range(8795, 8796)
        try:
            super().setUpClass()
        finally:
            pf.WORK_PORTS, pf.USER_PORTS = saved

    def setUp(self):
        super().setUp()
        self.tag = uuid.uuid4().hex[:6]

    # ---- helpers --------------------------------------------------------------------------------------------------------
    def ours(self):
        return asset_store.AssetStore(self.ws.settings()['assets'])

    def theirs(self):
        return asset_store.AssetStore(self.user_ws.settings()['assets'])

    def users(self, aid, size=(2.0, 1.0, 4.0)):
        """A model the user imported into their editor's library."""
        self.theirs().import_model(box_model(size), name=aid.replace('-', ' ').title(), asset_id=aid, file_name='%s.glb' % aid)
        return aid

    def mine(self, aid, size=(2.0, 1.0, 4.0)):
        """A model imported into the workspace (as `asset import <file>` imports one)."""
        self.ours().import_model(box_model(size), name=aid.replace('-', ' ').title(), asset_id=aid, file_name='%s.glb' % aid)
        return aid

    def transfer_home(self, aid, kind='model'):
        return self.ws.state / 'asset-transfers' / ('%s-%s' % (kind, aid))

    def offer(self, aid, *more, url=None):
        return self.mm('asset', 'import', aid, '--editor', url or self.editor_url, *more)

    def offered(self, aid, *more, url=None):
        code, preview = self.offer(aid, *more, url=url)
        self.assertEqual(code, 0, preview)
        return self.mm('asset', 'import', aid, '--editor', url or self.editor_url, *more, '--proposal',
                       preview['data']['proposal'], '--apply')

    def proposal_of(self, aid, reference, kind='model'):
        return read_json(self.ws.state / 'asset-transfers' / ('%s-%s' % (kind, aid)) / 'proposals' / ('%s.json' % reference))

    # ---- KB-166: a review lists every change its digest covers -----------------------------------------------------------
    def test_a_review_lists_a_change_to_how_a_model_breaks(self):
        aid = self.users('crate-%s' % self.tag)
        self.assertEqual(self.mm('asset', 'fetch', aid, '--editor', self.editor_url)[0], 0)
        code, answer = self.mm('asset', 'set', aid, '--breaks', 'nothing', '--hit-points', '60')
        self.assertEqual(code, 0, answer)
        code, preview = self.offer(aid)
        self.assertEqual((code, preview['data']['action']), (0, 'revise'), preview)
        self.assertNotEqual(preview['data']['digest'], preview['data']['theirs']['digest'])
        changed = {d['field']: d for d in preview['data']['differs']}
        self.assertIn('breaks', changed, preview['data']['differs'])
        self.assertEqual((changed['breaks']['theirs'], changed['breaks']['ours']['hitPoints']), (None, 60))
        said, = [f['message'] for f in preview['findings'] if f['code'] == 'proposal']
        self.assertIn('%d change(s) to theirs' % len(changed), said)
        proposal = self.proposal_of(aid, preview['data']['proposal'])
        self.assertEqual(proposal['record']['breaks']['hitPoints'], 60)
        self.assertIn('breaks', [d['field'] for d in proposal['differs']])

    def test_a_review_lists_a_change_to_how_a_materials_shine_is_read(self):
        aid = 'shine-%s' % self.tag
        import material_assets
        pictures = {'colour': (sf.png_bytes((150, 110, 70), (64, 64)), 'colour.png'),
                    'shine': (sf.png_bytes(90, (64, 64), mode='L'), 'shine.png')}
        fields, files, _ = material_assets.made(pictures)
        self.ours().save('material', aid, dict(name='Shine', tags=[], origin=dict(how='made'), licence=None, credits=None,
                                               **fields), files, expected=0)
        code, answer = self.offered(aid, '--type', 'material')
        self.assertEqual(code, 0, answer)
        record = self.ours().load('material', aid)
        self.ours().save('material', aid, dict(record, roughness=True), expected=record['revision'])
        code, preview = self.offer(aid, '--type', 'material')
        self.assertEqual((code, preview['data']['action']), (0, 'revise'), preview)
        changed = {d['field']: d for d in preview['data']['differs']}
        self.assertEqual(list(changed), ['roughness'], preview['data']['differs'])
        self.assertEqual((changed['roughness']['theirs'], changed['roughness']['ours']), (None, True))
        self.assertTrue(self.proposal_of(aid, preview['data']['proposal'], 'material')['record']['roughness'])

    # ---- KB-183: a transfer stays pending until its outcome is known ------------------------------------------------------
    def test_recovery_requires_the_original_library_and_keeps_later_local_edits(self):
        aid = self.mine('barrel-%s' % self.tag)
        code, preview = self.offer(aid)
        self.assertEqual(code, 0, preview)
        proxy = self.proxy()
        read = '/assets/models/%s/files.json' % aid
        proxy.rule('GET', read, 'pass')
        proxy.rule('POST', '/assets/models/%s/offer' % aid, 'drop-after')
        proxy.rule('GET', read, 'drop-before')
        code, answer = self.mm('asset', 'import', aid, '--editor', proxy.url, '--proposal', preview['data']['proposal'],
                               '--apply')
        self.assertEqual((code, answer['data']['code']), (4, 'unknown-outcome'), answer)
        pending = self.transfer_home(aid) / 'pending.json'
        sent = read_json(pending)
        self.assertEqual(self.mm('asset', 'set', aid, '--density', '0.5')[0], 0)
        edited = self.ours().capture('model', aid)[2]
        self.assertNotEqual(edited, sent['digest'])
        # Another editor at the same address with a different assets folder cannot settle the transfer.
        pending.write_text(json.dumps(dict(sent, library=str(self.ours().root))), encoding='utf-8', newline='\n')
        code, refused = self.mm('asset', 'recover', aid, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, refused['data']['code']), (3, 'other-library'), refused)
        self.assertTrue(pending.is_file())
        pending.write_text(json.dumps(sent), encoding='utf-8', newline='\n')
        code, settled = self.mm('asset', 'recover', aid, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, settled['data']['transfers'][0]['action']), (0, 'finish'), settled)
        link = read_json(self.ws.state / 'asset-links' / ('model-%s.json' % aid))
        self.assertEqual(link['workspace']['digest'], sent['digest'])
        code, refused = self.mm('asset', 'fetch', aid, '--editor', self.editor_url)
        self.assertEqual((code, refused['data']['code']), (3, 'id-taken'), refused)
        self.assertEqual(self.ours().capture('model', aid)[2], edited)

    def test_a_recreated_target_of_an_offer_is_checked_at_write_time(self):
        aid = self.users('locker-%s' % self.tag)
        self.assertEqual(self.mm('asset', 'fetch', aid, '--editor', self.editor_url)[0], 0)
        self.assertEqual(self.mm('asset', 'set', aid, '--density', '0.5')[0], 0)
        code, preview = self.offer(aid)
        self.assertEqual(code, 0, preview)
        proxy = self.proxy()
        changed = []

        def recreate():
            self.theirs().delete('model', aid)
            self.users(aid, size=(4, 4, 4))
            changed.append(self.theirs().capture('model', aid)[2])

        proxy.rule('POST', '/assets/models/%s/offer' % aid, 'pass', before=recreate)
        code, answer = self.mm('asset', 'import', aid, '--editor', proxy.url, '--proposal', preview['data']['proposal'],
                               '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'moved'), answer)
        self.assertEqual(changed, [self.theirs().capture('model', aid)[2]])

    def test_an_offer_whose_answer_and_read_back_were_lost_stays_pending_until_recover_settles_it(self):
        for lost in ('drop-before', 'refuse'):
            with self.subTest(read_back=lost):
                aid = self.mine('drum-%s-%s' % (lost[:4], self.tag))
                code, preview = self.offer(aid)
                self.assertEqual(code, 0, preview)
                proxy = self.proxy()
                read = '/assets/models/%s/files.json' % aid
                proxy.rule('GET', read, 'pass')                                     # the apply's own read
                proxy.rule('POST', '/assets/models/%s/offer' % aid, 'drop-after')   # written, its answer lost
                proxy.rule('GET', read, lost, status=500)                           # and the read back lost or refused
                code, answer = self.mm('asset', 'import', aid, '--editor', proxy.url, '--proposal', preview['data']['proposal'],
                                       '--apply')
                self.assertEqual((code, answer['data']['code']), (4, 'unknown-outcome'), answer)
                self.assertNotIn('nothing was written', answer['summary'].lower())
                self.assertIn('not known', answer['summary'])
                self.assertTrue(answer['next'].startswith('mapmaker asset recover %s --editor %s' % (aid, proxy.url)), answer['next'])
                pending = read_json(self.transfer_home(aid) / 'pending.json')                # kept, with what recover needs
                self.assertEqual((pending['phase'], pending['digest']), ('sent', self.ours().capture('model', aid)[2]))
                self.assertEqual(self.theirs().capture('model', aid)[2], pending['digest'])     # (it was written)
                self.assertEqual(len([c for c in proxy.calls if c[0] == 'POST' and c[1].startswith('/assets/models/')]), 1)
                # nothing more is offered until it is settled; a later run settles it from the user's library
                code, again = self.offer(aid)
                self.assertEqual((code, again['data']['code']), (3, 'pending'), again)
                code, settled = self.mm('asset', 'recover', aid, '--editor', self.editor_url, '--apply')
                self.assertEqual((code, settled['data']['transfers'][0]['action']), (0, 'finish'), settled)
                link = read_json(self.ws.state / 'asset-links' / ('model-%s.json' % aid))
                self.assertEqual((link['how'], link['theirs']['digest'], link['theirs']['revision']), ('offered', pending['digest'], 1))
                self.assertFalse((self.transfer_home(aid) / 'pending.json').exists())
                done = read_json(self.transfer_home(aid) / 'done' / ('%s.json' % pending['operation']))
                self.assertEqual(done['outcome'], 'made')

    def test_a_looks_offer_whose_answer_and_read_back_were_lost_says_its_outcome_is_not_known(self):
        look = 'bar-wall-%s' % self.tag
        choices = dict(look=dict(mesh='URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', measure=1),
                       materials={'trim': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}})
        self.ours().save('look', look, dict(name='Bar wall', tags=[], origin=dict(how='made'), licence=None, credits=None,
                                            piece='wall', setting='City', choices=choices), expected=0)
        code, preview = self.offer(look, '--type', 'look')
        self.assertEqual(code, 0, preview)
        proxy = self.proxy()
        read = '/assets/looks/%s/files.json' % look
        proxy.rule('GET', read, 'pass')
        proxy.rule('POST', '/assets/looks/%s/offer' % look, 'drop-after')
        proxy.rule('GET', read, 'drop-before')
        code, answer = self.mm('asset', 'import', look, '--editor', proxy.url, '--type', 'look', '--proposal',
                               preview['data']['proposal'], '--apply')
        self.assertEqual((code, answer['data']['code']), (4, 'unknown-outcome'), answer)
        self.assertIn('not known', answer['summary'])
        self.assertTrue(answer['next'].startswith('mapmaker asset import %s --editor %s --type look --proposal' % (look, proxy.url)))
        # (a new review reads the user's library: it was written, the same look)
        code, again = self.offer(look, '--type', 'look')
        self.assertEqual((code, again['data']['action']), (0, 'same'), again)

    def test_an_offer_answered_but_not_read_back_stays_pending(self):
        aid = self.mine('tub-%s' % self.tag)
        code, preview = self.offer(aid)
        proxy = self.proxy()
        read = '/assets/models/%s/files.json' % aid
        proxy.rule('GET', read, 'pass')
        proxy.rule('GET', read, 'drop-before')                              # the read after the editor's answer
        code, answer = self.mm('asset', 'import', aid, '--editor', proxy.url, '--proposal', preview['data']['proposal'], '--apply')
        self.assertEqual((code, answer['data']['code']), (4, 'not-read-back'), answer)
        self.assertIn('revision 1', answer['summary'])
        self.assertTrue(answer['next'].startswith('mapmaker asset recover %s' % aid), answer['next'])
        self.assertEqual(read_json(self.transfer_home(aid) / 'pending.json')['phase'], 'sent')
        code, settled = self.mm('asset', 'recover', aid, '--editor', self.editor_url, '--apply')
        self.assertEqual((code, settled['data']['transfers'][0]['action']), (0, 'finish'), settled)

    # ---- KB-184: references sent as the user's revisions of the same content ----------------------------------------------
    def bound(self, aid, material=None, wreck=None):
        """The workspace's model `aid` saved again with each slot bound to `material` ({asset, revision}) and breaking
        into `wreck` ({asset, revision})."""
        record = self.ours().load('model', aid)
        record = {k: v for k, v in record.items() if k != 'files'}
        if material:
            record['slots'] = [dict(s, material=dict(material)) for s in record['slots']]
        if wreck:
            record['breaks'] = dict(hitPoints=60, wreck=dict(wreck))
        self.ours().save('model', aid, record, expected=self.ours().load('model', aid)['revision'])
        return aid

    def saved_again(self, kind, aid, **changes):
        record = self.ours().load(kind, aid)
        self.ours().save(kind, aid, dict({k: v for k, v in record.items() if k != 'files'}, **changes), expected=record['revision'])

    def test_an_offer_names_the_users_revision_of_a_material_held_as_here(self):
        aid, crate = 'tile-%s' % self.tag, 'crate-%s' % self.tag
        sf.save_material(self.ours(), aid, surface='stone')
        self.saved_again('material', aid, surface='brick')                  # revision 2 here
        code, answer = self.offered(aid, '--type', 'material')              # their revision 1, the same content
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.theirs().capture('material', aid)[0]['revision'], 1)
        self.bound(self.mine(crate), material=dict(asset=aid, revision=2))
        code, preview = self.offer(crate)
        self.assertEqual(code, 0, preview)
        said = [f for f in preview['findings'] if f['code'] == 'reference-as-theirs']
        self.assertEqual(len(said), 1, preview['findings'])
        self.assertIn('revision 1', said[0]['message'])
        proposal = self.proposal_of(crate, preview['data']['proposal'])
        self.assertEqual(proposal['record']['slots'][0]['material'], dict(asset=aid, revision=1))
        code, answer = self.mm('asset', 'import', crate, '--editor', self.editor_url, '--proposal', preview['data']['proposal'],
                               '--apply')
        self.assertEqual(code, 0, answer)
        held = self.theirs().capture('model', crate)
        self.assertEqual([s['material'] for s in held[0]['slots']], [dict(asset=aid, revision=1)] * len(held[0]['slots']))
        self.assertEqual(self.ours().load('model', crate)['slots'][0]['material'], dict(asset=aid, revision=2))   # (here: as it was)
        # the two libraries hold the same model now: offered again it is the same, and each read of both says so
        code, again = self.offer(crate)
        self.assertEqual((code, again['data']['action']), (0, 'same'), again)
        code, listed = self.mm('asset', 'list', '--editor', self.editor_url, crate)
        self.assertIn('the same model', [r for r in listed['data']['models'] if r['id'] == crate][0]['here'])
        code, fetched = self.mm('asset', 'fetch', crate, '--editor', self.editor_url)
        self.assertEqual(code, 0, fetched)
        self.assertIn('already', fetched['summary'])
        key, _ = self.made_here('Crates %s' % self.tag, added=[model_record(1, crate, revision=2)])
        code, answer = self.mm('needs', key, '--editor', self.editor_url)
        row, = [r for r in answer['data']['needs'] if r['role'] == 'asset' and r['id'] == crate]
        self.assertEqual((row['state'], row['offer'], row['next']), ('present', None, None), row)
        code, answer = self.approved('publish', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)

    def test_an_offer_names_the_users_revision_of_a_wreck_held_as_here(self):
        aid, wreck, crate = 'dust-%s' % self.tag, 'stump-%s' % self.tag, 'cask-%s' % self.tag
        sf.save_material(self.ours(), aid, surface='stone')
        self.saved_again('material', aid, surface='brick')                  # revision 2 here, 1 theirs
        self.assertEqual(self.offered(aid, '--type', 'material')[0], 0)
        self.bound(self.mine(wreck, size=(2.0, 0.5, 4.0)), material=dict(asset=aid, revision=2))     # revision 2 here
        code, answer = self.offered(wreck)                                  # their revision 1, its slots naming theirs
        self.assertEqual(code, 0, answer)
        self.assertNotEqual(self.theirs().capture('model', wreck)[2], self.ours().capture('model', wreck)[2])
        self.bound(self.mine(crate), material=dict(asset=aid, revision=2), wreck=dict(asset=wreck, revision=2))
        code, preview = self.offer(crate)
        self.assertEqual(code, 0, preview)
        self.assertTrue(preview['data']['wreck']['same'], preview['data']['wreck'])
        self.assertNotIn('wreck-not-offered', self.codes(preview))
        self.assertEqual(sorted((f['message'].split()[3], f['code']) for f in preview['findings']
                                if f['code'] == 'reference-as-theirs'), [(aid, 'reference-as-theirs'), (wreck, 'reference-as-theirs')])
        code, answer = self.mm('asset', 'import', crate, '--editor', self.editor_url, '--proposal', preview['data']['proposal'],
                               '--apply')
        self.assertEqual(code, 0, answer)
        held = self.theirs().load('model', crate)
        self.assertEqual((held['breaks']['wreck'], held['slots'][0]['material']), (dict(asset=wreck, revision=1),
                                                                                  dict(asset=aid, revision=1)))
        code, again = self.offer(crate)
        self.assertEqual((code, again['data']['action']), (0, 'same'), again)

    def test_a_looks_offer_names_the_users_revision_of_a_material_held_as_here(self):
        """A saved look naming a material from pictures the user's library holds as the workspace does, under another
        revision, arrives naming the user's: held there, the same look to every read of both, the workspace's as it was."""
        aid, look = 'plaster-%s' % self.tag, 'hall-wall-%s' % self.tag
        sf.save_material(self.ours(), aid, surface='stone')
        self.saved_again('material', aid, surface='brick')                  # revision 2 here
        self.assertEqual(self.offered(aid, '--type', 'material')[0], 0)    # their revision 1, the same content
        self.assertEqual(self.theirs().capture('material', aid)[0]['revision'], 1)
        choices = dict(look=dict(mesh='URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', measure=1),
                       sides={'A': {'surface': {'material': {'asset': aid, 'revision': 2}}}},
                       materials={'trim': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}})
        self.ours().save('look', look, dict(name='Hall wall', tags=[], origin=dict(how='made'), licence=None, credits=None,
                                            piece='wall', setting='City', choices=choices), expected=0)
        code, preview = self.offer(look, '--type', 'look')
        self.assertEqual((code, preview['data']['action']), (0, 'add'), preview)
        said = [f for f in preview['findings'] if f['code'] == 'reference-as-theirs']
        self.assertEqual(len(said), 1, preview['findings'])
        self.assertIn('revision 1', said[0]['message'])
        proposal = self.proposal_of(look, preview['data']['proposal'], 'look')
        self.assertEqual(proposal['record']['choices']['sides']['A']['surface']['material'], dict(asset=aid, revision=1))
        code, answer = self.mm('asset', 'import', look, '--editor', self.editor_url, '--type', 'look', '--proposal',
                               preview['data']['proposal'], '--apply')
        self.assertEqual(code, 0, answer)
        held = self.theirs().load('look', look)
        self.assertEqual(held['choices']['sides']['A']['surface']['material'], dict(asset=aid, revision=1))
        self.assertEqual(held['choices']['materials'], choices['materials'])
        self.assertEqual(self.ours().load('look', look)['choices'], choices)        # (here: as it was)
        # the user's editor lists the look's material as held, not missing
        listed = self.editor.get('/assets/looks.json')
        row, = [r for r in listed['looks'] if r['id'] == look]
        self.assertEqual([(m.get('asset'), m.get('revision'), m.get('state')) for m in row['materials'] if m.get('asset')],
                         [(aid, 1, 'held')])
        # the two libraries hold the same look now: offered again it is the same
        code, again = self.offer(look, '--type', 'look')
        self.assertEqual((code, again['data']['action']), (0, 'same'), again)

    def test_a_fetch_names_the_workspaces_revision_of_a_wreck_held_as_there(self):
        wreck, cask = 'log-%s' % self.tag, 'barrel-%s' % self.tag
        self.mine(wreck, size=(2.0, 0.5, 4.0))
        self.assertEqual(self.offered(wreck)[0], 0)                          # revision 1 on both sides
        for name in ('Log two', 'Log three'):                               # the user renames theirs twice: revision 3,
            record = self.theirs().load('model', wreck)                     # the same content
            self.theirs().save('model', wreck, dict({k: v for k, v in record.items() if k != 'files'}, name=name),
                               expected=record['revision'])
        self.assertEqual(self.theirs().capture('model', wreck)[2], self.ours().capture('model', wreck)[2])
        self.users(cask)
        record = self.theirs().load('model', cask)
        self.theirs().save('model', cask, dict({k: v for k, v in record.items() if k != 'files'},
                                               breaks=dict(hitPoints=60, wreck=dict(asset=wreck, revision=3))), expected=1)
        code, answer = self.mm('asset', 'fetch', cask, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertIn('reference-as-ours', self.codes(answer))
        self.assertEqual(self.ours().load('model', cask)['breaks']['wreck'], dict(asset=wreck, revision=1))
        self.assertEqual(self.theirs().load('model', cask)['breaks']['wreck'], dict(asset=wreck, revision=3))   # (theirs as it was)
        # the two are one model to every read of both
        code, again = self.offer(cask)
        self.assertEqual((code, again['data']['action']), (0, 'same'), again)
        code, fetched = self.mm('asset', 'fetch', cask, '--editor', self.editor_url)
        self.assertIn('already', fetched['summary'])

    # ---- KB-186: needs on a material the user saved since ------------------------------------------------------------------
    def wall_naming(self, aid, serial=7):
        """A made wall whose face A names the material `aid` (revision 1)."""
        import paths
        paths.use('viewer')
        import made_materials
        record = pf.made_wall(serial, [0, 960, 0])
        record['generated'] = made_materials.set_zone(record['generated'], 'A.surface', made_materials.asset_zone(aid, 1))
        return record

    def test_needs_on_a_material_the_user_saved_since_says_what_to_do(self):
        aid = 'dune-%s' % self.tag
        sf.save_material(self.ours(), aid, name='Dune sand', surface='sand')
        key, _ = self.made_here('Dunes %s' % self.tag, added=pf.project('x')['added'] + [self.wall_naming(aid)], nextSerial=8)
        code, answer = self.offered(aid, '--type', 'material')
        self.assertEqual(code, 0, answer)
        record = self.theirs().load('material', aid)                        # the user changes its surface in their library
        self.theirs().save('material', aid, dict(record, surface='dirt'), expected=record['revision'])
        theirs = self.theirs().capture('material', aid)
        self.assertEqual((theirs[0]['revision'], theirs[0]['surface']), (2, 'dirt'))
        code, answer = self.mm('needs', key, '--editor', self.editor_url)
        row, = [r for r in answer['data']['needs'] if r['role'] == 'asset' and r['id'] == aid]
        fetch = 'mapmaker asset fetch %s --editor %s --type material' % (aid, self.editor_url)
        self.assertEqual((row['state'], row['next']), ('present', fetch), row)
        self.assertIn('newer than the workspace\'s copy', row['why'])
        self.assertIn(fetch, answer['next'])
        # the step it names copies theirs whole, and needs then has nothing more to say of it
        code, answer = self.mm(*fetch.split()[1:])
        self.assertEqual(code, 0, answer)
        held = self.ours().capture('material', aid)
        self.assertEqual((held[0]['revision'], held[0]['surface'], held[2]), (2, 'dirt', theirs[2]))
        link = read_json(self.ws.state / 'asset-links' / ('material-%s.json' % aid))
        self.assertEqual((link['kind'], link['how'], link['theirs']['digest']), ('material', 'fetched', theirs[2]))
        code, answer = self.mm('needs', key, '--editor', self.editor_url)
        row, = [r for r in answer['data']['needs'] if r['role'] == 'asset' and r['id'] == aid]
        self.assertEqual((row['state'], row['next'], row['offer']), ('present', None, None), row)

    def test_a_material_the_workspace_lacks_is_fetched_from_the_users_library(self):
        aid = 'loam-%s' % self.tag
        sf.save_material(self.theirs(), aid, name='Loam', surface='dirt')
        key, _ = self.made_here('Loam %s' % self.tag, added=pf.project('x')['added'] + [self.wall_naming(aid)], nextSerial=8)
        code, answer = self.mm('needs', key, '--editor', self.editor_url)
        row, = [r for r in answer['data']['needs'] if r['role'] == 'asset' and r['id'] == aid]
        fetch = 'mapmaker asset fetch %s --editor %s --type material' % (aid, self.editor_url)
        self.assertEqual((row['state'], row['next']), ('missing', fetch), row)
        self.assertEqual(self.mm(*fetch.split()[1:])[0], 0)
        digest = self.theirs().capture('material', aid)[2]
        self.assertEqual(self.ours().capture('material', aid)[2], digest)
        # a fetch cut short after its copy was kept, its link not written: recover records it, as a model's
        home = self.ws.state / 'asset-transfers' / ('material-%s' % aid)
        (self.ws.state / 'asset-links' / ('material-%s.json' % aid)).unlink()
        (home / 'op1').mkdir(parents=True)
        (home / 'pending.json').write_text(json.dumps(dict(kind='fetch', id=aid, operation='op1', phase='read', source=aid,
                                                           revision=1, digest=digest, expected=0, editor=self.editor_url,
                                                           assetKind='material')), encoding='utf-8', newline='\n')
        code, answer = self.mm('asset', 'fetch', aid, '--editor', self.editor_url, '--type', 'material')
        self.assertEqual((code, answer['data']['code']), (3, 'pending'), answer)
        code, answer = self.mm('asset', 'recover', aid, '--apply')
        self.assertEqual((code, answer['data']['transfers'][0]['action']), (0, 'finish'), answer)
        link = read_json(self.ws.state / 'asset-links' / ('material-%s.json' % aid))
        self.assertEqual((link['kind'], link['how'], link['theirs']['digest']), ('material', 'fetched', digest))
        self.assertFalse((home / 'pending.json').exists())
        # a material of the workspace's own of that id is never written over
        other = 'clay-%s' % self.tag
        sf.save_material(self.theirs(), other, name='Clay', surface='dirt')
        sf.save_material(self.ours(), other, name='Clay here', colour=(10, 200, 10))
        before = self.ours().capture('material', other)[2]
        code, answer = self.mm('asset', 'fetch', other, '--editor', self.editor_url, '--type', 'material')
        self.assertEqual((code, answer['data']['code']), (3, 'id-taken'), answer)
        self.assertEqual(self.ours().capture('material', other)[2], before)


class ReviewFields(unittest.TestCase):
    """The fields a review compares are those the content digest covers (asset_store.content_digest), whatever they are:
    a field no list names yet is still said."""

    def test_every_field_the_digest_covers_is_compared(self):
        import asset_transfers
        record = dict(schema='xcom-map-workshop/model', schemaVersion=1, id='crate', revision=3, name='Crate', tags=[],
                      size=1.0, slots=[], files={'model.glb': dict(role='model', bytes=4, sha256='a' * 64)})
        theirs = dict(record=dict(record, revision=2), files=[dict(name='model.glb', role='model', bytes=4, sha256='a' * 64)],
                      pictures=[])
        files = {n: e['sha256'] for n, e in record['files'].items()}
        for change in (dict(breaks=dict(hitPoints=60)), dict(roughness=True), dict(aFieldOfLater=[1, 2]), dict(size=2.0)):
            with self.subTest(change=change):
                mine = dict(record, **change)
                self.assertNotEqual(asset_store.content_digest('model', mine, files),
                                    asset_store.content_digest('model', theirs['record'], files))
                found = asset_transfers.differs(theirs, mine, [], asset_transfers.review_fields('model', theirs['record'], mine))
                self.assertEqual([d['field'] for d in found], list(change))
        # (what the digest leaves out but names the asset is said too: a rename)
        found = asset_transfers.differs(theirs, dict(record, name='Box'), [],
                                        asset_transfers.review_fields('model', theirs['record'], record))
        self.assertEqual([d['field'] for d in found], ['name'])
        self.assertEqual(asset_store.content_digest('model', dict(record, name='Box'), files),
                         asset_store.content_digest('model', record, files))


class References(unittest.TestCase):
    """The references a record makes to other assets, found wherever its fields hold them (offer_references)."""

    def test_a_models_slots_and_wreck_and_a_looks_zones_are_found_and_changed_in_place(self):
        import offer_references
        model = dict(name='Crate', origin=dict(material=dict(asset='not-a-reference', revision=1)),
                     slots=[dict(name='Wood', material=dict(asset='oak', revision=2)), dict(name='Iron', material=dict(game='A.B.C'))],
                     breaks=dict(hitPoints=60, wreck=dict(asset='stump', revision=3)))
        found = offer_references.references(model)
        self.assertEqual([(r['asset'], kind) for r, kind in found], [('oak', 'material'), ('stump', 'model')])
        found[0][0]['revision'] = 1
        self.assertEqual(model['slots'][0]['material'], dict(asset='oak', revision=1))
        look = dict(choices=dict(look=dict(mesh='A.B.C', measure=1),
                                 sides={'A': {'surface': {'material': {'asset': 'limewash', 'revision': 4}}}},
                                 materials={'trim': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}},
                                            'band': {'material': {'asset': 'Bad Id', 'revision': 1}}}))
        self.assertEqual([(r['asset'], kind) for r, kind in offer_references.references(look)], [('limewash', 'material')])
        # (a field of the record's bookkeeping holds none)
        self.assertNotIn('not-a-reference', [r['asset'] for r, _ in found])


if __name__ == '__main__':
    unittest.main()
