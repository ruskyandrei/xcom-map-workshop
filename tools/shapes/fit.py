"""Fitting made parts to the game's kit pieces (the made shells plan, section 7.3): parts that start from a piece's own
shape, so a join is exact by construction. Everything is in the record's frame: a piece is placed there by `place`
(a 4 x 4 matrix from its mesh's frame to the record's; left out, its own matrix, the record's frame the world's), and
its open edges are read there with edges_in.

  edges_in(piece, place, ...)        kit.edges of the piece placed in the record's frame
  carry_on(piece, edge, path, ...)   a sweep whose profile is the piece's own section at the edge (from_piece), carried
                                     along `path`, textured as the piece is: each stretch its slot's material and the
                                     piece's own v as its band, u along the path by the piece's own rate, its offset
                                     set so that the texture runs on where the section was cut
  bridge(a, b, ...)                  a loft from one open edge (or section) to another (the plan's 3.3 numbers:
                                     {kind 'loft', closed, sections}); with steps, sections between them along curves
                                     that leave each edge the way its surface goes on
  close(edge, how, ...)              a plate (in the edge's plane) or a turned cap (a dome over a round loop) filling
                                     a closed open loop
  cover(seam, profile, ...)          a narrow sweep along the line where two pieces meet (a trim over a joint that
                                     can't be made exact); seam_between finds that line
  meet(part, wall, ...)              a sweep's end cut on a wall's plane with a mitre (its path's end moved onto the
                                     plane, the end point's `plane` option: made_shell_sweep.py)

Each gives dict(part, skins, notes, ...): the part's numbers, the skins its stretches number (the record's skins
where a make.Skins was given, else its own list), and what did not fit exactly, in words.
"""
import copy
import math
from pathlib import Path
import sys

import numpy as np

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[1]))       # tools/paths.py
import paths  # noqa: E402

paths.use('shapes', 'bake', 'viewer', 'upk', 'editor')
import kit  # noqa: E402
import make  # noqa: E402
import made_shell  # noqa: E402
import outline  # noqa: E402

FitError = make.MakeError


def placed(piece, place=None):
    """The piece placed in the record's frame (make._placed)."""
    return make._placed(piece, place)


def edges_in(piece, place=None, neighbours=(), **options):
    """kit.edges of the piece placed in the record's frame by `place`: its loops' points are the record's
    (`neighbours`: [(Piece, place)] or Pieces in the same frame)."""
    others = [placed(n[0], n[1]) if isinstance(n, tuple) else n for n in neighbours]
    return kit.edges(placed(piece, place), 'world', neighbours=others, **options)


def _points3(path):
    if isinstance(path, dict):
        return np.array([p[:3] for p in path['points']], float), bool(path.get('closed')), path
    pts = np.array([p[:3] for p in path], float)
    return pts, False, make.polyline(path)


def _tangent(pts, closed, k):
    n = len(pts)
    ds = []
    if closed or k > 0:
        ds.append(pts[k] - pts[k - 1])
    if closed or k < n - 1:
        ds.append(pts[(k + 1) % n] - pts[k])
    v = sum(d / max(np.linalg.norm(d), 1e-12) for d in ds)
    return v / max(np.linalg.norm(v), 1e-12)


def _nearest_on_line(points, closed, q):
    """The nearest point to q on a polyline: (point, segment index)."""
    pts = np.asarray(points, float)
    best = (np.inf, None, 0)
    m = len(pts) if closed else len(pts) - 1
    for k in range(max(m, 1)):
        a, b = pts[k], pts[(k + 1) % len(pts)] if len(pts) > 1 else pts[k]
        ab = b - a
        ll = float(ab @ ab)
        t = 0.0 if ll < 1e-12 else min(max(float((q - a) @ ab) / ll, 0.0), 1.0)
        p = a + t * ab
        d = float(np.linalg.norm(p - q))
        if d < best[0]:
            best = (d, p, k)
    return best[1], best[2]


def _distance_along(pts, k):
    return float(np.linalg.norm(np.diff(pts[:k + 1], axis=0), axis=1).sum()) if k > 0 else 0.0


