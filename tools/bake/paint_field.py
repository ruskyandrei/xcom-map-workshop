"""Sample ordered surface paint at many points with the scalar evaluator's swept ellipse rule.

Group consecutive segments, retaining their exact end points. For each group intersect a
brush-expanded rectangle with sorted samples. Only points in the intersection need a distance
test. The full-strength disk at the first end point can settle some of those immediately.
"""
from collections import OrderedDict
import hashlib
import math
import threading

import numpy as np

GROUP = 12
MAX_WORK = 64_000_000         # complete segment tests in overlapping groups, per surface
MAX_SCAN = 64_000_000         # samples visited along the narrower axis of the query
BATCH = 65_536                # point/segment pairs per distance array
CACHE_BYTES = 32 << 20
_lock = threading.Lock()
_cache = OrderedDict()
_used = 0


def _segments(paths):
    """Start and end of each segment. One point is a degenerate segment. Never join two paths."""
    if len(paths) == 1:
        p = np.asarray(paths[0], dtype=np.float64)
        return (p, p) if len(p) == 1 else (p[:-1], p[1:])
    lengths = np.fromiter(map(len, paths), dtype=np.intp)
    starts = np.cumsum(lengths) - lengths
    p = np.asarray([v for path in paths for v in path], dtype=np.float64)
    take = np.ones(len(p), dtype=bool)
    take[(starts + lengths - 1)[lengths > 1]] = False
    end = np.arange(1, len(p) + 1)
    single = starts[lengths == 1]
    end[single] = single
    return p[take], p[end[take]]


class Sweep:
    """A stroke in blocks of segments, with one brush frame and the saved clip."""
    def __init__(self, stroke):
        self.clip = stroke['clip']['bounds']
        self.excluded = stroke['clip'].get('excluded', ())
        self.strength = stroke.get('strength', 1)
        self.hardness = stroke.get('hardness', 0)
        self.fill = stroke['op'] == 'fill'
        self.group = 1
        if self.fill:
            self.box = np.asarray([self.clip], dtype=np.float64)
            return
        self.rx, self.ry = (n / 2 for n in stroke['size'])
        radians = math.radians(stroke['turn'] % 360)
        self.c, self.s = math.cos(radians), math.sin(radians)
        a, b = _segments(stroke['paths'])
        self.group = min(GROUP, len(a))
        # The last group's padding repeats its own last segment. Taking the minimum distance
        # gives it exactly the same influence as one copy.
        if len(a) % self.group:
            pad = self.group - len(a) % self.group
            a = np.concatenate((a, np.repeat(a[-1:], pad, axis=0)))
            b = np.concatenate((b, np.repeat(b[-1:], pad, axis=0)))
        self.a, self.b = (v.reshape(-1, self.group, 2) for v in (a, b))
        radius = max(self.rx, self.ry)
        low = np.minimum(self.a.min(axis=1), self.b.min(axis=1)) - radius
        high = np.maximum(self.a.max(axis=1), self.b.max(axis=1)) + radius
        self.box = np.column_stack((np.maximum(low, self.clip[:2]), np.minimum(high, self.clip[2:])))

    def key(self):
        """Coverage depends only on this footprint. Exclude layer and application order."""
        h = hashlib.sha256(self.box)
        h.update(np.asarray(self.clip, dtype=np.float64))
        h.update(np.asarray(self.excluded, dtype=np.float64))
        if not self.fill:
            h.update(self.a)
            h.update(self.b)
            h.update(np.asarray((self.rx, self.ry, self.s, self.c, self.strength, self.hardness), dtype=np.float64))
        return h.digest()

    def spans(self, axis, values):
        """Half-open sample ranges in a sorted coordinate array."""
        lo = np.searchsorted(values, self.box[:, axis])
        hi = np.searchsorted(values, self.box[:, axis + 2], side='right')
        return lo, np.maximum(0, hi - lo)

    def distances(self, ids, points):
        """Squared distances. Transform relative to the query just as surface_paint.coverage does."""
        def local(p):
            dx, dy = p[:, :, 0] - points[:, 0:1], p[:, :, 1] - points[:, 1:2]
            return (self.c * dx + self.s * dy) / self.rx, (self.c * dy - self.s * dx) / self.ry

        u, v = local(self.a[ids])
        du, dv = local(self.b[ids])
        du -= u
        dv -= v
        length = du * du + dv * dv
        t = -(du * u + dv * v)
        np.divide(t, length, out=t, where=length != 0)
        np.clip(t, 0, 1, out=t)
        u += t * du
        v += t * dv
        return (u * u + v * v).min(axis=1)


def check_work(count):
    if count > MAX_WORK:
        raise ValueError('Surface paint exceeds %d local segment evaluations. Split this dense area across patches.'
                         % MAX_WORK)


