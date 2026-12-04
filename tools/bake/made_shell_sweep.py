"""A made shape's sweep (made shells plan, 3.1): a profile carried along a path, in the part's own frame.

  path      {closed, points [[x, y, z, {corner?, scale?, roll?}] ...]}: a line in space; at each of its points the
            two runs meet on the bisecting plane (corner 'mitre', the one corner of version 1's sweeps: an outside
            corner a hip, an inside one a valley), the profile there scaled by `scale` (a taper) and turned by `roll`
            (degrees, counter-clockwise seen looking back along the path)
  profile   made_shell_profile.py's numbers: u across, v up, its surface facing its right
  ends      [start, end] of an open path: 'open' or 'flat' (the profile filled where it ends; an open profile closed
            by the straight line between its ends)

The profile's frame on each straight run: along the run (t), up (the record's z made square to the run; a run
straight up takes the run before it's up, or the record's x), across = up x along, so a profile point (u, v) stands
at u across and v up, seen from ahead looking back along the path (u to the right). At a point where two runs meet,
each profile point is carried along the run coming in to the bisecting plane; the run going out starts from those
points, so the two runs share them and close without a gap or an overlap. A path that turns only about the vertical
keeps the profile exact on every run; one that also climbs keeps it within a twist along the run after the turn.

The texture runs along the path (u: the distance along each run's own line from the path's start, over its skin's
repeat, so it restarts in step at each run and lies unstretched on every face) and across the profile by its bands.
The lightmap has a chart for each smooth run of the profile on each run of the path (a crease, or a corner of the
path, starts a new one), unrolled: its length along the run by its length up the profile."""
import math

import made_shell_profile as prof
import outline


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


class Path:
    """A sweep's path made ready: its points, runs, frames and the bisecting planes at its points."""

    def __init__(self, path):
        pts = [tuple(float(v) for v in p[:3]) for p in path['points']]
        self.closed = bool(path.get('closed'))
        self.points = pts
        self.opts = [p[3] if len(p) > 3 and isinstance(p[3], dict) else {} for p in path['points']]
        n = len(pts)
        m = n if self.closed else n - 1
        self.runs = []
        up_before = None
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
            up_before = up
            self.runs.append(dict(a=k, b=(k + 1) % n, t=t, up=up, across=_cross(up, t), length=ll))
        # the distance along the path at each point
        self.s = [0.0]
        for r in self.runs:
            self.s.append(self.s[-1] + r['length'])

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

    def joint(self, i, uv):
        """Where the profile point `uv` (before its scale and roll) stands at path point i."""
        scale, roll = self.scale_roll(i)
        u, v = prof.transform(uv, scale, roll)
        come, go = self.incoming(i), self.outgoing(i)
        frame = come or go
        o = _add(_mul(frame['across'], u), _mul(frame['up'], v))
        if come is None or go is None:
            return _add(self.points[i], o)
        m = _unit(_add(come['t'], go['t']))
        denom = _dot(come['t'], m)
        if denom < 1e-4:
            raise prof.ProfileError('fold', 'the path turns back on itself at its point %d' % i)
        lam = -_dot(o, m) / denom
        return _add(_add(self.points[i], o), _mul(come['t'], lam))

    def u_at(self, run_index, end, x):
        """The distance along the path of point x of run `run_index` at its start (end 0) or end (end 1): along the
        run's own line."""
        r = self.runs[run_index]
        i = r['a'] if end == 0 else r['b']
        base = self.s[run_index] if end == 0 else self.s[run_index + 1]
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
        unknown = sorted(set(o) - {'corner', 'scale', 'roll'})
        if unknown:
            raise prof.ProfileError('option', '%s: path point %d has options this editor does not know: %s'
                                    % (what, k, ', '.join(unknown)))
        if o.get('corner', 'mitre') != 'mitre':
            raise prof.ProfileError('corner', "%s: path point %d's corner is 'mitre' (rounded corners come with a "
                                    'later version of the shape)' % (what, k))
        if 'scale' in o and not (prof._num(o['scale']) and 0.01 <= o['scale'] <= 100):
            raise prof.ProfileError('scale', '%s: path point %d\'s scale is 0.01 to 100' % (what, k))
        if 'roll' in o and not prof._num(o['roll']):
            raise prof.ProfileError('roll', '%s: path point %d\'s roll is a number of degrees' % (what, k))
    n = len(pts)
    for k in range(n if closed else n - 1):
        if math.dist(pts[k][:3], pts[(k + 1) % n][:3]) < 1e-3:
            raise prof.ProfileError('path', '%s: path points %d and %d are in one place' % (what, k, (k + 1) % n))
    profile = part.get('profile')
    if not isinstance(profile, dict):
        raise prof.ProfileError('profile', '%s needs its profile, {closed, points}' % what)
    prof.check_line(profile.get('points'), bool(profile.get('closed')), '%s\'s profile' % what, skins,
                    least=3 if profile.get('closed') else 2)
    if profile.get('sides', 1) not in (1, 2):
        raise prof.ProfileError('sides', '%s: a profile has 1 or 2 sides (thickness and linings come later)' % what)
    unknown = sorted(set(profile) - {'closed', 'points', 'sides'})
    if unknown:
        raise prof.ProfileError('option', '%s: its profile has fields this editor does not know: %s' % (what, ', '.join(unknown)))
    ends = part.get('ends', ['open', 'open'])
    if not (isinstance(ends, list) and len(ends) == 2 and all(e in ('open', 'flat') for e in ends)):
        raise prof.ProfileError('ends', "%s: its ends are two of 'open' and 'flat' (turned ends come later)" % what)
    if closed and ends != ['open', 'open']:
        raise prof.ProfileError('ends', '%s: a closed path has no ends' % what)
    if 'endSkin' in part and not (isinstance(part['endSkin'], int) and 0 <= part['endSkin'] < skins):
        raise prof.ProfileError('skin', '%s: its endSkin is one of the record\'s skins' % what)


