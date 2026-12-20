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

import paint_brush

GROUP = 12
MAX_WORK = 64_000_000         # complete segment tests in overlapping groups, per surface
MAX_SCAN = 64_000_000         # samples visited along the narrower axis of the query
MAX_VISITS = 64_000_000       # composing weights, including replays on smoothing sites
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
        self.stroke = stroke
        self.rectangle = stroke['shape'] == 'rectangle'
        self.variation = stroke.get('variation')
        self.rx, self.ry = (n / 2 for n in stroke['size'])
        radians = math.radians(stroke['turn'] % 360)
        self.c, self.s = math.cos(radians), math.sin(radians)
        if 'scatter' in stroke:
            a = b = paint_brush.dabs(stroke)
        else:
            a, b = _segments(stroke['paths'])
        self.count = len(a)
        self.group = min(GROUP, max(1, len(a)))
        # The last group's padding repeats its own last segment. Taking the minimum distance
        # gives it exactly the same influence as one copy.
        if len(a) % self.group:
            pad = self.group - len(a) % self.group
            a = np.concatenate((a, np.repeat(a[-1:], pad, axis=0)))
            b = np.concatenate((b, np.repeat(b[-1:], pad, axis=0)))
        self.a, self.b = (v.reshape(-1, self.group, 2) for v in (a, b))
        radius = self.radius = paint_brush.radius(stroke)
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
            h.update(np.asarray((self.rx, self.ry, self.s, self.c, self.strength, self.hardness, self.rectangle),
                                dtype=np.float64))
            if self.variation:
                h.update(np.asarray((self.stroke['seed'], self.variation['amount'], self.variation['size'],
                                     *self.stroke.get('frame', paint_brush.FRAME)), dtype=np.float64))
        return h.digest()

    def spans(self, axis, values):
        """Half-open sample ranges in a sorted coordinate array."""
        lo = np.searchsorted(values, self.box[:, axis])
        hi = np.searchsorted(values, self.box[:, axis + 2], side='right')
        return lo, np.maximum(0, hi - lo)

    def distances(self, ids, points):
        """Squared distances. Transform relative to the query just as surface_paint.coverage does."""
        return self.squared(self.a[ids], self.b[ids], points[:, 0:1], points[:, 1:2]).min(axis=1)

    def squared(self, a, b, x, y):
        """Broadcast either a group of segments over points, or one segment over a grid."""
        def local(p):
            dx, dy = p[..., 0] - x, p[..., 1] - y
            return (self.c * dx + self.s * dy) / self.rx, (self.c * dy - self.s * dx) / self.ry

        u, v = local(a)
        du, dv = local(b)
        du -= u
        dv -= v
        if self.rectangle:
            # In the rotated L1 frame the minimum lies at the zero of the coordinate
            # with larger absolute slope (or at an endpoint).
            sign = np.where(du * dv >= 0, 1.0, -1.0)
            den = du + sign * dv
            t = np.divide(-(u + sign * v), den, out=np.zeros_like(u), where=den != 0)
            np.clip(t, 0, 1, out=t)
            return np.maximum(np.abs(u + t * du), np.abs(v + t * dv)) ** 2
        length = du * du + dv * dv
        t = -(du * u + dv * v)
        np.divide(t, length, out=t, where=length != 0)
        np.clip(t, 0, 1, out=t)
        u += t * du
        v += t * dv
        return u * u + v * v

    def amount(self, best, xy):
        distance = np.sqrt(best)
        if self.variation:
            distance /= paint_brush.scale(self.stroke, xy)
        h = self.hardness
        if h == 1:
            return (distance <= 1) * self.strength
        t = np.clip((distance - h) / (1 - h), 0, 1)
        return self.strength * (1 - t * t * (3 - 2 * t))


def check_work(count):
    if count > MAX_WORK:
        raise ValueError('Surface paint exceeds %d local segment evaluations. Split this dense area across patches.'
                         % MAX_WORK)


def check_visits(count):
    if count > MAX_VISITS:
        raise ValueError('Surface paint exceeds %d sample updates. Use smaller patches or fewer strokes.'
                         % MAX_VISITS)


class _Work:
    """One limit across all sample sets, including reverse and forward smoothing passes."""
    def __init__(self):
        self.work = self.scan = 0


