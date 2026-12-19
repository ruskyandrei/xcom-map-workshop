"""A material made from pictures passed to the user's library by an agent (asset_transfers.py, tools/viewer/
asset_offers.py; stage L4a), against two real editor servers on a made-up game: publish names the material a map's
zones name and the user's library lacks, and waits; the offer's preview writes a proposal and nothing else; the offer
with that proposal and --apply writes the material whole, the same content there; a model bound to it is offered after
it; the map is published then; offered again it is the same, nothing written. Judged by the user's assets folder's
files, never by an exit code alone. Every picture is made by the test."""
import unittest
import uuid

import patch_fixtures as pf
from mapmaking_fixtures import box_model
from map_runs import read_json
import asset_store


class MaterialTransfers(pf.Steps, pf.TwoEditors):
    @classmethod
    def setUpClass(cls):
        # (this file's own ports: 8796 the workspace's, 8797 the user's editor's)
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

    def wall_naming(self, aid, serial=7):
        """A made wall whose face A names the material `aid` (revision 1)."""
        import paths
        paths.use('viewer')
        import made_materials
        record = pf.made_wall(serial, [0, 960, 0])
        record['generated'] = made_materials.set_zone(record['generated'], 'A.surface', made_materials.asset_zone(aid, 1))
        return record

    def test_publish_waits_for_the_material_and_the_offer_writes_it_on_the_users_yes(self):
        import shared_fixtures as sf
        aid = 'dune-%s' % self.tag
        sf.save_material(self.ours(), aid, name='Dune sand', surface='sand')
        key, project_id = self.made_here('Dunes %s' % self.tag, added=pf.project('x')['added'] + [self.wall_naming(aid)],
                                         nextSerial=8)
        before = self.library_files()
        code, answer = self.mm('publish', key, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['code']), (4, 'assets-not-in-library'), answer)
        self.assertIn('material %s' % aid, answer['summary'])
        self.assertIn('mapmaker asset import %s --editor %s --type material --proposal' % (aid, self.editor_url), answer['next'])
        self.assertIsNone(self.editor.project_or_none(project_id))
        # the preview: the kind found by the id, a proposal, nothing written there
        code, preview = self.mm('asset', 'import', aid, '--editor', self.editor_url, '--proposal')
        self.assertEqual(code, 0, preview)
        self.assertEqual((preview['data']['kind'], preview['data']['action']), ('material', 'add'))
        self.assertIn('Nothing was written', preview['summary'])
        reference = preview['data']['proposal']
        self.assertEqual(preview['next'], 'mapmaker asset import %s --editor %s --type material --proposal %s --apply'
                         % (aid, self.editor_url, reference))
        proposal = read_json(self.ws.state / 'asset-transfers' / ('material-%s' % aid) / 'proposals' / ('%s.json' % reference))
        self.assertEqual((proposal['kind'], proposal['action'], proposal['expected']), ('material', 'add', 0))
        self.assertGreater(proposal['weight']['memory'], 0)
        self.assertEqual(self.library_files(), before)
        # the user's yes: written whole, the same content there
        code, answer = self.mm('asset', 'import', aid, '--editor', self.editor_url, '--proposal', reference, '--apply')
        self.assertEqual(code, 0, answer)
        held = self.theirs().capture('material', aid)
        self.assertEqual((held[0]['revision'], held[2]), (1, self.ours().capture('material', aid)[2]))
        link = read_json(self.ws.state / 'asset-links' / ('material-%s.json' % aid))
        self.assertEqual((link['kind'], link['how'], link['theirs']['digest']), ('material', 'offered', held[2]))
        listed = self.editor.get('/assets/library.json', query={'weight': '0'})
        row, = [r for r in listed['materials'] if r['id'] == aid]
        self.assertEqual((row['digest'], row['surface'], [p['role'] for p in row['pictures']]), (held[2], 'sand',
                                                                                                   ['colour', 'normal']))
        # a model bound to it: offered after it, the editor's own check taking the slot
        crate = 'crate-%s' % self.tag
        self.ours().import_model(box_model(), name='Crate', asset_id=crate, file_name='crate.glb')
        record = self.ours().load('model', crate)
        slots = [dict(s, material=dict(asset=aid, revision=1)) for s in record['slots']]
        self.ours().save('model', crate, dict({k: v for k, v in record.items() if k != 'files'}, slots=slots), expected=1)
        code, answer = self.approved('asset', 'import', crate, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        self.assertEqual(self.theirs().load('model', crate)['slots'][0]['material'], dict(asset=aid, revision=1))
        # and the map is published
        code, answer = self.approved('publish', key, '--editor', self.editor_url)
        self.assertEqual(code, 0, answer)
        # offered again: the very material, nothing written
        before = self.library_files()
        code, answer = self.mm('asset', 'import', aid, '--editor', self.editor_url)
        self.assertEqual((code, answer['data']['action']), (0, 'same'), answer)
        self.assertEqual(self.library_files(), before)

    def test_a_model_bound_to_a_material_the_user_lacks_is_refused_by_name(self):
        import shared_fixtures as sf
        aid, crate = 'tile-%s' % self.tag, 'box-%s' % self.tag
        sf.save_material(self.ours(), aid)
        self.ours().import_model(box_model(), name='Box', asset_id=crate, file_name='box.glb')
        record = self.ours().load('model', crate)
        slots = [dict(s, material=dict(asset=aid, revision=1)) for s in record['slots']]
        self.ours().save('model', crate, dict({k: v for k, v in record.items() if k != 'files'}, slots=slots), expected=1)
        before = self.library_files()
        code, answer = self.approved('asset', 'import', crate, '--editor', self.editor_url)
        self.assertNotEqual(code, 0, answer)
        self.assertIn(aid, answer['summary'])
        self.assertEqual(self.library_files(), before)


if __name__ == '__main__':
    unittest.main()