def _station_on(pts, closed, station):
    """(the point, the path's direction there, the distance along the path to it) of a station: a path point's
    number (its direction the mean of its runs'), or a point (the nearest point of the path's line, its run's
    direction)."""
    if isinstance(station, (int, np.integer)):
        k = int(station)
        return pts[k], _tangent(pts, closed, k), _distance_along(pts, k)
    q, k = _nearest_on_line(pts, closed, np.asarray(station, float))
    b = pts[(k + 1) % len(pts)]
    d = b - pts[k]
    return q, d / max(np.linalg.norm(d), 1e-12), _distance_along(pts, k) + float(np.linalg.norm(q - pts[k]))


def _section_at(piece, anchor, t, reach, place, inset, least=1.0):
    """make.from_piece square to `t` through `anchor`, or a little before or past it (`inset`) where the plane there
    misses the piece's surface at the anchor (an edge at the piece's end lies in the plane that would cut it)."""
    best = None
    for shift in (0.0, -inset, inset):
        try:
            sec = make.from_piece(piece, (anchor + shift * t, t), anchor=anchor + shift * t, reach=reach, place=place,
                                  least=least)
        except make.MakeError:
            continue
        sec['shift'] = shift
        if best is None or sec['gap'] < best['gap'] - 1e-6:
            best = sec
        if sec['gap'] <= 0.5:
            break
    if best is None:
        raise FitError('no plane square to the path near the edge cuts the piece')
    return best