class _Samples:
    def __init__(self, xy, clips, budget=None):
        self.xy = xy
        self.clips = clips
        self.order = [np.argsort(xy[:, k], kind='stable') for k in range(2)]
        self.sorted = [xy[self.order[k], k] for k in range(2)]
        self.budget = budget or _Work()

    def groups(self, sweep):
        """Choose the axis with fewer candidates and enumerate bounded batches of group ranges."""
        if not len(sweep.box):
            return
        spans = [sweep.spans(k, self.sorted[k]) for k in range(2)]
        axis = int(spans[1][1].sum() < spans[0][1].sum())
        lo, sizes = spans[axis]
        ends = np.cumsum(sizes)
        starts = ends - sizes
        self.budget.scan += ends[-1]
        if self.budget.scan > MAX_SCAN:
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
            self.budget.work += len(index) * sweep.group
            check_work(self.budget.work)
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
            inner = h * (1 - .5 * (sweep.variation or {}).get('amount', 0))
            best[index[u * u + v * v <= inner * inner]] = 0
            keep = best[index] > inner * inner
            ids, index = ids[keep], index[keep]
            for i in range(0, len(index), batch):
                selected = index[i:i + batch]
                distance = sweep.distances(ids[i:i + batch], self.xy[selected])
                np.minimum.at(best, selected, distance)
        return sweep.amount(best, self.xy)


class _Raster:
    """Evaluate a regular strip directly. No sorting, repeated point lists or segment-group padding."""
    def __init__(self, xy, width, work):
        self.xy, self.budget = xy, work
        self.x, self.y = xy[:width, 0], xy[::width, 1]

    def coverage(self, sweep):
        if sweep.fill:
            a, b, c, d = sweep.clip
            x, y = self.xy.T
            return ((x >= a) & (y >= b) & (x <= c) & (y <= d)).astype(np.float64)
        a, b = (p.reshape(-1, 2)[:sweep.count] for p in (sweep.a, sweep.b))
        low = np.maximum(np.minimum(a, b)-sweep.radius, sweep.clip[:2])
        high = np.minimum(np.maximum(a, b)+sweep.radius, sweep.clip[2:])
        left, top = np.searchsorted(self.x, low[:, 0]), np.searchsorted(self.y, low[:, 1])
        right, bottom = np.searchsorted(self.x, high[:, 0], 'right'), np.searchsorted(self.y, high[:, 1], 'right')
        use = np.flatnonzero((left < right) & (top < bottom))
        self.budget.work += (right[use]-left[use]) @ (bottom[use]-top[use])
        check_work(self.budget.work)
        best = np.full((len(self.y), len(self.x)), np.inf)
        for i in use:
            u, v = slice(left[i], right[i]), slice(top[i], bottom[i])
            distance = sweep.squared(a[i], b[i], self.x[None, u], self.y[v, None])
            np.minimum(best[v, u], distance, out=best[v, u])
        return sweep.amount(best.ravel(), self.xy)


def preflight(sweeps, xy):
    """Count candidates on an irregular surface only when the dense upper bound is too large."""
    check_visits(len(xy) * len(sweeps))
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


def _signature(xy, clips):
    signature = hashlib.sha256(xy)
    if clips is not None:
        signature.update(np.ascontiguousarray(clips))
    return signature.digest()


def _cached(points, signature, sweep):
    key = (signature, sweep.key(), len(points.xy))
    with _lock:
        a = _cache.get(key)
        if a is not None:
            _cache.move_to_end(key)
    if a is None:
        a = points.coverage(sweep)
        _remember(key, a)
    return a


def coverage(stroke, x, y):
    """Coverage of one resolved stroke at a single query point."""
    return float(_Samples(np.array([[x, y]], dtype=np.float64), None).coverage(Sweep(stroke))[0])


