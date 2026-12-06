"""Openings in a made shape's surface (made shells plan, 3.1): a rectangle along a sweep, a turn or a loft left out (a
door, a window, a field's mouth), with a reveal as deep as the surface's thickness.

  openings  [{s0, s1, t0, t1}, ...]: from s0 to s1 along the surface and from t0 to t1 up its profile, where s is
            the distance its texture runs by (a sweep's along its path as drawn, its rounded corners as cut; a turn's
            round its largest radius from `from`; a loft's from its first section, its points' mean) and t the length
            along the profile's line from its first point, in the profile's own units (a loft's first section's)

The surface is made with a row at s0 and s1 and a point at t0 and t1 (on straight runs and chords, so its shape and
shading are unchanged), and the faces between them are left out of the surface and its lining alike. A surface with a
thickness gets reveals: faces across the thickness round the hole, in its edge skin; one with one or two sides has the
hole alone. Where an opening reaches an open profile's end (t0 0: a door from the floor) it has no reveal there, and
the end's own face across the thickness is left out across it. Openings may not overlap, nor reach a sweep's flat or
turned end. The collision ('shell') leaves the same hole, so a unit walks through a door in a made wall; a part with
'solid' collision keeps its collision whole (the compiler says so).

Pure: the parts call `check`, `rows_at`, `holed`, `reveals` and `split_line`."""
import math

import made_shell_profile as prof

EPS = 1e-6
MOST = 64           # openings a part may have


def check(openings, what):
    """A part's openings checked (ProfileError): {s0, s1, t0, t1} each, s0 < s1 and t0 < t1, none below 0, none
    overlapping another."""
    if not isinstance(openings, list) or len(openings) > MOST:
        raise prof.ProfileError('opening', '%s: its openings are a list of at most %d {s0, s1, t0, t1}' % (what, MOST))
    for k, o in enumerate(openings):
        if not (isinstance(o, dict) and set(o) == {'s0', 's1', 't0', 't1'} and all(prof._num(o[key]) for key in o)):
            raise prof.ProfileError('opening', '%s: opening %d is {s0, s1, t0, t1}, four numbers' % (what, k))
        if not (0 <= o['s0'] and o['s0'] + 0.5 <= o['s1'] and 0 <= o['t0'] and o['t0'] + 0.5 <= o['t1']):
            raise prof.ProfileError('opening', '%s: opening %d runs from s0 to s1 and from t0 to t1, each at least half a '
                                    'unit, none below 0' % (what, k))
    for i in range(len(openings)):
        for j in range(i + 1, len(openings)):
            a, b = openings[i], openings[j]
            if a['s0'] < b['s1'] - EPS and b['s0'] < a['s1'] - EPS and a['t0'] < b['t1'] - EPS and b['t0'] < a['t1'] - EPS:
                raise prof.ProfileError('opening', '%s: openings %d and %d overlap' % (what, i, j))


def s_values(openings):
    return sorted({float(v) for o in openings or [] for v in (o['s0'], o['s1'])})


def t_values(openings):
    return sorted({float(v) for o in openings or [] for v in (o['t0'], o['t1'])})


def fits(openings, length, line_length, ends_open, what):
    """Every opening within the surface: s within its length (strictly inside at an end that is not open: `ends_open`
    [start, end]), t within its profile's line. ProfileError otherwise."""
    for k, o in enumerate(openings or []):
        lo = 0.0 if ends_open[0] else EPS
        hi = length if ends_open[1] else length - EPS
        if o['s0'] < lo - EPS or o['s1'] > hi + EPS or (not ends_open[0] and o['s0'] <= EPS) or \
                (not ends_open[1] and o['s1'] >= length - EPS):
            raise prof.ProfileError('opening', '%s: opening %d runs from %g to %g along a surface %.1f long (it may '
                                    'reach only an open end)' % (what, k, o['s0'], o['s1'], length))
        if o['t1'] > line_length + 1e-3:
            raise prof.ProfileError('opening', '%s: opening %d reaches %g up a profile %.1f long' % (what, k, o['t1'],
                                                                                                    line_length))


def rows_at(values, v):
    """The index of the row at `v` in the rows' places `values` (sorted)."""
    best = min(range(len(values)), key=lambda j: abs(values[j] - v))
    if abs(values[best] - v) > 1e-4:
        raise ValueError('no row at %g' % v)
    return best


def holed(openings, s_a, s_b, edge, line_length=None, closed=True):
    """Whether the face between rows at s_a and s_b on `edge` (an outer or lining edge with its places p0, p1 along the
    line, or an open line's end across the thickness: role 'edge') lies in an opening."""
    for o in openings or []:
        if not (o['s0'] - EPS <= s_a and s_b <= o['s1'] + EPS):
            continue
        if edge.get('role') == 'edge':
            # (an open line's end, left out where an opening reaches that end of the profile)
            if (edge['end'] == 0 and o['t0'] <= EPS) or (edge['end'] == 1 and line_length is not None
                                                          and o['t1'] >= line_length - 1e-3):
                return True
            continue
        if o['t0'] - EPS <= edge['p0'] and edge['p1'] <= o['t1'] + EPS:
            return True
    return False


