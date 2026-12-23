"""Directional border markers, preserved gameplay and final package readback."""
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import playable_border as border  # noqa: E402
import shell  # noqa: E402
import tile_links  # noqa: E402

BLANK, NO_BLANK = labpaths.install_map('CB2_MP_Blank')
BAR, NO_BAR = labpaths.install_map('URB_Bar')


class Marks(unittest.TestCase):
    def test_old_row_corners_and_non_border_bits(self):
        dims = (7, 9, 4)
        bits = 0x422825
        old = {(2, 5, 1): 0x02000000, (6, 5, 1): 0x02800000,
               (0, 0, 1): 0, (6, 8, 3): 0, (0, 8, 0): 0, (6, 0, 0): 0}
        store = {t: (struct.pack('<I', word | bits), 1) for t, word in old.items()}
        absent = (7, 0, 0)
        store[absent] = bytes(4), 0
        model = dict(dims=dims, stores=[store])
        self.assertEqual(border.normalize(model), len(old))
        self.assertEqual(border.normalize(model), 0)
        self.assertEqual(store[absent], (bytes(4), 0))
        for t, expected in zip(old, (0, 0x00800000, 0x05000000, 0x02800000, 0x03000000, 0x04800000)):
            self.assertEqual(store[t], (struct.pack('<I', expected | bits), 1))

    def test_check_only_counts_complete_unqueued_corners_and_surviving_interior_marks(self):
        flags = {(0, 0, 0): 0x01000000, (1, 0, 0): 0x04000000, (0, 0, 1): 0x05000000,
                 (1, 1, 0): 0x02000000, (1, 1, 1): 0x02000000}
        self.assertEqual(border.coverage((3, 3, 2), flags, {(1, 0, 0), (1, 1, 1)}),
                         dict(perLayer=8, keptByLayer=[0, 1], queued=1, interior=1))

    def test_live_door_without_stored_points_streams_and_special_floors_keep_the_game_pass(self):
        p = SimpleNamespace(cls=lambda a: 'XComInteractiveLevelActor')
        ld = SimpleNamespace(p=p, dims=(12, 12, 4), corner=(0, 0, 0),
                             floors={(0, 11, 0): dict(record=dict(volume=10))}, interact={(0, 10, 0): [1]})
        native = dict(streamTiles=[dict(old=[9, 11, 11, 11, 0, 1], new=[11, 11, 0, 2, 0, 1])])
        with patch.object(native_copy, 'level_actors', return_value=[42]), \
                patch.object(native_copy, 'placed_pose', return_value=([0, 0, 0], [0, 0, 0])), \
                patch.object(native_copy, 'has_mesh', return_value=True), \
                patch.object(native_copy, 'piece_box', return_value=[0, 16, 384, 480, 0, 192]):
            runtime = set(border._runtime_columns(ld, native))
        self.assertTrue({(0, 3), (0, 4), (0, 5), (0, 10), (0, 11), (9, 11), (11, 2)} <= runtime)
        self.assertNotIn((0, 7), runtime)


@unittest.skipUnless(BLANK and BLANK.exists() and BAR and BAR.exists(), NO_BLANK)
class BorderBuild(unittest.TestCase):
    def test_resized_map_still_queues_a_copied_ladder_top_before_its_foot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            grown = shell.equip(BAR, root / 'shell', grid=(56, 39))['shelled']
            ladder = dict(actor='XComLadder_3', location=[-1680.0, 528.0, 16.0], rotation=[0, 0, 0],
                          assembly='move:XComLadder_3', family='ladder',
                          ladder=dict(foot=[11, 25, 0], top=[12, 25, 6]))
            state = native_copy.BuildState(grown, root, 'Climb', [ladder], hides=[dict(name='XComLadder_3')])
            native = native_copy.build(state)['nativeCopies']
            dst = root / 'Climb.upk'
            report = border.preserve(dst, BAR.parent, native, resized=True)
            self.assertGreater(report['protected'], 0)
            order = native_copy.rebuild_order(native_copy.lighting.Package(dst))
            self.assertLess(order[12, 25, 6], order[11, 25, 0])

    def test_added_door_keeps_its_rebuild_on_an_existing_map(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            grid = native_copy.level_grid(native_copy.lighting.Package(BAR))
            at = [grid['ox'] + 31.5 * 96, grid['oy'] + 96, 16.0]
            copies = [dict(actor=name, location=at, rotation=[0, 0, 0],
                           assembly='add:XComInteractiveLevelActor_7_copy', family='door')
                      for name in ('XComInteractiveLevelActor_7', 'XComDestructibleActor_65')]
            native = native_copy.build(native_copy.BuildState(BAR, root, 'Door', copies))['nativeCopies']
            dst = root / 'Door.upk'
            before = native_copy.rebuild_order(native_copy.lighting.Package(dst))
            t = (31, 0, 0)
            self.assertIn(t, before)
            report = border.preserve(dst, BAR.parent, native, resized=False)
            after = native_copy.rebuild_order(native_copy.lighting.Package(dst))
            self.assertGreater(report['stillQueued'], 0)
            self.assertIn(t, after)
            self.assertTrue(set(after) <= set(before))

    def test_resized_corner_keeps_a_route_and_cover_next_to_a_new_obstacle(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = shell.equip(BLANK, root / 'shell', grid=(16, 13), levels=6)['shelled']
            grid = native_copy.level_grid(native_copy.lighting.Package(Path(path)))
            x, y = grid['ox'] + 14 * 96, grid['oy'] + 6 * 96
            block = dict(name='CoverBlock_copy1', kind='high', location=[x, y, 0], rotation=[0, 0, 0],
                         size=[96, 96], heights=[-12, 96], box=[x, x + 96, y, y + 96, -12, 96])
            state = native_copy.BuildState(path, root, 'Boundary', [], covers=[block])
            native = native_copy.build(state)['nativeCopies']
            dst = root / 'Boundary.upk'
            p = native_copy.lighting.Package(dst)
            before = set(native_copy.rebuild_order(p))
            wall, step, blocked = (15, 6, 0), (15, 7, 0), (14, 6, 0)
            self.assertIn(wall, before)
            report = border.preserve(dst, BLANK.parent, native, resized=True)
            q = native_copy.lighting.Package(dst)
            m, order = tile_links.Map(q), native_copy.rebuild_order(q)
            self.assertEqual(report['stillQueued'], 0)
            self.assertEqual(set(order), {t for t in before if not border.directions(t, m.dims)})
            self.assertEqual(border.coverage(m.dims, m.static, order),
                             dict(perLayer=54, keptByLayer=[54] * 6, queued=0, interior=0))
            self.assertTrue(m.cov(wall) & 4)
            links = lambda t: {l['to'] for l in m.floor[t]['links'] if not l['types']}
            self.assertIn(step, links(wall))
            self.assertIn(wall, links(step))
            self.assertIn((14, 7, 0), links(step))
            self.assertNotIn(blocked, links(wall))
            self.assertFalse(m.flag(blocked) & tile_links.FLOOR)
            first = dst.read_bytes()
            border.preserve(dst, BLANK.parent, native, resized=True)
            self.assertEqual(first, dst.read_bytes())
