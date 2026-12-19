"""A made wall's fragments chosen apart from its look (the asset library plan, 12.3; stage M3b: a free wall's
`fragments`, wall_fragments.py): each preset's cells against its look's, inside the range the game's own walls have; the
outline, collision and seed kept; about twice or half the fragments; a wall naming none built byte for byte as before;
the refusals."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import frac_wall  # noqa: E402
import gen_mesh  # noqa: E402
import looks  # noqa: E402
import made_split  # noqa: E402
import wall_fragments  # noqa: E402
from free_form import NumbersError  # noqa: E402
from test_frac_wall import sound  # noqa: E402
from test_wall_trims import CROWN, look, wall  # noqa: E402

HIGHRISE = 'URB_HighRise_FRAC.Meshes.HighRise_384Facade_FRACTURED'


def fragments(built):
    return built['mesh']['fractured']['fragments']


def mesh_bytes(built):
    return gen_mesh.write(dict(built['mesh'], bodySetup=0), 0)


class Presets(unittest.TestCase):
    def test_the_range_is_the_game_walls_own(self):
        # (every look of the catalogue: its cells' least and most each way, and its jitter)
        entries = json.loads((HERE.parent / 'looks' / 'walls.json').read_text(encoding='utf-8'))['looks']
        cells = [e['recipe']['cell'] for e in entries]
        for k, (lo, hi) in enumerate(wall_fragments.GAME_RANGE):
            self.assertEqual((round(min(c[k] for c in cells), 1), round(max(c[k] for c in cells), 1)), (lo, hi))
        self.assertEqual({e['recipe']['jitter'] for e in entries}, {0.3})
        for e in entries:
            for value in wall_fragments.PRESETS:
                for c, (lo, hi) in zip(wall_fragments.cells(e['recipe']['cell'], value), wall_fragments.GAME_RANGE):
                    self.assertTrue(lo <= c <= hi, (e['mesh'], value, c))

    def test_a_presets_cells_are_its_looks_scaled(self):
        own = frac_wall.shaped(wall())
        self.assertEqual(own['cell'], [98.2, 58.0])
        smaller, larger = (frac_wall.shaped(wall(fragments=v)) for v in ('smaller', 'larger'))
        # (CROWN's 58 up, over the square root of two, is 41: the game's least, 42.8, is taken)
        self.assertEqual(smaller['cell'], [69.438, 42.8])
        self.assertEqual(larger['cell'], [138.876, 82.024])
        for R in (smaller, larger):
            for key in ('profile', 'strips', 'slots', 'splits', 'faceUV', 'caps', 'collisionY', 'jitter', 'bottom', 'top'):
                self.assertEqual(R[key], own[key], key)
        # (a look with large cells: its larger ones stop at the game's most along the wall)
        self.assertEqual(wall_fragments.cells([128.0, 128.0], 'larger'), [153.6, 181.019])

    def test_smaller_makes_about_twice_the_fragments_and_larger_about_half(self):
        # (a plain wall: a gap splits the cells it crosses, so a wall with gaps has more fragments than cells either way)
        plain = dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, seed=7, tall='repeat', openings=[],
                     look=look(CROWN))
        own = frac_wall.build(plain)
        smaller, larger = frac_wall.build(dict(plain, fragments='smaller')), frac_wall.build(dict(plain, fragments='larger'))
        for built in (smaller, larger):
            sound(self, built)
            self.assertEqual(built['solids'], own['solids'])
        self.assertEqual([len(fragments(b)) for b in (own, smaller, larger)], [32, 60, 15])
        self.assertTrue(len(mesh_bytes(smaller)) > 1.5 * len(mesh_bytes(own)) > 2.4 * len(mesh_bytes(larger)))
        # (the wall with a doorway, a window and a leaning end: its cells' seeds as many again, its gaps' splits added)
        seeds = [len(frac_wall.free_seeds(wall(fragments=v), frac_wall.shaped(wall(fragments=v)))) for v in (None, 'smaller', 'larger')]
        self.assertEqual(seeds, [27, 47, 11])
        built = frac_wall.build(wall(fragments='smaller'))
        sound(self, built)
        self.assertEqual(built['solids'], frac_wall.build(wall())['solids'])
        # (the same seed, the same break each Build)
        self.assertEqual(mesh_bytes(frac_wall.build(dict(plain, fragments='smaller'))), mesh_bytes(smaller))

    def test_a_wall_naming_none_builds_as_before(self):
        R = frac_wall.shaped(wall())
        self.assertIs(wall_fragments.applied(R, None), R)
        # (null is its look's: the same cells and solids; the compiler takes a null out, so none is ever written)
        a, b = frac_wall.build(wall(fragments=None)), frac_wall.build(wall())
        self.assertEqual(fragments(a), fragments(b))
        self.assertEqual(a['solids'], b['solids'])

    def test_a_split_walls_pieces_take_it(self):
        # (a wall longer and taller than a piece: every piece is cut by the same cells, from the whole wall's origin)
        w = dict(free=1, x0=0.0, x1=2200.0, y0=-8.0, y1=8.0, z0=-16.0, z1=700.0, seed=2, tall='stretch',
                 openings=[], look=look(CROWN), fragments='larger')

        def look_storeys(numbers):
            own = frac_wall.storeys_of(frac_wall.look_of(numbers))
            return max(own), max(own) > 1 and 1 in own

        def heights(numbers):
            R = frac_wall.shaped(numbers)
            return float(R['bottom']), float(R['top'])
        pieces = list(made_split.wall_pieces(w, look_storeys, heights))
        self.assertGreater(len(pieces), 1)
        for _, _, piece in pieces:
            self.assertEqual(piece.get('fragments'), 'larger')
            self.assertEqual(frac_wall.shaped(piece)['cell'], [138.876, 82.024])
            sound(self, frac_wall.build(piece))

    def test_refusals(self):
        for bad in ('large', 'Smaller', 2, ['smaller'], {}):
            with self.assertRaises(NumbersError) as caught:
                frac_wall.check_free(wall(fragments=bad))
            self.assertEqual(caught.exception.code, 'fragments', bad)
        frac_wall.check_free(wall(fragments='smaller'))


if __name__ == '__main__':
    unittest.main()
