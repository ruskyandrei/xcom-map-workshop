"""Lines and outlines in a plane, for the made shapes (made shells plan, section 6.1): arcs cut into chords by a
tolerance, a line simplified and offset, an outline with holes triangulated (ear clipping, each hole bridged into the
outline) and cut into convex pieces (Hertel-Mehlhorn: the triangles merged across every edge whose two sides stay
convex), and the tests a part's check needs (area and its sign, a line crossing itself, a point inside).

Pure: a point is (x, y), an outline a list of points, closed by its last point joining its first. An outline that goes
counter-clockwise has a positive area. An arc is given by its bulge (a DXF polyline's): the tangent of a quarter of the
angle it turns through, positive when it turns counter-clockwise from its start to its end (its middle lies to the
right of the chord, seen going from start to end), 0 for a straight stretch; a bulge of 1 is a half circle."""
import math

EPS = 1e-9
NEAR_STRAIGHT = math.sin(math.radians(1.0))     # a corner bending less than a degree: on a straight run for a filling


# ---------------------------------------------------------------------------------------------------- measures
def area(poly):
    """The signed area of the outline `poly` (positive counter-clockwise)."""
    s = 0.0
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        s += x0 * y1 - x1 * y0
    return s / 2.0


def counter_clockwise(poly):
    """The outline turned to go counter-clockwise."""
    return list(poly) if area(poly) >= 0 else list(reversed(poly))


def clockwise(poly):
    return list(poly) if area(poly) <= 0 else list(reversed(poly))


def length(line, closed=False):
    pts = list(line) + ([line[0]] if closed and line else [])
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _segments_cross(a, b, c, d):
    """Whether the segments ab and cd cross at a point inside both (touching at an end does not count)."""
    d1, d2 = _cross(c, d, a), _cross(c, d, b)
    d3, d4 = _cross(a, b, c), _cross(a, b, d)
    scale = max(1.0, math.dist(a, b) * math.dist(c, d))
    if ((d1 > EPS * scale and d2 < -EPS * scale) or (d1 < -EPS * scale and d2 > EPS * scale)) and \
            ((d3 > EPS * scale and d4 < -EPS * scale) or (d3 < -EPS * scale and d4 > EPS * scale)):
        return True
    return False


def crossing(line, closed=False):
    """The first pair of stretches (i, j) of `line` that cross each other, or None. Neighbouring stretches are not
    compared (they share a point); stretches that only touch do not cross."""
    pts = list(line)
    n = len(pts)
    m = n if closed else n - 1
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % n]
        for j in range(i + 2, m):
            if closed and i == 0 and j == m - 1:
                continue
            c, d = pts[j], pts[(j + 1) % n]
            if _segments_cross(a, b, c, d):
                return i, j
    return None


def inside(point, poly):
    """Whether `point` lies inside the outline `poly` (even-odd; a point on an edge is either)."""
    x, y = point
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y):
            t = (y - y0) / (y1 - y0)
            if x < x0 + t * (x1 - x0):
                hit = not hit
    return hit


def convex(poly, tolerance=1e-7):
    """Whether the outline `poly` (either way round) is convex (corners on a straight run allowed)."""
    n = len(poly)
    if n < 3:
        return False
    sign = 0
    for k in range(n):
        c = _cross(poly[k], poly[(k + 1) % n], poly[(k + 2) % n])
        scale = max(1.0, math.dist(poly[k], poly[(k + 1) % n]) * math.dist(poly[(k + 1) % n], poly[(k + 2) % n]))
        if abs(c) <= tolerance * scale:
            continue
        s = 1 if c > 0 else -1
        if sign and s != sign:
            return False
        sign = s
    return sign != 0


# ---------------------------------------------------------------------------------------------------- arcs
def arc_steps(radius, angle, tolerance):
    """How many straight pieces an arc of `radius` turning through `angle` (radians) is cut into so that no chord
    strays further than `tolerance` from it (at least 1)."""
    if radius <= tolerance or abs(angle) < 1e-12:
        return 1 if radius <= tolerance else max(1, math.ceil(abs(angle) / (math.pi / 2)))
    step = 2.0 * math.acos(max(-1.0, min(1.0, 1.0 - tolerance / radius)))
    return max(1, math.ceil(abs(angle) / max(step, 1e-6) - 1e-9))


