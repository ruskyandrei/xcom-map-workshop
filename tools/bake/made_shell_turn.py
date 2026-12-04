"""A made shape's turn (made shells plan, 3.1): a profile turned about an axis, in the part's own frame. Domes, drums,
cones, tanks, a rounded corner between two sweeps.

  profile   made_shell_profile.py's numbers in (r, z): r out from the axis (0 or more), z up it; its surface faces
            its right (a profile drawn counter-clockwise round what it covers, r to the right, faces out)
  from, to  the angles it is turned between (degrees about the part's z axis, counter-clockwise seen from above,
            from the part's x axis; left out, 0 and 360: all the way round)
  ends      [at `from`, at `to`] where it is not turned all the way round: 'open' or 'flat' (the profile filled)
  endSkin   the flat ends' skin (left out, the profile's first stretch's)

The turn is cut into steps by the shape's tolerance at the profile's farthest point from the axis, so a large turn
and a small one are equally round. A point on the axis stays one point (a dome's crown: its faces there triangles).

The texture runs round the turn (u: the angle times the profile's largest radius, over its skin's repeat: unstretched
at its rim, pressed toward the axis) and up the profile by its bands. The lightmap has a chart for each smooth run of
the profile, unrolled to a rectangle: the turn's length at its largest radius by the run's length.

Each step's faces carry its number as their cut (made_shell.py cuts a large shape between steps)."""
import math

import made_shell_profile as prof
import outline
from made_shell_sweep import _repeat, _offset, arc_steps


def check(part, skins, what):
    """A turn's numbers checked (made_shell_profile.ProfileError)."""
    profile = part.get('profile')
    if not isinstance(profile, dict):
        raise prof.ProfileError('profile', '%s needs its profile, {closed, points}' % what)
    prof.check_line(profile.get('points'), bool(profile.get('closed')), '%s\'s profile' % what, skins,
                    least=3 if profile.get('closed') else 2)
    unknown = sorted(set(profile) - {'closed', 'points', 'sides'})
    if unknown:
        raise prof.ProfileError('option', '%s: its profile has fields this editor does not know: %s' % (what, ', '.join(unknown)))
    if profile.get('sides', 1) not in (1, 2):
        raise prof.ProfileError('sides', '%s: a profile has 1 or 2 sides' % what)
    line = prof.dense(profile['points'], bool(profile.get('closed')), 1.0)
    if min(p[0] for p in line) < -1e-6:
        raise prof.ProfileError('axis', '%s: its profile lies on one side of its axis (r 0 or more; an arc too)' % what)
    if max(p[0] for p in line) < 1e-3:
        raise prof.ProfileError('axis', '%s: its profile lies on its axis: turned, it makes nothing' % what)
    for key in ('from', 'to'):
        if key in part and not prof._num(part[key]):
            raise prof.ProfileError('angle', '%s: its %s is an angle in degrees' % (what, key))
    a0, a1 = float(part.get('from', 0.0)), float(part.get('to', 360.0))
    if not 0 < a1 - a0 <= 360:
        raise prof.ProfileError('angle', '%s: it is turned from %g to %g degrees: to is more than from, by at most 360'
                                % (what, a0, a1))
    ends = part.get('ends', ['open', 'open'])
    if not (isinstance(ends, list) and len(ends) == 2 and all(e in ('open', 'flat') for e in ends)):
        raise prof.ProfileError('ends', "%s: its ends are two of 'open' and 'flat'" % what)
    if a1 - a0 >= 360 and ends != ['open', 'open']:
        raise prof.ProfileError('ends', '%s: turned all the way round, it has no ends' % what)
    if 'endSkin' in part and not (isinstance(part['endSkin'], int) and 0 <= part['endSkin'] < skins):
        raise prof.ProfileError('skin', '%s: its endSkin is one of the record\'s skins' % what)


def _span(part):
    a0, a1 = math.radians(float(part.get('from', 0.0))), math.radians(float(part.get('to', 360.0)))
    return a0, a1, (a1 - a0) >= 2 * math.pi - 1e-9


def _at(uv, a):
    return (uv[0] * math.cos(a), uv[0] * math.sin(a), uv[1])


def _normal(n2, a):
    return (n2[0] * math.cos(a), n2[0] * math.sin(a), n2[1])


