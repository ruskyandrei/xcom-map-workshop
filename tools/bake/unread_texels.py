"""The lighting texels no record reads, set to zero before the Build's compress pass (the compressed builds plan,
stage S7; F-274).

A lightmap or shadow map held inside a built map is read through records: a mesh component's lightmap at each detail
level, a ShadowMap2D, each reading one rectangle of it (lighting_size.readers). Most of its texels are read by none:
a copy's texture is a box cut from its source's sheet and holds the neighbours' lighting between its rectangles, and a
map's own sheets keep the texels of pieces that are gone. Those texels compress like lighting; at zero they compress
to almost nothing. `plan` gives, for every lighting texture whose mips are all held inside the map, the new bytes of
each mip with every texel outside its readers' rectangles at zero: what the compress pass writes
(package_edit.compress_package's `texels`). Nothing moves and no record changes.

- **What stays.** Each reader's rectangle with a ring of RING texels round it, in the top mip; in each lower mip every
  texel with a kept texel under it, and one more each way (the filtering of a zoomed-out view reads past a
  rectangle's edge there too). A lightmap (DXT1) is kept and zeroed by whole 4 by 4 blocks; a mip stored larger than
  it is (a side under 4) is left as it is.
- **The guard.** A texture is touched only if every object of the map that may name it is a record the reader took.
  Only a primitive component's static lighting and a ShadowMap2D name a lighting texture: the mesh components the
  reader reads whole and the ShadowMap2Ds are its records; every other component that may hold static lighting (a
  debris or decoration mesh, a decal, a BSP model's, one the reader can't parse: may_name) whose data holds the
  texture's index as a 4-byte integer anywhere leaves it whole. So do a reader with no rectangle, a texture no
  record reads, and a mip that is not inline and uncompressed. A stray match of the index only leaves a texture
  whole, never zeroes one wrongly.
- **The check.** `check` reads a map before and after and compares every reader's rectangle and its ring, in every
  mip, texel for texel.

It changes what the file holds, not what the game loads: the textures keep their sizes, so the battle's texture
memory and the large-lightmaps warning are as before.

  python -B tools/bake/unread_texels.py <map.upk> [--check <the map after>]
"""
import argparse
import collections
from pathlib import Path
import struct
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
sys.path.insert(0, str(HERE))
import lighting_records as lighting  # noqa: E402
import lighting_size  # noqa: E402
import lightmap_fields  # noqa: E402

RING = 2                # texels kept round each reader's rectangle in the top mip
RECORD = 16             # a bulk record: flags, element count, size on disk, offset in file
# Who can name a lightmap or shadow map: in the engine only a primitive component's static lighting (a mesh's LOD
# records, a BSP model's, a decal's, a terrain's...) and a ShadowMap2D (which lighting_size.readers reads). Of the
# components, these never hold static lighting, and their data is not scanned (a brush's or a light's would only
# give stray matches):
NO_LIGHTING = ('BrushComponent', 'CylinderComponent', 'SpriteComponent', 'ArrowComponent', 'AudioComponent',
               'DynamicLightEnvironmentComponent', 'ParticleLightEnvironmentComponent', 'ParticleSystemComponent',
               'LensFlareComponent', 'SkeletalMeshComponent', 'XComMovementGridComponent', 'XComFloorComponent',
               'DrawLightRadiusComponent', 'DrawLightConeComponent', 'HeightFogComponent', 'WindDirectionalSourceComponent')
WHY = dict(unread='no record reads it', named='another object may name it', norect='a reader has no rectangle',
           stored='a mip not inline and uncompressed', format='not DXT1 or G8, or sides not powers of two')


def may_name(cls):
    """Whether an object of the class `cls` may hold static lighting, so name a lightmap or shadow map: any component
    but a light's and those of NO_LIGHTING (a material expression's name holds the word too)."""
    return ('Component' in cls and not cls.startswith('MaterialExpression') and not cls.endswith('LightComponent')
            and cls not in NO_LIGHTING)


