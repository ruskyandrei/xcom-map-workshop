"""A made shape's profile and its outline lines (made shells plan, section 3.1): a line of points in a plane, open or
closed, each stretch straight or an arc, each point a crease or smooth, each stretch with its skin and where across
the texture it lies; expanded here into the straight edges the parts are built from (made_shell_sweep.py,
made_shell_turn.py, made_shell_loft.py, made_shell_plate.py).

A profile's numbers: {closed (bool), points [[u, v, {arc?, crease?, skin?, band?}] ...], sides? (1 or 2),
thickness?, liningSkin?, edgeSkin?}, u across and v up (a plate's outline: x and y). A point's options are for the
stretch from it to the next point:
  arc     the stretch's bulge (outline.py: the tangent of a quarter of its turn, positive counter-clockwise; 0 or left
          out, straight), cut into chords by the shape's tolerance;
  skin    the stretch's skin (an index into the record's skins; left out, the stretch before it's, the first 0);
  band    [v0, v1]: where across its skin's texture the stretch lies, v0 at its start and v1 at its end (left out, the
          texture runs on up the profile by its skin's repeat);
and for the point itself:
  crease  true: a crease (each stretch keeps its own normal there), false: smooth (one normal, the two stretches'
          mean); left out, a crease where the line turns by more than SMOOTH_ANGLE.
An arc's own points are always smooth, each normal its radius's.

Which side a surface faces: its right, seen going along the line with u to the right and v up: a closed line drawn
counter-clockwise faces out; a vault's profile faces up and out when drawn from its right foot over to its left one
(counter-clockwise round what it covers).

How thick a surface is (made shells plan, 3.1): `sides` 1, its front alone; 2, its front and its back (the same
faces turned round); or a `thickness` (sides 1): the surface and a lining, the line moved that far to its left (behind
it, its corners mitred) and facing away, in `liningSkin` (left out, the line's first skin), with an open line's ends
closed across the thickness in `edgeSkin` (left out, the lining's), as are an opening's reveals. The thickness is in
the profile's own units, so a part that scales its profile (a sweep's taper, a loft's section) scales it with it. A
lined line is one closed ring (an open line: the surface, its far end, the lining back, its near end) or two (a
closed line: the surface and the lining inside it), wound as a closed line is, so everything that builds a closed
line builds it (`lined`)."""
import math

import outline

SMOOTH_ANGLE = 30.0     # a point left without `crease` is a crease where its line turns by more than this (degrees)
BAND_INSET = 0.002      # a band is drawn this far in from its edges (texture units), so the next band never bleeds in
THICKNESS = (0.25, 1000.0)      # a profile's thickness, least and most (game units)


class ProfileError(ValueError):
    """A profile that can't be built: (code, message)."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def back_order(seq):
    """A face's corners (or anything given a corner) for its back: the same corners turned round about the first,
    [a, b, c, d] to [a, d, c, b], so the back is split into the front's own triangles facing the other way (a ray
    then meets the two as one face drawn on both sides: geometry.doubled)."""
    seq = list(seq)
    return seq[:1] + seq[:0:-1]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def options(point):
    """A point's options (its third item, or {})."""
    return point[2] if len(point) > 2 and isinstance(point[2], dict) else {}