def carry_on(piece, edge, path=None, place=None, station=None, reach=None, thickness=None, skins=None,
             ends=None, end_skin=None, under_skin=None, edge_skin=None, sides=None, tolerance=1.0, simplify=2.5,
             inset=1.0, least=1.0):
    """A sweep carried on from a piece (the plan's carry_on): its profile the piece's own section where `path`
    passes `edge`, textured as the piece is.

      piece      a kit.Piece; `place` puts it in the record's frame (see the module's notes)
      edge       where the profile starts: an open edge of the piece (a loop of edges_in), a point of the record's
                 frame, or None (the path's station point itself)
      path       the line to sweep along, in the record's frame: a path ({closed, points}) or points; left out, the
                 edge's own loop (simplified within `tolerance`)
      station    where on the path the section is cut, its plane square to the path there: a path point's number,
                 or a point (the nearest of the path's line taken; left out: the path
                 point nearest the edge's middle, or the path's middle point)
      reach      how far along the section from the edge to take (left out, all of it)
      inset      where the plane through the edge misses the piece (an edge at its end), it is cut this far before
                 or past the edge instead (its section's shape taken there)
      least      a stretch of the section shorter than this merged into its neighbour (make.from_piece): a sweep
                 along a stretch under a unit is all slivers
      thickness  a slab that thick behind the surface (the section and its offset closed into one profile: its
                 under side in `under_skin`, its two edges in `edge_skin`; each left out, the surface's first skin);
                 left out, the surface alone (`sides` 2 for both of its faces)

    Returns dict(part, skins, anchor (where the profile's origin stands), station, plane, profile (the profile's
    points), rates, offsets, uSpread (how far the piece's u strays across each skin's stretches, in repeats: the
    step a made part shows where the piece is cut, since a sweep's u is one at each station), reversed (the path was
    turned round so that the texture's u grows along it), notes)."""
    P = placed(piece, place)
    notes = []
    loop = edge if isinstance(edge, dict) else None
    if path is None:
        if loop is None:
            raise FitError('carry_on needs a path, or an edge to follow')
        path = make.from_piece_edge(loop, tolerance=tolerance)
    pts, closed, path_dict = _points3(path)
    if len(pts) < 2:
        raise FitError('a path of two points or more')
    if station is None:
        if loop is not None:
            mid, _ = kit.station(np.array(loop['points']), loop['closed'])
            station = int(np.argmin(np.linalg.norm(pts - mid, axis=1)))
        elif edge is not None:
            station = int(np.argmin(np.linalg.norm(pts - np.asarray(edge, float), axis=1)))
        else:
            d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
            station = int(np.argmin(np.abs(d - d[-1] / 2)))
    q, t, s_station = _station_on(pts, closed, station)
    if loop is not None:
        anchor, _ = _nearest_on_line(np.array(loop['points']), loop['closed'], q)
    elif edge is not None:
        anchor = np.asarray(edge, float)
    else:
        anchor = q
    if np.linalg.norm(anchor - q) > 2.0:
        notes.append('the path passes %.1f from the edge at its station: the made part stands that far off the piece'
                     % float(np.linalg.norm(anchor - q)))
    sec = _section_at(piece, anchor, t, reach, place, inset, least)
    notes += sec['notes']
    # the texture along: u's rate on the main skin (its longest stretches) says which way the path should run
    lengths = {}
    prof_pts = sec['points']
    cur = 0
    for k in range(len(prof_pts) - (0 if sec['closed'] else 1)):
        o = make._opts(prof_pts[k])
        cur = o.get('skin', cur)
        a, b = prof_pts[k], prof_pts[(k + 1) % len(prof_pts)]
        lengths[cur] = lengths.get(cur, 0.0) + math.dist(a[:2], b[:2])
    main = max(lengths, key=lengths.get) if lengths else 0
    reversed_ = False
    if sec['rates'].get(main, 0.0) < -1e-9:
        # the piece's u falls along the path: run the path the other way (the same surface, its texture growing)
        reversed_ = True
        path_dict = dict(path_dict, points=list(reversed(path_dict['points'])))
        pts = pts[::-1]
        if isinstance(station, (int, np.integer)):
            station = len(pts) - 1 - int(station)
        if ends is not None:
            ends = list(reversed(ends))
        q, t, s_station = _station_on(pts, closed, station)
        sec = _section_at(piece, anchor, t, reach, place, inset, least)
        notes.append('the path was turned round so that the texture runs the way the piece\'s does')
    # skins: the piece's materials, each with its own rate along and an offset that meets the piece at the station
    own = make.Skins() if skins is None else skins
    mapping, rates, offsets = {}, {}, {}
    for i, sk in enumerate(sec['skins']):
        rate = sec['rates'].get(i, 0.0)
        if abs(rate) < 1e-7:
            repeat = 1.0e6
            notes.append('%s: the piece\'s texture does not change along the path: one repeat a million units'
                         % sk['material'])
        else:
            repeat = 1.0 / abs(rate)
            if rate < 0:
                notes.append('%s: the piece\'s texture runs against the path on this skin, so it runs the other way '
                             'on the made part' % sk['material'])
        u0 = sec['u'].get(i, 0.0) - rate * sec.get('shift', 0.0)      # (u where the path passes the edge)
        offset = u0 - s_station / repeat
        offset -= math.floor(offset)
        rates[i], offsets[i] = rate, offset
        mapping[i] = own.add(make.skin(sk['look'], repeat=[repeat, 1.0], offset=[offset, 0.0]))
    profile = own.renumber(sec['points'], mapping)
    closed_profile = sec['closed']
    if thickness:
        if closed_profile:
            raise FitError('the section is a closed loop: it has its own thickness')
        first = make._opts(profile[0]).get('skin', 0)
        top = [p[:2] for p in profile]
        under = outline.offset(outline.simplify([tuple(p) for p in top], simplify, False), float(thickness), False)
        us = first if under_skin is None else under_skin
        es = first if edge_skin is None else edge_skin
        out = [list(p) for p in profile]
        out[0] = make._with(out[0], crease=True)
        out[-1] = make.pt(out[-1][0], out[-1][1], skin=es, crease=True)
        rev = list(reversed(under))
        for k, (u, v) in enumerate(rev):
            if k == 0:
                out.append(make.pt(u, v, skin=us, crease=True))
            elif k == len(rev) - 1:
                out.append(make.pt(u, v, skin=es, crease=True))
            else:
                out.append(make.pt(u, v))
        profile, closed_profile = out, True
    part = make.sweep(profile, path_dict, ends=ends, end_skin=end_skin, closed=closed_profile, sides=sides)
    return dict(part=part, skins=own, anchor=[round(float(v), 3) for v in sec['anchor']],
                station=[round(float(v), 3) for v in q], stationDistance=round(s_station, 3),
                plane=sec['plane'], profile=profile, rates=rates, offsets=offsets, uSpread=sec['uSpread'],
                reversed=reversed_, notes=notes)


