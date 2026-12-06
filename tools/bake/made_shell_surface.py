"""A made shape's surface (made shells plan, 3.1 and 3.3; the ground role's mound, rise or uneven ground): heights
over an outline, on a grid of points, in the part's own frame; its edge falls to its bottom by a profile.

  outline   [[x, y, {arc?, crease?, skin?}] ...] (made_shell_profile.py's line options; any way round): where the
            surface is, within its grid
  cell      the grid's spacing: CELLS units (24 to 48)
  rows      the grid's points along y; columns, along x (2 or more each): point (i, j) stands at (i cell, j cell)
  heights   rows x columns numbers, row by row (all of row 0, then row 1 ...): the top's height at each point, none
            under z0 (made shells plan, 3.3: one row of numbers, not a list of lists)
  z0        its bottom, where its edge comes down to
  edge      [[out, down] ...]: how its edge falls from the top's line to z0, its points after the top's own (0, 0):
            out, units outward from the outline (0 to EDGE_REACH, never back in), down, the share of the fall reached
            there (0 to 1, never back up), the last point's 1; left out, [[0, 1]]: straight down
  skin      the top's skin (left out, 0); an outline stretch's own `skin` is its edge's (left out, `edgeSkin`, else
            `skin`)

The top: each cell of the grid inside the outline is a quad of its four heights (split into two triangles along its
flatter diagonal where it is not flat); a cell the outline crosses keeps the part inside it, cut along the outline,
its corners at heights taken across the cell (bilinear), so the cells meet with no gap and the edge meets the top. The
outline is cut where it crosses a grid line first, so a point of the top's line is a point of the edge's too. The top
is smooth: each point's normal from the heights round it. Its texture lies flat (made_shell_plate's flat mapping:
from above, by the skin's origin, turn and repeat; a skin in 'box' mapping is laid by each face's own direction
afterwards, made_shell_skin.py), its lightmap chart the outline's plan.

The edge runs round the outline (counter-clockwise, facing out), smooth along it where the outline is (an arc's own
points; a corner turning more than made_shell_profile.SMOOTH_ANGLE is a crease), its profile's points moved outward
on a mitre so its faces meet at every corner; its texture runs along it (u, its length over the skin's repeat) and
down it (v, the height over the repeat), a chart for each smooth run.

Each face carries its cut: the row of the grid it lies in (made_shell.py cuts a large surface along grid lines).

Collision (`collision`): mode 'land' and 'solid' fill it from z0 up to a simplified copy of its top (quads of the grid
merged while they stay within LAND_STAND of the heights where the ground is under 45 degrees, within the collision's
tolerance where steeper; cut by the simplified outline's convex pieces) and put a convex piece under each face of its
simplified edge; 'shell' follows its top `thickness` deep."""
import math

import made_shell_plate
import made_shell_profile as prof
import outline

FIELDS = {'outline', 'cell', 'rows', 'columns', 'heights', 'z0', 'edge', 'skin', 'edgeSkin'}
CELLS = (24.0, 48.0)        # a cell's least and most size (made shells plan, 3.1)
EDGE_REACH = 256.0          # how far out an edge's profile may reach
HEIGHT_REACH = 1.0e5        # a height's most size either way
LAND_STAND = 3.0            # 'land' collision: how far its top may stray from the heights where units stand (P10: 4)
STEEP = 45.0                # steeper than this, the collision's own tolerance serves
MITRE_LIMIT = 4.0           # an edge's corner offset at most this many times its reach (outline.offset's limit)


def _num(v):
    return prof._num(v)


