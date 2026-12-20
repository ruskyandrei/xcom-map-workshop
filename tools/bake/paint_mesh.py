"""Sample surface paint on the drawn top of a patch, block or supported ramp.

Start with the unpainted mesh. Keep its corners, sides, lightmap charts and collision tree.
Insert rows and columns over the swept rectangles. Each cell has four triangles meeting at
its centre, as in EXP-215. Share a vertex between neighbouring cells except at a saved clip
edge. Either side of that edge can carry a different colour when the patch grows.
"""
import math
import struct

import numpy as np

import paint_field
import paint_rows
import surface_paint

STANDARD_EDGE = 48
# Cap the spacing, then tighten for narrow marks and variations within the footprint.
DETAIL = {'coarse': (96, 3), 'standard': (STANDARD_EDGE, 4), 'fine': (24, 6)}
MAX_VERTICES = 60_000


def _f32(n):
    return struct.unpack('<f', struct.pack('<f', n))[0]


class _Axis:
    """Bound subdivision before enumerating samples. Equal steps use the same lattice."""

    def __init__(self, low, high):
        self.low, self.high = low, high
        self.seams = {low, high}
        self.ranges = {}

    def include(self, clip0, clip1, low, high, step):
        for edge in (clip0, clip1):
            if self.low < edge < self.high:
                self.seams.add(edge)
        if step is None:
            return
        # Round the interval count up to a power of two. A finer stroke includes every
        # coarser cut in the part it touches, so close brush sizes cannot leave slivers.
        n = 1 << max(0, math.ceil(math.log2((self.high - self.low) / step)))
        size = (self.high - self.low) / n
        # Include a clean sample outside the sweep even when a full-hardness boundary
        # lands exactly on a grid point. Otherwise it could fade across an entire patch.
        a = max(1, math.ceil((low - self.low) / size) - 1)
        b = min(n - 1, math.floor((high - self.low) / size) + 1)
        if b - a >= MAX_VERTICES:
            _too_many()
        self.ranges.setdefault(n, []).append((a, b))

    def runs(self):
        """Lists of cuts between successive clip edges, sharing the boundary coordinates."""
        cuts = self.seams.copy()
        for n, ranges in self.ranges.items():
            size, previous = (self.high - self.low) / n, 0
            for a, b in sorted(ranges):
                for i in range(max(previous + 1, a), b + 1):
                    cuts.add(self.low + size * i)
                previous = max(previous, b)
                if len(cuts) > MAX_VERTICES:
                    _too_many()
        runs, run = [], [self.low]
        for value in sorted(cuts)[1:]:
            run.append(value)
            if value in self.seams:
                runs.append(run)
                run = [value]
        return runs


def _too_many():
    raise ValueError('The painted patch needs more than %d vertices. Use a wider brush or a smaller patch.'
                     % MAX_VERTICES)


def _precision(runs, centres):
    for run in runs:
        for a, b in zip(run, run[1:]):
            if (_f32(a) >= _f32(b) or centres and not _f32(a) < _f32((a + b) / 2) < _f32(b)):
                raise ValueError('These paint cuts coincide at game precision. Move the patch origin closer '
                                 'or separate the clip edges.')


