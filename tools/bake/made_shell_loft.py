"""A made shape's loft (made shells plan, 3.1): a surface between two or more sections of the same point count, in the
part's own frame. How a vault turns into a lower rounded side, a nose, a fairing.

  sections  [{at, turn, scale, points, crease}, ...], two to MAX_SECTIONS: each a profile placed in the part's frame.
            `points` [[u, v, {options}] ...] (made_shell_profile.py's line) lie in the section's own plane, u along its
            y axis and v along its z axis, the section standing at `at` ([x, y, z]; left out, the part's origin) turned
            by `turn` ([pitch, yaw, roll] in degrees, as a part is turned; left out, none: the section in the part's
            y-z plane, facing along x) and scaled by `scale` (one number, or [across, up]; 0 makes the section a point:
            a nose's tip, at either end only; left out, 1). Every section has as many points as the first. The first
            section's options (skin, band, crease) are every section's: a later section may give only its own `arc`
            for a stretch (straight in one section and an arc in the next is fine: each stretch is cut into as many
            chords in every section as its roundest needs). `crease` true: the surface creases at this section (each
            side its own normals and charts); left out, it runs on smoothly through it.
            A free section, {free: true, points, crease}: its points [[x, y, z, {options}] ...] stand in the part's
            frame itself, in no plane (an open edge's line, as shapes/fit.py bridge carries one to another); no `at`,
            `turn`, `scale` or arcs. It takes the plane square to the way the loft goes there (from the section before
            to the one after), its line laid on that plane from its first point toward its last as a profile's (u, v)
            for its lengths, bands and facing, and every point of the surface made there lands back on its own points;
            a lining (a thickness) stands behind each of them as far as the line's offset sets it, on that plane.
  closed    the sections' lines are closed loops (a tube); left out, open
  sides, thickness, liningSkin, edgeSkin    as a profile's (made_shell_profile.py): the thickness in the profile's own
            units, scaled with each section
  ends      [first, last]: 'open' (the default) or 'flat' (the section filled)
  endSkin   the flat ends' skin (left out, the first stretch's)
  openings  [{s0, s1, t0, t1}, ...]: made_shell_opening.py's, s along the loft (the distance its points have come from
            the first section, on average), t up the first section's line in its own units (each section's at the
            same place along the same stretch)

Its surface faces the profile's right, as a sweep's does: a vault's sections drawn from their right foot over to their
left face up and out, whichever way the sections follow one another. Sections that stand one after another along the
part's x carry a profile as a sweep along x does.

Along, the surface passes through each section's points on a smooth curve (a cubic through the sections, its tangents
from the sections either side as far apart as they are), straight between two sections, and broken at a creased
section. Between two sections it is cut into rows by the shape's tolerance (how far the curve strays from a straight
row), so a gentle fairing and a tight nose are equally smooth.

Texture: along the loft by its skin's repeat (u: the distance along, as openings measure it; it runs so the surface is
never mirrored, whichever way the sections follow one another); across by the first section's bands, each section's
band where its stretch is, or up each section's line by its skin's repeat. A corner's normal is the mean of the faces
round it on the same smooth run across and the same smooth stretch along. The lightmap has a chart for each smooth run
across on each smooth stretch along (a creased section, or one chart's length, starts a new one): the distance along by
the run's longest length across, each row's points at their own lengths across.

Each row's faces carry its number as their cut (made_shell.py cuts a large shape between rows: at a section, or at a
row between two, where the section there is worked out by the same curve, so either side holds the same points with the
same normals and texture).

The collision: 'shell', thin pieces behind the surface on a simplified line (each section's line simplified by the
collision's tolerance, a point kept in all where any section keeps it) along rows cut by that tolerance, as thick as
the collision says or, with a thickness, as the surface and its lining; 'solid', each row's section filled (the first
section's convex pieces, carried to every section). Openings: 'shell' leaves them out; 'solid' keeps its pieces whole."""
import itertools
import math

import made_shell_opening as opening
import made_shell_profile as prof
import outline
from made_shell_sweep import _repeat, _offset

