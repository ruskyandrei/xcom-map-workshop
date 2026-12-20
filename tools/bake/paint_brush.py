"""Deterministic brush variation and spacing in the saved surface frame."""
import math

import numpy as np

FRAME = (0, 0, 1, 1)


def radius(stroke):
    """Outer reach of a turned footprint, including the largest possible variation."""
    size = stroke['size']
    reach = math.hypot(*size) if stroke['shape'] == 'rectangle' else max(size)
    return reach * .5 * (1 + .5 * stroke.get('variation', {}).get('amount', 0))


def jitter(stroke):
    return min(stroke['size']) * .5 * stroke.get('scatter', {}).get('jitter', 0)


def noise(seed, i, j):
    """Two signed lattice indices to a value between -1 and 1, using 32-bit arithmetic."""
    a = np.asarray(i).astype(np.uint32)
    b = np.asarray(j).astype(np.uint32)
    with np.errstate(over='ignore'):
        h = np.uint32(seed) ^ (a * np.uint32(0x1F123BB5)) ^ (b * np.uint32(0x5F356495))
        h = (h ^ (h >> np.uint32(16))) * np.uint32(0x7FEB352D)
        h = (h ^ (h >> np.uint32(15))) * np.uint32(0x846CA68B)
        return (h ^ (h >> np.uint32(16))).astype(np.float64) * (2 / 4294967295) - 1


def scale(stroke, xy):
    """Smooth interpolation of seeded values. A mirror carries both the lattice and the brush."""
    v = stroke['variation']
    ox, oy, sx, sy = stroke.get('frame', FRAME)
    x, y = ((xy - (ox, oy)) * (sx, sy) / v['size']).T
    i, j = np.floor(x), np.floor(y)
    u, w = x - i, y - j
    u, w = u*u*(3-2*u), w*w*(3-2*w)
    seed = stroke['seed']
    a = noise(seed, i, j) * (1 - u) + noise(seed, i + 1, j) * u
    b = noise(seed, i, j + 1) * (1 - u) + noise(seed, i + 1, j + 1) * u
    return 1 + .5 * v['amount'] * (a * (1 - w) + b * w)


def _spacing(stroke):
    scatter = stroke['scatter']
    offset, spacing = scatter['offset'], scatter['spacing']
    first = math.ceil(offset / spacing)
    for path in stroke['paths']:
        pts = np.asarray(path, dtype=np.float64)
        distances = np.hypot(*np.diff(pts, axis=0).T)
        arc = np.concatenate(([0.0], np.cumsum(distances)))
        last = math.floor((offset + arc[-1]) / spacing)
        yield pts, arc, first, last


def count(stroke):
    """Count dabs before expanding a continuous path into samples."""
    return sum(last - first + 1 for _, _, first, last in _spacing(stroke))


def dabs(stroke):
    """Equidistant points on each subpath, including a single press at offset zero."""
    s = stroke['scatter']
    shift = np.asarray(stroke.get('frame', FRAME)[2:]) * jitter(stroke)
    result = []
    for index, (pts, arc, first, last) in enumerate(_spacing(stroke)):
        k = np.arange(first, last + 1, dtype=np.int64)
        at = k * s['spacing'] - s['offset']
        xy = np.column_stack([np.interp(at, arc, axis) for axis in pts.T])
        if s['jitter']:
            seed = stroke['seed'] ^ index
            xy += np.column_stack((noise(seed, k, 0), noise(seed, k, 1))) * shift
        result.append(xy)
    return np.concatenate(result)
