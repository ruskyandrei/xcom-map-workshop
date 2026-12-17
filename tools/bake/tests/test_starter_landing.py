"""The New map deployment group and the donor references that tie it to the LWR mutator."""
from pathlib import Path
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2]
for area in ('lab', 'bake', 'viewer', 'upk'):
    sys.path.insert(0, str(TOOLS / area))

import labpaths  # noqa: E402
import blank_source  # noqa: E402
import native_copy  # noqa: E402
from package import Package  # noqa: E402
import scene_metadata  # noqa: E402
import shell  # noqa: E402
import spawns  # noqa: E402
import starter_landing  # noqa: E402

BLANK, NO_BLANK = labpaths.install_map('CB2_MP_Blank')
BAR, NO_BAR = labpaths.install_map('URB_Bar')


class Landing(unittest.TestCase):
    def test_every_supported_start_is_on_the_grid_with_distinct_tiles(self):
        for x in (45, 54, 63):
            for y in (45, 54, 63):
                grid = dict(ox=-2112, oy=-1344, oz=-.00003, nx=x, ny=y)
                zone = starter_landing.starting_zone(grid)
                self.assertEqual(zone['location'][2], 64)
                layout = spawns.place(zone)
                squad = [tuple(p) for p, _ in layout['soldiers']]
                self.assertEqual(len(set(squad)), 6)
                for a, b, z in squad:
                    self.assertTrue(0 < a - grid['ox'] < 96 * x)
                    self.assertTrue(0 < b - grid['oy'] < 96 * y)
                    self.assertEqual((a % 96, b % 96, z), (48, 48, 48))

    @unittest.skipUnless(BLANK and BAR, NO_BLANK or NO_BAR)
    def test_one_complete_prefab_reuses_the_existing_soldier_points(self):
        with tempfile.TemporaryDirectory() as folder:
            report = shell.equip(BLANK, folder)
            source = Path(folder) / 'Flat.upk'
            blank_source._trim(Path(report['shelled']), source)
            target = source.with_name('Landing.upk')
            before = Package(source)
            indices = set(shell.soldier_points(before))
            zone = starter_landing.equip(source, target, Path(BAR).parent)
            after = Package(target)
            group, = scene_metadata.landing_metadata(after)
            self.assertEqual(len(group['actors']), 10)
            self.assertEqual(set(shell.soldier_points(after)), indices)
            self.assertEqual({after.by_name[a['path']] for a in group['actors'] if a['role'].startswith('soldier')}, indices)
            self.assertEqual(spawns.own_landings(dict(landings=[group]))[0]['zone'], zone)
            self.assertEqual(len(starter_landing._sky(after)), 3)
            self.assertEqual(native_copy.level_grid(before), native_copy.level_grid(after))
            self.assertFalse(scene_metadata.landing_metadata(Package(source)))
            with self.assertRaisesRegex(ValueError, 'already exists'):
                starter_landing.equip(source, target, Path(BAR).parent)