MAX_SECTIONS = 128
MAX_STEPS = 256         # rows between two sections at most


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    ll = math.sqrt(_dot(a, a))
    return (a[0] / ll, a[1] / ll, a[2] / ll) if ll > 1e-12 else (0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------------- the numbers
def check(part, skins, what):
    """A loft's numbers checked (made_shell_profile.ProfileError)."""
    secs = part.get('sections')
    if not isinstance(secs, list) or not 2 <= len(secs) <= MAX_SECTIONS:
        raise prof.ProfileError('sections', '%s needs its sections, 2 to %d of them' % (what, MAX_SECTIONS))
    if not isinstance(part.get('closed', False), bool):
        raise prof.ProfileError('sections', '%s: its closed is true or false' % what)
    closed = bool(part.get('closed'))
    count = None
    for k, s in enumerate(secs):
        where = "%s's section %d" % (what, k)
        if _free(s):
            s = _free_checked(s, closed, where, skins, k)
        elif not isinstance(s, dict) or set(s) - {'at', 'turn', 'scale', 'points', 'crease'}:
            raise prof.ProfileError('sections', '%s is {at, turn, scale, points, crease}, or {free, points, crease}'
                                    % where)
        for key in ('at', 'turn'):
            if key in s and not (isinstance(s[key], list) and len(s[key]) == 3 and all(prof._num(v) for v in s[key])):
                raise prof.ProfileError('place', '%s: its %s is 3 numbers' % (where, key))
        sc = s.get('scale', 1.0)
        if not ((prof._num(sc) and 0 <= sc <= 100) or (isinstance(sc, list) and len(sc) == 2
                                                         and all(prof._num(v) and 0 <= v <= 100 for v in sc))):
            raise prof.ProfileError('scale', '%s: its scale is 0 to 100, one number or [across, up]' % where)
        if 0 < k < len(secs) - 1 and min(_scale(s)) <= 0:
            raise prof.ProfileError('scale', '%s: a section scaled to nothing is a tip, at the first or last alone' % where)
        if 'crease' in s and not isinstance(s['crease'], bool):
            raise prof.ProfileError('crease', '%s: its crease is true or false' % where)
        prof.check_line(s.get('points'), closed, where, skins, least=3 if closed else 2)
        if k > 0:
            extra = sorted({key for p in s['points'] for key in prof.options(p)} - {'arc'})
            if extra:
                raise prof.ProfileError('option', "%s: a later section gives only its own arcs (its first section's "
                                        'options are every section\'s; it has %s)' % (where, ', '.join(extra)))
        if count is None:
            count = len(s['points'])
        elif len(s['points']) != count:
            raise prof.ProfileError('sections', '%s has %d points, the first %d: every section has as many'
                                    % (where, len(s['points']), count))
    if all(min(_scale(s)) <= 0 for s in (secs[0], secs[-1])) and len(secs) == 2:
        raise prof.ProfileError('scale', '%s: a loft between two tips makes nothing' % what)
    prof.check_lining(part, skins, what)
    ends = part.get('ends', ['open', 'open'])
    if not (isinstance(ends, list) and len(ends) == 2 and all(e in ('open', 'flat') for e in ends)):
        raise prof.ProfileError('ends', "%s: its ends are two of 'open' and 'flat'" % what)
    if 'endSkin' in part and not (isinstance(part['endSkin'], int) and not isinstance(part['endSkin'], bool)
                                  and 0 <= part['endSkin'] < skins):
        raise prof.ProfileError('skin', "%s: its endSkin is one of the record's skins" % what)
    if 'openings' in part:
        opening.check(part['openings'], what)


def _scale(section):
    s = section.get('scale', 1.0)
    return (float(s), float(s)) if isinstance(s, (int, float)) else (float(s[0]), float(s[1]))


def size(part, at, rows=None):
    """What the loft comes to, from its numbers with nothing made (made_shell.limits_problem, before they are
    checked): dict(triangles, pieces, points, area) as made_shell_sweep.size gives them, `pairs` of sections, and
    `rows`: the rows along taken for them, each pair of sections its most (MAX_STEPS) unless `rows` gives them
    (exact_rows')."""
    secs = [s for s in part.get('sections') if isinstance(s, dict)] if isinstance(part.get('sections'), list) else []
    closed = bool(part.get('closed'))
    openings = part.get('openings') if isinstance(part.get('openings'), list) else []
    counts, places, lengths, reaches = [], [], [], []
    for s in secs:
        pts = s.get('points') if isinstance(s.get('points'), list) else []
        if _free(s):
            three = [q for q in (prof.numbers(p, 3) for p in pts) if q]
            n = len(three)
            counts.append([1] * (n if closed else max(n - 1, 0)))
            c = _centre(three) if three else (0.0, 0.0, 0.0)
            places.append(c)
            lengths.append(sum(math.dist(three[k], three[(k + 1) % n]) for k in range(n if closed else n - 1)) if n > 1
                           else 0.0)
            reaches.append(max([math.dist(q, c) for q in three] or [0.0]))
            continue
        sc = s.get('scale', 1.0)
        su = max([abs(float(v)) for v in (sc if isinstance(sc, list) else [sc]) if prof._num(v)] or [1.0])
        line = prof.line_size(pts, closed, at['lines'] / su if su > 0 else 1e9)
        counts.append(line['chords'])
        places.append(prof.numbers(s.get('at'), 3) or (0.0, 0.0, 0.0))
        lengths.append(line['length'] * su)
        reaches.append(max(abs(v) for v in line['box']) * su if line['box'] else 0.0)
    # (each stretch's most in any section; sections of different counts, which its check refuses, each taken whole)
    across = sum(max(c) for c in itertools.zip_longest(*counts, fillvalue=0)) if counts else 0
    across += 2 * len(openings)
    lined = 'thickness' in part
    if lined:
        across = 2 * across + 2
    pairs = max(len(secs) - 1, 0)
    if rows is None:
        rows = dict(drawn=pairs * MAX_STEPS, collision=pairs * MAX_STEPS)
    tris = 2 * (rows['drawn'] + 1 + 2 * len(openings)) * across * (2 if part.get('sides') == 2 else 1)
    tris += 4 * len(openings) * (across + rows['drawn']) + 2 * 2 * (across + 2)
    if 'area' in rows:          # (its lining's among its edges there)
        area = rows['area'] * (2 if part.get('sides') == 2 else 1)
    else:
        area = sum((math.dist(places[k], places[k + 1]) + reaches[k] + reaches[k + 1]) * max(lengths[k], lengths[k + 1])
                   for k in range(pairs)) * (2 if lined or part.get('sides') == 2 else 1)
    pieces = 0.0
    if at['mode'] == 'land' and not closed:
        pieces = pairs
    elif at['mode'] not in ('none', 'given'):
        # (a point kept in every section where any section's simplified line keeps it: exact_rows counts them; else
        # every section's kept)
        kept = rows.get('kept')
        if kept is None:
            each = []
            for s in secs:
                pts = s.get('points') if isinstance(s.get('points'), list) else []
                sc = s.get('scale', 1.0)
                su = max([abs(float(v)) for v in (sc if isinstance(sc, list) else [sc]) if prof._num(v)] or [1.0])
                got = None if _free(s) else prof.kept_points(pts, closed, max(at['collision'], 1.0) / su if su > 0
                                                              else 1e9, at['collision'], at['chords'])
                each.append((len(pts) if _free(s) else across) if got is None else got)
            kept = sum(each)
        pieces = (rows['collision'] + 1 + 2 * len(openings)) * (min(kept, across) + 2 * len(openings) + 2)
    return dict(triangles=tris, pieces=pieces, points=across, area=area, rows=rows, pairs=pairs)


CURVED = 1.2        # exact_rows: a loft's surface taken as this much more than the straight one between its sections


def exact_rows(part, at):
    """The rows along the loft as drawn and as its collision cuts them, worked out on its sections as the loft places
    them (Loft without its rows, and its Curve's steps: each section's points made, no row), about its area (the
    straight surface between its sections, CURVED more) and how many points of its sections its collision keeps
    (collision's own rule): dict(drawn, collision, area, kept?). For a loft whose numbers are checked."""
    lf = Loft(part, (), at['tolerance'], at['max_run'], rows=False)
    out = {}
    if at['collision']:
        prepared = _prepared(part)
        closed = bool(prepared.get('closed'))
        built = prof.expand_sections(_lines(prepared), closed, _tolerances(prepared, max(at['collision'], 1.0)))
        kept = set()
        for line in (prof.points_of(e, closed) for e, _ in built):
            index = {p: i for i, p in enumerate(line)}
            kept |= {index[p] for p in outline.simplify(line, at['collision'], closed) if p in index}
        out['kept'] = len(kept) + 2
    pairs = range(len(lf.curve.pts) - 1)
    for key, tolerance in (('drawn', at['tolerance']), ('collision', at['collision'] or at['tolerance'])):
        out[key] = sum(lf.curve.steps(k, tolerance, at['max_run']) for k in pairs)
    def triangle(p, q, r):
        n = _cross(_sub(q, p), _sub(r, p))
        return math.sqrt(_dot(n, n)) / 2
    area = 0.0
    for k in pairs:
        A, B = lf.curve.pts[k], lf.curve.pts[k + 1]
        for a, b in lf.index:
            area += triangle(A[a], A[b], B[b]) + triangle(A[a], B[b], B[a])
    out['area'] = area * CURVED
    return out


# ---------------------------------------------------------------------------------------------------- free sections
def _free(section):
    return isinstance(section, dict) and section.get('free') is True


def _free_checked(s, closed, where, skins, k):
    """A free section's numbers checked: a stand-in planar section with the same options (for the checks that follow
    in check), or ProfileError."""
    if set(s) - {'free', 'points', 'crease'}:
        raise prof.ProfileError('sections', '%s is free: {free, points, crease}, no at, turn or scale' % where)
    pts = s.get('points')
    if not isinstance(pts, list) or len(pts) < (3 if closed else 2):
        raise prof.ProfileError('sections', '%s needs its points, %d or more' % (where, 3 if closed else 2))
    two = []
    for i, p in enumerate(pts):
        if not (isinstance(p, list) and len(p) in (3, 4) and all(prof._num(v) for v in p[:3])
                and (len(p) == 3 or isinstance(p[3], dict))):
            raise prof.ProfileError('point', '%s: point %d is [x, y, z] or [x, y, z, {options}]' % (where, i))
        o = dict(p[3]) if len(p) == 4 else {}
        if 'arc' in o:
            raise prof.ProfileError('option', '%s is free: its stretches are straight (no arc)' % where)
        if i and all(abs(p[c] - pts[i - 1][c]) < 1e-6 for c in range(3)):
            raise prof.ProfileError('point', '%s: points %d and %d are one place' % (where, i - 1, i))
        two.append([float(i), 0.0] + ([o] if o else []))
    if closed:
        two = [[math.cos(2 * math.pi * i / len(two)), math.sin(2 * math.pi * i / len(two))] + q[2:]
               for i, q in enumerate(two)]
    out = dict(points=two)
    if 'crease' in s:
        out['crease'] = s['crease']
    return out


def _centre(points):
    return tuple(sum(p[c] for p in points) / len(points) for c in range(3))


def _prepared(part):
    """The part with each free section given its plane (the module's notes): {points (u, v) on it, crease, _axes
    (centre, y, z, x), _three (its own points), _two (their (u, v))}; a part with none as it is."""
    secs = part.get('sections') or []
    if not any(_free(s) for s in secs):
        return part
    centres = []
    for s in secs:
        if _free(s):
            centres.append(_centre([[float(v) for v in p[:3]] for p in s['points']]))
        else:
            place = _placer(s)
            centres.append(_centre([place(p) for p in s['points']]))
    closed = bool(part.get('closed'))
    out, prev_y = [], None
    for k, s in enumerate(secs):
        if not _free(s):
            out.append(s)
            prev_y = _frame(s)[1]
            continue
        three = [tuple(float(v) for v in p[:3]) for p in s['points']]
        c = centres[k]
        x = _unit(_sub(centres[min(k + 1, len(secs) - 1)], centres[max(k - 1, 0)]))
        if not any(x):
            raise prof.ProfileError('sections', "the loft's sections %d and %d stand in one place" % (max(k - 1, 0), k))
        flat = [_sub(_sub(p, c), _mul(x, _dot(_sub(p, c), x))) for p in three]
        y = _unit(_sub(flat[-1], flat[0])) if not closed else (0.0, 0.0, 0.0)
        if not any(y) or closed:
            # (a loop, or a line whose ends meet: its longest reach from its centre)
            far = max(flat, key=lambda q: _dot(q, q))
            y = _unit(far)
        if prev_y is not None and _dot(y, prev_y) < 0 and closed:
            y = _mul(y, -1.0)
        z = _unit(_cross(x, y))
        if not any(z):
            raise prof.ProfileError('sections', "the loft's free section %d lies along the way the loft goes" % k)
        y = _cross(z, x)
        two = [(_dot(q, y), _dot(q, z)) for q in flat]
        pts = [[u, v] + ([dict(p[3])] if len(p) == 4 else []) for (u, v), p in zip(two, s['points'])]
        made = dict(points=pts, _axes=(c, y, z, x), _three=three, _two=two)
        if 'crease' in s:
            made['crease'] = s['crease']
        out.append(made)
        prev_y = y
    return dict(part, sections=out)


def _frame(section):
    """(at, across, up, facing): the section's place and its turned y, z and x axes, in the part's frame."""
    if '_axes' in section:
        return section['_axes']
    import made_shell
    rows = made_shell.rotator(section.get('turn'))
    return tuple(float(v) for v in section.get('at', [0.0, 0.0, 0.0])), rows[1], rows[2], rows[0]


def _placer(section, behind=None):
    """The section's (u, v) to the part's frame. `behind` (a lined loft's): {lining point: the line's point it lies
    behind}, which a free section needs to set its lining off its own points."""
    if '_three' in section:
        return _free_placer(section, behind)
    at, y, z, _ = _frame(section)
    su, sv = _scale(section)
    return lambda p: _add(at, _add(_mul(y, p[0] * su), _mul(z, p[1] * sv)))


def _free_placer(section, behind=None):
    """A free section's (u, v) back to the part's frame: its own point where (u, v) is one of its points, else the
    place as far along its nearest stretch between its own two points (a point an opening put there). A lining point
    (`behind` names the line's point it lies behind) stands off that point's place as far as it does in (u, v), on
    the section's plane, so the lining keeps its thickness inside the surface there too."""
    three, two = section['_three'], section['_two']
    _, y, z, _ = section['_axes']
    index = {(round(u, 9), round(v, 9)): i for i, (u, v) in enumerate(two)}
    n = len(two)

    def place(p):
        o = behind.get((p[0], p[1])) if behind else None
        if o is not None:
            return _add(on_line(o), _add(_mul(y, p[0] - o[0]), _mul(z, p[1] - o[1])))
        return on_line(p)

    def on_line(p):
        i = index.get((round(p[0], 9), round(p[1], 9)))
        if i is not None:
            return three[i]
        best = None
        for j in range(n):
            a, b = two[j], two[(j + 1) % n]
            ab = (b[0] - a[0], b[1] - a[1])
            ll = ab[0] * ab[0] + ab[1] * ab[1]
            t = 0.0 if ll < 1e-18 else max(0.0, min(1.0, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / ll))
            d = math.hypot(a[0] + t * ab[0] - p[0], a[1] + t * ab[1] - p[1])
            if best is None or d < best[0]:
                best = (d, j, t)
        _, j, t = best
        return _add(three[j], _mul(_sub(three[(j + 1) % n], three[j]), t))
    return place


def _lines(part):
    """Each section's line with its first section's options and its own arcs."""
    first = part['sections'][0]['points']
    out = []
    for s in part['sections']:
        line = []
        for p0, p in zip(first, s['points']):
            o = {k: v for k, v in prof.options(p0).items() if k != 'arc'}
            if prof.options(p).get('arc'):
                o['arc'] = prof.options(p)['arc']
            line.append([p[0], p[1], o] if o else [p[0], p[1]])
        out.append(line)
    return out


def _tolerances(part, tolerance):
    """Each section's tolerance in its profile's own units (its scale's)."""
    return [tolerance / max(_scale(s)) if max(_scale(s)) > 0 else 1e9 for s in part['sections']]


def _structure(edges):
    """Each edge's two point numbers [(a, b)] and how many points: an edge starts where the edge before it ended,
    unless a ring starts there; a ring's last edge ends at its first point."""
    idx, n, first, first_point = [], 0, 0, None
    for i, e in enumerate(edges):
        if i > 0 and e['a'] == edges[i - 1]['b']:
            a = idx[-1][1]
        else:
            a, first, first_point = n, n, e['a']
            n += 1
        if i + 1 < len(edges) and edges[i + 1]['a'] == e['b']:
            b, n = n, n + 1
        elif e['b'] == first_point and i > first:
            b = first
        else:
            b, n = n, n + 1
        idx.append((a, b))
    return idx, n


# ---------------------------------------------------------------------------------------------------- along
def _places(rows_pts):
    """The distance along at each row: the mean of how far its points have come from the row before."""
    s = [0.0]
    for A, B in zip(rows_pts, rows_pts[1:]):
        s.append(s[-1] + sum(math.dist(a, b) for a, b in zip(A, B)) / len(A))
    return s


class Curve:
    """The surface along: through each section's points (`pts`: [section][point] in the part's frame) on a cubic
    (Hermite, its tangents Catmull-Rom's by the sections' spacing), straight between two sections, at an end and either
    side of a creased section (`creases`)."""

    def __init__(self, pts, creases, T=None):
        self.pts = pts
        self.T = list(T) if T is not None else _places(pts)
        m = len(pts)
        for k in range(m - 1):
            if self.T[k + 1] - self.T[k] < 1e-6:
                raise prof.ProfileError('sections', 'sections %d and %d of the loft are in one place' % (k, k + 1))
        self.tangents = []
        self.deviations = {}
        for k in range(m - 1):
            h = self.T[k + 1] - self.T[k]
            chord = [_mul(_sub(b, a), 1.0 / h) for a, b in zip(pts[k], pts[k + 1])]
            ms = chord if (k == 0 or creases[k]) else self._cr(k)
            me = chord if (k + 1 == m - 1 or creases[k + 1]) else self._cr(k + 1)
            self.tangents.append((ms, me))

    def _cr(self, j):
        h0, h1 = self.T[j] - self.T[j - 1], self.T[j + 1] - self.T[j]
        P = self.pts
        return [_mul(_add(_mul(_sub(P[j][i], P[j - 1][i]), h1 / h0), _mul(_sub(P[j + 1][i], P[j][i]), h0 / h1)),
                     1.0 / (h0 + h1)) for i in range(len(P[j]))]

    def at(self, k, f):
        """Every point's place at fraction f of the way from section k to k + 1."""
        if f <= 0.0:
            return list(self.pts[k])
        if f >= 1.0:
            return list(self.pts[k + 1])
        h = self.T[k + 1] - self.T[k]
        f2, f3 = f * f, f * f * f
        h00, h10, h01, h11 = 2 * f3 - 3 * f2 + 1, f3 - 2 * f2 + f, -2 * f3 + 3 * f2, f3 - f2
        ms, me = self.tangents[k]
        return [_add(_add(_mul(a, h00), _mul(ma, h10 * h)), _add(_mul(b, h01), _mul(mb, h11 * h)))
                for a, b, ma, mb in zip(self.pts[k], self.pts[k + 1], ms, me)]

    def _deviation(self, k):
        dev = 0.0
        a, b = self.pts[k], self.pts[k + 1]
        for q in range(1, 16):
            f = q / 16.0
            for p, pa, pb in zip(self.at(k, f), a, b):
                dev = max(dev, math.dist(p, _add(pa, _mul(_sub(pb, pa), f))))
        return dev

    def steps(self, k, tolerance, max_run=None):
        """The drawn and collision rows use the same curve with different tolerances."""
        if k not in self.deviations:
            self.deviations[k] = self._deviation(k)
        dev = self.deviations[k]
        n = max(1, int(math.ceil(math.sqrt(dev / tolerance) - 1e-9)))
        if max_run:
            n = max(n, int(math.ceil((self.T[k + 1] - self.T[k]) / max_run - 1e-9)))
        return min(n, MAX_STEPS)

    def rows(self, tolerance, max_run=None, splits=(), along=None):
        """The rows along: [dict(k, f, pts, s)], a row at every section and between them by `tolerance`, and one at each
        distance along of `splits` (an opening's), each row's s its distance along. `along` (a collision's): another
        loft's rows (a Loft) whose distances along these rows take, at the same section and fraction, and whose rows at
        `splits` they get too."""
        rows = []
        for k in range(len(self.pts) - 1):
            n = self.steps(k, tolerance, max_run)
            for j in range(n):
                rows.append(dict(k=k, f=j / n, pts=self.at(k, j / n)))
        rows.append(dict(k=len(self.pts) - 2, f=1.0, pts=list(self.pts[-1])))
        if along is not None:
            for row in rows:
                row['s'] = along.s_of(row['k'], row['f'])
            for v in sorted(splits or ()):
                k, f = along.kf_of(v)
                if all(abs(r['s'] - v) > 1e-6 for r in rows):
                    rows.append(dict(k=k, f=f, pts=self.at(k, f), s=float(v)))
            rows.sort(key=lambda r: r['s'])
            return rows
        for row, s in zip(rows, _places([r['pts'] for r in rows])):
            row['s'] = s
        for v in sorted(splits or ()):
            for j in range(len(rows) - 1):
                a, b = rows[j], rows[j + 1]
                if a['s'] + 1e-6 < v < b['s'] - 1e-6:
                    f = a['f'] + ((1.0 if b['k'] != a['k'] else b['f']) - a['f']) * (v - a['s']) / (b['s'] - a['s'])
                    rows.insert(j + 1, dict(k=a['k'], f=f, pts=self.at(a['k'], f), s=float(v)))
                    break
        return rows


# ---------------------------------------------------------------------------------------------------- the surface
class Loft:
    """A loft made ready (the module's notes): its sections' lines expanded alike, split at its openings and lined,
    each point's place at each row, and the rows' places along (`rows` False: its sections and its curve alone)."""

    def __init__(self, part, skins, tolerance, max_run=None, rows=True):
        part = _prepared(part)
        secs = part['sections']
        self.closed = bool(part.get('closed'))
        self.creases = [bool(s.get('crease')) for s in secs]
        repeat_v = {k: _repeat(s)[1] for k, s in enumerate(skins)}
        built = prof.expand_sections(_lines(part), self.closed, _tolerances(part, tolerance), repeat_v)
        self.line_length = prof.positions(built[0][0])
        self.openings = part.get('openings') or []
        if self.openings:
            plan = prof.split_plan(built[0][0], opening.t_values(self.openings))
            built = [(prof.apply_split(e, plan), r) for e, r in built]
        self.thickness, lining, edge = prof.thickness_of(part)
        self.twins = None
        if self.thickness:
            first = built[0][0][0]['skin']
            self.lining_skin = first if lining is None else lining
            self.edge_skin = self.lining_skin if edge is None else edge
            lined = [prof.lined(e, r, self.closed, self.thickness, self.lining_skin, self.edge_skin, repeat_v)
                     for e, r in built]
            self.twins, rings = lined[0][2], lined[0][3]
            behind = [{q: p for p, q in twins.items()} for _, _, twins, _ in lined]
            built = [(e, r) for e, r, _, _ in lined]
        else:
            rings = prof.rings_of(built[0][0], self.closed)
            behind = [None] * len(built)
        self.sections = built                               # [(edges, runs)] a section, alike one for one
        self.edges = built[0][0]
        self.index, self.count = _structure(self.edges)
        # each point's number by its place in the first section's line
        self.number = {}
        for e, (a, b) in zip(self.edges, self.index):
            self.number.setdefault(e['a'], a)
            self.number.setdefault(e['b'], b)
        self.rings = [[self.number[p] for p in ring] for ring in rings]
        # every point's place in each section, in the part's frame
        self.flat = []                                      # [section][point] (u, v) in its profile's units
        pts = []
        for s, (edges, _), back in zip(secs, built, behind):
            two = [None] * self.count
            for e, (a, b) in zip(edges, self.index):
                two[a], two[b] = e['a'], e['b']
            place = _placer(s, back)
            self.flat.append(two)
            pts.append([place(p) for p in two])
        self.curve = Curve(pts, self.creases)
        if not rows:
            return
        self.rows = self.curve.rows(tolerance, max_run, opening.s_values(self.openings))
        self.s = [r['s'] for r in self.rows]
        self.P = [r['pts'] for r in self.rows]

    def kf_of(self, s):
        """(section, fraction) of the row at distance s along."""
        for a, b in zip(self.rows, self.rows[1:]):
            if a['s'] - 1e-9 <= s <= b['s'] + 1e-9:
                fb = 1.0 if b['k'] != a['k'] else b['f']
                return a['k'], a['f'] + (fb - a['f']) * (s - a['s']) / max(b['s'] - a['s'], 1e-12)
        return self.rows[-1]['k'], 1.0

    def s_of(self, k, f):
        """The distance along of the row at fraction f from section k."""
        for a, b in zip(self.rows, self.rows[1:]):
            if a['k'] != k:
                continue
            fb = 1.0 if b['k'] != a['k'] else b['f']
            if a['f'] - 1e-12 <= f <= fb + 1e-12:
                return a['s'] + (b['s'] - a['s']) * (f - a['f']) / max(fb - a['f'], 1e-12)
        return self.s[-1] if k >= self.rows[-1]['k'] else 0.0


def build(part, out, skins, tolerance, index, max_run=None):
    """The loft's faces added to `out` (made_shell.Surface) in the part's frame. `max_run`: the longest run one chart
    takes along it."""
    part = _prepared(part)
    lf = Loft(part, skins, tolerance, max_run)
    secs = part['sections']
    frames = [_frame(s) for s in secs]
    edges, rows, P, S = lf.edges, lf.rows, lf.P, lf.s
    if lf.openings:
        ends = part.get('ends', ['open', 'open'])
        opening.fits(lf.openings, S[-1], lf.line_length, [ends[0] == 'open', ends[1] == 'open'], 'part %d' % index)
    nrows = len(rows)
    # each row interval's smooth stretch along (shading) and chart stretch (shading's, and one chart's length)
    group, chart_of, start_of = [], [], {}
    g = c = 0
    stretch_start = 0.0
    for j in range(nrows - 1):
        r = rows[j]
        at_section = r['f'] == 0.0 and 0 < r['k']
        if j > 0 and at_section and lf.creases[r['k']]:
            g, c, stretch_start = g + 1, c + 1, S[j]
        elif j > 0 and max_run and S[j + 1] - stretch_start > max_run + 1e-6:
            c, stretch_start = c + 1, S[j]
        group.append(g)
        chart_of.append(c)
        start_of.setdefault(c, S[j])
    span_of = {}                # each chart stretch's first and last rows
    for j, c in enumerate(chart_of):
        span_of[c] = (span_of.get(c, (j, j))[0], j + 1)

    def frac(j):
        r = rows[j]
        return r['k'], r['f']

    # each face's normal (area-weighted), facing the profile's right
    face_n = {}
    sums = {}
    for j in range(nrows - 1):
        k, f0 = frac(j)
        f1 = 1.0 if rows[j + 1]['k'] != k else rows[j + 1]['f']
        fm = (f0 + f1) / 2
        for ei, (e, (a, b)) in enumerate(zip(edges, lf.index)):
            c4 = [P[j][a], P[j][b], P[j + 1][b], P[j + 1][a]]
            n = [0.0, 0.0, 0.0]
            for p, q in zip(c4, c4[1:] + c4[:1]):
                n[0] += (p[1] - q[1]) * (p[2] + q[2])
                n[1] += (p[2] - q[2]) * (p[0] + q[0])
                n[2] += (p[0] - q[0]) * (p[1] + q[1])
            n = tuple(n)
            # (the profile's right, in this row: the edge's normals in the sections either side)
            ref = (0.0, 0.0, 0.0)
            for kk, w in ((k, 1 - fm), (k + 1, fm)):
                ee = lf.sections[kk][0][ei]
                _, y, z, _ = frames[kk]
                nn = (ee['na'][0] + ee['nb'][0], ee['na'][1] + ee['nb'][1])
                ref = _add(ref, _mul(_add(_mul(y, nn[0]), _mul(z, nn[1])), w))
            if _dot(n, ref) < 0:
                n = _mul(n, -1.0)
            face_n[(j, ei)] = n
            for row, p in ((j, a), (j, b), (j + 1, b), (j + 1, a)):
                key = (row, p, e['run'], group[j])
                sums[key] = _add(sums.get(key, (0.0, 0.0, 0.0)), n)

    def corner_n(j, row, p, e, ei):
        n = _unit(sums.get((row, p, e['run'], group[j]), (0.0, 0.0, 0.0)))
        return n if any(n) else _unit(face_n[(j, ei)])

    # each row's lengths across: each edge's ends' lengths along its run, and each run's length
    by_run = {}
    for ei, e in enumerate(edges):
        by_run.setdefault(e['run'], []).append(ei)
    for r in by_run:
        by_run[r].sort(key=lambda ei: edges[ei]['ta'])
    across, run_len = [], []
    for j in range(nrows):
        t_of, lengths = {}, {}
        for r, members in by_run.items():
            t = 0.0
            for ei in members:
                a, b = lf.index[ei]
                d = math.dist(P[j][a], P[j][b])
                t_of[ei] = (t, t + d)
                t += d
            lengths[r] = t
        across.append(t_of)
        run_len.append(lengths)
    # which way u runs: so that the surface is not mirrored (its first face of any size, mapped by repeats, tested)
    sign = 1.0
    for (j, ei), n in face_n.items():
        if _dot(n, n) > 1e-6 and edges[ei].get('role', 'outer') == 'outer':
            a, b = lf.index[ei]
            c4 = [P[j][a], P[j][b], P[j + 1][b], P[j + 1][a]]
            t0, t1 = across[j][ei]
            u3, u4 = across[j + 1][ei]
            if prof.mirrored(c4, _unit(n), [(S[j], -t0), (S[j], -t1), (S[j + 1], -u4), (S[j + 1], -u3)]):
                sign = -1.0
            break
    sides = int(part.get('sides', 1))
    charts = {}
    for j in range(nrows - 1):
        out.cut = (index, j)
        k, f0 = frac(j)
        f1 = 1.0 if rows[j + 1]['k'] != k else rows[j + 1]['f']
        c = chart_of[j]
        for ei, (e, (a, b)) in enumerate(zip(edges, lf.index)):
            if lf.openings and opening.holed(lf.openings, S[j], S[j + 1], e, lf.line_length, lf.closed):
                continue
            skin = skins[e['skin']]
            ru, _ = _repeat(skin)
            ou, ov = _offset(skin)
            corners = [P[j][a], P[j][b], P[j + 1][b], P[j + 1][a]]
            normals = [corner_n(j, j, a, e, ei), corner_n(j, j, b, e, ei), corner_n(j, j + 1, b, e, ei),
                       corner_n(j, j + 1, a, e, ei)]
            e0, e1 = lf.sections[k][0][ei], lf.sections[k + 1][0][ei]

            def v_at(key, f):
                va, vb = e0[key], e1[key]
                va = 0.0 if va is None else va
                vb = 0.0 if vb is None else vb
                return va + (vb - va) * f
            vs = [v_at('va', f0), v_at('vb', f0), v_at('vb', f1), v_at('va', f1)]
            us = [S[j], S[j], S[j + 1], S[j + 1]]
            uv = [(sign * u / ru + ou, v + ov) for u, v in zip(us, vs)]
            chart = ('loft', index, c, e['run'])
            if chart not in charts:
                first, last = span_of[c]
                width = S[last] - start_of[c]
                height = max(run_len[jj][e['run']] for jj in range(first, last + 1))
                charts[chart] = (width, height)
                out.chart(chart, width, height)
            s0 = start_of[c]
            ta, tb = across[j][ei]
            ua, ub = across[j + 1][ei]
            cuv = [(S[j] - s0, ta), (S[j] - s0, tb), (S[j + 1] - s0, ub), (S[j + 1] - s0, ua)]
            out.quad(corners, normals, e['skin'], uv, chart, cuv)
            if sides == 2:
                back = ('loft-back', index, c, e['run'])
                if back not in charts:
                    charts[back] = charts[chart]
                    out.chart(back, *charts[chart])
                out.quad(prof.back_order(corners), [_mul(n, -1.0) for n in prof.back_order(normals)], e['skin'],
                         [(2 * ou - u, v) for u, v in prof.back_order(uv)], back, prof.back_order(cuv))
    if lf.thickness and lf.openings:
        opening.reveals(out, lf.openings, S, lambda j, key: P[j][lf.number[key]], edges, lf.twins, index, skins,
                        lf.edge_skin, lf.line_length, lf.closed, lambda j: (index, j))
    for which, style in enumerate(part.get('ends', ['open', 'open'])):
        if style == 'flat':
            out.cut = (index, 0 if which == 0 else nrows - 2)
            _flat_end(lf, part, which, skins, frames, out, index)
    return lf


def _flat_end(lf, part, which, skins, frames, out, index):
    """A flat end: the first or last section's rings filled, facing away from the loft."""
    k = 0 if which == 0 else len(part['sections']) - 1
    su, sv = _scale(part['sections'][k])
    if min(su, sv) <= 0:
        return                                              # (a tip: nothing to fill)
    row = 0 if which == 0 else len(lf.rows) - 1
    near = 1 if which == 0 else len(lf.rows) - 2
    two = [(p[0] * su, p[1] * sv) for p in lf.flat[k]]
    rings = [[two[i] for i in ring] for ring in lf.rings]
    skin_index = part.get('endSkin', lf.edges[0]['skin'])
    skin = skins[skin_index]
    ru, rv = _repeat(skin)
    ou, ov = _offset(skin)
    normal = frames[k][3]
    centre = [sum(p[c] for p in lf.P[row]) / len(lf.P[row]) for c in range(3)]
    inner = [sum(p[c] for p in lf.P[near]) / len(lf.P[near]) for c in range(3)]
    if _dot(normal, _sub(inner, centre)) > 0:
        normal = _mul(normal, -1.0)
    try:
        pieces = outline.convex_pieces(rings[0], rings[1:], straight=outline.NEAR_STRAIGHT)
    except ValueError as error:
        raise prof.ProfileError('end', "part %d: its %s end can't be filled: %s" % (index, 'first' if which == 0 else 'last',
                                                                                  error))
    lo = (min(p[0] for p in rings[0]), min(p[1] for p in rings[0]))
    hi = (max(p[0] for p in rings[0]), max(p[1] for p in rings[0]))
    chart = ('loft-end', index, which)
    out.chart(chart, hi[0] - lo[0], hi[1] - lo[1])
    back_of = {}
    for i, p in enumerate(two):
        back_of.setdefault(tuple(round(c, 9) for c in p), i)
    flip = None
    for piece in pieces:
        corners = [lf.P[row][back_of[tuple(round(c, 9) for c in p2)]] for p2 in piece]
        if flip is None:
            flip = prof.mirrored(corners, normal, [(p2[0], -p2[1]) for p2 in piece])
        uv = [((-p2[0] if flip else p2[0]) / ru + ou, -p2[1] / rv + ov) for p2 in piece]
        cuv = [(p2[0] - lo[0], p2[1] - lo[1]) for p2 in piece]
        out.flat(corners, normal, skin_index, uv, chart, cuv)


# ---------------------------------------------------------------------------------------------------- collision
def collision(part, tolerance, thickness, mode, index, max_run=None, drawn_tolerance=1.5, skins=()):
    """The loft's collision as convex pieces' corners [[(x, y, z)]] in the part's frame (the module's notes);
    `drawn_tolerance` and `skins`: the shape's own, whose drawn loft these rows take their distances along from."""
    part = _prepared(part)
    secs = part['sections']
    closed = bool(part.get('closed'))
    tol = max(tolerance, 1.0)
    built = prof.expand_sections(_lines(part), closed, _tolerances(part, tol))
    openings = (part.get('openings') or []) if mode == 'shell' else []
    # (the loft as drawn, made just as build makes it: its distances along, which openings and these rows go by; a
    # distance along is the mean over a row's points, so it is the drawn line's points that set it)
    drawn = Loft(part, skins, drawn_tolerance, max_run)
    if openings:
        plan = prof.split_plan(built[0][0], opening.t_values(openings))
        built = [(prof.apply_split(e, plan), r) for e, r in built]
    prof.positions(built[0][0])
    lines = [prof.points_of(e, closed) for e, _ in built]
    n = len(lines[0])
    # a point kept in every section where any section's simplified line keeps it (and every opening's)
    kept = set()
    for line in lines:
        at = {p: i for i, p in enumerate(line)}
        kept |= {at[p] for p in outline.simplify(line, tolerance, closed) if p in at}
    places = [0.0]
    for e in built[0][0]:
        places.append(places[-1] + e['length'])
    for t in opening.t_values(openings):
        for i, w in enumerate(places[:n]):
            if abs(w - t) < 1e-6:
                kept.add(i)
    kept = sorted(kept | ({0, n - 1} if not closed else {0}))
    if len(kept) < 2:
        return []
    creases = [bool(s.get('crease')) for s in secs]
    scales = [_scale(s) for s in secs]
    if mode == 'shell':
        depth = float(part['thickness']) if 'thickness' in part else None
        pts, inner_of = [], []
        for s, line, (su, sv) in zip(secs, lines, scales):
            simple = [line[i] for i in kept]
            if depth is not None:
                moved = [(p[0] * su, p[1] * sv) for p in outline.offset(simple, depth, closed)]
            else:
                scaled = [(p[0] * su, p[1] * sv) for p in simple]
                moved = outline.offset(scaled, thickness, closed) if max(su, sv) > 0 else scaled
            at, y, z, _ = _frame(s)
            place = _placer(s)
            if '_three' in s:
                # (a free section, in no plane: each point behind set off its own point's place, as its lining is)
                inner = [_add(place(p), _add(_mul(y, q[0] - p[0]), _mul(z, q[1] - p[1]))) for p, q in zip(simple, moved)]
            else:
                inner = [_add(at, _add(_mul(y, q[0]), _mul(z, q[1]))) for q in moved]
            pts.append([place(p) for p in simple] + inner)
        m = len(kept)
        segs = [(q, (q + 1) % m) for q in range(m if closed else m - 1)]
        rings = [[a, b, m + b, m + a] for a, b in segs]
        spans = [(places[kept[a]], places[kept[b]] if b > a else places[n] if closed else places[kept[b]])
                 for a, b in segs]
    else:
        simple0 = [lines[0][i] for i in kept]
        try:
            pieces = outline.convex_pieces(simple0)
        except ValueError as error:
            raise prof.ProfileError('collision', "part %d: its first section can't be filled for its collision: %s"
                                    % (index, error))
        at0 = {tuple(round(c, 9) for c in p): q for q, p in enumerate(simple0)}
        rings = [[at0[tuple(round(c, 9) for c in p)] for p in piece] for piece in pieces]
        pts = [[_placer(s)(line[i]) for i in kept] for s, line in zip(secs, lines)]
        spans = None
    rows = Curve(pts, creases, drawn.curve.T).rows(tolerance, max_run, opening.s_values(openings), along=drawn)
    out = []
    for j in range(len(rows) - 1):
        for q, ring in enumerate(rings):
            if spans and openings and opening.holed(openings, rows[j]['s'], rows[j + 1]['s'],
                                                    dict(p0=spans[q][0], p1=spans[q][1])):
                continue
            out.append([rows[j]['pts'][i] for i in ring] + [rows[j + 1]['pts'][i] for i in ring])
    return out
