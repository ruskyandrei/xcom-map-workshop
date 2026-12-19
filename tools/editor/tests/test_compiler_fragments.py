"""The compiler and a made wall's fragments (stage M3b; wall_fragments.py): a preset goes to the Build's numbers as it
is, noted with its cells and about how many fragments it makes against its look's; a null is taken out (its look's);
another value leaves the wall out; a wall naming none compiles as before."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
from editor_fixtures import made, refused  # noqa: E402
from test_compiler_zones import WALL, compile_with, native_made, wall  # noqa: E402


class Fragments(unittest.TestCase):
    def test_a_preset_goes_to_the_build_noted(self):
        spec, report = compile_with([made(wall(fragments='smaller'))])
        self.assertTrue(report['ok'], refused(report))
        (c,) = native_made(spec)
        self.assertEqual(c['generated']['wall']['fragments'], 'smaller')
        note = next(n for n in report['notes'] if n['code'] == 'fragments-preset')
        # (the Bar's inside wall: cells 96 by 80, a wall 384 long two storeys tall)
        self.assertIn("breaks into smaller pieces than its look's: cells 67.882 along by 56.569 up where its look's are 96 by 80",
                      note['message'])
        # (about how many times its look's fragments: the cells' areas, which a storey's split cuts alike)
        self.assertIn("so about 2.0 times its look's fragments", note['message'])
        self.assertEqual((note['fragments'], note['look'], note['ratio']), ('smaller', 20, 2.0))
        self.assertGreater(note['count'], 1.5 * note['look'])

    def test_null_is_its_looks_and_none_compiles_as_before(self):
        a, _ = compile_with([made(wall(fragments=None))])
        b, report = compile_with([made(WALL)])
        self.assertEqual(native_made(a), native_made(b))
        self.assertNotIn('fragments', native_made(a)[0]['generated']['wall'])
        self.assertFalse([n for n in report['notes'] if n['code'] == 'fragments-preset'])

    def test_another_value_leaves_the_wall_out(self):
        spec, report = compile_with([made(wall(fragments='tiny'))])
        (e,) = refused(report)
        self.assertEqual((e['code'], e['field']), ('malformed', 'fragments'))
        self.assertIn("a wall's fragments are its look's (left out) or smaller or larger", e['message'])
        self.assertEqual(native_made(spec), [])


if __name__ == '__main__':
    unittest.main()