# ---------------------------------------------------------------------------------------------------- bridge
def _section_of(x):
    """(points (n, 3), closed, ways on (n, 3) or None, slots per segment or None, v per point or None) of an open
    edge (a loop or a run of edges_in), a section chain (kit.section's, in the record's frame) or plain points."""
    if isinstance(x, dict) and 'points' in x:
        pts = np.array(x['points'], float)
        closed = bool(x.get('closed'))
        outs = np.array(x['out'], float) if x.get('out') is not None else None
        slots = x.get('slots') if isinstance(x.get('slots'), list) and 'uv' in x else x.get('segmentSlots')
        vs = [float(q[1]) for q in x['uv']] if x.get('uv') is not None else None
        if slots is None and x.get('segments') and isinstance(x['segments'][0], dict) and 'uv' in x['segments'][0]:
            segs = x['segments']                    # (a kit.section chain)
            slots = [sg['slot'] for sg in segs]
            vs = [sg['uv'][0][1] for sg in segs] + ([segs[-1]['uv'][1][1]] if not closed else [])
        if vs is not None and len(vs) != len(pts):
            vs = None
        if slots is not None and len(slots) != (len(pts) if closed else len(pts) - 1):
            slots = None
        return pts, closed, outs, slots, vs
    pts = np.array([p[:3] for p in x], float)
    return pts, False, None, None, None


def _resample_with(pts, closed, n, extra=None):
    """Points spaced evenly along a line (kit.resample) and the same for per-point values `extra` (n, k)."""
    out = kit.resample(pts, closed, n)
    if extra is None:
        return out, None
    seq = np.vstack([pts, pts[:1]]) if closed else pts
    ex = np.vstack([extra, extra[:1]]) if closed else extra
    d, total = kit._along(pts, closed)
    targets = np.linspace(0.0, total, n, endpoint=not closed)
    return out, np.column_stack([np.interp(targets, d, ex[:, k]) for k in range(ex.shape[1])])


