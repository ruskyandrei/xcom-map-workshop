"""Keep both bilinear taps identical across ground pages, down to the last compressed mip.

At 128 and above a gutter overlaps a whole number of DXT blocks. Below that, adjacent
edges must share a fitted palette. At low resolutions the sampler wraps across a page.
Link both ends in this case and form groups transitively, including four-way junctions.
"""
from collections import defaultdict

import numpy as np

import dxt1
import dxt5
import material_make
from model_slots import to_srgb


def _groups(pairs):
    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in pairs:
        parent.setdefault(a, a)
        parent.setdefault(b, b)
        parent[find(a)] = find(b)
    result = defaultdict(list)
    for item in parent:
        result[find(item)].append(item)
    return list(result.values())


def _pairs(nx, ny, n):
    # At 64 there are two common samples, at 32 only the pixel centre.
    shared = [(-2, 0), (-1, 1)] if n == 64 else [(-1, 0)] if n == 32 else [(-1, 0), (0, -1)]
    for i in range(nx * ny):
        for k in range(n):
            for a, b in shared:
                if i % nx + 1 < nx:
                    yield (i, k, a % n), (i + 1, k, b % n)
                if i + nx < nx * ny:
                    yield (i, a % n, k), (i + nx, b % n, k)


def _border(images, nx, ny, shared=None):
    n = images[0].shape[0]
    if n > 64:
        width = n // 32
        for i, im in enumerate(images):
            if i % nx:
                im[:, :width] = images[i-1][:, -width:]
            if i >= nx:
                im[:width] = images[i-nx][-width:]
        return []
    pairs = list(_pairs(nx, ny, n))
    if shared:
        # Repeated normals have one edge, even if their paint colours or surrounding
        # pages differ. Fit that edge with ALL its neighbours, including wrap taps.
        pairs = [((shared[i], y, x), (shared[j], v, u)) for (i, y, x), (j, v, u) in pairs]
    for group in _groups(pairs):
        value = np.mean([images[i][y, x] for i, y, x in group], axis=0)
        for i, y, x in group:
            images[i][y, x] = value

    def block(v):
        p, y, x = v
        return p, y//4, x//4

    return _groups((block(a), block(b)) for a, b in pairs)


def _encode(images, groups, pool):
    blobs = dxt1.encode_mips(images, pool)
    if not groups:
        return blobs
    blocks = np.stack([dxt1.image_blocks(im) for im in images])
    packed = np.stack([np.frombuffer(b, dtype='<u4') for b in blobs]).reshape(*blocks.shape[:3], 2)
    by_size = defaultdict(list)
    for group in groups:
        by_size[len(group)].append(group)
    for size, batch in by_size.items():
        indices = tuple(np.asarray(batch).transpose(2, 0, 1))
        data = dxt1.encode_linked_blocks(blocks[indices])
        packed[indices] = np.frombuffer(data, dtype='<u4').reshape(len(batch), size, 2)
    return [b.tobytes() for b in packed]


def encode(role, tops, nx, ny, pool=None, shared=None):
    """One complete material_make-format chain per page, colour and mask halved in linear light."""
    chains = [[] for _ in tops]
    images = [np.array(t, dtype=np.float32, copy=True) for t in tops]
    while True:
        groups = _border(images, nx, ny, shared)
        codes = [dxt5.pad(material_make._unit(im) if role == 'Normal' else to_srgb(im)) for im in images]
        side = codes[0].shape[0]
        for chain, blob in zip(chains, _encode(codes, groups, pool)):
            chain.append((side, side, blob))
        if len(images[0]) == 1:
            return [chains[i] for i in shared] if shared else chains
        images = [material_make._halve(im) for im in images]


def _same_normals(chains, small):
    """Find equal normal fields before fitting the neighbour-dependent tail.

    Only merge when both the complete high-resolution DXT output and the input
    to the remaining mips match. A common source name or a similar average is
    insufficient. In particular, retain different mapping phases and tangents.
    """
    first = {}
    shared = []
    for i, (page, low) in enumerate(zip(chains, small)):
        if page is None:
            shared.append(i)
            continue
        key = tuple(blob for _, _, blob in page['Normal']) + (low.tobytes(),)
        shared.append(first.setdefault(key, i))
    return shared if len(first) < sum(p is not None for p in chains) else None


def stream(fields, roles, nx, ny, pool=None, *, keep=None):
    """Compress high mips as each page arrives. Keep only the shared strips and small mips.

    At 128 and above a whole number of blocks overlap. Use the same left-then-above
    convention as _border. Lower levels need the entire grid to fit shared block palettes.
    Even pages skipped by keep(index) supply strips and input to their neighbours' mip fits.
    """
    above, left = {}, {}
    small = {role: [] for role in roles}
    chains = []
    for index, field in enumerate(fields):
        col = index % nx
        page = {} if keep is None or keep(index) else None
        for role in roles:
            im = np.asarray(field[role], dtype=np.float32)
            codes = []
            while len(im) > 64:
                n = len(im)
                width = n // 32
                if col:
                    im[:, :width] = left[role, n]
                if index >= nx:
                    im[:width] = above[role, n, col]
                left[role, n] = im[:, -width:].copy()
                above[role, n, col] = im[-width:].copy()
                if page is not None:
                    codes.append(dxt5.pad(material_make._unit(im) if role == 'Normal' else to_srgb(im)))
                im = material_make._halve(im)
            small[role].append(im)
            if page is not None:
                page[role] = [(len(c), len(c), blob) for c, blob in zip(codes, dxt1.encode_mips(codes, pool))]
        chains.append(page)
    if len(chains) != nx * ny:
        raise ValueError('The number of ground textures differs from the page grid.')
    if all(page is None for page in chains):
        return chains
    for role in roles:
        images = small.pop(role)
        shared = _same_normals(chains, images) if role == 'Normal' else None
        for page, tail in zip(chains, encode(role, images, nx, ny, pool, shared)):
            if page is not None:
                page[role].extend(tail)
    return chains