def build(part, out, skins, tolerance, index):
    """The turn's faces added to `out` (made_shell.Surface) in the part's frame."""
    profile = part['profile']
    closed = bool(profile.get('closed'))
    repeat_v = {k: _repeat(s)[1] for k, s in enumerate(skins)}
    edges, runs = prof.expand(profile['points'], closed, tolerance, repeat_v)
    a0, a1, full = _span(part)
    reach = max(max(e['a'][0], e['b'][0]) for e in edges)
    steps = max(3 if full else 1, arc_steps(max(reach, tolerance), a1 - a0, tolerance))
    angles = [a0 + (a1 - a0) * s / steps for s in range(steps + 1)]
    sides = int(profile.get('sides', 1))
    for s in range(steps):
        out.cut = (index, s)
        b0, b1 = angles[s], angles[s + 1]
        for e in edges:
            skin = skins[e['skin']]
            ru, _ = _repeat(skin)
            ou, ov = _offset(skin)
            corners = [_at(e['a'], b0), _at(e['b'], b0), _at(e['b'], b1), _at(e['a'], b1)]
            normals = [_normal(e['na'], b0), _normal(e['nb'], b0), _normal(e['nb'], b1), _normal(e['na'], b1)]
            # (seen from above the turn goes counter-clockwise; u runs with it, the profile's right its outside)
            us = [(b - a0) * reach for b in (b0, b0, b1, b1)]
            va = e['va'] if e['va'] is not None else 0.0
            vb = e['vb'] if e['vb'] is not None else 0.0
            uv = [(-u / ru + ou, v + ov) for u, v in zip(us, (va, vb, vb, va))]
            chart = ('turn', index, e['run'])
            out.chart(chart, (a1 - a0) * reach, runs[e['run']])
            cuv = [(u, t) for u, t in zip(us, (e['ta'], e['tb'], e['tb'], e['ta']))]
            out.quad(corners, normals, e['skin'], uv, chart, cuv)
            if sides == 2:
                back = ('turn-back', index, e['run'])
                out.chart(back, (a1 - a0) * reach, runs[e['run']])
                out.quad(list(reversed(corners)), [tuple(-v for v in n) for n in reversed(normals)], e['skin'],
                         list(reversed(uv)), back, list(reversed(cuv)))
    if full:
        return
    keys = [e['a'] for e in edges] + ([] if closed else [edges[-1]['b']])
    for which, style in enumerate(part.get('ends', ['open', 'open'])):
        if style != 'flat':
            continue
        out.cut = (index, 0 if which == 0 else steps - 1)
        a = a0 if which == 0 else a1
        skin_index = part.get('endSkin', edges[0]['skin'])
        skin = skins[skin_index]
        ru, rv = _repeat(skin)
        ou, ov = _offset(skin)
        # the end faces back round the turn at `from`, on round it at `to`
        tangent = (-math.sin(a), math.cos(a), 0.0)
        normal = tuple(-v for v in tangent) if which == 0 else tangent
        try:
            pieces = outline.convex_pieces(keys)
        except ValueError as error:
            raise prof.ProfileError('end', 'part %d: its %s end can\'t be filled: %s'
                                    % (index, 'first' if which == 0 else 'last', error))
        lo = (min(p[0] for p in keys), min(p[1] for p in keys))
        hi = (max(p[0] for p in keys), max(p[1] for p in keys))
        chart = ('turn-end', index, which)
        out.chart(chart, hi[0] - lo[0], hi[1] - lo[1])
        for piece in pieces:
            corners = [_at(p2, a) for p2 in piece]
            uv = [((p2[0] if which else -p2[0]) / ru + ou, -p2[1] / rv + ov) for p2 in piece]
            cuv = [(p2[0] - lo[0], p2[1] - lo[1]) for p2 in piece]
            out.flat(corners, normal, skin_index, uv, chart, cuv)


def collision(part, tolerance, thickness, mode, index):
    """The turn's collision as convex pieces' corners [[(x, y, z)]] in the part's frame: mode 'shell', thin pieces
    following its simplified profile, `thickness` behind its surface; 'solid', the profile (closed by the straight
    line between its ends where it is open) filled, cut into convex pieces; each turned a step at a time, the steps
    cut by the collision's own tolerance."""
    profile = part['profile']
    closed = bool(profile.get('closed'))
    line = prof.dense(profile['points'], closed, max(tolerance, 1.0))
    simple = outline.simplify(line, tolerance, closed)
    if len(simple) < 2:
        return []
    if mode == 'shell':
        inner = outline.offset(simple, thickness, closed)
        m = len(simple) if closed else len(simple) - 1
        rings = [[simple[k], simple[(k + 1) % len(simple)], inner[(k + 1) % len(simple)], inner[k]] for k in range(m)]
    else:
        try:
            rings = outline.convex_pieces(simple)
        except ValueError as error:
            raise prof.ProfileError('collision', 'part %d: its profile can\'t be filled for its collision: %s' % (index, error))
    a0, a1, full = _span(part)
    reach = max(p[0] for p in simple)
    steps = max(3 if full else 1, arc_steps(max(reach, tolerance), a1 - a0, tolerance))
    angles = [a0 + (a1 - a0) * s / steps for s in range(steps + 1)]
    pieces = []
    for s in range(steps):
        for ring in rings:
            pieces.append([_at(p, angles[s]) for p in ring] + [_at(p, angles[s + 1]) for p in ring])
    return pieces