def bridge(a, b, steps=0, samples=None, skins=None, looks=None, tension=1.0):
    """A loft from open edge (or section) `a` to `b` (the plan's bridge): both laid out with the same count of points
    evenly along them, matched where they lie nearest (an open one either way round, a closed one from any start),
    sections of the part's frame (the record's) [[x, y, z, {skin?, band?}] ...]. With `steps`, as many sections
    between them along curves that leave each edge the way its surface goes on (its `out`; a section without one,
    along its plane's normal toward the other) and arrive the same way, so the surface meets both with no crease;
    each point's band runs from a's v to b's.

    `looks`: {slot: look} for the skins (made.look(...)); each stretch's skin is a's slot's (b's where a has none).
    Returns dict(part (make.loft's numbers), skins, notes, gap (the match's mean distance a to b))."""
    pa, ca, oa, sa, va = _section_of(a)
    pb, cb, ob, sb, vb = _section_of(b)
    if ca != cb:
        raise FitError('a bridge joins two open lines or two loops, not one of each')
    n = int(samples or max(len(pa), len(pb), 8))
    A, OA = _resample_with(pa, ca, n, oa)
    B, OB = _resample_with(pb, cb, n, ob)
    VA = _resample_with(pa, ca, n, np.array(va, float)[:, None])[1][:, 0] if va is not None else None
    VB = _resample_with(pb, cb, n, np.array(vb, float)[:, None])[1][:, 0] if vb is not None else None
    best = None
    for flip in (False, True):
        seq = B[::-1] if flip else B
        for s in (range(n) if cb else (0,)):
            cand = np.roll(seq, -s, axis=0)
            d = float(np.linalg.norm(A - cand, axis=1).mean())
            if best is None or d < best[0]:
                best = (d, flip, s)
    gap, flip, shift = best

    def arrange(x):
        if x is None:
            return None
        x = x[::-1] if flip else x
        return np.roll(x, -shift, axis=0)
    B, OB, VB = arrange(B), arrange(OB), arrange(VB)
    notes = []
    # the ways on: an edge's own `out`, else its plane's normal toward the other
    def ways(P, O, toward):
        if O is not None:
            return O / np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-12)
        _, normal, _ = kit.plane_fit(P)
        if normal @ (toward - P.mean(axis=0)) < 0:
            normal = -normal
        return np.repeat(normal[None, :], len(P), axis=0)
    TA = ways(A, OA, B.mean(axis=0))
    # arriving at b: against the way b's surface goes on past its edge (or along its normal, away from a)
    TB = -ways(B, OB, A.mean(axis=0))
    span = np.linalg.norm(B - A, axis=1)[:, None] * tension
    sections = []
    for k in range(steps + 2):
        s = k / (steps + 1)
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        sections.append(h00 * A + h10 * span * TA + h01 * B + h11 * span * TB)
    own = make.Skins() if skins is None else skins
    slot_skin = {}
    looks = looks or {}

    def skin_of(slot):
        if slot is None or slot not in looks:
            return None
        if slot not in slot_skin:
            slot_skin[slot] = own.add(make.skin(looks[slot]))
        return slot_skin[slot]
    # each resampled stretch's slot: that of the segment of a (else b) its middle lies on, by length along
    def slots_for(P, S, closed, flipped=False, shifted=0):
        if S is None:
            return None
        d, total = kit._along(P, closed)
        count = n if closed else n - 1
        step = total / (n if closed else n - 1)
        out = []
        for k in range(count):
            j = ((n - 1 - k - 1) if flipped and not closed else k)
            if closed:
                j = (k + shifted) % n if not flipped else (-k - shifted - 2) % n
            mid = (j + 0.5) * step
            seg = int(min(np.searchsorted(d, mid, side='right') - 1, len(S) - 1))
            out.append(S[max(seg, 0)])
        return out
    slots = slots_for(pa, sa, ca) or slots_for(pb, sb, cb, flip, shift)
    if slots is None and looks:
        notes.append('neither edge says its slots: the loft takes the first look for every stretch')
        slots = [sorted(looks)[0]] * (n if ca else n - 1)
    out_sections = []
    for k, sec in enumerate(sections):
        s = k / (steps + 1)
        v = None if VA is None and VB is None else ((1 - s) * (VA if VA is not None else VB)
                                                     + s * (VB if VB is not None else VA))
        pts = []
        for i, p in enumerate(sec):
            o = {}
            last = (not ca) and i == n - 1
            if slots is not None and not last:
                sk = skin_of(slots[i])
                if sk is not None:
                    o['skin'] = sk
            if v is not None and not last:
                o['band'] = make.exact_band(float(v[i]), float(v[(i + 1) % n]))
            pts.append([round(float(c), 4) for c in p] + ([o] if o else []))
        out_sections.append(pts)
    if gap > 0 and steps == 0:
        notes.append('a ruled surface between the two edges (no sections between): give steps for one that leaves '
                     'each edge the way its surface goes on')
    part = make.loft(out_sections, closed=ca)
    return dict(part=part, skins=own, notes=notes, gap=round(gap, 3), flipped=flip, shift=int(shift))


# ---------------------------------------------------------------------------------------------------- close
def turn_of(x_axis, y_axis):
    """The [pitch, yaw, roll] (degrees) whose turned frame (made_shell.rotator's rows) has these x and y axes (the z
    axis their cross)."""
    x = np.asarray(x_axis, float)
    x = x / np.linalg.norm(x)
    y = np.asarray(y_axis, float)
    y = y - x * (x @ y)
    y = y / np.linalg.norm(y)
    z = np.cross(x, y)
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, x[2]))))
    yaw = math.degrees(math.atan2(x[1], x[0]))
    roll = math.degrees(math.atan2(-y[2], z[2]))
    return [round(pitch, 6), round(yaw, 6), round(roll, 6)]


def _frame(normal):
    """Axes (x, y) square to `normal`, right-handed with it (x cross y = normal)."""
    axes = kit.flat_axes(normal)
    return axes[0], axes[1]


def circle_fit(points2):
    """The circle nearest points in a plane (least squares): (centre, radius, how far the furthest strays)."""
    p = np.asarray(points2, float)
    A = np.column_stack([2 * p[:, 0], 2 * p[:, 1], np.ones(len(p))])
    b = (p ** 2).sum(axis=1)
    sol = np.linalg.lstsq(A, b, rcond=None)[0]
    centre = sol[:2]
    radius = math.sqrt(max(sol[2] + centre @ centre, 0.0))
    return centre, radius, float(np.abs(np.linalg.norm(p - centre, axis=1) - radius).max())


