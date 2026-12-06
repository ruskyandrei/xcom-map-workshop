"""The texture and light checks (texture_checks.py, T1 to T5, L1 and L2) on small scenes made here: quads with known
texture and lightmap coordinates beside a game piece of the same material."""
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shapes_fixtures  # noqa: E402,F401  (puts the shapes tools on the path)
import geometry  # noqa: E402
import check  # noqa: E402
import texture_checks as tc  # noqa: E402


def quad(x0, y0, x1, y1, z=0.0):
    """Two triangles of a rectangle in a plane of z, facing up."""
    a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    return np.array([[a, b, c], [a, c, d]], float)


def mapped(tris, su, sv, du=0.0, dv=0.0):
    """Texture coordinates of x / su + du and y / sv + dv at each corner."""
    return np.stack([tris[..., 0] / su + du, tris[..., 1] / sv + dv], -1)


def scene_of(parts):
    """parts: [(name, made, triangles, material, uv, light or None)]: a Scene, each piece one component (its index
    plus one)."""
    tris, owner, mats, uvs, lights, comps, pieces = [], [], [], [], [], [], []
    for k, (name, made, t, mat, uv, light) in enumerate(parts):
        t = np.asarray(t, float).reshape(-1, 3, 3)
        tris.append(t)
        owner.append(np.full(len(t), k))
        mats.append(np.full(len(t), mat))
        uvs.append(np.asarray(uv, float).reshape(-1, 3, 2))
        lights.append(np.full((len(t), 3, 2), np.nan) if light is None else np.asarray(light, float).reshape(-1, 3, 2))
        comps.append(np.full(len(t), k + 1))
        pc = geometry.Piece(name, k + 1, 'XComLevelActor', ['Made.%s' % name if made else 'Game.%s' % name], made=made)
        pc.components = [k + 1]
        pieces.append(pc)
    return geometry.Scene(np.concatenate(tris), np.concatenate(owner), pieces, material=np.concatenate(mats),
                          uv=np.concatenate(uvs), light=np.concatenate(lights), component=np.concatenate(comps))


class Densities(unittest.TestCase):
    def test_repeats_each_way_stretch_and_density(self):
        t = quad(0, 0, 100, 100)
        du, dv, st, dens = tc.densities(t, mapped(t, 100, 50))
        np.testing.assert_allclose(du, 0.01)
        np.testing.assert_allclose(dv, 0.02)
        np.testing.assert_allclose(st, 2.0)
        np.testing.assert_allclose(dens, np.sqrt(0.01 * 0.02))

    def test_a_texture_folded_to_a_line_stretches_without_end(self):
        t = quad(0, 0, 100, 100)
        uv = mapped(t, 100, 100)
        uv[..., 1] = 0.0
        self.assertTrue(np.isinf(tc.densities(t, uv)[2]).all())

    def test_weighted_quantile(self):
        self.assertEqual(tc.weighted_quantile([1, 2, 3], [1, 1, 10], 0.5), 3)
        self.assertTrue(np.isnan(tc.weighted_quantile([np.nan], [1], 0.5)))


class Stretch(unittest.TestCase):
    """T1: a made piece's texture against the same material on a game piece."""

    def parts(self, su, sv):
        game = quad(0, 0, 400, 400)
        made = quad(500, 0, 900, 400)
        return [('game', False, game, 5, mapped(game, 100, 100), None),
                ('made', True, made, 5, mapped(made, su, sv), None)]

    def test_twice_the_repeats_along_u_is_found(self):
        s = scene_of(self.parts(50, 100))
        got, numbers = tc.t1_stretch(s, [1])
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].extra['alongU'], 2.0, places=3)
        self.assertAlmostEqual(got[0].extra['alongV'], 1.0, places=3)
        self.assertEqual(got[0].list, check.JUDGE)
        self.assertEqual(numbers['pieces'][0]['gamePieces'], 1)

    def test_the_games_own_density_is_not_found(self):
        got, _ = tc.t1_stretch(scene_of(self.parts(100, 100)), [1])
        self.assertEqual(got, [])

    def test_with_no_game_use_a_piece_is_set_against_its_own_middle(self):
        made = np.concatenate([quad(0, 0, 400, 400), quad(400, 0, 800, 400)])
        uv = np.concatenate([mapped(made[:2], 100, 100), mapped(made[2:], 100, 300)])
        got, numbers = tc.t1_stretch(scene_of([('made', True, made, 7, uv, None)]), [0])
        self.assertIn('own middle', numbers['pieces'][0]['basis'])
        self.assertEqual(len(got), 1)


