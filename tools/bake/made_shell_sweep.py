"""A made shape's sweep (made shells plan, 3.1): a profile carried along a path, in the part's own frame.

  path      {closed, points [[x, y, z, {corner?, radius?, scale?, roll?}] ...]}: a line in space. At each of its
            points the two runs meet on the bisecting plane: corner 'mitre' a crease there (an outside corner a hip,
            an inside one a valley), corner 'smooth' shaded and textured on across it (a curve given by its points);
            left out, smooth where the path turns by SMOOTH_ANGLE or less and a mitre where it turns more, as a
            profile's point is; corner 'round' by an arc of `radius` tangent to both runs, cut into chords by the
            shape's tolerance and smooth all along it; corner 'fillet' a mitre whose crease is rounded off, as the
            game's rounded hips are (the abductor's roof corner, 41): every profile point's own line turns the
            corner on an arc of `radius`, or of its distance from the path where that is less (so the path's own
            line, a ridge, keeps its corner and meets the pieces beside it), all its arcs cut into the same chords
            (FILLET_STEP degrees at most, an even count) and shaded smooth. The profile there is scaled by `scale`
            (a taper) and turned by `roll` (degrees, counter-clockwise seen looking back along the path); a rounded
            corner's arc takes its point's scale and roll all along it. An open path's first or last point may carry
            `plane`
            [nx, ny, nz]: that end is cut on the plane through the point square to that normal (a part's end met
            to a wall at a slant: shapes/fit.py meet), its profile carried along the end run onto the plane as a
            mitre is carried onto its bisecting plane; a flat end there lies in the plane (no turned end with it).
  profile   made_shell_profile.py's numbers: u across, v up, its surface facing its right
  ends      [start, end] of an open path: 'open', 'flat' (the profile filled where it ends; an open profile closed
            by the straight line between its ends) or {turn: degrees} (the profile's half on the right of u = 0 turned
            about the line u = 0 outward, 180 degrees closing it: a vault's rounded end, a pipe's round end; the
            profile must be its own mirror about u = 0)
  endSkin   the flat ends' skin (left out, the profile's first stretch's)
  openings  [{s0, s1, t0, t1}, ...]: made_shell_opening.py's, s along the path as drawn (its rounded corners as cut)

The profile's frame on each straight run: along the run (t), up (the record's z made square to the run; a run
straight up takes the run before it's up, or the record's x), across = up x along, so a profile point (u, v) stands
at u across and v up, seen from ahead looking back along the path (u to the right). At a point where two runs meet,
each profile point is carried along the run coming in to the bisecting plane; the run going out starts from those
points, so the two runs share them and close without a gap or an overlap. A path that turns only about the vertical
keeps the profile exact on every run; one that also climbs keeps it within a twist along the run after the turn.

The texture runs along the path: u is the distance along each run's own line from the path's start, over its skin's
repeat, so it restarts in step at each mitre and lies unstretched on every face; along a rounded corner and across a
smooth point it is the distance along the path's middle line, so it runs on without a break (pressed on the inside of
the bend, drawn out on the outside). Round a fillet each profile point's texture runs on along its own arc, at its own
length, from the run before up to the arc's middle and from the run after back to it, so it meets itself in the middle
as at a mitre (the game's rounded corner pieces do the same along their diagonal). A closed path smooth where it starts
takes the repeat nearest its skin's that goes round it a whole number of times, so the texture meets itself where it
began. Across the profile it runs by its bands. The lightmap has a chart for each smooth run of the profile on each
smooth stretch of the path (a crease, a mitre, a fillet's middle or an end starts a new one), unrolled: its length
along the path by its length up the profile. A run longer than the lightmap can hold in one chart (max_run) is cut
into equal runs.

A profile with a thickness (made_shell_profile.py) is swept as the closed ring it makes with its lining, so its flat
ends fill the ring and its turned ends turn it; its collision ('shell') is that ring's band, the profile's own
thickness in place of the record's.

Each run's faces carry its number as their cut (made_shell.py cuts a large shape between runs)."""
import math

import made_shell_opening as opening
import made_shell_profile as prof
import outline

SMOOTH_ANGLE = prof.SMOOTH_ANGLE    # a path point left without `corner` is smooth where its path turns by this or less
FILLET_STEP = 15.0                  # a fillet's arcs are cut into chords turning this many degrees at most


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


def rotate(v, axis, angle):
    """`v` turned by `angle` (radians) about the unit vector `axis` (Rodrigues)."""
    c, s = math.cos(angle), math.sin(angle)
    k = axis
    kv = _cross(k, v)
    kd = _dot(k, v)
    return tuple(v[i] * c + kv[i] * s + k[i] * kd * (1 - c) for i in range(3))


def arc_steps(radius, angle, tolerance):
    """How many chords an arc of `radius` turning `angle` (radians) takes so none strays more than `tolerance`."""
    if radius <= tolerance:
        return max(1, int(math.ceil(angle / (math.pi / 2))))
    step = 2.0 * math.acos(max(-1.0, 1.0 - tolerance / radius))
    return max(1, int(math.ceil(angle / step - 1e-9)))


def fillet_steps(radius, angle, tolerance):
    """How many chords a fillet's arcs take: as a rounded corner's of `radius` would, at least one every FILLET_STEP
    degrees, and an even count (its middle, where the texture meets itself, falls on a point)."""
    steps = max(arc_steps(radius, angle, tolerance), int(math.ceil(math.degrees(angle) / FILLET_STEP - 1e-9)), 2)
    return steps + steps % 2


