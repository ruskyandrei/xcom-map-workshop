"""Does it belong (belong.py, F1, F3, F4, F5) on small scenes made here: a tunnel too low and one tall enough, a wall
standing on the ground, a slab floating over it, a made piece set beside a family's numbers, a second pair of eyes'
brief and the objections list."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shapes_fixtures  # noqa: E402,F401  (puts the shapes tools on the path)
import geometry  # noqa: E402
import check  # noqa: E402
import belong  # noqa: E402


def tunnel(top):
    """A made tunnel two tiles wide along x, 4 tiles long: two walls 16 thick and a roof slab from `top` to top + 8,
    each a closed box."""
    return np.concatenate([geometry.box_triangles((0, -112, 0), (384, -96, top)),
                           geometry.box_triangles((0, 96, 0), (384, 112, top)),
                           geometry.box_triangles((0, -112, top), (384, 112, top + 8))])


def target_of(parts, made=None, ground=0.0):
    scene = geometry.Scene.made_up(parts)
    names = list(dict(parts).keys()) if isinstance(parts, dict) else [n for n, _ in parts]
    for k, name in enumerate(names):
        scene.pieces[k].made = made is None or name in made
    return geometry.Target(None, scene, range(len(scene.pieces)), [], ground=ground)


class Stands(unittest.TestCase):
    """F5: headroom over the tiles under a made piece, and a gap under its lowest edges."""

    def test_a_tunnel_too_low_inside_is_found_and_a_tall_one_is_not(self):
        got, numbers = belong.f5_stands(target_of({'low': tunnel(116)}), [0])
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].extra['tiles'], 8)
        self.assertAlmostEqual(got[0].size, 116.0, places=3)
        self.assertEqual(belong.f5_stands(target_of({'tall': tunnel(200)}), [0])[0], [])

    def test_a_wall_standing_on_the_ground_is_not_a_low_ceiling(self):
        wall = geometry.box_triangles((0, 0, 0), (384, 96, 120))
        got, numbers = belong.f5_stands(target_of({'wall': wall}), [0])
        self.assertEqual(got, [])

    def test_a_slab_floating_over_the_ground_has_a_gap_under_it(self):
        sheet = np.array([[(0, 0, 10), (192, 0, 10), (192, 192, 10)], [(0, 0, 10), (192, 192, 10), (0, 192, 10)]],
                         float)
        got, _ = belong.f5_stands(target_of({'sheet': sheet}), [0])
        self.assertTrue(any('gap under the hull' in f.what for f in got))
        flat = sheet.copy()
        flat[..., 2] = 0.5
        got, _ = belong.f5_stands(target_of({'sheet': flat}), [0])
        self.assertFalse(any('gap under the hull' in f.what for f in got))


class AgainstKit(unittest.TestCase):
    """F1: a made piece set beside a family's numbers."""

    def test_a_strange_material_sides_off_the_module_a_top_over_the_crest_and_a_plain_face(self):
        t = target_of({'made': geometry.box_triangles((0, 0, 0), (200, 200, 400))})
        t.scene.material[:] = 7
        family = dict(materials=[dict(material='Pkg.Materials.5')], module=dict(module=96, share=0.8),
                      heights=dict(crest=300), detailEvery=1000.0)
        got, numbers = belong.f1_kit(t, [0], family)
        what = ' '.join(f.what for f in got)
        self.assertIn('which the family\'s pieces do not', what)
        self.assertIn('whole 96s', what)
        self.assertIn('over the family\'s crest', what)
        self.assertIn('plain', what)
        self.assertEqual(numbers['strange'], ['7'])

    def test_a_piece_like_its_family_passes(self):
        parts = {'made': geometry.box_triangles((0, 0, 0), (192, 192, 200))}
        for i in range(4):
            parts['bolt%d' % i] = geometry.box_triangles((40 * i, -20, 50), (40 * i + 10, -2, 60))
        t = target_of(parts, made={'made'})
        t.scene.material[:] = 5
        family = dict(materials=[dict(material='Pkg.Materials.5')], module=dict(module=96, share=0.8),
                      heights=dict(crest=300), detailEvery=100000.0)
        got, numbers = belong.f1_kit(t, [0], family)
        self.assertEqual(got, [])
        self.assertEqual(numbers['details'], 4)


class Eyes(unittest.TestCase):
    """F3 and F4."""

    def test_a_brief_hides_which_picture_is_made(self):
        with tempfile.TemporaryDirectory() as d:
            pics = []
            for i in range(3):
                p = Path(d) / ('src%d.png' % i)
                p.write_bytes(b'png%d' % i)
                pics.append((p, i == 1))
            brief, key = belong.brief(pics, Path(d) / 'eyes', seed=4)
            text = brief.read_text(encoding='utf-8')
            keyed = json.loads(key.read_text(encoding='utf-8'))
            self.assertEqual(sorted(keyed), ['A', 'B', 'C'])
            self.assertEqual(sum(v['made'] for v in keyed.values()), 1)
            self.assertNotIn('src', text)
            listed = text.split('## The pictures')[1].split('## Questions')[0]
            self.assertNotIn('made', listed.lower())
            self.assertEqual(listed.count('.png'), 3)
            for q in belong.QUESTIONS:
                self.assertIn(q, text)

    def test_each_objection_lists_the_findings_of_its_checks(self):
        findings = [check.Finding('G4', check.JUDGE, 'a seam'), check.Finding('G5', check.MUST, 'through a wall')]
        rows = {o['what']: o for o in belong.objections(findings)}
        self.assertEqual(rows['a piece through a wall into a room']['mustBeNone'], 1)
        self.assertEqual(rows['a gap between a rim and a roof']['toJudge'], 1)
        self.assertEqual(rows['bare ground where a floor belongs']['toJudge'], 0)
        self.assertTrue(all(o['checks'] for o in belong.OBJECTIONS))


if __name__ == '__main__':
    unittest.main()