class Density(unittest.TestCase):
    """T2: across a seam, by repeats where the texture's size is not known and the material is the same."""

    def test_a_seam_between_twice_and_once_the_density_is_found(self):
        game = quad(0, 0, 400, 400)
        made = quad(400, 0, 800, 400)
        s = scene_of([('game', False, game, 5, mapped(game, 100, 100), None),
                      ('made', True, made, 5, mapped(made, 50, 50), None)])
        got, numbers = tc.t2_density(s, [1])
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].extra['ratio'], 2.0, places=2)
        self.assertEqual(got[0].extra['unit'], 'repeats')

    def test_two_materials_of_unknown_size_are_counted_not_compared(self):
        game = quad(0, 0, 400, 400)
        made = quad(400, 0, 800, 400)
        s = scene_of([('game', False, game, 5, mapped(game, 100, 100), None),
                      ('made', True, made, 6, mapped(made, 50, 50), None)])
        got, numbers = tc.t2_density(s, [1])
        self.assertEqual(got, [])
        self.assertEqual(numbers['sizeNotKnown'], 1)


class Bands(unittest.TestCase):
    def test_a_triangle_over_a_band_line_is_found(self):
        made = quad(0, 0, 100, 100)
        uv = mapped(made, 100, 100)
        uv[..., 1] = 0.4 + 0.2 * uv[..., 1]          # v from 0.4 to 0.6: over the line at 0.5
        s = scene_of([('made', True, made, 5, uv, None)])
        got, _ = tc.t3_bands(s, [0], {'5': {'bands': [{'v': [0, 0.5]}, {'v': [0.5, 1]}]}})
        self.assertEqual(len(got), 1)
        uv[..., 1] = 1.55 + 0.4 * (uv[..., 1] - 0.4) / 0.2 / 2     # 1.55 to 1.75: inside the second, a repeat up
        got, _ = tc.t3_bands(scene_of([('made', True, made, 5, uv, None)]), [0], {'5': [[0, 0.5], [0.5, 1]]})
        self.assertEqual(got, [])


    def test_the_catalogue_says_which_way_its_bands_lie(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'bands.json'
            path.write_text(json.dumps(dict(materials=[
                dict(material='Pkg.Materials.5', kind='bands along v', across='u',
                     bands=[dict(at=[0, 0.5]), dict(at=[0.5, 1.0])]),
                dict(material='Pkg.Materials.6', kind='tiles', across=None, bands=[])])), encoding='utf-8')
            cat = tc.catalogue(path)
        self.assertEqual(cat, {'5': dict(across='u', bands=[(0.0, 0.5), (0.5, 1.0)])})
        made = quad(0, 0, 100, 100)
        uv = mapped(made, 100, 100)
        uv[..., 0] = 0.4 + 0.2 * uv[..., 0]          # u from 0.4 to 0.6: over the line at 0.5 the bands lie across
        self.assertEqual(len(tc.t3_bands(scene_of([('made', True, made, 5, uv, None)]), [0], cat)[0]), 1)
        uv[..., 0] = 0.1
        self.assertEqual(tc.t3_bands(scene_of([('made', True, made, 5, uv, None)]), [0], cat)[0], [])
        self.assertEqual(tc.catalogue(Path('no such catalogue.json')), {})


class RunsOn(unittest.TestCase):
    """T4: the texture at corners two made faces share."""

    def scene(self, du):
        a, b = quad(0, 0, 100, 40), quad(100, 0, 200, 40)
        return scene_of([('a', True, a, 5, mapped(a, 100, 100), None),
                         ('b', True, b, 5, mapped(b, 100, 100, du=du), None)])

    def test_a_quarter_repeat_jump_is_found_in_units(self):
        got, numbers = tc.t4_runs_on(self.scene(0.25), [0, 1])
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0].extra['repeats'], 0.25, places=6)
        self.assertAlmostEqual(got[0].size, 25.0, places=4)
        self.assertEqual(got[0].extra['corners'], 2)

    def test_a_whole_repeat_runs_on(self):
        self.assertEqual(tc.t4_runs_on(self.scene(1.0), [0, 1])[0], [])
        self.assertEqual(tc.t4_runs_on(self.scene(0.0), [0, 1])[0], [])

    def test_a_crease_is_not_a_jump(self):
        a = quad(0, 0, 100, 100)
        b = np.array([[(100, 0, 0), (100, 0, 100), (100, 100, 100)], [(100, 0, 0), (100, 100, 100), (100, 100, 0)]],
                     float)
        s = scene_of([('a', True, a, 5, mapped(a, 100, 100), None),
                      ('b', True, b, 5, np.stack([b[..., 2] / 100 + 0.3, b[..., 1] / 100], -1), None)])
        self.assertEqual(tc.t4_runs_on(s, [0, 1])[0], [])