def _newell(pts):
    n = [0.0, 0.0, 0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    ll = math.sqrt(sum(v * v for v in n))
    return tuple(v / ll for v in n) if ll > 1e-12 else None


def _reveal(out, corners, toward, skin, ru, rv, uvs, chart, cuvs):
    n = _newell(list(corners))
    if n is None:
        return
    if sum(a * b for a, b in zip(n, toward)) < 0:
        n = tuple(-v for v in n)
    uv = [(u / ru, v / rv) for u, v in uvs]
    if prof.mirrored(corners, n, uv):
        uv = [(-u, v) for u, v in uv]
    out.quad(list(corners), [n] * 4, skin, uv, chart, cuvs)


def reveals(out, openings, rows, at, edges, twins, index, skins, edge_skin, line_length, closed, cut_of):
    """A thick surface's reveals round each opening, added to `out` (made_shell.Surface) in the part's frame: at its
    rows s0 and s1 the faces across the thickness on each outer edge the opening takes, and up its sides at t0 and t1
    the faces on each row between (none where the opening reaches an open profile's end). `rows`: the rows' places
    along; `at(row, point)`: a profile point's place at a row; `edges`: the lined line's; `twins`: {outer point: lining
    point}; `cut_of(row interval)`: the cut a face between two rows is of."""
    outer = sorted((e for e in edges if e.get('role') == 'outer'), key=lambda e: e['p0'])
    skin = skins[edge_skin]
    r = (skin.get('map') or {}).get('repeat', 256.0)
    ru, rv = (float(r), float(r)) if isinstance(r, (int, float)) else (float(r[0]), float(r[1]))

    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
    for k, o in enumerate(openings or []):
        j0, j1 = rows_at(rows, o['s0']), rows_at(rows, o['s1'])
        mine = [e for e in outer if o['t0'] - EPS <= e['p0'] and e['p1'] <= o['t1'] + EPS]
        if not mine:
            continue
        # across its rows: the jambs at s0 and s1, each facing into the hole
        for side, j, other in ((0, j0, j0 + 1), (1, j1, j1 - 1)):
            chart = ('reveal', index, k, side)
            t = 0.0
            depth = max(math.dist(at(j, e['a']), at(j, twins[e['a']])) for e in mine)
            length = sum(math.dist(at(j, e['a']), at(j, e['b'])) for e in mine)
            out.chart(chart, length, depth)
            out.cut = cut_of(j0 if side == 0 else j1 - 1)
            for e in mine:
                c = [at(j, e['a']), at(j, e['b']), at(j, twins[e['b']]), at(j, twins[e['a']])]
                step = math.dist(c[0], c[1])
                d0, d1 = math.dist(c[0], c[3]), math.dist(c[1], c[2])
                toward = sub(at(other, e['a']), at(j, e['a']))
                _reveal(out, c, toward, edge_skin, ru, rv, [(t, 0.0), (t + step, 0.0), (t + step, -d1), (t, -d0)], chart,
                        [(t, 0.0), (t + step, 0.0), (t + step, d1), (t, d0)])
                t += step
        # up its sides: the sill at t0 and the head at t1, facing into the hole
        for side, edge, key, inward in ((2, mine[0], mine[0]['a'], mine[0]['b']), (3, mine[-1], mine[-1]['b'], mine[-1]['a'])):
            if not closed and ((side == 2 and o['t0'] <= EPS) or (side == 3 and o['t1'] >= line_length - 1e-3)):
                continue
            chart = ('reveal', index, k, side)
            depth = max(math.dist(at(j, key), at(j, twins[key])) for j in range(j0, j1 + 1))
            out.chart(chart, rows[j1] - rows[j0], depth)
            for j in range(j0, j1):
                out.cut = cut_of(j)
                c = [at(j, key), at(j + 1, key), at(j + 1, twins[key]), at(j, twins[key])]
                s0, s1 = rows[j] - rows[j0], rows[j + 1] - rows[j0]
                d0, d1 = math.dist(c[0], c[3]), math.dist(c[1], c[2])
                toward = sub(at(j, inward), at(j, key))
                _reveal(out, c, toward, edge_skin, ru, rv, [(rows[j], 0.0), (rows[j + 1], 0.0), (rows[j + 1], -d1),
                                                             (rows[j], -d0)], chart,
                        [(s0, 0.0), (s1, 0.0), (s1, d1), (s0, d0)])


# ---------------------------------------------------------------------------------------------------- collision
def split_line(simple, line, ts, closed):
    """A collision's simplified line (`simple`, some of the drawn line `line`'s points) with a point added at each
    length `ts` along the drawn line, where it lies on it: (points, their places along the drawn line)."""
    dense = [tuple(p) for p in line]
    places = [0.0]
    m = len(dense) if closed else len(dense) - 1
    for k in range(m):
        places.append(places[-1] + math.dist(dense[k], dense[(k + 1) % len(dense)]))
    index = {}
    for k, p in enumerate(dense):
        index.setdefault(p, k)
    pts = [tuple(p) for p in simple]
    where = [places[index[p]] if p in index else 0.0 for p in pts]
    for t in ts:
        if any(abs(w - t) < 1e-6 for w in where):
            continue
        # the drawn line's point at t
        for k in range(m):
            if places[k] - 1e-9 <= t <= places[k + 1] + 1e-9:
                f = (t - places[k]) / max(places[k + 1] - places[k], 1e-12)
                a, b = dense[k], dense[(k + 1) % len(dense)]
                q = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                break
        else:
            continue
        for i in range(len(pts) if closed else len(pts) - 1):
            lo, hi = where[i], where[(i + 1) % len(pts)] if (i + 1) < len(pts) else places[-1]
            if lo < t < hi:
                pts.insert(i + 1, q)
                where.insert(i + 1, t)
                break
    return pts, where
