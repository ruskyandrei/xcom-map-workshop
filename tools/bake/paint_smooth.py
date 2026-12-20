"""Freeze the pre-stroke weights needed by a smoothing pass.

Follow smoothing passes in reverse to collect their lattice taps. During forward replay
the extra samples for one pass are discarded immediately after that pass consumes them.
This avoids recursively evaluating a whole history at each neighbouring location.
"""
import numpy as np

MAX_SITES = 262_144
# A pass retains weights for each affected input as well as a new set of lattice sites.
# Successive overlapping passes can keep reusing earlier sites. Count that work separately.
MAX_INPUTS = 524_288
MAX_VISITS = 4_194_304
OFFSETS = np.array([(x, y) for y in (-1, 0, 1) for x in (-1, 0, 1)], dtype=np.int32)
KERNEL = np.array([1, 2, 1, 2, 4, 2, 1, 2, 1], dtype=np.float64)


def _unique(keys):
    """Integer lattice pairs, independent of floating point roundoff at shared corners."""
    packed = np.ascontiguousarray(keys.reshape(-1, 2), dtype=np.int32).view(np.int64).ravel()
    values, inverse = np.unique(packed, return_inverse=True)
    return values.view(np.int32).reshape(-1, 2), inverse.reshape(keys.shape[:-1])


def _allowed(clip, xy):
    a, b, c, d = clip['bounds']
    x, y = xy.T
    keep = (x >= a) & (y >= b) & (x <= c) & (y <= d)
    for a, b, c, d in clip.get('excluded', ()):
        keep &= ~((x > a) & (y > b) & (x < c) & (y < d))
    return keep


def _normalize(w):
    total = w.sum(axis=1, keepdims=True)
    np.divide(w, total, out=w, where=total > 0)
    return total.ravel() > 0


class Pass:
    def __init__(self, stroke, xy, coverage, budget):
        self.keep = len(xy)
        self.active = np.flatnonzero(coverage)
        self.amount = coverage[self.active, None]
        origin = stroke.get('frame', (0, 0))[:2]
        spacing = stroke['spacing']
        local = (xy[self.active] - origin) / spacing
        floor = np.floor(local).astype(np.int32)
        u, v = (local - floor).T
        self.blend = np.column_stack(((1-u)*(1-v), u*(1-v), (1-u)*v, u*v))
        nodes, self.lookup = _unique(floor[:, None] + [[0, 0], [1, 0], [0, 1], [1, 1]])
        if len(nodes) > budget:
            raise ValueError('Surface smoothing exceeds %d lattice sites. Increase spacing or reduce the brush.'
                             % MAX_SITES)
        taps, self.neighbours = _unique(nodes[:, None] + OFFSETS)
        if len(taps) > budget:
            raise ValueError('Surface smoothing exceeds %d lattice sites. Increase spacing or reduce the brush.'
                             % MAX_SITES)
        self.xy = taps * spacing + origin
        keep = _allowed(stroke['clip'], self.xy)
        self.kernel = keep[self.neighbours] * KERNEL
        valid = _normalize(self.kernel) & keep[self.neighbours[:, 4]]
        self.blend *= valid[self.lookup]
        self.amount *= _normalize(self.blend)[:, None]

    def apply(self, values):
        taps = values[self.keep:]
        result = values[:self.keep]
        for channel in range(result.shape[1]):
            means = (taps[:, channel][self.neighbours] * self.kernel).sum(axis=1)
            filtered = (means[self.lookup] * self.blend).sum(axis=1)
            prev = result[self.active, channel]
            result[self.active, channel] = prev + self.amount[:, 0] * (filtered - prev)
        return result
