"""A made shape's turn (made shells plan, 3.1): a profile turned about an axis, in the part's own frame. Domes, drums,
cones, tanks, a rounded corner between two sweeps.

  profile   made_shell_profile.py's numbers in (r, z): r out from the axis (0 or more), z up it; its surface faces
            its right (a profile drawn counter-clockwise round what it covers, r to the right, faces out)
  from, to  the angles it is turned between (degrees about the part's z axis, counter-clockwise seen from above,
            from the part's x axis; left out, 0 and 360: all the way round)
  ends      [at `from`, at `to`] where it is not turned all the way round: 'open' or 'flat' (the profile filled)
  endSkin   the flat ends' skin (left out, the profile's first stretch's)
  openings  [{s0, s1, t0, t1}, ...]: made_shell_opening.py's, s round the turn at the profile's largest radius from
            `from` (the distance its texture runs by)

The turn is cut into steps by the shape's tolerance at the profile's farthest point from the axis, so a large turn
and a small one are equally round. A point on the axis stays one point (a dome's crown: its faces there triangles).

The texture runs round the turn (u: the angle times the profile's largest radius, over its skin's repeat: unstretched
at its rim, pressed toward the axis) and up the profile by its bands. The lightmap has a chart for each smooth run of
the profile, unrolled to a rectangle: the turn's length at its largest radius by the run's length.

A profile with a thickness (made_shell_profile.py) is turned as the ring it makes with its lining (a dome's lining
meets the axis where the dome does); its collision ('shell') is that ring's band.

Each step's faces carry its number as their cut (made_shell.py cuts a large shape between steps)."""
import math

import made_shell_opening as opening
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
    unknown = sorted(set(profile) - {'closed', 'points', 'sides', 'thickness', 'liningSkin', 'edgeSkin'})
    if unknown:
        raise prof.ProfileError('option', '%s: its profile has fields this editor does not know: %s' % (what, ', '.join(unknown)))
    prof.check_lining(profile, skins, "%s's profile" % what)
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
    if 'openings' in part:
        opening.check(part['openings'], what)


def size(part, at):
    """What the turn comes to, from its numbers with nothing made (made_shell.limits_problem, before they are
    checked): dict(triangles, pieces, points, area) as made_shell_sweep.size gives them."""
    profile = part.get('profile') if isinstance(part.get('profile'), dict) else {}
    openings = part.get('openings') if isinstance(part.get('openings'), list) else []
    closed = bool(profile.get('closed'))
    line = prof.line_size(profile.get('points'), closed, at['lines'])
    across = sum(line['chords']) + 2 * len(openings)
    lined = 'thickness' in profile
    if lined:
        across = 2 * across + 2
    box = line['box'] or [0.0, 0.0, 0.0, 0.0]
    reach = max(box[1], 0.0)
    a0 = float(part['from']) if prof._num(part.get('from')) else 0.0
    a1 = float(part['to']) if prof._num(part.get('to')) else 360.0
    angle = math.radians(min(abs(a1 - a0), 360.0))
    steps = prof.arc_bound(max(reach, at['tolerance']), angle, at['tolerance']) + 3 + 2 * len(openings)
    tris = 2 * steps * across * (2 if profile.get('sides') == 2 else 1) + 4 * len(openings) * (across + steps)
    tris += 2 * 2 * (across + 2)                    # (its flat ends)
    area = angle * reach * line['length'] * (2 if lined or profile.get('sides') == 2 else 1)
    area += 2 * (box[1] - box[0]) * (box[3] - box[2])
    pieces = 0.0
    if at['mode'] not in ('none', 'given'):
        ring = prof.kept_points(profile.get('points'), closed, max(at['collision'], 1.0), at['collision'], at['chords'])
        if ring is None:
            ring = sum(prof.line_size(profile.get('points'), closed, max(at['collision'], 1.0))['chords'])
        ring += 2 * len(openings) + 2
        pieces = (prof.arc_bound(max(reach, at['collision']), angle, at['collision']) + 3 + 2 * len(openings)) * ring
    return dict(triangles=tris, pieces=pieces, points=across, area=area)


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
    line_length = prof.positions(edges)
    openings = part.get('openings') or []
    if openings:
        edges = prof.apply_split(edges, prof.split_plan(edges, opening.t_values(openings)))
    a0, a1, full = _span(part)
    reach = max(max(e['a'][0], e['b'][0]) for e in edges)
    thickness, lining_skin, edge_skin = prof.thickness_of(profile)
    twins, closed_line = None, closed
    if thickness:
        lining_skin = edges[0]['skin'] if lining_skin is None else lining_skin
        edge_skin = lining_skin if edge_skin is None else edge_skin
        edges, runs, twins, rings = prof.lined(edges, runs, closed, thickness, lining_skin, edge_skin, repeat_v, axis=True)
        closed_line = True
        if min(p[0] for p in twins.values()) < -1e-6:
            raise prof.ProfileError('axis', 'part %d: its lining crosses its axis (a thickness of %g)' % (index, thickness))
    else:
        rings = prof.rings_of(edges, closed)
    steps = max(3 if full else 1, arc_steps(max(reach, tolerance), a1 - a0, tolerance))
    angles = [a0 + (a1 - a0) * s / steps for s in range(steps + 1)]
    if openings:
        ends = part.get('ends', ['open', 'open'])
        opening.fits(openings, (a1 - a0) * reach, line_length, [full or ends[0] == 'open', full or ends[1] == 'open'],
                     'part %d' % index)
        extra = [a0 + v / reach for v in opening.s_values(openings)]
        angles = sorted(set(angles) | {b for b in extra if all(abs(b - c) > 1e-9 for c in angles)})
    rows = [(b - a0) * reach for b in angles]
    sides = int(profile.get('sides', 1))
    for s in range(len(angles) - 1):
        out.cut = (index, s)
        b0, b1 = angles[s], angles[s + 1]
        for e in edges:
            if openings and opening.holed(openings, rows[s], rows[s + 1], e, line_length, closed):
                continue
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
                # (its back the same faces turned round, its texture running back round them: not mirrored)
                back = ('turn-back', index, e['run'])
                out.chart(back, (a1 - a0) * reach, runs[e['run']])
                out.quad(prof.back_order(corners), [tuple(-v for v in n) for n in prof.back_order(normals)], e['skin'],
                         [(2 * ou - u, v) for u, v in prof.back_order(uv)], back, prof.back_order(cuv))
    if thickness and openings:
        opening.reveals(out, openings, rows, lambda j, key: _at(key, angles[j]), edges, twins, index, skins, edge_skin,
                        line_length, closed, lambda j: (index, j))
    if full:
        return
    keys = rings[0]
    for which, style in enumerate(part.get('ends', ['open', 'open'])):
        if style != 'flat':
            continue
        out.cut = (index, 0 if which == 0 else len(angles) - 2)
        a = a0 if which == 0 else a1
        skin_index = part.get('endSkin', edges[0]['skin'])
        skin = skins[skin_index]
        ru, rv = _repeat(skin)
        ou, ov = _offset(skin)
        # the end faces back round the turn at `from`, on round it at `to`
        tangent = (-math.sin(a), math.cos(a), 0.0)
        normal = tuple(-v for v in tangent) if which == 0 else tangent
        try:
            pieces = outline.convex_pieces(keys, rings[1:], straight=outline.NEAR_STRAIGHT)
        except ValueError as error:
            raise prof.ProfileError('end', 'part %d: its %s end can\'t be filled: %s'
                                    % (index, 'first' if which == 0 else 'last', error))
        lo = (min(p[0] for p in keys), min(p[1] for p in keys))
        hi = (max(p[0] for p in keys), max(p[1] for p in keys))
        chart = ('turn-end', index, which)
        out.chart(chart, hi[0] - lo[0], hi[1] - lo[1])
        flip = None
        for piece in pieces:
            corners = [_at(p2, a) for p2 in piece]
            if flip is None:
                # (the end's texture turned so that it is not mirrored)
                flip = prof.mirrored(corners, normal, [(p2[0], -p2[1]) for p2 in piece])
            uv = [((-p2[0] if flip else p2[0]) / ru + ou, -p2[1] / rv + ov) for p2 in piece]
            cuv = [(p2[0] - lo[0], p2[1] - lo[1]) for p2 in piece]
            out.flat(corners, normal, skin_index, uv, chart, cuv)