def arc_of(p0, p1, bulge):
    """The arc from p0 to p1 with `bulge`: dict(centre, radius, start (its angle at p0), turn (signed radians,
    counter-clockwise positive)), or None for a straight stretch."""
    if abs(bulge) < 1e-12 or math.dist(p0, p1) < 1e-12:
        return None
    turn = 4.0 * math.atan(bulge)
    chord = math.dist(p0, p1)
    radius = chord / (2.0 * abs(math.sin(turn / 2.0)))
    mx, my = (p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0
    dx, dy = (p1[0] - p0[0]) / chord, (p1[1] - p0[1]) / chord
    # the centre lies on the chord's perpendicular, to the left for a counter-clockwise turn of under a half circle
    h = radius * math.cos(turn / 2.0)
    side = 1.0 if turn > 0 else -1.0
    cx, cy = mx - dy * h * side, my + dx * h * side
    return dict(centre=(cx, cy), radius=radius, start=math.atan2(p0[1] - cy, p0[0] - cx), turn=turn)


def arc(p0, p1, bulge, tolerance):
    """The points of the arc from p0 to p1 (bulge `bulge`), p0 first, p1 left out: [(x, y)], cut by `tolerance`."""
    a = arc_of(p0, p1, bulge)
    if a is None:
        return [tuple(p0)]
    n = arc_steps(a['radius'], a['turn'], tolerance)
    out = [tuple(p0)]
    for k in range(1, n):
        t = a['start'] + a['turn'] * k / n
        out.append((a['centre'][0] + a['radius'] * math.cos(t), a['centre'][1] + a['radius'] * math.sin(t)))
    return out


def chords(points, closed, tolerance):
    """A line given as [(x, y, bulge)] (bulge the stretch from that point to the next; 0 or left out straight) as
    plain points, its arcs cut into chords."""
    pts = [(float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 and p[2] else 0.0) for p in points]
    out = []
    n = len(pts)
    for k in range(n if closed else n - 1):
        x0, y0, b = pts[k]
        x1, y1, _ = pts[(k + 1) % n]
        out += arc((x0, y0), (x1, y1), b, tolerance)
    if not closed and pts:
        out.append(pts[-1][:2])
    return out


# ---------------------------------------------------------------------------------------------------- lines
def simplify(line, tolerance, closed=False):
    """The line with the points it can do without (Douglas-Peucker: none strays further than `tolerance` from what is
    kept), its ends kept (a closed line keeps its first point and the one furthest from it)."""
    pts = [tuple(p) for p in line]
    if len(pts) < 3:
        return pts

    def run(a, b):
        keep = {a, b}
        stack = [(a, b)]
        while stack:
            i, j = stack.pop()
            if j <= i + 1:
                continue
            p, q = pts[i], pts[j % len(pts)]
            best, far = -1.0, None
            for k in range(i + 1, j):
                d = _distance_to_segment(pts[k], p, q)
                if d > best:
                    best, far = d, k
            if best > tolerance:
                keep.add(far)
                stack += [(i, far), (far, j)]
        return keep
    if not closed:
        keep = run(0, len(pts) - 1)
        return [pts[k] for k in sorted(keep)]
    far = max(range(len(pts)), key=lambda k: math.dist(pts[0], pts[k]))
    keep = run(0, far) | {k % len(pts) for k in run(far, len(pts))}
    return [pts[k] for k in sorted(keep)]


def _distance_to_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    if ll < 1e-18:
        return math.dist(p, a)
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def offset(line, distance, closed=False, limit=4.0):
    """The line moved `distance` to its left (negative: to its right), corners mitred (a mitre longer than `limit`
    times the distance is cut to that length along the bisector). Each point of the result is the point of the line
    it came from, moved."""
    pts = [tuple(map(float, p)) for p in line]
    n = len(pts)
    if n < 2:
        return pts
    def normal(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ll = math.hypot(dx, dy) or 1.0
        return (-dy / ll, dx / ll)
    out = []
    for k in range(n):
        prev = pts[k - 1] if (closed or k > 0) else None
        nxt = pts[(k + 1) % n] if (closed or k < n - 1) else None
        if prev is None:
            nx, ny = normal(pts[k], nxt)
            out.append((pts[k][0] + nx * distance, pts[k][1] + ny * distance))
            continue
        if nxt is None:
            nx, ny = normal(prev, pts[k])
            out.append((pts[k][0] + nx * distance, pts[k][1] + ny * distance))
            continue
        n0, n1 = normal(prev, pts[k]), normal(pts[k], nxt)
        mx, my = n0[0] + n1[0], n0[1] + n1[1]
        ml = math.hypot(mx, my)
        if ml < 1e-9:
            out.append((pts[k][0] + n0[0] * distance, pts[k][1] + n0[1] * distance))
            continue
        mx, my = mx / ml, my / ml
        cos_half = mx * n0[0] + my * n0[1]
        reach = distance / max(cos_half, 1e-9)
        if abs(reach) > abs(limit * distance):
            reach = math.copysign(abs(limit * distance), reach)
        out.append((pts[k][0] + mx * reach, pts[k][1] + my * reach))
    return out


# ---------------------------------------------------------------------------------------------------- triangles
# Triangulating an outline with holes by ear clipping, on the method of Mapbox's earcut (ISC licence): the outline a
# ring of linked points going counter-clockwise, each hole a ring going clockwise bridged into it from its leftmost
# point to the point of the outline a ray to the left meets first (or the one of least angle inside that triangle),
# the bridge's two ends written twice; points in one place or on a straight run between their neighbours filtered out
# as the clipping goes; and where no ear is left, local self-crossings cut off and then the ring split along a diagonal
# and each half clipped on its own. A grid of holes in line with each other, which plain ear clipping stalls on, goes
# through.
class _Node:
    __slots__ = ('i', 'x', 'y', 'prev', 'next', 'steiner')

    def __init__(self, i, x, y):
        self.i, self.x, self.y = i, x, y
        self.prev = self.next = None
        self.steiner = False


def _ring(points, first, counter):
    """A ring of linked nodes for points[first:] in their order, or reversed so it goes counter-clockwise (`counter`)
    or clockwise; its last node."""
    pts = points[first:]
    forward = (area(pts) > 0) == counter
    order = range(len(pts)) if forward else range(len(pts) - 1, -1, -1)
    last = None
    for k in order:
        node = _Node(first + k, pts[k][0], pts[k][1])
        if last is None:
            node.prev = node.next = node
        else:
            node.next, node.prev = last.next, last
            last.next.prev = node
            last.next = node
        last = node
    if last is not None and last.x == last.next.x and last.y == last.next.y:
        _remove(last)
        last = last.next
    return last


def _remove(p):
    p.next.prev = p.prev
    p.prev.next = p.next


def _area3(p, q, r):
    """Twice the signed area of the triangle pqr, negative when it turns counter-clockwise (earcut's sign)."""
    return (q.y - p.y) * (r.x - q.x) - (q.x - p.x) * (r.y - q.y)


def _equals(a, b):
    return a.x == b.x and a.y == b.y


def _filter(start, end=None):
    """The ring with its points in one place, and those on a straight run between their neighbours, taken out."""
    if start is None:
        return start
    end = end or start
    p = start
    while True:
        again = False
        if not p.steiner and (_equals(p, p.next) or _area3(p.prev, p, p.next) == 0):
            _remove(p)
            p = end = p.prev
            if p is p.next:
                break
            again = True
        else:
            p = p.next
        if not again and p is end:
            break
    return end


def _in_tri(ax, ay, bx, by, cx, cy, px, py):
    return ((cx - px) * (ay - py) >= (ax - px) * (cy - py) and (ax - px) * (by - py) >= (bx - px) * (ay - py)
            and (bx - px) * (cy - py) >= (cx - px) * (by - py))


def _is_ear(ear):
    a, b, c = ear.prev, ear, ear.next
    if _area3(a, b, c) >= 0:
        return False                # (reflex, or in line: no ear)
    p = c.next
    while p is not a:
        if (not (_equals(p, a) or _equals(p, b) or _equals(p, c))
                and _in_tri(a.x, a.y, b.x, b.y, c.x, c.y, p.x, p.y) and _area3(p.prev, p, p.next) >= 0):
            return False
        p = p.next
    return True


def _clip(ear, out, stage=0):
    if ear is None:
        return
    stop = ear
    while ear.prev is not ear.next:
        prev, nxt = ear.prev, ear.next
        if _is_ear(ear):
            out.append((prev.i, ear.i, nxt.i))
            _remove(ear)
            # (skipping the next point leaves fewer slivers)
            ear = stop = nxt.next
            continue
        ear = nxt
        if ear is stop:
            if stage == 0:
                _clip(_filter(ear), out, 1)
            elif stage == 1:
                ear = _cure(_filter(ear), out)
                _clip(ear, out, 2)
            else:
                _split(ear, out)
            break


def _cure(start, out):
    """Two neighbouring stretches that cross each other cut off as a triangle."""
    p = start
    while True:
        a, b = p.prev, p.next.next
        if not _equals(a, b) and _intersects(a, p, p.next, b) and _locally_inside(a, b) and _locally_inside(b, a):
            out.append((a.i, p.i, b.i))
            _remove(p)
            _remove(p.next)
            p = start = b
        p = p.next
        if p is start:
            break
    return _filter(p)


def _split(start, out):
    """The ring split along a diagonal inside it, each half clipped on its own."""
    a = start
    while True:
        b = a.next.next
        while b is not a.prev:
            if a.i != b.i and _valid_diagonal(a, b):
                c = _split_ring(a, b)
                a = _filter(a, a.next)
                c = _filter(c, c.next)
                _clip(a, out)
                _clip(c, out)
                return
            b = b.next
        a = a.next
        if a is start:
            break
    raise ValueError('the outline could not be cut into triangles')


def _valid_diagonal(a, b):
    return (a.next.i != b.i and a.prev.i != b.i and not _crosses_ring(a, b)
            and ((_locally_inside(a, b) and _locally_inside(b, a) and _middle_inside(a, b)
                  and (_area3(a.prev, a, b.prev) or _area3(a, b.prev, b)))
                 or (_equals(a, b) and _area3(a.prev, a, a.next) > 0 and _area3(b.prev, b, b.next) > 0)))


def _sign(v):
    return (v > 0) - (v < 0)


def _on_segment(p, q, r):
    return min(p.x, r.x) <= q.x <= max(p.x, r.x) and min(p.y, r.y) <= q.y <= max(p.y, r.y)


def _intersects(p1, q1, p2, q2):
    o1, o2 = _sign(_area3(p1, q1, p2)), _sign(_area3(p1, q1, q2))
    o3, o4 = _sign(_area3(p2, q2, p1)), _sign(_area3(p2, q2, q1))
    if o1 != o2 and o3 != o4:
        return True
    return ((o1 == 0 and _on_segment(p1, p2, q1)) or (o2 == 0 and _on_segment(p1, q2, q1))
            or (o3 == 0 and _on_segment(p2, p1, q2)) or (o4 == 0 and _on_segment(p2, q1, q2)))


def _crosses_ring(a, b):
    p = a
    while True:
        if p.i != a.i and p.next.i != a.i and p.i != b.i and p.next.i != b.i and _intersects(p, p.next, a, b):
            return True
        p = p.next
        if p is a:
            return False


def _locally_inside(a, b):
    if _area3(a.prev, a, a.next) < 0:
        return _area3(a, b, a.next) >= 0 and _area3(a, a.prev, b) >= 0
    return _area3(a, b, a.prev) < 0 or _area3(a, a.next, b) < 0


def _middle_inside(a, b):
    p, inside_, px, py = a, False, (a.x + b.x) / 2, (a.y + b.y) / 2
    while True:
        if ((p.y > py) != (p.next.y > py)) and p.next.y != p.y and \
                px < (p.next.x - p.x) * (py - p.y) / (p.next.y - p.y) + p.x:
            inside_ = not inside_
        p = p.next
        if p is a:
            return inside_


def _split_ring(a, b):
    """Two rings from one: a joined straight to b, and copies of the two going the other way; the copy of b."""
    a2, b2 = _Node(a.i, a.x, a.y), _Node(b.i, b.x, b.y)
    an, bp = a.next, b.prev
    a.next, b.prev = b, a
    a2.next, an.prev = an, a2
    b2.next, a2.prev = a2, b2
    bp.next, b2.prev = b2, bp
    return b2


def _sector_contains_sector(m, p):
    return _area3(m.prev, m, p.prev) < 0 and _area3(p.next, m, m.next) < 0


def _bridge_point(hole, outer):
    """The point of the ring `outer` a hole's leftmost point `hole` is joined to, or None."""
    p = outer
    hx, hy = hole.x, hole.y
    qx, m = -math.inf, None
    while True:
        if hy <= p.y and hy >= p.next.y and p.next.y != p.y:
            x = p.x + (hy - p.y) * (p.next.x - p.x) / (p.next.y - p.y)
            if hx >= x > qx:
                qx = x
                m = p if p.x < p.next.x else p.next
                if x == hx:
                    return m        # (the hole touches the outline there)
        p = p.next
        if p is outer:
            break
    if m is None:
        return None
    stop, mx, my = m, m.x, m.y
    tan_min = math.inf
    p = m
    while True:
        if hx >= p.x >= mx and hx != p.x and _in_tri(hx if hy < my else qx, hy, mx, my, qx if hy < my else hx, hy, p.x, p.y):
            tan = abs(hy - p.y) / (hx - p.x)
            if _locally_inside(p, hole) and (tan < tan_min or (tan == tan_min and (p.x > m.x or (p.x == m.x and _sector_contains_sector(m, p))))):
                m, tan_min = p, tan
        p = p.next
        if p is stop:
            break
    return m


def _leftmost(start):
    p = left = start
    while True:
        if p.x < left.x or (p.x == left.x and p.y < left.y):
            left = p
        p = p.next
        if p is start:
            return left


def triangulate(outline, holes=()):
    """The outline with its holes as triangles: (points [(x, y)], triangles [(i, j, k)] counter-clockwise), the points
    the outline's and then each hole's, as given. ValueError for an outline that crosses itself or has no area, or a
    hole outside it."""
    outer = [tuple(map(float, p)) for p in outline]
    if len(outer) < 3 or abs(area(outer)) < 1e-9:
        raise ValueError('an outline of no area')
    if crossing(outer, closed=True):
        raise ValueError('an outline that crosses itself')
    hs = [[tuple(map(float, p)) for p in h] for h in holes or [] if len(h) >= 3]
    for h in hs:
        if abs(area(h)) < 1e-9:
            raise ValueError('a hole of no area')
        if not all(inside(p, outer) or _on_outline(p, outer) for p in h):
            raise ValueError('a hole that is not inside its outline')
    points = list(outer)
    ring = _ring(points, 0, True)
    lefts = []
    for h in hs:
        first = len(points)
        points += h
        node = _ring(points, first, False)
        if node is node.next:
            node.steiner = True
        lefts.append(_leftmost(node))
    for hole in sorted(lefts, key=lambda n: (n.x, n.y)):
        bridge = _bridge_point(hole, ring)
        if bridge is None:
            raise ValueError('a hole could not be joined to its outline')
        back = _split_ring(bridge, hole)
        _filter(back, back.next)
        ring = _filter(bridge, bridge.next)
    tris = []
    _clip(ring, tris)
    return points, tris


def _on_outline(p, poly):
    return any(_distance_to_segment(p, a, b) < 1e-7 for a, b in zip(poly, poly[1:] + poly[:1]))


def convex_pieces(outline, holes=(), straight=1e-7):
    """The outline with its holes cut into convex pieces: [[(x, y)] counter-clockwise] (Hertel-Mehlhorn on
    triangulate's triangles: two pieces sharing an edge merged while the merge stays convex). `straight`: a corner
    bending less than this (the sine of its angle) counts as on a straight run, either way (NEAR_STRAIGHT for an
    end filled from a section of a game piece, whose runs are often a hair off straight: the ear clipping makes a
    sliver of three such points, which only a merge across them takes away)."""
    points, tris = triangulate(outline, holes)
    pieces = [list(t) for t in tris]
    merged = True
    while merged:
        merged = False
        edges = {}
        for pi, piece in enumerate(pieces):
            for k in range(len(piece)):
                edges.setdefault((piece[k], piece[(k + 1) % len(piece)]), pi)
        for pi, piece in enumerate(pieces):
            if piece is None:
                continue
            for k in range(len(piece)):
                a, b = piece[k], piece[(k + 1) % len(piece)]
                qi = edges.get((b, a))
                if qi is None or qi == pi or pieces[qi] is None:
                    continue
                other = pieces[qi]
                j = other.index(b)
                # the merge: this piece from b round to a, then the other from a round to b
                ring = piece[(k + 1):] + piece[:k + 1]          # starts at b, ends at a
                o = other[j:] + other[:j]                       # starts at b ... a
                ai = o.index(a)
                joined = ring + o[ai + 1:]
                if convex([points[v] for v in joined], straight):
                    # (a corner on a straight run is kept: the piece beside it has it, so no crack opens there)
                    pieces[pi] = joined
                    pieces[qi] = None
                    merged = True
                    break
            if merged:
                break
        pieces = [p for p in pieces if p is not None]
    return [[points[v] for v in p] for p in pieces]
