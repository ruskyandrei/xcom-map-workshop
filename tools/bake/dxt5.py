"""DXT5 (BC3) blocks with numpy: a colour block as DXT1's (dxt1.py, four-colour mode, which DXT5 always reads) after
an alpha block of two 8-bit endpoints and sixteen 3-bit indices (the asset library plan, 8.2: a cut-out's or a glow's
alpha, which DXT1 can't hold).

An alpha block's palette, with a0 > a1: a0, a1 and six steps between ((6 a0 + a1) / 7 ... (a0 + 6 a1) / 7); with
a0 <= a1: a0, a1, four steps between ((4 a0 + a1) / 5 ... (a0 + 4 a1) / 5), then 0 and 255. The encoder tries both for
each block, the eight-step one between the block's lowest and highest values and the six-step one between its lowest
and highest values other than 0 and 255 (so a mask's hard edge keeps its 0 and 255 exactly), and keeps the one of
less error; a block of one value is saved exactly.

Images are float RGBA in [0, 1], rows top to bottom. A level of any size is encoded: sides that are not whole blocks
(a mip of 2 by 2, 1 by 1 or 1 by N) are padded to whole 4 by 4 blocks by repeating their last row and column, the
level's texels at the block's top left, as the game reads a small mip (`pad`).

    encode_blocks(texels)             (n, 16, 4) texels -> n DXT5 blocks (bytes)
    decode_blocks(data)               n blocks -> (n, 16, 4) texels (texel k = row k // 4, column k % 4)
    alpha_palettes(a0, a1)            (n, 8) the palettes of alpha endpoints (0..255 arrays)
    pad(image)                        an image padded to whole 4 by 4 blocks (the module's notes)
    encode_mips(images, pool)         [bytes] each level of `images` encoded (any sides), threaded as dxt1's
    decode_image(raw, width, height)  a level decoded, its padding cut off
"""
import numpy as np

import dxt1

BLOCK = 16                  # bytes a block


def alpha_palettes(a0, a1):
    """(n, 8) palettes (0..255, float) of alpha endpoints a0, a1 (the module's notes)."""
    a0 = np.asarray(a0, np.float64)
    a1 = np.asarray(a1, np.float64)
    eight = (a0 > a1)[:, None]
    k = np.arange(1, 7, dtype=np.float64)
    steps8 = ((7 - k) * a0[:, None] + k * a1[:, None]) / 7
    k5 = np.arange(1, 5, dtype=np.float64)
    steps6 = ((5 - k5) * a0[:, None] + k5 * a1[:, None]) / 5
    six = np.concatenate([steps6, np.zeros((len(a0), 1)), np.full((len(a0), 1), 255.0)], 1)
    rest = np.where(eight, steps8, six)
    return np.concatenate([a0[:, None], a1[:, None], rest], 1)


def _choose(values, a0, a1, side=None, limits=None):
    """(indices (n, 16), error (n,)) of the nearest palette entry of each value (0..255) for endpoints a0, a1; with
    `side` ((n, 16) +1 a texel to keep, -1 one to cut, as the threshold tells them), only an entry on the texel's own
    side (`_allowed`)."""
    pal = alpha_palettes(a0, a1)
    d = (values[:, :, None] - pal[:, None, :]) ** 2
    if side is not None:
        d = np.where(_allowed(pal[:, None, :], side[:, :, None], limits), d, np.inf)
    idx = d.argmin(-1)
    return idx, d.min(-1).sum(1)


def _allowed(pal, side, limits):
    """Whether palette entries, as a decoder rounds them to whole 255ths, are on a texel's side of the threshold
    (`limits` _sides')."""
    held = np.floor(pal + 0.5)
    return np.where(side > 0, held >= limits[0], held <= limits[1])


def _sides(threshold):
    """The codes a kept texel's alpha is at least and a cut one's at most, a whole code clear of `threshold` each way,
    so no decoder's rounding (or the shader's compare in single floats) can take a texel across it."""
    t = float(threshold) * 255.0
    return int(np.floor(t + 0.5)) + 1, int(np.ceil(t - 0.5)) - 1


def encode_alpha(alpha, threshold=None):
    """(n, 16) alpha values in [0, 1] -> (n, 8) uint8 alpha blocks (the module's notes). With `threshold` (a cut-out's)
    no texel is read on the other side of it than its value is: a kept texel's code is at least a whole code past it
    and a cut one's a whole code below, and each texel takes the nearest palette entry on its own side."""
    raw = np.clip(np.asarray(alpha, np.float64), 0, 1)
    v = np.rint(raw * 255.0)
    side = limits = None
    if threshold is not None:
        limits = _sides(threshold)
        side = np.where(raw >= threshold, 1, -1)
        v = np.where(side > 0, np.maximum(v, limits[0]), np.minimum(v, limits[1]))
    n = len(v)
    lo, hi = v.min(1), v.max(1)
    # eight steps between the block's extremes (a0 > a1); a block of one value is a0 == a1 and every index 0
    e8_0, e8_1 = hi, lo
    i8, err8 = _choose(v, e8_0, e8_1, side, limits)
    # six steps between the values other than 0 and 255, with 0 and 255 exact (a0 <= a1)
    inner = (v > 0) & (v < 255)
    big, small = np.where(inner, v, -1).max(1), np.where(inner, v, 256).min(1)
    none = ~inner.any(1)
    e6_0 = np.where(none, 0.0, small)
    e6_1 = np.where(none, 0.0, big)
    i6, err6 = _choose(v, e6_0, e6_1, side, limits)
    six = err6 < err8
    a0 = np.where(six, e6_0, e8_0).astype(np.uint64)
    a1 = np.where(six, e6_1, e8_1).astype(np.uint64)
    idx = np.where(six[:, None], i6, i8).astype(np.uint64)
    solid = lo == hi
    a0 = np.where(solid, hi.astype(np.uint64), a0)
    a1 = np.where(solid, hi.astype(np.uint64), a1)
    idx = np.where(solid[:, None], np.uint64(0), idx)
    bits = (idx << (np.uint64(3) * np.arange(16, dtype=np.uint64))).sum(1, dtype=np.uint64)
    word = a0 | (a1 << np.uint64(8)) | (bits << np.uint64(16))
    return word.astype('<u8').view(np.uint8).reshape(n, 8)