def collision(part, tolerance, thickness, mode, index, drawn_tolerance=1.5):
    """The turn's collision as convex pieces' corners [[(x, y, z)]] in the part's frame: mode 'shell', thin pieces
    following its simplified profile, `thickness` behind its surface; 'solid', the profile (closed by the straight
    line between its ends where it is open) filled, cut into convex pieces; each turned a step at a time, the steps
    cut by the collision's own tolerance. A profile with a thickness: 'shell' pieces as thick as it. Openings: 'shell'
    leaves them out, at the angles the turn as drawn at `drawn_tolerance` (the shape's own) gives them; 'solid' keeps
    its pieces whole."""
    profile = part['profile']
    closed = bool(profile.get('closed'))
    line = prof.dense(profile['points'], closed, max(tolerance, 1.0))
    simple = outline.simplify(line, tolerance, closed)
    if len(simple) < 2:
        return []
    if 'thickness' in profile:
        thickness = float(profile['thickness'])
    openings = (part.get('openings') or []) if mode == 'shell' else []
    # (the drawn turn's largest radius, which its openings' s is measured round)
    drawn_reach = max(p[0] for p in prof.dense(profile['points'], closed, drawn_tolerance))
    spans = None
    if mode == 'shell':
        if openings:
            simple, where = opening.split_line(simple, line, opening.t_values(openings), closed)
            total = outline.length(line, closed)
            spans = [(where[k], where[k + 1] if k + 1 < len(where) else total) for k in range(len(simple))]
        inner = outline.offset(simple, thickness, closed)
        inner = [(0.0, q[1]) if abs(p[0]) < 1e-9 else (max(q[0], 0.0), q[1]) for p, q in zip(simple, inner)]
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
    if openings:
        extra = [a0 + v / drawn_reach for v in opening.s_values(openings)]
        angles = sorted(set(angles) | {b for b in extra if all(abs(b - c) > 1e-9 for c in angles)})
    pieces = []
    for s in range(len(angles) - 1):
        for q, ring in enumerate(rings):
            if spans and opening.holed(openings, (angles[s] - a0) * drawn_reach, (angles[s + 1] - a0) * drawn_reach,
                                       dict(p0=spans[q][0], p1=spans[q][1])):
                continue
            pieces.append([_at(p, angles[s]) for p in ring] + [_at(p, angles[s + 1]) for p in ring])
    return pieces
