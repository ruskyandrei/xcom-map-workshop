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
                zones = made_zones.piece_slots(c['kind'], c['own'], c['sides'], c['others'], c['look'], c.get('trims'))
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


class ZoneMapping(unittest.TestCase):
    """A wall face's zone mapped by its slots (`slotMapping`, zone_edits.py): a fit across fits the zone's own height
    (a band at the wall's foot, once, its picture's foot at the zone's), the other slots keep their own."""
    WALL = dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, tall='repeat', openings=[], seed=2,
                mappingOrigin={'faces': [0.0, 0.0, 0.0]})

    def faces(self, wall):
        seen = []
        real = frac_wall.mapped_faces

        def spy(faces, numbers):
            real(faces, numbers)
            seen.extend(p for p in faces.polys if p['role'] == 'faces')
        frac_wall.mapped_faces = spy
        try:
            frac_wall.build(wall)
        finally:
            frac_wall.mapped_faces = real
        return seen

    def test_a_band_fits_its_own_height_once(self):
        band = dict(mode='size', modeV='fit', u=192.0, v=192.0, world=True)
        self.assertEqual(frac_wall.zone_heights(self.WALL, 'A', [0]), (12.0, 192.0))
        mapped = self.faces(dict(self.WALL, slotMapping=[dict(face='A', slots=[0], surface=band)]))
        plain = self.faces(dict(self.WALL))
        vs = [(z, uv[1]) for p in mapped if p['slot'] == 0 and p['normal'][1] > 0 for (_, _, z), uv in zip(p['points'], p['uv0'])]
        for z, v in vs:
            # (a polygon's coordinates may be moved by whole repeats: free_form.held)
            d = v + (z - 12.0) / 180.0
            self.assertAlmostEqual(d, round(d), places=6)
        spans = [max(uv[1] for uv in p['uv0']) - min(uv[1] for uv in p['uv0']) for p in mapped if p['slot'] == 0]
        self.assertLessEqual(max(spans), 1.0 + 1e-6)
        self.assertEqual({round(z, 3) for z, _ in vs} >= {12.0, 192.0}, True)
        # (its other slots, and face B's slot of the same look, keep their look's own)
        self.assertEqual([p['uv0'] for p in mapped if p['slot'] != 0 or p['normal'][1] < 0],
                         [p['uv0'] for p in plain if p['slot'] != 0 or p['normal'][1] < 0])

    def polys(self, wall):
        seen = []
        real = frac_wall.mapped_faces

        def spy(faces, numbers):
            real(faces, numbers)
            seen.extend(faces.polys)
        frac_wall.mapped_faces = spy
        try:
            frac_wall.build(wall)
        finally:
            frac_wall.mapped_faces = real
        return seen

    def test_a_bands_end_returns_go_with_it(self):
        # (F-803: the strips across the wall's ends in the band's slot take its mapping, its foot at the band's foot,
        # the picture going on round the corner from the face; the ends' other slots keep their look's)
        band = dict(mode='size', modeV='fit', u=192.0, v=192.0, world=True)
        mapped = self.polys(dict(self.WALL, slotMapping=[dict(face='A', slots=[0], surface=band)]))
        plain = self.polys(dict(self.WALL))
        ends = [p for p in mapped if p['role'] == 'ends' and p['slot'] == 0]
        self.assertTrue(ends, 'the wall has end returns in its band\'s slot')
        for p in ends:
            for (_, _, z), uv in zip(p['points'], p['uv0']):
                d = uv[1] + (z - 12.0) / 180.0
                self.assertAlmostEqual(d, round(d), places=6)
        # (at the face's edge a return's u is the face's there, as the corner meets: x1's end, side A at its thickest)
        face = [p for p in mapped if p['role'] == 'faces' and p['slot'] == 0 and p['normal'][1] > 0]
        end = next(p for p in ends if p['normal'][0] > 0)
        k = max(range(len(end['points'])), key=lambda i: end['points'][i][1])
        x, y, z = end['points'][k]
        near = [uv[0] for p in face for (px, py, pz), uv in zip(p['points'], p['uv0'])
                if abs(px - x) < 1e-6 and abs(pz - z) < 1e-6]
        if near:
            self.assertAlmostEqual((end['uv0'][k][0] - near[0]) % 1.0 if abs((end['uv0'][k][0] - near[0]) % 1.0) < 0.5 else
                                   (end['uv0'][k][0] - near[0]) % 1.0 - 1.0, 0.0, places=6)
        others = lambda polys: [p['uv0'] for p in polys if p['role'] == 'ends' and p['slot'] != 0]
        self.assertEqual(others(mapped), others(plain))
        # (with no zone mapped the ends keep their look's mapping)
        self.assertEqual([p['uv0'] for p in self.polys(dict(self.WALL)) if p['role'] == 'ends'],
                         [p['uv0'] for p in plain if p['role'] == 'ends'])

    def test_a_zone_mapping_is_checked(self):
        bad = dict(self.WALL, slotMapping=[dict(face='C', slots=[0], surface=dict(mode='size', u=1, v=1))])
        with self.assertRaises(ValueError):
            frac_wall.check_free(bad)


if __name__ == '__main__':
    unittest.main()
