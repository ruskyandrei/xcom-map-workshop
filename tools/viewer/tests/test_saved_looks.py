"""A saved look's rule (saved_looks.py; the asset library plan, 12.4, mock 8A; stage M6): what a look takes of a made
wall, by exclusion, and what giving it to another wall does, with what does not fit said and given as near as it can be.
The walls are made by the test; the catalogue is the editor's own (tools/bake/looks/walls.json)."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import saved_looks  # noqa: E402
from projects import ProjectError  # noqa: E402

BAR_B = 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED'
BAR_A = 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
TIRE_C = 'URB_TireMerchant_FRAC.Meshes.TireMerchantWallC_FRACTURED'      # its side A reaches 40 units in


def wall(**numbers):
    n = dict(free=1, x0=0, x1=288, y0=-8, y1=8, z0=-16, z1=256, tall='repeat', openings=[], seed=7,
             look=dict(mesh=BAR_B, measure=1))
    n.update(numbers)
    return dict(kind='fracWall', version=5, wall=n)


DRESSED = wall(sides={'A': {'surface': {'material': {'asset': 'red-brick', 'revision': 2}},
                            'band': {'material': {'game': 'URB_Bar.Materials.Bar_Tile'}}},
                      'B': {'look': {'mesh': BAR_A, 'measure': 1}, 'side': 'B'}},
               materials={'trim': {'material': {'game': 'URB_Bar.Materials.Bar_Trim'}}},
               mapping={'surfaces': {'faces': {'mode': 'size', 'u': 192, 'v': 192}}},
               openings=[{'x0': 96, 'x1': 192, 'z0': 0, 'z1': 160}], seed=3, x1=480, z1=384)


class Choices(unittest.TestCase):
    def test_a_look_takes_everything_but_what_each_wall_keeps(self):
        choices = saved_looks.choices_of(DRESSED)
        self.assertEqual(sorted(choices), ['look', 'mapping', 'materials', 'sides'])
        for key in ('x0', 'x1', 'y0', 'y1', 'z0', 'z1', 'tall', 'openings', 'seed', 'free'):
            self.assertNotIn(key, choices)
        # (a copy: the wall's numbers are not the look's)
        choices['sides']['A']['surface']['material']['revision'] = 9
        self.assertEqual(DRESSED['wall']['sides']['A']['surface']['material']['revision'], 2)

    def test_a_field_a_later_stage_adds_is_kept_without_a_change_here(self):
        later = wall(fragments='large', sides={'A': {'trims': 'none', 'surface': {'material': {'game': 'A.B.C'}}}})
        choices = saved_looks.choices_of(later)
        self.assertEqual((choices['fragments'], choices['sides']['A']['trims']), ('large', 'none'))
        given, _ = saved_looks.applied(wall(), {'fragments': 'large'})
        self.assertEqual(given['wall']['fragments'], 'large')

    def test_a_piece_that_is_no_wall_has_no_look(self):
        with self.assertRaises(saved_looks.LookError) as caught:
            saved_looks.choices_of(dict(kind='fracSlab', version=4, slab={}))
        self.assertEqual(caught.exception.code, 'look-piece')


class Applied(unittest.TestCase):
    def test_joined_caps_belong_to_the_receiving_wall_but_the_trim_is_a_look_choice(self):
        source_cap = dict(height=12, overhang=5, end=6)
        source = dict(DRESSED, wall=dict(DRESSED['wall'], cap=source_cap))
        choices = saved_looks.choices_of(source)
        self.assertNotIn('cap', choices)
        self.assertEqual(choices, saved_looks.choices_of(DRESSED))
        # Early saved looks could carry a cap. They must still open and apply only the finish.
        own = dict(height=8.5, overhang=1.25, start=3)
        for look in (choices, dict(choices, cap=source_cap)):
            saved_looks.check(dict(piece='wall', choices=look))
            self.assertEqual(saved_looks.words(look), saved_looks.words(choices))
            for target in (wall(), wall(cap=own)):
                before = copy.deepcopy(target)
                out, notes = saved_looks.applied(target, look)
                self.assertEqual(notes, [])
                self.assertEqual(out['wall'].get('cap'), target['wall'].get('cap'))
                self.assertEqual(out['wall']['materials']['trim'], choices['materials']['trim'])
                if 'cap' in target['wall']:
                    out['wall']['cap']['height'] += 1
                self.assertEqual(target, before)

    def test_the_whole_wall_takes_the_look_and_keeps_its_own(self):
        target = wall(x1=192, z1=200, seed=11, openings=[{'x0': 10, 'x1': 60, 'z0': 0, 'z1': 150}], tall='stretch',
                      sides={'A': 'B'}, materials={'inside': {'material': {'game': 'X.Y.Z'}}},
                      mappingOrigin={'faces': [5, 0]})
        target['blasts'] = [{'at': [10, 0, 50], 'radius': 40}]
        out, notes = saved_looks.applied(target, saved_looks.choices_of(DRESSED), least=None)
        n = out['wall']
        self.assertEqual(notes, [])
        self.assertEqual((n['x1'], n['z1'], n['seed'], n['tall'], n['openings'], n['mappingOrigin']),
                         (192, 200, 11, 'stretch', [{'x0': 10, 'x1': 60, 'z0': 0, 'z1': 150}], {'faces': [5, 0]}))
        self.assertEqual(n['sides'], DRESSED['wall']['sides'])
        # (the look sets the whole wall: a zone the target named and the look does not is gone)
        self.assertEqual(n['materials'], DRESSED['wall']['materials'])
        self.assertEqual(out['blasts'], target['blasts'])
        self.assertEqual((out['kind'], out['version']), ('fracWall', 5))

    def test_giving_a_wall_its_own_look_changes_nothing(self):
        out, notes = saved_looks.applied(DRESSED, saved_looks.choices_of(DRESSED))
        self.assertEqual((out, notes), (DRESSED, []))

    def test_a_face_the_wall_is_too_thin_for_shows_its_own_side_and_says_so(self):
        look = dict(look=dict(mesh=BAR_B, measure=1),
                    sides={'B': {'base': {'look': {'mesh': TIRE_C, 'measure': 1}, 'side': 'A'},
                                 'surface': {'material': {'game': 'A.B.C'}}}})
        out, notes = saved_looks.applied(wall(y0=-8, y1=8), look)
        self.assertEqual(out['wall']['sides'], {'B': {'surface': {'material': {'game': 'A.B.C'}}}})
        self.assertEqual([c for c, _ in notes], ['look-face-thin'])
        self.assertIn('needs the wall 20.5 thick (it is 16)', notes[0][1])
        # (a wall thick enough takes it whole)
        thick, notes = saved_looks.applied(wall(y0=-12, y1=12), look)
        self.assertEqual((thick['wall']['sides'], notes), (look['sides'], []))

    def test_zones_of_a_form_the_rule_does_not_read_are_left_out_and_said(self):
        look = dict(sides={'A': {'base': 'B', 'surface': {'material': {'game': 'bad path'}}}},
                    materials={'trim': {'material': {'game': 'A.B.C'}}})
        out, notes = saved_looks.applied(wall(), look)
        self.assertEqual((out['wall']['sides'], 'materials' in out['wall']), ({'A': 'B'}, False))
        self.assertEqual([c for c, _ in notes], ['look-zones'])

    def test_a_wall_of_an_older_form_is_refused_with_what_to_do(self):
        with self.assertRaises(saved_looks.LookError) as caught:
            saved_looks.applied(dict(kind='fracWall', version=3, wall=dict(x0=0, x1=192)), {})
        self.assertEqual(caught.exception.code, 'look-form')


class Words(unittest.TestCase):
    def test_what_it_keeps_and_leaves_in_words(self):
        said = saved_looks.words(saved_looks.choices_of(DRESSED), names={'red-brick': 'Red brick'})
        keeps = '\n'.join(said['keeps'])
        self.assertIn('Face 1: Bar Int Wall B, side A; its band Bar_Tile; its surface Red brick (yours)', keeps)
        self.assertIn('Face 2: Bar Int Wall A, side B', keeps)
        self.assertIn('Trims: Bar_Trim', keeps)
        self.assertIn('Mapping: the faces repeat every 192 by 192 units', keeps)
        self.assertEqual(said['leaves'], list(saved_looks.LEAVES))
        missing = saved_looks.words(saved_looks.choices_of(DRESSED))['keeps'][0]
        self.assertIn('red-brick (from pictures, not in your library)', missing)

    def test_the_materials_it_names(self):
        refs = saved_looks.references(saved_looks.choices_of(DRESSED))
        self.assertEqual([z for z, _ in refs], ['A.surface', 'A.band', 'trim'])
        self.assertEqual(saved_looks.assets_of(saved_looks.choices_of(DRESSED)), {'red-brick': [2]})


class Rule(unittest.TestCase):
    def record(self, **choices):
        return dict(piece='wall', choices=choices)

    def test_the_records_rule(self):
        saved_looks.check(self.record(**saved_looks.choices_of(DRESSED)))
        saved_looks.check(self.record(look='bar-inside', plain=True))
        for bad in (dict(look={'mesh': 'NoPackage'}), dict(plain='yes'), dict(mapping={'surfaces': {'faces': {'mode': 'x'}}}),
                    dict(sides={'C': 'A'}), dict(sides={'A': {'look': {'mesh': 'A.B', 'measure': 1}}}),
                    dict(materials={'roof': {'material': {'game': 'A.B.C'}}}), dict(x0=0)):
            with self.assertRaises(ProjectError, msg=bad):
                saved_looks.check(self.record(**bad))
        with self.assertRaises(ProjectError):
            saved_looks.check(dict(piece='slab', choices={}))
        with self.assertRaises(ProjectError):
            saved_looks.check(dict(piece='wall', choices={}, setting=''))

    def test_the_fixture_of_schema_1_reads(self):
        import json
        doc = json.loads((Path(__file__).with_name('asset_fixtures') / 'schema-1' / 'looks' / 'brick-low.json').read_text(encoding='utf-8'))
        saved_looks.check(doc)
        out, notes = saved_looks.applied(wall(), copy.deepcopy(doc['choices']))
        self.assertEqual((out['wall']['sides'], notes), (doc['choices']['sides'], []))


if __name__ == '__main__':
    unittest.main()