def layout(paint, generated):
    """Validate inputs and bound the work before building either mesh or sampling grid."""
    surface_paint.validate(paint, generated)
    bounds = surface_paint.check_target(generated)
    shape = generated['ground']
    ramp = shape['shape'] == 'ramp'
    side_vertices, side_triangles = (10, 4) if ramp else (16, 8)
    limit = MAX_VERTICES - side_vertices
    edge, samples_across = DETAIL[paint['surfaces'][0]['detail']]
    leaves = len(paint['surfaces'][0]['palette']['layers']) == 3
    bgra = surface_paint.ORIGINAL[shape['look']['material']]
    x, y = _Axis(bounds[0], bounds[2]), _Axis(bounds[1], bounds[3])
    strokes = []
    centres = False
    for stroke in paint['surfaces'][0]['strokes']:
        box = surface_paint.affected(stroke, bounds)
        if not box or not stroke.get('strength', 1):
            continue
        step = None
        if 'paths' in stroke:
            step = min(edge, min(stroke['size']) / samples_across)
            if (stroke.get('variation') or {}).get('amount'):
                step = min(step, stroke['variation']['size'] / 2)
            centres = True
        strokes.append(stroke)
        a, b, c, d = stroke['clip']['bounds']
        x.include(a, c, box[0], box[2], step)
        y.include(b, d, box[1], box[3], step)
    xs, ys = x.runs(), y.runs()
    nx, ny = sum(map(len, xs)), sum(map(len, ys))
    cells = (nx - len(xs)) * (ny - len(ys))
    samples = nx * ny + (cells if centres else 0)
    # A large top with one common clip can leave strips away from the path coarse.
    # Smaller tops retain the original regular indexing and inexpensive forecast.
    large = max(bounds[2] - bounds[0], bounds[3] - bounds[1]) > 4096 and samples > 8192
    sparse = centres and len(xs) == len(ys) == 1 and (large or samples > limit)
    if not sparse and samples > limit:
        _too_many()
    if not sparse:
        paint_field.check_visits(samples * len(strokes))
    _precision(xs, centres)
    _precision(ys, centres)
    counts = dict(vertices=samples + side_vertices, triangles=cells * (4 if centres else 2) + side_triangles)
    sweeps = [paint_field.Sweep(s) for s in strokes]
    smooth = any(s['op'] == 'smooth' for s in strokes)
    if sparse:
        xy, indices, _ = paint_rows.sparse(xs[0], ys[0], sweeps, limit, _too_many)
        paint_field.preflight(sweeps, xy)
        values = None
        if len(xy) > limit or smooth:
            values = paint_field.channels(strokes, xy, (bgra[2], bgra[1]), leaves, sweeps=sweeps)
        if len(xy) > limit:
            xy, indices, values = paint_rows.compact(xy, indices, values, limit, _too_many)
        counts = dict(vertices=len(xy) + side_vertices, triangles=len(indices) // 3 + side_triangles)
        return xs, ys, strokes, centres, sweeps, (xy, indices, values), shape, leaves, counts
    grids = [(np.concatenate(xs), np.concatenate(ys))]
    if centres:
        grids.append((_midpoints(xs), _midpoints(ys)))
    work = 0
    for sweep in sweeps:
        for gx, gy in grids:
            work += int(sweep.spans(0, gx)[1] @ sweep.spans(1, gy)[1]) * sweep.group
        paint_field.check_work(work)
    prepared = None
    if smooth:
        # Smoothing can add history-dependent lattice samples. Check the real budget before
        # accepting the request and pass the sampled channels through to the writer unchanged.
        xy, indices, clips = _top(xs, ys, centres)
        values = paint_field.channels(strokes, xy, (bgra[2], bgra[1]), leaves, clips, sweeps)
        prepared = (xy, indices, values)
    return xs, ys, strokes, centres, sweeps, prepared, shape, leaves, counts


def forecast(paint, generated):
    """Exact costs before constructing a native mesh. Resolve smoothing and sparse compaction if needed."""
    import baked_paint
    if baked_paint.is_baked(paint):
        return baked_paint.forecast(paint, generated)
    return layout(paint, generated)[-1]


def _midpoints(runs):
    return np.concatenate([(np.asarray(r[1:]) + r[:-1]) / 2 for r in runs])


def _grid(x, y, centres):
    """Pack grid rows in the same order as the native fan. Share every internal edge."""
    nx, ny = len(x), len(y)
    rows = np.arange(nx * ny, dtype=np.int32).reshape(ny, nx)
    if centres:
        rows[1:] += (nx - 1) * np.arange(ny - 1, dtype=np.int32)[:, None]
    points = np.empty((int(rows[-1, -1]) + 1 + (nx - 1 if centres else 0), 2))
    points[rows, 0] = x
    points[rows, 1] = np.asarray(y)[:, None]
    a, b, c, d = rows[:-1, :-1], rows[:-1, 1:], rows[1:, 1:], rows[1:, :-1]
    if centres:
        m = d + nx
        points[m] = (points[a] + points[c]) / 2
        indices = np.stack((m, b, a, m, c, b, m, d, c, m, a, d), axis=-1)
    else:
        indices = np.stack((a, c, b, a, d, c), axis=-1)
    return points, indices.ravel()


def _top(xs, ys, centres):
    if len(xs) == len(ys) == 1:
        return *_grid(xs[0], ys[0], centres), None
    points, indices, clips = [], [], []
    offset = 0
    for y in ys:
        for x in xs:
            xy, triangles = _grid(x, y, centres)
            points.append(xy)
            indices.append(triangles + offset)
            clips.append(np.broadcast_to([(x[0] + x[-1]) / 2, (y[0] + y[-1]) / 2], xy.shape))
            offset += len(xy)
    return np.concatenate(points), np.concatenate(indices), np.concatenate(clips)


def arrays(out, prepared):
    """Sample, interpolate and pack native streams once for preview and Build. The four original
    top corners and all sides keep their old indices so the trace tree stays identical."""
    xs, ys, strokes, centres, sweeps, sparse, shape, leaves, counts = prepared
    lod = out['mesh']['lods'][0]
    ramp = shape['shape'] == 'ramp'
    offset = 14 if ramp else 20
    original = surface_paint.ORIGINAL[shape['look']['material']]
    if (len(lod['positions']) != offset or len(lod['sections']) != 1 or lod['indices'][1][:6] != [0, 2, 1, 0, 3, 2]
            or lod['colours'][0] != original):
        raise ValueError('The ground mesh no longer matches the tested paint recipe.')
    clips = values = None
    if sparse is not None:
        xy, top, values = sparse
    else:
        xy, top, clips = _top(xs, ys, centres)
    x0, y0, x1, y1 = xs[0][0], ys[0][0], xs[-1][-1], ys[-1][-1]
    x, y = xy.T
    corners = ((x == x0) | (x == x1)) & ((y == y0) | (y == y1))
    dest = np.empty(len(xy), dtype=np.uint16)
    dest[corners] = [0, 1, 3, 2]
    n = counts['vertices']
    dest[~corners] = np.arange(offset, n, dtype=np.uint16)
    sides = np.asarray(lod['indices'][1][6:], dtype=np.uint16)
    # A replacement on the top gets a separate slot. The sides and collision tree keep slot 0.
    spec = shape.get('surfacePaint', {}).get('surfaces', [{}])[0].get('palette', {})
    if spec.get('mode') == 'tiled' and any('source' in layer for layer in spec['layers']):
        indices = np.concatenate((sides, dest[top]))
        sections = [dict(slot=0, first=0, count=len(sides)), dict(slot=1, first=len(sides), count=len(top))]
    else:
        indices = np.concatenate((dest[top], sides))
        sections = [dict(slot=0, first=0, count=len(indices))]
    assert len(indices) == counts['triangles'] * 3
    positions = np.empty((n, 3), dtype=np.float32)
    positions[:, 2] = lod['positions'][0][2]
    positions[:offset] = lod['positions']
    positions[offset:, :2] = xy[~corners]
    colours = np.empty((n, 4), dtype=np.uint8)
    colours[:] = tuple(original)
    if values is None:
        values = paint_field.channels(strokes, xy, (original[2], original[1]), leaves, clips, sweeps)
    colours[dest, 2], colours[dest, 1] = values.T
    tangent, normal, texcoords = zip(*lod['vertices'])

    def packed(values):
        stream = np.empty((n, 4), dtype=np.uint8)
        stream[:offset] = np.frombuffer(b''.join(values), dtype=np.uint8).reshape(-1, 4)
        stream[offset:] = stream[0]
        return stream

    # Both texture coordinates and the lightmap chart are affine over the patch.
    uv = np.empty((n, 2, 2))
    uv[:offset] = texcoords
    u = ((x[~corners] - x0) / (x1 - x0))[:, None, None]
    v = ((y[~corners] - y0) / (y1 - y0))[:, None, None]
    uv[offset:] = uv[0] + u * (uv[1] - uv[0]) + v * (uv[3] - uv[0])
    if ramp:
        positions[offset:, 0] = x0 + u.ravel() * (shape['x1'] - x0)
        positions[offset:, 2] = shape['z0'] + u.ravel() * (shape['z1'] - shape['z0'])
    return dict(positions=positions, tangents=packed(tangent), normals=packed(normal), uv=uv, colours=colours,
                indices=indices, sections=sections)


def refine(out, prepared):
    """Adapt the shared packed streams to the mesh writer. Keep the original trace tree."""
    lod = out['mesh']['lods'][0]
    streams = arrays(out, prepared)
    counts = prepared[-1]
    n = counts['vertices']
    positions = [tuple(p) for p in streams['positions'].tolist()]
    colours = [bytes(c) for c in streams['colours']]
    tangent, normal = lod['vertices'][0][:2]
    vertices = lod['vertices'] + [(tangent, normal, [tuple(uv0), tuple(uv1)])
                                 for uv0, uv1 in streams['uv'][len(lod['vertices']):].tolist()]
    lod.update(positions=positions, colours=colours, vertices=vertices, positionHead=[12, n], vertexHead=n,
               colourHead=[4, n], colourArray=(4, n), vertexCount=n, indices=(2, streams['indices'].tolist()))
    first = lod['sections'][0]
    lod['sections'] = []
    for section in streams['sections']:
        start, count = section['first'], section['count']
        indices = streams['indices'][start:start + count]
        lod['sections'].append(dict(first, first=start, slot=section['slot'], triangles=count // 3,
                                    minVertex=int(indices.min()), maxVertex=int(indices.max())))
    out['counts'].update(counts)