def decode_alpha(blocks):
    """(n, 8) alpha blocks -> (n, 16) alpha in [0, 1]."""
    raw = np.frombuffer(bytes(np.ascontiguousarray(blocks, np.uint8)), '<u8')
    a0 = (raw & np.uint64(0xFF)).astype(np.float64)
    a1 = ((raw >> np.uint64(8)) & np.uint64(0xFF)).astype(np.float64)
    idx = ((raw[:, None] >> (np.uint64(16) + np.uint64(3) * np.arange(16, dtype=np.uint64))) & np.uint64(7)).astype(np.int64)
    pal = alpha_palettes(a0, a1)
    # (a decoder rounds the steps to whole 8-bit values)
    return np.floor(pal[np.arange(len(raw))[:, None], idx] + 0.5) / 255.0


def encode_blocks(texels, refine=2, threshold=None):
    """(n, 16, 4) RGBA texels in [0, 1] -> n DXT5 blocks (bytes): each its alpha block (a cut-out's kept on its sides of
    `threshold`, encode_alpha), then DXT1's colour block."""
    x = np.clip(np.asarray(texels, np.float64), 0, 1)
    n = len(x)
    if not n:
        return b''
    alpha = encode_alpha(x[:, :, 3], threshold)
    colour = np.frombuffer(dxt1.encode_blocks(x[:, :, :3], refine), np.uint8).reshape(n, 8)
    return np.concatenate([alpha, colour], 1).tobytes()


def decode_blocks(data):
    """n DXT5 blocks -> (n, 16, 4) texels (the colour block read in four-colour mode, as DXT5's always is)."""
    raw = np.frombuffer(bytes(data), np.uint8).reshape(-1, BLOCK)
    alpha = decode_alpha(raw[:, :8])
    words = raw[:, 8:].copy().view('<u4').reshape(-1, 2)
    c0, c1 = words[:, 0] & 0xFFFF, words[:, 0] >> 16
    idx = (words[:, 1:2] >> (2 * np.arange(16, dtype=np.uint32))) & 3
    a, b = dxt1._expand565(c0), dxt1._expand565(c1)
    pal = np.stack([a, b, (2 * a + b) / 3, (a + 2 * b) / 3], 1)
    rgb = pal[np.arange(len(words))[:, None], idx]
    return np.concatenate([rgb, alpha[:, :, None]], 2)


def pad(image):
    """`image` (h, w, c) padded to whole 4 by 4 blocks by repeating its last row and column (the module's notes)."""
    h, w = image.shape[:2]
    ph, pw = (-h) % 4, (-w) % 4
    if not ph and not pw:
        return image
    return np.pad(image, ((0, ph), (0, pw), (0, 0)), mode='edge')


def image_blocks(image):
    """(rows, cols, 16, 4) blocks of an image (padded first)."""
    p = pad(np.asarray(image, np.float64))
    h, w, c = p.shape
    return p.reshape(h // 4, 4, w // 4, 4, c).transpose(0, 2, 1, 3, 4).reshape(h // 4, w // 4, 16, c)


def encode_mips(images, pool=None, threshold=None):
    """[bytes] each RGBA level of `images` encoded in block order (padded where its sides are not whole blocks), its
    blocks fitted independently: on `pool`'s threads where given, as dxt1.encode_mips; a cut-out's alpha kept on its
    sides of `threshold`."""
    import functools
    fit = functools.partial(encode_blocks, threshold=threshold)
    if not images:
        return []
    blocks = [image_blocks(image).reshape(-1, 16, 4) for image in images]
    sizes = [len(b) for b in blocks]
    joined = np.concatenate(blocks) if len(blocks) > 1 else blocks[0]
    if pool is not None and len(joined) > 2048:
        chunks = np.array_split(joined, max(4, -(-len(joined) // 1536)))
        data = b''.join(pool.map(fit, chunks))
    else:
        data = b''.join(fit(joined[i:i + 2048]) for i in range(0, len(joined), 2048))
    out, start = [], 0
    for size in sizes:
        out.append(data[start:start + BLOCK * size])
        start += BLOCK * size
    return out


def decode_image(raw, width, height):
    """A whole DXT5 level as a float RGBA image, its padding cut off."""
    bw, bh = max(1, (width + 3) // 4), max(1, (height + 3) // 4)
    blocks = decode_blocks(raw).reshape(bh, bw, 16, 4)
    return blocks.reshape(bh, bw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 4)[:height, :width]


__all__ = ['BLOCK', 'alpha_palettes', 'decode_alpha', 'decode_blocks', 'decode_image', 'encode_alpha', 'encode_blocks',
           'encode_mips', 'image_blocks', 'pad']
