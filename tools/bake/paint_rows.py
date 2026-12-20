"""Sparse refinement for a large painted top.

Build only the intervals reached in each horizontal strip. Every strip shares its boundary
vertices with both neighbours. A centre fan includes extra cuts from either neighbour, avoiding
T-junctions without extending a narrow mark's cuts across the entire patch.
"""
import numpy as np

MAX_SPANS = 2_000_000


def _ranges(sweep, xs, ys, remaining):
    """Bound a swept segment within each row by clipping it against that row plus its radius."""
    if sweep.fill:
        return
    a, b = sweep.a.reshape(-1, 2), sweep.b.reshape(-1, 2)
    r = sweep.radius
    x0, x1 = np.minimum(a[:, 0], b[:, 0]) - r, np.maximum(a[:, 0], b[:, 0]) + r
    y0, y1 = np.minimum(a[:, 1], b[:, 1]), np.maximum(a[:, 1], b[:, 1])
    lo = np.maximum(0, np.searchsorted(ys, y0 - r) - 1)
    hi = np.minimum(len(ys) - 1, np.searchsorted(ys, y1 + r, side='right'))
    count = np.where((x1 >= xs[0]) & (x0 <= xs[-1]), np.maximum(0, hi - lo), 0)
    if count.sum() > remaining:
        raise ValueError('Too many rows in a painted patch. Split the long paths across smaller patches.')
    segments = np.repeat(np.arange(len(a)), count)
    if not len(segments):
        return
    rows = lo[segments] + np.arange(len(segments)) - (np.cumsum(count) - count)[segments]
    start = y0[segments]
    height = y1[segments] - start
    xa = np.where(a[:, 1] <= b[:, 1], a[:, 0], b[:, 0])[segments]
    xb = np.where(a[:, 1] <= b[:, 1], b[:, 0], a[:, 0])[segments]
    first = np.divide(ys[rows] - r - start, height, out=np.zeros_like(start), where=height > 0)
    last = np.divide(ys[rows + 1] + r - start, height, out=np.ones_like(start), where=height > 0)
    left = xa + (xb - xa) * np.clip(first, 0, 1)
    right = xa + (xb - xa) * np.clip(last, 0, 1)
    begin = np.maximum(0, np.searchsorted(xs, np.minimum(left, right) - r) - 1)
    end = np.minimum(len(xs) - 1, np.searchsorted(xs, np.maximum(left, right) + r, side='right'))
    return rows, begin, end


def _strips(xs, ys, sweeps, limit, too_many):
    # At minimum each strip has one centre and two new corners. Check that before expansion.
    if 3 * (len(ys) - 1) + 2 > limit:
        too_many()
    ranges = [[] for _ in range(len(ys) - 1)]
    remaining = MAX_SPANS
    for sweep in sweeps:
        intervals = _ranges(sweep, xs, ys, remaining)
        if intervals is None:
            continue
        rows, begin, end = intervals
        remaining -= len(rows)
        for row, a, b in zip(rows.tolist(), begin.tolist(), end.tolist()):
            if b >= a:
                ranges[row].append((a, b))
    strips = []
    total = 0
    for row in ranges:
        # A separated pair of sweeps needs only one clean cell between them.
        points = [0]
        for a, b in sorted(row):
            if b > points[-1]:
                points.extend(range(max(points[-1] + 1, a), b + 1))
        if points[-1] != len(xs) - 1:
            points.append(len(xs) - 1)
        total += len(points) - 1
        if total > limit:
            too_many()
        strips.append(np.asarray(points, dtype=np.int32))
    return strips


def _edge(strip, row, indices, middle, lower):
    """Fan from each cell centre over the full run on this shared edge."""
    cells = middle[np.searchsorted(strip, row[:-1], side='right') - 1]
    a, b = indices[:-1], indices[1:]
    return np.column_stack((cells, b, a) if lower else (cells, a, b))


def sparse(x, y, sweeps, limit, too_many):
    """Coordinates and top draw indices. Counts are known before allocating vertices or fans."""
    xs, ys = np.asarray(x), np.asarray(y)
    strips = _strips(xs, ys, sweeps, limit, too_many)
    edges = [strips[0]] + [np.union1d(a, b) for a, b in zip(strips, strips[1:])] + [strips[-1]]
    count = sum(map(len, edges)) + sum(map(len, strips)) - len(strips)
    if count > limit * 2 or sum(map(len, edges)) > limit:
        too_many()
    xy = np.empty((count, 2))
    edge_ids = []
    start = 0
    for row, value in zip(edges, ys):
        stop = start + len(row)
        edge_ids.append(np.arange(start, stop, dtype=np.int32))
        xy[start:stop, 0], xy[start:stop, 1] = xs[row], value
        start = stop
    triangles = []
    for j, strip in enumerate(strips):
        stop = start + len(strip) - 1
        m = np.arange(start, stop, dtype=np.int32)
        xy[start:stop, 0] = (xs[strip[:-1]] + xs[strip[1:]]) / 2
        xy[start:stop, 1] = (ys[j] + ys[j + 1]) / 2
        start = stop
        bottom, top = edges[j], edges[j + 1]
        lo, hi = edge_ids[j], edge_ids[j + 1]
        a, b = lo[np.searchsorted(bottom, strip)], hi[np.searchsorted(top, strip)]
        triangles.extend((_edge(strip, bottom, lo, m, True), _edge(strip, top, hi, m, False),
                          np.column_stack((m, a[:-1], b[:-1])), np.column_stack((m, b[1:], a[1:]))))
    return xy, np.concatenate(triangles).ravel(), None


def compact(xy, indices, red, limit, too_many):
    """Replace exact affine four-triangle fans by two triangles along a matching diagonal.

    Every vertex of a sparse fan still has its sampled colour here. Only its centre may go,
    and only when the two opposite samples interpolate to exactly its byte. Neighbours with
    an extra edge point retain all of their triangles.
    """
    tri = indices.reshape(-1, 3)
    centres, count = np.unique(tri[:, 0], return_counts=True)
    starts = (np.cumsum(count) - count)[count == 4]
    order = np.argsort(tri[:, 0], kind='stable')
    # First two faces in each four-face fan run along its lower and upper edge.
    b, a = tri[order[starts], 1:].T
    d, c = tri[order[starts + 1], 1:].T
    m = centres[count == 4]
    values = red.astype(np.int16)
    ac = (values[a] + values[c] == 2 * values[m]).all(axis=1)
    bd = (~ac) & (values[b] + values[d] == 2 * values[m]).all(axis=1)
    keep = np.ones(len(xy), dtype=bool)
    keep[m[ac | bd]] = False
    if keep.sum() > limit:
        too_many()
    remap = np.cumsum(keep, dtype=np.int32) - 1
    diagonal = np.column_stack((a, c, b, a, d, c))[ac]
    other = np.column_stack((a, d, b, b, d, c))[bd]
    flat = np.concatenate((tri[keep[tri[:, 0]]].ravel(), diagonal.ravel(), other.ravel()))
    return xy[keep], remap[flat], red[keep]
