"""Opt-in New map rain, its volume and the donor's shadow data."""
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402
import native_rain  # noqa: E402


class Rain(unittest.TestCase):
    def test_volume_follows_the_actual_grid_and_reaches_below_it(self):
        grid = dict(tx=-102.25, ty=48.5, tz=-33.75, nx=20, ny=27, nz=10)
        low, size = native_rain.bounds(grid)
        self.assertEqual(low, (-1254.25, -1103.5, -1313.75))
        self.assertEqual(size, (4224, 4896, 3072))

    def test_reference_light_loses_shadow_depths_and_projection_and_keeps_its_header(self):
        # Two depths, a net index and a component owner, then the projection and an unrelated property.
        prefix = struct.pack('<iHH', 2, 1400, 2200)
        header = struct.pack('<ii', 154, -7)
        names = ['None', 'DominantLightShadowInfo', 'StructProperty', 'ShadowInfo',
                 'Brightness', 'FloatProperty', 'BoolProperty', *native_rain.SHADOWS, 'Other']
        props = struct.pack('<8i', 1, 0, 2, 0, 8, 0, 3, 0) + bytes(8)
        props += struct.pack('<6if', names.index('Other'), 0, 5, 0, 4, 0, 3.5) + bytes(8)
        data = prefix + header + props
        source = SimpleNamespace(names=names, data=data, cls=lambda _: 'DominantDirectionalLightComponent',
                                 exports=[dict(off=0, size=len(data), flags=0)])
        grower = SimpleNamespace(name=names.index, export_data=lambda _: data, relocate=mock.Mock())
        walker = native_rain.native_copy.Walker(source)
        native_rain.unlit(grower, walker, source, 1, 9)
        idx, result = grower.relocate.call_args.args
        self.assertEqual(idx, 9)
        self.assertEqual(result[:12], bytes(4) + header)
        values = {k: result[i:i+n] for k, _, _, i, n in walker.walk(result, 12, len(result))}
        self.assertEqual(values, {'Other[0]': struct.pack('<f', 3.5), 'Brightness[0]': bytes(4),
                                  'CastShadows[0]': bytes(1), 'CastStaticShadows[0]': bytes(1),
                                  'CastDynamicShadows[0]': bytes(1)})

    def test_absent_rain_is_a_noop_and_non_new_maps_are_refused(self):
        for doc in ({}, {'blankBase': {'version': 1}}):
            self.assertIsNone(build.Build.add_rain(SimpleNamespace(doc=doc), None))
        with self.assertRaisesRegex(build.BuildError, 'New map'):
            build.Build.add_rain(SimpleNamespace(doc=dict(rain=True)), None)

    def test_only_verified_weather_replaces_the_staged_map(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            cooked = work / 'package' / 'CookedPCConsole'
            cooked.mkdir(parents=True)
            staged = cooked / 'Variant.upk'
            staged.write_bytes(b'lit')
            stream = cooked / 'Intro.upk'
            stream.write_bytes(b'companion')
            job = SimpleNamespace(work=work, variant=staged.stem, stage=mock.Mock(), install_cooked=work / 'game',
                                  doc=dict(blankBase={'version': 1}, rain=True))

            def write(source, target, game):
                self.assertEqual((source, game), (staged, job.install_cooked))
                self.assertNotEqual(source, target)
                target.write_bytes(b'with weather')
                if fail:
                    raise ValueError('incorrect rain volume')
                return dict(donor=native_rain.DONOR)

            with mock.patch.object(native_rain, 'apply', write):
                fail = True
                with self.assertRaisesRegex(build.BuildError, 'incorrect rain volume'):
                    build.Build.add_rain(job, cooked)
                job.stage.assert_not_called()
                self.assertEqual(staged.read_bytes(), b'lit')
                fail = False
                report = build.Build.add_rain(job, cooked)
                self.assertEqual(report, dict(donor=native_rain.DONOR))
                job.stage.assert_called_once_with('rain', **report)
                self.assertEqual(staged.read_bytes(), b'with weather')
                self.assertEqual(stream.read_bytes(), b'companion')
        self.assertIn(Path(native_rain.__file__), build.tool_modules())
