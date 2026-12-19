"""The Build's steps for game materials named on made pieces' zones (build_materials.py): the sources chosen into the
native edit's rows (a material none is had for taken off its slots, a twin none is had for left out), the manifest's
table, the log's line; and a build stale when a named material's map changed (asset_pins.material_changes)."""
import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402,F401  (the import path: tools/bake, tools/viewer)
import build_materials  # noqa: E402
import asset_pins  # noqa: E402
import material_source  # noqa: E402
import transplant  # noqa: E402

BRICK, GRASS, TWIN = 'Brick.Materials.Brick_Brown', 'GroundCemetery.Materials.Grass_GreenYellow', 'Brick.Materials.Brick_Brown_Destroyed'


def natives():
    return [dict(actor='W', materialSlots=[dict(slot=0, material=dict(path=BRICK), destroyed=dict(path=TWIN)),
                                           dict(slot=1, material=dict(path=GRASS), destroyed=None)]),
            dict(actor='P')]


def source(how, package=None, **more):
    return dict(path=None, how=how, package=package, file='f' if package else None, sha256='e' * 64 if package else None,
                cls='MaterialInstanceConstant', bytes=10 if how == 'holder' else 0, objects=2 if how == 'holder' else 0, **more)


class ChooseTests(unittest.TestCase):
    def choose(self, sources, rows=None):
        rows = rows or natives()
        with mock.patch.object(transplant.schema_module, 'build', lambda cooked: {}), \
                mock.patch.object(transplant.schema_module, 'Schema', lambda s: None), \
                mock.patch.object(transplant, 'Destination', lambda base: 'dest'), \
                mock.patch.object(material_source, 'always_loaded', lambda game: {}), \
                mock.patch.object(material_source, 'choose_named', lambda dest, wanted, table, opener, startup=None:
                                  {p: dict(sources[p], path=p) for p in wanted + [TWIN] if p in sources}):
            return rows, build_materials.choose(rows, dict(twins={BRICK: TWIN}), 'base.upk', 'cooked', 'game')

    def test_sources_go_into_the_rows(self):
        rows, out = self.choose({BRICK: source('holder', 'CB2'), TWIN: source('pinned', 'CB2'), GRASS: source('here', 'URB_Bar')})
        a, b = rows[0]['materialSlots']
        self.assertEqual(a['material']['source'], dict(how='holder', package='CB2', sha256='e' * 64, cls='MaterialInstanceConstant'))
        self.assertEqual(a['destroyed']['source']['how'], 'pinned')
        self.assertEqual(b['material']['source']['how'], 'here')
        self.assertTrue(out['bring'])
        self.assertEqual(out['left'], [])

    def test_a_material_none_is_had_for_is_taken_off_and_a_twin_left_out(self):
        gone = dict(source('unavailable'), code='no-holder', words='no map of the install holds it')
        rows, out = self.choose({BRICK: source('holder', 'CB2'), TWIN: gone, GRASS: gone})
        (a,) = rows[0]['materialSlots']
        self.assertEqual((a['slot'], a['destroyed']), (0, None))
        self.assertEqual({(r['path'], r.get('twinOf')) for r in out['left']}, {(GRASS, None), (TWIN, BRICK)})
        rows, out = self.choose({BRICK: gone, TWIN: gone, GRASS: gone})
        self.assertNotIn('materialSlots', rows[0])
        self.assertFalse(out['bring'])

    def test_the_maps_own_bring_nothing(self):
        rows, out = self.choose({BRICK: source('here', 'URB_Bar'), TWIN: source('here', 'URB_Bar'), GRASS: source('startup', 'Startup')})
        self.assertTrue(out['bring'])           # (an always-loaded one is imported by the staging step)
        rows, out = self.choose({BRICK: source('here', 'URB_Bar'), TWIN: source('here', 'URB_Bar'), GRASS: source('here', 'URB_Bar')})
        self.assertFalse(out['bring'])

    def test_no_rows_choose_nothing(self):
        self.assertEqual(build_materials.choose([dict(actor='P')], None, 'b', 'c', 'g'), dict(sources={}, left=[], bring=False))