def check_line(points, closed, what, skins=None, least=2):
    """A line's points checked: [[a, b, {options}] ...], at least `least`, each option as the module says (skins:
    how many the record has, or None to leave them unchecked). ProfileError otherwise."""
    if not isinstance(points, list) or len(points) < least:
        raise ProfileError('line', '%s needs at least %d points' % (what, least))
    for k, p in enumerate(points):
        if not (isinstance(p, list) and len(p) in (2, 3) and _num(p[0]) and _num(p[1])
                and (len(p) == 2 or isinstance(p[2], dict))):
            raise ProfileError('point', '%s: point %d is [a, b] or [a, b, {options}] (it has %r)' % (what, k, p))
        o = options(p)
        unknown = sorted(set(o) - {'arc', 'crease', 'skin', 'band'})
        if unknown:
            raise ProfileError('option', '%s: point %d has options this editor does not know: %s'
                               % (what, k, ', '.join(unknown)))
        if 'arc' in o and not (_num(o['arc']) and abs(o['arc']) <= 1e3):
            raise ProfileError('arc', '%s: point %d\'s arc is a bulge, a number (it has %r)' % (what, k, o['arc']))
        if 'arc' in o and o['arc'] and not closed and k == len(points) - 1:
            raise ProfileError('arc', '%s: its last point starts no stretch, so it has no arc' % what)
        if 'crease' in o and not isinstance(o['crease'], bool):
            raise ProfileError('crease', '%s: point %d\'s crease is true or false' % (what, k))
        if 'skin' in o and not (isinstance(o['skin'], int) and not isinstance(o['skin'], bool) and o['skin'] >= 0
                                and (skins is None or o['skin'] < skins)):
            raise ProfileError('skin', '%s: point %d\'s skin is one of the record\'s %s skins (it has %r)'
                               % (what, k, skins if skins is not None else 'its', o['skin']))
        if 'band' in o and not (isinstance(o['band'], list) and len(o['band']) == 2 and all(_num(v) for v in o['band'])):
            raise ProfileError('band', '%s: point %d\'s band is [v0, v1] (it has %r)' % (what, k, o['band']))
    n = len(points)
    for k in range(n if closed else n - 1):
        a, b = points[k], points[(k + 1) % n]
        if math.dist(a[:2], b[:2]) < 1e-6:
            raise ProfileError('line', '%s: points %d and %d are in one place' % (what, k, (k + 1) % n))


def check_lining(holder, skins, what):
    """A profile's (or a loft's) sides, thickness, liningSkin and edgeSkin checked (ProfileError)."""
    if holder.get('sides', 1) not in (1, 2):
        raise ProfileError('sides', '%s: a profile has 1 or 2 sides' % what)
    if 'thickness' in holder:
        t = holder['thickness']
        if not (_num(t) and THICKNESS[0] <= t <= THICKNESS[1]):
            raise ProfileError('thickness', '%s: its thickness is %g to %g units (it has %r)' % (what, THICKNESS[0],
                                                                                              THICKNESS[1], t))
        if holder.get('sides', 1) != 1:
            raise ProfileError('sides', '%s: a surface with a thickness has 1 side (its lining is its back)' % what)
    for key in ('liningSkin', 'edgeSkin'):
        if key not in holder:
            continue
        if 'thickness' not in holder:
            raise ProfileError('thickness', '%s: its %s goes with a thickness' % (what, key))
        v = holder[key]
        if not (isinstance(v, int) and not isinstance(v, bool) and 0 <= v < skins):
            raise ProfileError('skin', "%s: its %s is one of the record's skins (it has %r)" % (what, key, v))


def thickness_of(holder):
    """(thickness, lining skin or None, edge skin or None) of a profile's (or a loft's) numbers; thickness None for a
    surface with no thickness."""
    if 'thickness' not in holder:
        return None, None, None
    return float(holder['thickness']), holder.get('liningSkin'), holder.get('edgeSkin')


def _right(dx, dy):
    ll = math.hypot(dx, dy)
    return (dy / ll, -dx / ll) if ll > 1e-12 else (0.0, 0.0)


def expand(points, closed, tolerance, repeat_v=None):
    """The line's straight edges: [dict(a (u, v), b, na (the normal at a, unit, in the plane), nb, skin, va, vb (the
    texture's v at its ends: its band's, or -t / repeat_v where t is the length up the line, or None without a
    repeat), run (the smooth run it is in), ta, tb (its ends' lengths along that run), stretch (the stretch of the
    numbers it is of))], and the runs' lengths [length]. `repeat_v`: {skin: its texture's repeat up the line}."""
    edges, opts = _edges(points, closed, tolerance, repeat_v)
    return _finish(edges, _smooth_joins(edges, opts, closed), closed)


def numbers(p, n):
    """The first `n` items of `p` as floats where they are numbers (a point's place), else None."""
    if isinstance(p, (list, tuple)) and len(p) >= n and all(_num(v) for v in p[:n]):
        return tuple(float(v) for v in p[:n])
    return None


