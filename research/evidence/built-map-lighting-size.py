"""Read-only evidence for F-274: what a built map's lighting textures hold that nothing reads, and what two changes
would save. Beside built-map-size.py (the map's bytes by class and the bytes no export covers).

For each map given, over the lightmaps and shadow maps held inside it:
- by size: how many, their bytes, and the share of their texels some record's rectangle covers (a mesh component's
  lightmap at each detail level, a ShadowMap2D; lighting_size.readers);
- A, every texel no record reads set to zero, in every mip (a ring of 2 texels kept round each rectangle, whole DXT1
  blocks, a lower mip's texel kept if any texel under it is): the textures' bytes through zlib level 1 before and
  after. Nothing moves and no record changes; the gain shows only in a compressed file;
- B, a texture one actor alone reads (a copy's own): its records' rectangles packed side by side (each with its
  ring, on whole blocks, the texture a power of two each way) in place of one box over them all (F-273): the bytes
  it would hold with its mips against what it holds now;
- what the mips under the top take, and the textures with the same bytes as another.

zlib level 1 stands in for the game's LZO (the tools have no LZO compressor yet); built-map-size.py found LZO at
about 1.14 of it on the game's maps.

  python -B research/evidence/built-map-lighting-size.py <built map.upk> [...] [--top 8]
"""
import argparse
import collections
import hashlib
from pathlib import Path
import sys
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for folder in ('upk', 'viewer', 'bake'):
    sys.path.insert(0, str(ROOT / 'tools' / folder))
import inline_lighting  # noqa: E402
import lighting_size  # noqa: E402
import lightmap_fields  # noqa: E402

lighting = lighting_size.lighting
RING = 2
LZO = 1.14


def mb(n):
    return '%.1f MB' % (n / 1e6)


def deflated(data):
    return len(zlib.compress(data, 1))


def pow2(n):
    return 1 << max(2, (int(n) - 1).bit_length())


def packed_bytes(rects, shadow):
    """The bytes, mips and all, of the smaller of: the rectangles in one row, in one column."""
    sizes = [(-(-(x1 - x0 + 2 * RING) // 4) * 4, -(-(y1 - y0 + 2 * RING) // 4) * 4) for x0, y0, x1, y1 in set(rects)]
    row = pow2(sum(w for w, _ in sizes)) * pow2(max(h for _, h in sizes))
    column = pow2(max(w for w, _ in sizes)) * pow2(sum(h for _, h in sizes))
    return int(min(row, column) * (1 if shadow else 0.5) * 4 / 3)


def zeroed(raw, mask, width, height, shadow):
    """A mip's bytes with every texel (a shadow map, G8) or 4 x 4 block (a lightmap, DXT1) outside `mask` at zero,
    or the bytes as they are where the mip is not of the shape read here."""
    if mask.shape != (height, width):
        return raw
    if shadow and len(raw) == width * height:
        texels = np.frombuffer(raw, np.uint8).reshape(height, width).copy()
        texels[~mask] = 0
        return texels.tobytes()
    if not shadow and width >= 4 and height >= 4 and len(raw) == width * height // 2:
        blocks = np.frombuffer(raw, np.uint8).reshape(height // 4, width // 4, 8).copy()
        blocks[~mask.reshape(height // 4, 4, width // 4, 4).any(axis=(1, 3))] = 0
        return blocks.tobytes()
    return raw


def halved(mask):
    if min(mask.shape) < 2:
        return mask
    h, w = mask.shape[0] // 2, mask.shape[1] // 2
    return mask[:h * 2, :w * 2].reshape(h, 2, w, 2).any(axis=(1, 3))


def survey(path, top):
    p = lighting.Package(Path(path))
    who = lighting_size.readers(p)
    total = collections.Counter()
    sizes = collections.defaultdict(collections.Counter)
    same = collections.defaultdict(list)
    for k in range(1, len(p.exports) + 1):
        cls = p.cls(k)
        if cls not in lightmap_fields.TEXTURE_CLASSES:
            continue
        first = lighting_size.texture(p, k)['mips'][0]
        if not first['inline']:
            continue
        shadow = cls.startswith('Shadow')
        width, height = first['width'], first['height']
        mips = inline_lighting.mips_of(p, k)
        rects = [r for _, r in who.get(k, []) if r]
        mask = np.zeros((height, width), bool)
        for x0, y0, x1, y1 in rects:
            mask[max(0, y0 - RING):y1 + RING, max(0, x0 - RING):x1 + RING] = True
        held = sum(len(m) for m in mips)
        before = after = 0
        w, h, m = width, height, mask
        for level, raw in enumerate(mips):
            if level:
                w, h, m = max(1, w // 2), max(1, h // 2), halved(m)
            if raw:
                before += deflated(raw)
                after += deflated(zeroed(raw, m, w, h, shadow))
        total['held'] += held
        total['before'] += before
        total['after'] += after
        total['top'] += len(mips[0])
        total['topDeflated'] += deflated(mips[0])
        group = sizes[('shadow map' if shadow else 'lightmap', width, height)]
        group['count'] += 1
        group['held'] += held
        group['covered'] += int(mask.sum())
        group['texels'] += width * height
        actors = {name.replace('TheWorld.PersistentLevel.', '').split('.')[0] for name, _ in who.get(k, [])}
        if rects and len(actors) == 1:
            packed = min(packed_bytes(rects, shadow), held)
            total['ownCount'] += 1
            total['ownHeld'] += held
            total['ownPacked'] += packed
            total['ownSmaller'] += packed < held
        elif rects:
            total['sharedCount'] += 1
            total['sharedHeld'] += held
            total['sharedCovered'] += int(mask.sum())
            total['sharedTexels'] += width * height
        same[hashlib.sha1(b''.join(mips)).digest()].append(held)
    spare = [(len(v) - 1, v[0] * (len(v) - 1)) for v in same.values() if len(v) > 1]
    print(Path(path).name)
    print('  lighting textures inside: %s; through zlib %s (as LZO about %s)'
          % (mb(total['held']), mb(total['before']), mb(total['before'] * LZO)))
    for (kind, width, height), g in sorted(sizes.items(), key=lambda kv: -kv[1]['held'])[:top]:
        print('    %-10s %4d x %-4d  %4d  %9s  %3d%% of its texels read'
              % (kind, width, height, g['count'], mb(g['held']), round(100 * g['covered'] / g['texels'])))
    print('  A. unread texels at zero: through zlib %s (as LZO about %s): about %s less in a compressed file'
          % (mb(total['after']), mb(total['after'] * LZO), mb((total['before'] - total['after']) * LZO)))
    print('  B. textures one actor reads: %d holding %s; their rectangles packed: %s (%d smaller): %s less held'
          % (total['ownCount'], mb(total['ownHeld']), mb(total['ownPacked']), total['ownSmaller'],
             mb(total['ownHeld'] - total['ownPacked'])))
    print('     textures several actors read: %d holding %s, %d%% of their texels read'
          % (total['sharedCount'], mb(total['sharedHeld']),
             round(100 * total['sharedCovered'] / max(1, total['sharedTexels']))))
    print('  the mips under the top: %s, through zlib %s'
          % (mb(total['held'] - total['top']), mb(total['before'] - total['topDeflated'])))
    print('  the same bytes as another texture: %d spare, %s' % (sum(n for n, _ in spare), mb(sum(b for _, b in spare))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('maps', nargs='+', type=Path)
    ap.add_argument('--top', type=int, default=8, help='how many sizes to list')
    args = ap.parse_args()
    for path in args.maps:
        survey(path, args.top)


if __name__ == '__main__':
    main()