# ---------------------------------------------------------------------------------------------------- the numbers
def check(part, skins, what):
    """A surface's numbers checked (made_shell_profile.ProfileError)."""
    prof.check_line(part.get('outline'), True, "%s's outline" % what, skins, least=3)
    cell = part.get('cell')
    if not (_num(cell) and CELLS[0] <= cell <= CELLS[1]):
        raise prof.ProfileError('cell', '%s: its cell is %g to %g units (it has %r)' % (what, CELLS[0], CELLS[1], cell))
    rows, columns = part.get('rows'), part.get('columns')
    for key, v in (('rows', rows), ('columns', columns)):
        if not (isinstance(v, int) and not isinstance(v, bool) and v >= 2):
            raise prof.ProfileError('grid', '%s: its %s is a whole number, 2 or more (it has %r)' % (what, key, v))
    heights = part.get('heights')
    if not isinstance(heights, list) or len(heights) != rows * columns:
        raise prof.ProfileError('heights', '%s: its heights are one row of rows x columns numbers (%d), row by row '
                                '(it has %s)' % (what, rows * columns, len(heights) if isinstance(heights, list) else
                                                 repr(heights)))
    if not _num(part.get('z0')):
        raise prof.ProfileError('height', '%s needs its bottom z0, a number' % what)
    z0 = part['z0']
    for k, h in enumerate(heights):
        if not (_num(h) and abs(h) <= HEIGHT_REACH):
            raise prof.ProfileError('heights', '%s: its height %d is not a number within %g (it has %r)'
                                    % (what, k, HEIGHT_REACH, h))
        if h < z0:
            raise prof.ProfileError('heights', '%s: its height %d (row %d, column %d) is %g, under its bottom z0 %g'
                                    % (what, k, k // columns, k % columns, h, z0))
    for key in ('skin', 'edgeSkin'):
        if key in part and not (isinstance(part[key], int) and not isinstance(part[key], bool) and 0 <= part[key] < skins):
            raise prof.ProfileError('skin', "%s: its %s is one of the record's skins" % (what, key))
    edge_points(part, what)
    ring = _dense(part['outline'], 1.5)
    try:
        outline.triangulate(ring)
    except ValueError as error:
        raise prof.ProfileError('outline', '%s: %s' % (what, error))
    xmax, ymax = (columns - 1) * cell, (rows - 1) * cell
    for x, y in ring:
        if x < -1e-6 or y < -1e-6 or x > xmax + 1e-6 or y > ymax + 1e-6:
            raise prof.ProfileError('outline', '%s: its outline leaves its grid (0 to %g along x, 0 to %g along y) at '
                                    '(%g, %g)' % (what, xmax, ymax, x, y))


def edge_points(part, what='a surface'):
    """The edge's profile: [(out, down)] from the top's (0, 0) to the bottom's down 1 (ProfileError where it is not
    one)."""
    edge = part.get('edge', [[0, 1]])
    if not (isinstance(edge, list) and 1 <= len(edge) <= 64):
        raise prof.ProfileError('edge', '%s: its edge is 1 to 64 points [out, down]' % what)
    out = [(0.0, 0.0)]
    for k, p in enumerate(edge):
        if not (isinstance(p, list) and len(p) == 2 and _num(p[0]) and _num(p[1])):
            raise prof.ProfileError('edge', '%s: its edge point %d is [out, down] (it has %r)' % (what, k, p))
        o, d = float(p[0]), float(p[1])
        if not (0 <= o <= EDGE_REACH and 0 <= d <= 1):
            raise prof.ProfileError('edge', '%s: its edge point %d lies out 0 to %g and down 0 to 1 (it has %r)'
                                    % (what, k, EDGE_REACH, p))
        if o < out[-1][0] or d < out[-1][1] or (o == out[-1][0] and d == out[-1][1]):
            raise prof.ProfileError('edge', '%s: its edge point %d goes back in or up, or stays where it was' % (what, k))
        out.append((o, d))
    if out[-1][1] != 1:
        raise prof.ProfileError('edge', "%s: its edge's last point comes down all the way (down 1)" % what)
    return out


def size(part, at):
    """What the surface comes to, from its numbers with nothing made (made_shell.limits_problem, before they are
    checked): dict(triangles, pieces, points, area) as made_shell_sweep.size gives them, `points` its ring's (its
    outline's as drawn, cut again at every grid line it crosses: ring_edges)."""
    rows, columns, cell = part.get('rows'), part.get('columns'), part.get('cell')
    heights = part.get('heights') if isinstance(part.get('heights'), list) else []
    if not (isinstance(rows, int) and isinstance(columns, int) and _num(cell) and cell > 0 and rows >= 2
            and columns >= 2 and len(heights) == rows * columns and all(_num(h) for h in heights)):
        return dict(triangles=0.0, pieces=0.0, points=0.0, area=0.0)      # (its check refuses it)
    line = prof.line_size(part.get('outline'), True, at['lines'])
    chords = sum(line['chords'])
    # (each chord crosses at most its length along x and along y over the cell, and one more line each way)
    ring = chords + 2 ** 0.5 * line['length'] / cell + 2 * chords
    edge = part.get('edge') if isinstance(part.get('edge'), list) else [[0, 1]]
    m = min(len(edge), 64) + 1
    cells = (rows - 1) * (columns - 1)
    tris = 2 * cells + 10 * ring + 2 * ring * (m - 1)
    area = 0.0
    for j in range(rows - 1):
        for i in range(columns - 1):
            h = heights[j * columns + i]
            area += cell * cell + cell * (abs(heights[j * columns + i + 1] - h)
                                          + abs(heights[(j + 1) * columns + i] - h))
    if line['box']:         # (the top is the grid within its outline: the share of it the outline's box covers)
        u0, u1, v0, v1 = line['box']
        area *= min(1.0, max(u1 - u0, 0.0) * max(v1 - v0, 0.0) / (cells * cell * cell))
    z0 = float(part['z0']) if _num(part.get('z0')) else min(heights)
    out = max([abs(float(p[0])) for p in edge if isinstance(p, list) and p and _num(p[0])] or [0.0])
    area += line['length'] * (max(heights) - z0 + out)
    pieces = 0.0
    if at['mode'] not in ('none', 'given'):
        pc = sum(prof.line_size(part.get('outline'), True, max(at['collision'], 1.0))['chords'])
        pieces = 2 * MAX_BLOCKS + 8 * pc + pc * (m - 1)
    return dict(triangles=tris, pieces=pieces, points=ring, area=area)


def _dense(points, tolerance):
    return outline.counter_clockwise(prof.dense(points, True, tolerance))


class Grid:
    """The surface's heights as a grid: cell, rows, columns, and the height and normal at any point (bilinear in the
    cell it lies in; a point outside the grid takes the nearest cell's)."""

    def __init__(self, part):
        self.cell = float(part['cell'])
        self.rows, self.columns = int(part['rows']), int(part['columns'])
        self.h = [float(v) for v in part['heights']]
        self.z0 = float(part['z0'])
        self._normals = None

    def at(self, i, j):
        return self.h[j * self.columns + i]

    def cell_of(self, x, y):
        i = min(max(int(math.floor(x / self.cell)), 0), self.columns - 2)
        j = min(max(int(math.floor(y / self.cell)), 0), self.rows - 2)
        return i, j

    def _weights(self, x, y, i, j):
        fx = (x - i * self.cell) / self.cell
        fy = (y - j * self.cell) / self.cell
        return fx, fy

    def height(self, x, y, cell=None):
        i, j = cell if cell is not None else self.cell_of(x, y)
        fx, fy = self._weights(x, y, i, j)
        h00, h10, h01, h11 = self.at(i, j), self.at(i + 1, j), self.at(i, j + 1), self.at(i + 1, j + 1)
        return (h00 * (1 - fx) * (1 - fy) + h10 * fx * (1 - fy) + h01 * (1 - fx) * fy + h11 * fx * fy)

    def point_normal(self, i, j):
        """The normal at grid point (i, j): from the heights either side (one side at the grid's border)."""
        if self._normals is None:
            self._normals = {}
        key = (i, j)
        if key not in self._normals:
            i0, i1 = max(i - 1, 0), min(i + 1, self.columns - 1)
            j0, j1 = max(j - 1, 0), min(j + 1, self.rows - 1)
            gx = (self.at(i1, j) - self.at(i0, j)) / ((i1 - i0) * self.cell)
            gy = (self.at(i, j1) - self.at(i, j0)) / ((j1 - j0) * self.cell)
            ll = math.sqrt(gx * gx + gy * gy + 1.0)
            self._normals[key] = (-gx / ll, -gy / ll, 1.0 / ll)
        return self._normals[key]

    def normal(self, x, y, cell=None):
        i, j = cell if cell is not None else self.cell_of(x, y)
        fx, fy = self._weights(x, y, i, j)
        fx, fy = min(max(fx, 0.0), 1.0), min(max(fy, 0.0), 1.0)
        n = [0.0, 0.0, 0.0]
        for (di, dj), w in (((0, 0), (1 - fx) * (1 - fy)), ((1, 0), fx * (1 - fy)), ((0, 1), (1 - fx) * fy),
                            ((1, 1), fx * fy)):
            c = self.point_normal(i + di, j + dj)
            for k in range(3):
                n[k] += c[k] * w
        ll = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
        return (n[0] / ll, n[1] / ll, n[2] / ll)


# ---------------------------------------------------------------------------------------------------- the ring
def _crossings(a, b, cell):
    """The places along the straight stretch a -> b where it crosses a grid line, strictly between its ends: [(t,
    point)], each point's coordinate on the line it crosses exactly that line's (two lines at once: both)."""
    out = []
    for axis in (0, 1):
        lo, hi = sorted((a[axis], b[axis]))
        if hi - lo < 1e-12:
            continue
        k0 = int(math.floor(lo / cell)) + 1
        k1 = int(math.ceil(hi / cell)) - 1
        for k in range(k0, k1 + 1):
            line = k * cell
            if not (lo < line < hi):
                continue
            t = (line - a[axis]) / (b[axis] - a[axis])
            p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
            p[axis] = line
            out.append((t, p, axis))
    out.sort(key=lambda r: r[0])
    merged = []
    for t, p, axis in out:
        if merged and t - merged[-1][0] < 1e-12:
            merged[-1][1][axis] = p[axis]       # (through a grid point: both coordinates on their lines)
            continue
        merged.append((t, p, axis))
    return [(t, tuple(p)) for t, p, _ in merged]


def ring_edges(part, skins, tolerance):
    """The outline as the edge's stretches, counter-clockwise, each cut where it crosses a grid line:
    [dict(a, b, na, nb (outward normals at its ends, smooth along a smooth run), skin, run, ta, tb)] and the runs'
    lengths. Consecutive stretches share their points."""
    pts = part['outline']
    area = outline.area([(p[0], p[1]) for p in pts])
    pts = list(pts) if area >= 0 else made_shell_plate._reversed_line(pts)
    default = int(part.get('edgeSkin', part.get('skin', 0)))
    edges, runs = prof.expand(made_shell_plate._with_default_skin(pts, default), True, tolerance)
    cell = float(part['cell'])
    out = []
    for e in edges:
        a, b = e['a'], e['b']
        cuts = _crossings(a, b, cell)
        marks = [(0.0, tuple(a))] + cuts + [(1.0, tuple(b))]
        for (t0, p0), (t1, p1) in zip(marks, marks[1:]):
            out.append(dict(a=p0, b=p1, na=_lerp_normal(e['na'], e['nb'], t0), nb=_lerp_normal(e['na'], e['nb'], t1),
                            skin=e['skin'], run=e['run'], ta=e['ta'] + (e['tb'] - e['ta']) * t0,
                            tb=e['ta'] + (e['tb'] - e['ta']) * t1))
    # (each stretch starts where the one before it ended: the same point, not one worked out again)
    for k in range(len(out)):
        out[k]['a'] = out[k - 1]['b'] if k else out[k]['a']
    out[0]['a'] = out[-1]['b']
    return out, runs


def _lerp_normal(na, nb, t):
    x, y = na[0] + (nb[0] - na[0]) * t, na[1] + (nb[1] - na[1]) * t
    ll = math.hypot(x, y) or 1.0
    return (x / ll, y / ll)


def mitres(ring):
    """Each ring point's outward offset for a unit of reach: the mitre of the two stretches meeting there (their
    right normals' bisector, as long as reaches both stretches' offset lines, at most MITRE_LIMIT)."""
    n = len(ring)
    out = []
    for k in range(n):
        p0, p1, p2 = ring[k - 1], ring[k], ring[(k + 1) % n]
        r0 = _right(p0, p1)
        r1 = _right(p1, p2)
        mx, my = r0[0] + r1[0], r0[1] + r1[1]
        ml = math.hypot(mx, my)
        if ml < 1e-9:
            out.append(r1)
            continue
        mx, my = mx / ml, my / ml
        c = mx * r1[0] + my * r1[1]
        s = min(1.0 / max(c, 1e-9), MITRE_LIMIT)
        out.append((mx * s, my * s))
    return out


def _right(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    ll = math.hypot(dx, dy)
    return (dy / ll, -dx / ll) if ll > 1e-12 else (0.0, 0.0)


# ---------------------------------------------------------------------------------------------------- the top
def _perimeter(p, box):
    """A point on a cell's border as the length round it counter-clockwise from its lower left corner."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    x, y = p
    if y == y0:
        return x - x0
    if x == x1:
        return w + (y - y0)
    if y == y1:
        return w + h + (x1 - x)
    return 2 * w + h + (y1 - y)


def _on_border(p, box):
    x0, y0, x1, y1 = box
    return p[0] == x0 or p[0] == x1 or p[1] == y0 or p[1] == y1


def _cell_pieces(chains, box):
    """The part of a cell inside the outline, from the outline's chains through it (each a list of points entering
    and leaving by the cell's border, the inside on its left): [[(x, y)] counter-clockwise]."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    whole = 2 * (w + h)
    corners = [((x0, y0), 0.0), ((x1, y0), w), ((x1, y1), w + h), ((x0, y1), 2 * w + h)]
    loops = [c for c in chains if c[0] == c[-1] and not _on_border(c[0], box)]
    open_ = [c for c in chains if c not in loops]
    out = [c[:-1] for c in loops]
    if not open_:
        return out
    entries = [(_perimeter(c[0], box), k) for k, c in enumerate(open_)]
    used = [False] * len(open_)
    for start in range(len(open_)):
        if used[start]:
            continue
        poly, k = [], start
        for _ in range(len(open_) + 1):
            used[k] = True
            poly += open_[k]
            leave = _perimeter(open_[k][-1], box)
            # the next chain entering counter-clockwise round the border from where this one leaves
            best = min(entries, key=lambda e: ((e[0] - leave) % whole, e[1]))
            span = (best[0] - leave) % whole
            for c, s in sorted(corners, key=lambda cs: (cs[1] - leave) % whole):
                d = (s - leave) % whole
                if 0 < d < span:
                    poly.append(c)
            k = best[1]
            if k == start:
                break
        clean = []
        for p in poly:
            if not clean or math.dist(p, clean[-1]) > 1e-9:
                clean.append(p)
        if len(clean) > 1 and math.dist(clean[0], clean[-1]) <= 1e-9:
            clean.pop()
        if len(clean) >= 3 and abs(outline.area(clean)) > 1e-6:
            out.append(clean)
    return out


def _triangles(poly):
    """A cell's piece as triangles [(a, b, c)] counter-clockwise: a convex one fanned from its middle (so a point on a
    straight run of its border keeps an edge of its own, as the cell beside it has), any other cut by ear clipping,
    each triangle with a point of the piece on one of its edges fanned again from its own middle."""
    if outline.convex(poly):
        c = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
        return [(c, poly[k], poly[(k + 1) % len(poly)]) for k in range(len(poly))]
    points, tris = outline.triangulate(poly)
    out = []
    for i, j, k in tris:
        a, b, c = points[i], points[j], points[k]
        ring = []
        for p, q in ((a, b), (b, c), (c, a)):
            ring.append(p)
            on = []
            for r in poly:
                if r in (p, q):
                    continue
                t = _along(r, p, q)
                if t is not None:
                    on.append((t, r))
            ring += [r for _, r in sorted(on)]
        if len(ring) == 3:
            out.append((a, b, c))
            continue
        m = ((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3)
        out += [(m, ring[s], ring[(s + 1) % len(ring)]) for s in range(len(ring))]
    return out


def _along(r, p, q, slack=1e-7):
    dx, dy = q[0] - p[0], q[1] - p[1]
    ll = dx * dx + dy * dy
    if ll < 1e-18:
        return None
    t = ((r[0] - p[0]) * dx + (r[1] - p[1]) * dy) / ll
    if not (1e-9 < t < 1 - 1e-9):
        return None
    if math.hypot(r[0] - p[0] - t * dx, r[1] - p[1] - t * dy) > slack:
        return None
    return t


def top_pieces(part, ring):
    """The top as pieces of cells: {(i, j): [[(x, y)] counter-clockwise]}, a cell wholly inside the outline its
    square, one the outline crosses its part inside, the rest left out. `ring`: ring_edges' stretches."""
    g = Grid(part)
    cell = g.cell
    buckets = {}
    for k, e in enumerate(ring):
        a, b = e['a'], e['b']
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        i, j = g.cell_of(mx, my)
        keys = {(i, j)}
        # a stretch lying on a grid line belongs to the cell on its left (the inside) alone
        if a[0] == b[0] and a[0] == round(a[0] / cell) * cell:
            left = (-1 if b[1] > a[1] else 1)
            i2 = int(round(a[0] / cell)) + (-1 if left < 0 else 0)
            keys = {(min(max(i2, 0), g.columns - 2), j)}
        elif a[1] == b[1] and a[1] == round(a[1] / cell) * cell:
            up = 1 if b[0] > a[0] else -1
            j2 = int(round(a[1] / cell)) + (0 if up > 0 else -1)
            keys = {(i, min(max(j2, 0), g.rows - 2))}
        for key in keys:
            buckets.setdefault(key, []).append(k)
    out = {}
    pts = [e['a'] for e in ring]
    for j in range(g.rows - 1):
        yc = (j + 0.5) * cell
        xs = sorted(x0 + (yc - y0) * (x1 - x0) / (y1 - y0) for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])
                    if (y0 > yc) != (y1 > yc))
        for i in range(g.columns - 1):
            box = (i * cell, j * cell, (i + 1) * cell, (j + 1) * cell)
            mine = buckets.get((i, j))
            if not mine:
                xc = (i + 0.5) * cell
                if sum(1 for x in xs if x < xc) % 2:
                    out[(i, j)] = [[(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]]
                continue
            out[(i, j)] = _cell_pieces(_chains(ring, sorted(mine)), box)
    return out


def _chains(ring, members):
    """The ring's stretches `members` (indices, sorted) joined into chains of points, in the ring's order."""
    n = len(ring)
    have = set(members)
    starts = [k for k in members if (k - 1) % n not in have]
    if not starts:                  # (the whole outline inside one cell)
        return [[ring[k]['a'] for k in range(n)] + [ring[0]['a']]]
    out = []
    for s in starts:
        chain = [ring[s]['a']]
        k = s
        while k in have:
            chain.append(ring[k]['b'])
            k = (k + 1) % n
            if k == s:
                break
        out.append(chain)
    return out


# ---------------------------------------------------------------------------------------------------- the faces
def build(part, out, skins, tolerance, index):
    """The surface's faces added to `out` (made_shell.Surface) in the part's frame."""
    g = Grid(part)
    ring, runs = ring_edges(part, len(skins), tolerance)
    skin_index = int(part.get('skin', 0))
    skin = skins[skin_index]
    pts = [e['a'] for e in ring]
    lo = (min(p[0] for p in pts), min(p[1] for p in pts))
    hi = (max(p[0] for p in pts), max(p[1] for p in pts))
    chart = ('surface', index, 'top')
    out.chart(chart, hi[0] - lo[0], hi[1] - lo[1])

    def corner(x, y, cell):
        return (x, y, g.height(x, y, cell)), g.normal(x, y, cell)

    for (i, j), pieces in sorted(top_pieces(part, ring).items(), key=lambda kv: (kv[0][1], kv[0][0])):
        out.cut = (index, j)
        cell = (i, j)
        full = len(pieces) == 1 and len(pieces[0]) == 4 and pieces[0][0] == (i * g.cell, j * g.cell) \
            and pieces[0][2] == ((i + 1) * g.cell, (j + 1) * g.cell)
        if full:
            sq = pieces[0]
            hs = [g.at(i, j), g.at(i + 1, j), g.at(i + 1, j + 1), g.at(i, j + 1)]
            # the flatter diagonal first (quad splits along corners 0 and 2)
            order = (0, 1, 2, 3) if abs(hs[0] - hs[2]) <= abs(hs[1] - hs[3]) else (1, 2, 3, 0)
            quad = [sq[k] for k in order]
            corners = [(x, y, g.at(i + (x > i * g.cell), j + (y > j * g.cell))) for x, y in quad]
            normals = [g.point_normal(i + (x > i * g.cell), j + (y > j * g.cell)) for x, y in quad]
            uv = [made_shell_plate._flat_uv(skin, x, y) for x, y in quad]
            cuv = [(x - lo[0], y - lo[1]) for x, y in quad]
            out.quad(corners, normals, skin_index, uv, chart, cuv)
            continue
        for piece in pieces:
            for tri in _triangles(piece):
                made = [corner(x, y, cell) for x, y in tri]
                out._add([c for c, _ in made], [n for _, n in made], skin_index,
                         [made_shell_plate._flat_uv(skin, x, y) for x, y in tri], chart,
                         [(x - lo[0], y - lo[1]) for x, y in tri])
    _edge(part, out, skins, index, g, ring, runs)


def _edge(part, out, skins, index, g, ring, runs):
    """The edge: from the top's line down to z0 by its profile, round the outline."""
    profile = edge_points(part)
    if len(profile) < 2:
        return
    pts = [e['a'] for e in ring]
    offsets = mitres(pts)
    at = {p: k for k, p in enumerate(pts)}
    m = len(profile)

    def column(p, k_ring):
        """The profile's points at ring point p: [(x, y, z)], their lengths down the profile."""
        h = g.height(p[0], p[1])
        drop = max(h - g.z0, 0.0)
        ox, oy = offsets[k_ring]
        places, lengths, length = [], [], 0.0
        for k, (o, d) in enumerate(profile):
            q = (p[0] + ox * o, p[1] + oy * o, h - d * drop)
            if k:
                length += math.dist(places[-1], q)
            places.append(q)
            lengths.append(length)
        return places, lengths, drop

    def normals(n2, drop):
        """The profile's normal at each of its points, in (outward, up), smooth down the profile."""
        segs = []
        for (o0, d0), (o1, d1) in zip(profile, profile[1:]):
            du, dz = o1 - o0, -(d1 - d0) * drop
            ll = math.hypot(du, dz)
            segs.append((-dz / ll, du / ll) if ll > 1e-9 else (1.0, 0.0))
        out_n = []
        for k in range(m):
            if k == 0:
                s = segs[0]
            elif k == m - 1:
                s = segs[-1]
            else:
                s = (segs[k - 1][0] + segs[k][0], segs[k - 1][1] + segs[k][1])
            ll = math.hypot(*s) or 1.0
            s = (s[0] / ll, s[1] / ll)
            out_n.append((n2[0] * s[0], n2[1] * s[0], s[1]))
        return out_n

    columns = {k: column(p, k) for k, p in enumerate(pts)}
    tall = {}
    for e in ring:
        r = e['run']
        tall[r] = max(tall.get(r, 0.0), columns[at[e['a']]][1][-1], columns[at[e['b']]][1][-1])
    for e in ring:
        ka, kb = at[e['a']], at[e['b']]
        (pa, la, da), (pb, lb, db) = columns[ka], columns[kb]
        if da <= 1e-9 and db <= 1e-9 and profile[-1][0] <= 1e-9:
            continue                    # (no edge where the top meets its bottom)
        sk = skins[e['skin']]
        ru, rv = _repeat(sk)
        ou, ov = _offset(sk)
        na, nb = normals(e['na'], da), normals(e['nb'], db)
        mx, my = (e['a'][0] + e['b'][0]) / 2, (e['a'][1] + e['b'][1]) / 2
        out.cut = (index, g.cell_of(mx, my)[1])
        chart = ('surface-edge', index, e['run'])
        out.chart(chart, runs[e['run']], max(tall[e['run']], 1e-3))
        for k in range(m - 1):
            corners = [pa[k], pa[k + 1], pb[k + 1], pb[k]]
            ns = [na[k], na[k + 1], nb[k + 1], nb[k]]
            uv = [(e['ta'] / ru + ou, -pa[k][2] / rv + ov), (e['ta'] / ru + ou, -pa[k + 1][2] / rv + ov),
                  (e['tb'] / ru + ou, -pb[k + 1][2] / rv + ov), (e['tb'] / ru + ou, -pb[k][2] / rv + ov)]
            cuv = [(e['ta'], la[k]), (e['ta'], la[k + 1]), (e['tb'], lb[k + 1]), (e['tb'], lb[k])]
            out.quad(corners, ns, e['skin'], uv, chart, cuv)


def _repeat(skin):
    r = (skin.get('map') or {}).get('repeat', 256.0)
    return (float(r), float(r)) if isinstance(r, (int, float)) else (float(r[0]), float(r[1]))


def _offset(skin):
    o = (skin.get('map') or {}).get('offset', [0.0, 0.0])
    return float(o[0]), float(o[1])


def box(part):
    """[x0, x1, y0, y1, z0, z1] of the surface in its own frame: its outline grown by its edge's reach, from z0 to its
    highest height."""
    ring = _dense(part['outline'], 1.5)
    reach = max(o for o, _ in edge_points(part)) * MITRE_LIMIT
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return [min(xs) - reach, max(xs) + reach, min(ys) - reach, max(ys) + reach, float(part['z0']),
            max(float(h) for h in part['heights'])]


# ---------------------------------------------------------------------------------------------------- collision
def collision(part, tolerance, thickness, mode, index):
    """The surface's collision as convex pieces' corners [[(x, y, z)]] in the part's frame: 'land' and 'solid' filled
    from z0 up to a simplified copy of its top, with a piece under each face of its simplified edge; 'shell' its top
    followed `thickness` deep."""
    g = Grid(part)
    ring = outline.counter_clockwise(outline.simplify(_dense(part['outline'], max(tolerance, 1.0)), tolerance, True))
    try:
        pieces = outline.convex_pieces(ring)
    except ValueError:
        ring = _dense(part['outline'], max(tolerance, 1.0))
        pieces = outline.convex_pieces(ring)
    boxes = [_box2(p) for p in pieces]
    out = []
    for i0, j0, i1, j1 in _blocks(g, tolerance):
        square = [(i0 * g.cell, j0 * g.cell), (i1 * g.cell, j0 * g.cell), (i1 * g.cell, j1 * g.cell),
                  (i0 * g.cell, j1 * g.cell)]
        h = [g.at(i0, j0), g.at(i1, j0), g.at(i1, j1), g.at(i0, j1)]
        if _twisted(g, i0, j0, i1, j1):
            # (a twisted cell as two pieces along the diagonal it is drawn by: its top followed exactly)
            k = (0, 1, 2, 3) if abs(h[0] - h[2]) <= abs(h[1] - h[3]) else (1, 2, 3, 0)
            subjects = [[(square[a][0], square[a][1], h[a]) for a in (k[0], k[1], k[2])],
                        [(square[a][0], square[a][1], h[a]) for a in (k[0], k[2], k[3])]]
        else:
            subjects = [None]
        sb = _box2(square)
        for piece, pb in zip(pieces, boxes):
            if pb[0] >= sb[2] or pb[2] <= sb[0] or pb[1] >= sb[3] or pb[3] <= sb[1]:
                continue
            for tri in subjects:
                poly = _clip_convex(square if tri is None else [(x, y) for x, y, _ in tri], piece)
                if len(poly) < 3 or abs(outline.area(poly)) < 1.0:
                    continue
                tops = [(x, y, _block_height(g, i0, j0, i1, j1, x, y) if tri is None else _plane(tri, x, y))
                        for x, y in poly]
                if mode == 'shell':
                    lows = [(x, y, z - thickness) for x, y, z in tops]
                else:
                    lows = [(x, y, g.z0) for x, y, _ in tops]
                out.append(tops + lows)
    if mode != 'shell':
        out += _edge_pieces(part, g, ring)
    return out


def _box2(poly):
    return (min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly))


def _block_height(g, i0, j0, i1, j1, x, y):
    """The height across a block of cells from its four corners' heights (bilinear)."""
    fx = (x - i0 * g.cell) / ((i1 - i0) * g.cell)
    fy = (y - j0 * g.cell) / ((j1 - j0) * g.cell)
    fx, fy = min(max(fx, 0.0), 1.0), min(max(fy, 0.0), 1.0)
    h00, h10, h01, h11 = g.at(i0, j0), g.at(i1, j0), g.at(i0, j1), g.at(i1, j1)
    return h00 * (1 - fx) * (1 - fy) + h10 * fx * (1 - fy) + h01 * (1 - fx) * fy + h11 * fx * fy


def _plane(tri, x, y):
    """The height over (x, y) of the plane through three points."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d
    v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d
    return u * az + v * bz + (1 - u - v) * cz


# the cooker keeps one of two face normals within this of parallel (hulls.PARALLEL: UE3's GenerateHullData), and the
# game's line check takes a convex piece's saved face normals as its only axes (tile_world): a top's triangle tilted
# less than about 1.4 degrees from level, or from the top's other triangle, loses its own normal, and a trace down
# meets the piece on the plane of a kept normal through the corner farthest along it
_SNAP = 0.0003000000142492354


def _game_height(g, i0, j0, i1, j1, x, y):
    """The height a trace down meets a block's piece at (x, y), as the game's line check meets it: the lowest of the
    planes of its kept upward normals (level, and each of its top's two triangles that keeps its own), each through
    the corner farthest along it; where the cooker's order decides which of two near-parallel normals it keeps, the
    higher of the two outcomes."""
    sx, sy = (i1 - i0) * g.cell, (j1 - j0) * g.cell
    px, py = x - i0 * g.cell, y - j0 * g.cell
    c = [(0.0, 0.0, g.at(i0, j0)), (sx, 0.0, g.at(i1, j0)), (0.0, sy, g.at(i0, j1)), (sx, sy, g.at(i1, j1))]
    # the upper hull's two triangles (by the higher diagonal), each as its upward normal
    if c[0][2] + c[3][2] >= c[1][2] + c[2][2]:
        tris = [(c[0], c[1], c[3]), (c[0], c[3], c[2])]
    else:
        tris = [(c[0], c[1], c[2]), (c[1], c[3], c[2])]
    normals = []
    for a, b, d in tris:
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
        n = tuple(q / ln for q in n)
        normals.append(n if n[2] > 0 else tuple(-q for q in n))
    up = (0.0, 0.0, 1.0)

    def parallel(m, n):
        return abs(abs(m[0] * n[0] + m[1] * n[1] + m[2] * n[2]) - 1.0) < _SNAP

    kept = [n for n in normals if not parallel(n, up)]
    cases = [kept]
    if len(kept) == 2 and parallel(kept[0], kept[1]):
        cases = [[kept[0]], [kept[1]]]

    def plane(n):
        far = max(c, key=lambda q: n[0] * q[0] + n[1] * q[1] + n[2] * q[2])
        return far[2] - (n[0] * (px - far[0]) + n[1] * (py - far[1])) / n[2]
    top = max(q[2] for q in c)
    return max(min([top] + [plane(n) for n in case]) for case in cases)


def _blocks(g, tolerance):
    """The grid's cells merged into square blocks (a power of two cells a side, cut at the grid's end) while the
    heights within each stay within LAND_STAND of the block's top as a trace meets it (_game_height) where any of its
    cells is under STEEP degrees, within `tolerance` where all are steeper: [(i0, j0, i1, j1)] grid points. Heights too
    uneven for MAX_BLOCKS blocks at those limits are taken at limits an eighth larger, and again, until they fit
    (check P10 then finds the feet that stray), so its pieces are never more; a block's measures are worked out once
    (heights wild enough to need a limit past 256 were left there, after 38 passes, as a piece a cell: 32,000 pieces
    on a grid of 128 by 128, a minute and a half of hulls)."""
    stand, steep = LAND_STAND, tolerance
    seen = {}
    while True:
        out = _blocks_within(g, stand, steep, seen)
        if len(out) + sum(1 for b in out if _twisted(g, *b)) <= MAX_BLOCKS or stand > LOOSEST:
            return out
        stand, steep = stand * 1.125, steep * 1.125


def _twisted(g, i0, j0, i1, j1):
    """Whether a block is a single cell too twisted for one piece (collision makes it as two)."""
    if i1 - i0 != 1 or j1 - j0 != 1:
        return False
    return abs(g.at(i0, j0) + g.at(i1, j1) - g.at(i1, j0) - g.at(i0, j1)) / 2 > LAND_STAND


MAX_BLOCKS = 400            # a surface's land collision pieces at most (the game's large pieces carry 1 to about 50)
LOOSEST = 4 * 2 * HEIGHT_REACH  # _blocks: past a limit this loose every block fits (a block's heights all within it)


def _blocks_within(g, stand, tolerance, seen=None):
    size = 1
    while size < max(g.rows - 1, g.columns - 1):
        size *= 2
    out = []
    seen = {} if seen is None else seen

    def measures(i0, j0, i1, j1):
        """(how far the block's heights stray from its piece's top at most, its gentlest cell's slope), once a block."""
        key = (i0, j0, i1, j1)
        if key in seen:
            return seen[key]
        worst, gentlest = 0.0, 90.0
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                h = g.at(i, j)
                worst = max(worst, abs(h - _game_height(g, i0, j0, i1, j1, i * g.cell, j * g.cell)))
        for j in range(j0, j1):
            for i in range(i0, i1):
                gx = (g.at(i + 1, j) - g.at(i, j)) / g.cell
                gy = (g.at(i, j + 1) - g.at(i, j)) / g.cell
                gentlest = min(gentlest, math.degrees(math.atan(math.hypot(gx, gy))))
        seen[key] = worst, gentlest
        return worst, gentlest

    def fits(i0, j0, i1, j1):
        worst, gentlest = measures(i0, j0, i1, j1)
        # (measured against the piece's top as the game's trace meets it: its corners' upper hull, a triangle of it
        # within _SNAP of level met at its highest corner; a block with any cell a unit can stand on is held to the
        # standing limit; a single cell too twisted is made as two pieces: collision)
        limit = stand if gentlest < STEEP else tolerance
        return worst <= limit

    def split(i0, j0, s):
        i1, j1 = min(i0 + s, g.columns - 1), min(j0 + s, g.rows - 1)
        if i0 >= i1 or j0 >= j1:
            return
        if s == 1 or fits(i0, j0, i1, j1):
            out.append((i0, j0, i1, j1))
            return
        h = s // 2
        for dj in (0, h):
            for di in (0, h):
                split(i0 + di, j0 + dj, h)
    split(0, 0, size)
    return out


def _clip_convex(subject, clip):
    """The convex polygon `subject` cut by the convex polygon `clip` (counter-clockwise; Sutherland-Hodgman)."""
    out = list(subject)
    n = len(clip)
    for k in range(n):
        a, b = clip[k], clip[(k + 1) % n]
        inp, out = out, []
        if not inp:
            break

        def side(p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for idx, p in enumerate(inp):
            q = inp[(idx + 1) % len(inp)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _edge_pieces(part, g, ring):
    """A convex piece under each face of the edge's simplified profile, along each stretch of the simplified ring,
    down to z0 (an edge straight down has none: the top's pieces reach z0 at the outline)."""
    # (simplified in units: down taken as a share of the surface's greatest fall)
    fall = max(max(g.h) - g.z0, 1.0)
    profile = [(o, d / fall) for o, d in outline.simplify([(o, d * fall) for o, d in edge_points(part)], LAND_STAND)]
    if max(o for o, _ in profile) <= 1e-6:
        return []
    offsets = mitres(ring)
    out = []
    n = len(ring)
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        cols = []
        for p, (ox, oy) in ((a, offsets[k]), (b, offsets[(k + 1) % n])):
            h = g.height(p[0], p[1])
            drop = max(h - g.z0, 0.0)
            cols.append([(p[0] + ox * o, p[1] + oy * o, h - d * drop) for o, d in profile])
        for s in range(len(profile) - 1):
            top = [cols[0][s], cols[0][s + 1], cols[1][s + 1], cols[1][s]]
            out.append(top + [(x, y, g.z0) for x, y, _ in top])
    return out