def arc_bound(radius, angle, tolerance):
    """At most how many chords an arc of `radius` turning `angle` (radians) is cut into at `tolerance` (the sweep's
    and the turn's arc_steps: their step 2 acos(1 - tolerance / radius) is at least 2 sqrt(2 tolerance / radius)), for
    any numbers, with nothing made; a float, never past the count by more than 2)."""
    angle = abs(angle)
    if not radius > tolerance:
        return max(1.0, angle / (math.pi / 2) + 1.0)
    return angle * math.sqrt(radius / (8.0 * tolerance)) + 2.0


def line_size(points, closed, tolerance):
    """What the line comes to at `tolerance`, worked out from its numbers with nothing made (made_shell.limits_problem's
    measure, before the line is checked): dict(chords: each stretch's chords, as outline.arc cuts it, length (its arcs'
    length round them), box [u0, u1, v0, v1] its points and arcs stand in (an arc's whole circle), or None). A point
    that is not two numbers is passed over (the line's check refuses it)."""
    pts = [p for p in points if isinstance(p, (list, tuple)) and len(p) >= 2 and _num(p[0]) and _num(p[1])] \
        if isinstance(points, list) else []
    out = dict(chords=[], length=0.0, box=None)
    if not pts:
        return out
    box = [math.inf, -math.inf, math.inf, -math.inf]

    def take(u0, u1, v0, v1):
        box[0], box[1], box[2], box[3] = min(box[0], u0), max(box[1], u1), min(box[2], v0), max(box[3], v1)
    n = len(pts)
    for p in pts:
        take(float(p[0]), float(p[0]), float(p[1]), float(p[1]))
    for k in range(n if closed else n - 1):
        a, b = (float(pts[k][0]), float(pts[k][1])), (float(pts[(k + 1) % n][0]), float(pts[(k + 1) % n][1]))
        bulge = options(pts[k]).get('arc')
        info = outline.arc_of(a, b, float(bulge)) if _num(bulge) and abs(bulge) <= 1e3 else None
        if info is None:
            out['chords'].append(1)
            out['length'] += math.dist(a, b)
            continue
        r, c = info['radius'], info['centre']
        out['chords'].append(outline.arc_steps(r, info['turn'], tolerance))
        out['length'] += r * abs(info['turn'])
        take(c[0] - r, c[0] + r, c[1] - r, c[1] + r)
    out['box'] = box
    return out


def kept_points(points, closed, tolerance, simplify, most):
    """How many points a collision keeps of the line (dense at `tolerance`, then outline.simplify by `simplify`), or
    None where its points are more than `most` as drawn or are not a line's (line_size counts them then)."""
    if sum(line_size(points, closed, tolerance)['chords']) > most:
        return None
    try:
        check_line(points, closed, 'a line')       # (nothing is cut of a line its check refuses)
        return len(outline.simplify(dense(points, closed, tolerance), simplify, closed))
    except (ProfileError, TypeError, ValueError, IndexError, KeyError, ZeroDivisionError, OverflowError):
        return None