def _prepare(strokes, sweeps, xy, clips, work):
    import paint_smooth
    plans = {}
    budget, inputs = paint_smooth.MAX_SITES, paint_smooth.MAX_INPUTS
    visits = smooth = 0
    check_visits(len(strokes) * len(xy))
    for i in range(len(strokes) - 1, -1, -1):
        visits += len(xy) * (1 + len(sweeps[i].excluded))
        check_visits(visits)
        if strokes[i]['op'] != 'smooth':
            continue
        smooth += len(xy)
        if smooth > paint_smooth.MAX_VISITS:
            raise ValueError('Surface smoothing exceeds %d sample visits. Use fewer smoothing passes.'
                             % paint_smooth.MAX_VISITS)
        amount = _cached(_Samples(xy, clips, work), _signature(xy, clips), sweeps[i])
        active = np.count_nonzero(amount)
        if not active:
            continue
        inputs -= active
        if inputs < 0:
            raise ValueError('Surface smoothing exceeds %d affected samples. Reduce its overlap or pass count.'
                             % paint_smooth.MAX_INPUTS)
        plan = plans[i] = paint_smooth.Pass(strokes[i], xy, amount, budget)
        budget -= len(plan.xy)
        check_visits(visits + (len(xy) + len(plan.xy)) * i)
        xy = np.concatenate((xy, plan.xy))
        if clips is not None:
            clips = np.concatenate((clips, plan.xy))
    return plans, xy, clips


def weights(strokes, xy, clips=None, sweeps=None, channels=None, width=None):
    """Column zero is the unpainted surface. A baked page needs only the layers it touches.
    Native columns remain Original, Earth, Grass and Leaves. At duplicated clip seams clips
    specifies which region each copy of a boundary vertex belongs to."""
    texture = channels is not None
    if not texture:
        channels = dict(original=0, earth=1, grass=2, leaves=3)
    xy = np.ascontiguousarray(xy, dtype=np.float64).reshape(-1, 2)
    strokes = tuple(strokes)
    check_visits(len(strokes) * len(xy))
    sweeps = sweeps if sweeps is not None else list(map(Sweep, strokes))
    work = _Work()
    plans, xy, clips = _prepare(strokes, sweeps, xy, clips, work)
    points = None
    if texture and len(xy) * len(channels) > 16_777_216:
        raise ValueError('Too many layers overlap these smooth brush samples. Increase smoothing spacing.')
    values = np.zeros((len(xy), len(channels)), dtype=np.float64)
    if texture and not plans:
        # Accumulate top-down when no smoothing needs intermediate weights. Only one
        # material column changes per operation even on pages with many different layers.
        remaining = np.ones(len(xy), dtype=np.float64)
        if strokes:
            points = _Raster(xy, width, work) if width else _Samples(xy, clips, work)
            signature = _signature(xy, clips)
            for stroke, sweep in reversed(list(zip(strokes, sweeps))):
                amount = _cached(points, signature, sweep)
                channel = channels[stroke['layer']] if 'layer' in stroke else 0
                values[:, channel] += remaining * amount
                remaining *= 1 - amount
                if not np.any(remaining):
                    break
        values[:, 0] += remaining
        return values
    values[:, 0] = 1
    for i, (stroke, sweep) in enumerate(zip(strokes, sweeps)):
        if stroke['op'] == 'smooth':
            if i in plans:
                values = plans[i].apply(values)
                xy = xy[:len(values)]
                if clips is not None:
                    clips = clips[:len(values)]
                points = None
            continue
        if points is None:
            points = _Samples(xy, clips, work)
            signature = _signature(xy, clips)
        amount = _cached(points, signature, sweep)
        values *= (1 - amount[:, None])
        channel = channels[stroke['layer']] if 'layer' in stroke else 0
        values[:, channel] += amount
    return values


def channels(strokes, xy, original=(255, 0), leaves=None, clips=None, sweeps=None):
    """Sample red and green, preserving unbound green on a two-layer palette."""
    w = weights(strokes, xy, clips, sweeps)
    red = (w[:, 0] + w[:, 3]) * original[0] + w[:, 2] * 255
    green = np.full(len(red), original[1], dtype=np.float64)
    if leaves or (leaves is None and any(s.get('layer') == 'leaves' for s in strokes)):
        green = w[:, 0] * original[1] + w[:, 3] * 255
    return np.floor(np.column_stack((red, green)) + .5).astype(np.uint8)


def red(strokes, xy, clips=None, sweeps=None):
    """Red-only sampling for the original GroundForest palette."""
    return channels(strokes, xy, clips=clips, sweeps=sweeps)[:, 0]


def wear(strokes, xy, original, target):
    """One editable layer over the effective per-vertex colours of a damaged surface."""
    mapped = [dict(s, layer='earth') if 'layer' in s else s for s in strokes]
    w = weights(mapped, xy)
    return np.floor(w[:, 0] * original + w[:, 1] * target + .5).astype(np.uint8)
