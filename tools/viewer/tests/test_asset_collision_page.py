"""The asset view's own boxes on the server (asset_collision_page.py, asset_page's own mode; the asset library's stage
C1): the page record gives the boxes kept and the helpers the file gives; a draft's boxes give their solids, what
they close and the tiles one placement fills, the same as the saved model's once it is saved; a draft the store would
refuse is said, not raised; Start from gives the filled boxes and the file's helpers back as boxes in the model's own
frame at another size and pivot, one too many said; a mode own asked of a model of another mode reads the boxes it
keeps. Every model is made by the test."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import shared_fixtures as sf  # noqa: E402
import asset_collision_page  # noqa: E402
import asset_page  # noqa: E402
import asset_store  # noqa: E402
from asset_store import AssetStore  # noqa: E402
from projects import ProjectError  # noqa: E402

# (the crate: 2 by 1 by 2 metres, x 0 to 128, y 0 to 128, z 0 to 64 at size one)
TRUNK = dict(centre=[64.0, 64.0, 32.0], size=[40.0, 40.0, 64.0])
WIDE = dict(centre=[64.0, 64.0, 32.0], size=[200.0, 40.0, 64.0])


class OwnBoxes(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='asset-own-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.store = AssetStore(self.root / 'assets')
        self.cache = self.root / 'cache'
        self.store.import_model(sf.box_model(size=(2.0, 1.0, 2.0)), name='Crate', asset_id='crate', file_name='crate.glb')
        helpers = [('UBX_Body_01', (0.5, 0.5, 0.5), (0.25, 0.25, 0.25)), ('UBX_Body_02', (0.5, 1.0, 0.5), (1.25, 0.5, 0.25))]
        self.store.import_model(sf.parts_model([('Body', (2, 1, 2), (1, 0.5, 1))], helpers), name='Given', asset_id='given',
                                file_name='given.glb')

    def draft(self, aid, boxes, **more):
        return asset_collision_page.draft(self.store, self.cache, aid, dict(collision=dict(mode='own', boxes=boxes), **more))

    def test_a_drafts_boxes_give_their_solids_notes_and_tiles_as_the_saved_ones_do(self):
        got = self.draft('crate', [TRUNK, dict(TRUNK, centre=[20, 20, 32], turn=30)], tiles=True)
        self.assertTrue(got['ok'] and got['problem'] is None, got)
        self.assertEqual(len(got['solids']), 2)
        self.assertEqual(got['closed'], [])
        self.assertTrue(any('turned 30 degrees' in n for n in got['notes']), got['notes'])
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, collision=dict(mode='own', boxes=[TRUNK, dict(TRUNK, centre=[20, 20, 32], turn=30)])),
                        expected=1)
        saved = asset_page.tiles(self.store, self.cache, 'crate')
        self.assertEqual((got['tiles']['counts'], got['tiles']['filled']), (saved['counts'], saved['filled']))
        page = asset_page.model(self.store, self.cache, 'crate')
        self.assertEqual(page['collision']['mode'], 'own')
        self.assertEqual(len(page['collision']['boxes']), 2)
        self.assertEqual((page['collision']['helpers'], page['collision']['most']), (0, asset_store.OWN_BOXES))
        self.assertIn('own', page['collision']['modes'])
        self.assertEqual(sorted(page['collision']['solids']), sorted(got['solids']))
        # (a box past the crate fills open space: said, and the tiles at a turn)
        wide = self.draft('crate', [WIDE], tiles=True, turn=1)
        self.assertTrue(wide['closed'] and any('fill a space' in n for n in wide['notes']), wide)
        self.assertEqual(wide['tiles']['turn'], 1)

    def test_a_draft_the_store_would_refuse_is_said_and_a_bad_body_refused(self):
        got = self.draft('crate', [dict(TRUNK, size=[0, 1, 1])])
        self.assertFalse(got['ok'])
        self.assertIn('size', got['problem']['words'])
        self.assertEqual(got['solids'], [])
        for body in ({}, dict(collision=dict(mode='hulls')), dict(collision=dict(mode='own'), start='boxes'),
                     dict(start='nothing'), dict(start='boxes', cell=30)):
            with self.subTest(body=body), self.assertRaises(ProjectError) as refused:
                asset_collision_page.draft(self.store, self.cache, 'crate', body)
            self.assertEqual(refused.exception.status, 400)
        self.assertIsNone(asset_collision_page.answer('GET', ['models', 'crate', 'collision.json'], self.store, self.cache, dict))

    def test_start_from_gives_the_solids_as_boxes_of_the_models_own_frame(self):
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, size=2.0, pivot=[64, 64, 0]), expected=1)
        got = asset_collision_page.start(self.store, self.cache, 'crate', 'boxes')
        self.assertEqual((got['from'], got['cell'], got['count'], got['over']), ('boxes', 24, 1, False))
        box, = got['boxes']
        self.assertEqual(box, dict(centre=[64.0, 64.0, 32.0], size=[128.0, 128.0, 64.0]))
        given = asset_collision_page.start(self.store, self.cache, 'given', 'given')
        self.assertEqual(given['count'], 2)
        self.assertEqual(sorted(b['size'] for b in given['boxes']), [[32.0, 32.0, 32.0], [32.0, 32.0, 64.0]])
        self.assertEqual(asset_page.model(self.store, self.cache, 'given')['collision']['helpers'], 2)
        # (more boxes than a model keeps: none taken, said)
        many = sf.parts_model([('P%d' % k, (0.2, 0.2, 0.2), ((k % 20) * 0.6, 0.1, (k // 20) * 0.6)) for k in range(300)])
        self.store.import_model(many, name='Many', asset_id='many', file_name='many.glb')
        over = asset_collision_page.start(self.store, self.cache, 'many', 'boxes', 12)
        self.assertTrue(over['over'] and over['boxes'] == [] and over['count'] > asset_store.OWN_BOXES, over['count'])

    def test_mode_own_asked_of_a_model_of_another_mode_reads_the_boxes_it_keeps(self):
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, collision=dict(mode='hulls', boxes=[TRUNK])), expected=1)
        got = asset_page.collision(self.store, self.cache, 'crate', 'own')
        self.assertEqual(len(got['solids']), 1)
        tiles = asset_page.tiles(self.store, self.cache, 'crate', 'own')
        self.assertEqual(tiles['mode'], 'own')
        hulls = asset_page.tiles(self.store, self.cache, 'crate', 'hulls')
        self.assertNotEqual(tiles['counts'], None)
        self.assertEqual(hulls['mode'], 'hulls')


if __name__ == '__main__':
    unittest.main()
