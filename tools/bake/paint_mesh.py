"""Sample surface paint on a flat patch's drawn top.

Start with the unpainted mesh. Keep its corners, sides, lightmap charts and collision tree.
Insert rows and columns over the swept rectangles. Each cell has four triangles meeting at
its centre, as in EXP-215. Share a vertex between neighbouring cells except at a saved clip
edge. Either side of that edge can carry a different colour when the patch grows.
"""
import math
import struct

import surface_paint

STANDARD_EDGE = 48
MAX_VERTICES = 60_000
MAX_WORK = 4_000_000  # upper bound on sampled points times path points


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
    x, y = _Axis(bounds[0], bounds[2]), _Axis(bounds[1], bounds[3])
    strokes = []
    points, centres = 0, False
    for stroke in paint['surfaces'][0]['strokes']:
        box = surface_paint.affected(stroke, bounds)
        if not box or not stroke.get('strength', 1):
            continue
        step = None
        if 'paths' in stroke:
            step = min(STANDARD_EDGE, min(stroke['size']) / 4)
            centres = True
        strokes.append(stroke)
        points += max(1, sum(len(path) for path in stroke.get('paths', ())))
        a, b, c, d = stroke['clip']['bounds']
        x.include(a, c, box[0], box[2], step)
        y.include(b, d, box[1], box[3], step)
    xs, ys = x.runs(), y.runs()
    nx, ny = sum(map(len, xs)), sum(map(len, ys))
    cells = (nx - len(xs)) * (ny - len(ys))
    samples = nx * ny + (cells if centres else 0)
    if samples + 16 > MAX_VERTICES:  # sixteen unchanged side vertices
        _too_many()
    if samples * points > MAX_WORK:
        raise ValueError('The painted patch exceeds %d point evaluations. Shorten the paths or use a wider brush.'
                         % MAX_WORK)
    _precision(xs, centres)
    _precision(ys, centres)
    counts = dict(vertices=samples + 16, triangles=cells * (4 if centres else 2) + 8)
    return xs, ys, strokes, centres, counts


def forecast(paint, generated):
    """Exact counts for the complete patch, without constructing a mesh or sampling the field."""
    return layout(paint, generated)[-1]


def _clip(strokes, x, y):
    """The clip edges are cuts in both directions. A point inside each region selects its strokes."""
    for stroke in strokes:
        x0, y0, x1, y1 = stroke['clip']['bounds']
        if x0 <= x <= x1 and y0 <= y <= y1:
            yield stroke


def _draw(xs, ys, centres, vertex, indices):
    """Index each grid point once. Winding is against the top's normal."""
    last = None
    for j, y in enumerate(ys):
        row = [vertex(x, y) for x in xs]
        if j:
            for i in range(len(xs) - 1):
                a, b, c, d = last[i], last[i + 1], row[i + 1], row[i]
                if centres:
                    m = vertex((xs[i] + xs[i + 1]) / 2, (ys[j - 1] + y) / 2)
                    indices.extend((m, b, a, m, c, b, m, d, c, m, a, d))
                else:
                    indices.extend((a, c, b, a, d, c))
        last = row


def refine(out, prepared):
    """Refine only the draw indices of a newly assembled ground patch. Keep its original trace triangles."""
    xs, ys, strokes, centres, counts = prepared
    lod = out['mesh']['lods'][0]
    positions, vertices, colours = (lod[k] for k in ('positions', 'vertices', 'colours'))
    if (len(positions) != 20 or len(lod['sections']) != 1 or lod['indices'][1][:6] != [0, 2, 1, 0, 3, 2]
            or colours[0] != bytes.fromhex('0000ff00')):
        raise ValueError('The ground mesh no longer matches the tested paint recipe.')
    x0, y0, x1, y1 = xs[0][0], ys[0][0], xs[-1][-1], ys[-1][-1]
    corners = {(x0, y0): 0, (x1, y0): 1, (x1, y1): 2, (x0, y1): 3}
    tangent, normal, uv0 = vertices[0]
    uvx, uvy = vertices[1][2], vertices[3][2]
    original = colours[0]
    indices = []

    def vertex(x, y):
        red = surface_paint.channel(surface_paint.mix(active, x, y), original[2])
        colour = original[:2] + bytes([red]) + original[3:]
        corner = corners.get((x, y))
        if corner is not None:
            colours[corner] = colour
            return corner
        u, v = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        # Both texture coordinates and the lightmap chart are affine over the patch.
        uv = [tuple(a + u * (b - a) + v * (c - a) for a, b, c in zip(*axis)) for axis in zip(uv0, uvx, uvy)]
        positions.append((_f32(x), _f32(y), positions[0][2]))
        vertices.append((tangent, normal, uv))
        colours.append(colour)
        return len(positions) - 1

    for yr in ys:
        for xr in xs:
            active = list(_clip(strokes, (xr[0] + xr[-1]) / 2, (yr[0] + yr[-1]) / 2))
            _draw(xr, yr, centres, vertex, indices)
    indices.extend(lod['indices'][1][6:])
    n = len(positions)
    assert n == counts['vertices'] and len(indices) == 3 * counts['triangles']
    lod.update(positionHead=[12, n], vertexHead=n, colourHead=[4, n], colourArray=(4, n),
               vertexCount=n, indices=(2, indices))
    lod['sections'][0].update(maxVertex=n - 1, triangles=counts['triangles'])
    out['counts'].update(counts)