def build(part, out, skins, tolerance, index):
    """The sweep's faces added to `out` (made_shell.Surface) in the part's frame. `skins`: the record's skins (each
    {map}); `index`: the part's number (its charts' keys)."""
    path = Path(part['path'])
    profile = part['profile']
    closed_profile = bool(profile.get('closed'))
    repeat_v = {k: _repeat(s)[1] for k, s in enumerate(skins)}
    edges, runs = prof.expand(profile['points'], closed_profile, tolerance, repeat_v)
    # every profile point (an edge's start, and the last edge's end) at every path point
    keys = [e['a'] for e in edges] + ([] if closed_profile else [edges[-1]['b']])
    joints = [{key: path.joint(i, key) for key in keys} for i in range(len(path.points))]
    # a run whose profile points cross over each other along it (a mitre too tight for the profile): refused
    for k, r in enumerate(path.runs):
        for key in keys:
            if _dot(_sub(joints[r['b']][key], joints[r['a']][key]), r['t']) <= 1e-3:
                raise prof.ProfileError('fold', 'part %d: at its path point %d the profile passes through itself (the '
                                        'corner is too tight for how far the profile reaches)' % (index, r['b']))
    sides = int(profile.get('sides', 1))
    for k, r in enumerate(path.runs):
        sa, ra = path.scale_roll(r['a'])
        sb, rb = path.scale_roll(r['b'])
        # each smooth run's extent along this run, for its chart
        extent = {}
        for e in edges:
            for key in (e['a'], e['b']):
                for end, i in ((0, r['a']), (1, r['b'])):
                    u = path.u_at(k, end, joints[i][key])
                    lo, hi = extent.get(e['run'], (u, u))
                    extent[e['run']] = (min(lo, u), max(hi, u))
        for e in edges:
            skin = skins[e['skin']]
            ru, _ = _repeat(skin)
            ou, ov = _offset(skin)
            corners = [joints[r['a']][e['a']], joints[r['a']][e['b']], joints[r['b']][e['b']], joints[r['b']][e['a']]]
            us = [path.u_at(k, 0, corners[0]), path.u_at(k, 0, corners[1]),
                  path.u_at(k, 1, corners[2]), path.u_at(k, 1, corners[3])]
            def world_normal(n2, roll):
                nu, nv = prof.turn_normal(n2, roll)
                return _unit(_add(_mul(r['across'], nu), _mul(r['up'], nv)))
            normals = [world_normal(e['na'], ra), world_normal(e['nb'], ra), world_normal(e['nb'], rb),
                       world_normal(e['na'], rb)]
            va = e['va'] if e['va'] is not None else 0.0
            vb = e['vb'] if e['vb'] is not None else 0.0
            uv = [(u / ru + ou, v + ov) for u, v in zip(us, (va, vb, vb, va))]
            lo, hi = extent[e['run']]
            chart = ('sweep', index, k, e['run'])
            out.chart(chart, hi - lo, runs[e['run']])
            cuv = [(us[0] - lo, e['ta']), (us[1] - lo, e['tb']), (us[2] - lo, e['tb']), (us[3] - lo, e['ta'])]
            out.quad(corners, normals, e['skin'], uv, chart, cuv)
            if sides == 2:
                back = ('sweep-back', index, k, e['run'])
                out.chart(back, hi - lo, runs[e['run']])
                out.quad(list(reversed(corners)), [_mul(n, -1.0) for n in reversed(normals)], e['skin'],
                         list(reversed(uv)), back, list(reversed(cuv)))
    ends = part.get('ends', ['open', 'open'])
    if not path.closed:
        for which, style in enumerate(ends):
            if style != 'flat':
                continue
            i = 0 if which == 0 else len(path.points) - 1
            run = path.runs[0] if which == 0 else path.runs[-1]
            scale, roll = path.scale_roll(i)
            pts2 = [prof.transform(key, scale, roll) for key in keys]
            skin_index = part.get('endSkin', edges[0]['skin'])
            skin = skins[skin_index]
            ru, rv = _repeat(skin)
            ou, ov = _offset(skin)
            normal = _mul(run['t'], -1.0 if which == 0 else 1.0)
            try:
                pieces = outline.convex_pieces(pts2)
            except ValueError as error:
                raise prof.ProfileError('end', 'part %d: its %s end can\'t be filled: %s'
                                        % (index, 'first' if which == 0 else 'last', error))
            lo = (min(p[0] for p in pts2), min(p[1] for p in pts2))
            hi = (max(p[0] for p in pts2), max(p[1] for p in pts2))
            chart = ('end', index, which)
            out.chart(chart, hi[0] - lo[0], hi[1] - lo[1])
            back_of = {tuple(round(c, 9) for c in p2): key for p2, key in zip(pts2, keys)}
            for piece in pieces:
                corners = [joints[i][back_of[tuple(round(c, 9) for c in p2)]] for p2 in piece]
                uv = [((p2[0] if which else -p2[0]) / ru + ou, -p2[1] / rv + ov) for p2 in piece]
                cuv = [(p2[0] - lo[0], p2[1] - lo[1]) for p2 in piece]
                out.flat(corners, normal, skin_index, uv, chart, cuv)
    return path, edges


