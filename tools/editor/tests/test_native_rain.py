"""Opt-in New map rain, its volume, native sounds and lightning."""
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402
import native_rain  # noqa: E402
from package import Package, Reader  # noqa: E402
import settings  # noqa: E402


class Rain(unittest.TestCase):
    def test_volume_follows_the_actual_grid_and_reaches_below_it(self):
        grid = dict(tx=-102.25, ty=48.5, tz=-33.75, nx=20, ny=27, nz=10)
        low, size = native_rain.bounds(grid)
        self.assertEqual(low, (-1254.25, -1103.5, -1313.75))
        self.assertEqual(size, (4224, 4896, 3072))

    def test_reference_light_can_flash_and_loses_baked_shadows_without_losing_its_header(self):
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
        native_rain.flash_light(grower, walker, source, 1, 9)
        idx, result = grower.relocate.call_args.args
        self.assertEqual(idx, 9)
        self.assertEqual(result[:12], bytes(4) + header)
        values = {k: result[i:i+n] for k, _, _, i, n in walker.walk(result, 12, len(result))}
        self.assertGreater(native_rain.FLASH_BASE, 0)
        self.assertLess(native_rain.FLASH_BASE, 1)
        self.assertEqual(values, {'Other[0]': struct.pack('<f', 3.5),
                                  'Brightness[0]': struct.pack('<f', native_rain.FLASH_BASE),
                                  'CastShadows[0]': bytes(1), 'CastStaticShadows[0]': bytes(1),
                                  'CastDynamicShadows[0]': bytes(1)})

    def test_intro_preset_instead_of_silent_custom_rain_and_correct_lightning_colour(self):
        props = dict(StormIntensity='ModerateStorm', LightningColor=[110/255, 130/255, 167/255, 1], LightningIntensity=20.)
        donor = SimpleNamespace(own=lambda _, key: props[key])
        grower = SimpleNamespace(name=['None', 'ModerateStorm'].index)
        with mock.patch.object(native_rain, 'single', return_value=7):
            values = {key: raw for key, _, _, raw in native_rain.storm_settings(grower, donor)}
            self.assertEqual(values, {'StormIntensity': struct.pack('<ii', 1, 0), 'RainOpacity': struct.pack('<f', .3),
                                      'LightningColor': bytes([167, 130, 110, 255]), 'LightningIntensity': struct.pack('<f', 20.)})
            props['StormIntensity'] = 'Custom'
            with self.assertRaisesRegex(ValueError, 'storm preset'):
                native_rain.storm_settings(grower, donor)

    def test_resource_array_keeps_existing_entries_and_never_links_the_same_collection_twice(self):
        p = mock.Mock(spec=Package)
        p.by_name = {'TheWorld': 4, native_rain.shell.LEVEL: 7}
        p.cls.return_value = 'World'
        p.refs.side_effect = lambda raw: Package.refs(p, raw)
        donor = mock.Mock()
        donor.key.return_value = ('ObjectReferencer', native_rain.COLLECTION)
        dest = SimpleNamespace(p=p, g=mock.Mock(), assets={donor.key(): 19})
        header = b'properties'
        prefix = struct.pack('<i', 7) + bytes(120)
        initial = prefix + struct.pack('<ii', 1, 9)
        expected = prefix + struct.pack('<iii', 2, 9, 19)
        p.native.side_effect = [Reader(initial), Reader(expected)]
        dest.g.export_data.return_value = header + initial
        with mock.patch.object(native_rain, 'sound_collection', return_value=25), \
                mock.patch.object(native_rain.transplant, 'bring', return_value=dict(cut=[], brought=[])) as bring:
            self.assertEqual(native_rain.add_sounds(dest, donor), ([9, 19], 0))
            bring.assert_called_once_with(dest.g, dest, donor, [25], assets=True)
            dest.g.relocate.assert_called_once_with(4, header + expected)
            self.assertEqual(native_rain.add_sounds(dest, donor), ([9, 19], 0))
            self.assertEqual(dest.g.relocate.call_count, 1)

    def test_a_weather_collection_without_its_rain_or_thunder_cannot_be_used(self):
        p = mock.Mock()
        p.by_name = {native_rain.COLLECTION: 19}
        p.cls.return_value = 'ObjectReferencer'
        p.refs.return_value = [1, 2, 3, 4]
        with mock.patch.object(native_rain, 'world_refs', return_value=(7, [19])):
            with self.assertRaisesRegex(ValueError, 'weather cue'):
                native_rain.sound_collection(p)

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

    @unittest.skipUnless(os.environ.get('XCOM_PRE_RELEASE_TESTS'), 'installed game packages, run with --pre-release')
    def test_intro_storm_and_wave_payloads_survive_a_real_build_stage_and_compression(self):
        import package_edit
        game, why = settings.game_install(settings.load_settings())
        if not game or settings.game_kind(game) not in ('lwr', 'ew'):
            self.skipTest('requires Enemy Within or Long War Rebalance (%s)' % why)
        cooked = settings.game_cooked(game)
        source = cooked / 'CB2_MP_Blank.upk'
        if not source.is_file() or not (cooked / (native_rain.DONOR + '.upk')).is_file():
            self.skipTest('requires the blank and intro maps')
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            staged = work / 'Variant.upk'
            shutil.copyfile(source, staged)
            job = SimpleNamespace(work=work, variant=staged.stem, stage=mock.Mock(), install_cooked=cooked,
                                  doc=dict(blankBase={'version': 1}, rain=True))
            report = build.Build.add_rain(job, work)
            self.assertEqual(report['storm'], 'ModerateStorm')
            packed = work / 'Packed.upk'
            package_edit.compress_package(str(staged), str(packed))
            before, after = Package(source), Package(packed)
            world = native_rain.single(after, 'WorldInfo')
            self.assertEqual(after.own(world, 'StormIntensity'), 'ModerateStorm')
            self.assertGreater(after.own(world, 'LightningIntensity'), 0)
            collection = native_rain.sound_collection(after)
            self.assertEqual(native_rain.world_refs(after)[1], native_rain.world_refs(before)[1] + [collection])
            self.assertCountEqual(report['sounds'], ('SoundAmbience.' + cue for cue in
                                  ('RainLightCue', 'RainMediumCue', 'RainHeavyCue', 'ThunderClap', 'ThunderRumble')))