def close(edge, how='plate', skin=0, rise=0.0, thickness=0.0, tolerance=1.0, facing=None):
    """A part that fills a closed open loop (a rim's top), in the record's frame: `how` 'plate', a plate of the loop's
    outline in the plane nearest it (`thickness` behind it), or 'cap', a turn over the circle nearest it rising
    `rise` at its middle (0: flat; a spherical cap otherwise). It faces the way the loop's surface goes on (its
    plane's normal as edges_in turns it), or `facing` (a direction). `skin`: the record's skin it draws. Returns
    dict(part, notes, flat (how far the loop strays from the plane), round (from the circle, a cap's))."""
    if isinstance(edge, dict):
        pts = np.array(edge['points'], float)
        closed = edge['closed']
        normal = np.array(edge.get('plane', {}).get('normal') or kit.plane_fit(pts)[1], float)
    else:
        pts = np.array(edge, float)
        closed = True
        normal = kit.plane_fit(pts)[1]
    if not closed:
        raise FitError('close fills a closed loop; this edge is an open run')
    centre, fit_normal, flat = kit.plane_fit(pts)
    normal = fit_normal if fit_normal @ normal >= 0 else -fit_normal
    if facing is not None:
        f = np.asarray(facing, float)
        normal = normal if normal @ f >= 0 else -normal
    x, y = _frame(normal)
    notes = []
    if flat > tolerance:
        notes.append('the loop strays %.1f from its plane: the %s meets it within that' % (flat, how))
    flat2 = (pts - centre) @ np.array([x, y]).T
    rot = turn_of(x, y)
    if how == 'plate':
        part = make.plate([make.pt(u, v) for u, v in flat2], -float(thickness), 0.0, skin=skin, at=centre, turn=rot,
                          faces=['top'] if not thickness else None)
        return dict(part=part, notes=notes, flat=round(flat, 3))
    if how != 'cap':
        raise FitError("close is 'plate' or 'cap'")
    c2, radius, off = circle_fit(flat2)
    if off > tolerance:
        notes.append('the loop strays %.1f from the circle nearest it: the cap meets it within that' % off)
    at = centre + c2[0] * x + c2[1] * y
    if rise <= 1e-6:
        profile = [make.pt(radius, 0.0, skin=skin), make.pt(0.0, 0.0)]
    else:
        sphere = (radius ** 2 + rise ** 2) / (2 * rise)
        phi = math.asin(min(1.0, radius / sphere)) if rise <= sphere else math.pi - math.asin(min(1.0, radius / sphere))
        profile = [make.pt(radius, 0.0, skin=skin, arc=round(math.tan(phi / 4.0), 9)), make.pt(0.0, float(rise))]
    part = make.turn(profile, at=at, turn=rot)
    return dict(part=part, notes=notes, flat=round(flat, 3), round=round(off, 3), radius=round(radius, 3))


# ---------------------------------------------------------------------------------------------------- cover
def half_round(radius, skin=None):
    """A trim's profile: a half round of `radius` sitting on the seam (from u = radius over the top to u = -radius),
    facing out."""
    return [make.pt(radius, 0.0, skin=skin, arc=1.0), make.pt(-radius, 0.0)]


def seam_between(a, b, near=4.0, place_a=None, place_b=None, tolerance=1.0):
    """The line where pieces a and b meet, in the record's frame: the longest run of a's open edges' points lying
    within `near` of b's faces (or b's of a's), simplified within `tolerance`: a path, or None."""
    A, B = placed(a, place_a), placed(b, place_b)
    best = None
    for first, second in ((A, B), (B, A)):
        pos, tris, _ = kit.framed(second, 'world')
        T = pos[tris]
        for L in kit.edges(first, 'world', across=False):
            pts = np.array(L['points'])
            import geometry
            d = geometry.nearest_on_triangles(pts, T)[0]
            ok = d <= near
            run, cur = [], []
            for k in range(len(pts)):
                if ok[k]:
                    cur.append(k)
                else:
                    if len(cur) > len(run):
                        run = cur
                    cur = []
            if len(cur) > len(run):
                run = cur
            if len(run) >= 2:
                length = float(np.linalg.norm(np.diff(pts[run], axis=0), axis=1).sum())
                if best is None or length > best[0]:
                    best = (length, pts[run])
    if best is None:
        return None
    return dict(closed=False, points=[make._p3(p) for p in make.simplify3(best[1], tolerance)])


