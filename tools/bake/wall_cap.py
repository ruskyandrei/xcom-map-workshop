"""A thin coping built into the wall. Each length of the cap belongs to the fragment
directly beneath it. The cap has no independent actor or row of breakable fragments."""
import free_form


def check(cap):
    if not isinstance(cap, dict) or 'height' not in cap or set(cap) - {'height', 'overhang', 'start', 'end'}:
        raise free_form.NumbersError('cap', 'a wall cap needs height and optionally overhang, start and end')
    for key, value in cap.items():
        if not free_form.number(value) or not 0 <= value <= 24 or (key == 'height' and not value):
            raise free_form.NumbersError('cap', 'wall cap %s must be %s and at most 24 units' % (
                key, 'positive' if key == 'height' else 'zero or more'))


def bounds(wall, recipe):
    """The cap's local box, including end extensions only on the first and last pieces."""
    cap = wall['cap']
    extra = cap.get('overhang', 0)
    return (wall['x0'] - cap.get('start', 0), wall['x1'] + cap.get('end', 0),
            wall.get('y0', -recipe['half']) - extra, wall.get('y1', recipe['half']) + extra,
            recipe['top'], recipe['top'] + cap['height'])


def span(wall, a, b):
    cap = wall['cap']
    return (a - cap.get('start', 0) if abs(a - wall['x0']) < 1e-6 else a,
            b + cap.get('end', 0) if abs(b - wall['x1']) < 1e-6 else b)


def add(faces, wall, recipe, f, a, b, slot, top_uv):
    """Keep both the rim fragment and its attached cap solid closed, including overhangs.
    Share the horizontal charts and give each end of each fragment its own chart."""
    x0, x1, y0, y1, z0, z1 = bounds(wall, recipe)
    a, b = span(wall, a, b)
    shift = recipe.get('uvShift', 0)
    length, width, height = x1 - x0, y1 - y0, z1 - z0

    def quad(which, normal, points, u, v, offset, dimensions):
        chart = faces.chart(('coping', which), *dimensions)
        uv = ([top_uv(x, y) for x, y, _ in points] if which == 'top' else
              [((p[u] + (shift if u == 0 else 0)) / 192, -p[v] / 192) for p in points])
        coords = [(p[u] - offset[0], p[v] - offset[1]) for p in points]
        faces.add(points, normal, slot, f, uv, chart, coords)

    def horizontal(key, lo, hi, z, up):
        if hi - lo > 1e-6:
            quad(key, (0, 0, up), [(a, lo, z), (b, lo, z), (b, hi, z), (a, hi, z)],
                 0, 1, (x0, lo), (length, hi - lo))

    horizontal('top', y0, y1, z1, 1)
    horizontal('bottom', y0, y1, z0, -1)
    for sign, y in ((-1, y0), (1, y1)):
        quad(sign, (0, sign, 0), [(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)],
             0, 2, (x0, z0), (length, height))
    for sign, x in ((-1, a), (1, b)):
        quad((f, x, sign), (sign, 0, 0), [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)],
             1, 2, (y0, z0), (width, height))