def _rounded(pts, opts, closed, tolerance):
    """The path's points with each rounded corner made an arc: (points, options, smooth flags), every point of an
    arc smooth, a point 'smooth' smooth, one left without a corner smooth where the path turns by SMOOTH_ANGLE or
    less, an open path's ends and the rest mitres. A fillet is made the arc a rounded corner of its radius would be
    (its points the stations every profile point's own arc is cut at), each of its points' options holding
    `_fillet` (the corner, shared) and `_step` (which station); its middle is no smooth point, so the lightmap's
    charts are cut there. ProfileError where a radius is too large for the runs beside it."""
    n = len(pts)
    tangents = [0.0] * n
    arcs = {}
    for i in range(n):
        o = opts[i]
        if o.get('corner') not in ('round', 'fillet') or not (closed or 0 < i < n - 1):
            continue
        a, p, b = pts[i - 1], pts[i], pts[(i + 1) % n]
        t_in, t_out = _unit(_sub(p, a)), _unit(_sub(b, p))
        cos = max(-1.0, min(1.0, _dot(t_in, t_out)))
        angle = math.acos(cos)
        if angle < 1e-6:
            continue                        # (no corner: the runs are in line)
        if angle > math.pi - 1e-3:
            raise prof.ProfileError('corner', 'path point %d turns back on itself: it can\'t be rounded' % i)
        r = float(o['radius'])
        d = r * math.tan(angle / 2.0)
        tangents[i] = d
        arcs[i] = (t_in, t_out, angle, r, d)
    m = n if closed else n - 1
    for k in range(m):
        j = (k + 1) % n
        length = math.dist(pts[k], pts[j])
        if tangents[k] + tangents[j] > length + 1e-6:
            which = [i for i in (k, j) if tangents[i] > 0]
            raise prof.ProfileError('corner', 'path point %s: its radius is too large for its runs (the arc needs %.1f '
                                    'of a run %.1f long)' % (' and '.join(map(str, which)), tangents[k] + tangents[j],
                                                              length))
    out_pts, out_opts, smooth = [], [], []
    for i in range(n):
        if i not in arcs:
            if out_pts and math.dist(out_pts[-1], pts[i]) < 1e-6:
                if '_fillet' in out_opts[-1]:
                    raise prof.ProfileError('corner', 'path point %d: a fillet\'s arc can\'t take a whole run (its '
                                            'radius leaves no run between it and the point after it)' % i)
                # (a rounded corner whose arc takes the whole run ends on this point: one point, its own options)
                out_pts[-1], out_opts[-1] = pts[i], opts[i]
                continue
            out_pts.append(pts[i])
            out_opts.append(opts[i])
            smooth.append(_smooth_point(pts, opts, i, closed))
            continue
        t_in, t_out, angle, r, d = arcs[i]
        p = pts[i]
        start = _sub(p, _mul(t_in, d))
        toward = _unit(_sub(t_out, _mul(t_in, math.cos(angle))))
        centre = _add(start, _mul(toward, r))
        axis = _unit(_cross(t_in, t_out))
        fillet = opts[i].get('corner') == 'fillet'
        steps = fillet_steps(r, angle, tolerance) if fillet else arc_steps(r, angle, tolerance)
        keep = {key: opts[i][key] for key in ('scale', 'roll') if key in opts[i]}
        shared = dict(point=p, t_in=t_in, t_out=t_out, axis=axis, toward=toward, angle=angle, radius=r, steps=steps,
                      corner=i) if fillet else None
        for s in range(steps + 1):
            q = _add(centre, rotate(_sub(start, centre), axis, angle * s / steps))
            if out_pts and math.dist(out_pts[-1], q) < 1e-6:
                if fillet or '_fillet' in out_opts[-1]:
                    raise prof.ProfileError('corner', 'path point %d: a fillet\'s arc can\'t take a whole run (its '
                                            'radius leaves no run between it and the corner beside it)' % i)
                smooth[-1] = True           # (the arc starts where the run before it ended)
                continue
            out_pts.append(q)
            out_opts.append(dict(keep, _fillet=shared, _step=s) if fillet else dict(keep))
            smooth.append(not (fillet and s == steps // 2))
    if closed and len(out_pts) > 1 and math.dist(out_pts[0], out_pts[-1]) < 1e-6:
        if '_fillet' in out_opts[0] or '_fillet' in out_opts[-1]:
            raise prof.ProfileError('corner', 'a fillet\'s arc can\'t take a whole run (its radius leaves no run '
                                    'between it and the corner beside it)')
        out_pts.pop()
        out_opts.pop()
        smooth[0] = smooth[0] or smooth.pop()
    return out_pts, out_opts, smooth


def _smooth_point(pts, opts, i, closed):
    """Whether a point that is not rounded is smooth: 'smooth' yes, 'mitre' no, left out by how far the path turns
    there; an open path's ends never."""
    n = len(pts)
    if not closed and i in (0, n - 1):
        return False
    corner = opts[i].get('corner')
    if corner in ('smooth', 'mitre'):
        return corner == 'smooth'
    t_in, t_out = _unit(_sub(pts[i], pts[i - 1])), _unit(_sub(pts[(i + 1) % n], pts[i]))
    return math.degrees(math.acos(max(-1.0, min(1.0, _dot(t_in, t_out))))) <= SMOOTH_ANGLE


def _in_fillet(oa, ob):
    """Whether the run between points of these options lies along a fillet's arc (a chord between two of its
    stations: never cut, since every profile point's own arc is cut at its stations alone)."""
    return '_fillet' in oa and oa.get('_fillet') is ob.get('_fillet')


def _split(pts, opts, smooth, closed, splits):
    """Points added at the distances `splits` along the path (an opening's rows), on the runs they fall in: smooth, in
    line, their scale and roll between their ends'."""
    for v in sorted(splits or ()):
        n = len(pts)
        s = 0.0
        for k in range(n if closed else n - 1):
            a, b = pts[k], pts[(k + 1) % n]
            length = math.dist(a, b)
            if s + 1e-6 < v < s + length - 1e-6 and not _in_fillet(opts[k], opts[(k + 1) % n]):
                f = (v - s) / length
                q = tuple(a[i] + (b[i] - a[i]) * f for i in range(3))
                oa, ob = opts[k], opts[(k + 1) % n]
                o = {}
                for key, base in (('scale', 1.0), ('roll', 0.0)):
                    va, vb = float(oa.get(key, base)), float(ob.get(key, base))
                    if va != base or vb != base:
                        o[key] = va + (vb - va) * f
                pts = pts[:k + 1] + [q] + pts[k + 1:]
                opts = opts[:k + 1] + [o] + opts[k + 1:]
                smooth = smooth[:k + 1] + [True] + smooth[k + 1:]
                break
            s += length
    return pts, opts, smooth


def _divided(pts, opts, smooth, closed, max_run):
    """Runs longer than `max_run` cut into equal runs (their new points smooth, in line, the scale and roll between
    their ends')."""
    if not max_run:
        return pts, opts, smooth
    n = len(pts)
    m = n if closed else n - 1
    out_pts, out_opts, out_smooth = [], [], []
    for k in range(n):
        out_pts.append(pts[k])
        out_opts.append(opts[k])
        out_smooth.append(smooth[k])
        if k >= m or _in_fillet(opts[k], opts[(k + 1) % n]):
            continue
        a, b = pts[k], pts[(k + 1) % n]
        pieces = int(math.ceil(math.dist(a, b) / max_run - 1e-9))
        oa, ob = opts[k], opts[(k + 1) % n]
        for s in range(1, pieces):
            f = s / pieces
            q = tuple(a[i] + (b[i] - a[i]) * f for i in range(3))
            o = {}
            for key, base in (('scale', 1.0), ('roll', 0.0)):
                va, vb = float(oa.get(key, base)), float(ob.get(key, base))
                if va != base or vb != base:
                    o[key] = va + (vb - va) * f
            out_pts.append(q)
            out_opts.append(o)
            out_smooth.append(True)
    return out_pts, out_opts, out_smooth


class Path:
    """A sweep's path made ready: its points (rounded corners made arcs, over-long runs cut, a point at each distance
    of `splits`), runs, frames and the bisecting planes at its points. `tolerance` cuts the arcs; `max_run` the long
    runs (None: not cut)."""

    def __init__(self, path, tolerance=1.5, max_run=None, splits=()):
        pts = [tuple(float(v) for v in p[:3]) for p in path['points']]
        self.closed = bool(path.get('closed'))
        opts = [p[3] if len(p) > 3 and isinstance(p[3], dict) else {} for p in path['points']]
        pts, opts, smooth = _rounded(pts, opts, self.closed, tolerance)
        pts, opts, smooth = _divided(pts, opts, smooth, self.closed, max_run)
        pts, opts, smooth = _split(pts, opts, smooth, self.closed, splits)
        self.points, self.opts, self.smooth = pts, opts, smooth
        n = len(pts)
        m = n if self.closed else n - 1
        self.runs = []
        up_before = across_before = None
        for k in range(m):
            a, b = pts[k], pts[(k + 1) % n]
            d = _sub(b, a)
            ll = math.sqrt(_dot(d, d))
            t = _mul(d, 1.0 / ll)
            if abs(t[2]) < 0.999:
                up = _unit(_sub((0.0, 0.0, 1.0), _mul(t, t[2])))
            else:
                base = up_before if up_before is not None else (1.0, 0.0, 0.0)
                up = _unit(_sub(base, _mul(t, _dot(base, t))))
                if not any(up) and across_before is not None:
                    # (straight up after a level run, whose up lies along this one: its across kept)
                    up = _unit(_cross(t, across_before))
            up_before = up
            across_before = _cross(up, t)
            self.runs.append(dict(a=k, b=(k + 1) % n, t=t, up=up, across=across_before, length=ll))
        # the distance along the path at each point
        self.s = [0.0]
        for r in self.runs:
            self.s.append(self.s[-1] + r['length'])
        # the smooth stretches: runs joined by smooth points (a new one at each mitre, at a closed path's start, and
        # where a stretch would grow longer than one chart holds)
        self.stretch = []
        g, length = 0, 0.0
        for k, r in enumerate(self.runs):
            if k > 0 and (not self.smooth[r['a']] or (max_run and length + r['length'] > max_run + 1e-6)):
                g, length = g + 1, 0.0
            self.stretch.append(g)
            length += r['length']

    def scale_roll(self, i):
        o = self.opts[i]
        return float(o.get('scale', 1.0)), float(o.get('roll', 0.0))

    def incoming(self, i):
        """The run that comes into point i (None at an open path's start)."""
        if self.closed:
            return self.runs[i - 1] if i > 0 else self.runs[-1]
        return self.runs[i - 1] if i > 0 else None

    def outgoing(self, i):
        if self.closed:
            return self.runs[i % len(self.runs)]
        return self.runs[i] if i < len(self.runs) else None

    def fillet_at(self, i, uv):
        """At a fillet's station i, where the profile point `uv` stands and its own arc's radius: (point, radius).
        The point's line comes in along the run before the fillet and goes out along the run after it, meeting the
        other on the bisecting plane (the mitre's point); its arc, tangent to both, has the fillet's radius or the
        point's distance from the path across the turn where that is less."""
        o = self.opts[i]
        f, step = o['_fillet'], o['_step']
        come = self.incoming(i - step)
        scale, roll = self.scale_roll(i)
        u, v = prof.transform(uv, scale, roll)
        off = _add(_mul(come['across'], u), _mul(come['up'], v))
        t_in, axis, angle = f['t_in'], f['axis'], f['angle']
        m = _unit(_add(t_in, f['t_out']))
        corner = _add(_add(f['point'], off), _mul(t_in, -_dot(off, m) / _dot(t_in, m)))
        across_turn = _sub(off, _mul(axis, _dot(off, axis)))
        r = min(f['radius'], math.sqrt(_dot(across_turn, across_turn)))
        start = _sub(corner, _mul(t_in, r * math.tan(angle / 2.0)))
        centre = _add(start, _mul(f['toward'], r))
        return _add(centre, rotate(_sub(start, centre), axis, angle * step / f['steps'])), r

    def still(self, k, uv):
        """Whether profile point `uv` stays in one place along run k (a fillet's chord, where its arc has no
        radius: it stands on the path's own line, whose corner is kept)."""
        r = self.runs[k]
        oa, ob = self.opts[r['a']], self.opts[r['b']]
        return _in_fillet(oa, ob) and self.fillet_at(r['a'], uv)[1] < 1e-6

    def joint(self, i, uv):
        """Where the profile point `uv` (before its scale and roll) stands at path point i."""
        if '_fillet' in self.opts[i]:
            return self.fillet_at(i, uv)[0]
        scale, roll = self.scale_roll(i)
        u, v = prof.transform(uv, scale, roll)
        come, go = self.incoming(i), self.outgoing(i)
        frame = come or go
        o = _add(_mul(frame['across'], u), _mul(frame['up'], v))
        if come is None or go is None:
            m = self.end_plane(i)
            if m is None:
                return _add(self.points[i], o)
            return _add(_add(self.points[i], o), _mul(frame['t'], -_dot(o, m) / _dot(frame['t'], m)))
        m = _unit(_add(come['t'], go['t']))
        denom = _dot(come['t'], m)
        if denom < 1e-4:
            raise prof.ProfileError('fold', 'the path turns back on itself at its point %d' % i)
        lam = -_dot(o, m) / denom
        return _add(_add(self.points[i], o), _mul(come['t'], lam))

    def end_plane(self, i):
        """The unit normal of the plane an open path's end point i is cut on (its `plane` option), or None."""
        plane = self.opts[i].get('plane')
        if plane is None or self.closed or i not in (0, len(self.points) - 1):
            return None
        return _unit(tuple(float(v) for v in plane))

    def frame(self, i, run):
        """(across, up) for the normals at point i of `run`: the run's own, at a smooth point the mean of the two
        runs' (so the shading runs on round a rounded corner), and at a fillet's station the run before it's turned
        as far as that station is round its arcs (each arc's own way there)."""
        o = self.opts[i]
        if '_fillet' in o:
            f, step = o['_fillet'], o['_step']
            come = self.incoming(i - step)
            phi = f['angle'] * step / f['steps']
            return rotate(come['across'], f['axis'], phi), rotate(come['up'], f['axis'], phi)
        come, go = self.incoming(i), self.outgoing(i)
        if self.smooth[i] and come is not None and go is not None:
            return _unit(_add(come['across'], go['across'])), _unit(_add(come['up'], go['up']))
        return run['across'], run['up']

    def u_at(self, run_index, end, x, uv=None):
        """The distance along the path of point x of run `run_index` at its start (end 0) or end (end 1): along the
        run's own line, or at a smooth point along the path's middle line (the bisecting plane's distance). Along a
        fillet's chord (`uv` the profile point x is), the point's own: on the arc's first half the run before's u
        where its arc starts and its length round it since; on the second half the run after's where it ends, less
        its length round it still to come."""
        r = self.runs[run_index]
        i = r['a'] if end == 0 else r['b']
        oa, ob = self.opts[r['a']], self.opts[r['b']]
        if uv is not None and _in_fillet(oa, ob):
            f, step = self.opts[i]['_fillet'], self.opts[i]['_step']
            i0 = i - step
            last = i0 + f['steps']
            radius = self.fillet_at(i, uv)[1]
            phi = f['angle'] * step / f['steps']
            if max(oa['_step'], ob['_step']) <= f['steps'] // 2:
                base = self.s[i0] + (self.s[-1] if self.closed and i0 == 0 else 0.0)
                start = self.fillet_at(i0, uv)[0]
                return base + _dot(_sub(start, self.points[i0]), f['t_in']) + radius * phi
            end_point = self.fillet_at(last, uv)[0]
            return self.s[last] + _dot(_sub(end_point, self.points[last]), f['t_out']) - radius * (f['angle'] - phi)
        base = self.s[run_index] if end == 0 else self.s[run_index + 1]
        if '_fillet' in self.opts[i]:
            return base + _dot(_sub(x, self.points[i]), r['t'])     # (a run's end at a fillet's first or last station)
        come, go = self.incoming(i), self.outgoing(i)
        if self.smooth[i] and come is not None and go is not None:
            return base + _dot(_sub(x, self.points[i]), _unit(_add(come['t'], go['t'])))
        return base + _dot(_sub(x, self.points[i]), r['t'])


def check(part, skins, what):
    """A sweep's numbers checked (made_shell_profile.ProfileError)."""
    path = part.get('path')
    if not isinstance(path, dict) or not isinstance(path.get('points'), list):
        raise prof.ProfileError('path', '%s needs its path, {closed, points}' % what)
    pts = path['points']
    closed = bool(path.get('closed'))
    if len(pts) < (3 if closed else 2):
        raise prof.ProfileError('path', '%s: its path needs at least %d points' % (what, 3 if closed else 2))
    for k, p in enumerate(pts):
        if not (isinstance(p, list) and len(p) in (3, 4) and all(prof._num(v) for v in p[:3])
                and (len(p) == 3 or isinstance(p[3], dict))):
            raise prof.ProfileError('point', '%s: path point %d is [x, y, z] or [x, y, z, {options}]' % (what, k))
        o = p[3] if len(p) == 4 else {}
        unknown = sorted(set(o) - {'corner', 'radius', 'scale', 'roll', 'plane'})
        if unknown:
            raise prof.ProfileError('option', '%s: path point %d has options this editor does not know: %s'
                                    % (what, k, ', '.join(unknown)))
        corner = o.get('corner', 'mitre')
        if corner not in ('mitre', 'round', 'smooth', 'fillet'):
            raise prof.ProfileError('corner', "%s: path point %d's corner is 'mitre', 'smooth', 'round' or 'fillet'"
                                    % (what, k))
        if corner in ('round', 'fillet') and not (prof._num(o.get('radius')) and 0.5 <= o['radius'] <= 1e5):
            raise prof.ProfileError('corner', "%s: path point %d is rounded: its radius is 0.5 to 100,000" % (what, k))
        if 'radius' in o and corner not in ('round', 'fillet'):
            raise prof.ProfileError('corner', "%s: path point %d has a radius but its corner is not 'round' or "
                                    "'fillet'" % (what, k))
        if 'scale' in o and not (prof._num(o['scale']) and 0.01 <= o['scale'] <= 100):
            raise prof.ProfileError('scale', '%s: path point %d\'s scale is 0.01 to 100' % (what, k))
        if 'roll' in o and not prof._num(o['roll']):
            raise prof.ProfileError('roll', '%s: path point %d\'s roll is a number of degrees' % (what, k))
        if 'plane' in o:
            m = o['plane']
            if closed or k not in (0, len(pts) - 1):
                raise prof.ProfileError('plane', '%s: path point %d has a plane, which only an open path\'s first or '
                                        'last point may' % (what, k))
            if not (isinstance(m, list) and len(m) == 3 and all(prof._num(v) for v in m)
                    and math.sqrt(sum(v * v for v in m)) > 1e-6):
                raise prof.ProfileError('plane', '%s: path point %d\'s plane is a normal [nx, ny, nz], not zero'
                                        % (what, k))
    n = len(pts)
    for k in range(n if closed else n - 1):
        if math.dist(pts[k][:3], pts[(k + 1) % n][:3]) < 1e-3:
            raise prof.ProfileError('path', '%s: path points %d and %d are in one place' % (what, k, (k + 1) % n))
    profile = part.get('profile')
    if not isinstance(profile, dict):
        raise prof.ProfileError('profile', '%s needs its profile, {closed, points}' % what)
    prof.check_line(profile.get('points'), bool(profile.get('closed')), '%s\'s profile' % what, skins,
                    least=3 if profile.get('closed') else 2)
    unknown = sorted(set(profile) - {'closed', 'points', 'sides', 'thickness', 'liningSkin', 'edgeSkin'})
    if unknown:
        raise prof.ProfileError('option', '%s: its profile has fields this editor does not know: %s' % (what, ', '.join(unknown)))
    prof.check_lining(profile, skins, "%s's profile" % what)
    ends = part.get('ends', ['open', 'open'])
    if not (isinstance(ends, list) and len(ends) == 2 and all(_end_ok(e) for e in ends)):
        raise prof.ProfileError('ends', "%s: its ends are two of 'open', 'flat' and {turn: degrees, 0 to 180}" % what)
    if closed and ends != ['open', 'open']:
        raise prof.ProfileError('ends', '%s: a closed path has no ends' % what)
    if not closed:
        for which, i in ((0, 0), (1, len(pts) - 1)):
            o = pts[i][3] if len(pts[i]) == 4 else {}
            if 'plane' not in o:
                continue
            if isinstance(ends[which], dict):
                raise prof.ProfileError('plane', '%s: its %s end is turned, so it can\'t be cut on a plane'
                                        % (what, 'first' if which == 0 else 'last'))
            a, b = (pts[0], pts[1]) if which == 0 else (pts[-2], pts[-1])
            t = [b[k] - a[k] for k in range(3)]
            m = o['plane']
            tl, ml = math.sqrt(sum(v * v for v in t)), math.sqrt(sum(v * v for v in m))
            if abs(sum(t[k] * m[k] for k in range(3))) < 0.05 * tl * ml:
                raise prof.ProfileError('plane', '%s: its %s end\'s plane lies nearly along its run (within 3 '
                                        'degrees): it can\'t be cut there' % (what, 'first' if which == 0 else 'last'))
    if 'endSkin' in part and not (isinstance(part['endSkin'], int) and 0 <= part['endSkin'] < skins):
        raise prof.ProfileError('skin', '%s: its endSkin is one of the record\'s skins' % what)
    if 'openings' in part:
        opening.check(part['openings'], what)


def stations(path, tolerance, max_run, splits=0):
    """At most how many runs the path is made into (Path's: its points, each rounded corner's arc, each run longer
    than `max_run` cut, `splits` points added), and its length, from its numbers with nothing made; a point that is not
    three numbers passed over."""
    path = path if isinstance(path, dict) else {}
    raw = path.get('points') if isinstance(path.get('points'), list) else []
    pts = [(q, p[3] if len(p) > 3 and isinstance(p[3], dict) else {}) for p in raw for q in [prof.numbers(p, 3)] if q]
    closed = bool(path.get('closed'))
    n = len(pts)
    length = sum(math.dist(pts[k][0], pts[(k + 1) % n][0]) for k in range(n if closed else n - 1)) if n > 1 else 0.0
    count = n + splits + (length / max_run if max_run else 0.0)
    for i in range(n):
        o = pts[i][1]
        if o.get('corner') not in ('round', 'fillet') or not (closed or 0 < i < n - 1) or \
                not prof._num(o.get('radius')):
            continue
        t_in, t_out = _unit(_sub(pts[i][0], pts[i - 1][0])), _unit(_sub(pts[(i + 1) % n][0], pts[i][0]))
        angle = math.acos(max(-1.0, min(1.0, _dot(t_in, t_out))))
        count += prof.arc_bound(float(o['radius']), angle, tolerance) + 2 + math.degrees(angle) / FILLET_STEP
    return count, length


def size(part, at):
    """What the sweep comes to, from its numbers with nothing made (made_shell.limits_problem, before they are
    checked): dict(triangles: its drawn triangles at most, pieces: its collision's, points: its profile's points as
    drawn, area: its surface's, about). `at`: made_shell.size_context's tolerances and longest run."""
    profile = part.get('profile') if isinstance(part.get('profile'), dict) else {}
    openings = part.get('openings') if isinstance(part.get('openings'), list) else []
    line = prof.line_size(profile.get('points'), bool(profile.get('closed')), at['lines'])
    across = sum(line['chords']) + 4 * len(openings)        # (their places, and mirrored at a turned end)
    lined = 'thickness' in profile
    if lined:
        across = 2 * across + 2
    sides = 2 if lined or profile.get('sides') == 2 else 1
    runs, length = stations(part.get('path'), at['tolerance'], at['max_run'], 2 * len(openings))
    box = line['box'] or [0.0, 0.0, 0.0, 0.0]
    path = part.get('path') if isinstance(part.get('path'), dict) else {}
    raw = path.get('points') if isinstance(path.get('points'), list) else []
    scales = [p[3]['scale'] for p in raw if isinstance(p, list) and len(p) > 3 and isinstance(p[3], dict)
              and prof._num(p[3].get('scale'))]
    scale = max([1.0] + [abs(float(s)) for s in scales])
    reach = max(abs(v) for v in box) * scale
    tris = 2 * runs * across * (2 if profile.get('sides') == 2 else 1) + 4 * len(openings) * (across + runs)
    area = length * line['length'] * scale * sides
    ends = part.get('ends') if isinstance(part.get('ends'), list) else []
    turned = [math.radians(float(e['turn'])) for e in ends if isinstance(e, dict) and prof._num(e.get('turn'))]
    for angle in turned:
        tris += 2 * prof.arc_bound(max(reach, at['tolerance']), angle, at['tolerance']) * across
        area += abs(angle) * reach * line['length'] * scale
    flat = sum(1 for e in ends if e == 'flat')
    tris += flat * 2 * (across + 2)
    area += (flat + len(turned)) * 4 * reach * reach
    pieces = 0.0
    if at['mode'] not in ('none', 'given'):
        closed = bool(profile.get('closed'))
        if at['mode'] == 'land' and not closed:
            ring = prof.kept_points(profile.get('points'), False, 1.0, 2.0, at['chords'])
            ring = sum(prof.line_size(profile.get('points'), False, 1.0)['chords']) if ring is None else ring
            runs_c = stations(part.get('path'), at['collision'] / 3.0, at['max_run'])[0]
        else:
            ring = prof.kept_points(profile.get('points'), closed, max(at['collision'], 1.0), at['collision'],
                                    at['chords'])
            if ring is None:
                ring = sum(prof.line_size(profile.get('points'), closed, max(at['collision'], 1.0))['chords'])
            ring += 2 * len(openings) + 2
            runs_c = stations(part.get('path'), at['collision'], at['max_run'], 2 * len(openings))[0]
        pieces = runs_c * ring
        for angle in turned:
            pieces += prof.arc_bound(max(reach, at['collision']), angle, at['collision']) * ring
    return dict(triangles=tris, pieces=pieces, points=across, area=area)


def _end_ok(e):
    if e in ('open', 'flat'):
        return True
    return (isinstance(e, dict) and set(e) == {'turn'} and prof._num(e['turn']) and 0 < e['turn'] <= 180)


def build(part, out, skins, tolerance, index, max_run=None):
    """The sweep's faces added to `out` (made_shell.Surface) in the part's frame. `skins`: the record's skins (each
    {map}); `index`: the part's number (its charts' and cuts' keys); `max_run`: the longest run one chart takes."""
    openings = part.get('openings') or []
    path = Path(part['path'], tolerance, max_run, splits=opening.s_values(openings))
    profile = part['profile']
    closed_profile = bool(profile.get('closed'))
    repeat_v = {k: _repeat(s)[1] for k, s in enumerate(skins)}
    edges, runs = prof.expand(profile['points'], closed_profile, tolerance, repeat_v)
    line_length = prof.positions(edges)
    if openings:
        ends = part.get('ends', ['open', 'open'])
        ts = opening.t_values(openings)
        if any(isinstance(style, dict) for style in ends):
            ts += prof.mirror_places(edges, ts)     # (a turned end's far side meets the mirrored points)
        edges = prof.apply_split(edges, prof.split_plan(edges, ts))
        opening.fits(openings, path.s[-1], line_length, [path.closed or ends[0] == 'open', path.closed or ends[1] == 'open'],
                     'part %d' % index)
    thickness, lining_skin, edge_skin = prof.thickness_of(profile)
    twins, closed_line = None, closed_profile
    if thickness:
        lining_skin = edges[0]['skin'] if lining_skin is None else lining_skin
        edge_skin = lining_skin if edge_skin is None else edge_skin
        edges, runs, twins, rings = prof.lined(edges, runs, closed_profile, thickness, lining_skin, edge_skin, repeat_v)
        closed_line = True
    else:
        rings = prof.rings_of(edges, closed_profile)
    # every profile point (an edge's start, and the last edge's end) at every path point
    keys = prof.points_of(edges, closed_line)
    joints = [{key: path.joint(i, key) for key in keys} for i in range(len(path.points))]
    # a run whose profile points cross over each other along it (a mitre too tight for the profile): refused
    for k, r in enumerate(path.runs):
        for key in keys:
            if _dot(_sub(joints[r['b']][key], joints[r['a']][key]), r['t']) <= 1e-3 and not path.still(k, key):
                fillet = [path.opts[i]['_fillet']['corner'] for i in (r['a'], r['b']) if '_fillet' in path.opts[i]]
                raise prof.ProfileError('fold', 'part %d: at its path point %d the profile passes through itself (the '
                                        'corner is too tight for how far the profile reaches%s)'
                                        % (index, fillet[0] if fillet else r['b'],
                                           ', with its fillet\'s arcs' if fillet else ''))
    sides = int(profile.get('sides', 1))
    # each smooth run's extent along each smooth stretch of the path, for its chart
    extent = {}
    for k, r in enumerate(path.runs):
        g = path.stretch[k]
        for e in edges:
            for key in (e['a'], e['b']):
                for end, i in ((0, r['a']), (1, r['b'])):
                    u = path.u_at(k, end, joints[i][key], key)
                    lo, hi = extent.get((g, e['run']), (u, u))
                    extent[(g, e['run'])] = (min(lo, u), max(hi, u))
    for k, r in enumerate(path.runs):
        out.cut = (index, k)
        g = path.stretch[k]
        _, ra = path.scale_roll(r['a'])
        _, rb = path.scale_roll(r['b'])
        fa, fb = path.frame(r['a'], r), path.frame(r['b'], r)
        for e in edges:
            if openings and opening.holed(openings, path.s[k], path.s[k + 1], e, line_length, closed_profile):
                continue
            skin = skins[e['skin']]
            ru = _round_repeat(path, _repeat(skin)[0])
            ou, ov = _offset(skin)
            corners = [joints[r['a']][e['a']], joints[r['a']][e['b']], joints[r['b']][e['b']], joints[r['b']][e['a']]]
            us = [path.u_at(k, 0, corners[0], e['a']), path.u_at(k, 0, corners[1], e['b']),
                  path.u_at(k, 1, corners[2], e['b']), path.u_at(k, 1, corners[3], e['a'])]
            normals = [_world_normal(e['na'], ra, fa), _world_normal(e['nb'], ra, fa), _world_normal(e['nb'], rb, fb),
                       _world_normal(e['na'], rb, fb)]
            va = e['va'] if e['va'] is not None else 0.0
            vb = e['vb'] if e['vb'] is not None else 0.0
            uv = [(u / ru + ou, v + ov) for u, v in zip(us, (va, vb, vb, va))]
            lo, hi = extent[(g, e['run'])]
            chart = ('sweep', index, g, e['run'])
            out.chart(chart, hi - lo, runs[e['run']])
            cuv = [(us[0] - lo, e['ta']), (us[1] - lo, e['tb']), (us[2] - lo, e['tb']), (us[3] - lo, e['ta'])]
            out.quad(corners, normals, e['skin'], uv, chart, cuv)
            if sides == 2:
                # (its back the same faces turned round, its texture running back along them, so it is not mirrored)
                back = ('sweep-back', index, g, e['run'])
                out.chart(back, hi - lo, runs[e['run']])
                out.quad(prof.back_order(corners), [_mul(n, -1.0) for n in prof.back_order(normals)], e['skin'],
                         [(2 * ou - u, v) for u, v in prof.back_order(uv)], back, prof.back_order(cuv))
    if thickness and openings:
        # (a closed path's distances along end with its closing station, which is its first point again)
        opening.reveals(out, openings, path.s, lambda j, key: joints[j % len(joints)][key], edges, twins, index, skins,
                        edge_skin, line_length, closed_profile, lambda j: (index, j))
    ends = part.get('ends', ['open', 'open'])
    if not path.closed:
        for which, style in enumerate(ends):
            out.cut = (index, 0 if which == 0 else len(path.runs) - 1)
            if style == 'flat':
                _flat_end(path, which, part, edges, rings, joints, skins, out, index)
            elif isinstance(style, dict):
                _turned_end(path, which, float(style['turn']), edges, runs, skins, tolerance, out, index, sides)
    return path, edges


def _world_normal(n2, roll, frame):
    across, up = frame
    nu, nv = prof.turn_normal(n2, roll)
    return _unit(_add(_mul(across, nu), _mul(up, nv)))


def _flat_end(path, which, part, edges, rings, joints, skins, out, index):
    """A flat end: the profile's rings (prof.rings_of or prof.lined: an outline, a hole) filled at the path's end."""
    i = 0 if which == 0 else len(path.points) - 1
    run = path.runs[0] if which == 0 else path.runs[-1]
    scale, roll = path.scale_roll(i)
    placed = [[prof.transform(key, scale, roll) for key in ring] for ring in rings]
    pts2 = placed[0]
    skin_index = part.get('endSkin', edges[0]['skin'])
    skin = skins[skin_index]
    ru, rv = _repeat(skin)
    ou, ov = _offset(skin)
    normal = _mul(run['t'], -1.0 if which == 0 else 1.0)
    m = path.end_plane(i)
    if m is not None:
        normal = m if _dot(m, normal) > 0 else _mul(m, -1.0)         # (the end lies in its plane)
    try:
        pieces = outline.convex_pieces(pts2, placed[1:], straight=outline.NEAR_STRAIGHT)
    except ValueError as error:
        raise prof.ProfileError('end', 'part %d: its %s end can\'t be filled: %s'
                                % (index, 'first' if which == 0 else 'last', error))
    lo = (min(p[0] for p in pts2), min(p[1] for p in pts2))
    hi = (max(p[0] for p in pts2), max(p[1] for p in pts2))
    chart = ('end', index, which)
    out.chart(chart, hi[0] - lo[0], hi[1] - lo[1])
    back_of = {tuple(round(c, 9) for c in p2): key for ring, place in zip(rings, placed) for p2, key in zip(place, ring)}
    flip = None
    for piece in pieces:
        corners = [joints[i][back_of[tuple(round(c, 9) for c in p2)]] for p2 in piece]
        if flip is None:
            # (the end's texture turned so that it is not mirrored: its u running across it as seen from outside)
            flip = prof.mirrored(corners, normal, [(p2[0], -p2[1]) for p2 in piece])
        uv = [((-p2[0] if flip else p2[0]) / ru + ou, -p2[1] / rv + ov) for p2 in piece]
        cuv = [(p2[0] - lo[0], p2[1] - lo[1]) for p2 in piece]
        out.flat(corners, normal, skin_index, uv, chart, cuv)


def _right_half(edges):
    """The profile's edges on the right of u = 0 (u >= 0), an edge across the line cut where it crosses it (its
    normal, texture and chart length taken in step)."""
    half = []
    for e in edges:
        a, b = e['a'], e['b']
        if a[0] >= -1e-9 and b[0] >= -1e-9:
            half.append(e)
            continue
        if a[0] < -1e-9 and b[0] < -1e-9:
            continue
        f = (0.0 - a[0]) / (b[0] - a[0])
        mid = (0.0, a[1] + (b[1] - a[1]) * f)
        nm = _unit2(tuple(e['na'][k] + (e['nb'][k] - e['na'][k]) * f for k in range(2)))
        vm = None if e['va'] is None else e['va'] + (e['vb'] - e['va']) * f
        tm = e['ta'] + (e['tb'] - e['ta']) * f
        if a[0] < 0:
            half.append(dict(e, a=mid, na=nm, va=vm, ta=tm))
        else:
            half.append(dict(e, b=mid, nb=nm, vb=vm, tb=tm))
    return half


def _unit2(v):
    ll = math.hypot(v[0], v[1])
    return (v[0] / ll, v[1] / ll) if ll > 1e-12 else (0.0, 0.0)


def _mirrored(edges, tolerance):
    """Whether the profile is its own mirror about u = 0: each point on its left lies on its right half mirrored."""
    right = [(e['a'], e['b']) for e in _right_half(edges)]
    if not right:
        return False
    slack = max(1.0, 2.0 * tolerance)
    for e in edges:
        for p in (e['a'], e['b']):
            if p[0] >= -1e-6:
                continue
            q = (-p[0], p[1])
            if min(_seg_dist(q, a, b) for a, b in right) > slack:
                return False
    return True


def _seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    t = 0.0 if ll < 1e-18 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _turned_end(path, which, degrees, edges, runs, skins, tolerance, out, index, sides):
    """A turned end: the profile's right half turned about its line u = 0 outward from the path's end by `degrees`."""
    if not _mirrored(edges, tolerance):
        raise prof.ProfileError('end', 'part %d: its %s end is turned, so its profile must be its own mirror about u = 0'
                                % (index, 'first' if which == 0 else 'last'))
    i = 0 if which == 0 else len(path.points) - 1
    run = path.runs[0] if which == 0 else path.runs[-1]
    scale, roll = path.scale_roll(i)
    across, up = run['across'], run['up']
    au, av = prof.transform((0.0, 1.0), 1.0, roll)
    line = _unit(_add(_mul(across, au), _mul(up, av)))       # the profile's line u = 0, rolled
    # turned the right way: the last end's right half goes on along the path, the first end's back along it
    axis = _mul(line, -1.0) if which == 1 else line
    centre = path.points[i]
    half = _right_half(edges)
    reach = max(max(abs(e['a'][0]), abs(e['b'][0])) for e in half) * scale
    angle = math.radians(degrees)
    steps = arc_steps(max(reach, tolerance), angle, tolerance)
    base_s = path.s[-1] if which == 1 else 0.0
    sign = 1.0 if which == 1 else -1.0

    def place(uv):
        u, v = prof.transform(uv, scale, roll)
        return _add(centre, _add(_mul(across, u), _mul(up, v)))

    for e in half:
        skin = skins[e['skin']]
        ru, _ = _repeat(skin)
        ou, ov = _offset(skin)
        pa, pb = _sub(place(e['a']), centre), _sub(place(e['b']), centre)
        na, nb = _world_normal(e['na'], roll, (across, up)), _world_normal(e['nb'], roll, (across, up))
        va = e['va'] if e['va'] is not None else 0.0
        vb = e['vb'] if e['vb'] is not None else 0.0
        chart = ('cap', index, which, e['run'])
        out.chart(chart, angle * reach, runs[e['run']])
        for s in range(steps):
            a0, a1 = angle * s / steps, angle * (s + 1) / steps
            ring = [rotate(pa, axis, a0), rotate(pb, axis, a0), rotate(pb, axis, a1), rotate(pa, axis, a1)]
            corners = [_add(centre, q) for q in ring]
            normals = [rotate(na, axis, a0), rotate(nb, axis, a0), rotate(nb, axis, a1), rotate(na, axis, a1)]
            us = [base_s + sign * a * reach for a in (a0, a0, a1, a1)]
            uv = [(u / ru + ou, v + ov) for u, v in zip(us, (va, vb, vb, va))]
            cuv = [(a * reach, t) for a, t in zip((a0, a0, a1, a1), (e['ta'], e['tb'], e['tb'], e['ta']))]
            # (which way a face is wound comes from its corners' normals: made_shell.Surface)
            out.quad(corners, normals, e['skin'], uv, chart, cuv)
            if sides == 2:
                back = ('cap-back', index, which, e['run'])
                out.chart(back, angle * reach, runs[e['run']])
                out.quad(prof.back_order(corners), [_mul(n, -1.0) for n in prof.back_order(normals)], e['skin'],
                         [(2 * ou - u, v) for u, v in prof.back_order(uv)], back, prof.back_order(cuv))


def _round_repeat(path, ru):
    """The repeat along a closed path that is smooth where it starts: its length over the nearest whole number of
    `ru`, so the texture comes round to where it began without a jump (T4); else `ru`."""
    if not (path.closed and path.smooth and path.smooth[0]) or ru <= 0:
        return ru
    length = path.s[-1]
    return length / max(1, round(length / ru))


def _repeat(skin):
    r = (skin.get('map') or {}).get('repeat', 256.0)
    if isinstance(r, (int, float)):
        return float(r), float(r)
    return float(r[0]), float(r[1])


def _offset(skin):
    o = (skin.get('map') or {}).get('offset', [0.0, 0.0])
    return float(o[0]), float(o[1])


# ---------------------------------------------------------------------------------------------------- collision
def collision(part, tolerance, thickness, mode, index, max_run=None):
    """The sweep's collision as convex pieces' corners [[(x, y, z)]] in the part's frame: mode 'shell', thin pieces
    following its simplified profile, `thickness` behind its surface; 'solid', the profile (closed by its ends' line
    where it is open) filled, cut into convex pieces; each along each straight run of its path (a rounded corner's
    arc taken in runs no finer than the collision's own tolerance). A turned end is closed by pieces turned with it. A
    profile with a thickness: 'shell' pieces as thick as it (its band with its lining). Openings: 'shell' leaves them
    out; 'solid' keeps its pieces whole."""
    openings = (part.get('openings') or []) if mode == 'shell' else []
    path = Path(part['path'], tolerance, max_run, splits=opening.s_values(openings))
    profile = part['profile']
    closed = bool(profile.get('closed'))
    line = prof.dense(profile['points'], closed, max(tolerance, 1.0))
    simple = outline.simplify(line, tolerance, closed)
    if len(simple) < 2:
        return []
    if 'thickness' in profile:
        thickness = float(profile['thickness'])
    spans = None
    if mode == 'shell':
        if openings:
            simple, where = opening.split_line(simple, line, opening.t_values(openings), closed)
            total = outline.length(line, closed)
            spans = [(where[k], where[k + 1] if k + 1 < len(where) else total) for k in range(len(simple))]
        inner = outline.offset(simple, thickness, closed)
        m = len(simple) if closed else len(simple) - 1
        rings = [[simple[k], simple[(k + 1) % len(simple)], inner[(k + 1) % len(simple)], inner[k]] for k in range(m)]
    else:
        try:
            rings = outline.convex_pieces(simple)
        except ValueError as error:
            raise prof.ProfileError('collision', 'part %d: its profile can\'t be filled for its collision: %s' % (index, error))
    pieces = []
    for k, r in enumerate(path.runs):
        for q, ring in enumerate(rings):
            if spans and opening.holed(openings, path.s[k], path.s[k + 1], dict(p0=spans[q][0], p1=spans[q][1])):
                continue
            pieces.append([path.joint(r['a'], p) for p in ring] + [path.joint(r['b'], p) for p in ring])
    ends = part.get('ends', ['open', 'open'])
    if not path.closed:
        for which, style in enumerate(ends):
            if not isinstance(style, dict):
                continue
            i = 0 if which == 0 else len(path.points) - 1
            run = path.runs[0] if which == 0 else path.runs[-1]
            scale, roll = path.scale_roll(i)
            au, av = prof.transform((0.0, 1.0), 1.0, roll)
            line_dir = _unit(_add(_mul(run['across'], au), _mul(run['up'], av)))
            axis = _mul(line_dir, -1.0) if which == 1 else line_dir
            angle = math.radians(float(style['turn']))
            half_rings = [[p for p in ring if p[0] >= -1e-6] for ring in rings]
            reach = max((abs(p[0]) for ring in rings for p in ring), default=0.0) * scale
            steps = arc_steps(max(reach, tolerance), angle, tolerance)
            centre = path.points[i]
            for ring in half_rings:
                if len(ring) < 2:
                    continue
                at = [_sub(path.joint(i, p), centre) for p in ring]
                for s in range(steps):
                    a0, a1 = angle * s / steps, angle * (s + 1) / steps
                    pieces.append([_add(centre, rotate(q, axis, a)) for a in (a0, a1) for q in at])
    return pieces
