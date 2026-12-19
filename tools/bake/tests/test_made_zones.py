"""Which slots a made piece's zones draw in (made_zones.py; the asset library plan, 11.2 as its section 35 corrects it):
every case of made_zone_cases.json, which the page's twin (web/made_zones.js) passes too (made_zones_test.mjs); the
tables in it are the catalogue's recipes read now; and the rule over the whole catalogue."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent)]
import made_zones  # noqa: E402
import frac_slab  # noqa: E402
import frac_wall  # noqa: E402
import ground  # noqa: E402
import looks  # noqa: E402

DOC = json.loads((HERE / 'made_zone_cases.json').read_text(encoding='utf-8'))


class Cases(unittest.TestCase):
    def test_every_case(self):
        self.assertGreaterEqual(len(DOC['cases']), 20)
        for c in DOC['cases']:
            with self.subTest(c['name']):
                zones = made_zones.piece_slots(c['kind'], c['own'], c['sides'], c['others'], c['look'])
                self.assertEqual(zones, c['zones'])
                self.assertEqual(made_zones.named_slots(zones, [tuple(n) for n in c['named']]), c['rows'])

    def test_the_tables_are_the_recipes_read_now(self):
        ids = dict(fracWall={'bar-inside': made_zones.look_zones('fracWall', frac_wall.look_of({}))},
                   fracSlab={k: made_zones.look_zones('fracSlab', frac_slab.look_of({'look': k})) for k in ('roof', 'floor')},
                   ground={'default': made_zones.look_zones('ground', ground.look_of({}))})
        self.assertEqual(ids, DOC['idLooks'])
        for c in DOC['cases']:
            kind = dict(fracWall='wall', fracSlab='slab', ground='ground')[c['kind']]
            e = looks.entry(kind, c['look'])
            if e:
                self.assertEqual(made_zones.look_zones(c['kind'], e['recipe']), c['own'], c['name'])
            for mesh, table in c['others'].items():
                self.assertEqual(made_zones.look_zones('fracWall', looks.entry('wall', mesh)['recipe']), table)

    def test_over_the_catalogue(self):
        """Every wall look: its faces' slots, trims and caps lie in its sections, the trim zone holds no face slot and
        no interior one, a band is the first face slot of a face of two or more; every slab and ground look one slot a
        zone."""
        walls = looks.catalogue('wall')[0]['looks']
        self.assertGreater(len(walls), 300)
        for e in walls:
            t = made_zones.look_zones('fracWall', e['recipe'])
            z = made_zones.wall_slots(t, None, {}, e['mesh'])
            n = t['sections']
            for slots in list(t['faces'].values()) + list(t['trims'].values()) + [t['caps']]:
                self.assertTrue(all(0 <= s < n for s in slots), e['mesh'])
            self.assertFalse(set(z['trim']) & (set(z['A.surface']) | set(z['B.surface'])), e['mesh'])
            for X in 'AB':
                self.assertEqual(z[X + '.band'], z[X + '.surface'][:1] if len(z[X + '.surface']) > 1 else [])
        for kind, k in (('fracSlab', 'slab'), ('ground', 'ground')):
            for e in looks.catalogue(k)[0]['looks']:
                t = made_zones.look_zones(kind, e['recipe'])
                self.assertTrue(all(len(v) == 1 for key, v in t.items() if key != 'sections'), e['mesh'])

    def test_a_listing_carries_each_looks_table(self):
        for kind, k in (('fracWall', 'wall'), ('fracSlab', 'slab'), ('ground', 'ground')):
            listed = looks.listing(k)['looks']
            catalogued = looks.catalogue(k)[0]['looks']
            for row, e in zip(listed[:40], catalogued[:40]):
                self.assertEqual(row['zones'], made_zones.look_zones(kind, e['recipe']), e['mesh'])

    def test_a_named_slot_two_zones_take(self):
        zones = {'A.surface': [0], 'A.band': [], 'B.surface': [0], 'B.band': [], 'trim': [1], 'inside': [2]}
        rows = made_zones.named_slots(zones, [('B.surface', 'X.Y'), ('A.surface', 'X.Z')])
        self.assertEqual([(r['zone'], r['slots'], r['lost'], r['shared']) for r in rows],
                         [('A.surface', [0], [], ['B.surface']), ('B.surface', [], [0], [])])


if __name__ == '__main__':
    unittest.main()