class TableTests(unittest.TestCase):
    def test_the_manifests_table(self):
        chosen = dict(sources={BRICK: dict(source('holder', 'CB2'), path=BRICK), TWIN: dict(source('pinned', 'CB2'), path=TWIN),
                               GRASS: dict(source('unavailable'), code='x', words='y')},
                      left=[dict(path=GRASS, code='x', words='y')])
        brought = dict(rows=[dict(package='CB2', sha256='e' * 64, paths=[BRICK, TWIN], objectsBrought=5, objectsReused=1,
                                  bytes=900, brought=[], already=[])], imported=[], here=[])
        report = dict(namedMaterials=[dict(actor='W', zone='A.surface', material=BRICK, status='named', destroyed=TWIN),
                                      dict(actor='V', zone='trim', material=BRICK, status='named', destroyed=TWIN),
                                      dict(actor='W', zone='B.surface', material='X.Y.Z', status='refused')])
        t = build_materials.table(dict(indexed=True, stale=False, twins={BRICK: TWIN}), chosen, brought, report)
        self.assertEqual([(m['path'], m['how'], len(m['zones']), m.get('twinOf')) for m in t['materials']],
                         [(BRICK, 'holder', 2, None), (TWIN, 'pinned', 0, BRICK)])
        self.assertEqual((t['objects'], t['bytes'], t['leftOff'][0]['path']), (5, 900, GRASS))
        self.assertIn('brought from 1 map: 5 objects', build_materials.line(t))
        self.assertIsNone(build_materials.line(None))
        self.assertNotIn('pictured', t)
        # (a material from pictures named: listed by its id with its zones, never as a game path)
        report['namedMaterials'] += [dict(actor='W', zone='A.band', material=dict(asset='dado', revision=2), status='named',
                                          destroyed=None),
                                     dict(actor='V', zone='A.surface', material=dict(asset='dado', revision=2), status='named',
                                          destroyed=None)]
        t = build_materials.table(dict(indexed=True, stale=False, twins={BRICK: TWIN}), chosen, brought, report)
        self.assertEqual(t['pictured'], [dict(asset='dado', revision=2, zones=[dict(actor='W', zone='A.band'),
                                                                               dict(actor='V', zone='A.surface')])])
        self.assertEqual(len(t['materials']), 2)


class WeightTests(unittest.TestCase):
    MANIFEST = dict(namedMaterials=dict(materials=[dict(path=BRICK, how='holder', package='CB2', objects=5, bytes=900,
                                                        zones=[dict(actor='W', zone='A.surface')]),
                                                   dict(path=TWIN, how='pinned', package='CB2', objects=0, bytes=0, zones=[],
                                                        twinOf=BRICK),
                                                   dict(path=GRASS, how='here', package='URB_Bar', zones=[dict(actor='W', zone='trim')])],
                                        maps=[dict(package='CB2')], objects=5, bytes=900, leftOff=[dict(path='X.Y.Z', words='gone')]))

    def test_the_build_windows_line_and_the_size_checks_part(self):
        import builds
        self.assertEqual(builds.named_weight_of(self.MANIFEST)['namedMaterials'],
                         dict(materials=3, own=1, maps=1, objects=5, bytes=900, leftOff=1))
        self.assertEqual(builds.named_weight_of({}), {})
        sys.path.insert(0, str(HERE.parents[1] / 'mapmaking'))
        import weight_checks
        part = weight_checks.named_part(self.MANIFEST, 9000)
        self.assertEqual((len(part['materials']), part['objects'], part['share']), (3, 5, 0.1))
        lines = weight_checks.named_lines(part)
        self.assertIn('Game materials named on made pieces: 3, bringing 5 object(s)', lines[0])
        self.assertIn("the map's own", lines[3])
        self.assertIn('the destroyed twin of %s' % BRICK, lines[2])
        self.assertIn('left off: X.Y.Z', lines[-1])
        self.assertIsNone(weight_checks.named_part({}, 9000))


class StaleTests(unittest.TestCase):
    def test_a_named_materials_map_that_changed_makes_the_build_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'CB2.upk'
            f.write_bytes(b'one')
            sha = hashlib.sha256(b'one').hexdigest()
            manifest = dict(namedMaterials=dict(materials=[dict(path=BRICK, how='holder', package='CB2', file=str(f), sha256=sha),
                                                           dict(path=GRASS, how='here', package='URB_Bar')]))
            self.assertEqual(asset_pins.build_changes(manifest, None), [])
            f.write_bytes(b'two!')
            (found,) = asset_pins.build_changes(copy.deepcopy(manifest), None)
            self.assertEqual((found['kind'], found['id']), ('material', BRICK))
            self.assertIn('changed since the build', found['words'])
            self.assertIn('game materials from maps that changed', asset_pins.stale_words([found]))
            f.unlink()
            (found,) = asset_pins.build_changes(manifest, None)
            self.assertIn('is gone', found['words'])

    def test_a_packages_manifest_names_the_install_by_its_placeholder(self):
        # (the manifest on disk is scrubbed, folder_scrub: a holder's file is <install>\...; read in the install the
        # game setting names, and not judged where none is set)
        import settings
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / 'Game'
            cooked = game / 'XEW' / 'XComGame' / 'CookedPCConsole'
            cooked.mkdir(parents=True)
            (cooked / 'CB2.upk').write_bytes(b'one')
            manifest = dict(namedMaterials=dict(materials=[dict(
                path=BRICK, how='holder', package='CB2', file='<install>\\XEW\\XComGame\\CookedPCConsole\\CB2.upk',
                sha256=hashlib.sha256(b'one').hexdigest())]))
            with mock.patch.object(settings, 'resolve_game', return_value=(game, 'found')):
                self.assertEqual(asset_pins.build_changes(manifest, None, str(game)), [])
                (cooked / 'CB2.upk').write_bytes(b'two!')
                (found,) = asset_pins.build_changes(manifest, None, str(game))
                self.assertIn('changed since the build', found['words'])
            self.assertEqual(asset_pins.material_changes(manifest, None), [])


if __name__ == '__main__':
    unittest.main()
