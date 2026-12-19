"""A saved look offered to the user's library by an agent (asset_transfers.py, tools/viewer/asset_offers.py; stage
M6), against two real editor servers on a made-up game: the preview writes a proposal and nothing else, warning of the
material from pictures the look names that the user's library lacks (with the offer that brings it); the offer with
that proposal and --apply writes the look's record whole, the same content there, listed for agents; offered again it
is the same, nothing written. Judged by the user's assets folder's files. Every picture is made by the test."""
import unittest
import uuid

import patch_fixtures as pf
from map_runs import read_json
import asset_store

BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'


class LookTransfers(pf.Steps, pf.TwoEditors):
    @classmethod
    def setUpClass(cls):
        # (the material transfers' ports, 8796 the workspace's and 8797 the user's editor's: the suite runs one at a time)
        saved = pf.WORK_PORTS, pf.USER_PORTS
        pf.WORK_PORTS, pf.USER_PORTS = range(8796, 8797), range(8797, 8798)
        try:
            super().setUpClass()
        finally:
            pf.WORK_PORTS, pf.USER_PORTS = saved

    def setUp(self):
        super().setUp()
        self.tag = uuid.uuid4().hex[:6]

    def ours(self):
        return asset_store.AssetStore(self.ws.settings()['assets'])

    def theirs(self):
        return asset_store.AssetStore(self.user_ws.settings()['assets'])

    def library_files(self):
        from pathlib import Path
        root = Path(self.user_ws.settings()['assets'])
        return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob('*'))
                if p.is_file() and p.name != 'store.lock'}

    def test_the_offer_of_a_look_writes_it_on_the_users_yes_and_says_its_material(self):
        import shared_fixtures as sf
        sand, look = 'sand-%s' % self.tag, 'sand-wall-%s' % self.tag
        sf.save_material(self.ours(), sand, name='Sand')
        choices = dict(look=dict(mesh=BAR_B, measure=1), sides={'A': {'surface': {'material': {'asset': sand, 'revision': 1}}}},
                       materials={'trim': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}})
        self.ours().save('look', look, dict(name='Sand wall', tags=[], origin=dict(how='made'), licence=None, credits=None,
                                            piece='wall', setting='Desert', choices=choices), expected=0)
        before = self.library_files()
        code, preview = self.mm('asset', 'import', look, '--editor', self.editor_url, '--type', 'look', '--proposal')
        self.assertEqual(code, 0, preview)
        self.assertEqual((preview['data']['kind'], preview['data']['action']), ('look', 'add'))
        self.assertIn('look-material-not-offered', self.codes(preview))
        warned = next(f for f in preview['findings'] if f['code'] == 'look-material-not-offered')
        self.assertIn('mapmaker asset import %s --editor %s --type material --proposal' % (sand, self.editor_url), warned['message'])
        reference = preview['data']['proposal']
        self.assertEqual(preview['next'], 'mapmaker asset import %s --editor %s --type look --proposal %s --apply'
                         % (look, self.editor_url, reference))
        proposal = read_json(self.ws.state / 'asset-transfers' / ('look-%s' % look) / 'proposals' / ('%s.json' % reference))
        self.assertEqual((proposal['kind'], proposal['action'], proposal['expected'], proposal['record']['setting']),
                         ('look', 'add', 0, 'Desert'))
        self.assertEqual(self.library_files(), before)
        # (an --apply naming another proposal writes nothing)
        code, answer = self.mm('asset', 'import', look, '--editor', self.editor_url, '--type', 'look', '--proposal', 'f' * 16, '--apply')
        self.assertEqual((code, answer['data']['code']), (3, 'changed-since-review'), answer)
        self.assertEqual(self.library_files(), before)
        # the user's yes: the record whole, the same content there
        code, answer = self.mm('asset', 'import', look, '--editor', self.editor_url, '--type', 'look', '--proposal', reference, '--apply')
        self.assertEqual(code, 0, answer)
        held = self.theirs().capture('look', look)
        self.assertEqual((held[0]['revision'], held[2]), (1, self.ours().capture('look', look)[2]))
        self.assertIn('under Yours', answer['summary'])
        link = read_json(self.ws.state / 'asset-links' / ('look-%s.json' % look))
        self.assertEqual((link['kind'], link['how'], link['theirs']['digest']), ('look', 'offered', held[2]))
        listed = self.editor.get('/assets/library.json', query={'weight': '0'})
        row, = [r for r in listed['looks'] if r['id'] == look]
        self.assertEqual((row['digest'], row['setting'], row['materials']), (held[2], 'Desert', {sand: [1]}))
        # offered again: the same, nothing written
        after = self.library_files()
        code, answer = self.mm('asset', 'import', look, '--editor', self.editor_url, '--type', 'look', '--proposal')
        self.assertEqual((code, answer['data']['action']), (0, 'same'), answer)
        self.assertEqual(self.library_files(), after)


if __name__ == '__main__':
    unittest.main()