class Repetition(unittest.TestCase):
    """T5: a face more than eight repeats long with nothing near it."""

    def test_a_long_bare_strip_is_found_and_a_thing_beside_it_breaks_it(self):
        strip = quad(0, 0, 1200, 100)
        bare = scene_of([('strip', True, strip, 5, mapped(strip, 100, 100), None)])
        got, _ = tc.t5_repetition(bare, [0])
        self.assertEqual(len(got), 1)
        self.assertGreater(got[0].size, 10)
        rib = geometry.box_triangles((580, -20, 0), (620, 120, 30))
        broken = scene_of([('strip', True, strip, 5, mapped(strip, 100, 100), None),
                           ('rib', False, rib, 9, np.zeros((len(rib), 3, 2)), None)])
        self.assertEqual(tc.t5_repetition(broken, [0])[0], [])


class Charts(unittest.TestCase):
    """L1: lightmap charts drawn into their rectangle."""

    def test_raster_takes_every_texel_a_triangle_touches(self):
        ti, tex = tc.raster(np.array([[(0, 0), (4, 0), (0, 4)]], float), 8, 8)
        self.assertEqual(len(tex), 10)

    def piece(self, offset):
        a, b = quad(0, 0, 100, 100), quad(200, 0, 300, 100)
        light = np.concatenate([mapped(a, 10, 10), mapped(b - [200, 0, 0], 10, 10, du=offset)])
        return scene_of([('made', True, np.concatenate([a, b]), 5, mapped(np.concatenate([a, b]), 100, 100),
                          light)])

    def test_charts_over_one_another_must_be_none(self):
        got, numbers = tc.l1_charts(self.piece(5.0), [0], None)
        self.assertEqual([f.list for f in got], [check.MUST])
        self.assertEqual(numbers['pieces'][0]['charts'], 2)

    def test_charts_too_close_are_judged_and_far_enough_pass(self):
        got, _ = tc.l1_charts(self.piece(11.0), [0], None)
        self.assertEqual([f.list for f in got], [check.JUDGE])
        self.assertEqual(tc.l1_charts(self.piece(12.0), [0], None)[0], [])


class Texels(unittest.TestCase):
    """L2: texels a unit against the game's pieces."""

    def test_a_piece_lit_five_times_finer_is_found(self):
        game, made = quad(0, 0, 400, 400), quad(500, 0, 900, 400)
        s = scene_of([('game', False, game, 5, mapped(game, 100, 100), mapped(game, 10, 10)),
                      ('made', True, made, 5, mapped(made, 100, 100), mapped(made - [500, 0, 0], 2, 2))])
        got, numbers = tc.l2_texels(s, [1], None)
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(numbers['pieces'][0]['texelsAUnit'], 0.5, places=6)
        self.assertAlmostEqual(numbers['game']['p50'], 0.1, places=6)


class Unbaked(unittest.TestCase):
    """The L checks on a build whose lighting was not baked, and a check that can't find its input."""

    def test_a_quick_build_of_a_map_says_so_in_its_manifest(self):
        import json
        import tempfile
        import types
        with tempfile.TemporaryDirectory() as folder:
            cooked = Path(folder) / 'Variant' / 'CookedPCConsole'
            cooked.mkdir(parents=True)
            upk = cooked / 'Variant.upk'
            upk.write_bytes(b'')
            target = types.SimpleNamespace(source=dict(built=str(upk)))
            self.assertTrue(tc.baked(target))               # (no manifest: a map is taken as baked)
            for quick in (True, False):
                (cooked.parent / 'manifest.json').write_text(json.dumps(dict(quick=quick)), encoding='utf-8')
                self.assertEqual(tc.baked(target), not quick)

    def test_a_check_that_cannot_find_its_input_is_skipped_with_a_line_and_the_rest_run(self):
        import types
        from unittest import mock
        made = quad(0, 0, 100, 100)
        scene = scene_of([('made', True, made, 5, mapped(made, 100, 100), mapped(made, 10, 10))])
        target = types.SimpleNamespace(scene=scene, own=[0], p=None, notes=[], source=None)

        def missing(*_):
            raise FileNotFoundError('<cache>/Variant_Lighting.tfc')
        found = check.Finding('L1', check.JUDGE, 'a chart')
        with mock.patch.object(tc, 'l3_seams', missing), mock.patch.object(tc, 'l1_charts', lambda *a: ([found], {})):
            got, numbers = tc.run(target, None, [], dict(baked=True), lambda c: c in ('L1', 'L3', 'T4'))
        self.assertEqual(got, [found])
        self.assertIn('T4', numbers)
        self.assertIn('not found', numbers['L3']['skipped'])
        self.assertTrue(any(n.startswith('L3 skipped') for n in target.notes), target.notes)
        # an unbaked build skips L1 to L3 with a line too
        target.notes = []
        _, numbers = tc.run(target, None, [], dict(baked=False), lambda c: c in ('L1', 'L3'))
        self.assertEqual(set(numbers['L1']), {'skipped'})
        self.assertEqual(len(target.notes), 1)


if __name__ == '__main__':
    unittest.main()
