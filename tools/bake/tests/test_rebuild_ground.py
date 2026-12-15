"""The post-intro wait on deep ground (F-400)."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import rebuild_ground  # noqa: E402
import shell  # noqa: E402
import tile_links  # noqa: E402
import tile_rule  # noqa: E402
from package import Package  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')
PLATE = dict(kind='plate', faces=['top'], z0=-6, z1=192,
             outline=[[0, 0], [768, 0], [768, 768], [0, 768]])


class Interior(unittest.TestCase):
    def setUp(self):
        self.m = m = tile_links.Map.__new__(tile_links.Map)
        m.dims = (8, 8, 6)
        m.floor = {(x, y, z): dict(actor=17, links=[])
                   for x in range(8) for y in range(8) for z in range(5)}
        m.static = dict.fromkeys(m.floor, tile_rule.OCCUPIED)
        m.cover, m.interact = {}, {}

    def test_isolated_route_cover_interaction_and_open_space_protect_their_edges(self):
        m = self.m
        self.assertEqual(len(rebuild_ground.interior(m, {17})), 8 * 8 * 4)
        m.static[2, 1, 0] |= tile_rule.PARTLY
        m.static[1, 6, 0] |= tile_rule.FLOOR
        m.cover[1, 3, 0] = 1
        m.interact[4, 6, 0] = [1]
        m.floor[6, 1, 0]['links'].append(dict(to=(6, 4, 0)))
        m.floor[3, 4, 0]['actor'] = 18
        del m.floor[4, 0, 0]
        inside = rebuild_ground.interior(m, {17})
        for x, y in [(2, 1), (1, 6), (1, 3), (4, 6), (6, 1), (6, 4), (3, 4), (4, 0)]:
            for level in range(5):
                self.assertNotIn((x, y, level), inside)
                self.assertNotIn((x + 1, y, level), inside)
        self.assertIn((7, 7, 3), inside)
        self.assertNotIn((7, 7, 4), inside)

    def test_only_static_top_plates(self):
        shape = dict(role='ground', collision=dict(mode='land'), parts=[PLATE])
        item = dict(info=dict(actor=17), generated=dict(kind='shell', shell=shape))
        self.assertEqual(rebuild_ground.ground_plates([item]), {17})
        for k in ('staged', 'breakGroup', 'wallGroup', 'assembly', 'state'):
            self.assertFalse(rebuild_ground.ground_plates([dict(item, **{k: 1})]))
        for changes in (dict(parts=[]), dict(parts=[PLATE, dict(kind='sweep')]),
                        dict(role='structure'), dict(collision=dict(mode='none'))):
            other = dict(item, generated=dict(kind='shell', shell=dict(shape, **changes)))
            self.assertFalse(rebuild_ground.ground_plates([other]))


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class GroundBuild(unittest.TestCase):
    def test_cleared_grid_keeps_the_stored_world_and_queues_fewer_tiles(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shell.equip(BAR, root, grid=(8, 8), levels=9, ground=False)
            src = root / Path(BAR).name
            p = Package(src)
            g = native_copy.level_grid(p)
            comp = p.own(p.by_name[native_copy.PL + 'XComLevelActor_131'], 'StaticMeshComponent')
            material = p.name(p.refs(p.effective(comp, 'Materials'))[0])
            shape = dict(role='ground', parts=[PLATE], collision=dict(mode='land'),
                         skins=[dict(look=dict(mesh='x', material=material), map=dict(mode='box', repeat=256))])
            copies = [dict(actor='XComLevelActor_131', label='Layer%d' % i, rotation=[0, 0, 0],
                           location=[g['ox'], g['oy'], g['oz'] + (i - 1) * 192 + 64.5],
                           generated=dict(kind='shell', version=1, shell=shape)) for i in range(3)]
            cleared = dict(grid=[8, 8, 9], parts={'pieces': {}})
            state = native_copy.BuildState(src, root, 'Terrain', copies, cleared=cleared)
            before = []
            trim = rebuild_ground.trim

            def capture(path, plates, priority):
                before.append(Package(path))
                volume = rebuild_ground._volumes(before[-1], priority)[0]
                named = {1: [(volume, 'ObjValue')]}
                with patch.object(native_copy.scene_metadata, 'kismet_walk', return_value=(named, {}, {}, [])):
                    self.assertEqual(trim(path, plates, priority), {})
                self.assertEqual(Package(path).data, before[-1].data)
                return trim(path, plates, priority)

            with patch.object(rebuild_ground, 'trim', side_effect=capture):
                manifest = native_copy.build(state)
            after = Package(root / 'Terrain.upk')
            self.assertEqual(native_copy.static_flags(before[0])[1], native_copy.static_flags(after)[1])
            old, new = [set(native_copy.rebuild_order(p)) for p in (before[0], after)]
            self.assertLess(len(new), len(old))
            self.assertTrue(new <= old)
            self.assertIn((3, 3, 7), new)
            self.assertIn((3, 3, 6), new)
            self.assertNotIn((3, 3, 1), new)
            record = manifest['nativeCopies']['startTiles']['rebuild']
            self.assertEqual((record['before'], record['after']), (len(old), len(new)))