def cover(seam, profile=None, radius=4.0, skin=0, facing=None, ends=('flat', 'flat')):
    """A narrow sweep laid along `seam` (a path or points of the record's frame) as a trim over a joint: `profile`
    (left out, half_round(radius)) standing up from the seam, or turned at each point toward `facing` (a direction,
    or one a point: the side the trim faces, a wall's outward normal), by each point's roll."""
    pts, closed, path = _points3(seam)
    prof_pts = profile if profile is not None else half_round(radius, skin)
    path = copy.deepcopy(path)
    if facing is not None:
        f = np.asarray(facing, float)
        many = f.ndim == 2
        out = []
        for k, p in enumerate(path['points']):
            t = _tangent(pts, closed, k)
            up = np.array([0.0, 0.0, 1.0]) - t * t[2]
            up = up / max(np.linalg.norm(up), 1e-12)
            across = np.cross(up, t)
            want = f[k] if many else f
            fu, fv = float(want @ across), float(want @ up)
            roll = math.degrees(math.atan2(-fu, fv))
            o = dict(p[3]) if len(p) > 3 and isinstance(p[3], dict) else {}
            if abs(roll) > 1e-6:
                o['roll'] = round(roll, 4)
            out.append(list(p[:3]) + ([o] if o else []))
        path['points'] = out
    part = make.sweep(prof_pts, path, ends=None if closed else list(ends), closed=False)
    return dict(part=part, notes=[])


# ---------------------------------------------------------------------------------------------------- meet
def _to_part(part, point=None, vector=None):
    """A point or vector of the record's frame in the part's own frame (made_shell.placer's inverse)."""
    rows = np.array(made_shell.rotator(part.get('turn')))
    at = np.array(part.get('at', [0, 0, 0]), float)
    if point is not None:
        return rows @ (np.asarray(point, float) - at)
    return rows @ np.asarray(vector, float)


def meet(part, wall, end='last'):
    """The sweep `part` with its `end` ('first' or 'last') cut on a wall's plane with a mitre: its path's end point
    moved along its run onto the plane, and given the plane (made_shell_sweep.py's `plane` option) so that the profile
    there lies in it. `wall`: (point, normal) of the record's frame, or dict(point, normal). Returns dict(part, notes,
    moved (how far the end point moved along its run))."""
    if part.get('kind') != 'sweep':
        raise FitError('meet cuts a sweep\'s end')
    if part['path'].get('closed'):
        raise FitError('a closed path has no ends to meet a wall')
    point, normal = (wall['point'], wall['normal']) if isinstance(wall, dict) else wall
    p0 = _to_part(part, point=point)
    n = _to_part(part, vector=normal)
    n = n / np.linalg.norm(n)
    out = copy.deepcopy(part)
    pts = out['path']['points']
    i, j = (len(pts) - 1, len(pts) - 2) if end == 'last' else (0, 1)
    a, b = np.array(pts[j][:3], float), np.array(pts[i][:3], float)
    d = b - a
    denom = float(n @ d)
    if abs(denom) < 0.05 * np.linalg.norm(d):
        raise FitError('the wall\'s plane lies nearly along the part\'s end run: it can\'t be met there')
    s = float(n @ (p0 - a)) / denom
    if s <= 1e-6:
        raise FitError('the wall\'s plane is behind the end run\'s start: the run would turn back')
    new = a + s * d
    ends = out.get('ends', ['open', 'open'])
    if isinstance(ends[1 if end == 'last' else 0], dict):
        raise FitError('a turned end can\'t be cut on a plane')
    o = dict(pts[i][3]) if len(pts[i]) > 3 and isinstance(pts[i][3], dict) else {}
    o.pop('corner', None)
    o.pop('radius', None)
    o['plane'] = [round(float(v), 6) for v in n]
    pts[i] = [round(float(v), 4) for v in new] + [o]
    return dict(part=out, notes=[], moved=round(float(np.linalg.norm(new - b)) * (1 if s >= 1 else -1), 3))
