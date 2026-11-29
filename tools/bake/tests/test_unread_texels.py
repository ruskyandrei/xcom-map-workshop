"""The lighting texels no record reads, set to zero before the compress pass (unread_texels.py; the compressed builds
plan, stage S7; F-274): what stays, the guard, and the check."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lighting_records as lighting  # noqa: E402
import unread_texels  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'upk'))
import decomp  # noqa: E402
import package_edit  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')


class Rules(unittest.TestCase):
    def test_the_top_mip_keeps_each_rectangle_with_its_ring(self):
        top, = unread_texels.keep_masks([(10, 20, 14, 23)], 64, 32, 1)
        ys, xs = np.nonzero(top)
        self.assertEqual((xs.min(), xs.max() + 1, ys.min(), ys.max() + 1), (8, 16, 18, 25))
        # at the edge the ring stops at the texture's
        top, = unread_texels.keep_masks([(0, 0, 2, 2)], 8, 8, 1)
        self.assertEqual(int(top.sum()), 16)

    def test_a_lower_mip_keeps_what_has_a_kept_texel_under_it_and_one_more_each_way(self):
        masks = unread_texels.keep_masks([(16, 16, 18, 18)], 64, 64, 3)
        self.assertEqual([m.shape for m in masks], [(64, 64), (32, 32), (16, 16)])
        ys, xs = np.nonzero(masks[1])      # the top's 14..20 halved is 7..10, one more each way 6..11
        self.assertEqual((xs.min(), xs.max() + 1), (6, 11))
        ys, xs = np.nonzero(masks[2])      # 6..11 halved is 3..6, one more each way 2..7
        self.assertEqual((xs.min(), xs.max() + 1), (2, 7))
        # down to one texel a side
        self.assertEqual(unread_texels.keep_masks([(0, 0, 1, 1)], 4, 2, 4)[-1].shape, (1, 1))

    def test_a_shadow_map_by_texels_and_a_lightmap_by_blocks(self):
        mask = np.zeros((8, 8), bool)
        mask[1, 1] = True
        g8 = bytes(range(1, 65))
        out = unread_texels.zeroed(g8, mask, 8, 8, 'PF_G8')
        self.assertEqual(out[9], g8[9])
        self.assertEqual(out[:9] + out[10:], bytes(63))
        dxt1 = bytes(range(1, 33))              # 8 by 8: four blocks of 8 bytes
        out = unread_texels.zeroed(dxt1, mask, 8, 8, 'PF_DXT1')
        self.assertEqual(out, dxt1[:8] + bytes(24))     # the block holding (1, 1) kept whole
        # a mip stored larger than it is (a DXT1 side under 4) is left as it is
        self.assertEqual(unread_texels.zeroed(b'12345678', np.zeros((2, 2), bool), 2, 2, 'PF_DXT1'), b'12345678')

    def test_who_may_name_a_lighting_texture(self):
        for cls in ('StaticMeshComponent', 'XComDebrisStaticMeshComponent', 'XComFracDecoComponent', 'DecalComponent',
                    'ModelComponent', 'InstancedStaticMeshComponent', 'TerrainComponent'):
            self.assertTrue(unread_texels.may_name(cls), cls)
        for cls in ('BrushComponent', 'SpotLightComponent', 'PointLightComponent', 'ParticleSystemComponent',
                    'MaterialExpressionStaticComponentMaskParameter', 'StaticMeshActor', 'Model', 'Level'):
            self.assertFalse(unread_texels.may_name(cls), cls)


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class GamesMap(unittest.TestCase):
    """URB_Bar as the game ships it: its small lighting textures held inside the map (the rest lie in Lighting.tfc,
    and are left)."""

    @classmethod
    def setUpClass(cls):
        cls.p = lighting.Package(BAR)
        cls.edits, cls.report = unread_texels.plan(cls.p)

    def test_the_texels_no_record_reads_go_and_every_rectangle_stays(self):
        self.assertGreater(self.report['textures'], 0)
        self.assertGreater(self.report['bytes'], 0)
        self.assertGreater(self.report['whole']['a mip not inline and uncompressed'], 0)
        # each edit is a mip's payload, its own size, inside a lighting texture export
        texture_spans = [(e['off'], e['off'] + e['size']) for k, e in enumerate(self.p.exports, 1)
                         if self.p.cls(k) in ('LightMapTexture2D', 'ShadowMapTexture2D')]
        for at, data in self.edits:
            self.assertTrue(any(a <= at and at + len(data) <= b for a, b in texture_spans), at)
            self.assertNotEqual(self.p.data[at:at + len(data)], data)
        with tempfile.TemporaryDirectory() as d:
            dst = os.path.join(d, 'URB_Bar.upk')
            done = package_edit.compress_package(str(BAR), dst, self.edits)
            self.assertTrue(done['written'])
            after = lighting.Package(Path(dst))
            checked = unread_texels.check(self.p, after)
            self.assertGreater(checked['textures'], 0)
            # what was zeroed is zero, where the pass wrote its block
            full, _ = decomp.decompress_pkg(dst)
            written = sum(1 for at, data in self.edits if full[at:at + len(data)] == data)
            self.assertGreater(written, 0)

    def test_the_check_sees_a_texel_inside_a_rectangle_changed(self):
        import lighting_size
        who = lighting_size.readers(self.p)
        k = next(k for k, readers in who.items() if unread_texels.mips(self.p, k)
                 and all(r for _, r in readers) and self.p.effective(k, 'Format') == 'PF_G8')
        (at, raw, w, h), = unread_texels.mips(self.p, k)[:1]
        x0, y0 = who[k][0][1][:2]
        changed = bytearray(self.p.data)
        changed[at + y0 * w + x0] ^= 0xFF
        with mock.patch.object(lighting.Package, '__init__', lambda s, path: None):
            fake = lighting.Package(None)
        fake.__dict__.update(self.p.__dict__)
        fake.data = bytes(changed)
        with self.assertRaisesRegex(ValueError, 'differs inside a reader'):
            unread_texels.check(self.p, fake)

    def test_a_texture_another_object_may_name_is_left_whole(self):
        touched = {at for at, _ in self.edits}
        k = next(k for k in range(1, len(self.p.exports) + 1)
                 if self.p.cls(k) in ('LightMapTexture2D', 'ShadowMapTexture2D')
                 and any(m[0] in touched for m in unread_texels.mips(self.p, k) or []))
        real = unread_texels.namers
        with mock.patch.object(unread_texels, 'namers',
                               lambda p, textures, read: {**real(p, textures, read), k: {12345}}):
            edits, report = unread_texels.plan(self.p)
        mine = {m[0] for m in unread_texels.mips(self.p, k)}
        self.assertFalse(mine & {at for at, _ in edits})
        self.assertEqual(report['whole']['another object may name it'],
                         self.report['whole'].get('another object may name it', 0) + 1)


if __name__ == '__main__':
    unittest.main()
