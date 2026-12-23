"""Keep the perimeter out of the startup rebuild, preserving the exact interior reach."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import border_volumes as border  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
import rebuild_fit  # noqa: E402
import shell  # noqa: E402
from package import Package  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')


def tiles(cubes, nz):
    out = set()
    for cube in cubes:
        x0, x1, y0, y1, z0, z1 = rebuild_fit.tiles(cube)
        out.update((x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                   for z in range(max(0, z0), min(nz, z1 + 1)))
    return out


class Cover(unittest.TestCase):
    def test_every_vertical_pattern_including_isolated_levels(self):
        for mask in range(256):
            reach = {(1, 2): mask}
            expected = {(1, 2, z) for z in range(8) if mask & (1 << z)}
            self.assertEqual(tiles(border._cover(reach, reach, 8), 8), expected)

    def test_diagonal_holes_and_overlapping_odd_sized_strips(self):
        nz = 20
        reach = {(x, y): (1 << nz) - 1 for x in range(1, 97) for y in range(1, 50)}
        reach[11, 30] &= ~7
        reach[24, 39] &= ~(7 << 9)
        reach.pop((94, 48))
        cubes = border._cover(reach, reach, nz)
        self.assertLess(len(cubes), 400)
        self.assertEqual(tiles(cubes, nz), {(x, y, z) for (x, y), mask in reach.items()
                                            for z in range(nz) if mask & (1 << z)})

    def test_unchanged_volumes_may_overlap_but_no_hole_is_filled(self):
        reach = {(x, y): 0b110000111 for x in range(11) for y in range(13)}
        needed = {xy: mask & 0b010000001 for xy, mask in reach.items() if sum(xy) % 3}
        actual = tiles(border._cover(reach, needed, 10), 10)
        self.assertTrue({(*xy, z) for xy in needed for z in (0, 7)} <= actual)
        self.assertTrue(actual <= {(*xy, z) for xy in reach for z in (0, 1, 2, 7, 8)})


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Readback(unittest.TestCase):
    def test_preserve_priority_and_script_references_and_clone_when_slots_run_out(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shell.equip(BAR, root, grid=(13, 11), levels=9, ground=False)
            src = root / Path(BAR).name
            p = Package(src)
            grow = package_grow.Grower(str(src))
            top = native_copy.tile_volume(grow, p, (0, 5, 4))['export']
            native_copy.add_to_level(grow, p, [], before_rebuild=[top])
            original = root / 'Priority.upk'
            grow.write(str(original))
            p = Package(original)
            old = native_copy.rebuild_order(p, queued=False)
            priority = {top}
            self.assertEqual(next(iter(old)), (0, 5, 4))
            self.assertEqual(border.fixed(p, priority), priority)
            self.assertEqual(border.columns(p, priority), {(0, 5)})
            volumes = set(border._volumes(p))
            refs = {1: [(v, 'ObjValue') for v in volumes]}
            with patch.object(border.scene_metadata, 'kismet_walk', return_value=(refs, {}, {}, [])):
                self.assertEqual(border.fixed(p, set()), volumes)
            with patch.object(border.scene_metadata, 'kismet_walk', return_value=({}, {}, {}, [1])):
                self.assertEqual(border.fixed(p, set()), volumes)
            grow = package_grow.Grower(str(original))
            with self.assertRaisesRegex(ValueError, 'fixed'):
                border.clip(p, grow, {(0, 5)}, priority)
            rim = {(x, y) for x, y, _ in old if x in (0, 12) or y in (0, 10)} - {(0, 5)}
            result = border.clip(p, grow, rim, priority)
            self.assertGreater(result['added'], 0)
            final = root / 'Clipped.upk'
            grow.write(str(final))
            q = Package(final)
            self.assertEqual(len(border._volumes(q)), result['volumesAfter'])
            new = native_copy.rebuild_order(q, queued=False)
            self.assertEqual(next(iter(new)), (0, 5, 4))
            self.assertEqual(set(new), {t for t in old if t[:2] not in rim})
            self.assertEqual(native_copy.static_flags(p)[1], native_copy.static_flags(q)[1])
            self.assertEqual(border.clip(q, None, rim, priority), {})