class _Samples:
    def __init__(self, xy, clips):
        self.xy = xy
        self.clips = clips
        self.order = [np.argsort(xy[:, k], kind='stable') for k in range(2)]
        self.sorted = [xy[self.order[k], k] for k in range(2)]
        self.work = self.scan = 0

    def groups(self, sweep):
        """Choose the axis with fewer candidates and enumerate bounded batches of group ranges."""
        spans = [sweep.spans(k, self.sorted[k]) for k in range(2)]
        axis = int(spans[1][1].sum() < spans[0][1].sum())
        lo, sizes = spans[axis]
        ends = np.cumsum(sizes)
        starts = ends - sizes
        self.scan += ends[-1]
        if self.scan > MAX_SCAN:
            raise ValueError('Too many overlapping brush ranges. Split the dense area across patches.')
        for start in range(0, ends[-1], 256_000):
            offsets = np.arange(start, min(start + 256_000, ends[-1]))
            group = np.searchsorted(ends, offsets, side='right')
            index = self.order[axis][lo[group] + offsets - starts[group]]
            coord = self.xy[index, 1 - axis]
            mask = (coord >= sweep.box[group, 1 - axis]) & (coord <= sweep.box[group, 3 - axis])
            if self.clips is not None:
                x, y = self.clips[index].T
                a, b, c, d = sweep.clip
                mask &= (x >= a) & (y >= b) & (x <= c) & (y <= d)
            group, index = group[mask], index[mask]
            self.work += len(index) * sweep.group
            check_work(self.work)
            yield group, index

    def coverage(self, sweep):
        result = self._coverage(sweep)
        # Keep the edges that belong to adjacent live starter blocks.
        for a, b, c, d in sweep.excluded:
            start, stop = np.searchsorted(self.sorted[0], (a, c))
            if stop > start:
                index = self.order[0][start:stop]
                x, y = self.xy[index].T
                result[index[(x > a) & (y > b) & (y < d)]] = 0
        return result

    def _coverage(self, sweep):
        if sweep.fill:
            a, b, c, d = sweep.clip
            x, y = (self.xy if self.clips is None else self.clips).T
            return ((x >= a) & (y >= b) & (x <= c) & (y <= d)).astype(np.float64)
        best = np.full(len(self.xy), np.inf)
        h = sweep.hardness
        batch = BATCH // sweep.group
        for ids, index in self.groups(sweep):
            # One end point inside the full-strength radius settles this sample for every
            # segment in the stroke. Do the test before allocating the full distance arrays.
            dx, dy = (sweep.a[ids, 0] - self.xy[index]).T
            u = (sweep.c * dx + sweep.s * dy) / sweep.rx
            v = (sweep.c * dy - sweep.s * dx) / sweep.ry
            best[index[u * u + v * v <= h * h]] = 0
            keep = best[index] > h * h
            ids, index = ids[keep], index[keep]
            for i in range(0, len(index), batch):
                selected = index[i:i + batch]
                distance = sweep.distances(ids[i:i + batch], self.xy[selected])
                np.minimum.at(best, selected, distance)
        if h == 1:
            return (best <= 1) * sweep.strength
        t = np.clip((np.sqrt(best) - h) / (1 - h), 0, 1)
        return sweep.strength * (1 - t * t * (3 - 2 * t))


def preflight(sweeps, xy):
    """Count candidates on an irregular surface only when the dense upper bound is too large."""
    if len(xy) * sum(len(s.box) * s.group for s in sweeps) <= min(MAX_SCAN, MAX_WORK):
        return
    probe = _Samples(xy, None)
    for sweep in sweeps:
        for _ in probe.groups(sweep):
            pass


def _remember(key, value):
    global _used
    with _lock:
        if key in _cache or value.nbytes > CACHE_BYTES:
            return
        _cache[key] = value
        _used += value.nbytes
        while _used > CACHE_BYTES or len(_cache) > 256:
            _used -= _cache.popitem(last=False)[1].nbytes


def red(strokes, xy, clips=None, sweeps=None):
    """Native ground red for ordered strokes on an N×2 array. On a duplicated clip seam,
    clips holds a point just inside each copy's region to decide which strokes reach it."""
    xy = np.ascontiguousarray(xy, dtype=np.float64)
    strokes = tuple(strokes)
    points = _Samples(xy, clips)
    signature = hashlib.sha256(xy)
    if clips is not None:
        signature.update(np.ascontiguousarray(clips))
    original, grass = np.ones(len(xy)), np.zeros(len(xy))
    for stroke, sweep in zip(strokes, sweeps if sweeps is not None else map(Sweep, strokes)):
        key = (signature.digest(), sweep.key(), len(xy))
        with _lock:
            a = _cache.get(key)
            if a is not None:
                _cache.move_to_end(key)
        if a is None:
            a = points.coverage(sweep)
            _remember(key, a)
        rest = 1 - a
        original *= rest
        grass *= rest
        if stroke['op'] == 'erase':
            original += a
        elif stroke['layer'] == 'grass':
            grass += a
    return np.floor(original * 255 + grass * 255 + .5).astype(np.uint8)