def mips(p, k):
    """[(where its payload starts, its bytes, stored width, stored height)] of each live mip of texture `k`, or None
    when one is not inline and uncompressed (in a cache, or packed)."""
    r = p.native(k)
    lighting.bulk_meta(r)                   # the source art
    out = []
    for _ in range(r.count()):
        at = r.pos
        flags, count, size, offset = struct.unpack_from('<4i', p.data, at)
        meta = lighting.bulk_meta(r)
        width, height = r.unpack('2i')
        if meta['flags'] & 32 or not size:
            continue
        if flags != 0 or not meta['inline'] or offset != at + RECORD:
            return None
        out.append((at + RECORD, p.data[at + RECORD:at + RECORD + size], width, height))
    return out


def namers(p, textures, read):
    """{texture: {exports}}: the objects that may name each texture beside the records the reader took: every export
    of a class that may hold static lighting (may_name) but the components the reader read whole (`read`), whose
    data holds the texture's index as a little-endian 4-byte integer at any place (numpy, four alignments)."""
    wanted = np.array(sorted(textures), dtype=np.int64)
    out = collections.defaultdict(set)
    if not len(wanted):
        return out
    for i in range(1, len(p.exports) + 1):
        if i in read or not may_name(p.cls(i)):
            continue
        e = p.exports[i - 1]
        raw = p.data[e['off']:e['off'] + e['size']]
        for a in range(4):
            values = np.frombuffer(raw, dtype='<i4', offset=a, count=(len(raw) - a) // 4)
            for value in values[np.isin(values, wanted)]:
                out[int(value)].add(i)
    return out


def _halved(mask):
    h, w = max(1, mask.shape[0] // 2), max(1, mask.shape[1] // 2)
    if mask.shape[0] < 2 or mask.shape[1] < 2:
        small = mask.reshape(h, mask.shape[0] // h, w, mask.shape[1] // w).any(axis=(1, 3))
    else:
        small = mask[:h * 2, :w * 2].reshape(h, 2, w, 2).any(axis=(1, 3))
    grown = small.copy()                    # one texel more each way
    grown[1:, :] |= small[:-1, :]
    grown[:-1, :] |= small[1:, :]
    grown[:, 1:] |= small[:, :-1]
    grown[:, :-1] |= small[:, 1:]
    return grown


def keep_masks(rects, width, height, count):
    """The texels each of `count` mips keeps (bool arrays, the top `width` by `height`), for the readers' rectangles
    `rects` ((x0, y0, x1, y1), half-open, in the top mip)."""
    mask = np.zeros((height, width), bool)
    for x0, y0, x1, y1 in rects:
        mask[max(0, y0 - RING):max(0, y1 + RING), max(0, x0 - RING):max(0, x1 + RING)] = True
    out = [mask]
    for _ in range(count - 1):
        out.append(_halved(out[-1]))
    return out


def zeroed(raw, mask, width, height, fmt):
    """A mip's bytes with every texel (G8) or 4 by 4 block (DXT1) outside `mask` at zero; the bytes as they are for a
    mip stored otherwise than its mask's shape."""
    if mask.shape != (height, width):
        return raw
    if fmt == 'PF_G8' and len(raw) == width * height:
        texels = np.frombuffer(raw, np.uint8).reshape(height, width).copy()
        texels[~mask] = 0
        return texels.tobytes()
    if fmt == 'PF_DXT1' and width >= 4 and height >= 4 and width % 4 == 0 and height % 4 == 0 \
            and len(raw) == width * height // 2:
        blocks = np.frombuffer(raw, np.uint8).reshape(height // 4, width // 4, 8).copy()
        blocks[~mask.reshape(height // 4, 4, width // 4, 4).any(axis=(1, 3))] = 0
        return blocks.tobytes()
    return raw


def plan(p):
    """The new bytes of the lighting textures' mips with the texels no record reads at zero, for the map `p`
    (lighting_records.Package): ([(logical offset, bytes)] of each mip that changes, report {textures: those
    touched, whole: {why: count} of those left as they are, bytes: the bytes set to zero})."""
    passed = set()
    who = lighting_size.readers(p, passed)
    textures = [k for k in range(1, len(p.exports) + 1) if p.cls(k) in lightmap_fields.TEXTURE_CLASSES]
    read = {i for i in range(1, len(p.exports) + 1)
            if p.cls(i) in lightmap_fields.COMPONENT_CLASSES and i not in passed}
    named = namers(p, textures, read)
    edits, whole, touched, zero = [], collections.Counter(), 0, 0
    for k in textures:
        readers = who.get(k, [])
        if not readers:
            whole['unread'] += 1
            continue
        held = mips(p, k)
        if held is None:
            whole['stored'] += 1
            continue
        if named.get(k):
            whole['named'] += 1
            continue
        if any(rect is None for _, rect in readers):
            whole['norect'] += 1
            continue
        fmt = p.effective(k, 'Format')
        width, height = max(m[2] for m in held), max(m[3] for m in held)
        if fmt not in ('PF_DXT1', 'PF_G8') or width & (width - 1) or height & (height - 1):
            whole['format'] += 1
            continue
        masks = {m.shape: m for m in keep_masks([rect for _, rect in readers], width, height,
                                                max(width, height).bit_length())}
        changed = False
        for at, raw, w, h in held:
            mask = masks.get((h, w))
            new = raw if mask is None else zeroed(raw, mask, w, h, fmt)
            if new != raw:
                edits.append((at, new))
                zero += sum(1 for a, b in zip(raw, new) if a != b) if len(raw) < 64 else \
                    int(np.count_nonzero(np.frombuffer(raw, np.uint8) != np.frombuffer(new, np.uint8)))
                changed = True
        touched += changed
    return edits, dict(textures=touched, whole={WHY[k]: v for k, v in sorted(whole.items())}, bytes=zero)


def plan_file(path):
    """plan of the map at `path`."""
    return plan(lighting.Package(Path(path)))


def check(before, after):
    """Every reader's rectangle and its ring in the map `after` (lighting_records.Package) the same texels as in
    `before`, in every mip (each lower mip's rectangle the top's halved, floor and ceiling, one texel more each way;
    a DXT1 mip by the blocks it meets): {textures, mips: compared}. ValueError naming the first that differs. Read
    independently of keep_masks."""
    who = lighting_size.readers(after)
    compared = dict(textures=0, mips=0)
    for k, readers in who.items():
        name = after.name(k)
        j = before.by_name.get(name)
        a, b = mips(before, j) if j else None, mips(after, k)
        if a is None or b is None or any(rect is None for _, rect in readers):
            continue
        fmt = after.effective(k, 'Format')
        compared['textures'] += 1
        for level, ((_, old, w, h), (_, new, w2, h2)) in enumerate(zip(a, b)):
            if (w, h) != (w2, h2) or len(old) != len(new):
                raise ValueError(f'{name}: mip {level} is not the same size after')
            for _, (x0, y0, x1, y1) in readers:
                if level == 0:
                    xa, ya, xb, yb = x0 - RING, y0 - RING, x1 + RING, y1 + RING
                else:
                    s = 1 << level
                    xa, ya, xb, yb = x0 // s - 1, y0 // s - 1, -(-x1 // s) + 1, -(-y1 // s) + 1
                xa, ya, xb, yb = max(0, xa), max(0, ya), min(w, xb), min(h, yb)
                if xa >= xb or ya >= yb:
                    continue
                if fmt == 'PF_G8' and len(old) == w * h:
                    ta = np.frombuffer(old, np.uint8).reshape(h, w)[ya:yb, xa:xb]
                    tb = np.frombuffer(new, np.uint8).reshape(h, w)[ya:yb, xa:xb]
                elif fmt == 'PF_DXT1' and w >= 4 and h >= 4 and len(old) == w * h // 2:
                    ta = np.frombuffer(old, np.uint8).reshape(h // 4, w // 4, 8)[ya // 4:-(-yb // 4), xa // 4:-(-xb // 4)]
                    tb = np.frombuffer(new, np.uint8).reshape(h // 4, w // 4, 8)[ya // 4:-(-yb // 4), xa // 4:-(-xb // 4)]
                else:
                    ta, tb = old, new
                if not np.array_equal(ta, tb):
                    raise ValueError(f'{name}: mip {level} differs inside a reader\'s rectangle or its ring')
            compared['mips'] += 1
    return compared


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('map', type=Path)
    ap.add_argument('--check', type=Path, help='the map after the pass: every reader\'s rectangle the same')
    args = ap.parse_args()
    if args.check:
        print(check(lighting.Package(args.map), lighting.Package(args.check)))
        return 0
    edits, report = plan_file(args.map)
    print('%d mips of %d textures change, %d bytes set to zero; left whole: %s'
          % (len(edits), report['textures'], report['bytes'], report['whole']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