def _repeat(skin):
    r = (skin.get('map') or {}).get('repeat', 256.0)
    if isinstance(r, (int, float)):
        return float(r), float(r)
    return float(r[0]), float(r[1])


def _offset(skin):
    o = (skin.get('map') or {}).get('offset', [0.0, 0.0])
    return float(o[0]), float(o[1])


# ---------------------------------------------------------------------------------------------------- collision
def collision(part, tolerance, thickness, mode, index):
    """The sweep's collision as convex pieces' corners [[(x, y, z)]] in the part's frame: mode 'shell', thin pieces
    following its simplified profile, `thickness` behind its surface; 'solid', the profile (closed by its ends' line
    where it is open) filled, cut into convex pieces; each along each straight run of its path."""
    path = Path(part['path'])
    profile = part['profile']
    closed = bool(profile.get('closed'))
    line = prof.dense(profile['points'], closed, max(tolerance, 1.0))
    simple = outline.simplify(line, tolerance, closed)
    if len(simple) < 2:
        return []
    pieces = []
    if mode == 'shell':
        inner = outline.offset(simple, thickness, closed)
        m = len(simple) if closed else len(simple) - 1
        rings = [[simple[k], simple[(k + 1) % len(simple)], inner[(k + 1) % len(simple)], inner[k]] for k in range(m)]
    else:
        try:
            rings = outline.convex_pieces(simple)
        except ValueError as error:
            raise prof.ProfileError('collision', 'part %d: its profile can\'t be filled for its collision: %s' % (index, error))
    for r in path.runs:
        for ring in rings:
            pieces.append([path.joint(r['a'], p) for p in ring] + [path.joint(r['b'], p) for p in ring])
    return pieces
