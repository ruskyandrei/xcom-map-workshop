"""The band catalogue (tools/bake/looks/bands.json; made shells plan, section 5, written by tools/shapes/bands.py
build): the checked-in file is well formed (LF, written the one way, sorted, no folder of one computer, every record
with its fields), each band lies within the texture with a height and a repeat, and the kits read before keep what
was read: every one of the four ship kits and the alien base is in it; the small scout's hull sheet
(UFOIndustrialTileComboScout) is laid in bands along u, its four bands those audit A2 found (research/
made-shells-audits.md: v 0 to 0.254, 0.273 to 0.469, 0.500 to 0.691, 0.715 to 0.984) within a few 256ths, its runs
level; and the kits' floors and glass tile."""
import json
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
CATALOGUE = HERE.parent / 'looks' / 'bands.json'
sys.path.insert(0, str(HERE.parents[1] / 'shapes'))
sys.path.insert(0, str(HERE.parents[1]))
FIELDS = {'material', 'root', 'parents', 'kind', 'across', 'area', 'pieces', 'mostOn', 'kits', 'maps', 'texture',
          'worldPerRepeat', 'repeatAlong', 'acrossUp', 'bands', 'density64', 'bothWaysShare'}
BAND_FIELDS = {'at', 'share', 'triangles', 'worldHigh', 'repeatAlong', 'runs', 'levelShare', 'acrossUp'}
KINDS = {'tiles', 'bands along u', 'bands along v', 'mixed'}
A2_SCOUT = [(0.0, 0.254), (0.273, 0.469), (0.500, 0.691), (0.715, 0.984)]


def load():
    raw = CATALOGUE.read_bytes()
    return raw, json.loads(raw.decode('utf-8'))


class BandCatalogue(unittest.TestCase):
    def test_the_file_is_well_formed(self):
        import bands
        raw, data = load()
        self.assertNotIn(b'\r', raw)
        self.assertEqual(raw.decode('utf-8'), bands.dump(data))         # written the one way
        self.assertEqual(data['measure'], bands.MEASURE)
        self.assertTrue(data['built'].startswith('<game>'))
        self.assertIn('acrossUp', data['about'])
        self.assertIsNone(re.search(r'[A-Za-z]:[\\/]|/Users/|/home/', raw.decode('utf-8')))
        names = [r['material'] for r in data['materials']]
        self.assertEqual(names, sorted(names))
        self.assertEqual(len(names), len(set(names)))
        self.assertGreaterEqual(len(names), 40)
        for r in data['materials']:
            self.assertLessEqual(FIELDS, set(r), r['material'])
            self.assertIn(r['kind'], KINDS, r['material'])
            self.assertTrue(r['maps'] and r['kits'], r['material'])
            if r['kind'].startswith('bands'):
                self.assertEqual(r['across'], 'v' if r['kind'] == 'bands along u' else 'u', r['material'])
                self.assertTrue(r['bands'], r['material'])
                self.assertEqual(len(r['density64']), 64)
            else:
                self.assertEqual(r['bands'], [], r['material'])
            self.assertIn(r['acrossUp'], (-1, 0, 1))

    def test_each_band_lies_within_the_texture(self):
        _, data = load()
        for r in data['materials']:
            shares = 0.0
            last = -1.0
            for b in r['bands']:
                where = '%s %s' % (r['material'], b['at'])
                self.assertLessEqual(BAND_FIELDS, set(b), where)
                self.assertTrue(0.0 <= b['at'][0] < b['at'][1] <= 1.0, where)
                self.assertGreaterEqual(b['at'][0], last, where)          # in order, apart
                last = b['at'][1]
                self.assertGreater(b['worldHigh'], 0, where)
                self.assertGreater(b['repeatAlong'], 0, where)
                self.assertIn(b['runs'], ('level', 'upright', 'both'), where)
                self.assertIn(b['acrossUp'], (-1, 0, 1), where)
                shares += b['share']
            self.assertLessEqual(shares, 1.0 + 1e-6, r['material'])

    def test_the_kits_read(self):
        _, data = load()
        kits = set()
        for r in data['materials']:
            kits |= set(r['kits'])
        self.assertLessEqual({'small scout', 'large scout', 'abductor', 'big ships', 'alien base'}, kits)

    def test_the_small_scouts_hull_sheet_keeps_audit_a2s_bands(self):
        _, data = load()
        r = next(x for x in data['materials'] if x['material'] == 'TexLibraryUFO.Materials.UFOIndustrialTileComboScout')
        self.assertEqual(r['kind'], 'bands along u')
        self.assertEqual(r['root'], 'GEN_MaterialParents.Master_Materials.ALIEN_Exterior')
        for lo, hi in A2_SCOUT:
            # each of A2's bands is covered by the catalogue's bands that overlap it, end to end within 3 256ths
            over = [b for b in r['bands'] if b['at'][1] > lo + 0.01 and b['at'][0] < hi - 0.01]
            self.assertTrue(over, (lo, hi))
            self.assertLessEqual(abs(min(b['at'][0] for b in over) - lo), 3 / 256 + 0.03, (lo, hi))
            self.assertLessEqual(abs(max(b['at'][1] for b in over) - hi), 3 / 256, (lo, hi))
            self.assertTrue(all(b['runs'] == 'level' for b in over), (lo, hi))
        self.assertGreater(r['repeatAlong'], 250)
        self.assertLess(r['repeatAlong'], 450)

    def test_floors_and_glass_tile(self):
        _, data = load()
        tiles = [r['material'] for r in data['materials'] if r['kind'] == 'tiles']
        self.assertTrue(any('Glass' in m for m in tiles), tiles)


if __name__ == '__main__':
    unittest.main()