def chord_counts(points, closed, tolerance):
    """How many chords each stretch of the line is cut into by `tolerance`."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    n = len(pts)
    return [len(outline.arc(pts[k], pts[(k + 1) % n], float(options(points[k]).get('arc') or 0.0), tolerance))
            for k in range(n if closed else n - 1)]


def expand_sections(lines, closed, tolerances, repeat_v=None):
    """Several lines of the same stretches (a loft's sections) expanded alike, so their edges match one for one: each
    stretch cut into as many chords in every line (the most any line's own tolerance asks for it), and a point smooth
    in all only where it is smooth in each. Each line carries its own options (a loft gives every line its first's
    skin, band and crease, and its own arc). Returns [(edges, runs)] as expand gives them, a pair a line."""
    counts = [max(c) for c in zip(*(chord_counts(line, closed, tol) for line, tol in zip(lines, tolerances)))]
    built = [_edges(line, closed, tol, repeat_v, counts) for line, tol in zip(lines, tolerances)]
    smooth = {}
    for edges, opts in built:
        for j, s in _smooth_joins(edges, opts, closed).items():
            smooth[j] = smooth.get(j, True) and s
    return [_finish(edges, smooth, closed) for edges, _ in built]


def _chain(a, b, bulge, tolerance, count=None):
    """The stretch from a to b with `bulge` as points, a and b among them: its arc cut by `tolerance`, or into `count`
    equal pieces (a straight stretch into equal lengths)."""
    if count is None:
        return outline.arc(a, b, bulge, tolerance) + [b]
    info = outline.arc_of(a, b, bulge)
    out = [tuple(a)]
    for k in range(1, count):
        if info is None:
            out.append((a[0] + (b[0] - a[0]) * k / count, a[1] + (b[1] - a[1]) * k / count))
        else:
            t = info['start'] + info['turn'] * k / count
            out.append((info['centre'][0] + info['radius'] * math.cos(t), info['centre'][1] + info['radius'] * math.sin(t)))
    return out + [b]


def _edges(points, closed, tolerance, repeat_v=None, counts=None):
    """The line's edges before its smooth points are known (expand's first step), and each point's options."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    opts = [options(p) for p in points]
    n = len(pts)
    m = n if closed else n - 1
    edges = []
    skin = 0
    total = 0.0
    for k in range(m):
        o = opts[k]
        skin = o.get('skin', skin)
        a, b = pts[k], pts[(k + 1) % n]
        bulge = float(o.get('arc') or 0.0)
        info = outline.arc_of(a, b, bulge)
        chain = _chain(a, b, bulge, tolerance, counts[k] if counts else None)
        # the stretch's length, for its band
        lengths = [math.dist(p, q) for p, q in zip(chain, chain[1:])]
        stretch_len = sum(lengths) or 1.0
        t = 0.0
        for i, (p, q) in enumerate(zip(chain, chain[1:])):
            if info is not None:
                # an arc's points take their radius's normal: away from the centre when it turns counter-clockwise
                # (the centre on the left), toward it otherwise
                c, r = info['centre'], info['radius']
                sgn = 1.0 if info['turn'] > 0 else -1.0
                na = (sgn * (p[0] - c[0]) / r, sgn * (p[1] - c[1]) / r)
                nb = (sgn * (q[0] - c[0]) / r, sgn * (q[1] - c[1]) / r)
            else:
                na = nb = _right(q[0] - p[0], q[1] - p[1])
            band = o.get('band')
            if band is not None:
                v0, v1 = float(band[0]), float(band[1])
                inset = math.copysign(min(BAND_INSET, abs(v1 - v0) / 4.0), v1 - v0) if v1 != v0 else 0.0
                lo, hi = v0 + inset, v1 - inset
                va, vb = lo + (hi - lo) * t / stretch_len, lo + (hi - lo) * (t + lengths[i]) / stretch_len
            elif repeat_v and repeat_v.get(skin):
                va, vb = -(total + t) / repeat_v[skin], -(total + t + lengths[i]) / repeat_v[skin]
            else:
                va = vb = None
            edges.append(dict(a=p, b=q, na=na, nb=nb, skin=skin, va=va, vb=vb, stretch=k, arc=info is not None,
                              inner=i > 0, length=lengths[i]))
            t += lengths[i]
        total += stretch_len
    if not edges:
        raise ProfileError('line', 'a line of no stretches')
    return edges, opts


def _turn_at(e0, e1):
    d0 = (e0['b'][0] - e0['a'][0], e0['b'][1] - e0['a'][1])
    d1 = (e1['b'][0] - e1['a'][0], e1['b'][1] - e1['a'][1])
    l0, l1 = math.hypot(*d0) or 1.0, math.hypot(*d1) or 1.0
    c = max(-1.0, min(1.0, (d0[0] * d1[0] + d0[1] * d1[1]) / (l0 * l1)))
    return math.degrees(math.acos(c))


def _smooth_joins(edges, opts, closed):
    """{j: whether the point between edges j - 1 and j is smooth (one normal) or a crease}."""
    joins = range(len(edges)) if closed else range(1, len(edges))
    smooth = {}
    for j in joins:
        e0, e1 = edges[j - 1], edges[j]
        if e1['inner']:
            smooth[j] = True        # (an arc's own point)
            continue
        o = opts[e1['stretch']]
        smooth[j] = (not o['crease']) if 'crease' in o else _turn_at(e0, e1) <= SMOOTH_ANGLE
    return smooth


def _finish(edges, smooth, closed):
    """The edges' normals made one at each smooth point (the two edges' mean), and their smooth runs: (edges, runs)."""
    for j in sorted(smooth):
        if smooth[j] and not edges[j]['inner']:     # (an arc's own points have their radius's normal already)
            e0, e1 = edges[j - 1], edges[j]
            mx, my = e0['nb'][0] + e1['na'][0], e0['nb'][1] + e1['na'][1]
            ml = math.hypot(mx, my)
            if ml > 1e-9:
                e0['nb'] = e1['na'] = (mx / ml, my / ml)
    # runs: broken at every crease (and at an open line's ends)
    runs, run, t = [], 0, 0.0
    for j, e in enumerate(edges):
        if j > 0 and not smooth.get(j, False):
            runs.append(t)
            run, t = run + 1, 0.0
        e['run'], e['ta'], e['tb'] = run, t, t + e['length']
        t += e['length']
    runs.append(t)
    if closed and smooth.get(0) and len(runs) > 1:
        # (a closed line smooth where it starts: its last run goes on into its first)
        last = runs.pop()
        for e in edges:
            if e['run'] == 0:
                e['ta'] += last
                e['tb'] += last
            elif e['run'] == len(runs):
                e['run'] = 0
        runs[0] += last
    return edges, runs


# ---------------------------------------------------------------------------------------------------- positions
def positions(edges):
    """Each edge's ends' places along the line from its first point (p0, p1: lengths), written on the edges."""
    t = 0.0
    for e in edges:
        e['p0'], e['p1'] = t, t + e['length']
        t += e['length']
    return t


def split_plan(edges, ts):
    """Where the line's edges are split so that it has a point at each length `ts` along it: {edge index: [fractions
    along it]} (a length at an existing point, or past the line's ends, splits nothing)."""
    positions(edges)
    plan = {}
    for t in sorted(set(float(v) for v in ts)):
        for i, e in enumerate(edges):
            if e['p0'] + 1e-6 < t < e['p1'] - 1e-6:
                plan.setdefault(i, []).append((t - e['p0']) / e['length'])
                break
    return plan


def apply_split(edges, plan):
    """The edges with those of `plan` (split_plan's) cut at its fractions: each piece of a straight chord, its normal,
    texture and lengths along its run taken in step, the new points smooth (the line's shape and shading unchanged)."""
    if not plan:
        return edges
    out = []
    for i, e in enumerate(edges):
        cuts = plan.get(i)
        if not cuts:
            out.append(e)
            continue
        fs = [0.0] + sorted(cuts) + [1.0]

        def at(f, e=e):
            n = _unit2((e['na'][0] + (e['nb'][0] - e['na'][0]) * f, e['na'][1] + (e['nb'][1] - e['na'][1]) * f))
            v = None if e['va'] is None else e['va'] + (e['vb'] - e['va']) * f
            return ((e['a'][0] + (e['b'][0] - e['a'][0]) * f, e['a'][1] + (e['b'][1] - e['a'][1]) * f), n, v,
                    e['ta'] + (e['tb'] - e['ta']) * f)
        for k, (f0, f1) in enumerate(zip(fs, fs[1:])):
            a, na, va, ta = at(f0)
            b, nb, vb, tb = at(f1)
            if k == 0:
                a, na, va, ta = e['a'], e['na'], e['va'], e['ta']
            if k == len(fs) - 2:
                b, nb, vb, tb = e['b'], e['nb'], e['vb'], e['tb']
            out.append(dict(e, a=a, b=b, na=na, nb=nb, va=va, vb=vb, ta=ta, tb=tb, length=math.dist(a, b),
                            inner=e['inner'] if k == 0 else True, cut=e.get('cut', False) if k == 0 else True))
    positions(out)
    return out


def _unit2(v):
    ll = math.hypot(v[0], v[1])
    return (v[0] / ll, v[1] / ll) if ll > 1e-12 else (0.0, 0.0)


def mirror_places(edges, ts):
    """For each length `ts` along the line, the length along it of the point mirrored about u = 0 (a profile its own
    mirror, whose turned end's far side meets that point): its nearest point on the line's edges. Points on u = 0
    have none."""
    positions(edges)
    out = []
    for t in ts:
        e = next((e for e in edges if e['p0'] - 1e-9 <= t <= e['p1'] + 1e-9), None)
        if e is None:
            continue
        f = (t - e['p0']) / max(e['length'], 1e-12)
        p = (e['a'][0] + (e['b'][0] - e['a'][0]) * f, e['a'][1] + (e['b'][1] - e['a'][1]) * f)
        if abs(p[0]) < 1e-6:
            continue
        q = (-p[0], p[1])
        best = None
        for g in edges:
            dx, dy = g['b'][0] - g['a'][0], g['b'][1] - g['a'][1]
            ll = dx * dx + dy * dy
            s = 0.0 if ll < 1e-18 else max(0.0, min(1.0, ((q[0] - g['a'][0]) * dx + (q[1] - g['a'][1]) * dy) / ll))
            d = math.hypot(g['a'][0] + s * dx - q[0], g['a'][1] + s * dy - q[1])
            if best is None or d < best[0]:
                best = (d, g['p0'] + s * g['length'])
        out.append(best[1])
    return out


# ---------------------------------------------------------------------------------------------------- thickness
def lined(edges, runs, closed, thickness, lining_skin=None, edge_skin=None, repeat_v=None, axis=False):
    """The line with a thickness (the module's notes): its edges (role 'outer', each its `of`: its own index), the
    lining (role 'lining', `of` the outer edge it lies behind), the line moved `thickness` to its left with its corners
    mitred, going the other way, its normals the outer's turned round, its texture up it by its skin's repeat; and an
    open line's two ends (role 'edge', `end` 0 or 1) across the thickness. `axis` (a turn's profile): a point on the
    axis (u 0) keeps its lining point there. Returns (edges, runs, twins {outer point: its lining point}, rings: the
    closed rings a flat end fills, [outline, hole?] as lists of points). ProfileError where the thickness is more than
    the line's bends allow (the lining turned back on itself)."""
    lining_skin = edges[0]['skin'] if lining_skin is None else lining_skin
    edge_skin = lining_skin if edge_skin is None else edge_skin
    pts = points_of(edges, closed)
    moved = _moved(pts, [bool(e.get('cut')) for e in edges] + ([] if closed else [False]), thickness, closed)
    if axis:
        moved = [(0.0, q[1]) if abs(p[0]) < 1e-9 else q for p, q in zip(pts, moved)]
    twins = dict(zip(pts, moved))
    outer = [dict(e, role='outer', of=i) for i, e in enumerate(edges)]
    for e in outer:
        da = (e['b'][0] - e['a'][0], e['b'][1] - e['a'][1])
        a2, b2 = twins[e['a']], twins[e['b']]
        if da[0] * (b2[0] - a2[0]) + da[1] * (b2[1] - a2[1]) <= 0:
            raise ProfileError('thickness', 'a thickness of %g is more than the profile bends allow near (%.1f, %.1f): '
                               'its lining turns back on itself there' % (thickness, e['a'][0], e['a'][1]))
    nruns = len(runs)
    rv = (repeat_v or {}).get(lining_skin)
    lining = []
    for i in range(len(outer) - 1, -1, -1):
        e = outer[i]
        a, b = twins[e['b']], twins[e['a']]
        lining.append(dict(e, a=a, b=b, na=(-e['nb'][0], -e['nb'][1]), nb=(-e['na'][0], -e['na'][1]), skin=lining_skin,
                           role='lining', of=i, run=nruns + e['run'], length=math.dist(a, b), stretch=None))
    # its texture up it, from its start; its lengths along each run in the run's own order (its outer run's backward)
    t = 0.0
    for e in lining:
        e['va'], e['vb'] = (-t / rv, -(t + e['length']) / rv) if rv else (None, None)
        t += e['length']
    out_runs = list(runs) + [0.0] * nruns
    for r in range(nruns):
        mine = sorted((e for e in lining if e['run'] == nruns + r), key=lambda e: -outer[e['of']]['ta'])
        s = 0.0
        for e in mine:
            e['ta'], e['tb'] = s, s + e['length']
            s += e['length']
        out_runs[nruns + r] = s
    combined = list(outer)
    rings = []
    if closed:
        combined += lining
        rings = [pts, [twins[p] for p in pts]]
        if abs(outline.area([twins[p] for p in pts])) > abs(outline.area(pts)):
            rings.reverse()         # (a line facing in: its lining outside it, the line the hole)
    else:
        ends = []
        for which, (a, b) in enumerate(((pts[-1], twins[pts[-1]]), (twins[pts[0]], pts[0]))):
            length = math.dist(a, b)
            n = _right(b[0] - a[0], b[1] - a[1])
            erv = (repeat_v or {}).get(edge_skin)
            ends.append(dict(a=a, b=b, na=n, nb=n, skin=edge_skin, va=0.0 if erv else None,
                             vb=-length / erv if erv else None, stretch=None, arc=False, inner=False, length=length,
                             role='edge', end=1 - which, run=len(out_runs), ta=0.0, tb=length, of=None))
            out_runs.append(length)
        combined += [ends[0]] + lining + [ends[1]]
        rings = [pts + [twins[p] for p in reversed(pts)]]
    return combined, out_runs, twins, rings


def _moved(pts, cut, thickness, closed):
    """The line's points moved `thickness` to its left (outline.offset): its own points by their corners' mitres, a
    point a split put on a chord (`cut`) at its place along the moved chord, so a split never makes a short edge that
    the offset would turn over."""
    own = [i for i, c in enumerate(cut) if not c]
    moved = [None] * len(pts)
    for i, q in zip(own, outline.offset([pts[i] for i in own], thickness, closed)):
        moved[i] = q
    for j, i in enumerate(own):
        if not closed and j + 1 == len(own):
            break
        nxt = own[(j + 1) % len(own)]
        a, b, qa, qb = pts[i], pts[nxt], moved[i], moved[nxt]
        k = (i + 1) % len(pts)
        while k != nxt:
            f = math.dist(a, pts[k]) / max(math.dist(a, b), 1e-12)
            moved[k] = (qa[0] + (qb[0] - qa[0]) * f, qa[1] + (qb[1] - qa[1]) * f)
            k = (k + 1) % len(pts)
    return moved


def mirrored(corners, normal, uv):
    """Whether a face's texture (`uv` at its `corners`, facing `normal`) is mirrored: its tangent frame's binormal
    running against the way v grows (made_mesh.tangent_frame's sign -1)."""
    import made_mesh
    return made_mesh.tangent_frame(list(corners[:3]), list(uv[:3]), normal)[1] < 0


def rings_of(edges, closed):
    """The closed rings a flat end of a line with no thickness fills: the line's points (an open one closed by the
    straight line between its ends)."""
    return [[e['a'] for e in edges] + ([] if closed else [edges[-1]['b']])]


def points_of(edges, closed):
    """Every point of the line's edges, in order (an open line's last end too)."""
    return [e['a'] for e in edges] + ([] if closed else [edges[-1]['b']])


def dense(points, closed, tolerance):
    """The line's points with its arcs cut into chords: [(a, b)]."""
    return outline.chords([(p[0], p[1], options(p).get('arc') or 0.0) for p in points], closed, tolerance)


def transform(uv, scale=1.0, roll=0.0):
    """A profile point scaled about the profile's origin and turned by `roll` (degrees, counter-clockwise)."""
    c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    u, v = uv[0] * scale, uv[1] * scale
    return (u * c - v * s, u * s + v * c)


def turn_normal(n, roll=0.0):
    c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    return (n[0] * c - n[1] * s, n[0] * s + n[1] * c)
