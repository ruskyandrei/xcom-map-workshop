"""The numpy DXT5 encoder (dxt5.py), checked by two decoders of its own: PIL's DDS decoder, and a reading of each
block bit by bit written here from the format's description, apart from dxt5.py's own decoder. Every level of a mip
chain is checked, the ones under a block (2 by 2, 1 by 1) and 1 by N among them, for an alpha with a hard edge and
one that is a gradient."""
import io
from pathlib import Path
import struct
import sys
import unittest

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import dxt5  # noqa: E402
from texture import dds_header  # noqa: E402


def pil_decode(raw, width, height):
    """PIL's reading of one level (its sides padded to whole blocks for the file, the padding cut off after)."""
    pw, ph = max(4, (width + 3) // 4 * 4), max(4, (height + 3) // 4 * 4)
    image = Image.open(io.BytesIO(dds_header(pw, ph, 'DXT5', len(raw)) + raw)).convert('RGBA')
    return (np.asarray(image, dtype=np.float64) / 255.0)[:height, :width]


def bitwise_decode(raw, width, height):
    """Each block read field by field (the format's description: alpha endpoints, 3-bit indices from the lowest bit,
    RGB565 endpoints, 2-bit indices, four colours always), texels at the block's top left."""
    bw, bh = max(1, (width + 3) // 4), max(1, (height + 3) // 4)
    out = np.zeros((bh * 4, bw * 4, 4))
    for by in range(bh):
        for bx in range(bw):
            block = raw[16 * (by * bw + bx):16 * (by * bw + bx + 1)]
            a0, a1 = block[0], block[1]
            bits = int.from_bytes(block[2:8], 'little')
            if a0 > a1:
                pal = [a0, a1] + [((7 - k) * a0 + k * a1) / 7.0 for k in range(1, 7)]
            else:
                pal = [a0, a1] + [((5 - k) * a0 + k * a1) / 5.0 for k in range(1, 5)] + [0.0, 255.0]
            c0, c1, cbits = struct.unpack('<HHI', block[8:16])

            def rgb(c):
                r, g, b = (c >> 11) & 31, (c >> 5) & 63, c & 31
                return np.array([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], float)
            ca, cb = rgb(c0), rgb(c1)
            colours = [ca, cb, (2 * ca + cb) / 3, (ca + 2 * cb) / 3]
            for t in range(16):
                y, x = divmod(t, 4)
                a = pal[(bits >> (3 * t)) & 7]
                c = colours[(cbits >> (2 * t)) & 3]
                out[by * 4 + y, bx * 4 + x, :3] = c / 255.0
                out[by * 4 + y, bx * 4 + x, 3] = np.floor(a + 0.5) / 255.0
    return out[:height, :width]


def chain(image):
    """The levels of `image` halved down to 1 by 1 (each side halved while it is over 1; box filtered)."""
    out = [image]
    while max(out[-1].shape[:2]) > 1:
        a = out[-1]
        h, w = a.shape[:2]
        if h > 1:
            a = (a[0::2] + a[1::2]) / 2
        if w > 1:
            a = (a[:, 0::2] + a[:, 1::2]) / 2
        out.append(a)
    return out


def specimen(w, h, kind):
    y, x = np.mgrid[0:h, 0:w]
    rgb = np.stack([x / max(w - 1, 1), y / max(h - 1, 1), 0.5 + 0.4 * np.sin(x * 0.7)], -1)
    if kind == 'hard':
        # a grille: bars of full alpha with gaps of none, and a disc
        alpha = (((x // 3) % 2 == 0) | ((x - w / 2) ** 2 + (y - h / 2) ** 2 < (min(w, h) / 3) ** 2)).astype(float)
    else:
        alpha = np.clip((x + y) / float(w + h - 2), 0, 1)
    return np.concatenate([rgb, alpha[:, :, None]], 2)


class Dxt5(unittest.TestCase):
    def test_every_level_reads_the_same_by_three_decoders(self):
        """Every level of a square and a long rectangle (down to 2 by 2, 1 by 1 and 8 by 1, 1 by 1), hard and soft
        alpha: dxt5's decoder, PIL's and the bitwise one agree to a 255th."""
        for w, h in ((64, 64), (64, 8)):
            for kind in ('hard', 'soft'):
                levels = chain(specimen(w, h, kind))
                blocks = dxt5.encode_mips(levels)
                for level, raw in zip(levels, blocks):
                    lh, lw = level.shape[:2]
                    with self.subTest(size=(w, h), kind=kind, level=(lw, lh)):
                        self.assertEqual(len(raw), 16 * max(1, (lw + 3) // 4) * max(1, (lh + 3) // 4))
                        ours = dxt5.decode_image(raw, lw, lh)
                        self.assertLessEqual(np.abs(ours - bitwise_decode(raw, lw, lh)).max(), 1 / 255 + 1e-9)
                        self.assertLessEqual(np.abs(ours - pil_decode(raw, lw, lh)).max(), 1 / 255 + 1e-9)

    def test_alpha_error_is_small_and_a_hard_edge_is_exact(self):
        for kind in ('hard', 'soft'):
            image = specimen(64, 64, kind)
            raw = dxt5.encode_mips([image])[0]
            got = bitwise_decode(raw, 64, 64)
            err = np.abs(got[:, :, 3] - image[:, :, 3])
            with self.subTest(kind=kind):
                if kind == 'hard':
                    self.assertEqual(err.max(), 0.0)        # 0 and 255 held exactly
                else:
                    self.assertLess(err.max(), 3 / 255)
                rgb = np.abs(got[:, :, :3] - image[:, :, :3])
                self.assertLess(np.sqrt((rgb ** 2).mean()), 0.03)

    def test_small_levels_keep_their_texels_at_the_top_left(self):
        """A 2 by 2, a 1 by 1 and a 1 by 3 level: each texel read back where it was, the padding repeating the last
        row and column (never a texel spread over its neighbours' places)."""
        # (two colours a block can hold exactly, and an alpha of 0 or 1 that differs texel by texel, so a texel read
        # from another's place shows)
        light, dark = np.array([1.0, 1.0, 1.0]), np.array([0.0, 0.0, 0.0])
        for w, h in ((2, 2), (1, 1), (1, 3), (3, 1)):
            level = np.zeros((h, w, 4))
            for k in range(h * w):
                y, x = divmod(k, w)
                level[y, x, :3] = light if k % 2 else dark
                level[y, x, 3] = 1.0 if k in (0, 3) else 0.0
            raw = dxt5.encode_mips([level])[0]
            got = bitwise_decode(raw, w, h)
            with self.subTest(size=(w, h)):
                self.assertEqual(np.abs(got - level).max(), 0.0)
                padded = dxt5.pad(level)
                self.assertEqual(padded.shape[:2], (4, 4))
                self.assertTrue((padded[:h, :w] == level).all())
                self.assertTrue((padded[h:, :w] == level[h - 1:h]).all())

    def test_solid_and_two_value_blocks(self):
        for value in (0.0, 1.0, 100 / 255, 1 / 3):
            texels = np.zeros((1, 16, 4))
            texels[:, :, 3] = value
            got = dxt5.decode_blocks(dxt5.encode_blocks(texels))
            self.assertAlmostEqual(float(got[0, 0, 3]), round(value * 255) / 255, places=6)
            self.assertEqual(float(np.ptp(got[0, :, 3])), 0.0)
        two = np.zeros((1, 16, 4))
        two[0, :8, 3] = 0.2
        two[0, 8:, 3] = 0.8
        got = dxt5.decode_blocks(dxt5.encode_blocks(two))
        self.assertLess(np.abs(got[0, :, 3] - two[0, :, 3]).max(), 1 / 255 + 1e-9)

    def test_a_cut_outs_texels_stay_on_their_side_of_its_threshold(self):
        """Noise round the threshold, the hardest case: with the threshold given, every texel the value keeps is read
        kept (a whole code past it) and every one it cuts is read cut, by both decoders; without it some cross."""
        rng = np.random.default_rng(11)
        texels = np.concatenate([rng.random((2000, 16, 3)), np.clip(1 / 3 + rng.normal(0, 0.03, (2000, 16, 1)), 0, 1)], 2)
        keep = texels[:, :, 3] >= 1 / 3
        sided = dxt5.decode_blocks(dxt5.encode_blocks(texels, threshold=1 / 3))[:, :, 3]
        self.assertTrue(((sided >= 1 / 3 + 0.5 / 255) == keep).all())
        self.assertTrue(((sided <= 1 / 3 - 0.5 / 255) == ~keep).all())
        plain = dxt5.decode_blocks(dxt5.encode_blocks(texels))[:, :, 3]
        self.assertGreater(int(((plain >= 1 / 3) != keep).sum()), 100)

    def test_threads_give_the_same_bytes(self):
        from concurrent.futures import ThreadPoolExecutor
        levels = chain(specimen(256, 256, 'soft'))
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(dxt5.encode_mips(levels, pool), dxt5.encode_mips(levels))


class CutOutTextures(unittest.TestCase):
    """material_make's DXT5 colour texture of a cut-out: the file's cutoff mapped onto the masters' 1/3, its coverage
    kept down the chain (read back through the bitwise decoder), and the properties the install's DXT5 colour
    textures save."""

    def chain_coverage(self, alpha, cutoff, keep=True):
        import material_make
        top = np.concatenate([np.full(alpha.shape + (3,), 0.5), material_make.cut(alpha, cutoff)[:, :, None]], 2)
        mips = material_make.encode('Diffuse', top, alpha='cut' if keep else 'glow')
        out = []
        for w, h, raw in mips:
            side = max(1, top.shape[0] >> len(out))
            a = bitwise_decode(raw, w, h)[:side, :side, 3]
            out.append(float((a >= 1 / 3).mean()))
        return out

    def test_the_cutoff_falls_on_the_masters_threshold(self):
        import material_make
        for cutoff in (0.33, 0.5, 0.8):
            a = np.array([0.0, cutoff - 1e-3, cutoff, cutoff + 1e-3, 1.0])
            got = material_make.cut(a, cutoff)
            self.assertTrue((got[:2] < 1 / 3).all() and (got[2:] >= 1 / 3 - 1e-12).all(), (cutoff, got))
            self.assertAlmostEqual(float(got[-1]), 1.0)
            self.assertTrue((np.diff(got) > 0).all())

    def test_coverage_is_kept_down_the_chain(self):
        """A grille of thin bars (hard) and a soft disc, at the cutoffs 0.33 and 0.5: every mip down to 4 by 4 keeps
        the top's share of kept texels within a few hundredths once encoded; plain box filtering loses the bars."""
        y, x = np.mgrid[0:128, 0:128]
        # (a painted grille's edges are never perfectly even: a little noise, as a picture's own)
        grille = np.clip((((x % 8) < 2) | ((y % 16) < 2)) * 0.9 + np.random.default_rng(3).normal(0, 0.08, x.shape), 0, 1)
        soft = np.clip(1.2 - np.hypot(x - 64, y - 64) / 50.0, 0, 1)
        for name, alpha in (('grille', grille), ('soft', soft)):
            for cutoff in (0.33, 0.5):
                with self.subTest(alpha=name, cutoff=cutoff):
                    kept = self.chain_coverage(alpha, cutoff)
                    for level, share in enumerate(kept[:6]):
                        self.assertLess(abs(share - kept[0]), 0.06, (level, kept))
        plain = self.chain_coverage(grille, 0.5, keep=False)
        self.assertGreater(abs(plain[2] - plain[0]), 0.1, plain)
        # (a grille of perfectly even bars has few values a mip can keep or cut: its nearest share, whole runs kept)
        even = (((x % 8) < 2) | ((y % 16) < 2)).astype(float)
        kept, plain = self.chain_coverage(even, 0.5), self.chain_coverage(even, 0.5, keep=False)
        self.assertLessEqual(sum(abs(v - kept[0]) for v in kept), sum(abs(v - plain[0]) for v in plain))

    def test_a_small_mips_equal_values_are_kept_or_cut_whole_by_the_nearer_share(self):
        """A small mip whose alphas differ only by float noise (as a box filter of even bars leaves them) is kept or
        cut whole, whichever share comes nearer the target: under half asked, all cut; over half, all kept."""
        import material_make
        level = 0.4 + np.random.default_rng(5).normal(0, 1e-15, 16)
        for target, share in ((0.438, 0.0), (0.6, 1.0)):
            got = material_make.keep_coverage(level, target)
            self.assertEqual(float((got >= 1 / 3).mean()), share, (target, got))
        # (2 by 2 of one value at 0.438: 0 is nearer than 1, though 0.438 of 4 texels rounds to 2)
        self.assertEqual(float((material_make.keep_coverage(np.full(4, 0.4), 0.438) >= 1 / 3).mean()), 0.0)
        # (and values apart are split where the target asks, the threshold between them)
        got = material_make.keep_coverage(np.array([0.6] * 7 + [0.2] * 9), 0.438)
        self.assertEqual(int((got >= 1 / 3).sum()), 7)
        # (six even soft bars across 128 texels at 0.5, keeping 0.438: no level down to 1 by 1 kept whole, as the
        # file's own coverage under half asks; the chain read back through the bitwise decoder)
        y, x = np.mgrid[0:128, 0:128]
        bars = np.clip(1.0 - np.abs(((x + 0.5) * 6 / 128) % 1 - 0.5) * 2.2, 0, 1)
        kept = self.chain_coverage(bars, 0.5)
        self.assertLess(kept[0], 0.5)
        self.assertNotIn(1.0, kept, kept)

    def test_a_dxt5_colour_texture_saves_what_the_installs_do(self):
        import material_make
        g = Names()
        top = np.concatenate([np.full((8, 8, 3), 0.5), np.ones((8, 8, 1))], 2)
        mips = material_make.encode('Diffuse', top, alpha='cut')
        self.assertEqual(material_make.format_of(mips), 'PF_DXT5')
        self.assertEqual([len(m[2]) for m in mips], [16 * 4, 16, 16, 16])
        d = dict(texture_props(g, material_make.texture_data(g, mips, 'Diffuse', 7, 1000)))
        self.assertEqual(d['Format'], 'PF_DXT5')
        # (the install's DXT5 colour textures, CountryRoadRubble_DIFF among them, save no CompressionNoAlpha: F-690)
        self.assertNotIn('CompressionNoAlpha', d)
        self.assertNotIn('SRGB', d)
        self.assertIs(d['NeverStream'], True)
        dxt1 = material_make.encode('Diffuse', top[:, :, :3])
        self.assertIs(dict(texture_props(g, material_make.texture_data(g, dxt1, 'Diffuse', 7, 1000)))['CompressionNoAlpha'],
                      True)


class Names:
    def __init__(self):
        self.names = []

    def name(self, text):
        if text not in self.names:
            self.names.append(text)
        return self.names.index(text)


def texture_props(g, data):
    at, out = 4, []
    while True:
        name, _, kind, _, size, index = struct.unpack_from('<iiiiii', data, at)
        at += 24
        if g.names[name] == 'None':
            return out
        if g.names[kind] == 'ByteProperty':
            value = g.names[struct.unpack_from('<iiii', data, at)[2]]
            at += 16
        elif g.names[kind] == 'BoolProperty':
            value = bool(data[at])
            at += 1
        else:
            value = struct.unpack_from('<i', data, at)[0]
            at += size
        out.append((g.names[name], value))


if __name__ == '__main__':
    unittest.main()
