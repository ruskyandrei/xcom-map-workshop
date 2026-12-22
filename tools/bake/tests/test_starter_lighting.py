"""Lighting of generated starters, including the moving light volume written with the relight."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import numpy as np

TOOLS = Path(__file__).resolve().parents[2]
for area in ('lab', 'bake', 'viewer', 'upk'):
    sys.path.insert(0, str(TOOLS / area))

import blank_source  # noqa: E402
import bounce  # noqa: E402
import labpaths  # noqa: E402
import lighting_records  # noqa: E402
import native_copy  # noqa: E402
import relight  # noqa: E402
import shadows  # noqa: E402
import shell  # noqa: E402
import starter_landing  # noqa: E402
import starter_lighting as starter  # noqa: E402

BLANK, NO_BLANK = labpaths.install_map('CB2_MP_Blank')
BAR, NO_BAR = labpaths.install_map('URB_Bar')


class QuickGround(unittest.TestCase):
    def setUp(self):
        self.uv = np.array([[.04, .96], [.46, .96], [.46, .54], [.04, .54]])
        self.images = {k: np.full((64, 128, 3), .9) for k in (1, 2, 3)}
        self.images[2][45, 20] = 0
        self.left, self.right = (1/128, 1/64), (65/128, 1/64)

    def reader(self, bias, other=2):
        return dict(coordinateScale=(62/128, 62/64), coordinateBias=bias,
                    slots=[dict(index=k, scale=(1, 1, 1)) for k in (1, other, 0)])

    def rect(self, p, k, x0, y0, x1, y1):
        return self.images[k][y0:y1, x0:x1]

    def plan(self, records):
        with mock.patch.object(starter.lightmap_textures, 'top_mip_raw', return_value=(None, 128, 64)), \
                mock.patch.object(starter.lightmap_textures, 'top_mip_rect', side_effect=self.rect) as read:
            result = starter.quick_biases(None, records, self.uv)
        return result, read.call_count

    def test_match_both_atlases_and_measure_each_rectangle_once(self):
        left = self.reader(self.left)
        result, calls = self.plan({4: left, 5: self.reader(self.right), 6: left})
        self.assertEqual(result, {4: self.right, 5: self.right, 6: self.right})
        self.assertEqual(calls, 4)
        self.assertEqual(left['coordinateBias'], self.left)

    def test_choose_the_clear_top_that_preserves_thin_side_lighting(self):
        self.images = {k: np.pad(v, ((0, 0), (0, 64), (0, 0)), constant_values=.9)
                       for k, v in self.images.items()}
        self.images[2][40:60, 32:34] = .02
        self.images[2][40:60, 160:162] = .02
        biases = [(x/192, 1/64) for x in (1, 65, 129)]
        readers = {i: dict(self.reader(b), coordinateScale=(62/192, 62/64)) for i, b in enumerate(biases)}
        with mock.patch.object(starter.lightmap_textures, 'top_mip_raw', return_value=(None, 192, 64)), \
                mock.patch.object(starter.lightmap_textures, 'top_mip_rect', side_effect=self.rect):
            self.assertEqual(starter.quick_biases(None, readers, self.uv)[0], biases[2])

    def test_mismatched_or_unreadable_lighting_keeps_the_stock_chart(self):
        left, right = self.reader(self.left), self.reader(self.right)
        for donor in (self.reader(self.right, 3), dict(right, coordinateScale=(.1, .1)),
                      dict(right, coordinateBias=(1., 1.)), dict(right, coordinateBias=(66/128, 1/64)),
                      dict(right, coordinateBias=(65.25/128, 1/64)),
                      dict(right, slots=right['slots'][:2] + [dict(index=-1)])):
            self.assertNotIn(4, self.plan({4: left, 5: donor})[0])
        self.images[1][:, 64:] = .8
        self.assertNotIn(4, self.plan({4: left, 5: right})[0])
        self.images[1][:, 64:] = .9
        self.images[1][45, 85] = 0
        self.assertFalse(self.plan({4: left, 5: right})[0])
        with mock.patch.object(starter.lightmap_textures, 'top_mip_raw', side_effect=OSError):
            self.assertFalse(starter.quick_biases(None, {4: left}, self.uv))

    def test_a_different_lighting_gradient_is_not_a_removed_obstacle(self):
        self.images[2][45, 20] = .7
        result, _ = self.plan({4: self.reader(self.left), 5: self.reader(self.right)})
        self.assertEqual(result, {5: self.right})

    @unittest.skipUnless(BLANK and BLANK.exists() and BAR and BAR.exists(), NO_BLANK or NO_BAR)
    def test_quick_readback_on_partial_planes_retains_the_world_and_lightmap_slots(self):
        import gen_mesh
        import new_map
        import starter_draw
        import world_grid
        recipe = dict(version=2, game='lwr', ground='flat', mission='Abduction', grid=[26, 34, 8],
                      inputs={'CB2_MP_Blank': 'a'*64, 'URB_Bar': 'b'*64})
        doc = dict(blankBase=recipe, source=new_map._source(new_map.source_name(recipe), 'c'*64))
        blocks = [dict(block=k, actor=None) for k in starter_draw.surface._blocks(*recipe['grid'])]
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / 'Flat.upk', Path(d) / 'out' / 'Inset.upk'
            report = shell.equip(BLANK, d, grid=recipe['grid'][:2], levels=recipe['grid'][2])
            blank_source._trim(Path(report['shelled']), src)
            before = lighting_records.Package(src)
            records = dict(starter.planes(before))
            layout = dict(blocks=blocks, skipped=[])
            result = starter_draw.write(src, dst, doc, layout, quick=True)
            after = lighting_records.Package(dst)
            self.assertEqual(world_grid.container_of(before)[1], world_grid.container_of(after)[1])
            self.assertEqual(result['blocks'], len(blocks))
            self.assertTrue(any('quickBias' in row for row in result['placements']))
            mesh = gen_mesh.read(after, after.by_name['XComStarterGeo.Starter_Grass'])
            uv = np.array([v[2][1] for v in mesh['lods'][0]['vertices'][4:8]])
            for row in result['placements']:
                ci = after.by_name[row['component']]
                old = records[ci]
                lm = starter.lightmap_fields.component_fields(after, ci)['lods'][0]['lightmap']
                self.assertEqual(lm['coordinateScale'], old['coordinateScale'])
                self.assertEqual(lm['coordinateBias'], row.get('quickBias', old['coordinateBias']))
                indices = [s['index'] for s in lm['slots'][:2]]
                _, variation, shadow, _ = starter._grass_samples(after, indices, lm['coordinateScale'], lm['coordinateBias'], uv)
                self.assertFalse(shadow)
                self.assertLessEqual(variation, 3.01 / 255)
                for previous, current in zip(old['slots'], lm['slots']):
                    self.assertEqual((previous['index'], previous['scale']), (current['index'], current['scale']))
            with mock.patch.object(starter, 'quick_biases', return_value={}):
                missing = dst.with_name('Skipped.upk')
                self.assertIsNone(starter_draw.write(src, missing, doc, layout, quick=True))
                self.assertFalse(missing.exists())


class StarterLighting(unittest.TestCase):
    @unittest.skipUnless(BLANK, NO_BLANK)
    def test_stock_chart_only_changes_top_uv1_and_rejects_a_second_inset(self):
        import gen_mesh
        import starter_draw
        p = lighting_records.Package(BLANK)
        original = gen_mesh.read(p, p.by_name[starter.PLANE])
        mesh = starter_draw.stock_geometry(original)
        old, new = original['lods'][0], mesh['lods'][0]
        self.assertEqual(dict(new, vertices=old['vertices']), old)
        dense = starter_draw.geometry(original, 0, (0, 0))['lods'][0]['vertices']
        for i, (v, other) in enumerate(zip(old['vertices'], new['vertices'])):
            if 4 <= i <= 7:
                self.assertEqual(other[:2], v[:2])
                self.assertEqual(other[2][0], v[2][0])
                self.assertEqual(other[2][1], dense[i][2][1])
                self.assertNotEqual(other, v)
            else:
                self.assertEqual(other, v)
        with self.assertRaises(ValueError):
            starter_draw.stock_geometry(mesh)

    def test_grass_chart_extends_its_own_edge_into_the_sampled_gutter_only(self):
        images = {k: np.arange(64).reshape(8, 8, 1) for k in ('nac', 'dmc')}
        starter.pad_top(images, np.array([[1.2, 5.7], [4.8, 5.7], [4.8, 2.2], [1.2, 2.2]]))
        for img in images.values():
            self.assertEqual(img[2, 1, 0], 3 * 8 + 2)
            self.assertEqual(img[6, 5, 0], 5 * 8 + 4)
            self.assertEqual(img[6, 6, 0], 6 * 8 + 6)
            self.assertEqual(img[4, 3, 0], 4 * 8 + 3)

    def test_the_new_map_switch_never_reaches_stock_edits_or_preview_bakes(self):
        with tempfile.TemporaryDirectory() as d:
            for new, preview, enabled in ((False, None, False), (True, None, True),
                                          (True, ['100', '90', '50', '1'], False)):
                st = native_copy.BuildState('a.upk', d, 'Test', [], bake=True, new_map=new, preview_environment=preview)
                st.sections, st.hidden = [], []
                cmd = native_copy.relight_command(st, Path(d) / 'a.upk', Path(d), 'Test', 'Test_Lighting', 600.,
                                                  None, None, None, None)
                args = relight.arguments().parse_args([str(x) for x in cmd[4:]])
                self.assertIs(args.new_map, enabled)
                self.assertEqual(args.preview_environment, [100, 90, 50, 1] if preview else None)

    def test_fitted_spheres_cover_corners_edges_and_upper_storeys_on_rectangular_grids(self):
        from scipy.spatial import cKDTree
        for dims in ((72, 72, 14), (5, 8, 1), (256, 7, 5), (9, 255, 36), (256, 256, 36)):
            grid = dict(ox=-2112, oy=-1344, oz=0., nx=dims[0], ny=dims[1], nz=dims[2])
            bounds, samples = starter.sample_grid(grid, 594)
            self.assertEqual(len(samples), 594)
            self.assertTrue(np.all((bounds[:3] < samples[:, :3]) & (samples[:, :3] < bounds[3:])))
            axes = [np.linspace(bounds[k], bounds[k+3], min(n, 72) + 1) for k, n in enumerate(dims)]
            points = np.stack(np.meshgrid(*axes), -1).reshape(-1, 3)
            distances, indices = cKDTree(samples[:, :3]).query(points, k=4)
            self.assertTrue(np.all(np.any(distances < samples[indices, 3], axis=1)), dims)

    def test_sky_tracks_the_sun_and_moon_and_an_explicit_sky_is_preserved(self):
        def sky(rgb, brightness, sun, strength):
            colour, power = np.array(rgb) / 255, (np.array(sun) / 255) ** 2.2 * strength
            return starter.sky_environment(colour, brightness, power)

        np.testing.assert_allclose(sky([89, 107, 160], .75, [66, 69, 136], 1.1), [64, 69, 97, 1])
        np.testing.assert_allclose(sky([125, 129, 108], .5, [255, 250, 180], 1.), [187, 185, 214, 1])
        self.assertEqual(sky([125, 129, 108], 0., [255, 250, 180], 1.)[-1], 0)
        self.assertIsNone(starter.environment(None, dict(EnvironmentColor=[1, 2, 3])))

    def test_sky_is_occluded_under_a_roof_and_bounce_retains_the_floor_colour(self):
        roof = np.array([[[-500, -500, 120], [500, -500, 120], [500, 500, 120]],
                         [[-500, -500, 120], [500, 500, 120], [-500, 500, 120]]], np.float32)
        triangles = np.concatenate([roof, roof + np.array([2000., 0., -120.], np.float32)])
        light = dict(kind='directional', toLight=[0., 0., 1.], brightness=1., color=[1., 1., 1.],
                     component='sun', lightSourceAngle=1.)
        world = SimpleNamespace(occluder=shadows.Occluder(triangles), triangles=triangles, lights=[light],
                                environment=bounce.environment_radiance([187, 185, 214]),
                                albedo_per_triangle=np.tile([.5, .15, .01], (4, 1)))
        low, sky, fill = starter.probe_colours(world, np.array([[0., 0., 96.], [2000., 0., 96.]]))
        self.assertTrue(np.all(sky[0] < .01))
        self.assertTrue(np.all(sky[1] > .4))
        self.assertGreater(low[1, 0], low[1, 2] * 10)
        self.assertTrue(np.all(fill[0] < fill[1]))
        self.assertEqual(starter.rgbe([0., 0., 0.]), (0, 0, 0, 0))
        self.assertEqual(starter.rgbe([.5, .25, .125]), (31, 63, 127, 128))

    @unittest.skipUnless(BLANK and BAR, NO_BLANK or NO_BAR)
    def test_a_real_enlarged_starter_relit_and_read_back(self):
        with tempfile.TemporaryDirectory() as d:
            src, target = Path(d) / 'Flat.upk', Path(d) / 'Starter.upk'
            report = shell.equip(BLANK, d, grid=(72, 72), levels=14)
            blank_source._trim(Path(report['shelled']), src)
            starter_landing.equip(src, target, Path(BAR).parent)
            original = lighting_records.Package(target)
            level = original.by_name['TheWorld.PersistentLevel']
            before = lighting_records.light_volume(original, level)
            self.assertLess(before['bounds'][4], 4400)
            out = Path(d) / 'lit'
            args = ['relight.py', str(target), str(out), 'Fixture', '--new-map', '--sun-turned',
                    '--cache', 'Lighting_42', '--jobs', '1']
            with mock.patch.object(sys, 'argv', args), contextlib.redirect_stdout(io.StringIO()):
                relight.main()
            package = lighting_records.Package(out / 'Fixture.upk')
            after = lighting_records.light_volume(package, level)
            self.assertEqual(len(after['samples']), len(before['samples']))
            np.testing.assert_allclose(after['bounds'], [-2112, -1344, 0, 4800, 5568, 896], atol=.001)
            for x, y in ((18, 60), (12, 65), (63, 6)):
                point = np.array([-2112 + x*96 + 48, -1344 + y*96 + 48, 96])
                self.assertTrue(any(np.linalg.norm(point - s[:3]) < s[3] and any(s[12:15]) and any(s[16:19])
                                    for s in after['samples']))
            self.assertIsNone(starter.volume_edit(package, None))
            self.assertEqual(before, lighting_records.light_volume(lighting_records.Package(target), level))
