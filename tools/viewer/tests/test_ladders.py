"""A ladder's climb ends (ladders.py ends): the cases of ladder_cases.json, which web/ladders.js ladderEnds gives too
(ladders_test.mjs), so the inspector's end marks and the compiler's climb warning cannot part. The numbers both use are
held to twin_constants.json by test_twin_constants.py."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ladders  # noqa: E402

FILE = json.loads(Path(__file__).with_name('ladder_cases.json').read_text(encoding='utf-8'))
CASES = FILE['cases']


class Ends(unittest.TestCase):
    def test_the_cases(self):
        self.assertGreaterEqual(len(CASES), 10)
        for c in CASES:
            with self.subTest(c['why']):
                got = ladders.ends(c['location'], c['rotation'], c['height'], c['origin'],
                                   {tuple(t) for t in c['floors']})
                want = dict(c['ends'])
                for key in ('top', 'foot'):
                    self.assertEqual(len(got[key]), 3)
                    for a, b in zip(got.pop(key), want.pop(key)):
                        self.assertAlmostEqual(a, b, delta=1e-9)
                self.assertEqual(got, want)

    def test_the_points_tiles(self):
        # the tiles are those of the points, on the grid from the case's corner
        for c in CASES:
            with self.subTest(c['why']):
                top, foot = ladders.points(c['location'], c['rotation'], c['height'])
                self.assertEqual(list(ladders.tile_of(top, c['origin'])), c['ends']['topTile'])
                self.assertEqual(list(ladders.tile_of(foot, c['origin'])), c['ends']['footTile'])

    def test_the_heights(self):
        """A ladder's height from its mesh's bounds, as the game's GetHeight has it (less the collision's box): a box
        about its origin gives 2 x (extent + 1) as before; one standing off it counts from the origin (F-154: the
        supply ship's ladder 33 units short before)."""
        self.assertGreaterEqual(len(FILE['heights']), 5)
        for c in FILE['heights']:
            with self.subTest(c['why']):
                self.assertAlmostEqual(ladders.height(c['bounds'], c.get('size')), c['height'], delta=1e-9)
        self.assertIsNone(ladders.height_of(dict(meshes={}), dict(mesh='none')))
        self.assertEqual(ladders.height_of(dict(meshes=dict(m=dict(bounds=[0, 0, 0, 1, 1, 95, 9]))), dict(mesh='m')), 192)

    def test_the_invisible_ladders_paths(self):
        """An invisible ladder's ends (the invisible ladder plan): its record's height + PATH_OVER (path_height), the
        game's GetHeight of its box mesh, by the same rule; web/ladders.js pathHeight gives the same."""
        paths = FILE['paths']
        self.assertGreaterEqual(len(paths), 6)
        for c in paths:
            with self.subTest(c['why']):
                got = ladders.ends(c['location'], c['rotation'], ladders.path_height(c['height']), c['origin'],
                                   {tuple(t) for t in c['floors']})
                want = dict(c['ends'])
                for key in ('top', 'foot'):
                    for a, b in zip(got.pop(key), want.pop(key)):
                        self.assertAlmostEqual(a, b, delta=1e-9)
                self.assertEqual(got, want)
        self.assertTrue(any(not c['ends']['climbs'] for c in paths))
        self.assertEqual(ladders.path_height(64), 96.0)

    def test_every_verdict_is_among_the_cases(self):
        self.assertEqual({'+'.join(c['ends']['why']) for c in CASES}, {'', 'foot', 'top', 'foot+top'})
        # a linked top under the top's own tile
        self.assertTrue(any(c['ends']['linkedTop'] and c['ends']['linkedTop'][2] == c['ends']['topTile'][2] - 1
                            for c in CASES))


if __name__ == '__main__':
    unittest.main()
